# BengalGram — AI-Powered Automated Bangladesh News Agency

**BengalGram** is a fully autonomous AI-driven news media platform that discovers, processes, and publishes Bangladesh-focused news content to Facebook and Instagram — 100% hands-free, powered by cutting-edge AI technologies.

---

## What is BengalGram?

BengalGram is an **AI-powered automated social media news agency** designed for the Bangladeshi digital landscape. It leverages multiple AI models to run a complete news operation without human intervention:

- **AI News Discovery** — Exa AI searches 71+ Bangladeshi news domains for breaking stories
- **AI Semantic Analysis** — LLM-powered deduplication, filtering, and content synthesis
- **AI Visual Generation** — Vertex AI Imagen creates cinematic, viral-ready news posters
- **AI-Driven Publishing** — Automated scheduling and posting to social media platforms
- **AI Monitoring** — Intelligent error detection with Telegram notifications

The system operates as a daemon, processing news every 2 hours and publishing throughout the day with smart quiet hours — all powered by AI.

---

## AI-Powered Pipeline

```mermaid
flowchart TB
    subgraph FETCH["<b>1. AI News Discovery</b>"]
        A[Exa AI Search] --> B[71+ BD News Domains]
        B --> C[Raw Articles]
    end

    subgraph DEDUPE["<b>2. AI Semantic Deduplication</b>"]
        C --> D[AI Cross-run Check]
        D --> E[Remove Processed]
        E --> F[Fresh Articles]
    end

    subgraph CLEAN["<b>3. AI Content Processing</b>"]
        F --> G[AI Filter Non-Articles]
        G --> H[AI Remove Duplicates]
        H --> I[AI Generate Summaries]
        I --> J[Clean Articles]
    end

    subgraph GEN["<b>4. AI Image Generation</b>"]
        J --> K[Vertex AI Imagen]
        K --> L[AI Cinematic Cards]
        L --> M[Save to Postcards]
    end

    subgraph PUBLISH["<b>5. AI Automated Publishing</b>"]
        M --> N{Quiet Hours?}
        N -->|Yes| O[Skip]
        N -->|No| P[Auto-Post Instagram]
        P --> Q[Auto-Post Facebook]
        Q --> R[Mark as Posted]
    end

    FETCH --> DEDUPE --> CLEAN --> GEN --> PUBLISH

    style FETCH fill:#f59e0b,color:#fff
    style DEDUPE fill:#ef4444,color:#fff
    style CLEAN fill:#10b981,color:#fff
    style GEN fill:#ec4899,color:#fff
    style PUBLISH fill:#8b5cf6,color:#fff
```

---

## AI Technologies Powering BengalGram

| Pipeline Stage | AI Technology | Purpose |
|----------------|---------------|---------|
| **News Discovery** | Exa AI Search | AI-powered semantic search across 71+ Bangladeshi news sources |
| **Deduplication** | OpenAI-Compatible LLM | AI semantic analysis to identify and remove duplicate stories |
| **Content Processing** | GPT-4o / LLM | AI-powered article filtering, cleaning, and narrative synthesis |
| **Image Generation** | Google Vertex AI Imagen | AI-generated cinematic news posters with editorial typography |
| **Scheduling** | APScheduler | Automated time-based task execution |
| **Monitoring** | Telegram Bot API | AI-driven error notifications and status alerts |

---

## News Sources

BengalGram's AI aggregates from **71+ trusted Bangladeshi news domains**:

**English Sources:**
- The Daily Star, Dhaka Tribune, The Business Standard
- BDNews24, UNB, New Age BD, The Independent

**Bengali Sources:**
- প্রথম আলো, কালের কণ্ঠ, যুগান্তর, সমকাল
- বাংলা ট্রিবিউন, বণিক বার্তা, মানবজমিন

**International Bengali:**
- BBC বাংলা, DW বাংলা, VOA বাংলা

---

## Project Structure

```
bengalgram-ai-automation/
├── main.py                      # Main AI pipeline orchestrator
├── post_automation.py           # AI-powered social media posting daemon
├── exa_ai_fetch.py              # Exa AI news discovery module
├── openai_compatible_clean.py   # AI content processing & synthesis
├── openai_compatible_remove_old.py  # AI cross-run deduplication
├── vertex_ai_gen.py             # Vertex AI image generation
├── facebook_api.py              # Facebook Page auto-posting
├── instagram_api.py             # Instagram auto-posting
├── literbox_api.py              # Image hosting for Instagram
├── telegram_notifier.py         # AI monitoring & notifications
├── database.py                  # Article tracking database
├── database/                    # SQLite database files
├── postcards/                   # AI-generated news poster cards
├── logs/                        # Application logs
├── .env.example                 # Environment template
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

---

## Setup

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/zenjahid/bengalgram-ai-automation.git
cd bengalgram-ai-automation
pip install -r requirements.txt
```

### 2. Add Your Logo

Place your logo image in the `assets/` folder as `logo.png`:
```
assets/
└── logo.png   # Your brand logo (will appear on generated news cards)
```

This logo will be embedded on all AI-generated news poster cards.

### 3. Configure Environment

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

