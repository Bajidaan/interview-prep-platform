"""WebSocket connection manager."""

from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    """Manages WebSocket connections for real-time communication."""

    def __init__(self) -> None:
        """Initialize connection manager."""
        # room_id -> list of connections
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, room_id: str) -> None:
        """Accept and register a WebSocket connection."""
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append(websocket)

    def disconnect(self, websocket: WebSocket, room_id: str) -> None:
        """Remove a WebSocket connection."""
        if room_id in self.active_connections:
            self.active_connections[room_id].remove(websocket)
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]

    async def send_personal(self, websocket: WebSocket, data: dict[str, Any]) -> None:
        """Send message to a specific connection."""
        await websocket.send_json(data)

    async def broadcast(self, room_id: str, data: dict[str, Any]) -> None:
        """Broadcast message to all connections in a room."""
        if room_id in self.active_connections:
            for connection in self.active_connections[room_id]:
                await connection.send_json(data)

    async def broadcast_except(
        self, room_id: str, data: dict[str, Any], exclude: WebSocket
    ) -> None:
        """Broadcast to all except one connection."""
        if room_id in self.active_connections:
            for connection in self.active_connections[room_id]:
                if connection != exclude:
                    await connection.send_json(data)
