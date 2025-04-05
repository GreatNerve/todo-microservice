# document-service/app/models.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class DocumentBase(BaseModel):
    task_id: str
    file_name: str
    file_path: str
    file_type: str

class DocumentCreate(DocumentBase):
    uploaded_by: str

class DocumentDB(DocumentBase):
    id: str = Field(...)
    uploaded_by: str
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        orm_mode = True

class DocumentOut(DocumentDB):
    pass