"""
Bengalgram Automation — Main Pipeline

Orchestrates the end-to-end workflow:
  1. exa_ai_fetch_news()             — Exa AI search across 71 BD news domains
  2. openai_compatible_remove_old_news() — Cross-run semantic dedup
  3. openai_compatible_clean_articles()  — AI dedup + narrative synthesis
  4. vertex_ai_gen_card()            — Vertex AI Imagen 4:5 news poster

Usage:
    python main.py            # single run
    python main.py --daemon   # run every 2 hours
    python main.py --limit 5  # only process first 5 articles
    python main.py --verbose  # debug logging to console
"""

from exa_ai_fetch import exa_ai_fetch_news
from openai_compatible_clean import openai_compatible_clean_articles
from vertex_ai_gen import vertex_ai_gen_card
from datetime import datetime
import os
import json
import logging
import argparse
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

CARDS_DIR = Path(__file__).parent / "postcards"
LOG_DIR = Path(__file__).parent / "logs"
CARDS_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

log = logging.getLogger("bengalgram")


def setup_logging(verbose: bool = False) -> None:
    console_level = logging.DEBUG if verbose else logging.INFO
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = LOG_DIR / f"bengalgram_{ts}.log"
    err_file = LOG_DIR / "errors.log"

    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    eh = logging.FileHandler(err_file, encoding="utf-8")
    eh.setLevel(logging.ERROR)
    eh.setFormatter(fmt)

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(console_level)
    ch.setFormatter(fmt)

    logging.root.setLevel(logging.DEBUG)
    logging.root.handlers.clear()
    logging.root.addHandler(fh)
    logging.root.addHandler(eh)
    logging.root.addHandler(ch)

    from telegram_notifier import notify_error

    class TelegramHandler(logging.Handler):
        def emit(self, record):
            msg = self.format(record)
            notify_error(msg)

    th = TelegramHandler()
    th.setLevel(logging.WARNING)
    th.setFormatter(fmt)
    logging.root.addHandler(th)

    log.info("Logging to %s", log_file)


def _format_date(raw_date: str | None) -> str:
    if not raw_date:
        return datetime.now().strftime("%d %B, %Y")
    try:
        dt = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
        return dt.strftime("%d %B, %Y")
    except (ValueError, TypeError):
        return raw_date


def main() -> None:
    parser = argparse.ArgumentParser(description="Bengalgram Automation Pipeline")
    parser.add_argument("--daemon", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    setup_logging(verbose=args.verbose)

    log.info("=" * 60)
    log.info("  BENGALGRAM AUTOMATION  —  %s", datetime.now().strftime("%Y-%m-%d %H:%M"))
    log.info("=" * 60)

    # ── Step 0: Purge old articles ──────────────────────
    from database import purge_old_articles
    from pathlib import Path as _Path
    ai_retry = int(os.getenv("ANALYSIS_AI_RETRY_TIME", "30"))
    retention = int(os.getenv("NEWS_RETENTION_DAYS", "14"))
    deleted, stale_paths = purge_old_articles(retention)
    if deleted:
        log.info("Purged %d old articles (retention: %d days)", deleted, retention)
        removed = 0
        for p in stale_paths:
            card = _Path(p)
            if card.exists():
                card.unlink()
                removed += 1
        if removed:
            log.info("Deleted %d stale postcard files", removed)

    # ── Step 1: Fetch ───────────────────────────────────────
    log.info("[1/4] Fetching news from Exa AI...")
    try:
        raw = exa_ai_fetch_news()
        result_count = len(raw.get("results", []))
        log.info("  %d raw results fetched", result_count)
    except Exception:
        log.critical("Exa fetch failed")
        log.exception("Exa error details:")
        sys.exit(1)

    # ── Step 2: Remove already-processed ────────────────────
    log.info("[2/4] Filtering out already-processed news...")
    try:
        from openai_compatible_remove_old import openai_compatible_remove_old_news
        fresh = openai_compatible_remove_old_news(raw, max_retries=ai_retry)
        log.info("  %d fresh results after removing processed", len(fresh))
    except Exception:
        log.warning("  Could not filter processed, proceeding with all results")
        fresh = raw.get("results", [])

    if not fresh:
        log.info("No new articles after filtering. Exiting.")
        return

    # ── Step 3: Clean & Deduplicate ─────────────────────────
    log.info("[3/4] Cleaning & synthesizing via AI analysis...")
    try:
        articles = openai_compatible_clean_articles({"results": fresh}, max_retries=ai_retry)
        log.info("  %d articles survived cleaning", len(articles))

        from database import insert_article, update_news_body
        for a in articles:
            insert_article(a)
            update_news_body(a.get("id", a.get("url", "")), a.get("news_body", ""))
        log.debug("  Inserted + updated news_body in DB")
    except Exception:
        log.critical("AI cleaning failed")
        log.exception("Clean error details:")
        sys.exit(1)

    if not articles:
        log.warning("No articles after cleaning. Exiting.")
        return

    # ── Step 4: Generate Cards ──────────────────────────────
    articles_to_process = articles[: args.limit] if args.limit > 0 else articles
    log.info("[4/4] Generating cards for %d articles...", len(articles_to_process))

    for i, article in enumerate(articles_to_process):
        headline = article.get("title", "Untitled")
        news_body = article.get("news_body", "")
        source = article.get("source", "Unknown")
        published_date = _format_date(article.get("published_date"))
        article_id = article.get("id", article.get("url", ""))

        log.info("── %d/%d: %s", i + 1, len(articles_to_process), headline)

        safe_title = "".join(c if c.isalnum() or c in "_-" else "_" for c in headline[:40]).strip("_")
        output_path = CARDS_DIR / f"{i + 1:02d}_{safe_title}.png"

        try:
            card_path = vertex_ai_gen_card(
                headline=headline,
                news_body=news_body,
                source=source,
                date=published_date,
                output_path=str(output_path),
            )

            if card_path is None:
                log.warning("  Safety filtered, removing from DB: %s", headline)
                from database import delete_article
                delete_article(article_id)
                continue

            log.info("  Card saved: %s", card_path)

            from database import update_card_path
            update_card_path(article_id, str(card_path))
            log.debug("  Updated card_path in DB")

        except Exception:
            log.exception("  Card generation failed: %s", headline)

    from database import purge_null_card_path
    removed = purge_null_card_path()
    if removed:
        log.info("Cleaned up %d articles with no card path", removed)

    log.info("Done. Cards in %s", CARDS_DIR)


if __name__ == "__main__":
    if "--daemon" in sys.argv:
        from apscheduler.schedulers.blocking import BlockingScheduler
        setup_logging(verbose="--verbose" in sys.argv)
        log.info("Starting daemon — running every 2 hours")
        from telegram_notifier import notify_error
        notify_error("Bengalgram daemon started — online")
        main()
        scheduler = BlockingScheduler()
        scheduler.add_job(main, "interval", hours=2, id="bengalgram_pipeline")
        try:
            scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            log.info("Daemon stopped")
            from telegram_notifier import notify_error
            notify_error("Bengalgram daemon stopped (KeyboardInterrupt/SystemExit)")
    else:
        main()
