import os
import uvicorn
import logging
from typing import AsyncIterator, Optional
from fastapi import FastAPI, HTTPException, WebSocket, Query, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import asyncio
import json

from .pipeline import run_pipeline
from .utils.events import event_to_dict
from .googlestt.stt import GoogleSTT
from .googletts.tts import GoogleTTS

app = FastAPI(title="API for speech2speech",  lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.websocket("/voiceagent")
async def websocket_endpoint(websocket: WebSocket, thread_id: str = Query(...), phone_no: str = Query(...)):
    await websocket.accept()
    await websocket.send_json({"type": "connected"})

    stt = GoogleSTT()
    tts = GoogleTTS()

    async def websocket_audio_stream() -> AsyncIterator[bytes]:
        try:
            while True:
                data = await websocket.receive_bytes()
                yield data
        except (WebSocketDisconnect, Exception):
            return 
    try:
        async for event in run_pipeline(
            audio_stream=websocket_audio_stream(),
            thread_id=thread_id,
            phone_no=phone_no,
            stt=stt,
            tts=tts
        ):
            await websocket.send_json(event_to_dict(event)) 
    except asyncio.CancelledError:
        pass      
    except Exception as e:
        err = str(e)
        await websocket.send_json({"type": "error", "message": err})
    finally:
        await stt.close()
        await tts.stop()
        try:
            await websocket.close()
        except RuntimeError:
            pass 
