 
from .base import BaseLLMProvider
from .ollama_provider import OllamaProvider
from .openai_provider import OpenAIProvider
from .claude_provider import ClaudeProvider
from .deepseek_provider import DeepSeekProvider
from app.config import settings

def get_llm_provider():
    provider = settings.LLM_PROVIDER.lower()
    if provider == "ollama":
        return OllamaProvider()
    elif provider == "openai":
        return OpenAIProvider()
    elif provider == "claude":
        return ClaudeProvider()
    elif provider == "deepseek":
        return DeepSeekProvider()
    else:
        raise ValueError(f"Provedor LLM não suportado: {provider}")

__all__ = [
    "BaseLLMProvider", "OllamaProvider", "OpenAIProvider",
    "ClaudeProvider", "DeepSeekProvider", "get_llm_provider"
]
