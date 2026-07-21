from langchain_core.language_models import BaseChatModel
from langchain_openai import AzureChatOpenAI

from my_app.config import Settings


class AzureOpenAIProvider:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def build(self) -> BaseChatModel:
        s = self._settings
        return AzureChatOpenAI(
            azure_endpoint=s.azure_openai_endpoint,
            api_key=s.azure_openai_api_key.get_secret_value(),
            api_version=s.azure_openai_api_version,
            azure_deployment=s.azure_openai_deployment,
            temperature=s.llm_temperature,
        )
