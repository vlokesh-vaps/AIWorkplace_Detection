# AI Workplace People Detection & SQL Logging System

An automated monitoring service that polls AI deep detector hardware endpoints, detects person presence within workplace zones based on confidence thresholds, and logs detection telemetry into a SQL Server database.

---

## 🔄 System Workflow

```mermaid
flowchart TD
    A[Start Polling Loop (5 min interval)] --> B[Authenticate with API: GET /login]
    B --> C[Fetch Detector Data: GET /deep_detector]
    C --> D[Process & Filter Detections]
    D --> E{class == "person" AND confidence between 0.88 and 1.0 (inclusive)?}
    E -->|Yes| F[Extract Person ID & Confidence]
    E -->|No| G[Mark Person Present = 0]
    F --> H[Resolve/Insert AIWorkplaceMaster zone record]
    G --> H
    H --> I[Insert telemetry into AIWorkplace_DetectionLog]
    I --> J[Sleep for FETCH_INTERVAL_SECONDS]
    J --> A
```

### Step-by-Step Flow:
1. **Authentication**: Sends a request to `{BASE_URL}/login?password={API_PASSWORD}` to acquire a active Session ID (`sid`).
2. **Data Acquisition**: Queries `{BASE_URL}/deep_detector?sid={sid}` to retrieve all channel GUIDs, detector names, workplace zones, and objects inside.
3. **Filtering**: Processes each zone's `objects_inside`, filtering specifically for `class_id = "person"` with confidence scores strictly within `[0.88, 1.0]`.
4. **Master Record Mapping**: Looks up `AIWorkplaceMaster` by `(AIWPM_ChannelGuid, AIWPM_ZoneName, AIWPM_DetectorName)`. If a zone does not exist, it inserts a new master record and caches the `AIWPM_Id` in memory.
5. **Detection Logging**:
   - **Person Present (`IsPersonPresent = 1`)**: Creates a separate log entry for each detected person containing `AIWPDL_Confidence` and `AIWPDL_ObjectId`.
   - **Person Absent (`IsPersonPresent = 0`)**: Creates 1 record with `AIWPDL_Confidence = NULL` and `AIWPDL_ObjectId = NULL`.
6. **Execution Loop**: Repeats the cycle continuously every 5 minutes (`FETCH_INTERVAL_SECONDS = 300`).

---

## 🗄️ Database Tables Schema

### 1. `AIWorkplaceMaster` Table
Stores unique zone definitions across camera channels and detectors.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `AIWPM_Id` | `BIGINT` | Primary Key, Identity(1,1) | Unique identifier for each workplace zone |
| `AIWPM_ChannelGuid` | `VARCHAR(50)` | NOT NULL | Camera channel GUID |
| `AIWPM_ZoneName` | `VARCHAR(100)` | NOT NULL | Name of the monitored workplace zone |
| `AIWPM_DetectorName` | `VARCHAR(100)` | NOT NULL | AI detector engine name (e.g., `deep_people_2`) |
| `AIWPM_ActiveFlag` | `BIT` | NOT NULL, DEFAULT `1` | Record status flag (`1` = Active, `0` = Inactive) |
| `AIWPM_CreatedDate` | `DATETIME` | NOT NULL, DEFAULT `GETDATE()` | Date & time record was created |
| `AIWPM_UpdatedDate` | `DATETIME` | NULL | Date & time record was last updated |
| `AIWPM_CreatedBy` | `BIGINT` | NULL | User ID who created the record |
| `AIWPM_UpdatedBy` | `BIGINT` | NULL | User ID who updated the record |

```sql
CREATE TABLE AIWorkplaceMaster
(
    AIWPM_Id            BIGINT IDENTITY(1,1) PRIMARY KEY,
    AIWPM_ChannelGuid   VARCHAR(50) NOT NULL,
    AIWPM_ZoneName      VARCHAR(100) NOT NULL,
    AIWPM_DetectorName  VARCHAR(100) NOT NULL,
    AIWPM_ActiveFlag    BIT NOT NULL DEFAULT(1),
    AIWPM_CreatedDate   DATETIME NOT NULL DEFAULT(GETDATE()),
    AIWPM_UpdatedDate   DATETIME NULL,
    AIWPM_CreatedBy     BIGINT NULL,
    AIWPM_UpdatedBy     BIGINT NULL
);
```

