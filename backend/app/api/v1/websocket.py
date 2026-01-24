"""WebSocket handlers for real-time interview."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket.connection_manager import ConnectionManager

router = APIRouter()
manager = ConnectionManager()


@router.websocket("/interview/{interview_id}")
async def interview_websocket(websocket: WebSocket, interview_id: str):
    """WebSocket endpoint for real-time interview communication."""
    await manager.connect(websocket, interview_id)
    try:
        while True:
            data = await websocket.receive_json()
            # Handle different message types
            message_type = data.get("type")

            if message_type == "audio_chunk":
                # Process audio for transcription
                pass
            elif message_type == "user_response":
                # Process user response and generate feedback
                pass
            elif message_type == "next_question":
                # Get next question
                pass

            # Broadcast to room
            await manager.broadcast(interview_id, data)

    except WebSocketDisconnect:
        manager.disconnect(websocket, interview_id)
