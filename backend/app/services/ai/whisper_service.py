"""Speech-to-text service (Whisper)."""

import httpx
from app.core.config import settings


class WhisperService:
    """Speech-to-text using OpenAI Whisper API."""

    def __init__(self) -> None:
        """Initialize Whisper service."""
        self.api_key = settings.WHISPER_API_KEY or settings.OPENAI_API_KEY
        self.base_url = "https://api.openai.com/v1/audio"

    async def transcribe(self, audio_data: bytes, language: str = "en") -> dict:
        """
        Transcribe audio to text.

        Args:
            audio_data: Audio file bytes
            language: Language code

        Returns:
            Dict with transcript and metadata
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/transcriptions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                files={"file": ("audio.webm", audio_data, "audio/webm")},
                data={"model": "whisper-1", "language": language},
            )
            response.raise_for_status()
            return response.json()

    async def translate(self, audio_data: bytes) -> dict:
        """
        Translate audio to English text.

        Args:
            audio_data: Audio file bytes

        Returns:
            Dict with translated transcript
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/translations",
                headers={"Authorization": f"Bearer {self.api_key}"},
                files={"file": ("audio.webm", audio_data, "audio/webm")},
                data={"model": "whisper-1"},
            )
            response.raise_for_status()
            return response.json()
