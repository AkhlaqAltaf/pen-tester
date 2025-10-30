from typing import Dict, Set
from fastapi import WebSocket


class WebSocketManager:
    def __init__(self) -> None:
        self._job_clients: Dict[str, Set[WebSocket]] = {}

    async def connect(self, job_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._job_clients.setdefault(job_id, set()).add(websocket)

    def disconnect(self, job_id: str, websocket: WebSocket) -> None:
        if job_id in self._job_clients:
            self._job_clients[job_id].discard(websocket)
            if not self._job_clients[job_id]:
                del self._job_clients[job_id]

    async def broadcast(self, job_id: str, message: str) -> None:
        if job_id not in self._job_clients:
            return
        living: Set[WebSocket] = set()
        for ws in list(self._job_clients[job_id]):
            try:
                await ws.send_text(message)
                living.add(ws)
            except Exception:
                # drop dead connections
                pass
        self._job_clients[job_id] = living


ws_manager = WebSocketManager()
