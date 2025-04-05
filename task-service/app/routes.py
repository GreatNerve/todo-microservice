# task-service/app/routes.py
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from typing import List
import uuid
from datetime import datetime
import requests
import json

from .models import TaskCreate, TaskOut, TaskDB, TaskUpdate, TaskStatus
from .utils import (
    tasks_collection, 
    get_current_user_id, 
    check_permission,
    DOCUMENT_SERVICE_URL
)

router = APIRouter()

@router.post("/", response_model=TaskOut)
async def create_task(
    task: TaskCreate, 
    current_user_id: str = Depends(get_current_user_id)
):
    # Check if user has permission to create task
    has_permission = await check_permission(current_user_id, "create", "task")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    task_id = str(uuid.uuid4())
    task_db = TaskDB(
        id=task_id,
        name=task.name,
        description=task.description,
        assigned_to=task.assigned_to,
        approver=task.approver,
        start_date=task.start_date,
        end_date=task.end_date,
        status=TaskStatus.PENDING,
        created_by=current_user_id,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    # Insert task to database
    tasks_collection.insert_one(task_db.dict())
    
    return task_db

@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: str, 
    current_user_id: str = Depends(get_current_user_id)
):
    # Check if user has permission to read task
    has_permission = await check_permission(current_user_id, "read", "task")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get task from database
    task = tasks_collection.find_one({"id": task_id})
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return TaskDB(**task)

@router.get("/", response_model=List[TaskOut])
async def get_tasks(
    current_user_id: str = Depends(get_current_user_id),
    assigned_to: str = None
):
    # Check if user has permission to read tasks
    has_permission = await check_permission(current_user_id, "read", "task")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Filter query
    query = {}
    if assigned_to:
        query["assigned_to"] = assigned_to
    
    # Get tasks from database
    tasks = list(tasks_collection.find(query))
    return [TaskDB(**task) for task in tasks]

@router.put("/{task_id}/complete", response_model=TaskOut)
async def complete_task(
    task_id: str, 
    file: UploadFile,
    current_user_id: str = Depends(get_current_user_id)
):
    # Check if user has permission to complete task
    has_permission = await check_permission(current_user_id, "complete", "task")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get task from database
    task = tasks_collection.find_one({"id": task_id})
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check if user is assigned to this task
    task_db = TaskDB(**task)
    if task_db.assigned_to != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this task"
        )
    
    # Upload file to document service
    try:
        files = {"file": (file.filename, file.file, file.content_type)}
        response = requests.post(
            f"{DOCUMENT_SERVICE_URL}/api/documents/upload",
            files=files,
            data={"task_id": task_id, "uploaded_by": current_user_id}
        )
        response.raise_for_status()
        document_data = response.json()
        document_id = document_data["id"]
        
        # Update task status
        tasks_collection.update_one(
            {"id": task_id},
            {
                "$set": {
                    "status": TaskStatus.COMPLETED,
                    "document_id": document_id,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        # Get updated task
        updated_task = tasks_collection.find_one({"id": task_id})
        return TaskDB(**updated_task)
    
    except requests.exceptions.RequestException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading document: {str(e)}"
        )

@router.put("/{task_id}/approve", response_model=TaskOut)
async def approve_task(
    task_id: str, 
    current_user_id: str = Depends(get_current_user_id)
):
    # Check if user has permission to approve task
    has_permission = await check_permission(current_user_id, "approve", "task")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get task from database
    task = tasks_collection.find_one({"id": task_id})
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check if user is the approver of this task
    task_db = TaskDB(**task)
    if task_db.approver != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the approver of this task"
        )
    
    # Check if task is in completed status
    if task_db.status != TaskStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task is not in completed status"
        )
    
    # Update task status
    tasks_collection.update_one(
        {"id": task_id},
        {
            "$set": {
                "status": TaskStatus.APPROVED,
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    # Get updated task
    updated_task = tasks_collection.find_one({"id": task_id})
    return TaskDB(**updated_task)

@router.put("/{task_id}/reject", response_model=TaskOut)
async def reject_task(
    task_id: str, 
    current_user_id: str = Depends(get_current_user_id)
):
    # Check if user has permission to reject task
    has_permission = await check_permission(current_user_id, "reject", "task")
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get task from database
    task = tasks_collection.find_one({"id": task_id})
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check if user is the approver of this task
    task_db = TaskDB(**task)
    if task_db.approver != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the approver of this task"
        )
    
    # Check if task is in completed status
    if task_db.status != TaskStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task is not in completed status"
        )
    
    # Update task status
    tasks_collection.update_one(
        {"id": task_id},
        {
            "$set": {
                "status": TaskStatus.REJECTED,
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    # Get updated task
    updated_task = tasks_collection.find_one({"id": task_id})
    return TaskDB(**updated_task)