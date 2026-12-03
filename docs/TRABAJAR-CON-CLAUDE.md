# Cómo se trabaja en Widget Arena (para un hilo nuevo de Claude)

Este archivo resume lo que un hilo nuevo necesita saber para trabajar igual que los anteriores.
Léelo entero antes de tocar nada, y después `TODO.md` (normas y pendientes) y las últimas entradas de `NOVEDADES.md`.

## El dueño y cómo quiere las cosas
- **Idioma:** español, siempre. Informes cortos y honestos: qué se ha hecho, qué no, qué falta probar en su equipo.
- **Su equipo:** Windows (el principal), con 3 o más monitores a escalas distintas (100 %, 125 % y 150 %). También tiene que funcionar en macOS y Linux.
- **Normas que no se discuten** (están también en `TODO.md`):
  - Los diálogos que cambian el aspecto de algo lo muestran **en vivo** sobre lo de verdad, y **Cancelar lo deja todo como estaba**. Los selectores de color, igual.
  - No cambiar opciones de sitio en los menús sin que lo pida.
  - Rendimiento: mejorar **sin perder nada de calidad de imagen**.
  - No dar por hecho la causa de un problema (por ejemplo, «son los widgets transparentes»): medir antes.
  - Si algo no se ha podido probar de verdad (Windows real, varios monitores, QtWebEngine), decirlo.

## Cómo se entrega: por «packs»
Cada cambio que llega a los usuarios es un **pack** con número (`APP_PACK` en `widget_arena.py`).
1. `git pull` antes de empezar: **otros hilos también publican packs**. Mira el último número en `NOVEDADES.md`.
2. Haz el cambio en `widget_arena.py` y sube `APP_PACK` al número nuevo.
3. Escribe una prueba nueva `tests/tNNN.py` (ver abajo) y pasa la regresión completa.
4. Añade arriba en `NOVEDADES.md` una entrada `## Pack NNN · AAAA-MM-DD`, escrita para el usuario y no para un programador.
5. Haz un commit con el mensaje `Pack NNN: <resumen>` y súbelo con `git push` a `main`.
6. Espera a que termine bien el workflow de Pages (`gh run list --limit 1 --json headSha,status,conclusion`). La web publica `dl/update.json` con el pack nuevo, y los programas instalados se actualizan solos.
7. Para entregárselo: `git archive --format=zip -o ../widget-arena-repo.zip HEAD`, y envía el zip con un informe corto.

## El código
- `widget_arena.py`: todo el programa en **un solo archivo** (unas 35.000 líneas, PySide6/Qt 6).
- **El archivo es casi todo ASCII:** los acentos en las cadenas se escriben como `á`, `ñ`, etc.
- Los cambios se marcan con comentarios `# [PACKNNN] por qué`. Así `grep PACKNNN` encuentra todo lo de un pack.
- Piezas principales:
  - `WidgetManager`: lo gobierna todo: widgets, sets (perfiles), ranuras, bandeja, atajos, guardado y actualizaciones.
  - `StickerWindow`: cada widget es una ventana propia, sin marco y con fondo transparente.
  - `ConnectorOverlay` / `ConnectorOverlayGroup`: los cables, en una ventana transparente por pantalla, con capa partida al arrastrar (packs 210-213).
  - `ArrowLayer` / `_ArrowOverlay`: las flechas.
  - `_UnderVeil`: el desenfoque de lo que se ve a través de un widget translúcido.
  - `HotkeyManager` + `HOTKEY_COMMANDS`: todos los atajos configurables.
  - `WaPack`: los packs de estilos `.wapack` (formato en `docs/FORMATO-WAPACK.md`; el resto de formatos en `docs/FORMATOS-ARCHIVO.md`).
  - Escala de monitores (Pack 213): en Windows, por defecto, una sola escala para todos (`pantallas.json`, menú *Monitores con distinta escala*).
  - Actualizaciones: `pyi_update.py` (el actualizador común de py-installer).

## Pruebas (`tests/`)
- `tests/runtest.sh tNNN.py [app.py]` ejecuta una prueba sobre una copia limpia del programa, sin pantalla (Qt offscreen).
- `tests/regresion.sh` las ejecuta todas, 6 a la vez, y solo muestra las que fallan.
- Cómo es una prueba: empieza con `exec(open(D + '/head.py').read())`, crea `mgr = wa.WidgetManager(app, None)`, comprueba cosas con `ok(cond, 'mensaje')` y termina imprimiendo `FIN OK`.
- **Menús en las pruebas:** no se puede sustituir `QMenu.exec` en PySide6 (se cuelga). Usa un `QTimer` que mire `QApplication.activePopupWidget()`, lea o pulse la acción y cierre el menú.
- **Pruebas que a veces fallan solo por la carga** al ir en paralelo: t199, t203, t210b, t211, t211b y t215 (miden tiempos, comparan imágenes o simulan clics). Repítelas solas antes de darlas por rotas.
- t210b necesita dos pantallas falsas: `regresion.sh` ya le pasa `pantallas_2.json`.

## La web
- `site/index.html` + `py-installer.toml` (instaladores, con [py-installer](https://github.com/enderHugin/py-installer)) + `tools/site_extras.py` → `.github/workflows/pages.yml` → https://enderhugin.github.io/widget-arena/ (antes de publicar instala de verdad en Windows)
- Visitas y descargas: GoatCounter (`enderhugin.goatcounter.com`, código `SITE.goatcounter` en `site/index.html`). El contador público para enseñar las descargas en la web está desactivado en GoatCounter.
- Google Search Console: verificado con `site/google90bee15042533fc7.html`. **No borrar ese archivo.** `tools/site_extras.py` genera `sitemap.xml`.

## La tienda (pack 225)
- Formato y herramienta: [FORMATOS-ARCHIVO.md](FORMATOS-ARCHIVO.md#widgets-de-la-tienda-desde-el-pack-225) y `tools/tienda.py`.
- **La clave privada y la lista de códigos nunca van al repositorio** (`.gitignore` las bloquea). El programa solo lleva las claves públicas (`TIENDA_CLAVES`).
- Los dibujos de lo que se vende (Tim...) tampoco van al repositorio: el código es MIT, los personajes no.
- Para añadir códigos o un widget nuevo hace falta la carpeta privada: pídesela al dueño para esa sesión.
