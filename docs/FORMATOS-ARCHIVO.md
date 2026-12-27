# Archivos `.waset`, `.wawidget`, `.wapaper` y `.waframe` (y animaciones `.anim.png`)

Cuatro tipos de archivo para llevar tu trabajo de un equipo a otro o compartirlo. Todos son un `.zip` con la misma estructura (los packs `.wapack` son otro formato, en [FORMATO-WAPACK.md](FORMATO-WAPACK.md)).

| Extensión | Qué lleva | Qué hace al cargarlo |
|---|---|---|
| `.waset` | Widgets con su jerarquía y cables: un árbol, o todos los del set activo; opcionalmente la configuración y los atajos | Agregarlos, guardarlos como un set nuevo o reemplazar el set activo |
| `.wawidget` | Un widget (aspecto y contenido) | Se añade a Mis widgets, o sustituye el aspecto de un widget |
| `.wapaper` | Una forma de papel (forma, colores, borde, sombra), sin texto ni posición | Se añade a tus formas de papel, o se aplica a un widget conservando su texto |
| `.waframe` | Un marco: sus parámetros (grosor de cada lado, color o degradado, bisel, textura, sombras, forma) y una miniatura `preview.png` | Se guarda en *Mis marcos* (carpeta `marcos/` de los datos); desde el editor de marcos o el menú *Aspecto → Marco* del widget se pone en un widget conservando su tamaño |

## Contenido del zip

```
wa.json       {"format": "widget-arena-file", "format_version": 1, "kind": "set" | "widget" | "paper" | "frame", "app_pack": N, "created": "...", "images": N}
data.json     lo mismo que llevaba el .json de siempre (ver abajo)
images/...    imágenes de capa
sticky/...    imágenes de notas
frames/...    marcos
```

- Se reconocen por el contenido (`wa.json`), no por la extensión: renombrar un `.waset` no lo rompe.
- Desde el pack 221 se abren con doble clic (Windows y Linux; *Ajustes › Integraciones*). Un `.wawidget` pone el widget en el escritorio.
- `data.json` de un `.waset` es `{id_de_widget: estado, ..., "__config__": {...}}`; `__config__` puede llevar `arbol` (qué árbol es), `settings` y `hotkeys`. De un `.wawidget` o un `.wapaper`, es el *template* del widget. De un `.waframe` es `{"name": "...", "frame_shape": {parámetros}}`: sin imágenes de marco, que se dibujan al ponerlo. El editor de marcos también lee y escribe un `.json` con `{"frame_shape": {...}}` (el que copia *Copiar marco*).
- Las imágenes están en el zip con su ruta portable (`images/x.png`, `sticky/x.png`, `frames/x.png`); las capas de `data.json` apuntan a `widget_arena_data/<carpeta>/<nombre>`. Al cargar, se copian a la carpeta de datos **sin pisar nada**: lo idéntico se salta y una imagen distinta con el mismo nombre entra como «nombre (importado).png».
- **Las formas de papel no se guardan como bitmap**: su imagen se redibuja desde sus parámetros (`base_note`).
- Los `.json` de versiones anteriores (con las imágenes en base64) se siguen leyendo, y se pueden escribir eligiendo ese tipo al guardar.
- Nunca incluye datos de Telegram.

# Animaciones (`.anim.png`, desde el pack 219)

Una animación es **un PNG normal**: una hoja con todos los fotogramas en rejilla y su descripción en un bloque de texto del propio PNG (clave `WidgetArenaAnim`). Cualquier visor de imágenes la abre. Viaja en packs, `.wawidget` y copias como cualquier otra imagen de capa, y los efectos de imagen (tono, brillo…) se aplican una sola vez a toda la hoja.

```
{"v": 1, "fw": 80, "fh": 64, "cols": 3, "n": 9, "fps": 12, "default": "quieto",
 "att": [{"name": "andar",     "start": 0, "count": 4, "fps": 8,  "loop": true},
         {"name": "quieto",    "start": 4, "count": 2, "fps": 12, "loop": true},
         {"name": "saltar",    "start": 6, "count": 3, "fps": 12, "loop": false, "next": "quieto"},
         {"name": "andar_izq", "start": 0, "count": 4, "fps": 8,  "loop": true, "flip": true}]}
```

