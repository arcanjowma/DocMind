 
from typing import List, Dict
from openai import AsyncOpenAI
from app.config import settings
from .base import BaseLLMProvider

class DeepSeekProvider(BaseLLMProvider):
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url="https://api.deepseek.com"
        )
        self.model = "deepseek-chat"

    async def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content or ""

    async def get_embedding(self, text: str) -> List[float]:
        raise NotImplementedError("DeepSeek embeddings — implementar quando necessário")
