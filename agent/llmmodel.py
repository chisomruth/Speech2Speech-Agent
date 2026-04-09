from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI

from aimodel import LLMFactory


load_dotenv()
factory = LLMFactory()

llm = ChatGoogleGenerativeAI(
    model = factory._model_name,
    project = factory._project_id,
    location = factory._location,
    vertexai = True
)