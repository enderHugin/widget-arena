# escena247_web.py
# Lo que hace una persona en la pagina "Mis widgets" (Chrome sin pantalla), para t247.py: entrar por el enlace del QR, ver los widgets
# del ordenador, abrir una nota, escribir en ella, y pedir un codigo para enlazar otro ordenador. Escribe lo que ve, linea a linea.
import sys, json, time, re
from playwright.sync_api import sync_playwright
url, wid, shots = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else '')


def di(*a):
    print(*a, flush=True)


def esperar(pg, js, seg, paso=0.25):
    t = time.time()
    while time.time() - t < seg:
        try:
            v = pg.evaluate(js)
            if v:
                return v
        except Exception:
            pass
        time.sleep(paso)
    return None


with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 412, 'height': 860}, device_scale_factor=2, has_touch=True, is_mobile=True, locale='es-ES')
    pg.on('console', lambda m: di('CONSOLA', m.type, m.text[:200]) if m.type in ('error', 'warning') else None)
    pg.on('pageerror', lambda e: di('ERROR_PAGINA', str(e)[:300]))
    pg.goto(url)
    di('URL_TRAS_ENTRAR', pg.evaluate('location.href'))
    st = esperar(pg, '''(() => { const S = window.WAVER, e = S && S.equipos[S.sel];
        if (!e || !e.mesa) return null;
        const n = (e.mesa.widgets || []).length, i = Object.keys(e.imgs).length, r = Object.keys(e.recs).length;
        return (i >= n && n >= 2 && e.recs[%r]) ? {n, i, r, nombre: e.info.nombre, online: !!e.info.online, guardado: localStorage.getItem('wa-ver-codigo')} : null; })()''' % wid, 60)
    di('ESTADO', json.dumps(st))
    if shots:
        pg.screenshot(path=shots + '/w1_mapa.png')
    # mover la lupa con el dedo hasta la nota y tocarla
    rr = pg.evaluate('''(() => { const h = window.WAVER.hit.find(x => x[0].id === %r); return h ? h[1] : null; })()''' % wid)
    di('RECT', json.dumps(rr))
    x, y = rr[0] + rr[2] / 2, rr[1] + rr[3] / 2
    pg.mouse.move(x, y)
    pg.mouse.click(x, y)
    ok = esperar(pg, "document.getElementById('vista').classList.contains('on') && !document.getElementById('v-escribir').disabled", 30)
    di('VISTA', bool(ok), pg.evaluate("document.getElementById('v-nombre').textContent"))
    if shots:
        pg.screenshot(path=shots + '/w2_vista.png')
    h0 = pg.evaluate("window.WAVER.equipos[window.WAVER.sel].imgs[%r].h" % wid)
    pg.click('#v-escribir')
    esperar(pg, "document.getElementById('editor').classList.contains('on')", 5)
    di('TEXTO_ANTES', pg.evaluate("document.getElementById('e-hoja').innerText").strip()[:80])
    pg.evaluate("document.getElementById('e-hoja').innerHTML = '<p>Comprar pan y leche</p><p>y fruta</p>'")
    if shots:
        pg.screenshot(path=shots + '/w3_editor.png')
    pg.click('#e-guardar')
    di('GUARDADO', esperar(pg, "document.getElementById('aviso').textContent", 15))
    nueva = esperar(pg, "(() => { const i = window.WAVER.equipos[window.WAVER.sel].imgs[%r]; return i && i.h !== %r; })()" % (wid, h0), 45)
    di('IMAGEN_NUEVA', bool(nueva))
    if shots:
        pg.screenshot(path=shots + '/w4_vista_nueva.png')
    pg.click('#v-cerrar')
    # anadir otro dispositivo: QR y codigo corto
    pg.click('#b-mas')
    pg.click('#m-anadir')
    q = pg.evaluate("(() => { const c = document.getElementById('qr'); return [c.width, c.toDataURL().length]; })()")
    di('QR', json.dumps(q))
    if shots:
        pg.locator('#qr').screenshot(path=shots + '/w5_qr.png')
    pg.click('#a-cita')
    c = esperar(pg, "(() => { const t = document.getElementById('a-codigo').textContent; return /^[0-9A-Z]{4} [0-9A-Z]{4}$/.test(t) ? t : null; })()", 30)
    di('CITA', (c or '').replace(' ', ''))
    hecho = esperar(pg, "document.getElementById('a-codigo').textContent === '\\u2713' ? document.getElementById('a-cita-txt').textContent : null", 60)
    di('ENLAZADO', hecho)
    if shots:
        pg.screenshot(path=shots + '/w6_enlazado.png')
    b.close()
di('FIN_WEB')
