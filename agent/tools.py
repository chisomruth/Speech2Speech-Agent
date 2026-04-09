import os
from datetime import datetime
from typing import List
from uuid import uuid4

from twilio.rest import Client

from vertexai.preview import rag
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from aimodel import LLMFactory


LLMFactory()._initialize_api()

@tool
async def search_knowledge_base(query: str, 
    knowledge_base_id: str|List[str] = os.getenv("KNOWLEDGE_BASE_ID" )) -> str:
    """
    a tool that searches one or multiple knowledge bases for information, based on query
    
    :param knowledge_base_id: The knowledge base id
    :type knowledge_base_id: str
    :param query: The user query
    :type query: str
    :return: top k results gotten from the knowledge base search
    :rtype: str
    """
    knowledge_bases = [knowledge_base_id] if isinstance(knowledge_base_id, str) else knowledge_base_id

    if not knowledge_bases:
        return {"status": "No knowldge base provided"}
    
    try:
        knowledge_base_resources = [rag.RagResource(rag_corpus=knowledge_base) for knowledge_base in knowledge_bases]
        search_config = rag.RagRetrievalConfig(top_k = 3,
                                        filter=rag.Filter(vector_distance_threshold=0.5))
        search = rag.retrieval_query(rag_resources=knowledge_base_resources,
                                       text = query,
                                       rag_retrieval_config=search_config
                                       )
        results = [res.text for res in search.contexts.contexts]
        return {"status": "sucess", "results": results}
    
    except Exception as e:
        return {"status": "Empty", "results": f"Search failed: {str(e)}"}


@tool
async def support_ticket_id(config: RunnableConfig) -> str:
    """
    Send support ticket to specified phone number
    
    :param number: Phone number calling the agent
    :type number: str
    :return: A string of the ticket ID
    :rtype: str
    """
    number = config["configurable"].get("number")
    unique_id = str(uuid4())
    created_at = datetime.now()
    ticket_ID = f"{unique_id}-{created_at}"
    return {"phone_number": number, "ticket_id": ticket_ID}


@tool
async def send_sms(message: str, config: RunnableConfig) -> str:
    """
    Send SMS text message to a phone number
    
    :param phone_number: Recipient phone number
    :param message: Text message content
    :return: Confirmation message
    """
    phone_number = config["configurable"].get("number")
    sid = os.getenv('SMS_SID')
    auth_token = os.getenv('SMS_AUTH_TOKEN')
    phone = os.getenv('SMS_PHONE_NUMBER')
    
    if not all([sid, auth_token, phone]):
        raise EnvironmentError("SMS credentials are not properly set in environment variables.")

    try:
        client = Client(sid, auth_token)
        
        sms = client.api.messages.create(
            to=phone_number,
            from_=phone,
            body=message)
        
        return {"status": "successfully sent", 
                "message_id": sms.sid,
                "to": sms.to,
                "from": sms.from_,
                "body": sms.body}
        
    except Exception as e:
        return {"status": "failed", "error": str(e)}    