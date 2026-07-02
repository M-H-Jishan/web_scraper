# Web Scraper API

A production-ready REST API for scraping text, links, images, and tables from websites. Built with FastAPI, cloudscraper, and BeautifulSoup.

## Features

- **REST API** with auto-generated Swagger docs
- **4 data types**: text, links, images (src + alt + dimensions), tables
- **Retry with exponential backoff** for transient failures
- **Configurable timeout** per request (1–120s)
- **Rate limiting** (default 20 req/min)
- **CORS support** for frontend integration
- **Save to file** or get JSON inline
- **Backward-compatible CLI mode** (`python -m app.main --cli`)
- **Docker support** with docker-compose

## Quick Start

### Local Development

```bash
git clone https://github.com/M-H-Jishan/web_scraper.git
cd web_scraper
pip install -r requirements.txt
cp .env.example .env

# Start the API server
python -m app.main
# or: uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Docker

```bash
docker-compose up --build
```

### CLI Mode (backward compatible)

```bash
python -m app.main --cli
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/scrape` | Scrape a URL, return JSON inline |
| `POST` | `/api/scrape/file` | Scrape a URL, save to file |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/redoc` | ReDoc UI |

### POST /api/scrape

```json
{
  "url": "https://example.com",
  "data_types": ["text", "links", "images", "tables"],
  "timeout": 30,
  "save_to_file": false
}
```

**Response:**
```json
{
  "data": {
    "text": ["Welcome to Example", ...],
    "links": [{"href": "https://example.com/page", "text": "Page"}],
    "images": [{"src": "https://example.com/img.png", "alt": "Logo", "width": "200", "height": "100"}],
    "tables": [{"headers": ["Name", "Value"], "data": [["A", "1"]]}]
  },
  "metadata": {
    "url": "https://example.com",
    "timestamp": "2025-07-02T18:00:00",
    "counts": {"text": 42, "links": 15, "images": 8, "tables": 2}
  }
}
```

### POST /api/scrape/file

Same request body — returns filename and filepath instead of inline data.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MAX_RETRIES` | `3` | Max retry attempts on transient failures |
| `DEFAULT_TIMEOUT` | `30` | Default request timeout in seconds |
| `OUTPUT_DIR` | `output` | Directory for saved JSON files |
| `RATE_LIMIT_PER_MINUTE` | `20` | Rate limit per client IP |
| `CORS_ORIGINS` | `http://localhost:3000,http://localhost:5173` | Comma-separated CORS origins |

## Testing

```bash
# If you have ROS installed (conflicts with pytest plugins):
./run_tests.sh

# Otherwise:
pytest -v
```

## Tech Stack

- **FastAPI** — async web framework with auto OpenAPI docs
- **cloudscraper** — bypasses Cloudflare and JS challenges
- **BeautifulSoup4** — HTML parsing and data extraction
- **slowapi** — rate limiting
- **pydantic-settings** — env-based configuration
- **uvicorn** — ASGI server

## Project Structure

```
web_scraper/
├── app/
│   ├── __init__.py
│   ├── main.py        # FastAPI app + CLI entrypoint
│   ├── scraper.py     # Core scraper logic
│   ├── models.py      # Pydantic schemas
│   ├── config.py      # Settings via pydantic-settings
│   └── utils.py       # URL validation, file helpers
├── tests/
│   ├── __init__.py
│   ├── conftest.py    # pytest fixtures
│   ├── test_scraper.py # Unit tests
│   └── test_api.py    # API integration tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## License

MIT
