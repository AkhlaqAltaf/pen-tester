import asyncio
import json
import uuid
from typing import Any, Dict, List, Optional

from app.core.logging_utils import write_line, tool_log_path, job_pdf_path, ensure_job_dir
from app.core import tools as tool_mod
from app.core.pdf_report import generate_pdf
from app.core.ai_analyzer import analyze_logs_with_ollama
from app.websocket_manager import ws_manager


class JobManager:
    def __init__(self) -> None:
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    def get_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        return self._jobs.get(job_id)

    def get_pdf_path(self, job_id: str) -> Optional[str]:
        st = self._jobs.get(job_id)
        if not st:
            return None
        return st.get("pdf_path")

    async def create_and_start_job(self, urls: List[str], model: str) -> str:
        job_id = uuid.uuid4().hex[:12]
        ensure_job_dir(job_id)
        status: Dict[str, Any] = {
            "job_id": job_id,
            "state": "running",
            "targets": urls,
            "ip_map": {},
            "tools": [],
            "findings": [],
            "artifacts": {},
            "pdf_path": None,
        }
        async with self._lock:
            self._jobs[job_id] = status
        asyncio.create_task(self._run_job(job_id, urls, model))
        return job_id

    async def _broadcast(self, job_id: str, payload: Dict[str, Any]) -> None:
        await ws_manager.broadcast(job_id, json.dumps(payload))

    async def _run_job(self, job_id: str, urls: List[str], model: str) -> None:
        try:
            # Resolve IPs first (dependency for nmap)
            ip_map: Dict[str, str] = {}
            for target in urls:
                ip = await tool_mod.resolve_ip(target.replace("http://", "").replace("https://", "").split("/")[0])
                if ip:
                    ip_map[target] = ip
            self._jobs[job_id]["ip_map"] = ip_map
            await self._broadcast(job_id, {"event": "resolved", "ip_map": ip_map})

            # Run tools concurrently per target (except nmap uses IP)
            tasks: List[asyncio.Task] = []
            for target in urls:
                # whatweb, nikto, gobuster, sqlmap can start immediately
                tasks.append(asyncio.create_task(self._run_tool(job_id, "whatweb", tool_mod.run_whatweb, target)))
                tasks.append(asyncio.create_task(self._run_tool(job_id, "nikto", tool_mod.run_nikto, target)))
                tasks.append(asyncio.create_task(self._run_tool(job_id, "gobuster", tool_mod.run_gobuster, target)))
                tasks.append(asyncio.create_task(self._run_tool(job_id, "sqlmap", tool_mod.run_sqlmap, target)))
                # nmap depends on IP
                if target in ip_map:
                    tasks.append(asyncio.create_task(self._run_tool(job_id, "nmap", tool_mod.run_nmap, ip_map[target])))
            await asyncio.gather(*tasks)

            # Aggregate logs and analyze with Ollama
            logs_concat = await self._collect_logs_concat(job_id)
            findings = await analyze_logs_with_ollama(model=model, logs_text=logs_concat)
            self._jobs[job_id]["findings"] = findings
            await self._broadcast(job_id, {"event": "ai_findings", "count": len(findings)})

            # Generate PDF
            pdf_path = job_pdf_path(job_id)
            await generate_pdf(pdf_path, job_id, urls, self._jobs[job_id]["ip_map"], findings, logs_concat)
            self._jobs[job_id]["pdf_path"] = pdf_path

            # Done
            self._jobs[job_id]["state"] = "completed"
            await self._broadcast(job_id, {"event": "completed", "pdf": True})
        except Exception as e:
            self._jobs[job_id]["state"] = "error"
            await self._broadcast(job_id, {"event": "error", "message": str(e)})

    async def _run_tool(self, job_id: str, name: str, func, arg: str) -> None:
        log_path = tool_log_path(job_id, name)
        try:
            await self._broadcast(job_id, {"event": "tool_start", "tool": name, "target": arg})
            res_path = await func(job_id, arg)
            await self._broadcast(job_id, {"event": "tool_done", "tool": name, "log": res_path})
        except Exception as e:
            write_line(log_path, f"ERROR: {e}")
            await self._broadcast(job_id, {"event": "tool_error", "tool": name, "error": str(e)})

    async def _collect_logs_concat(self, job_id: str) -> str:
        from glob import glob
        import os
        job_dir = ensure_job_dir(job_id)
        parts: List[str] = []
        for p in sorted(glob(os.path.join(job_dir, "*.log"))):
            try:
                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                    parts.append(f"===== {os.path.basename(p)} =====\n" + f.read())
            except Exception:
                pass
        return "\n\n".join(parts)


job_manager = JobManager()
