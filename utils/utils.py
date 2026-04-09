import asyncio
from typing import Any, AsyncIterator, TypeVar

T = TypeVar("T")

async def merge_async_iters(*aiters: AsyncIterator[T]) -> AsyncIterator[T]:
    """
    Merge multiple event streams (STT, LLM, TTS) into a single unified stream.
    """
    queue: asyncio.Queue[Any] = asyncio.Queue()
    sentinel = object()

    async def producer(aiter: AsyncIterator[Any]) -> None:
        try:
            async for item in aiter:
                await queue.put(item)
        except Exception as e:
            await queue.put(e)
        finally:
            await queue.put(sentinel)

    async with asyncio.TaskGroup() as tg:
        for aiter in aiters:
            tg.create_task(producer(aiter))

        finished = 0
        while finished < len(aiters):
            item = await queue.get()
            if item is sentinel:
                finished += 1
            elif isinstance(item, Exception):
                raise item
            else:
                yield item