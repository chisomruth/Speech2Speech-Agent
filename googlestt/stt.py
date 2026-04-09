import os
import asyncio
from typing import AsyncIterator

from google.cloud.speech_v2 import SpeechAsyncClient
from google.cloud.speech_v2.types import cloud_speech as cloud_speech_types

from ..utils.events import STTEvent, STTOutputEvent, STTChunkEvent

class GoogleSTT:
    """
    Google's Speech-to-Text V2 class. 
    """

    def __init__(self):
        """Initializes STT using the project environment"""

        self._project_id = os.getenv("PROJECT_ID")
        self._language_code = os.getenv("STTLANGUAGE_CODE")
        self._model = os.getenv("STTMODEL")

        self._validate_config()

        self._client = SpeechAsyncClient()
        self._recognizer_path = f"projects/{self._project_id}/locations/global/recognizers/_"
        
        self._recognition_config = cloud_speech_types.RecognitionConfig(
            explicit_decoding_config=cloud_speech_types.ExplicitDecodingConfig(
            encoding=cloud_speech_types.ExplicitDecodingConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=int(os.getenv("SAMPLE_RATE_HERTZ")),
            audio_channel_count=1,
                ),
            language_codes=[self._language_code],
            model=self._model
        )
        
        self._streaming_config = cloud_speech_types.StreamingRecognitionConfig(
            config=self._recognition_config,
            streaming_features=cloud_speech_types.StreamingRecognitionFeatures(
                interim_results=True 
            )
        )

        self._close_signal = asyncio.Event()

    def _validate_config(self):
        """Ensures all required environment variables are present."""
        if not self._project_id:
            raise EnvironmentError("Missing 'PROJECT_ID' in environment variables.")
        if not self._language_code:
            raise EnvironmentError("Missing 'Language code' in environment variables.")
        if not self._model:
            raise EnvironmentError("Missing 'MODEL' name in environment variables.")
        


    async def receive_events(self, audio_generator: AsyncIterator[bytes]) -> AsyncIterator[STTEvent]:
        """
        Processes audio via gRPC stream. 
        """
        async def request_generator():
            yield cloud_speech_types.StreamingRecognizeRequest(
                recognizer=self._recognizer_path,
                streaming_config=self._streaming_config
            )

            async for chunk in audio_generator:
                if self._close_signal.is_set():
                    break
                yield cloud_speech_types.StreamingRecognizeRequest(audio=chunk)

        try:
            responses = await self._client.streaming_recognize( 
                requests=request_generator()
            )
            
            async for response in responses:
                for result in response.results:
                    if not result.alternatives: 
                        continue 
                    transcript = result.alternatives[0].transcript
                    
                    if result.is_final:
                        yield STTOutputEvent.create(transcript)
                    else:
                        yield STTChunkEvent.create(transcript)
                        
        except Exception as e:
            print(f"GoogleSTT Error: {e}")

    async def close(self) -> None:
        self._close_signal.set()