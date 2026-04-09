import os
import asyncio
from typing import AsyncIterator
from dotenv import load_dotenv

from google.cloud import texttospeech_v1beta1 as texttospeech
from ..utils.events import TTSChunkEvent

load_dotenv()


class GoogleTTS:
    """Google Text-to-Speech V1beta1 — one fresh stream per sentence group."""

    def __init__(self):
        self.voice_id = os.getenv("TTSVOICE")
        self.language_code = os.getenv("STTLANGUAGE_CODE")
        self.sample_rate = 24000

        self._validate_tts_config()
        
        self.client = texttospeech.TextToSpeechAsyncClient()
        self._streaming_config = texttospeech.StreamingSynthesizeConfig(
            voice=texttospeech.VoiceSelectionParams(
                name=self.voice_id,
                language_code=self.language_code,
            ),
            streaming_audio_config=texttospeech.StreamingAudioConfig(
                audio_encoding=texttospeech.AudioEncoding.PCM,
                sample_rate_hertz=self.sample_rate,
            ),
            custom_pronunciations=texttospeech.CustomPronunciations(
                pronunciations=[
                    texttospeech.CustomPronunciationParams(
                        phrase="Esdiac",
                        phonetic_encoding=texttospeech.CustomPronunciationParams.PhoneticEncoding.PHONETIC_ENCODING_IPA,
                        pronunciation="ˈɛsdiːˌæk",
                    )
                ]
            ),
        )

        self._input_queue = asyncio.Queue()
        self._close_signal = asyncio.Event()

    def _validate_tts_config(self):
        required = {"voice_id": "TTSVOICE", "language_code": "STTLANGUAGE_CODE"}
        for attr, env_name in required.items():
            value = getattr(self, attr)
            if value is None or (isinstance(value, str) and not value.strip()):
                raise ValueError(f"Missing required parameter: '{attr}' (env: '{env_name}')")

    async def synthesize_turn(self, text_chunks: list[str]) -> AsyncIterator[TTSChunkEvent]:
        """Open a fresh TTS stream for this group of sentences, yield audio chunks."""
        if not text_chunks:
            return

        async def request_generator():
            yield texttospeech.StreamingSynthesizeRequest(
                streaming_config=self._streaming_config
            )
            for chunk in text_chunks:
                if chunk and chunk.strip():
                    yield texttospeech.StreamingSynthesizeRequest(
                        input=texttospeech.StreamingSynthesisInput(text=chunk)
                    )

        try:
            responses = await self.client.streaming_synthesize(request_generator())
            async for response in responses:
                if response.audio_content:
                    yield TTSChunkEvent.create(response.audio_content)
        except Exception as e:
            print(f"[GoogleTTS Error]: {e}")

    async def stop(self):
        await self._input_queue.put(None)
        self._close_signal.set()

