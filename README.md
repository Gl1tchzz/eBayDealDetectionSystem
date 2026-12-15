# 🍎 eBay Deal Detection System

An automated deal finder that monitors eBay listings, estimates resale value, calculates potential profit, and sends real-time Discord notifications for profitable opportunities.

Built to help resellers identify underpriced listings like MacBooks and PS5s before they disappear.

---

## ✨ Features

- 🔍 Monitor eBay for newly listed MacBooks
- 💰 Calculate potential profit using trade-in prices
- 📢 Send rich Discord notifications
- 🚫 Filter unwanted listings using configurable banned words
- 🖥️ Support multiple MacBook models and configurations
- 🐳 Docker support for 24/7 deployment
- 💾 Prevent duplicate alerts using persistent storage

---

## 🛠️ Tech Stack

- Python 3
- Playwright
- Docker
- eBay Browse API
- Discord Webhooks
- Ubuntu Server
- GitHub

---

## 📁 Project Structure

```text
MacBookTracker/
│
├── .github/workflows
│   └── deploy.yml
│
├── src/
│   ├── config.py
│   ├── discord_notifier.py
│   ├── ebay_client.py
│   ├── listing.py
│   ├── musicmagpie_macbook.py
│   ├── search_category.py
│   ├── seen_items_manager.py
│   ├── spec_parser.py
│   └── tracker.py
│
├── .env
├── main.py
├── README.md
├── requirements.txt
└── seen_items.json
```

---

## 🚀 Installation

Clone the repository.

```bash
git clone https://github.com/YOUR_USERNAME/MacBookTracker.git
cd MacBookTracker
```

Create a virtual environment.

```bash
python -m venv .venv
```

Activate it.

### macOS / Linux

```bash
source .venv/bin/activate
```

### Windows

```powershell
.venv\Scripts\activate
```

Install dependencies.

```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuration

Create a `.env` file in the project root.

```env
EBAY_CLIENT_ID1=
EBAY_CLIENT_SECRET_1=

EBAY_CLIENT_ID_2=
EBAY_CLIENT_SECRET_2=

EBAY_CLIENT_ID_3=
EBAY_CLIENT_SECRET_3=

DISCORD_TOKEN=
DISCORD_WEBHOOK_URL=
DISCORD_AUCTION_WEBHOOK_URL=
```

---

## ▶️ Running

```bash
python3 main.py
```

---

## 🐳 Running with Docker

Build the container.

```bash
docker compose build
```

Start the tracker.

```bash
docker compose up -d
```

View logs.

```bash
docker compose logs -f
```

Stop the tracker.

```bash
docker compose down
```

---

## 📄 License

This project is licensed under the MIT License.


## Optional Back Market trade-in quotes

Create a [fine-grained GitHub token](https://github.com/settings/personal-access-tokens/new)
under the account that owns the quote repository. Select only that repository
and grant **Contents** read-only access. Put both settings in the tracker's
local `.env` file and keep the token out of Git.

```dotenv
BACKMARKET_REPO=owner/repository
BACKMARKET_GITHUB_TOKEN=replace_with_your_token
```

Restart Python or run `docker compose up -d --build --force-recreate macbook-tracker`
from the checkout containing this change. Without both settings the tracker
continues with MusicMagpie alone.

The tracker reads `quotes/backmarket.json` from `codex/quote-data` on the first
eligible listing and refreshes on demand after one hour. Failed refreshes keep
the in-memory cache and retry after five minutes. Quotes have no age cutoff.
Check the UTC capture date beside each estimate. The difference is the quote
minus the listing price or current bid, before shipping and fees.

Both channels show the latest captured GBP quote for each available condition
when model, chip, year, screen class, memory and storage match. The year may
be inferred from the model and chip. GPU, keyboard and battery assumptions
come from the quote and are not verified against the listing. Only MusicMagpie
Poor profit triggers the fixed-price everyone mention.
