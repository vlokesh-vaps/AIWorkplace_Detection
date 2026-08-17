import os
from dotenv import load_dotenv

# Load variables from .env file if present
load_dotenv()

# API Settings
BASE_URL = os.getenv("BASE_URL", "https://172.16.10.107:8080")
API_PASSWORD = os.getenv("API_PASSWORD", "Admin@123")
FETCH_INTERVAL_SECONDS = int(os.getenv("FETCH_INTERVAL_SECONDS", "20"))

# Polling schedule. Times are local to SCHEDULE_TIMEZONE and use 24-hour HH:MM.
SCHEDULE_START = os.getenv("SCHEDULE_START", "09:00")
SCHEDULE_END = os.getenv("SCHEDULE_END", "18:00")
SCHEDULE_TIMEZONE = os.getenv("SCHEDULE_TIMEZONE", "Asia/Kolkata")

# Detection Confidence Bounds
CONFIDENCE_MIN = float(os.getenv("CONFIDENCE_MIN", "0.88"))
CONFIDENCE_MAX = float(os.getenv("CONFIDENCE_MAX", "1.0"))

# SQL Database Settings
SQL_ENABLED = os.getenv("SQL_ENABLED", "true").lower() in ("true", "1", "yes")
DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
DB_SERVER = os.getenv("DB_SERVER", "").strip()
DB_NAME = os.getenv("DB_NAME", "").strip()
DB_USER = os.getenv("DB_USER", "Vaps").strip()
DB_PASSWORD = os.getenv("DB_PASSWORD", "").strip()
DB_ENCRYPT = os.getenv("DB_ENCRYPT", "no").strip()
DB_TRUST_SERVER_CERTIFICATE = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes").strip()
