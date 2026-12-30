import os
import psycopg
from pathlib import Path


def get_connection(database_name: str | None = None):
    return psycopg.connect(
        host=os.getenv("TASKFLOW_DB_HOST", "127.0.0.1"),
        port=os.getenv("TASKFLOW_DB_PORT", "5432"),
        dbname=database_name or os.getenv("TASKFLOW_DB_NAME", "taskflow"),
        user=os.getenv("TASKFLOW_DB_USER", "taskflow_app"),
        password=os.environ["TASKFLOW_DB_PASSWORD"],
        connect_timeout=5
    )


def initialize_database(connection_factory=get_connection):
    schema_path = Path(__file__).with_name("schema.sql")

    schema = schema_path.read_text(encoding="utf-8")
    if not schema.strip():
        raise ValueError("Database schema is empty")
    with connection_factory() as connection:
        connection.execute(schema)


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully")
