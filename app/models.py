from typing import List, Optional, Dict
from pydantic import BaseModel


class JobCreate(BaseModel):
    urls: List[str]
    model: Optional[str] = "llama3"


class ToolStatus(BaseModel):
    name: str
    status: str
    log_path: Optional[str] = None
    errors: Optional[str] = None


class Finding(BaseModel):
    severity: str
    title: str
    description: str
    recommendation: Optional[str] = None


class JobStatus(BaseModel):
    job_id: str
    state: str
    targets: List[str]
    ip_map: Dict[str, str] = {}
    tools: List[ToolStatus] = []
    findings: List[Finding] = []
    artifacts: Dict[str, str] = {}
    pdf_path: Optional[str] = None
