from .googlestt.stt import GoogleSTT
from .googletts.tts import GoogleTTS
from .googlestt.stt_pipeline import _stt_stream
from .agent.agent_pipeline import _agent_stream
from .googletts.tts_pipeline import _tts_stream

async def run_pipeline(audio_stream, thread_id, phone_no, stt=GoogleSTT, tts=GoogleTTS):
    stt_events = _stt_stream(audio_stream, stt=stt)
    agent_events = _agent_stream(stt_events, thread_id=thread_id, phone_no=phone_no)
    tts_events = _tts_stream(agent_events, tts=tts)
    async for event in tts_events:
        yield event
