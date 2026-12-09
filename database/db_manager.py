import sqlite3
from pathlib import Path

# Project ke database folder mein database file banegi
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "leo.db"


def create_tables():
    """Create the required SQLite tables."""

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        # Contacts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE
            )
        """)
        # Add phone column if it does not already exist
        cursor.execute("PRAGMA table_info(contacts)")
        columns = [column[1] for column in cursor.fetchall()]

        if "phone" not in columns:
            cursor.execute("ALTER TABLE contacts ADD COLUMN phone TEXT")

        # Activity history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                file_name TEXT,
                status TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()


def add_contact(name, email):
    """Save a contact in the database."""

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO contacts (name, email) VALUES (?, ?)",
                (name.strip(), email.strip())
            )
            conn.commit()
            print("Contact saved successfully.")
            return True

        except sqlite3.IntegrityError:
            print("This email address is already saved.")
            return False

def update_contact_phone(name, phone):
    """Add or update a saved contact's phone number."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE contacts
            SET phone = ?
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
            """,
            (phone.strip(), name.strip())
        )

        conn.commit()

        if cursor.rowcount > 0:
            print("Phone number saved successfully.")
            return True

        print("Contact not found.")
        return False


def find_contact(name):
    """Find contacts by name."""

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        search_name = name.strip()

        cursor.execute(
            """
            SELECT name, email
            FROM contacts
            WHERE LOWER(name) = LOWER(?)
               OR LOWER(name) LIKE LOWER(?)
            """,
            (search_name, search_name + "%")
        )

        return cursor.fetchall()


def log_activity(action, file_name, status):
    """Record an action in the activity history."""

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO activity_history
            (action, file_name, status)
            VALUES (?, ?, ?)
            """,
            (action, file_name, status)
        )

        conn.commit()

def get_recent_activities(limit=5):
    """Fetch the latest activities from history."""

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT action, file_name, status, timestamp
            FROM activity_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        )

        return cursor.fetchall()


if __name__ == "__main__":
    create_tables()
    name = input("Enter saved contact name: ")
    phone = input("Enter phone number with country code: ")
    update_contact_phone(name, phone)
    result = find_contact("Princi ")
    print("Contact found:", result)

    if result:
        print("Contact name:", result[0][0])
        print("Email address:", result[0][1])
    else:
        print("Contact not found")
