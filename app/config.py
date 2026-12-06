"""All settings come from environment variables (see .env.example)."""
import os


def get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def graph_base() -> str:
    # Use https://graph.instagram.com/v21.0 if your token comes from
    # "Instagram API with Instagram Login".
    return get("GRAPH_BASE", "https://graph.facebook.com/v21.0").rstrip("/")
