from typing import AsyncIterator

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from .agent import agent

from ..utils.events import (
    AgentChunkEvent,
    AgentEndEvent,
    ToolCallEvent,
    ToolResultEvent,
    VoiceAgentEvent
)


async def _agent_stream(
    event_stream: AsyncIterator[VoiceAgentEvent], 
    thread_id: str,
    phone_no: str 
) -> AsyncIterator[VoiceAgentEvent]:
    """
    Transform stream: Voice Events → Voice Events (with Agent Responses)

    This function takes a stream of upstream voice agent events and processes them.
    When an stt_output event arrives, it passes the transcript to the LangChain agent.
    The agent streams back its response tokens as agent_chunk events.
    Tool calls and results are also emitted as separate events.
    All other upstream events are passed through unchanged.

    The passthrough pattern ensures downstream stages (like TTS) can observe all
    events in the pipeline, not just the ones this stage produces. This enables
    features like displaying partial transcripts while the agent is thinking.

    Args:
        event_stream: An async iterator of upstream voice agent events

    Yields:
        All upstream events plus agent_chunk, tool_call, and tool_result events
    """
    async for event in event_stream:
        yield event
    
        if event.type == "stt_output":
            stream = agent.astream(
                {"messages": [HumanMessage(content=event.transcript)]},
                {"configurable": {"thread_id": thread_id, "number": phone_no}},
                stream_mode="messages",
            )
            async for message, metadata in stream:
                if isinstance(message, AIMessage):
                    #yield AgentChunkEvent.create(message.text)
                    if message.content:
                        text = message.content
                        if isinstance(text, list):
                            parts = []
                            for block in text:
                                if isinstance(block, dict):
                                    parts.append(block.get("text"))
                                elif isinstance(block, str):
                                    parts.append(block)
                                else:
                                    parts.append(getattr(block, "text", str(block)))
                            text = "".join(parts)
                        
                        if text:
                            yield AgentChunkEvent.create(text)
                    if hasattr(message, "tool_calls") and message.tool_calls:
                        for tool_call in message.tool_calls:
                            args = dict(tool_call.get("args", {}))
                            tool_name = tool_call.get("name")
                            
                            yield ToolCallEvent.create(
                                id=tool_call.get("id"),
                                name=tool_name,
                                args=args,
                            )

                if isinstance(message, ToolMessage):
                    yield ToolResultEvent.create(
                        tool_call_id=getattr(message, "tool_call_id"),
                        name=getattr(message, "name"),
                        result=str(message.content) if message.content else "",
                    )

            yield AgentEndEvent.create()