from pydantic import BaseModel

class RAGUploadResponse(BaseModel):
    message: str
    s3_object_key: str
