import os
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
import base64

from dotenv import load_dotenv

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


load_dotenv()

CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

REDIRECT_URI = os.getenv(
    "GOOGLE_REDIRECT_URI",
    "http://localhost:5000/oauth2callback"
)
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]

# Individual Gmail token storage
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TOKEN_DIR = os.path.join(BASE_DIR, "gmail_tokens")

os.makedirs(TOKEN_DIR, exist_ok=True)


def get_token_file(user_id):

    return os.path.join(
        TOKEN_DIR,
        f"user_{user_id}.json"
    )


def create_flow(code_verifier=None):

    client_config = {
        "web": {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [REDIRECT_URI]
        }
    }

    flow = Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        code_verifier=code_verifier,
        autogenerate_code_verifier=True
    )

    flow.redirect_uri = REDIRECT_URI

    return flow


# =====================================
# GET AUTHORIZATION URL
# =====================================

def get_authorization_url(user_id):

    flow = create_flow()

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    return authorization_url, state, flow.code_verifier


# =====================================
# SAVE USER CREDENTIALS
# =====================================

def save_credentials(
    authorization_response,
    state,
    code_verifier,
    user_id
):

    flow = create_flow(
        code_verifier=code_verifier
    )

    flow.fetch_token(
        authorization_response=authorization_response,
        state=state
    )

    credentials = flow.credentials

    token_file = get_token_file(user_id)

    with open(token_file, "w") as token:

        token.write(credentials.to_json())


# =====================================
# GET USER GMAIL SERVICE
# =====================================

def get_gmail_service(user_id):

    token_file = get_token_file(user_id)

    if not os.path.exists(token_file):
        return None

    credentials = Credentials.from_authorized_user_file(
        token_file,
        SCOPES
    )

    if credentials.expired and credentials.refresh_token:

        credentials.refresh(Request())

        with open(token_file, "w") as token:

            token.write(credentials.to_json())

    if not credentials.valid:
        return None

    service = build(
        "gmail",
        "v1",
        credentials=credentials
    )

    return service


# =====================================
# EXTRACT EMAIL BODY
# =====================================

def get_email_body(payload):

    body = ""

    if "parts" in payload:

        for part in payload["parts"]:

            body += get_email_body(part)

    elif payload.get("body", {}).get("data"):

        data = payload["body"]["data"]

        decoded = base64.urlsafe_b64decode(
            data + "=="
        )

        body = decoded.decode(
            "utf-8",
            errors="ignore"
        )

    return body


# =====================================
# FETCH USER GMAIL EMAILS
# =====================================

def fetch_recent_emails(user_id, max_results=20):

    service = get_gmail_service(user_id)

    if service is None:
        return []

    results = service.users().messages().list(
        userId="me",
        maxResults=max_results
    ).execute()

    messages = results.get("messages", [])

    email_list = []

    for message in messages:

        email = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        headers = email["payload"].get("headers", [])

        sender = ""
        subject = ""

        for header in headers:

            if header["name"].lower() == "from":
                sender = header["value"]

            if header["name"].lower() == "subject":
                subject = header["value"]

        body = get_email_body(email["payload"])

        email_list.append({

            "gmail_message_id": email["id"],
            "sender": sender,
            "subject": subject,
            "body": body

        })

    return email_list