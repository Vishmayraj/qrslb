import asyncio
import time
import os
import re
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, WebSocket, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend import session_manager as sm

_start_time = time.time()  # recorded at boot
from backend.signaling import handle_websocket


# ---------------------------------------------------------------------------
# Session ID validator — must be exactly 32 hex chars, nothing else accepted
# ---------------------------------------------------------------------------

SESSION_ID_RE = re.compile(r'^[0-9a-f]{32}$')


# ---------------------------------------------------------------------------
# A small per-IP rate limit (in memory: one instance is all this runs on)
# ---------------------------------------------------------------------------

_hits: dict[tuple[str, str], list[float]] = {}

def _limited(request: Request, bucket: str, per_minute: int) -> bool:
    ip = request.client.host if request.client else "?"
    now = time.monotonic()
    key = (bucket, ip)
    hits = [t for t in _hits.get(key, []) if now - t < 60] + [now]
    _hits[key] = hits
    if len(_hits) > 20000:                       # forget idle callers so this can't grow without bound
        for k in [k for k, v in _hits.items() if now - v[-1] > 60]:
            del _hits[k]
    return len(hits) > per_minute

def _valid_session_id(sid: str) -> bool:
    return bool(SESSION_ID_RE.match(sid))


# ---------------------------------------------------------------------------
# Background task — cleans expired sessions every 60 seconds
# ---------------------------------------------------------------------------

async def _cleanup_loop():
    while True:
        await asyncio.sleep(60)
        removed = sm.cleanup_expired()
        now = time.monotonic()
        for k in [k for k, v in _hits.items() if now - v[-1] > 60]:
            del _hits[k]
        if removed:
            print(f"[cleanup] removed {removed} expired session(s)")


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_cleanup_loop())
    yield
    task.cancel()


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="QR Link Bridge",
    description="Send links from phone to desktop via QR + WebRTC",
    version="1.0.0",
    lifespan=lifespan,
    # Disable automatic /docs and /redoc in production
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

# CORS — only allow requests from the app's own origin (fails closed: set ALLOWED_ORIGIN for another host)
# On Render this is your *.onrender.com domain
ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "https://useqrslb.onrender.com")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_methods=["GET", "POST", "HEAD"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Security headers. 'unsafe-inline' is still needed for the pages' inline scripts and styles;
# data: is the QR image, blob: the street's walkers.
# ---------------------------------------------------------------------------

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com https://cloud.umami.is",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src https://fonts.gstatic.com",
    "img-src 'self' data: blob:",
    "media-src 'self' blob:",
    "connect-src 'self' https://cloud.umami.is https://gateway.umami.is https://api-gateway.umami.dev",
    "frame-ancestors 'none'",
    "base-uri 'none'",
    "form-action 'none'",
    "object-src 'none'",
])

@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["Content-Security-Policy"] = CSP
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), clipboard-read=(self), clipboard-write=(self)"
    if request.url.path.startswith("/static/"):
        # the layer lists change with every re-render: always ask (a 304 when unchanged); pictures and videos for an hour
        fresh = request.url.path.endswith(".json")
        resp.headers.setdefault("Cache-Control", "no-cache" if fresh else "public, max-age=3600")
    return resp


# ---------------------------------------------------------------------------
# Serve frontend files
# ---------------------------------------------------------------------------

BASE_DIR     = Path(__file__).parent.parent
DESKTOP_HTML = BASE_DIR / "frontend" / "desktop" / "index.html"
PHONE_HTML   = BASE_DIR / "frontend" / "phone"   / "index.html"
ABOUT_HTML   = BASE_DIR / "frontend" / "about"   / "index.html"
WORLD_HTML   = BASE_DIR / "frontend" / "world"   / "index.html"
STATIC_DIR   = BASE_DIR / "frontend" / "static"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", response_class=HTMLResponse)
async def serve_desktop():
    if not DESKTOP_HTML.exists():
        raise HTTPException(status_code=404, detail="Desktop frontend not found")
    return HTMLResponse(content=DESKTOP_HTML.read_text(encoding="utf-8"))


@app.get("/about", response_class=HTMLResponse)
async def serve_about():
    if not ABOUT_HTML.exists():
        raise HTTPException(status_code=404, detail="About page not found")
    return HTMLResponse(content=ABOUT_HTML.read_text(encoding="utf-8"))


