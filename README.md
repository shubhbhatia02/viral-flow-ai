# ViralFlow AI

A 4-agent AI pipeline that scrapes competitor content across LinkedIn, Instagram, and TikTok, scores viral posts by engagement, and generates publish-ready scripts — fully automated from data ingestion to copy-paste output.

## Pipeline Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Agent 01       │    │  Agent 02        │    │  Agent 03        │    │  Agent 04        │
│  ScraperAgent   │───▶│  ValidatorAgent  │───▶│  VoiceWriter     │───▶│  HookGenerator   │
│                 │    │                  │    │                  │    │                  │
│  Apify API      │    │  Claude Sonnet   │    │  Claude Sonnet   │    │  Claude Sonnet   │
│  100+ posts     │    │  Topic cluster   │    │  Platform post   │    │  5 hooks/topic   │
│  8-9 competitors│    │  Top 5 topics    │    │  Voice-matched   │    │  Publish-ready   │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
```

## What It Does

1. **Scrape** — Pulls 100+ posts from 8-9 competitors across LinkedIn, Instagram, and TikTok via Apify. Filters for last 7 days only.
2. **Validate** — Scores each post using a weighted engagement algorithm (views 40%, engagement rate 35%, comments 25%). Claude Sonnet clusters results into viral topic groups.
3. **Write** — Generates platform-optimized posts (LinkedIn long-form or TikTok/Instagram production cards) voice-matched to your writing style.
4. **Hook** — Produces 5 distinct hooks per topic so you can A/B test openers without rewriting the body.

## Output Example

For each run you get:
- `validation_report.md` — topic rankings, trend signals, and one bold recommendation
- `outputs/<platform>/posts/` — individual `.txt` files, one per topic, ready to copy-paste
- `outputs/<platform>/final_content.md` — master file with all hooks + posts in one place

## Engagement Scoring

| Platform | Formula |
|---|---|
| LinkedIn | `(likes + comments×2 + shares×3)` — absolute score, normalized to 1K baseline |
| Instagram/TikTok | `(likes + comments) / views` — rate-based, min 2% ER or 50K views to qualify |

Posts tagged `[VIRAL]` if ER > 5% **or** views > 100K.

## Setup

```bash
git clone https://github.com/shubhbhatia02/viral-flow-ai
cd viral-flow-ai
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -r requirements.txt
cp .env.example .env   # fill in your API keys
```

### Required API Keys (`.env`)

```env
ANTHROPIC_API_KEY=your_key_here
APIFY_TOKEN=your_token_here
DEFAULT_MODEL=claude-sonnet-4-6
MACRO_TOPICS=AI agents,Claude Code,LLM automation
```

## Usage

```bash
# Full pipeline — scrape + validate + write
python src/main.py --platform linkedin

# Skip scraping, use existing data
python src/main.py --platform linkedin --skip_scrape

# Single topic, skip validator
python src/main.py --platform tiktok --topic "How AI agents replace manual workflows"

# Generate more or fewer posts
python src/main.py --platform instagram --count 3
```

## Tech Stack

| Layer | Tools |
|---|---|
| Scraping | Apify (Instagram, TikTok, LinkedIn scrapers) |
| AI / LLM | Anthropic Claude Sonnet (analysis), Claude Opus (writing) |
| Orchestration | Python, multi-agent sequential pipeline |
| Data | JSON, Markdown |
| Config | python-dotenv |

## Project Structure

```
viral-flow-ai/
├── src/
│   ├── main.py              # Pipeline entry point
│   └── agents/
│       ├── scraper.py       # Agent 01 — Apify scraper
│       ├── validator.py     # Agent 02 — engagement scoring + Claude topic analysis
│       ├── writer.py        # Agent 03 — Claude voice-matched post writer
│       └── hooks.py         # Agent 04 — Claude hook generator
├── data/
│   ├── linkedin/raw_data.json   # Sample scraped data
│   └── tiktok/raw_data.json
├── outputs/                 # Generated posts and reports
├── tests/
│   └── test_scraper.py
└── requirements.txt
```

## Pre-flight Safety

The pipeline verifies Anthropic API access before calling Apify — so if your key is invalid, no scraping credits are spent.
