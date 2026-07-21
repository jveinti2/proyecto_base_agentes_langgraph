from typing import Protocol

from langchain_core.language_models import BaseChatModel

from my_app.config import Settings


class ChatModelProvider(Protocol):
    def __init__(self, settings: Settings) -> None: ...

    def build(self) -> BaseChatModel: ...