---

### 2. `AIWorkplace_DetectionLog` Table
Logs historical detection events for each monitored zone during every polling scan.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `AIWPDL_Id` | `BIGINT` | Primary Key, Identity(1,1) | Unique log entry ID |
| `AIWPM_Id` | `BIGINT` | NOT NULL, Foreign Key | References `AIWorkplaceMaster(AIWPM_Id)` |
| `AIWPDL_CaptureTime` | `DATETIME` | NOT NULL | Timestamp when detection payload was captured |
| `AIWPDL_IsPersonPresent` | `BIT` | NOT NULL | `1` if valid person present, `0` if no person detected |
| `AIWPDL_Confidence` | `DECIMAL(5,4)` | NULL | Detection confidence value (e.g. `0.9838`) |
| `AIWPDL_ObjectId` | `VARCHAR(50)` | NULL | Object ID assigned by detection engine |
| `AIWPDL_ActiveFlag` | `BIT` | NOT NULL, DEFAULT `1` | Log record active status flag |
| `AIWPDL_CreatedDate` | `DATETIME` | NOT NULL, DEFAULT `GETDATE()` | Insertion timestamp into SQL Server |
| `AIWPDL_UpdatedDate` | `DATETIME` | NULL | Timestamp of record update |
| `AIWPDL_CreatedBy` | `BIGINT` | NULL | Creator User ID |
| `AIWPM_UpdatedBy` | `BIGINT` | NULL | Updater User ID |

```sql
CREATE TABLE AIWorkplace_DetectionLog
(
    AIWPDL_Id               BIGINT IDENTITY(1,1) PRIMARY KEY,
    AIWPM_Id                BIGINT NOT NULL,
    AIWPDL_CaptureTime      DATETIME NOT NULL,
    AIWPDL_IsPersonPresent  BIT NOT NULL,
    AIWPDL_Confidence       DECIMAL(5,4) NULL,
    AIWPDL_ObjectId         VARCHAR(50) NULL,
    AIWPDL_ActiveFlag       BIT NOT NULL DEFAULT(1),
    AIWPDL_CreatedDate      DATETIME NOT NULL DEFAULT(GETDATE()),
    AIWPDL_UpdatedDate      DATETIME NULL,
    AIWPDL_CreatedBy        BIGINT NULL,
    AIWPM_UpdatedBy         BIGINT NULL,

    CONSTRAINT FK_AIWorkplaceDetectionLog_WorkplaceMaster
        FOREIGN KEY (AIWPM_Id)
        REFERENCES AIWorkplaceMaster(AIWPM_Id)
);
```

---

## 📡 Detector API Details

### 1. Login Endpoint
- **URL**: `GET https://172.16.10.107:8080/login?password=Admin@123`
- **Response**:
```json
{
    "success": 1,
    "sid": "JQRR8v0B"
}
```

### 2. Deep Detector Endpoint
- **URL**: `GET https://172.16.10.107:8080/deep_detector?sid=JQRR8v0B`
- **Sample Payload**:
```json
[
    {
        "channel_guid": "KkbkQT4U",
        "zones": [
            {
                "detector_name": "deep_people_2",
                "objects_inside": [
                    {
                        "class_id": "person",
                        "confidence": "0.9838",
                        "id": "0"
                    }
                ],
                "tracking_state": {
                    "current_people_number": "0"
                },
                "zone_name": "workplace_GaneshS"
            }
        ]
    }
]
```

---

## ⚙️ Environment Configuration (`.env`)

Create a `.env` file in the root directory:

```env
# API Configuration
BASE_URL=
API_PASSWORD=
FETCH_INTERVAL_SECONDS=
SCHEDULE_START=09:00
SCHEDULE_END=18:00
SCHEDULE_TIMEZONE=Asia/Kolkata

# Detection Thresholds
CONFIDENCE_MIN=0.88
CONFIDENCE_MAX=1.0

# Database Configuration
SQL_ENABLED
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_SERVER=
DB_NAME=
DB_USER=
DB_PASSWORD=
DB_ENCRYPT=no
DB_TRUST_SERVER_CERTIFICATE=yes
```

---

## 🚀 How to Run

1. Activate Virtual Environment:
```powershell
.\.venv\Scripts\Activate.ps1
```

2. Run the main polling service:
```powershell
python main.py
```
