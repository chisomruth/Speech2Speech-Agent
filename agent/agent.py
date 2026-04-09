import os
from dotenv import load_dotenv

from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from .tools import search_knowledge_base, support_ticket_id, send_sms

from .llmmodel import llm



load_dotenv()

base_logic = os.getenv("VOICE_AGENT_SYS_PROMPT").replace("\\n", "\n")
tts_guidelines = os.getenv("TTS_SYSTEM_PROMPT").replace("\\n", "\n")
full_system_instructions = f"{base_logic}\n\n---\n{tts_guidelines}"


memory = InMemorySaver()

agent = create_agent(
    model=llm,
    tools=[search_knowledge_base, support_ticket_id, send_sms],
    system_prompt= tts_guidelines,
    checkpointer=memory,
)