- `fw` × `fh` es el tamaño de cada celda. El fotograma `i` está en la columna `i % cols` y la fila `i // cols`.
- Cada actitud es un tramo de fotogramas (`start`, `count`), con sus fotogramas por segundo (`fps`). Si no se repite (`loop: false`), al terminar se queda en el último fotograma o pasa a la actitud `next`. Con `flip`, los fotogramas se ven en espejo (así se reutilizan, por ejemplo, para andar hacia el otro lado).
- `default` es la actitud con la que empieza.
- `scale` y `look` (desde el pack 223): `scale` es el tamaño en pantalla de un widget nuevo respecto al dibujo. `look` es desde dónde mira, en fracciones del fotograma (la cabeza). En el `anim.json` se escriben `"escala": 0.5` y `"mirar_centro": [0.59, 0.33]`.
- `waist` (desde el pack 230): la cintura, en fracción del alto del fotograma. Con el ratón encima del personaje de la cintura para abajo, mira abajo, al ratón (con su actitud de papel `mirar`); de la cintura para arriba, la de papel `encima`. Sin `waist`, todo el personaje cuenta como `encima`. En el `anim.json` se escribe `"cintura": 0.85`.
- `nocut` y `exit` (desde el pack 233): `nocut` es la lista de actitudes que **no se cortan**: mientras una de ellas no ha terminado (si se repite, hasta acabar la vuelta), el clic, el doble clic, mirar, encima y pasear esperan; el último clic queda apuntado y se hace al terminar. El doble clic que sigue a un clic (en menos de 0,6 s) sí cambia la del clic, porque es el mismo gesto. `exit` es la actitud de **cuando el ratón se va** después de `encima` (para despedirse); al terminar, vuelve a la suya. Sin `exit`, al irse el ratón vuelve a la suya directamente. En el `anim.json` se escriben `"no_cortar": ["saltar", "saludar"]` y `"al_salir": "despedir"`.
- `pixel` (desde el pack 222): pixel art. Se escala sin suavizar, y un widget nuevo sale a un múltiplo exacto del dibujo. En el `anim.json` de una carpeta, también `"pixel": true`.
- `role` (desde el pack 220) es el **papel** de la actitud en el comportamiento del widget:

  | Papel | Para qué |
  |---|---|
  | `andar` | Andar hacia la derecha cuando pasea o, con Ctrl + clic, cuando sigue al puntero (desde el pack 258). |
  | `andar_izq` | Andar hacia la izquierda. Si no hay, se usa `andar` en espejo. |
  | `mirar` | Mirar al ratón. El fotograma 1 mira de frente (ratón encima de la cara). Los demás son direcciones repartidas por igual, empezando a la derecha y en contra del reloj: con 9 fotogramas, derecha, arriba-derecha, arriba, arriba-izquierda, izquierda, abajo-izquierda, abajo y abajo-derecha. |
  | `encima` | Con el ratón encima (si hay `waist`, de la cintura para arriba). |
  | `clic` | Al hacer clic. Si no se repite, al terminar vuelve a la suya. |
  | `doble` | Al hacer doble clic (desde el pack 227). Si no hay, el doble clic repite la de `clic`. En un widget animado el doble clic **no lo oculta** (eso, en su menú o con Ctrl + doble clic, que oculta todos). |

  Si una actitud no dice su papel, se deduce del nombre: andar/caminar/walk, andar_izquierda/walk_left, mirar/ojos/look, encima/contento/hover, clic/tocar/saltar/jump, doble/doble_clic/double_click.
- En el widget, la capa 2 lleva `"anim": {"att": "...", "paused": false, "speed": 1.0, "flip": false, "pixel": true, "eyes": true, "react": true, "walk": false, "walk_every": 60}`:
  - `att`: la actitud elegida (la suya).
  - `paused`: la pausa.
  - `speed`: la velocidad (multiplica los fps).
  - `flip`: el espejo de todo el widget.
  - `pixel`: si se escala sin suavizar; si no está, lo que diga la hoja.
  - `eyes`, `react` y `walk`: si mira al ratón, si reacciona (encima y clic) y si pasea.
  - `walk_every`: cada cuántos segundos pasea, más o menos.
  - Las opciones que no están se toman como activas, salvo `walk`, que desde el pack 258 está apagada mientras no diga `true`. El comportamiento no cambia lo guardado, salvo la posición al acabar un paseo, que no entra en deshacer.

