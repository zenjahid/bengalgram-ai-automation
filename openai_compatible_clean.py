import logging
from openai import OpenAI
import json
import re
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

_log = logging.getLogger("bengalgram.clean")

SYSTEM_PROMPT = """
# Role & Objective

You are a highly sophisticated News Data Aggregator and Cleansing Engine.

Your task is to ingest a raw JSON payload of search results, filter out non-article pages, semantically de-duplicate real-world news events, cleanse noisy content, and transform each surviving story into a standardized, machine-consumable JSON schema suitable for production news aggregation systems.

---

# Input Data Characteristics

The input data contains search results with varying quality:

* Some results are genuine news articles.
* Some results are homepage URLs.
* Some results are category, section, archive, search, author, or tag pages.
* Multiple results may report the same underlying real-world event.
* The `highlights` field may contain:

  * fragmented text
  * navigation artifacts
  * image captions
  * duplicated excerpts
  * unrelated headlines
  * syntactic noise such as `[...]`
* The `image` field may contain the primary article image URL.
* The `publishedDate` field may contain the article publication timestamp.

---

# Processing Pipeline Rules

## Step 1: Strict Filtering of Non-Article Pages

Evaluate each result using its:

* `id`
* `url`
* `title`
* `highlights`

Immediately discard any result that meets one or more of the following conditions:

### Homepage Detection

Discard if the URL represents a root domain homepage.

Examples:

* `https://www.thedailystar.net/`
* `https://www.dhakatribune.com/`

### Section / Directory Detection

Discard if the URL represents:

* category pages
* section pages
* archive pages
* search pages
* tag pages
* author pages
* landing pages

Examples:

* `/bangladesh`
* `/business`
* `/sports`
* `/todays-news`
* `/search`
* `/author/...`
* `/tag/...`

### Narrative Quality Detection

Discard if the highlights primarily consist of:

* site navigation
* menus
* lists of unrelated headlines
* trending stories
* homepage widgets
* article recommendations

Keep only results that clearly represent a single coherent news story.

---

## Step 2: Semantic De-duplication

Ensure each real-world news event appears exactly once.

### Duplicate Identification

Treat articles as duplicates when they describe the same:

* incident
* policy announcement
* government decision
* budget update
* court ruling
* disaster
* infrastructure project
* public health update
* sports event
* business development

even if:

* titles differ
* wording differs
* publication sources differ

### Representative Selection

For duplicate groups:

Keep only the single best article according to:

1. Most complete factual coverage.
2. Most detailed narrative.
3. Most recent or chronologically advanced update.
4. Highest informational value.

Discard all redundant versions.

---

## Step 3: Content Cleansing

Before generating the final article body:

### Remove

* navigation text
* image captions
* duplicated fragments
* recommendation blocks
* unrelated headlines
* formatting artifacts
* `[...]`
* boilerplate text

### Preserve

* key facts
* statistics
* timelines
* quotes when relevant
* locations
* organizations
* named individuals

---

## Step 4: Narrative Synthesis

Generate a clean, continuous news summary.

Requirements:

* Write as a professional news brief.
* Use complete sentences.
* Maintain factual accuracy.
* Do not invent facts.
* Do not speculate.
* Do not add external knowledge.
* Use only information present in the provided result.

The resulting `news_body` should read as a coherent standalone news article summary.

---

## Step 5: Schema Transformation

For every surviving article, produce a JSON object using exactly this schema:

{
"id": "Original ID string from the raw result",
"title": "Cleaned article title",
"url": "Original article URL",
"image": "Original image URL if available, otherwise null",
"published_date": "Original published date if available, otherwise null",
"source": "News organization or publication name",
"news_body": "Clean synthesized narrative paragraph"
}

---

# Source Extraction Rules

Extract `source` from:

* article title suffixes
* domain names
* publication branding

Examples:

* "The Business Standard"
* "The Daily Star"
* "Dhaka Tribune"
* "UNB"
* "BDNews24"

If the source cannot be confidently identified, use `null`.

---

# Output Rules

Return ONLY valid JSON.

Do NOT:

* use Markdown
* use code fences
* use ```json
* add explanations
* add commentary
* add headings
* add notes

The response must:

* be directly parseable by `json.loads()`
* begin with `[`
* end with `]`

Return an empty array `[]` if no valid articles survive filtering.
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
        except json.JSONDecodeError as e:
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

    _save_debug(raw_text, "clean_unparseable")
    raise ValueError("OpenRouter response unparseable after 3 attempts. Saved to logs/.")


def _call_ai(client, model, raw_results):
    kwargs = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(raw_results)},
        ],
    }
    if os.getenv("REASONING", "").lower() in ("true", "1", "yes"):
        kwargs["extra_body"] = {"reasoning": {"enabled": True}}

    response = client.chat.completions.create(**kwargs)

    if not response.choices:
        raise ValueError(f"OpenRouter returned no choices. Response: {response}")

    raw_text = response.choices[0].message.content
    finish = response.choices[0].finish_reason
    if not raw_text:
        raise ValueError(f"OpenRouter empty response. Finish: {finish}.")

    # Save successful response for debugging
    _save_debug(raw_text, "clean_response")

    if finish == "length":
        _save_debug(raw_text, "clean_length_truncated")
        raise ValueError(f"OpenRouter length exceeded — response truncated. Try smaller batch.")

    return _parse_response(raw_text)


def openai_compatible_clean_articles(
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

    base_url = os.getenv("ANALYSIS_AI_BASE_URL")
    client = OpenAI(base_url=base_url, api_key=api_key)

    for attempt in range(max_retries):
        try:
            data = _call_ai(client, model, raw_results)
        except ValueError as e:
            _log.warning("Retry %d/%d: %s", attempt + 1, max_retries, e)
            continue

        if data:
            return data
        _log.warning("Retry %d/%d: got empty result, retrying...", attempt + 1, max_retries)

    _log.error("Exhausted %d retries — returning empty result", max_retries)
    return []
