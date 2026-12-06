# CommentDM

A free, self-hostable tool that answers Instagram comments and sends a DM, with different content for each reel or post. An open-source alternative to paid comment-to-DM tools, with Arabic and English support.

## What it does

- Listens to Instagram comment webhooks from Meta.
- Per reel or post, you set: keywords, a DM message, and a public reply under the comment.
- Sends the DM only when the comment contains one of the keywords, even inside a longer sentence (for example "ممكن التفصيل" matches the keyword `تفصيل`).
- Keywords work like hashtags: separate them with spaces, commas or `#`. Arabic spelling variants (أ/إ/ا, ة/ه, diacritics) and letter case are ignored.
- Verifies Meta's webhook signature and handles each comment only once, even if Meta delivers it twice.
- Includes a small password-protected dashboard to manage reels and see recent activity.

## Quick start (local)

```bash
git clone https://github.com/<your-username>/commentdm.git
cd commentdm
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env        # then fill in the values
set -a && source .env && set +a
uvicorn app.main:app --reload
```

Open http://localhost:8000 and sign in with `DASHBOARD_USER` / `DASHBOARD_PASSWORD`.
Run the tests with `pytest`.

## Deploy

**Docker**

```bash
docker build -t commentdm .
docker run -p 8000:8000 --env-file .env -v commentdm-data:/data -e DB_PATH=/data/commentdm.db commentdm
```

**Railway**: create a project from this repo (it picks up `railway.toml` and the `Dockerfile`), add the variables from `.env.example`, and attach a volume mounted at `/data` with `DB_PATH=/data/commentdm.db` so your rules survive restarts.

Meta needs a public HTTPS URL. For local testing, use a tunnel such as ngrok or cloudflared.

## Meta setup

Meta changes its dashboard often, so the names below may differ slightly.

1. Use an Instagram **Professional** account (Business or Creator).
2. Create an app at [developers.facebook.com](https://developers.facebook.com) and add the Instagram API product.
3. Give the app these permissions: `instagram_basic`, `instagram_manage_comments`, `instagram_manage_messages`. With Facebook Login you also need `pages_show_list` and `pages_manage_metadata`, and the Instagram account must be linked to a Facebook Page.
4. Generate a long-lived access token and note your Instagram account ID. Put them in `ACCESS_TOKEN` and `IG_USER_ID`. If the token comes from "Instagram API with Instagram Login", also set `GRAPH_BASE=https://graph.instagram.com/v21.0`.
5. Copy the **App Secret** (App settings > Basic) into `APP_SECRET`.
6. In the webhook settings, set the callback URL to `https://your-domain/webhook`, and the verify token to the same value as `VERIFY_TOKEN`. Subscribe to the **comments** field.
7. Switch the app to **Live** mode, otherwise Meta only sends webhooks for comments from app roles (admins, developers, testers).

## Using it

1. Find the reel's media ID (for example from the Graph API: `GET /{ig-user-id}/media`).
2. In the dashboard, add a reel: media ID, keywords, DM message, and public reply.
3. Comment on the reel from another account to test.

Use `*` as the media ID for a rule that applies to every post without its own rule.

## Limits to know about

- Instagram allows one private reply (DM) per comment, within 7 days of the comment.
- Replies to comments are ignored, and the account's own comments are never answered.
- Your access token expires. Refresh it before it does.

## Contributing

Issues and pull requests are welcome. Please run `pytest` before opening a PR.

## License

MIT, see [LICENSE](LICENSE).