## Montarla desde una carpeta

*Nuevo widget de otro tipo › Animado…* (bandeja) o *Contenido › Capa 2 › Poner una animación…* (menú del widget) la montan:

```
mi-personaje/
  quieto/   01.png 02.png …        una subcarpeta por actitud: sus imágenes son los fotogramas, en orden natural (2 antes que 10)
  andar/    01.png … 08.png        PNG con fondo transparente; también vale un GIF o WebP animado dentro
  saltar/   01.png … 06.png
  anim.json                         opcional
```

```
{"fps": 12, "inicial": "quieto",
 "actitudes": {"andar":     {"fps": 10, "papel": "andar"},
               "saltar":    {"repetir": false, "luego": "quieto", "papel": "clic"},
               "andar_izq": {"espejo_de": "andar", "papel": "andar_izq"},
               "mirar":     {"papel": "mirar"}}}
```

- Si los fotogramas no son todos del mismo tamaño, cada uno va centrado y apoyado abajo en una celda del tamaño del mayor, para que los pies queden en el suelo.
- La imagen no se reescala, salvo que la hoja pase de 24 millones de píxeles: entonces se reducen todos los fotogramas por igual, y el diálogo lo avisa.
- Una carpeta sin subcarpetas es una sola actitud. También se pueden elegir imágenes sueltas o un GIF / WebP animado.
- **Comprimida** (desde el pack 232): la carpeta también vale metida en un `.zip`, con la carpeta dentro o con su contenido en la raíz, y da igual la extensión (aunque sea `.wawidget`). *Cargar un archivo*, el doble clic o arrastrarla abren la ventana con ella ya cargada. Se descomprime aparte (solo las imágenes y el `anim.json`; hasta 400 MB y 4000 archivos) y se borra al terminar. Un `.zip` con `wa.json`, `pack.json` o `data/` no se toma por una animación.

# Widgets de la tienda (desde el pack 225)

Un widget que se vende es un `.wawidget` que solo se abre con un **código de compra**. Lo prepara quien vende con `tools/tienda.py`; el programa solo sabe comprobarlo.

## Contenido del zip
| Archivo | Qué es |
|---|---|
| `wa.json` | Como en cualquier archivo propio (`kind: widget`), con `"tienda": true` y el producto |
| `data.json` | Una nota que dice «actualiza Widget Arena para abrirlo»: es lo que ven las versiones anteriores al pack 225 |
| `tienda.json` | La descripción: producto, nombre, autor, enlace, licencia, versión, huella SHA-256 del contenido y la lista de códigos |
| `tienda.sig` | La firma Ed25519 de `tienda.json`, en hexadecimal |
| `contenido.bin` | El `.wawidget` de verdad, cifrado |

- **Firma.** `tienda.json` va firmado con la clave privada de quien vende (`clave`: su id). El programa lleva las claves públicas en `TIENDA_CLAVES` y rechaza el archivo si la firma no cuadra: no se puede cambiar el contenido ni añadir códigos.
- **Códigos.** `PRODUCTO-XXXX-XXXX-XXXX-XXXX`: 16 caracteres en base 32 de Crockford (sin I, L, O ni U), 15 al azar y uno de control que detecta casi todas las erratas. Al escribirlo dan igual las mayúsculas, los guiones y el prefijo, y la O vale como 0 y la I o la L como 1.
- **Del código solo va su huella.** Por cada código, `tienda.json` lleva `[sha256("wa-tienda/chk/producto/código")[:16], clave ⊕ sha256("wa-tienda/key/producto/código")]`. Con el código bueno se saca la clave del contenido; sin él no se puede descifrar, y de la huella no se puede sacar el código.
- **Cifrado.** XOR con un flujo BLAKE2b con clave (32 bytes al azar por archivo) y un nonce de 16 bytes.
- **Al abrirlo** el programa comprueba la firma, pide el código una sola vez (queda en `tienda_compras.json` de los datos: *Tienda de widgets › Mis compras*) y lo importa como cualquier `.wawidget`, con la marca `tienda` en sus datos.
- **Un widget con la marca `tienda` no se exporta** (ni suelto ni en un set, un árbol o un pack). En su menú, *Aspecto › Widget › Ver en la tienda...* abre su enlace.
- Es una protección contra copiar el archivo sin más, no contra quien sepa programar: el programa es de código abierto.

