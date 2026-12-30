"""Build index.html, snapshot key frames or render all frames in parallel (deterministic seek)."""
import json, sys, os, asyncio, math
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))

def build():
    w = json.load(open(os.path.join(HERE, 'words_placed.json')))
    src = open(os.path.join(HERE, 'index.src.html'), encoding='utf-8').read()
    open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(src.replace('__WORDS__', json.dumps(w, ensure_ascii=False)))

async def open_page(pw):
    b = await pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--disable-gpu', '--force-color-profile=srgb', '--hide-scrollbars'])
    p = await b.new_page(viewport={'width': 1080, 'height': 1920})
    p.on('console', lambda m: print('[console]', m.text) if m.type in ('error', 'warning') else None)
    p.on('pageerror', lambda e: print('[pageerror]', e))
    await p.goto('file://' + os.path.join(HERE, 'index.html') + '?clean=1', wait_until='load', timeout=120000)
    await p.wait_for_function('window.OPENER && window.OPENER.ready', timeout=120000)
    return b, p

async def seek(p, t):
    await p.evaluate('t => { window.OPENER.seek(t); return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }', t)

async def snap(times, out):
    os.makedirs(out, exist_ok=True)
    async with async_playwright() as pw:
        b, p = await open_page(pw)
        print('fonts', await p.evaluate("document.fonts.check('100px Anton') + ' ' + document.fonts.check('900 100px Unbounded')"))
        for t in times:
            await seek(p, t)
            await p.screenshot(path=f'{out}/s_{t:06.2f}.jpg', type='jpeg', quality=80)
        await b.close()

async def worker(pw, idx, frames, out, fps):
    b, p = await open_page(pw)
    for k, i in enumerate(frames):
        await seek(p, i / fps)
        await p.screenshot(path=f'{out}/f{i:05d}.jpg', type='jpeg', quality=94)
        if k % 120 == 0: print(f'w{idx}: {k}/{len(frames)}', flush=True)
    await b.close()

async def render(out, fps=60, dur=60.0, n=4):
    os.makedirs(out, exist_ok=True)
    total = int(round(dur * fps))
    todo = [i for i in range(total) if not os.path.exists(f'{out}/f{i:05d}.jpg')]
    chunk = math.ceil(len(todo) / n)
    async with async_playwright() as pw:
        await asyncio.gather(*[worker(pw, j, todo[j*chunk:(j+1)*chunk], out, fps) for j in range(n) if todo[j*chunk:(j+1)*chunk]])

if __name__ == '__main__':
    build()
    if sys.argv[1] == 'snap':
        asyncio.run(snap([float(x) for x in sys.argv[3:]], sys.argv[2]))
    elif sys.argv[1] == 'render':
        asyncio.run(render(sys.argv[2], n=int(sys.argv[3]) if len(sys.argv) > 3 else 4))
