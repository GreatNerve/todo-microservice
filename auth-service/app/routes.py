# auth-service/app/routes.py
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from .models import UserCreate, UserOut, Token, UserDB, PermissionCheck
from .utils import (
    authenticate_user, 
    create_access_token, 
    get_current_user, 
    get_password_hash,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    check_permission,
    users_collection
)
import uuid
from datetime import datetime

router = APIRouter()

@router.post("/register", response_model=UserOut)
async def register_user(user: UserCreate):
    # Check if user already exists
    if users_collection.find_one({"email": user.email}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    user_id = str(uuid.uuid4())
    user_db = UserDB(
        id=user_id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        password=get_password_hash(user.password),
        role=user.role,
        isVerified=False,
        created_at=datetime.utcnow()
    )
    
    # Insert user to database
    users_collection.insert_one(user_db.dict())
    
    # Return user without password
    return UserOut(
        id=user_id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        role=user.role,
        isVerified=False,
        created_at=datetime.utcnow()
    )

@router.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.id}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/users/me", response_model=UserOut)
async def read_users_me(current_user: UserDB = Depends(get_current_user)):
    return current_user

@router.post("/check-permission")
async def check_user_permission(permission_check: PermissionCheck):
    has_permission = check_permission(
        user_id=permission_check.user_id,
        action=permission_check.action,
        resource=permission_check.resource
    )
    return {"has_permission": has_permission}