"""Thin wrapper around the Instagram Graph API calls we need."""
import httpx

from . import config


async def send_private_reply(client: httpx.AsyncClient, comment_id: str, text: str) -> None:
    """Send a DM to the person who commented (allowed once per comment, within 7 days)."""
    ig_id = config.get("IG_USER_ID")
    r = await client.post(
        f"{config.graph_base()}/{ig_id}/messages",
        params={"access_token": config.get("ACCESS_TOKEN")},
        json={"recipient": {"comment_id": comment_id}, "message": {"text": text}},
    )
    r.raise_for_status()


async def reply_to_comment(client: httpx.AsyncClient, comment_id: str, text: str) -> None:
    r = await client.post(
        f"{config.graph_base()}/{comment_id}/replies",
        params={"access_token": config.get("ACCESS_TOKEN")},
        data={"message": text},
    )
    r.raise_for_status()
