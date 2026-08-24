"""
SQLite database module for Bengalgram article tracking.

Table: articles
  id              TEXT PRIMARY KEY  — article URL
  title           TEXT
  url             TEXT
  image           TEXT
  source          TEXT
  published_date  TEXT
  news_body       TEXT              — populated after OpenRouter cleaning
  card_path       TEXT              — populated after image generation
  posted          INTEGER DEFAULT 0 — set to 1 after successful publish
  inserted_at     TEXT              — auto timestamp
  posted_at       TEXT              — set when posted = 1
"""

import sqlite3
from pathlib import Path
from datetime import datetime

DB_DIR = Path(__file__).parent / "database"
DB_PATH = DB_DIR / "articles.db"


def _get_conn() -> sqlite3.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db() -> None:
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id              TEXT PRIMARY KEY,
            title           TEXT,
            url             TEXT,
            image           TEXT,
            source          TEXT,
            published_date  TEXT,
            news_body       TEXT,
            card_path       TEXT,
            posted          INTEGER DEFAULT 0,
            inserted_at     TEXT DEFAULT (datetime('now')),
            posted_at       TEXT
        )
    """)
    conn.commit()
    conn.close()


_init_db()


def insert_article(article: dict) -> None:
    conn = _get_conn()
    pub_date = article.get("published_date")
    if not pub_date:
        pub_date = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")
    conn.execute("""
        INSERT OR IGNORE INTO articles (id, title, url, image, source, published_date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        article.get("id", article.get("url", "")),
        article.get("title", ""),
        article.get("url", ""),
        article.get("image"),
        article.get("source", ""),
        pub_date,
    ))
    conn.commit()
    conn.close()


def update_card_path(article_id: str, card_path: str) -> None:
    conn = _get_conn()
    conn.execute("UPDATE articles SET card_path = ? WHERE id = ?", (card_path, article_id))
    conn.commit()
    conn.close()


def update_news_body(article_id: str, news_body: str) -> None:
    conn = _get_conn()
    conn.execute("UPDATE articles SET news_body = ? WHERE id = ?", (news_body, article_id))
    conn.commit()
    conn.close()


def mark_as_posted(article_id: str) -> None:
    conn = _get_conn()
    conn.execute(
        "UPDATE articles SET posted = 1, posted_at = datetime('now') WHERE id = ?",
        (article_id,),
    )
    conn.commit()
    conn.close()


def get_posted_entries() -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT id, title, source, news_body, posted_at FROM articles WHERE posted = 1"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_articles_with_null_body() -> list[dict]:
    """Return all articles where news_body is NULL (need AI-generated summary)."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT id, title FROM articles WHERE news_body IS NULL"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_processed_entries() -> list[dict]:
    """Return all articles that have a generated card (ready or posted)."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT id, title, source, news_body, card_path, posted FROM articles WHERE card_path IS NOT NULL"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def filter_articles_with_cards(article_ids: list[str]) -> list[str]:
    """Return only IDs that do NOT already have a card in the DB."""
    if not article_ids:
        return []
    conn = _get_conn()
    placeholders = ",".join("?" * len(article_ids))
    rows = conn.execute(
        f"SELECT id FROM articles WHERE id IN ({placeholders}) AND card_path IS NOT NULL",
        article_ids,
    ).fetchall()
    conn.close()
    already = {r["id"] for r in rows}
    return [aid for aid in article_ids if aid not in already]


def article_exists(article_id: str) -> bool:
    conn = _get_conn()
    row = conn.execute("SELECT 1 FROM articles WHERE id = ?", (article_id,)).fetchone()
    conn.close()
    return row is not None


def delete_article(article_id: str) -> None:
    conn = _get_conn()
    conn.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    conn.commit()
    conn.close()


def purge_null_card_path() -> int:
    conn = _get_conn()
    cursor = conn.execute("DELETE FROM articles WHERE card_path IS NULL")
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted


def purge_old_articles(retention_days: int = 14) -> tuple[int, list[str]]:
    if not DB_PATH.exists():
        return 0, []
    cutoff = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    cutoff_str = cutoff.isoformat()
    conn = _get_conn()
    rows = conn.execute(
        "SELECT card_path FROM articles WHERE date(inserted_at) < date(?) AND card_path IS NOT NULL",
        (cutoff_str,),
    ).fetchall()
    stale_paths = [r["card_path"] for r in rows]
    cursor = conn.execute(
        "DELETE FROM articles WHERE date(inserted_at) < date(?)",
        (cutoff_str,),
    )
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted, stale_paths
