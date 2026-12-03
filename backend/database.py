# connect to database
import mysql.connector
import os
from dotenv import load_dotenv

# load evironment variables
load_dotenv()

def get_connection():
    connection = mysql.connector.connect(
        host = os.getenv('DB_HOST'),
        user = os.getenv('DB_USER'),
        password = os.getenv('DB_PASSWORD'),
        database = os.getenv('DB_NAME')
    )
    return connection


def ensure_schema():
    """Ensure required columns exist on the urls table."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SHOW COLUMNS FROM urls")
        existing_columns = {row[0] for row in cursor.fetchall()}

        if "expires_at" not in existing_columns:
            cursor.execute("ALTER TABLE urls ADD COLUMN expires_at DATETIME NULL DEFAULT NULL")
        if "last_accessed_at" not in existing_columns:
            cursor.execute("ALTER TABLE urls ADD COLUMN last_accessed_at DATETIME NULL DEFAULT NULL")

        connection.commit()
    finally:
        cursor.close()
        connection.close()