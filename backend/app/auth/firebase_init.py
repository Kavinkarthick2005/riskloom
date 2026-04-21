import firebase_admin
from firebase_admin import credentials
from app.core.config import settings

# Build credentials dict using values from settings
# The private key is unescaped to ensure proper PEM formatting
cred_dict = {
    "type": "service_account",
    "project_id": settings.FIREBASE_PROJECT_ID,
    "private_key": settings.FIREBASE_PRIVATE_KEY.replace('\\n', '\n'),
    "client_email": settings.FIREBASE_CLIENT_EMAIL,
    "token_uri": "https://oauth2.googleapis.com/token",
}

# Initialize Firebase Admin SDK once at module level
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)
