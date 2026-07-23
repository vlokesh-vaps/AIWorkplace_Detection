import pyodbc
from config import (
    SQL_ENABLED, DB_DRIVER, DB_SERVER, DB_NAME,
    DB_USER, DB_PASSWORD, DB_ENCRYPT, DB_TRUST_SERVER_CERTIFICATE
)


class DatabaseManager:
    def __init__(self):
        self._master_cache = {}  # Cache mapping (channel_guid, zone_name, detector_name) -> AIWPM_Id
        self._detection_log_table = None

    def is_configured(self) -> bool:
        """Returns True if SQL is enabled and essential connection parameters are set."""
        return SQL_ENABLED and bool(DB_SERVER) and bool(DB_NAME)

    def get_connection(self):
        """Creates and returns a new pyodbc Connection if database logging is configured."""
        if not self.is_configured():
            return None

        conn_str = (
            f"DRIVER={{{DB_DRIVER}}};"
            f"SERVER={DB_SERVER};"
            f"DATABASE={DB_NAME};"
            f"UID={DB_USER};"
            f"PWD={DB_PASSWORD};"
            f"Encrypt={DB_ENCRYPT};"
            f"TrustServerCertificate={DB_TRUST_SERVER_CERTIFICATE};"
        )
        return pyodbc.connect(conn_str, timeout=10)

    def _resolve_log_table_name(self, cursor) -> str:
        """Determines whether AIWorkplace_DetectionLog or AIWorkplaceDetectionLog exists in SQL Server."""
        if self._detection_log_table:
            return self._detection_log_table

        query = """
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_NAME IN ('AIWorkplace_DetectionLog', 'AIWorkplaceDetectionLog')
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        table_names = [r[0] for r in rows]

        if "AIWorkplace_DetectionLog" in table_names:
            self._detection_log_table = "AIWorkplace_DetectionLog"
        elif "AIWorkplaceDetectionLog" in table_names:
            self._detection_log_table = "AIWorkplaceDetectionLog"
        else:
            self._detection_log_table = "AIWorkplace_DetectionLog"  # Default fallback

        return self._detection_log_table

    def get_or_create_master_id(self, cursor, channel_guid: str, zone_name: str, detector_name: str) -> int:
        """Finds or inserts a zone record in AIWorkplaceMaster and returns its AIWPM_Id."""
        cache_key = (channel_guid, zone_name, detector_name)
        if cache_key in self._master_cache:
            return self._master_cache[cache_key]

        # Query existing active record
        query_select = """
            SELECT AIWPM_Id 
            FROM AIWorkplaceMaster 
            WHERE AIWPM_ChannelGuid = ? AND AIWPM_ZoneName = ? AND AIWPM_DetectorName = ? AND AIWPM_ActiveFlag = 1
        """
        cursor.execute(query_select, (channel_guid, zone_name, detector_name))
        row = cursor.fetchone()

        if row:
            master_id = row[0]
        else:
            # Insert new master record
            query_insert = """
                INSERT INTO AIWorkplaceMaster (
                    AIWPM_ChannelGuid, AIWPM_ZoneName, AIWPM_DetectorName, AIWPM_ActiveFlag, AIWPM_CreatedDate
                )
                OUTPUT INSERTED.AIWPM_Id
                VALUES (?, ?, ?, 1, GETDATE());
            """
            cursor.execute(query_insert, (channel_guid, zone_name, detector_name))
            master_id = cursor.fetchone()[0]

        self._master_cache[cache_key] = master_id
        return master_id

    def save_detection_results(self, results: list):
        """
        Persists detection results to AIWorkplaceMaster and AIWorkplace_DetectionLog.
        If database logging is disabled or unconfigured, logs a message and returns.
        """
        if not self.is_configured():
            print("[SQL] Database logging is disabled or credentials are incomplete. Skipping SQL write.")
            return

        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            log_table = self._resolve_log_table_name(cursor)
            log_entries_count = 0

            for item in results:
                channel_guid = item.get("channel_guid")
                zone_name = item.get("zone_name")
                detector_name = item.get("detector_name", "deep_people_2")
                capture_time = item.get("time")
                people = item.get("people", [])

                # Resolve FK AIWPM_Id
                master_id = self.get_or_create_master_id(cursor, channel_guid, zone_name, detector_name)

                if people:
                    # Log entry for each person present
                    for person in people:
                        query_log = f"""
                            INSERT INTO {log_table} (
                                AIWPM_Id, AIWPDL_CaptureTime, AIWPDL_IsPersonPresent, 
                                AIWPDL_Confidence, AIWPDL_ObjectId, AIWPDL_ActiveFlag, AIWPDL_CreatedDate
                            )
                            VALUES (?, ?, 1, ?, ?, 1, GETDATE());
                        """
                        cursor.execute(query_log, (master_id, capture_time, person["confidence"], str(person["person_id"])))
                        log_entries_count += 1
                else:
                    # Log entry for zero person presence
                    query_log = f"""
                        INSERT INTO {log_table} (
                            AIWPM_Id, AIWPDL_CaptureTime, AIWPDL_IsPersonPresent, 
                            AIWPDL_Confidence, AIWPDL_ObjectId, AIWPDL_ActiveFlag, AIWPDL_CreatedDate
                        )
                        VALUES (?, ?, 0, NULL, NULL, 1, GETDATE());
                    """
                    cursor.execute(query_log, (master_id, capture_time))
                    log_entries_count += 1

            conn.commit()
            print(f"[SQL] Successfully saved {log_entries_count} log entries across {len(results)} zones into {log_table}.")

        except Exception as e:
            if conn:
                conn.rollback()
            print(f"[SQL Error] Failed to persist detection results: {e}")
        finally:
            if conn:
                conn.close()
