
from flask import (
    Flask, jsonify, request, render_template,
    redirect, session
)
from flask_cors import CORS
from functools import wraps
from dotenv import load_dotenv
import os
import sqlite3
import json

import database
import ml_classifier
import campaign_detector
import phishing_detector
import gmail_service


load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing from .env")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)

CORS(app)

database.initialize_database()


# ==========================================
# DATABASE HELPERS
# ==========================================

def get_user_emails():

    user_id = session["user_id"]

    conn = database.get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM emails
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,))

    emails = cursor.fetchall()

    conn.close()

    return emails


def get_user_email_activity():

    user_id = session["user_id"]

    conn = database.get_connection()
    cursor = conn.cursor()

    periods = {
        "last_15_minutes": "-15 minutes",
        "last_hour": "-1 hour",
        "last_24_hours": "-24 hours"
    }

    activity = {}

    for key, period in periods.items():

        cursor.execute("""
            SELECT COUNT(*)
            FROM emails
            WHERE user_id = ?
            AND received_at >= datetime('now', ?)
        """, (user_id, period))

        activity[key] = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM emails
        WHERE user_id = ?
        AND received_at >= datetime('now', '-8 days')
        AND received_at < datetime('now', '-24 hours')
    """, (user_id,))

    historical_total = cursor.fetchone()[0]

    activity["daily_average"] = historical_total / 7

    cursor.execute("""
        SELECT sender, COUNT(*) AS total
        FROM emails
        WHERE user_id = ?
        AND received_at >= datetime('now', '-24 hours')
        GROUP BY sender
        HAVING COUNT(*) >= 5
    """, (user_id,))

    activity["repeated_senders"] = cursor.fetchall()

    conn.close()

    return activity


def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect("/login")

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# USER REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            return "All fields are required!", 400

        if len(password) < 8:
            return "Password must contain at least 8 characters.", 400

        success = database.register_user(
            name,
            email,
            password
        )

        if success:
            return redirect("/login")

        return "Email already registered!", 409

    return render_template("register.html")


# ==========================================
# USER LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = database.verify_user(email, password)

        if user:

            session.clear()

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect("/")

        return "Invalid email or password!", 401

    return render_template("login.html")


# ==========================================
# USER LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
@login_required
def home():

    return render_template("index.html")


# ==========================================
# GMAIL CONNECTION
# ==========================================

@app.route("/connect-gmail")
@login_required
def connect_gmail():

    authorization_url, state, code_verifier = (
        gmail_service.get_authorization_url(
            session["user_id"]
        )
    )

    session["oauth_state"] = state
    session["code_verifier"] = code_verifier

    return redirect(authorization_url)


@app.route("/oauth2callback")
@login_required
def oauth_callback():

    state = session.get("oauth_state")
    code_verifier = session.get("code_verifier")

    if not state or not code_verifier:
        return "Authentication session expired. Please connect Gmail again.", 400

    try:

        gmail_service.save_credentials(
            request.url,
            state,
            code_verifier,
            session["user_id"]
        )

        session.pop("oauth_state", None)
        session.pop("code_verifier", None)

        return redirect("/?gmail_connected=true")

    except Exception:

        import traceback
        traceback.print_exc()

        return "Gmail authentication failed. Check VS Code terminal.", 400


# ==========================================
# GMAIL SYNCHRONIZATION
# ==========================================

@app.route("/sync-gmail")
@login_required
def sync_gmail():

    try:

        emails = gmail_service.fetch_recent_emails(
            user_id=session["user_id"],
            max_results=20
        )

        if not emails:

            return jsonify({
                "message": "No Gmail emails found.",
                "synced": 0,
                "duplicates_skipped": 0
            })

        synced = 0
        duplicates_skipped = 0

        for email in emails:

            gmail_message_id = email.get("gmail_message_id")

            sender = email.get("sender", "")
            subject = email.get("subject", "")
            body = email.get("body", "")

            if not gmail_message_id or not sender or not subject:
                continue

            category, risk_level, confidence = (
                ml_classifier.classify_email(
                    sender,
                    subject,
                    body
                )
            )

            phishing_result = (
                phishing_detector.detect_phishing_urls(body)
            )

            if phishing_result["detected"]:
                risk_level = "High"

            saved = database.add_email(
                sender,
                subject,
                body,
                category,
                risk_level,
                confidence,
                phishing_result["detected"],
                phishing_result["suspicious_urls"],
                phishing_result["reasons"],
                gmail_message_id=gmail_message_id,
                user_id=session["user_id"]
            )

            if saved:
                synced += 1
            else:
                duplicates_skipped += 1

        return jsonify({
            "message": "Gmail synchronization completed!",
            "synced": synced,
            "duplicates_skipped": duplicates_skipped
        })

    except Exception as error:

        print("Gmail sync error:", error)

        return jsonify({
            "error": "Unable to sync Gmail."
        }), 500


# ==========================================
# GET USER EMAILS
# ==========================================

@app.route("/api/emails", methods=["GET"])
@login_required
def get_emails():

    emails = get_user_emails()

    result = []

    for email in emails:

        result.append({

            "id": email["id"],
            "sender": email["sender"],
            "subject": email["subject"],
            "body": email["body"],
            "category": email["category"],
            "risk_level": email["risk_level"],
            "confidence": email["confidence"],
            "received_at": email["received_at"],

            "phishing_detected": bool(
                email["phishing_detected"]
            ),

            "suspicious_urls": json.loads(
                email["suspicious_urls"] or "[]"
            ),

            "phishing_reasons": json.loads(
                email["phishing_reasons"] or "[]"
            )

        })

    return jsonify(result)


# ==========================================
# ADD NEW EMAIL
# ==========================================

@app.route("/api/emails", methods=["POST"])
@login_required
def add_new_email():

    data = request.get_json(silent=True) or {}

    sender = data.get("sender")
    subject = data.get("subject")
    body = data.get("body", "")

    if not sender or not subject:
        return jsonify({
            "error": "Sender and subject are required"
        }), 400

    category, risk_level, confidence = (
        ml_classifier.classify_email(
            sender,
            subject,
            body
        )
    )

    phishing_result = phishing_detector.detect_phishing_urls(
        body
    )

    if phishing_result["detected"]:
        risk_level = "High"

    database.add_email(
        sender,
        subject,
        body,
        category,
        risk_level,
        confidence,
        phishing_result["detected"],
        phishing_result["suspicious_urls"],
        phishing_result["reasons"],
        user_id=session["user_id"]
    )

    return jsonify({

        "message": "Email analyzed successfully!",
        "category": category,
        "risk_level": risk_level,
        "confidence": confidence,
        "phishing_detected": phishing_result["detected"],
        "suspicious_urls": phishing_result["suspicious_urls"],
        "phishing_reasons": phishing_result["reasons"]

    }), 201


# ==========================================
# DASHBOARD STATISTICS
# ==========================================

@app.route("/api/stats")
@login_required
def get_stats():

    emails = get_user_emails()

    total = len(emails)

    high = sum(
        1 for e in emails
        if e["risk_level"] == "High"
    )

    medium = sum(
        1 for e in emails
        if e["risk_level"] == "Medium"
    )

    low = sum(
        1 for e in emails
        if e["risk_level"] == "Low"
    )

    recruitment = sum(
        1 for e in emails
        if e["category"] == "Recruitment"
    )

    suspicious = sum(
        1 for e in emails
        if e["category"] == "Suspicious"
    )

    promotional = sum(
        1 for e in emails
        if e["category"] == "Promotional"
    )

    other = sum(
        1 for e in emails
        if e["category"] == "Other"
    )

    return jsonify({

        "total_emails": total,
        "suspicious_emails": high + medium,
        "high_risk": high,
        "medium_risk": medium,
        "safe_emails": low,

        "categories": {
            "Recruitment": recruitment,
            "Suspicious": suspicious,
            "Promotional": promotional,
            "Other": other
        },

        "risk_distribution": {
            "High": high,
            "Medium": medium,
            "Low": low
        }

    })


# ==========================================
# EMAIL FLOOD DETECTION
# ==========================================

@app.route("/api/flood-detection")
@login_required
def flood_detection():

    activity = get_user_email_activity()

    alerts = []

    if activity["last_15_minutes"] >= 5:
        alerts.append("Sudden email burst detected!")

    if activity["last_hour"] >= 12:
        alerts.append("High email activity detected within one hour!")

    if activity["last_24_hours"] >= 30:
        alerts.append("Unusually high daily email volume detected!")

    adaptive_limit = max(
        30,
        activity["daily_average"] * 2.5
    )

    if activity["last_24_hours"] > adaptive_limit:

        alerts.append(
            "Email volume is significantly above historical activity!"
        )

    for sender in activity["repeated_senders"]:

        alerts.append(
            f"Repeated emails from {sender['sender']}: "
            f"{sender['total']} emails in 24 hours."
        )

    return jsonify({

        "flood_detected": len(alerts) > 0,

        "activity": {
            "last_15_minutes": activity["last_15_minutes"],
            "last_hour": activity["last_hour"],
            "last_24_hours": activity["last_24_hours"],
            "daily_average": activity["daily_average"]
        },

        "alerts": alerts

    })


# ==========================================
# CAMPAIGN DETECTION
# ==========================================

@app.route("/api/campaign-detection")
@login_required
def campaign_detection():

    user_id = session["user_id"]

    conn = database.get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, sender, subject, body, received_at
        FROM emails
        WHERE user_id = ?
        AND received_at >= datetime('now', '-7 days')
        ORDER BY received_at DESC
    """, (user_id,))

    emails = cursor.fetchall()

    conn.close()

    campaigns = campaign_detector.detect_campaigns(emails)

    return jsonify({

        "total_emails_analysed": len(emails),
        "campaigns_detected": len(campaigns),
        "campaigns": campaigns

    })


# ==========================================
# APPLICATION START
# ==========================================

if __name__ == "__main__":

    app.run(debug=True)
