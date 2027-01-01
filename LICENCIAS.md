<!-- LICENCIAS.md -->
# Licencias de Widget Arena y de lo que lleva dentro

El código de Widget Arena es de enderHugin, con licencia MIT (`LICENSE`). Lo ajeno conserva la suya:

| Pieza | Para qué | Licencia | Se puede vender con el programa |
|---|---|---|---|
| Python 3.12 | Ejecutar el programa | PSF License 2.0 | Sí |
| Qt 6 y PySide6 | Ventanas, dibujo, sonido y páginas web | LGPL 3 | Sí, cumpliendo la LGPL (abajo) |
| Chromium (dentro de Qt WebEngine) | Widgets con páginas web | BSD y otras libres, LGPL en parte | Sí. Lista completa: `chrome://credits` |
| FFmpeg (dentro de Qt Multimedia) | Sonido y vídeo | LGPL 2.1 o posterior | Sí, cumpliendo la LGPL |
| NumPy | Cálculo de formas y cables | BSD de 3 cláusulas | Sí |
| certifi | Certificados para conexiones seguras | MPL 2.0 | Sí, sin modificarlo |
| PyWinRT (`winrt-*`) y typing_extensions | Arranque con Windows en la Microsoft Store | MIT y PSF 2.0 | Sí |
| Letras Kalam, Caveat y Patrick Hand | Notas | SIL Open Font License 1.1 | Sí, con el programa; no las letras sueltas |
| jsQR 1.4.0 | Leer el QR en la página del móvil y en la app de Android | Apache 2.0 | Sí |

La app de Android no lleva ninguna biblioteca ajena: usa el navegador del propio Android.

## Dibujos y personajes

- **Árbol de Navidad** (`defaults/regalos/arbol.wawidget`): un regalo de Valivan, dibujado por Jaime Luis Olguin Mesina. Gratis para usar y regalar; no se puede vender.
- **Tim**: personaje de La Casita sobre la Roca, todos los derechos reservados. Se vende aparte y no es parte del código MIT. Sus sonidos (`defaults/sonidos/tim-*.wav`) tampoco.

## Qt y la LGPL

Qt y PySide6 van sin modificar, en archivos sueltos dentro de `python/Lib/site-packages/PySide6`, separados del programa. Cualquiera puede
cambiarlos por otra versión compatible: el código del programa es público y `tools/store/hacer_msix.py` explica cómo se hace el paquete.
Los textos de la LGPL 3 y la GPL 3 están en `tools/store/licencias` (en el paquete de la Microsoft Store, en `app/licencias`).
Código fuente: <https://download.qt.io/official_releases/qt/>, <https://download.qt.io/official_releases/QtForPython/> y <https://ffmpeg.org/>.