## Preparar un widget para venderlo (`tools/tienda.py`)
Todo va en una **carpeta privada** fuera del repositorio (la herramienta se niega a usar una que esté dentro): la clave privada y la lista de códigos.

```bash
python tools/tienda.py claves     --carpeta ~/tienda-privado --id valivan-2     # solo para una clave nueva; su pública va en TIENDA_CLAVES
python tools/tienda.py codigos    --carpeta ~/tienda-privado --producto tim --cuantos 500
python tools/tienda.py empaquetar --carpeta ~/tienda-privado --producto tim --widget tim.wawidget --salida tim-tienda.wawidget \
       --nombre Tim --autor Valivan --url https://valivan.shop/... --licencia "..."
python tools/tienda.py comprobar  tim-tienda.wawidget TIM-XXXX-XXXX-XXXX-XXXX
```
- `codigos` añade un lote al registro (`codigos_tim.json`) y escribe `codigos_tim_lote_N.csv`, un código por línea, para cargarlo en la tienda (por ejemplo, en un módulo de PrestaShop que entrega un código por pedido).
- `empaquetar` usa **todos** los códigos del registro: cuando se añade un lote se vuelve a empaquetar y se cambia el archivo de la tienda; los códigos ya vendidos siguen valiendo.
- La herramienta usa el mismo código que el programa (el bloque `TIENDA-NUCLEO` de `widget_arena.py`, solo biblioteca estándar) y no necesita Qt.

## Canjear un código y los archivos publicados (desde el pack 226)
- Los `.wawidget` de la tienda van en `tienda/` (cifrados: sin código no se abren). `tools/site_extras.py` los publica en `dl/tienda/<producto>.wawidget` y escribe:
  - `dl/tienda.json`: el catálogo, `{"v": 1, "productos": {"tim": {"nombre", "autor", "tienda" (dónde se compra), "url", "sha256", "bytes", "version", "novedades", "pack_minimo", "instalador"}}}`. `version` sale del manifiesto firmado; `novedades` y `pack_minimo` (el pack de Widget Arena que necesita esa versión) salen de `tienda/<producto>.json`, si existe.
  - `dl/instalar-<producto>.cmd` lo genera py-installer, uno por cada `[[variant]]` de `py-installer.toml` (id = producto, `code_prefix`, `code_check = "crockford16"`, `args = ["--canjear", "{code}"]`, una imagen en `tienda/`). Pide el código al empezar (comprueba la letra de control), instala el programa y lo abre con `--canjear CÓDIGO`. El catálogo lo enlaza en `instalador`.
- **Canjear código** (bandeja): las letras del principio del código dicen el producto, el catálogo dice de dónde se baja, y el archivo se guarda en `tienda/` de los datos. Luego se comprueba la firma y que el código lo abre, y se pone en el escritorio. Si el código no abre el archivo guardado, se baja otra vez una sola vez, por si es de un lote nuevo.
- **Lote nuevo de códigos:** `tools/tienda.py codigos` y luego `empaquetar` (con `--unico` si es un personaje: solo uno por set; el manifiesto firmado lo dice con `"unico": true`) con salida `tienda/<producto>.wawidget` (y, para un producto nuevo, su `[[variant]]` en `py-installer.toml`). Después se sube el repositorio y se cargan los códigos del CSV en la tienda.
- **Tienda PrestaShop 1.6** (valivan.shop, para Tim): el módulo `tools/prestashop/valivancodigos` entrega un código por unidad cuando el pedido pasa a pagado. En la confirmación, en *Mis pedidos* y en el correo hay un botón que descarga `instalar-<producto>.cmd` **con el código ya dentro** (el módulo añade `set "WA_CODIGO=..."` tras `@echo off`; el cliente solo pulsa Instalar). El enlace lleva la clave del pedido. El correo solo se manda si el pago se confirma después (transferencia, el panel...), salvo que se marque «Mandarlo siempre». Se sube desde *Módulos › Añadir nuevo módulo* (zip de la carpeta) y los códigos se cargan en su *Configurar*. Prueba sin PrestaShop: `php tools/prestashop/prueba_valivancodigos.php`.

