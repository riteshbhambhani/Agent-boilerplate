import os
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

router = APIRouter(tags=["stream"]) 

STREAMING_ENABLED = os.getenv("STREAMING_ENABLED", "true").lower() == "true"
STREAM_CHUNK_DELAY_MS = int(os.getenv("STREAM_CHUNK_DELAY_MS", "100"))

@router.get("/stream")
async def stream():
    if not STREAMING_ENABLED:
        raise HTTPException(status_code=503, detail="Streaming disabled")

    async def generate():
        i = 0
        while True:
            yield f"data: chunk-{i}\n\n".encode()
            i += 1
            await asyncio.sleep(STREAM_CHUNK_DELAY_MS / 1000.0)

    return StreamingResponse(generate(), media_type="text/event-stream")
