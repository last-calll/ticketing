from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class RAGUploadResponse(BaseModel):
    message: str
    s3_object_key: str

class RAGDocumentResponse(BaseModel):
    id: int
    s3_object_key: str
    file_name: str
    uploaded_by_staff_id: Optional[int] = None
    document_category_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
