"""The share thumbnail (frontend/static/og.png, 1200x630): the real page, shot by headless Chrome.

The poster's QR is redrawn to point at the live site, so anyone who scans the thumbnail lands there.
Needs the local server on 127.0.0.1:8765. Usage: .venv/Scripts/python art/scripts/shoot_og.py [live-url]
"""
import asyncio, base64, json, os, subprocess, sys, tempfile, time
import httpx, websockets

LIVE = sys.argv[1] if len(sys.argv) > 1 else 'https://useqrslb.onrender.com'
CHROME = r'C:/Program Files/Google/Chrome/Application/chrome.exe'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'frontend', 'static', 'og.png')
PORT = 9335


async def main():
    prof = tempfile.mkdtemp(prefix='og-chrome-')
    proc = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={PORT}', f'--user-data-dir={prof}',
                             '--hide-scrollbars', '--mute-audio', '--autoplay-policy=no-user-gesture-required', 'about:blank'])
    try:
        for _ in range(50):
            try:
                tabs = httpx.get(f'http://127.0.0.1:{PORT}/json').json(); break
            except Exception:
                time.sleep(.2)
        ws_url = next(t for t in tabs if t['type'] == 'page')['webSocketDebuggerUrl']
        async with websockets.connect(ws_url, max_size=2 ** 26) as ws:
            n = 0
            async def call(method, **params):
                nonlocal n; n += 1; me = n
                await ws.send(json.dumps(dict(id=me, method=method, params=params)))
                while True:
                    m = json.loads(await ws.recv())
                    if m.get('id') == me: return m.get('result', {})
            await call('Emulation.setDeviceMetricsOverride', width=1200, height=630, deviceScaleFactor=1, mobile=False)
            await call('Page.enable')
            await call('Page.navigate', url='http://127.0.0.1:8765/')
            await asyncio.sleep(9)                                   # the street, its layers and the session
            await call('Runtime.evaluate', awaitPromise=True, expression=f"""(async () => {{
              const q = document.getElementById('qrcode'); q.innerHTML = '';
              new QRCode(q, {{ text: {json.dumps(LIVE)}, width: 512, height: 512, correctLevel: QRCode.CorrectLevel.M }});
              q.classList.remove('hidden'); document.getElementById('spinner')?.classList.add('hidden');
              await new Promise(r => setTimeout(r, 600));
            }})()""")
            shot = await call('Page.captureScreenshot', format='png')
            open(OUT, 'wb').write(base64.b64decode(shot['data']))
            print('OG', os.path.abspath(OUT), os.path.getsize(OUT) // 1024, 'KB')
    finally:
        proc.terminate()


asyncio.run(main())
