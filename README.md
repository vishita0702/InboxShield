# 🛡️ InboxShield – AI-Powered Email Protection

**Manage and protect your recruitment emails with intelligent email classification and phishing detection.**

InboxShield is an AI-powered email security application developed using Python and Flask. It helps users organize incoming emails, identify suspicious messages, detect potential phishing URLs, and manage recruitment-related emails through a simple dashboard.

## 📌 Problem Statement

After applying to multiple companies, job seekers often receive large volumes of recruitment-related emails, promotional messages, and potentially suspicious emails.

Managing these emails manually can be time-consuming and may expose users to phishing attempts.

InboxShield aims to simplify email management by automatically classifying emails and identifying potential security threats.

## ✨ Key Features

- **AI-Based Email Classification:** Categorizes emails into Recruitment, Promotional, Suspicious, and Other.
- **Risk Assessment:** Assigns risk levels to emails based on classification confidence.
- **Phishing Detection:** Identifies suspicious URLs and potential phishing indicators.
- **Gmail Integration:** Connects with Gmail using Google OAuth authentication.
- **Email Synchronization:** Fetches and analyzes emails from the connected Gmail account.
- **Duplicate Prevention:** Prevents duplicate emails during synchronization using Gmail message IDs.
- **Multi-User Authentication:** Supports individual user registration and login.
- **User Data Isolation:** Stores and retrieves emails separately for each user.
- **Analytics Dashboard:** Displays email statistics and risk distribution.
- **Logout Functionality:** Allows users to securely end their application session.

## 🧠 Machine Learning

InboxShield uses a trained machine learning classification model to categorize incoming emails.

The model was trained using a dataset containing approximately 398 email samples across four categories.

**Reported model accuracy: 93%**

Categories:
- Recruitment
- Promotional
- Suspicious
- Other

The model analyzes email subjects and message content to predict the appropriate category.

## 🔐 Security Features

- Google OAuth authentication for Gmail access.
- Password-based application authentication.
- Separate email records for individual users.
- Duplicate email prevention.
- Phishing URL detection.
- Sensitive credentials and local database files excluded from version control.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Machine Learning | Scikit-learn |
| Email Integration | Gmail API |
| Authentication | Google OAuth 2.0 |
| Data Processing | Pandas |

## 📂 Project Structure

```text
InboxShield/
│
├── app.py
├── database.py
├── gmail_service.py
├── ml_classifier.py
├── phishing_detector.py
├── campaign_detector.py
├── train_model.py
│
├── dataset.csv
├── email_model.pkl
├── requirements.txt
│
├── templates/
│   ├── index.html
│   ├── login.html
│   └── register.html
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
└── README.md
```

*The structure above represents the main project components. Folder contents may vary.*

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_LINK
```

### 2. Navigate to the Project Folder

```bash
cd InboxShield
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

Windows:

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file in the project directory.

Add the required configuration:

```env
FLASK_SECRET_KEY=your_secret_key
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:5000/oauth2callback
```

Never upload your actual `.env` file or Google credentials to GitHub.

### 7. Configure Gmail API

1. Create a Google Cloud project.
2. Enable the Gmail API.
3. Configure OAuth consent and create OAuth client credentials.
4. Add the local redirect URI:

```text
http://localhost:5000/oauth2callback
```

5. Configure the OAuth credentials locally.

### 8. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://localhost:5000
```

Register an account, log in, and connect your Gmail account.

## 📊 Model Performance

The email classification model achieved a reported accuracy of **93%** on the project's evaluation split.

The model is intended to assist with email classification and should not be treated as a guarantee that every phishing email will be detected.

## 🔒 Privacy and Data Storage

InboxShield currently runs locally.

- Email data is stored in a local SQLite database.
- Gmail authentication tokens are stored locally.
- Environment variables and sensitive credentials must not be committed to GitHub.
- Each application user has a separate email data space.

The public GitHub repository contains the source code, not users' private Gmail messages or local database.

## 🚧 Current Limitations

- The application is designed for local execution.
- Gmail synchronization requires individual Google OAuth authorization.
- Gmail OAuth synchronization has been tested with the primary connected account.
- Additional account-specific OAuth testing is still pending.
- Machine learning predictions may occasionally be incorrect.

## 🚀 Future Scope

- Improve classification using larger and more diverse email datasets.
- Enhance phishing detection.
- Expand automated email security analysis.
- Improve dashboard reporting and analytics.

## 👩‍💻 Developer

**Developed as a B.Tech Computer Science and Engineering project.**

**Project:** InboxShield – AI-Powered Email Protection

**Focus Areas:** Machine Learning | Flask | Email Security | Gmail API | Full-Stack Development
