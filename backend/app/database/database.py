
import sqlite3
from pathlib import Path


# Database location
DATABASE_PATH = Path(__file__).resolve().parent / "codedocai.db"


def get_connection():
    """Create and return a SQLite database connection."""

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """Create the documentation table if it doesn't exist."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documentation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            repository TEXT NOT NULL,

            file_path TEXT NOT NULL,

            function_name TEXT NOT NULL,

            line_number INTEGER,

            docstring TEXT NOT NULL,

            validation_result TEXT,

            verification_result TEXT,

            revision_attempts INTEGER DEFAULT 0,

            final_status TEXT,

            quality_status TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()

    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("CodeDocAI database initialized successfully!")


import json


def save_documentation(
    repository,
    file_path,
    function_name,
    line_number,
    docstring,
    validation_result,
    verification_result,
    revision_attempts,
    final_status,
    quality_status
):
    """Save generated documentation and its review results."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO documentation (
                repository,
                file_path,
                function_name,
                line_number,
                docstring,
                validation_result,
                verification_result,
                revision_attempts,
                final_status,
                quality_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            repository,
            file_path,
            function_name,
            line_number,
            docstring,
            json.dumps(validation_result),
            json.dumps(verification_result),
            revision_attempts,
            final_status,
            quality_status
        ))

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()

def get_documentation_history():
    """Retrieve all saved documentation records."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT * FROM documentation
            ORDER BY created_at DESC
        """)

        records = cursor.fetchall()

        return [dict(record) for record in records]

    finally:
        connection.close()

def get_documentation_summary(repository=None):
    """Return documentation statistics."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = """
            SELECT
                COUNT(*) AS total_functions,
                COALESCE(SUM(CASE WHEN final_status = 'approved'
                    THEN 1 ELSE 0 END), 0) AS approved_functions,

                COALESCE(SUM(CASE WHEN final_status = 'needs_revision'
                    THEN 1 ELSE 0 END), 0) AS needs_revision,
                COALESCE(AVG(json_extract(
                    verification_result, '$.quality_score'
                )), 0) AS average_quality_score
            FROM documentation
        """

        params = ()

        if repository:
            query += " WHERE repository = ?"
            params = (repository,)

        cursor.execute(query, params)

        result = cursor.fetchone()

        return dict(result)

    finally:
        connection.close()