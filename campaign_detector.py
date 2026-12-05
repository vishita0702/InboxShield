import re
from difflib import SequenceMatcher


def normalize_text(text):

    text = text.lower()

    # Remove email addresses
    text = re.sub(r'\S+@\S+', '', text)

    # Remove URLs
    text = re.sub(r'https?://\S+|www\.\S+', '', text)

    # Remove special characters
    text = re.sub(r'[^a-z0-9\s]', '', text)

    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text).strip()

    return text


def calculate_similarity(text1, text2):

    text1 = normalize_text(text1)
    text2 = normalize_text(text2)

    if not text1 or not text2:
        return 0

    similarity = SequenceMatcher(
        None,
        text1,
        text2
    ).ratio()

    return similarity


def detect_campaigns(emails):

    campaigns = []

    for i in range(len(emails)):

        for j in range(i + 1, len(emails)):

            email1 = emails[i]
            email2 = emails[j]

            sender1 = email1["sender"].lower()
            sender2 = email2["sender"].lower()

            # Ignore emails from the same sender
            if sender1 == sender2:
                continue

            content1 = (
                email1["subject"] + " " +
                (email1["body"] or "")
            )

            content2 = (
                email2["subject"] + " " +
                (email2["body"] or "")
            )

            similarity = calculate_similarity(
                content1,
                content2
            )

            if similarity >= 0.60:

                campaigns.append({

                    "sender1": sender1,
                    "sender2": sender2,

                    "subject1": email1["subject"],
                    "subject2": email2["subject"],

                    "similarity": round(similarity * 100, 2)

                })

    return campaigns