## Comprar con un clic y personajes de regalo (desde el pack 257)
- **`dl/instalar-arbol.cmd`, `-macos.zip`, `.desktop` y `.sh`** (`[[variant]]` sin código en `py-installer.toml`): instala y abre con `--regalo arbol`. En un equipo nuevo, el árbol sale solo, como con un código de la tienda. Página para compartir: `/arbol/`.
- **Tim se asoma** (actitud `asoma` del árbol) y un clic en él abre `/tim/`, que salta a la tienda. El destino se cambia en `site/tim/index.html` (`DESTINO`), sin tocar el programa.
- **Módulo 1.3.0:** `index.php?fc=module&module=valivancodigos&controller=quiero&producto=tim` pone el widget en el carrito y va directo a pagar. Cuando esté subido a la tienda, ese es el `DESTINO` bueno.
- **Sonidos:** `defaults/sonidos/` (ver su `LEEME.md`).

## Versiones nuevas de un widget de la tienda (desde el pack 229)
- Se empaqueta con `--version N` (mayor que la anterior) y, si hace falta, se escribe `tienda/<producto>.json`: `{"novedades": "lo que cambia, en una frase", "pack_minimo": 229}`.
- Cuando el programa mira si hay actualizaciones (a los 40 s de abrirse, cada `UPDATE_WATCH_MS` y con *Buscar actualizaciones*), lee el catálogo. Por cada widget de *Mis compras* con una `version` mayor que la suya y un `pack_minimo` que él cumple, baja el archivo y lo comprueba con el código guardado (en otro hilo). Después lo ofrece.
- **Actualizar** cambia el widget en el set activo, en los apartados en memoria y en los guardados. Conserva la geometría, el papel y los ajustes de la animación del widget; del nuevo se toman el dibujo (`layer2.type` y `content`) y lo que el viejo no tenía. Si el dibujo nuevo tiene otras proporciones, las capas toman las del nuevo, escaladas al ancho que tenía la capa 2: no se deforma.
- **Ahora no** guarda `saltar: <versión>` en *Mis compras*: esa versión no se vuelve a ofrecer sola.
- **Antes de sacar la ventanita** (desde el pack 231) se vuelve a mirar todo, porque desde que se miró en la tienda pudo cambiar: nunca hay dos a la vez (mientras una está abierta, el vigilante no vuelve a mirar y *Buscar actualizaciones* la trae delante); no sale si ya está en esa versión ni, sola, si ya se contestó *Ahora no*; si hay otra ventana o un menú abierto o se está arrastrando algo, espera y lo reintenta cada `TIENDA_REINTENTO_MS` (hasta `TIENDA_REINTENTOS` veces; buscando a mano no espera); y si el widget no está en ningún set, no pregunta: apunta la versión nueva en *Mis compras*.
- **Un cambio de formato** (por ejemplo, un personaje en vectorial en vez de fotogramas) se publica igual, con el `pack_minimo` del Widget Arena que lo entiende. Las versiones anteriores siguen con la que tienen hasta que Widget Arena se actualiza; entonces se les ofrece la nueva.

# Mis dispositivos y el mapa de widgets (desde el pack 237)

- **`dispositivos.json`** (en los datos, aparte del set: no viaja en copias ni en sets):
  - `id`: este equipo, al azar. Si los datos se copian a otro ordenador (cambia `host`), se crea otro.
  - `host`, `nombre` (el que ven los demás), `codigo` (el del grupo) y `compartir`.
  - `mapa`: `nav` (los ajustes del navegador: `centro` y `periferia` de 0 a 1, `c1`, `c2` y `c3` de 0 a 100, `tension` de -3 a 3, `zona` `widgets` o `pantallas`, `suave` en segundos; desde el pack 242, `tam` (el radio de la lupa, de 0,12 a 0,70 del lado corto de la pantalla), `recuadros` (`suaves`, `no` o `si`) y `auto` (pararse encima de un widget lo abre)), `lupa` (si estaba puesto) y `auto` (el zoom automático).
  - `servidor` (opcional): otro servidor, como `host:puerto` o `tls://host:puerto`.
