from typing import AsyncIterator

from .stt import GoogleSTT

from ..utils.events import VoiceAgentEvent



async def _stt_stream(
    audio_stream: AsyncIterator[bytes], stt: GoogleSTT = None 
) -> AsyncIterator[VoiceAgentEvent]:
    """Converts audio chunks into text."""
    stt = stt or GoogleSTT()

    async for event in stt.receive_events(audio_stream):
        yield event