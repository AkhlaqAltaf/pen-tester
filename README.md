# Pentest Orchestrator (FastAPI + Ollama)

A FastAPI-based pentest orchestrator that:
- Accepts a single URL or a list of URLs
- Runs multiple scanners concurrently (nmap, nikto, gobuster, sqlmap, whatweb, etc.)
- Auto-checks and installs missing tools on Debian/WSL
- Manages dependencies between tools (e.g., resolve IP before nmap)
- Saves per-tool logs and artifacts per job
- Analyzes logs with a local Ollama model and generates a PDF report
- Provides a simple web UI with live progress via WebSocket

## Quick start

1) Ensure WSL Debian has required privileges (non-interactive apt). Start Ollama locally on Windows or WSL:

```bash
ollama serve &
```

2) Create and activate a venv, then install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3) Run the API:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000 to use the UI.

## Notes
- Auto-install uses `apt-get -y` and may require sudo. Configure passwordless sudo or run the API with required privileges in WSL.
- Gobuster wordlist `common.txt` is auto-downloaded to `data/wordlists/common.txt` if missing.
- PDF report is generated with ReportLab and downloadable per job.
- Ollama endpoint assumed at http://localhost:11434; adjust in `app/core/ai_analyzer.py` if needed.