- **Servidor:** MQTT 3.1.1, por omisión `broker.hivemq.com`, primero por TLS en el 8883 y si no en el 1883. El cliente es propio y solo usa la biblioteca estándar: `DispMqtt`, con QoS 0, mensajes retenidos y último deseo, y se reconecta solo.
- **Código del grupo:** `WA-` y 20 caracteres en base 32 de Crockford (95 bits al azar más uno de control). De él salen, con BLAKE2b, el nombre de los temas (`grupo`) y dos claves: la de cifrar y la de la etiqueta.
- **Cifrado de cada mensaje:**
  - Forma: `W1` + nonce (16) + datos cifrados + etiqueta (16).
  - Los datos se cifran con XOR con el flujo BLAKE2b de la tienda.
  - La etiqueta es BLAKE2b con clave sobre el nonce, el tema y los datos cifrados. Un mensaje de otro tema no vale.
  - Lo cifrado es la longitud del JSON comprimido (4 bytes), el JSON comprimido con zlib y, a veces, un cuerpo binario.
- **Temas**, bajo `wa/v1/<grupo>/d/<equipo>/`:

  | Tema | Retenido | Qué lleva |
  |---|---|---|
  | `info` | sí | `online`, `nombre`, `so`, `pack`, `desde`, `visto`, `compartir`. El último deseo es `online: false`. |
  | `mesa` | sí | `t`, `nombre`, `nativo`, `set`, `pantallas` y `widgets` (ver abajo). |
  | `img/<widget>` | sí | `{h (huella), fmt, w, h_}` + la imagen WebP o PNG de cómo se ve, de 256 KB como mucho. |
  | `pide` | no | `{de, req, wid}`: piden una copia. |
  | `resp` | no | `{req, i, n, ok, meta \| error}` + un trozo del `.wawidget` (128 KB). |
  | `mira` | no | `{de}`, cada 20 s mientras alguien mira. Entonces las imágenes se revisan cada 6 s; sin nadie mirando, cada 10 min. |

  Las imágenes de otro equipo solo se piden (suscripción) mientras se le está mirando en el mapa.
- **`mesa`:**
  - `pantallas`: `r` y `a` (rectángulo y área útil) en el espacio de la mesa; `l` y `la` en coordenadas de Qt; `dpr`, `n` y `p` (la principal). Están ordenadas de izquierda a derecha.
  - `widgets`, de abajo arriba: `id`, `nombre`, `r`, `l`, `p` (su pantalla), `top`, `z`, `padre`, `tienda`, desde el pack 249 `col` (el color de la nota, `#rrggbb`: el de sus cables en el mapa) y desde el pack 250 `plegado` e `indep` (sus hijos plegados; su posición independiente de la de su padre).
  - En Windows, `r` va en píxeles reales, como los coloca Windows (`nativo: true`). En macOS y Linux, en los puntos del sistema.
- **Colocación de una copia** (`disp_lugar`):
  - Pantalla: la del mismo número si aquí hay tantas como allí; si no, la del mapa.
  - Dentro de ella, la misma fracción del hueco libre del área útil, en cada eje. Así se conserva el sitio y cabe entera.
- **El navegador** (desde el pack 238): en cada eje, el foco es el punto del mapa en la misma fracción que el ratón en la pantalla, y los bordes del mapa van a los bordes de la pantalla.
  - A cada lado del foco, el zoom empieza en el del centro y baja hasta el de la periferia según la curva `1, C1, C2, C3, 0` (un Bézier de grado 4 con tensión), estirada para que ese lado llene justo su parte de pantalla.
  - Al entrar en un widget, el foco pasa a ser todo el widget, al 100 %.
- **La lupa redonda** (desde el pack 242; sustituye a la de cada eje):
  - Base: el mapa (`zona`) entero encajado en la pantalla sin deformar, con 14 px de margen: `X = ox + a·x`, `Y = oy + a·y`.
  - Alrededor del ratón, un círculo de radio `R = tam · min(ancho, alto)`. Un punto a distancia `r < R` del ratón (en la base) se lleva a `lado(r)` en la misma dirección. `lado` es el mismo de cada eje del pack 238 con `L = S = R`, zoom del centro `centro/a` y del borde `periferia/a` (como mucho 0,995). Fuera del círculo, nada cambia.
  - Pararse encima: si el ratón va a menos de 90 px/s durante 0,38 s sobre un widget (y la lupa ya está en su sitio), se entra en él. El widget sale a su zoom (`zl` o el 100 %, lo que quepa), con el punto que había bajo el ratón otra vez bajo el ratón, sin salirse de la pantalla. Se sale al pasar 24 px fuera de él.
  - Desde el pack 249, `periferia` es el zoom del mapa fuera de la lupa (1 = tamaño real): `a = max(encaje, periferia · z100)`. En el eje en el que `a · B` no cabe (con sus 14 px de margen), el mapa se desplaza con el ratón: con el ratón en la fracción `u` de la pantalla (quitando un 2,5 % a cada lado), el borde izquierdo del mapa queda en `14 + u · (ancho − 28 − a · B)`. Dentro del círculo, `lado` tiene de zoom del centro `centro/a` y de valle `MAPA_VALLE = 0,35` (del zoom del mapa).
  - Con los widgets de otro equipo (pack 249), pararse encima son 0,15 s y se entra y se sale sin animación.
  - Los cables (pack 249): de cada widget a su `padre`, la curva en S de los del escritorio entre sus centros, con el color de cada nota avivado (`col`).

