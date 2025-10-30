import os
from datetime import datetime
from typing import Tuple

BASE_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
JOBS_DIR = os.path.join(BASE_DATA_DIR, "jobs")
WORDLISTS_DIR = os.path.join(BASE_DATA_DIR, "wordlists")

os.makedirs(JOBS_DIR, exist_ok=True)
os.makedirs(WORDLISTS_DIR, exist_ok=True)


def ensure_job_dir(job_id: str) -> str:
    job_dir = os.path.join(JOBS_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)
    return job_dir


def tool_log_path(job_id: str, tool_name: str) -> str:
    job_dir = ensure_job_dir(job_id)
    return os.path.join(job_dir, f"{tool_name}.log")


def write_line(path: str, line: str) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.utcnow().isoformat()}] {line}\n")


def job_pdf_path(job_id: str) -> str:
    job_dir = ensure_job_dir(job_id)
    return os.path.join(job_dir, f"{job_id}.pdf")


def artifact_path(job_id: str, filename: str) -> str:
    job_dir = ensure_job_dir(job_id)
    return os.path.join(job_dir, filename)


def wordlist_common_path() -> str:
    return os.path.join(WORDLISTS_DIR, "common.txt")
