import pandas as pd
import pickle

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix


# 1. Load dataset
data = pd.read_csv("dataset.csv")

print("\n========== DATASET INFORMATION ==========")

print("Total Emails:", len(data))

print("\nCategory Distribution:")
print(data["label"].value_counts())


# 2. Validate dataset
data = data.dropna(subset=["text", "label"])

data["text"] = data["text"].astype(str).str.strip()
data["label"] = data["label"].astype(str).str.strip()

data = data[(data["text"] != "") & (data["label"] != "")]

if data["label"].value_counts().min() < 2:
    raise ValueError("Each category must contain at least 2 emails.")

print("\nDataset Validation Completed!")


# 3. Separate input and output
X = data["text"]
y = data["label"]


# 4. Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.25,
    random_state=42,
    stratify=y
)


# 5. Create ML pipeline
model = Pipeline([

    ("tfidf", TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        ngram_range=(1, 2),
        max_features=10000,
        sublinear_tf=True
    )),

    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        C=1.0,
        random_state=42
    ))

])


# 6. Train model
model.fit(X_train, y_train)


# 7. Test model
predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)

print("\n========== MODEL PERFORMANCE ==========")

print("\nAccuracy:", round(accuracy * 100, 2), "%")

print("\nClassification Report:")

print(classification_report(
    y_test,
    predictions,
    zero_division=0
))


# 8. Confusion Matrix
print("\nConfusion Matrix:")

print(confusion_matrix(
    y_test,
    predictions,
    labels=model.classes_
))


# 9. Save trained model
with open("email_model.pkl", "wb") as file:
    pickle.dump(model, file)

print("\nModel saved successfully!")

print("\nModel Classes:", list(model.classes_))

print("\n========== TRAINING COMPLETED ==========")