## Órdenes a la casa de un widget (desde el pack 250)
- El menú de clic derecho de la copia de un widget de otro equipo es el de siempre, construido sobre un gestor «huésped» con los widgets de su mesa. Lo que cambia el contenido del widget va por la sincronización. Lo que cambia su sitio o su familia es una orden a su casa.
- **Tema**, retenido: `wa/v1/<grupo>/d/<casa>/o/<id>`, cifrado como lo demás. Cuerpo: `{op, w, a, de, t, id}`, con `id` de 16 cifras hexadecimales, aleatorio. Como mucho 120 KB.
- La casa la hace una sola vez (guarda las últimas 300 `id` hechas en su índice) y la borra del servidor (mensaje vacío retenido). Si está apagada, la hace al encenderse.
- **`op` y `a`:**
  - `mostrar` `{on: true|false|null}`, `encima` `{on}`, `plegar` `{}`, `independiente` `{on}`, `desvincular` `{}`, `enlazar` `{padre}` (`w` pasa a ser hijo de `padre`), `eliminar` `{}`.
  - `clonar` `{independiente}`, `clonar_arbol` `{}`, `hijo` `{independiente, exacto}`, `flecha` `{a, etiqueta}`, `sin_flechas` `{}`, `predeterminado` `{n: 1|2}`.
  - `temporizador` `{t: segundos desde 1970, msg}`, `sin_temporizador` `{}`.
  - `mover` `{dx, dy}`: en píxeles lógicos; se mueven `w` y los que le siguen al arrastrarlo.
  - `pegar_arbol` `{datos}`: el árbol tal como queda en el portapapeles al copiarlo.
- Un equipo con un pack anterior al 250 no las entiende: quien las pide mira el `pack` de su `info` y no las manda.

## La sincronización (desde el pack 240)
- **Cada widget tiene un equipo «de casa»**, el que lo tiene en su set activo. Solo allí se coloca: su sitio, `enabled`, `parent_id` y `collapsed` no viajan como cambio. En los demás equipos, su copia vive en el mapa y se usa con `EspejoWindow`, una ventana que no entra en el set.
- **Registro**, retenido en `wa/v1/<grupo>/d/<casa>/w/<widget>`: `{v, por, t, h, activo, nombre, tienda?, assets: {ruta_portable: [sha256, bytes]}, st | st_sha}`.
  - `st` es el contenido: `template_data` (con su `geometry`, solo informativa), `custom_name` y `template_name`. Las rutas de las imágenes van en forma portable, como en un `.wawidget`.
  - Un estado de más de 150 KB viaja como un archivo aparte (`st_sha`).
  - `h` es la huella del contenido sin la posición.
  - `activo: false` quiere decir que ya no está en el set activo de su casa (se conserva).
  - Un widget de la tienda va con `tienda: true` y sin contenido.
- **Versiones:** gana la mayor `(v, por)`.
  - Un cambio hecho fuera de la casa se publica en el tema de la casa con `v` + 1 y `por` = quien lo hizo. La casa lo aplica en el widget de verdad, conservando la posición, y entra en su historial: Ctrl+Z lo deshace.
  - Si el servidor tiene una versión más vieja que la de un equipo, ese equipo la vuelve a publicar.
