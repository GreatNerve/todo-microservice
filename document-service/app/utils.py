# document-service/app/utils.py
import os
import uuid
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import requests
from pymongo import MongoClient

# Directory to store uploaded files
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/app/uploads")

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_DIR, exist_ok=True)

# MongoDB connection
client = MongoClient("mongodb://mongodb:27017/")
db = client["todo_app"]
documents_collection = db["documents"]

# Auth service URL
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL", "http://auth-service:8001")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")

async def get_current_user_id(token: str = Depends(oauth2_scheme)):
    try:
        # Call auth service to validate token and get user_id
        response = requests.get(
            f"{AUTH_SERVICE_URL}/api/auth/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        response.raise_for_status()
        user_data = response.json()
        return user_data["id"]
    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def check_permission(user_id: str, action: str, resource: str):
    try:
        # Call auth service to check permission
        response = requests.post(
            f"{AUTH_SERVICE_URL}/api/auth/check-permission",
            json={
                "user_id": user_id,
                "action": action,
                "resource": resource
            }
        )
        response.raise_for_status()
        result = response.json()
        return result["has_permission"]
    except requests.exceptions.RequestException:
        return False