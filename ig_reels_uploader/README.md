Instagram Reels Uploader (Official Graph API)

This script publishes a Reel to an existing Instagram Business/Creator account via the official Instagram Graph API. It does not automate the Instagram app and does not create accounts.

Prerequisites
- An Instagram Business or Creator account connected to a Facebook Page
- A Meta app with the required permissions (instagram_content_publish) and a valid User Access Token
- The IG User ID for your account
- Your video must be accessible via a public URL (e.g., S3, CDN). The API cannot upload local files directly.

Setup

1) Create and activate a virtual environment, then install deps:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Run the script (CLI args or env vars):

```
python uploader.py \
  --ig-user-id YOUR_IG_USER_ID \
  --access-token YOUR_LONG_LIVED_ACCESS_TOKEN \
  --video-url https://your-cdn.example.com/video.mp4 \
  --caption "My first Reel from API" \
  --share-to-feed
```

Environment variable alternatives:
- IG_USER_ID
- IG_ACCESS_TOKEN
- IG_VIDEO_URL
- GRAPH_API_VERSION (default v20.0)
- POLL_INTERVAL_SECONDS (default 5)
- PROCESSING_TIMEOUT_SECONDS (default 600)
- OUT_PATH (default permalinks.jsonl)

Output
- Prints a JSON object with `media_id` and `permalink`
- Appends the same JSON line into `permalinks.jsonl`

Notes
- This is a minimal reference and may require additional review steps if your app is not in Live mode.
- Refer to the latest Instagram Graph API docs for Reels publishing parameters and permission requirements.