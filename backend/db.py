import hashlib
import os

import firebase_admin
from firebase_admin import credentials, firestore

from config import FIRESTORE_DB, SERVICE_ACCOUNT_PATH

if not firebase_admin._apps:
    if os.path.exists(SERVICE_ACCOUNT_PATH):
        firebase_admin.initialize_app(credentials.Certificate(SERVICE_ACCOUNT_PATH))
    else:
        firebase_admin.initialize_app()  # Cloud Run uses its service account

db = firestore.client(database_id=FIRESTORE_DB)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()