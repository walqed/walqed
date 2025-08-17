import argparse
import json
import os
import time
from typing import Optional

import requests


GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v20.0")
BASE_GRAPH_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


def create_reel_container(
    ig_user_id: str,
    access_token: str,
    video_url: str,
    caption: Optional[str] = None,
    cover_url: Optional[str] = None,
    share_to_feed: bool = False,
) -> str:
    url = f"{BASE_GRAPH_URL}/{ig_user_id}/media"
    payload = {
        "media_type": "REELS",
        "video_url": video_url,
        "share_to_feed": "true" if share_to_feed else "false",
        "access_token": access_token,
    }
    if caption:
        payload["caption"] = caption
    if cover_url:
        payload["cover_url"] = cover_url

    response = requests.post(url, data=payload, timeout=120)
    _raise_for_graph_error(response)
    data = response.json()
    creation_id = data.get("id")
    if not creation_id:
        raise RuntimeError(f"No creation_id returned. Response: {data}")
    return creation_id


def wait_until_finished(
    creation_id: str,
    access_token: str,
    poll_interval_seconds: float = 5.0,
    timeout_seconds: float = 600.0,
) -> None:
    url = f"{BASE_GRAPH_URL}/{creation_id}"
    params = {
        "fields": "status_code",
        "access_token": access_token,
    }
    start_time = time.time()
    while True:
        response = requests.get(url, params=params, timeout=60)
        _raise_for_graph_error(response)
        status_code = response.json().get("status_code")
        if status_code == "FINISHED":
            return
        if status_code == "ERROR":
            raise RuntimeError("Video processing failed with status_code=ERROR")

        if (time.time() - start_time) > timeout_seconds:
            raise TimeoutError(
                f"Timed out waiting for processing. Last status_code={status_code}"
            )
        time.sleep(poll_interval_seconds)


def publish_media(ig_user_id: str, access_token: str, creation_id: str) -> str:
    url = f"{BASE_GRAPH_URL}/{ig_user_id}/media_publish"
    payload = {
        "creation_id": creation_id,
        "access_token": access_token,
    }
    response = requests.post(url, data=payload, timeout=120)
    _raise_for_graph_error(response)
    media_id = response.json().get("id")
    if not media_id:
        raise RuntimeError(
            f"No media_id returned after publish. Response: {response.json()}"
        )
    return media_id


def get_permalink(media_id: str, access_token: str) -> str:
    url = f"{BASE_GRAPH_URL}/{media_id}"
    params = {
        "fields": "permalink",
        "access_token": access_token,
    }
    response = requests.get(url, params=params, timeout=60)
    _raise_for_graph_error(response)
    permalink = response.json().get("permalink")
    if not permalink:
        raise RuntimeError(
            f"No permalink returned for media_id={media_id}. Response: {response.json()}"
        )
    return permalink


def _raise_for_graph_error(response: requests.Response) -> None:
    try:
        response.raise_for_status()
    except requests.HTTPError:
        try:
            payload = response.json()
        except Exception:
            payload = {"raw_text": response.text}
        raise RuntimeError(f"Graph API error: {json.dumps(payload, ensure_ascii=False)}")


def _get_arg_or_env(value: Optional[str], env_key: str, required_name: str) -> str:
    if value:
        return value
    env_val = os.getenv(env_key)
    if env_val:
        return env_val
    raise SystemExit(
        f"Missing required {required_name}. Pass as CLI arg or set env var {env_key}."
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Publish a Reel to Instagram via the official Graph API. "
            "Note: video_url must be publicly accessible (e.g. S3, CDN)."
        )
    )
    parser.add_argument("--ig-user-id", dest="ig_user_id")
    parser.add_argument("--access-token", dest="access_token")
    parser.add_argument("--video-url", dest="video_url")
    parser.add_argument("--caption", dest="caption", default=None)
    parser.add_argument("--cover-url", dest="cover_url", default=None)
    parser.add_argument(
        "--share-to-feed",
        dest="share_to_feed",
        action="store_true",
        help="Also share the Reel to the feed.",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=float(os.getenv("POLL_INTERVAL_SECONDS", 5.0)),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=float(os.getenv("PROCESSING_TIMEOUT_SECONDS", 600.0)),
    )
    parser.add_argument(
        "--out",
        dest="out_path",
        default=os.getenv("OUT_PATH", "permalinks.jsonl"),
        help="File to append results as JSON lines.",
    )

    args = parser.parse_args()

    ig_user_id = _get_arg_or_env(args.ig_user_id, "IG_USER_ID", "--ig-user-id")
    access_token = _get_arg_or_env(args.access_token, "IG_ACCESS_TOKEN", "--access-token")
    video_url = _get_arg_or_env(args.video_url, "IG_VIDEO_URL", "--video-url")

    creation_id = create_reel_container(
        ig_user_id=ig_user_id,
        access_token=access_token,
        video_url=video_url,
        caption=args.caption,
        cover_url=args.cover_url,
        share_to_feed=args.share_to_feed,
    )

    wait_until_finished(
        creation_id=creation_id,
        access_token=access_token,
        poll_interval_seconds=args.poll_interval,
        timeout_seconds=args.timeout,
    )

    media_id = publish_media(
        ig_user_id=ig_user_id, access_token=access_token, creation_id=creation_id
    )

    permalink = get_permalink(media_id=media_id, access_token=access_token)

    result = {
        "media_id": media_id,
        "permalink": permalink,
        "timestamp": int(time.time()),
    }
    print(json.dumps(result, ensure_ascii=False))

    try:
        with open(args.out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")
    except Exception:
        pass


if __name__ == "__main__":
    main()