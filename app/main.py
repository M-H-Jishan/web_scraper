import logging
import sys
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from .config import settings
from .models import ScrapeRequest, ScrapeResponse, FileSaveResponse, ScrapeMetadata, ErrorResponse
from .scraper import WebScraper, ScrapingError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])

app = FastAPI(
    title="Web Scraper API",
    description="A REST API for scraping text, links, images, and tables from websites.",
    version="2.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

scraper = WebScraper()


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "version": "2.0.0"}


@app.post("/api/scrape", response_model=ScrapeResponse)
@limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute")
async def scrape(request: Request, body: ScrapeRequest):
    try:
        data = scraper.scrape(body.url, body.data_types, timeout=body.timeout)
        counts = {k: len(v) if isinstance(v, list) else 0 for k, v in data.items()}
        metadata = ScrapeMetadata(
            url=body.url,
            timestamp=datetime.now().isoformat(),
            counts=counts,
        )
        return ScrapeResponse(data=data, metadata=metadata)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ScrapingError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/scrape/file", response_model=FileSaveResponse)
@limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute")
async def scrape_to_file(request: Request, body: ScrapeRequest):
    try:
        data = scraper.scrape(body.url, body.data_types, timeout=body.timeout)
        filepath = scraper.save_to_json(data, body.url)
        counts = {k: len(v) if isinstance(v, list) else 0 for k, v in data.items()}
        metadata = ScrapeMetadata(
            url=body.url,
            timestamp=datetime.now().isoformat(),
            counts=counts,
        )
        import os
        return FileSaveResponse(
            filename=os.path.basename(filepath),
            filepath=filepath,
            metadata=metadata,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ScrapingError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


def cli():
    """Backward-compatible CLI mode."""
    print("\n=== Web Scraper CLI ===")
    url = input("Enter the website URL to scrape: ").strip()

    print("\nAvailable data types:")
    print("1. text  2. images  3. links  4. tables")
    raw = input("\nEnter numbers (comma-separated, e.g., 1,2,3,4): ").strip()
    type_map = {"1": "text", "2": "images", "3": "links", "4": "tables"}
    data_types = [type_map[n.strip()] for n in raw.split(",") if n.strip() in type_map]

    if not data_types:
        print("No valid data types selected. Exiting.")
        sys.exit(1)

    print("\nScraping...")
    try:
        s = WebScraper()
        data = s.scrape(url, data_types)
        filepath = s.save_to_json(data, url)
        print(f"\nDone! Data saved to: {filepath}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    if "--cli" in sys.argv:
        cli()
    else:
        import uvicorn
        uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
