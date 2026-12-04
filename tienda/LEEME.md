# Widgets de la tienda (cifrados)

Estos archivos **no** son parte del código MIT del programa: son widgets de pago, cifrados y firmados.
Solo se abren con un código de compra (Widget Arena › Canjear código). Cada uno lleva dentro su licencia
(por ejemplo, Tim es un personaje de La Casita sobre la Roca: todos los derechos reservados).

`tools/site_extras.py` los publica en `dl/tienda/` y escribe el catálogo `dl/tienda.json`. El instalador de cada
uno (`dl/instalar-<producto>.cmd`) lo hace py-installer con su `[[variant]]` de `py-installer.toml` (la imagen
de su ventana va aquí: `<producto>.png`). Formato y herramienta: `docs/FORMATOS-ARCHIVO.md`.

`<producto>.json` (opcional) acompaña a una versión nueva: `{"novedades": "...", "pack_minimo": N}`. El catálogo lo
copia y Widget Arena (desde el pack 229) ofrece la versión nueva a quien ya lo tiene, con esas novedades, si su
pack es N o mayor.
