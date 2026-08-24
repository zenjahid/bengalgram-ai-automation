"""Stage 1 — Semantic freshness filter."""

import logging
from openai import OpenAI
from database import get_posted_entries, get_processed_entries, update_news_body
import json
import re
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

_log = logging.getLogger("bengalgram.remove_old")

SYSTEM_PROMPT = """
# Role & Objective

You are a semantic news deduplication engine. Your ONLY task is to compare two lists of news articles and remove any news from the NEW list that describes the same real-world story already present in the POSTED list.

You do NOT filter homepages, clean text, synthesize summaries, or transform schemas.

---

# Input

You will receive a JSON object with two keys:

{
  "already_processed": [ ... ],
  "new_articles": [ ... ]
}

### already_processed
A list of articles that already have generated cards. Each has:
- "id": URL string
- "title": headline
- "source": publication name
- "news_body": narrative summary — if null, use the title as the body for comparison

### new_articles
A list of freshly scraped Exa results. Each has:
- "id": URL string
- "title": headline
- "url": article URL
- "highlights": list of text snippets
- "image": image URL or null
- "published_date": ISO timestamp or null

---

# Matching Logic

Treat a new article as ALREADY COVERED if it describes the SAME real-world event as any already_processed article, even if:
- titles are worded differently
- the source is different
- the language is different

Examples of same-event signals:
- Same incident (crime, accident, disaster)
- Same policy announcement
- Same government decision
- Same court ruling
- Same sports match result
- Same business/economic development
- Same public health update about the same outbreak
- Same protest or political event

---

# Output Rules

Return ONLY a JSON array of the new_articles objects that are genuinely NEW — keeping ALL their original fields intact (id, title, url, highlights, image, published_date).

Return an empty array [] if NO new articles survive.

Do NOT:
- use Markdown
- use code fences
- use ```json
- add explanations
- add commentary

The response must be directly parseable by json.loads().
"""

SYSTEM_PROMPT_FIX_BODY = """
You are a news summarization tool. Given a news headline, write a single concise sentence that summarizes what the article is about. Output only the sentence, nothing else.
"""

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)


def _save_debug(content: str, prefix: str) -> None:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = LOG_DIR / f"{prefix}_{ts}.txt"
    path.write_text(content, encoding="utf-8")


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


def _parse_response(raw_text: str) -> list[dict]:
    text = _strip_json_fences(raw_text)

    for attempt in range(3):
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                data = [data]
            return data
        except json.JSONDecodeError:
            if attempt == 0:
                pass
            elif attempt == 1:
                last_bracket = text.rfind("}")
                if last_bracket > 0:
                    text = text[:last_bracket + 1]
            else:
                last_bracket = text.rfind("]")
                if last_bracket > 0:
                    text = text[:last_bracket + 1] + "]"

    _save_debug(raw_text, "remove_unparseable")
    raise ValueError("OpenRouter response unparseable after 3 attempts. Saved to logs/.")


def _call_ai(client, model, payload):
    kwargs = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(payload)},
        ],
    }
    if os.getenv("REASONING", "").lower() in ("true", "1", "yes"):
        kwargs["extra_body"] = {"reasoning": {"enabled": True}}

    response = client.chat.completions.create(**kwargs)

    if not response.choices:
        raise ValueError(f"AI returned no choices. Response: {response}")

    raw_text = response.choices[0].message.content
    finish = response.choices[0].finish_reason
    if not raw_text:
        raise ValueError(f"OpenRouter empty response. Finish: {finish}.")

    if finish == "length":
        _save_debug(raw_text, "remove_length_truncated")
        raise ValueError(f"OpenRouter length exceeded — response truncated.")

    return _parse_response(raw_text)


def _fill_empty_news_body(client, model, processed: list[dict]) -> list[dict]:
    result = []
    for p in processed:
        body = p.get("news_body")
        if body:
            result.append(p)
            continue

        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT_FIX_BODY},
                    {"role": "user", "content": p.get("title", "")},
                ],
            )
            body = response.choices[0].message.content.strip()
        except Exception:
            body = p.get("title", "")

        # Write back to DB so it persists across runs
        try:
            update_news_body(p["id"], body)
        except Exception:
            pass

        result.append({**p, "news_body": body})
    return result


def openai_compatible_remove_old_news(
    raw_results: dict,
    api_key: str | None = None,
    model: str | None = None,
    max_retries: int = 10,
) -> list[dict]:
    if api_key is None:
        api_key = os.getenv("ANALYSIS_AI_API_KEY")
    if model is None:
        model = os.getenv("ANALYSIS_AI_MODEL")
    if not api_key or not model:
        raise ValueError("ANALYSIS_AI_API_KEY and ANALYSIS_AI_MODEL must be set")

    posted = get_posted_entries()
    processed = get_processed_entries()
    new_articles = raw_results.get("results", [])

    if not processed:
        return new_articles

    base_url = os.getenv("ANALYSIS_AI_BASE_URL")
    client = OpenAI(base_url=base_url, api_key=api_key)

    # Fill null news_body using title via AI
    processed = _fill_empty_news_body(client, model, processed)

    slim_processed = [
        {"id": p["id"], "title": p["title"], "source": p["source"], "news_body": p["news_body"]}
        for p in processed
    ]

    payload = {
        "already_processed": slim_processed,
        "new_articles": new_articles,
    }

    base_url = os.getenv("ANALYSIS_AI_BASE_URL")
    client = OpenAI(base_url=base_url, api_key=api_key)

    for attempt in range(max_retries):
        try:
            data = _call_ai(client, model, payload)
        except ValueError as e:
            _log.warning("Retry %d/%d: %s", attempt + 1, max_retries, e)
            continue

        if data:
            return data
        _log.warning("Retry %d/%d: got empty [], retrying...", attempt + 1, max_retries)

    _log.warning("Exhausted %d retries, filtering locally by id", max_retries)
    processed_ids = {p["id"] for p in processed}
    return [a for a in new_articles if a.get("id") not in processed_ids]
