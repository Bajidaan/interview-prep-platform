"""Text-to-speech service."""

import httpx
from app.core.config import settings


class TTSService:
    """Text-to-speech service with multiple provider support."""

    def __init__(self, provider: str | None = None) -> None:
        """Initialize TTS service."""
        self.provider = provider or settings.TTS_PROVIDER

    async def synthesize(self, text: str, voice: str = "alloy") -> bytes:
        """
        Convert text to speech.

        Args:
            text: Text to convert
            voice: Voice to use

        Returns:
            Audio bytes
        """
        if self.provider == "openai":
            return await self._openai_tts(text, voice)
        elif self.provider == "elevenlabs":
            return await self._elevenlabs_tts(text, voice)
        else:
            raise ValueError(f"Unknown TTS provider: {self.provider}")

    async def _openai_tts(self, text: str, voice: str) -> bytes:
        """OpenAI TTS implementation."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.openai.com/v1/audio/speech",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={"model": "tts-1", "input": text, "voice": voice},
            )
            response.raise_for_status()
            return response.content

    async def _elevenlabs_tts(self, text: str, voice: str) -> bytes:
        """ElevenLabs TTS implementation."""
        # TODO: Implement ElevenLabs TTS
        raise NotImplementedError("ElevenLabs TTS not implemented yet")
