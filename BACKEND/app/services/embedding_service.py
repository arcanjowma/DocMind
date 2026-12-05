 
from typing import List
from app.infrastructure.llm_gateway import get_llm_provider

async def get_embedding(texto: str) -> List[float]:
    llm = get_llm_provider()
    return await llm.get_embedding(texto)
