import sqlite3
import json

from werkzeug.security import generate_password_hash, check_password_hash

def get_connection():
    conn = sqlite3.connect("inboxshield.db")
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            subject TEXT NOT NULL,
            body TEXT,
            category TEXT,
            risk_level TEXT,
            received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("PRAGMA table_info(emails)")
    columns = [column[1] for column in cursor.fetchall()]

    migrations = {
        "confidence": "REAL",
        "phishing_detected": "INTEGER DEFAULT 0",
        "suspicious_urls": "TEXT",
        "phishing_reasons": "TEXT",
        "gmail_message_id": "TEXT",
        "user_id": "INTEGER REFERENCES users(id)"
    }

    # Add missing columns first
    for column, data_type in migrations.items():

        if column not in columns:

            cursor.execute(
                f"ALTER TABLE emails ADD COLUMN {column} {data_type}"
            )

    # Create unique index after adding the column

    cursor.execute("""
    DROP INDEX IF EXISTS unique_gmail_message_id
    """)
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        unique_user_gmail_message_id
        ON emails(user_id,gmail_message_id)
        WHERE gmail_message_id IS NOT NULL
        AND user_id IS NOT NULL
    """)

    # Assign existing emails to the only registered user
    cursor.execute("""
        UPDATE emails
        SET user_id = (SELECT id FROM users LIMIT 1)
        WHERE user_id IS NULL
        AND (SELECT COUNT(*) FROM users) = 1
    """)

    conn.commit()
    conn.close()


def add_email(
    sender,
    subject,
    body,
    category="Unclassified",
    risk_level="Unknown",
    confidence=None,
    phishing_detected=False,
    suspicious_urls=None,
    phishing_reasons=None,
    gmail_message_id=None,
    user_id=None
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO emails (
            sender,
            subject,
            body,
            category,
            risk_level,
            confidence,
            phishing_detected,
            suspicious_urls,
            phishing_reasons,
            gmail_message_id,
            user_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?,?)
    """, (
        sender,
        subject,
        body,
        category,
        risk_level,
        confidence,
        1 if phishing_detected else 0,
        json.dumps(suspicious_urls or []),
        json.dumps(phishing_reasons or []),
        gmail_message_id,
        user_id
    ))

    saved = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return saved


def get_all_emails():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM emails ORDER BY id DESC")

    emails = cursor.fetchall()

    conn.close()

    return emails


def get_recent_email_activity():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM emails
        WHERE received_at >= datetime('now', '-10 minutes')
    """)

    total = cursor.fetchone()[0]

    cursor.execute("""
        SELECT sender, COUNT(*) as count
        FROM emails
        WHERE received_at >= datetime('now', '-10 minutes')
        GROUP BY sender
        HAVING COUNT(*) >= 3
    """)

    repeated_senders = cursor.fetchall()

    conn.close()

    return total, repeated_senders


def get_email_activity():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*) FROM emails
        WHERE received_at >= datetime('now', '-15 minutes')
    """)

    last_15_minutes = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM emails
        WHERE received_at >= datetime('now', '-1 hour')
    """)

    last_hour = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM emails
        WHERE received_at >= datetime('now', '-24 hours')
    """)

    last_24_hours = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM emails
        WHERE received_at >= datetime('now', '-8 days')
        AND received_at < datetime('now', '-24 hours')
    """)

    historical_total = cursor.fetchone()[0]

    daily_average = historical_total / 7

    cursor.execute("""
        SELECT sender, COUNT(*) AS total
        FROM emails
        WHERE received_at >= datetime('now', '-24 hours')
        GROUP BY sender
        HAVING COUNT(*) >= 5
    """)

    repeated_senders = cursor.fetchall()

    conn.close()

    return {
        "last_15_minutes": last_15_minutes,
        "last_hour": last_hour,
        "last_24_hours": last_24_hours,
        "daily_average": round(daily_average, 2),
        "repeated_senders": repeated_senders
    }


def get_recent_campaign_emails():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, sender, subject, body, received_at
        FROM emails
        WHERE received_at >= datetime('now', '-7 days')
        ORDER BY received_at DESC
    """)

    emails = cursor.fetchall()

    conn.close()

    return emails

def register_user(name, email, password):

    conn = get_connection()
    cursor = conn.cursor()

    hashed_password = generate_password_hash(password)

    try:
        cursor.execute("""
            INSERT INTO users (name, email, password)
            VALUES (?, ?, ?)
        """, (name, email, hashed_password))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()

def verify_user(email, password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    )

    user = cursor.fetchone()

    conn.close()

    if user and check_password_hash(user["password"], password):
        return user

    return None