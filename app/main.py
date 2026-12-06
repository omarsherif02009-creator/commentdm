import json
import logging
import secrets
from contextlib import asynccontextmanager

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates

from . import config, db, instagram
from .matching import matches
from .security import valid_signature

log = logging.getLogger("commentdm")
templates = Jinja2Templates(directory="app/templates")
basic = HTTPBasic()


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    for name in ("VERIFY_TOKEN", "APP_SECRET", "ACCESS_TOKEN", "IG_USER_ID", "DASHBOARD_PASSWORD"):
        if not config.get(name):
            log.warning("Missing environment variable: %s", name)
    yield


app = FastAPI(title="CommentDM", lifespan=lifespan)


def require_login(creds: HTTPBasicCredentials = Depends(basic)) -> None:
    password = config.get("DASHBOARD_PASSWORD")
    user_ok = secrets.compare_digest(creds.username, config.get("DASHBOARD_USER", "admin"))
    pass_ok = bool(password) and secrets.compare_digest(creds.password, password)
    if not (user_ok and pass_ok):
        raise HTTPException(401, "Wrong login", headers={"WWW-Authenticate": "Basic"})


@app.get("/health")
def health():
    return {"ok": True}


# ---- Meta webhook -----------------------------------------------------------

@app.get("/webhook")
def verify_webhook(request: Request):
    q = request.query_params
    token = config.get("VERIFY_TOKEN")
    if token and q.get("hub.mode") == "subscribe" and secrets.compare_digest(
        q.get("hub.verify_token", ""), token
    ):
        return PlainTextResponse(q.get("hub.challenge", ""))
    raise HTTPException(403, "Verification failed")


@app.post("/webhook")
async def receive_webhook(request: Request, background: BackgroundTasks):
    body = await request.body()
    if not valid_signature(
        config.get("APP_SECRET"), body, request.headers.get("X-Hub-Signature-256")
    ):
        raise HTTPException(403, "Invalid signature")
    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(400, "Bad JSON")
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") == "comments":
                background.add_task(handle_comment, change.get("value", {}))
    return {"received": True}  # answer Meta fast; the work runs in the background


async def handle_comment(value: dict) -> None:
    comment_id = value.get("id")
    text = value.get("text", "")
    media_id = (value.get("media") or {}).get("id", "")
    sender = value.get("from") or {}
    username = sender.get("username", "")

    if not comment_id or value.get("parent_id"):  # ignore replies to comments
        return
    if sender.get("id") and sender.get("id") == config.get("IG_USER_ID"):
        return  # never answer our own comments

    rule = db.find_rule(media_id)
    if not rule:
        db.add_log(comment_id, username, text, media_id, "skipped", "no rule for this post")
        return
    if not matches(text, rule["keywords"]):
        db.add_log(comment_id, username, text, media_id, "skipped", "keyword not found")
        return
    if not db.claim_comment(comment_id):
        return  # Meta delivers duplicates; handle each comment once

    problems = []
    async with httpx.AsyncClient(timeout=20) as client:
        for label, send, content in (
            ("DM", instagram.send_private_reply, rule["dm_text"]),
            ("comment reply", instagram.reply_to_comment, rule["comment_reply"]),
        ):
            if not content:
                continue
            try:
                await send(client, comment_id, content)
            except httpx.HTTPError as exc:
                problems.append(f"{label} failed: {exc}")
    db.add_log(
        comment_id, username, text, media_id,
        "error" if problems else "sent", "; ".join(problems),
    )


# ---- Dashboard --------------------------------------------------------------

@app.get("/", dependencies=[Depends(require_login)])
def dashboard(request: Request):
    return templates.TemplateResponse(
        request, "dashboard.html", {"rules": db.list_rules(), "logs": db.recent_logs()}
    )


@app.post("/rules", dependencies=[Depends(require_login)])
def create_rule(
    media_id: str = Form(...),
    keywords: str = Form(""),
    dm_text: str = Form(""),
    comment_reply: str = Form(""),
):
    db.add_rule(media_id, keywords, dm_text, comment_reply)
    return RedirectResponse("/", status_code=303)


@app.post("/rules/{rule_id}/delete", dependencies=[Depends(require_login)])
def remove_rule(rule_id: int):
    db.delete_rule(rule_id)
    return RedirectResponse("/", status_code=303)