@app.get("/world", response_class=HTMLResponse)
async def serve_world():
    if not WORLD_HTML.exists():
        raise HTTPException(status_code=404, detail="World page not found")
    return HTMLResponse(content=WORLD_HTML.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# For search engines and AI assistants: what the site is, and which pages to read
# ---------------------------------------------------------------------------

PUBLIC_PAGES = ("/", "/about", "/world")


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots():
    # /phone only works with a key from a scanned QR, and the API is not for crawling
    return (f"User-agent: *\nAllow: /\nDisallow: /phone\nDisallow: /session/\nDisallow: /ice-config\nDisallow: /ws/\n\n"
            f"Sitemap: {ALLOWED_ORIGIN}/sitemap.xml\n")


@app.get("/sitemap.xml")
async def sitemap():
    urls = "".join(f"<url><loc>{ALLOWED_ORIGIN}{p}</loc></url>" for p in PUBLIC_PAGES)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    return Response(content=xml, media_type="application/xml")


@app.get("/llms.txt", response_class=PlainTextResponse)
async def llms():
    return f"""# QRSLB

> QRSLB (QR Secure Link Bridge) sends a link or a short note from your phone to a computer screen that isn't yours, such as a library, office, school or borrowed computer. Open the site on the computer, scan the QR code with your phone, type or paste, and it appears on the screen. No app, no account, no login.

- How it works: the computer shows a QR code. Scanning it opens a page on the phone. The two devices connect directly with WebRTC (peer to peer, encrypted). The server only introduces them and never sees what is sent.
- What you can send: one link (it opens on the computer) or a text note of up to 3,000 characters (line breaks kept, with a copy button).
- Privacy: nothing is stored. Each QR code carries one message and expires after 10 minutes. The secret that pairs the devices travels in the QR code and never reaches the server. Visits are counted with Umami, without cookies.
- Cost: free. Source code: https://github.com/Vishmayraj/qrslb

The site is dressed as a poster in a rainy night street, under a made-up surveillance bureau; the pixel cat on the poster carries your message.

## Pages

- [Home]({ALLOWED_ORIGIN}/): the poster with the QR code, on the computer you want to send to.
- [About]({ALLOWED_ORIGIN}/about): how it works, what happens to what you send, credits.
- [The street]({ALLOWED_ORIGIN}/world): the story behind the poster (fiction).
"""


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(STATIC_DIR / "favicon.ico", media_type="image/x-icon", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/phone", response_class=HTMLResponse)
async def serve_phone():
    if not PHONE_HTML.exists():
        raise HTTPException(status_code=404, detail="Phone frontend not found")
    return HTMLResponse(content=PHONE_HTML.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# ICE config — fetches live TURN credentials from Metered API
# ---------------------------------------------------------------------------

FALLBACK_ICE = {
    "iceServers": [
        {"urls": "stun:stun.l.google.com:19302"},
        {"urls": "stun:stun1.l.google.com:19302"},
    ]
}

ICE_CALLS_PER_SESSION = 2   # one for the desktop, one for the phone

@app.get("/ice-config")
async def ice_config(request: Request, session: str = ""):
    api_key = os.getenv("METERED_API_KEY")
    if not api_key:
        return JSONResponse(FALLBACK_ICE)
    # TURN credentials only for a live session, twice at most, and not too often from one address
    s = sm.get_session(session) if _valid_session_id(session) else None
    if s is None or s.get("ice_calls", 0) >= ICE_CALLS_PER_SESSION or _limited(request, "ice", 10):
        return JSONResponse(FALLBACK_ICE)
    s["ice_calls"] = s.get("ice_calls", 0) + 1

    metered_domain = os.getenv("METERED_DOMAIN", "qrslb.metered.live")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"https://{metered_domain}/api/v1/turn/credentials",
                params={"apiKey": api_key},
            )
            resp.raise_for_status()
            return JSONResponse({"iceServers": resp.json()})
    except httpx.HTTPStatusError as e:      # never print e itself: its message carries the URL, and the URL the key
        print(f"[ice-config] Metered returned {e.response.status_code}, falling back to STUN")
        return JSONResponse(FALLBACK_ICE)
    except Exception as e:
        print(f"[ice-config] Metered fetch failed ({type(e).__name__}), falling back to STUN")
        return JSONResponse(FALLBACK_ICE)


# ---------------------------------------------------------------------------
# REST — Session management
# ---------------------------------------------------------------------------

@app.post("/session")
async def create_session(request: Request):
    if _limited(request, "session", 12):
        return JSONResponse({"error": "too many sessions, try again in a minute"}, status_code=429)
    session = sm.create_session()
    if session is None:
        return JSONResponse({"error": "busy, try again shortly"}, status_code=503)
    return JSONResponse({
        "session_id": session["id"],
        "expires_in": sm.SESSION_TTL_SECONDS,
        "qr_payload": f"/phone?session={session['id']}",
    })


@app.get("/session/{session_id}")
async def check_session(request: Request, session_id: str):
    if _limited(request, "check", 30):
        return JSONResponse({"valid": False}, status_code=429)
    # Reject anything that isn't 32 hex chars — no traversal, no injection
    if not _valid_session_id(session_id):
        return JSONResponse({"valid": False})
    session = sm.get_session(session_id)
    if session is None:
        return JSONResponse({"valid": False})
    return JSONResponse({"valid": True, "state": session["state"]})


# ---------------------------------------------------------------------------
# WebSocket — Signaling
# ---------------------------------------------------------------------------

@app.websocket("/ws/{session_id}/{role}")
async def websocket_endpoint(ws: WebSocket, session_id: str, role: str):
    # Validate session_id format before touching any state
    if not _valid_session_id(session_id):
        await ws.accept()
        await ws.close(code=4400)
        return
    await handle_websocket(ws, session_id, role)


# ---------------------------------------------------------------------------
# Health check — Render pings this
# ---------------------------------------------------------------------------

@app.api_route("/health", methods=["GET", "HEAD"])
async def health():
    # status only: live session counts would help someone time a guessing attack
    return JSONResponse({"status": "ok", "uptime_seconds": round(time.time() - _start_time)})