- **Imágenes y páginas**, por su SHA-256:
  - Van en trozos retenidos de 96 KB en `wa/v1/<grupo>/a/<sha>/<n>`, con `{n, i}`.
  - Quien no las recibe en 12 s las pide en `wa/v1/<grupo>/pa` (`{sha, de}`), y quien las tenga las vuelve a subir.
  - Se suben a 160 KB cada medio segundo como mucho.
- **En el disco**, en `datos/sincro/`:
  - `indice.json`, con `propios`, `replica`, `subidos` y `pendientes`;
  - `estados/<casa>/<widget>.json`, el último registro de cada widget de otro equipo;
  - `versiones/<casa>/<widget>/<v>_<por>.json.gz`, las 30 últimas de cada widget, también de los propios: es la copia de seguridad;
  - `assets/<sha>`, las imágenes de todas ellas.
- **Cuándo se publica:** se mira cada 3 s, y un cambio sale cuando lleva 2,5 s sin moverse. Para las pruebas se puede cambiar con `WA_SINCRO_ESCANEO`, `WA_SINCRO_QUIETO` y `WA_SINCRO_SUBIDA`.
- **Pendiente:** borrar del servidor los trozos de imágenes que ya no usa ninguna versión.

## Enlazar con un código corto (desde el pack 241)
- **El código:** 8 caracteres en base 32 de Crockford (40 bits) que valen 10 minutos (`WA_CITA_SEGUNDOS` para las pruebas).
- **Las claves:** con scrypt (n = 2^14, r = 8, p = 1, sal `wa-cita-v1`) salen del código el tema `wa/v1/cita/<huella>` y dos claves, como las del grupo.
- **Quien ofrece el código** deja allí, retenido y cifrado, `{codigo, de, id, hasta}`, donde `codigo` es el código largo del grupo. Si aún no tenía grupo, lo crea en ese momento.
- **Quien escribe el código** se conecta aparte, lee ese mensaje y se une al grupo; si estaba en otro, sale de él. Si no lo encuentra en 15 s (`WA_CITA_ESPERA`), lo dice.
- **Al terminar:** en cuanto aparece en el grupo un equipo nuevo, o cuando el código caduca, el mensaje se borra del servidor.
- **Sin otro equipo en el grupo,** la sincronización guarda las versiones en local, pero no manda nada, tampoco imágenes. Al aparecer el primero, se manda todo.

## La página «Mis widgets» (desde el pack 247)

- Está en `site/ver/` y se publica en `<web>/ver/`. Son dos archivos: `index.html` y `wa-nucleo.js` (BLAKE2b, el cifrado del grupo, los mensajes, MQTT por WebSocket, scrypt y QR, sin dependencias).
- **El enlace del QR** es `<web>/ver/#WA-XXXX-XXXX-XXXX-XXXX-XXXX`: el código del grupo va después de `#`, que el navegador no manda a ningún servidor. La página lo guarda en `localStorage` (`wa-ver-codigo`) y lo quita de la barra de direcciones.
- **Servidor:** el mismo que los equipos, por WebSocket seguro: `wss://broker.hivemq.com:8884/mqtt`. Para pruebas, `?servidor=ws://…`.
- **Identidad:** la página es `web-<10 hex>` (`wa-ver-yo`). No publica `info` ni `mesa`, así que no aparece como un equipo más.
- **Lo que lee:**
  - `d/+/info`, `d/+/mesa` y `d/+/w/+` (los registros de sincronización);
  - `d/<equipo>/img/+` del equipo que se mira.
- **Lo que escribe:**
  - Cada 15 s, `d/<equipo>/mira` con `{"de": "web-…"}`, al equipo que mira. Mientras alguien mira, ese equipo publica sus imágenes y sus registros, aunque no haya otros equipos en el grupo.
  - Al escribir en una nota, una versión nueva de su registro en `d/<casa>/w/<widget>` (retenido): `v` + 1, `por` = `web-…`, `t`, `h` = `"web"`, y `st.template_data.layer1.content` con el HTML nuevo. Las imágenes (`assets`) no cambian. La aplica el equipo de casa como cualquier cambio de otro equipo. Solo se ofrece en notas de texto con el estado dentro del registro (`st`, no `st_sha`) que no sean de la tienda.
  - El código corto para otro ordenador, igual que `ofrecer_cita` del programa: `wa/v1/cita/<huella>`, retenido, con `{"codigo", "de", "id", "hasta"}`. Se borra al aparecer un equipo nuevo o a los 10 minutos.

