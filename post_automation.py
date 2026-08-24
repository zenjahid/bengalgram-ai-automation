"""
post_automation.py

Scheduled social media poster daemon.
Posts one card at a time (oldest first), alternating Facebook + Instagram.
Pauses during 3 AM–7 PM Bangladesh time (GMT+6).
"""

import os
import sys
import sqlite3
import random
import time
import logging
from pathlib import Path
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from facebook_api import FacebookPagePoster
from instagram_api import InstagramPoster
from literbox_api import LitterboxClient
from telegram_notifier import notify_error

load_dotenv()

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
DB_PATH = Path(__file__).parent / "database" / "articles.db"

POST_INTERVAL_MIN = int(os.getenv("POST_INTERVAL_MIN", "20"))
POST_INTERVAL_MAX = int(os.getenv("POST_INTERVAL_MAX", "30"))

BD_TZ = timezone(timedelta(hours=6))
QUIET_START = int(os.getenv("QUIET_START", "3"))
QUIET_END = int(os.getenv("QUIET_END", "7"))

log = logging.getLogger("post_automation")


def setup_logging() -> None:
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    fh = logging.FileHandler(LOG_DIR / f"poster_{ts}.log", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)

    logging.root.setLevel(logging.DEBUG)
    logging.root.handlers.clear()
    logging.root.addHandler(fh)
    logging.root.addHandler(ch)

    from telegram_notifier import notify_error as _ne

    class _TelegramHandler(logging.Handler):
        def emit(self, record):
            _ne(self.format(record))

    th = _TelegramHandler()
    th.setLevel(logging.WARNING)
    th.setFormatter(fmt)
    logging.root.addHandler(th)


def is_in_quiet_hours() -> bool:
    now = datetime.now(BD_TZ)
    return QUIET_START <= now.hour < QUIET_END


def get_next_postable() -> dict | None:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    row = conn.execute("""
        SELECT id, title, news_body, source, published_date, card_path
        FROM articles
        WHERE card_path IS NOT NULL AND posted = 0
        ORDER BY inserted_at ASC
        LIMIT 1
    """).fetchone()
    conn.close()
    return dict(row) if row else None


def mark_posted(article_id: str) -> None:
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("UPDATE articles SET posted = 1, posted_at = datetime('now') WHERE id = ?", (article_id,))
    conn.commit()
    conn.close()


def post_to_facebook(article: dict) -> str | None:
    page_id = os.getenv("FACEBOOK_PAGE_ID")
    token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN")
    if not page_id or not token:
        raise ValueError("Missing FACEBOOK_PAGE_ID or FACEBOOK_PAGE_ACCESS_TOKEN")

    card_path = Path(article["card_path"])
    if not card_path.exists():
        raise FileNotFoundError(f"Card file missing: {card_path}")

    title = article.get("title", "")
    news_body = article.get("news_body", "")
    source = article.get("source", "Unknown")
    date = (article.get("published_date") or "")[:10]

    caption = f"{title}\n\nFollow BengalGram (facebook.com/bengalgrambd) for more updates.\nCheck comment for more details."

    comment = news_body
    if source or date:
        comment += "\n\nSource: " + source
        if date:
            comment += f" | {date}"

    fb = FacebookPagePoster(page_id=page_id, access_token=token)
    result = fb.post_image(str(card_path), caption=caption, first_comment=comment)
    if "error" in result:
        raise RuntimeError(f"Facebook API error: {result['error']}")
    return result.get("post_id") or result.get("id")


def post_to_instagram(article: dict) -> str | None:
    ig_id = os.getenv("INSTAGRAM_PROFILE_ID")
    token = os.getenv("INSTAGEAM_ACCOUNT_ACCESS_TOKEN")
    if not ig_id or not token:
        raise ValueError("Missing INSTAGRAM_PROFILE_ID or INSTAGEAM_ACCOUNT_ACCESS_TOKEN")

    card_path = Path(article["card_path"])
    if not card_path.exists():
        raise FileNotFoundError(f"Card file missing: {card_path}")

    log.info("Uploading to Litterbox: %s", card_path)
    lb = LitterboxClient()
    image_url = lb.upload_file(str(card_path), expire_time="1h")
    log.info(f"image url is {image_url}")
    log.info("Waiting 5 min for Litterbox link to propagate...")
    time.sleep(300)

    date = (article.get("published_date") or "")[:10]
    caption = f"{article.get('news_body','')}\n\nSource: {article.get('source','Unknown')}"
    if date:
        caption += f" | {date}"

    ig = InstagramPoster(ig_user_id=ig_id, access_token=token)
    last_error = None
    for attempt in range(5):
        try:
            result = ig.post_image(image_url=image_url, caption=caption)
        except Exception as e:
            msg = str(e)
            if "2207052" in msg or "2207027" in msg:
                log.info("Instagram transient error, retry %d/5: %s", attempt + 1, e)
                time.sleep(5)
                last_error = e
                continue
            raise

        if "error" not in result and "id" in result:
            return result.get("id")
        err = result.get("error", {})
        if err.get("error_subcode") in (2207027, 2207052):
            log.info("Instagram transient error, retry %d/5", attempt + 1)
            time.sleep(5)
            continue
        raise RuntimeError(f"Instagram API error: {result}")

    raise RuntimeError(f"Instagram publish failed after 5 retries: {last_error or result}")


def process_single_post() -> None:
    if is_in_quiet_hours():
        log.debug("Quiet hours (3 AM–7 PM BD time), skipping")
        return

    article = get_next_postable()
    if not article:
        log.debug("No pending articles to post")
        return

    headline = article.get("title", "")[:60]
    log.info("Posting: %s", headline)

    errors = []

    try:
        post_id = post_to_instagram(article)
        log.info("[Instagram] Posted: %s (id=%s)", headline, post_id)
    except Exception as e:
        log.exception("[Instagram] Failed")
        notify_error(f"Post failed: {headline}\n[Instagram] {e}")
        return

    try:
        post_id = post_to_facebook(article)
        log.info("[Facebook] Posted: %s (id=%s)", headline, post_id)
    except Exception as e:
        log.exception("[Facebook] Failed")
        notify_error(f"Post failed: {headline}\n[Instagram] OK, [Facebook] {e}")
        return

    mark_posted(article["id"])
    log.info("Marked posted: %s", headline)


def run_loop() -> None:
    setup_logging()
    log.info("Post automation daemon started")
    log.info("Quiet hours: %02d:00–%02d:00 BD time", QUIET_START, QUIET_END)
    notify_error("Post daemon started — online")

    while True:
        try:
            process_single_post()
        except Exception:
            log.exception("Unexpected error in post loop")
            notify_error(f"Post automation crashed: {sys.exc_info()[1]}")

        delay = random.randint(POST_INTERVAL_MIN * 60, POST_INTERVAL_MAX * 60)
        log.info("Next post in ~%d minutes", delay // 60)
        time.sleep(delay)


if __name__ == "__main__":
    try:
        run_loop()
    except (KeyboardInterrupt, SystemExit):
        log.info("Post daemon stopped")
        notify_error("Post daemon stopped (KeyboardInterrupt/SystemExit)")
