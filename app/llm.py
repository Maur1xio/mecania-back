from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from app.settings import settings


def build_llm():
    llm = ChatNVIDIA(
        base_url=settings.nim_base_url,
        model=settings.nim_model,
        api_key=settings.nim_api_key,
        temperature=settings.nim_temperature,
    )
    return llm


def build_basic_chain(system_instructions: str):
    llm = build_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_instructions),
        ("human", "{message}"),
    ])
    parser = StrOutputParser()
    return prompt | llm | parser


