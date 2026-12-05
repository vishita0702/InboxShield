import pickle
from pathlib import Path

# Load trained ML model
MODEL_PATH = Path(__file__).resolve().parent / "email_model.pkl"

with open(MODEL_PATH, "rb") as file:
    model = pickle.load(file)


def classify_email(sender, subject, body):

    subject = str(subject or "")
    body = str(body or "")

    text = subject + " " + body

    if not text.strip():
        return "Other", "Low", 0.0

    prediction = model.predict([text])[0]

    probabilities = model.predict_proba([text])[0]

    confidence = max(probabilities)*100

    # Confidence-based risk detection
    if prediction == "Suspicious":

        if confidence >= 80:
            risk_level = "High"

        elif confidence >= 60:
            risk_level = "Medium"

        else:
            risk_level = "Low"

    else:
        risk_level = "Low"

    return prediction, risk_level, round(confidence, 2)