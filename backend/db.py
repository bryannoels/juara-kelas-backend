import hashlib
import os

import firebase_admin
from firebase_admin import credentials, firestore

from config import FIRESTORE_DB, SERVICE_ACCOUNT_PATH

if not firebase_admin._apps:
    service_account_path = (
        str(SERVICE_ACCOUNT_PATH) if SERVICE_ACCOUNT_PATH else ""
    )

    if service_account_path and os.path.isfile(service_account_path):
        cred = credentials.Certificate(service_account_path)
        firebase_admin.initialize_app(cred)
    else:
        # Cloud Run automatically provides Application Default Credentials.
        firebase_admin.initialize_app()

db = firestore.client(database_id=FIRESTORE_DB)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()