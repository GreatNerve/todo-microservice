# document-service/app/routes.py
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Form
from typing import List
import os
import uuid
from datetime import datetime
import shutil

from .models import DocumentCreate, DocumentOut, DocumentDB
from .utils import (
    documents_collection, 
    get_current_user_id, 
    check_permission,
    UPLOAD_DIR
)

router = APIRouter()

@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    task_id: str = Form(...),
    uploaded_by: str = Form(...)
):
    # Check if user has permission to upload document
    has_permission = await check_permission(uploaded_by, "upload", "document")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Generate unique file name
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_location = os.path.join(UPLOAD_DIR, unique_filename)
    
    # Save file
    try:
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error saving file: {str(e)}"
        )
    finally:
        file.file.close()
    
    # Create document record
    document_id = str(uuid.uuid4())
    document_db = DocumentDB(
        id=document_id,
        task_id=task_id,
        file_name=file.filename,
        file_path=file_location,
        file_type=file.content_type,
        uploaded_by=uploaded_by,
        uploaded_at=datetime.utcnow()
    )
    
    # Insert document to database
    documents_collection.insert_one(document_db.dict())
    
    return document_db

@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    # Check if user has permission to read document
    has_permission = await check_permission(current_user_id, "read", "document")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get document from database
    document = documents_collection.find_one({"id": document_id})
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return DocumentDB(**document)

@router.get("/task/{task_id}", response_model=List[DocumentOut])
async def get_documents_by_task(
    task_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    # Check if user has permission to read document
    has_permission = await check_permission(current_user_id, "read", "document")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get documents from database
    documents = list(documents_collection.find({"task_id": task_id}))
    return [DocumentDB(**document) for document in documents]