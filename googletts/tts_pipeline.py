from typing import AsyncIterator

from .tts import GoogleTTS
from ..utils.events import VoiceAgentEvent


async def _tts_stream(
    event_stream: AsyncIterator[VoiceAgentEvent],
    tts: GoogleTTS = None,
) -> AsyncIterator[VoiceAgentEvent]:
    """
    Buffers all agent_chunk text for a turn, then synthesizes it in one
    fresh TTS stream when agent_end arrives. Avoids the 5s idle timeout.
    """
    tts = tts or GoogleTTS()
    turn_text_chunks: list[str] = []

    async for event in event_stream:
        yield event 

        if event.type == "agent_chunk":
            turn_text_chunks.append(event.text)

        elif event.type == "agent_end":
            if turn_text_chunks:
                async for audio_event in tts.synthesize_turn(turn_text_chunks):
                    yield audio_event
            turn_text_chunks = [] 