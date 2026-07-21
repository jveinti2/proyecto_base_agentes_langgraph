import pytest

from my_app.config import Settings
from my_app.infra.llm.factory import get_chat_model
from my_app.tools import TOOLS


def test_tools_no_vacio():
    assert len(TOOLS) >= 1


def test_provider_desconocido_falla():
    settings = Settings(llm_provider="inexistente")
    with pytest.raises(ValueError):
        get_chat_model(settings)
