import ssl
import time
from datetime import datetime
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

from config import (
    BASE_URL, API_PASSWORD, FETCH_INTERVAL_SECONDS,
    CONFIDENCE_MIN, CONFIDENCE_MAX
)
from database import DatabaseManager

# Suppress unverified SSL warnings
requests.packages.urllib3.disable_warnings()


class LegacySSLAdapter(HTTPAdapter):
    """SSL Adapter to support legacy TLS protocols and ciphers."""
    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.set_ciphers('DEFAULT:@SECLEVEL=0')
        kwargs['ssl_context'] = ctx
        return super().init_poolmanager(*args, **kwargs)


session = requests.Session()
session.verify = False
session.mount('https://', LegacySSLAdapter())


def login() -> str:
    """Authenticates with the API and returns the session ID (sid)."""
    url = f"{BASE_URL}/login"
    response = session.get(url, params={"password": API_PASSWORD}, timeout=30)
    response.raise_for_status()
    data = response.json()

    if data.get("success") != 1:
        raise Exception("API Login Failed")
    return data["sid"]


def get_detector_data(sid: str) -> list:
    """Fetches deep detector data from the API."""
    url = f"{BASE_URL}/deep_detector"
    response = session.get(url, params={"sid": sid}, timeout=30)
    response.raise_for_status()
    return response.json()


def process_detector_data(detectors: list) -> list:
    """Extracts zone information and filters detected persons by confidence bounds."""
    capture_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    workplace_results = []

    for channel in detectors:
        channel_guid = channel.get("channel_guid")
        for zone in channel.get("zones", []):
            zone_name = zone.get("zone_name")
            detector_name = zone.get("detector_name", "deep_people_2")

            people = []
            for obj in zone.get("objects_inside", []):
                if obj.get("class_id") != "person":
                    continue

                confidence = float(obj.get("confidence", 0))
                if CONFIDENCE_MIN <= confidence <= CONFIDENCE_MAX:
                    people.append({
                        "person_id": obj.get("id"),
                        "confidence": confidence
                    })

            workplace_results.append({
                "time": capture_time,
                "channel_guid": channel_guid,
                "zone_name": zone_name,
                "detector_name": detector_name,
                "person_count": len(people),
                "people": people
            })

    return workplace_results


def main():
    db_manager = DatabaseManager()
    print("=" * 70)
    print("AI Workplace People Detection System Started")
    print(f"Target URL: {BASE_URL}")
    print(f"Database Logging Enabled: {db_manager.is_configured()}")
    print("=" * 70)

    while True:
        try:
            sid = login()
            detector_data = get_detector_data(sid)
            results = process_detector_data(detector_data)

            # Save detection logs to SQL database
            db_manager.save_detection_results(results)

            # Console output summary
            print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Polled {len(results)} zones.")
            occupied_zones = [z for z in results if z["person_count"] > 0]
            if occupied_zones:
                print(f"Occupied Zones ({len(occupied_zones)}):")
                for z in occupied_zones:
                    print(f"  - {z['zone_name']}: {z['person_count']} person(s)")
                    for p in z["people"]:
                        print(f"      ID={p['person_id']} Confidence={p['confidence']:.4f}")
            else:
                print("No persons detected in any monitored zone.")

        except Exception as e:
            print(f"[Error] Execution loop exception: {e}")

        # Sleep interval before next poll iteration
        time.sleep(FETCH_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()