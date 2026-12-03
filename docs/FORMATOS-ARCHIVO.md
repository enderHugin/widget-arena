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
- `pixel` (desde el pack 222): pixel art. Se escala sin suavizar, y un widget nuevo sale a un múltiplo exacto del dibujo. En el `anim.json` de una carpeta, también `"pixel": true`.
- `role` (desde el pack 220) es el **papel** de la actitud en el comportamiento del widget:

  | Papel | Para qué |
  |---|---|
  | `andar` | Andar hacia la derecha cuando pasea. |
  | `andar_izq` | Andar hacia la izquierda. Si no hay, se usa `andar` en espejo. |
  | `mirar` | Mirar al ratón. El fotograma 1 mira de frente (ratón encima de la cara). Los demás son direcciones repartidas por igual, empezando a la derecha y en contra del reloj: con 9 fotogramas, derecha, arriba-derecha, arriba, arriba-izquierda, izquierda, abajo-izquierda, abajo y abajo-derecha. |
  | `encima` | Con el ratón encima. |
  | `clic` | Al hacer clic. Si no se repite, al terminar vuelve a la suya. |

  Si una actitud no dice su papel, se deduce del nombre: andar/caminar/walk, andar_izquierda/walk_left, mirar/ojos/look, encima/contento/hover, clic/tocar/saltar/jump.
- En el widget, la capa 2 lleva `"anim": {"att": "...", "paused": false, "speed": 1.0, "flip": false, "pixel": true, "eyes": true, "react": true, "walk": true, "walk_every": 60}`:
  - `att`: la actitud elegida (la suya).
  - `paused`: la pausa.
  - `speed`: la velocidad (multiplica los fps).
  - `flip`: el espejo de todo el widget.
  - `pixel`: si se escala sin suavizar; si no está, lo que diga la hoja.
  - `eyes`, `react` y `walk`: si mira al ratón, si reacciona (encima y clic) y si pasea.
  - `walk_every`: cada cuántos segundos pasea, más o menos.
  - Las opciones que no están se toman como activas. El comportamiento no cambia lo guardado, salvo la posición al acabar un paseo, que no entra en deshacer.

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
