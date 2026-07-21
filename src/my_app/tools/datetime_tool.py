from datetime import datetime, timezone

from langchain_core.tools import tool


@tool
def current_datetime() -> str:
    """Devuelve la fecha y hora actual en UTC en formato ISO 8601."""
    return datetime.now(timezone.utc).isoformat()
