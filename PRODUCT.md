# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Anyone sitting at a computer that is not theirs: college labs, libraries, print and cyber cafés, office kiosks. They have a link on their phone (Drive, a form, a doc) and need it open on that screen now, without logging into WhatsApp Web, email or anything else on a machine they don't trust, and without leaving anything behind.

## Product Purpose
QRSLB moves a link from a phone to a desktop browser. The desktop shows a QR code; the phone scans it, pastes a link, and the desktop opens it. Success means the link is open on the desktop within seconds, with no account, install or leftover session.

## Positioning
The link travels phone-to-desktop over a direct WebRTC DataChannel. The server only relays signaling and never sees the link. Sessions live in memory and expire after 10 minutes. No login on either side.

## Operating Context
- Desktop: a shared PC's browser, often a lab or café machine, viewed from a normal sitting distance. The QR code must scan reliably from a phone held at arm's length.
- Phone: the user's own phone, opened by scanning the QR code; one text field and one action.
- Pages: `frontend/desktop/index.html` (QR, countdown, received-link view) and `frontend/phone/index.html` (paste and send, sent confirmation). Plain HTML/CSS/JS served by FastAPI; no build step.

## Capabilities and Constraints
- Sends one message per session: an http(s) link (opened on the desktop) or plain text up to 3000 characters (shown, with a Copy button). Files do not exist yet.
- Desktop tries `window.open`; browsers often block it, so the "Open link" button is the dependable path.
- Session TTL 10 minutes; one desktop and one phone per session.
- TURN via Metered when `METERED_API_KEY` is set, otherwise STUN only.
- Name: QRSLB ("QR Secure Link Bridge"); the desktop page is titled "QRSLB · Whisper to the cat". The URL and repo stay `qrslb`.

## Brand Commitments
- The app is a pure-white pixel poster (#FFFFFF, never beige) hanging in a rendered night street. Three accents with fixed meanings: cyan for this screen, magenta for the phone, amber for the link and the time left. (User's direction, Dec 2026; DESIGN.md has the tokens.)
- The cat is the centre of the poster and acts out the session; the QR is secondary but must scan first time.
- The world: a future Tokyo under a surveillance state, in the spirit of 1984. The regime and its approved companies own every other light on the street; the poster is the one honest one. All regime and company content is fictional and in Japanese, translated by the hidden magnifying glass (WORLD.md).
- No taglines beyond the headline "Whisper to the cat." and "The cat brought you something."
- The privacy promise (peer-to-peer, the server never sees the link) lives on the About page (`frontend/about/index.html`), not on the poster. QRSLB is not marketed: the user uses it and shares it with people they introduce it to, so the poster carries no selling lines. (User's decision, Dec 2026.)
- The session countdown stays on the desktop.

## Evidence on Hand
No testimonials, usage numbers or press. Do not invent any.

## Product Principles
1. One glance, one action: each screen has a single job.
2. Leave nothing behind on a borrowed computer.
3. Say plainly what happens to the link.
4. The cat leads; the QR must still scan first time.
