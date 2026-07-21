from langchain_core.language_models import BaseChatModel

from my_app.config import Settings
from my_app.infra.llm.adapters.azure_openai import AzureOpenAIProvider
from my_app.infra.llm.base import ChatModelProvider

_PROVIDERS: dict[str, type[ChatModelProvider]] = {
    "azure": AzureOpenAIProvider,
}


def get_chat_model(settings: Settings) -> BaseChatModel:
    provider_cls = _PROVIDERS.get(settings.llm_provider)
    if provider_cls is None:
        raise ValueError(
            f"LLM_PROVIDER '{settings.llm_provider}' no soportado. "
            f"Disponibles: {sorted(_PROVIDERS)}"
        )
    return provider_cls(settings).build()
