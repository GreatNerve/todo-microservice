# task-service/app/models.py
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime

class TaskStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    APPROVED = "approved"
    REJECTED = "rejected"

class TaskBase(BaseModel):
    name: str
    description: str
    assigned_to: str
    approver: str
    start_date: datetime
    end_date: datetime

class TaskCreate(TaskBase):
    pass

class TaskDB(TaskBase):
    id: str = Field(...)
    status: TaskStatus = TaskStatus.PENDING
    created_by: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    document_id: Optional[str] = None
    
    class Config:
        orm_mode = True

class TaskOut(TaskDB):
    pass

class TaskUpdate(BaseModel):
    status: TaskStatus
    document_id: Optional[str] = None