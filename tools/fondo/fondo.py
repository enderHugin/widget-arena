# fondo.py
"""Los fondos de escritorio a juego con el arbol, de dia y de noche: SVG propio -> JPG 4K para descargar y WebP para la pagina."""
import asyncio, os, random, sys
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright
SAL = sys.argv[1] if len(sys.argv) > 1 else '.'
def svg(cielo, luna, op, montes, nieve_pico, n1, n2, estrellas=False):
    r = random.Random(7); e = ''
    if estrellas:
        for _ in range(95):
            x, y = r.uniform(0, 160), r.random()**1.4*44
            if (x-118)**2+(y-24)**2 > 130: e += '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#fff" opacity="%.2f"/>' % (x, y, r.choice((.07, .09, .12, .17)), max(.15, .9*(1-y/50)))
        e += '<circle cx="118" cy="24" r="22" fill="url(#h)"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 90" width="3840" height="2160"><defs><linearGradient id="ci" x1="0" y1="0" x2="0" y2="1">%s</linearGradient>'
        '<radialGradient id="h"><stop offset="0" stop-color="#cfe0f2" stop-opacity=".38"/><stop offset="1" stop-color="#cfe0f2" stop-opacity="0"/></radialGradient></defs><rect width="160" height="90" fill="url(#ci)"/>%s'
        '<circle cx="118" cy="24" r="6" fill="%s" opacity="%s"/><path d="M0 62 28 40l16 12 22-22 26 26 18-12 28 22 22-14v48H0z" fill="%s"/><path d="M66 30 73.2 37.2 69 38.2 65.6 43 62.6 39.4 58.4 37.6z" fill="%s"/>'
        '<path d="M0 72c30-12 52-6 78-2s50 2 82-8v28H0z" fill="%s"/><path d="M0 82c40-9 90-4 160-9v17H0z" fill="%s"/></svg>') % (
        ''.join('<stop offset="%s" stop-color="%s"/>' % c for c in cielo), e, luna, op, montes, nieve_pico, n1, n2)
F = {'dia': svg((('0', '#2b5876'), ('.6', '#7fa8bd'), ('1', '#f3d9c0')), '#fff6e0', '.9', '#56788c', '#eef4f7', '#dfe9ee', '#f6fafc'),
     'noche': svg((('0', '#070d18'), ('.35', '#10243c'), ('.62', '#2b4f70'), ('.8', '#4a708f')), '#f1f4f8', '1', '#152b40', '#8ba5bc', '#2f4f6e', '#426789', True)}
async def m():
    async with async_playwright() as p:
        b = await p.chromium.launch(); g = await b.new_page(viewport={'width': 3840, 'height': 2160})
        for n, s in F.items():
            await g.set_content('<style>body{margin:0}svg{display:block}</style>' + s); await g.screenshot(path='/tmp/fondo_%s.png' % n)
        await b.close()
asyncio.run(m()); rng = np.random.default_rng(1)
for n in F:
    a = np.array(Image.open('/tmp/fondo_%s.png' % n).convert('RGB')).astype(np.int16); a += rng.integers(-1, 2, a.shape[:2])[..., None]          # un grano minimo: que el cielo no haga bandas
    i = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); i.save(os.path.join(SAL, 'fondo-valivan-%s.jpg' % n), quality=90, subsampling=0)
    Image.open('/tmp/fondo_%s.png' % n).convert('RGB').resize((1600, 900), Image.LANCZOS).save(os.path.join(SAL, 'fondo-%s.webp' % n), quality=84, method=6)
