import asyncio
import os
from io import BytesIO
from typing import Optional

import edge_tts

EDGE_VOICE = os.getenv("SUNSUNA_EDGE_VOICE", "ne-NP-HemkalaNeural")


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    new_loop = asyncio.new_event_loop()
    try:
        return new_loop.run_until_complete(coro)
    finally:
        new_loop.close()


async def _synthesize(text: str, voice: str) -> bytes:
    buffer = BytesIO()
    communicate = edge_tts.Communicate(text=text, voice=voice)
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buffer.write(chunk["data"])
    return buffer.getvalue()


def synthesize_edge_tts(text: str, voice: Optional[str] = None) -> bytes:
    return _run_async(_synthesize(text, voice or EDGE_VOICE))