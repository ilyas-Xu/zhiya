from pydantic import BaseModel


class UploadedByData(BaseModel):
    role: str
    id: int


class FileUploadData(BaseModel):
    file_id: int
    file_name: str
    content_type: str
    size: int
    category: str
    storage_path: str
    uploaded_by: UploadedByData
    created_at: str


class ResumeUploadData(BaseModel):
    resume_file_id: int
    student_id: int
    file_name: str
    file_type: str
    storage_path: str
    parse_status: str
    created_at: str
