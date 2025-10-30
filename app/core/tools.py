import asyncio
import os
import socket
from typing import Dict, List, Optional, Tuple

from app.core.logging_utils import write_line, tool_log_path, wordlist_common_path


REQUIRED_TOOLS = {
    "nmap": "nmap",
    "nikto": "nikto",
    "gobuster": "gobuster",
    "sqlmap": "sqlmap",
    "whatweb": "whatweb",
}


async def _run(cmd: List[str], cwd: Optional[str] = None) -> Tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=cwd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out_b, err_b = await proc.communicate()
    return proc.returncode, out_b.decode("utf-8", errors="ignore"), err_b.decode("utf-8", errors="ignore")


async def _which(bin_name: str) -> bool:
    code, out, _ = await _run(["bash", "-lc", f"which {bin_name} || command -v {bin_name}"])
    return code == 0 and out.strip() != ""


async def _apt_install(pkgs: List[str]) -> bool:
    cmd = ["bash", "-lc", "sudo apt-get update -y && sudo apt-get install -y " + " ".join(pkgs)]
    code, _, _ = await _run(cmd)
    return code == 0


async def _download(url: str, dest: str) -> bool:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    code, _, _ = await _run(["bash", "-lc", f"curl -fsSL '{url}' -o '{dest}' || wget -qO '{dest}' '{url}'"])
    return code == 0 and os.path.exists(dest)


async def ensure_tools_ready() -> bool:
    # Map debian packages
    pkg_map: Dict[str, str] = {
        "nmap": "nmap",
        "nikto": "nikto",
        "gobuster": "gobuster",
        "sqlmap": "sqlmap",
        "whatweb": "whatweb",
    }
    missing: List[str] = []
    for tool, bin_name in REQUIRED_TOOLS.items():
        if not await _which(bin_name):
            missing.append(pkg_map[tool])
    ok = True
    if missing:
        ok = await _apt_install(missing)
    # Ensure gobuster wordlist
    wl = wordlist_common_path()
    if not os.path.exists(wl):
        # Small common list
        url = "https://raw.githubusercontent.com/daviddias/node-dirbuster/master/lists/directory-list-2.3-small.txt"
        await _download(url, wl)
    return ok


async def resolve_ip(target: str) -> Optional[str]:
    try:
        return socket.gethostbyname(target)
    except Exception:
        # Fallback via shell
        code, out, _ = await _run(["bash", "-lc", f"getent hosts {target} | awk '{'{'}print $1{'}'}' | head -n1"])
        if code == 0 and out.strip():
            return out.strip().split()[0]
        return None


async def run_nmap(job_id: str, ip: str) -> str:
    log = tool_log_path(job_id, "nmap")
    cmd = [
        "bash",
        "-lc",
        f"nmap -sV -sC -T4 -oN - {ip}"
    ]
    code, out, err = await _run(cmd)
    write_line(log, out)
    if err:
        write_line(log, err)
    return log


async def run_whatweb(job_id: str, target: str) -> str:
    log = tool_log_path(job_id, "whatweb")
    cmd = ["bash", "-lc", f"whatweb -a 3 --color=never {target}"]
    code, out, err = await _run(cmd)
    write_line(log, out)
    if err:
        write_line(log, err)
    return log


async def run_nikto(job_id: str, target: str) -> str:
    log = tool_log_path(job_id, "nikto")
    cmd = ["bash", "-lc", f"nikto -host {target} -ask no"]
    code, out, err = await _run(cmd)
    write_line(log, out)
    if err:
        write_line(log, err)
    return log


async def run_gobuster(job_id: str, target: str) -> str:
    log = tool_log_path(job_id, "gobuster")
    wl = wordlist_common_path()
    cmd = ["bash", "-lc", f"gobuster dir -u {target} -w '{wl}' -q -t 50 -o -"]
    code, out, err = await _run(cmd)
    write_line(log, out)
    if err:
        write_line(log, err)
    return log


async def run_sqlmap(job_id: str, target: str) -> str:
    log = tool_log_path(job_id, "sqlmap")
    # Depth crawl 3, threads, higher level, batch non-interactive
    cmd = [
        "bash",
        "-lc",
        (
            "sqlmap --batch --crawl=3 --threads=10 --level=5 --risk=2 "
            f"-u '{target}' --random-agent --answers='follow=N'"
        ),
    ]
    code, out, err = await _run(cmd)
    write_line(log, out)
    if err:
        write_line(log, err)
    return log
