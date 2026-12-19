import os

import mysql.connector
from dotenv import load_dotenv

ENV_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"
)
load_dotenv(ENV_PATH)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "fyp_user"),
    "password": os.getenv("DB_PASSWORD", "userpassword"),
    "database": os.getenv("DB_NAME", "fyp_career_db"),
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG, charset="utf8mb4")
