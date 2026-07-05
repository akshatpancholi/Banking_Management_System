import os
import psycopg2
from dotenv import load_dotenv

# Load environment variables from a local .env file (not committed to GitHub)
load_dotenv()


def connect_to_database():
    try:
        connection = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            database=os.getenv("DB_NAME", "banksystemmanagement"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
        )

        print("Connected to the PostgreSQL database successfully.")
        return connection

    except Exception as error:
        print("Error connecting to the PostgreSQL database:", error)
        return None


if __name__ == "__main__":
    conn = connect_to_database()

    if conn:
        conn.close()
        print("Database connection closed.")