Required environment variables:

```env
# AI News Discovery
EXA_AI_API=your_exa_api_key

# AI Content Processing (OpenAI-compatible LLM)
ANALYSIS_AI_API_KEY=your_api_key
ANALYSIS_AI_BASE_URL=https://api.openai.com/v1
ANALYSIS_AI_MODEL=gpt-4o

# AI Image Generation
GOOGLE_API_KEY=your_google_api_key
IMAGE_GEN_MODEL=gemini-2.0-flash-exp

# Social Media Auto-Posting
FACEBOOK_PAGE_ID=your_page_id
FACEBOOK_PAGE_ACCESS_TOKEN=your_page_token
INSTAGRAM_PROFILE_ID=your_ig_id
INSTAGEAM_ACCOUNT_ACCESS_TOKEN=your_ig_token

# AI Monitoring
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Automation Settings
NEWS_RETENTION_DAYS=14
ANALYSIS_AI_RETRY_TIME=30
POST_INTERVAL_MIN=20
POST_INTERVAL_MAX=30
```

### 4. Run the AI Pipeline

**Single execution:**
```bash
python main.py
```

**AI Daemon mode (runs every 2 hours):**
```bash
python main.py --daemon
```

**AI Auto-posting daemon:**
```bash
python post_automation.py
```

---

## Example AI-Generated News Cards

Here are some examples of news posters generated by BengalGram's AI:

| | |
|:---:|:---:|
| ![News Card 1](example_postcards/card1.jpg) | ![News Card 2](example_postcards/card2.jpg) |

These cinematic 4:5 news posters are automatically generated by **Vertex AI Imagen** with:
- Editorial typography with bold headlines
- Emotion-aware color grading
- Documentary-style visual aesthetics
- Authentic Bangladeshi visual elements

**See how the AI-powered news channel looks:**
- Facebook: [fb.com/bengalgrambd](http://fb.com/bengalgrambd)
- Instagram: [instagram.com/bengalgrambd](https://www.instagram.com/bengalgrambd/)

> **Note:** These channels are currently discontinued and shown for reference only.

---

## AI Features

### AI Content Intelligence

- **AI Homepage/Section Detection** — Automatically identifies and discards non-article pages
- **AI Semantic Deduplication** — Understands story meaning to remove duplicates across sources
- **AI Content Cleansing** — Extracts clean narratives from noisy highlights and snippets
- **AI Source Attribution** — Intelligently identifies publication from URLs and content

### AI Visual Generation

- **AI Cinematic Design** — Vertex AI creates documentary-style news posters
- **AI Emotion-Aware Colors** — Automatically selects color palettes based on story tone
- **AI Editorial Typography** — Generates bold, newsroom-style headlines
- **AI Bangladeshi Aesthetics** — Trained for authentic South Asian visual authenticity

### AI Automation

- **Smart Quiet Hours** — AI respects posting schedules (3 AM - 7 PM BD time)
- **Intelligent Retry Logic** — AI handles transient API errors automatically
- **Context-Aware Posting** — Posts article details as Facebook first comment
- **AI Error Monitoring** — Telegram alerts for any pipeline failures

---

## API Reference

### Run Full AI Pipeline

```python
from main import main

# Execute complete AI-powered pipeline
main()

# Or via CLI with options
# python main.py --limit 5 --verbose
```

### Individual AI Modules

```python
# AI News Discovery
from exa_ai_fetch import exa_ai_fetch_news
raw = exa_ai_fetch_news(num_results=100)

# AI Content Processing
from openai_compatible_clean import openai_compatible_clean_articles
articles = openai_compatible_clean_articles(raw)

# AI Image Generation
from vertex_ai_gen import vertex_ai_gen_card
card_path = vertex_ai_gen_card(
    headline="Breaking News",
    news_body="AI-generated summary...",
    source="The Daily Star",
    date="June 24, 2025"
)
```

---

## Suggested SEO-Friendly Brand Names

| Name | Rationale |
|------|-----------|
| **BanglaNews AI** | Keywords + AI branding, modern tech feel |
| **BD Breaking AI** | Short, memorable, emphasizes AI automation |
| **BengalAI News** | Strong AI brand identity, news-focused |
| **AI BanglaBeat** | Modern, trendy, AI-first positioning |
| **DeshAI Digest** | AI + "Desh" (country), appeals to diaspora |
| **BengalBuzz AI** | Social media friendly, tech-forward |
| **BanglaVoice AI** | Trustworthy journalism + AI innovation |
| **The AI Bengal Post** | Traditional branding with AI twist |
| **NewsAI Bangla** | Simple, direct, high keyword value |
| **BengalStream AI** | Continuous AI-powered news flow |

**Top Recommendation: **BanglaNews AI** or **BengalAI News** — both clearly communicate AI-powered news aggregation with strong SEO keywords.

---

## License

This project is open source. You are free to use, modify, and distribute this code, but **proper credit must be given** to the original author.

---

## Acknowledgements

Big thanks to [Fus3n](https://github.com/Fus3n) for the valuable help on this project.

---

## Author

Built with AI, automation, and Bangladeshi journalism in mind.
