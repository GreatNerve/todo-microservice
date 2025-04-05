# auth-service/app/utils.py
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pymongo import MongoClient
from .models import UserDB, TokenData, UserRole, Permission

# to get a string like this run:
# openssl rand -hex 32
SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# MongoDB connection
client = MongoClient("mongodb://mongodb:27017/")
db = client["todo_app"]
users_collection = db["users"]

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def get_user(email: str):
    user_data = users_collection.find_one({"email": email})
    if user_data:
        return UserDB(**user_data)
    return None

def authenticate_user(email: str, password: str):
    user = get_user(email)
    if not user:
        return False
    if not verify_password(password, user.password):
        return False
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        token_data = TokenData(user_id=user_id)
    except JWTError:
        raise credentials_exception
    
    user = users_collection.find_one({"id": token_data.user_id})
    if user is None:
        raise credentials_exception
    
    return UserDB(**user)

def check_permission(user_id: str, action: str, resource: str) -> bool:
    user = users_collection.find_one({"id": user_id})
    if not user:
        return False
    
    # Convert to UserDB object
    user = UserDB(**user)
    
    # Admin has all permissions
    if user.role == UserRole.ADMIN:
        return True
    
    # Define role-based permissions
    permissions = {
        UserRole.USER: [
            Permission(action="read", resource="task"),
            Permission(action="update", resource="task"),
            Permission(action="complete", resource="task"),
            Permission(action="upload", resource="document")
        ],
        UserRole.ADMIN: [
            Permission(action="create", resource="task"),
            Permission(action="read", resource="task"),
            Permission(action="update", resource="task"),
            Permission(action="approve", resource="task"),
            Permission(action="reject", resource="task"),
            Permission(action="delete", resource="task"),
            Permission(action="upload", resource="document")
        ]
    }
    
    # Check if the requested permission is in the user's role permissions
    for permission in permissions.get(user.role, []):
        if permission.action == action and permission.resource == resource:
            return True
    
    return False