# Widget Arena

**Notas y widgets en tu escritorio, muy usables y configurables, pensados para el uso diario.**
Conecta las notas con cables, jerarquízalas en padres e hijos y pliega o despliega grupos enteros para ordenar la vista.
Funciona en Windows, macOS y Linux, con instalación de un clic.

*Desktop notes and widgets, highly usable and configurable, built for daily use. Link notes with cables, organise them as parents and children, and collapse or expand whole groups. Windows, macOS and Linux, one-click install.*

## Qué puedes hacer

- **Notas y widgets flotantes** sobre el escritorio: texto, imágenes y páginas web, cada uno con sus capas, fuente, color, giro y tamaño.
- **Widgets HTML**: cualquier página `.html` puede ser un widget (viene uno de ejemplo, el *Reloj LED*, en *Mis widgets*). En modo creativo: *Nuevo widget HTML desde un archivo…* copia la página a `widget_arena_data/html/` y la abre como widget; la página se recorta por la forma del widget (esquinas redondeadas, elipse o la silueta de un marco). Las páginas con imágenes propias deben tener esas imágenes en la misma carpeta `html/`.
- **Mis widgets**: tu biblioteca de widgets, para crear más iguales (*Widget ▸ Guardar widget…*, *Widget ▸ Sustituir widget…*). Un pack trae widgets y sets. Cada widget puede llevar autor y familias (varias a la vez): se filtran y agrupan en *Mis widgets* y en el Navegador, y se crean desde *Nuevo widget de una familia* en la bandeja.
- **Menú del widget por función**: *Widget* (guardar, exportar, sustituir, copiar y pegar, familias y autor), *Contenido*, *Forma y borde* (forma de papel, marco, recorte), *Color y efectos*, *Posición y tamaño* y *Corona*.
- **Conectar**: enlaza una nota con otra y los dos widgets quedan unidos por un cable, que cuelga como una cuerda con física y se balancea al moverlos.
- **Jerarquizar**: padres, hijos, nietos… Los hijos pueden seguir al padre cuando lo arrastras, y puedes mover una rama entera.
- **Plegar y desplegar**: oculta los hijos de una nota (o de todas) para ver solo lo que importa, y recupéralos cuando quieras.
- **Sets de widgets**: guarda conjuntos completos de widgets y cambia entre ellos al instante con el teclado.
- **Packs y archivos de widgets**: comparte o estrena widgets en un solo archivo: `.wapack` (varios widgets y sets), `.waset` (un árbol o todos los widgets de un set), `.wawidget` (un widget) `.wapaper` (una forma de papel) y `.waframe` (un marco; el editor de marcos tiene una biblioteca, *Mis marcos*). Todos van comprimidos con sus imágenes.
- **Configurable a fondo**: cables (grosor, opacidad, degradado, cuerda, calidad de dibujo; nacen del borde del widget y pueden verse como a través de un cristal), formas de papel, marcos rectangulares, redondeados u ovalados, recorte de imágenes, widgets, atajos de teclado y gestos del icono de bandeja.
- **Rápido y ligero**: la calidad de dibujo de los cables se adapta sola al ordenador, y un estudio opcional de unos 3 segundos (al instalar o desde *Cables → Punteados y rendimiento*) recomienda la calidad que va fluida en tu equipo.
- **Tus datos son tuyos**: todo se guarda en archivos JSON en tu carpeta de usuario, con copias de seguridad.

## Instalar (un clic)

Entra en la página del proyecto y pulsa el botón: detecta tu sistema y descarga el instalador que toca.
No hace falta tener Python ni ser administrador: el instalador prepara su propio Python y las librerías,
instala el programa **solo para tu usuario**, crea los accesos directos con su icono y lo abre.

| Sistema | Qué haces |
|---|---|
| **Windows** 10/11 (64 bits) | Abre `install-windows.cmd`. Si SmartScreen avisa: *Más información → Ejecutar de todas formas*. |
| **macOS** 12+ | Abre `install-macos.zip` y haz doble clic en `Instalar Widget Arena.command` (si avisa: clic derecho → *Abrir*). |
| **Linux** (glibc) | `curl -fsSL <URL de la página>/dl/install-linux.sh \| bash` |
| **Linux**, sin terminal | `instalar-widget-arena.desktop` (en la página): doble clic; la primera vez, *Permitir ejecutar* (en Ubuntu/GNOME, desde el Escritorio) |

La primera vez descarga unos cientos de MB (Qt). Volver a ejecutar el instalador **actualiza** el programa y conserva tus notas.

En Windows sale una ventana sencilla, sin consola. Antes de empezar comprueba que el ordenador puede (Windows 10 o 11 de 64 bits, espacio libre, conexión) y lo dice con palabras normales si falta algo. Cierra Widget Arena si está abierto y, si una instalación anterior se quedó a medias, la repara.

**Widgets de la tienda** (Windows): al comprar, la tienda da el instalador de Tim con el código ya dentro: se abre, se pulsa Instalar y Tim aparece en el escritorio (instala Widget Arena si hace falta). El `instalar-tim.cmd` de la página es el mismo, pero pide el código. Si ya tienes Widget Arena, basta con el menú de la bandeja › *Canjear código*.

**Desinstalar:** en Windows, *Configuración → Aplicaciones → Widget Arena*. En Linux/macOS, `bash ~/.local/share/WidgetArena/uninstall.sh`
(macOS: `~/Library/Application Support/WidgetArena/uninstall.sh`). Te pregunta si quieres borrar también tus datos.

### Por qué el sistema avisa
Los instaladores no están firmados con un certificado de pago, así que Windows y macOS avisan ante cualquier archivo descargado que no conocen.
Los instaladores los genera [py-installer](https://github.com/enderHugin/py-installer) a partir de `py-installer.toml`: todo el código está a la vista para que puedas leerlo antes de ejecutarlo.

## Primer arranque

La primera vez que se abre aparece el set **Bienvenida**: doce notas enlazadas por cables que sirven de tutorial (mover y enlazar con **Ctrl** / **Alt** + arrastrar,
crear y clonar hijas, gestos y ayuda con **F1**, cambiar el tono con **Ctrl + rueda**, mover una rama entera, plegar y desplegar hijos, sets de widgets con **Ctrl + 1…0** y el icono de la bandeja).
Además queda guardado un set de ejemplo de uso diario, «Ejemplo - semana», para que veas cómo se organiza un tablero real; cámbialo con **Ctrl + 2** (y vuelve con **Ctrl + 1**)
o desde el menú del icono de bandeja → *Sets de widgets*. Puedes borrarlos cuando quieras: no vuelven a aparecer.

## Modo usuario y modo creativo
Widget Arena se puede usar de dos maneras, y el programa lo pregunta una sola vez al arrancar:

- **Modo usuario:** lo mínimo. En la bandeja: *Añadir un widget* (una única galería con miniaturas), *Mis widgets* (mostrar u ocultar cada uno), *Cambiar de set* (y guardar el set actual), ocultar o mostrar todos, deshacer y rehacer, ayuda, buscar actualizaciones, *Modo creativo* y salir. En el menú de un widget (clic derecho): renombrar, ocultar, siempre encima, *Cambiar aspecto* (la misma galería), duplicar y eliminar.
- **Modo creativo:** todo lo demás: capas, formas de papel, marcos, corona, árboles (copiar, exportar, mover), tipos de hijo, integraciones y la consola.

Se cambia cuando quieras con **Modo creativo** en el menú del icono de la bandeja (marcado = modo creativo). Los dos modos usan los mismos archivos y los mismos gestos; solo cambia lo que ves en los menús.

## Actualizaciones

*Icono de bandeja → Buscar actualizaciones...* compara tu versión con la publicada en esta página (`dl/update.json`: número de pack, huellas sha256 y novedades).
Si hay una más nueva, la descarga, comprueba que coincide con la huella y que es Python válido, **guarda una copia de la tuya** (carpeta `backups_programa/`) y reinicia el programa.
Tus notas, sets y ajustes no se tocan, y *Volver a la versión anterior* restaura la copia. Nunca baja de versión: si tu copia es más nueva que la publicada, no hace nada.

Al abrir el programa pregunta, como cualquier aplicación, si hay una versión nueva («¿Descargarla e instalarla ahora?»). Marca *No mostrar más este mensaje* si prefieres actualizar a mano;
se vuelve a activar en la ventana de actualizaciones. Es una conexión más a esta página; `WA_OFFLINE=1` la desactiva. En una instalación como ejecutable no se actualiza sola: baja el instalador nuevo.

## Traer los datos de otra versión

Si usabas una versión anterior (o otro equipo), no hace falta copiar nada a mano: **Ajustes → Importar y exportar → Importar datos de otra instalación...**
Elige la carpeta `widget_arena_data` de la versión anterior (suele estar junto al programa), la carpeta que la contiene, o una copia completa `.zip`, y marca lo que quieras traer:
widgets (sustituyendo, agregando a los actuales o como set nuevo), sets, widgets, imágenes y marcos, ajustes, atajos de teclado y la conexión con Telegram.

- Antes de tocar nada se guarda una copia completa de lo que tenías.
- Nunca se pisa un archivo que ya exista con otro contenido: el importado entra con otro nombre («... (importado)»).
- Las rutas de las imágenes se ajustan solas, también las absolutas de otro equipo o de Windows.
- Una copia completa `.zip` (desde el pack 125) lleva también las imágenes que usan tus sets y widgets (no las de la forma de papel, que el programa redibuja al cargar; sí las de los marcos); desde el pack 131 incluye también las fuentes y los esquemas de atajos y **no incluye el token ni el chat de Telegram** (hay que volver a ponerlos en el equipo nuevo); las copias anteriores solo llevan los `.json`: para traer también sus imágenes usa la carpeta `widget_arena_data`.
- Si cargas una copia vieja (un `.json`) y alguna nota se queda sin su base o su imagen, el programa avisa de cuáles faltan; *Importar y exportar → Buscar las imágenes que faltan (en otra carpeta)...* las recupera de la carpeta `widget_arena_data` de la versión anterior.

## Pasar un árbol de widgets a otro set

Clic derecho sobre un widget (en la sección de gestión de widgets, entre *Clonar* y *Eliminar*):

- **Mover árbol a otro set...**: lo saca de este set y lo lleva, con sus enlaces, a otro set que elijas **o a uno nuevo** (con la opción de ir a ese set después). La lista muestra la tecla de cada set (`[1]`…`[0]`, Ctrl / Alt + N) y marca con ● los que están en memoria. Si en el destino ya hay widgets en esas posiciones, se desplaza un poco.
- **Copiar árbol (json)**: el widget y todos sus descendientes al portapapeles como JSON. Sus imágenes (marcos, fotos; no la forma de papel, que se redibuja sola) van en un `.zip` temporal al que apunta una marca del JSON; al pegar se traen sin pisar nada. Lo mismo vale para copiar un widget o una forma de papel. Si el `.zip` ya no existe (otro equipo), se pega igual y el programa avisa de las imágenes que faltan.
- **Pegar árbol (json)**: lo agrega al set activo, con ids nuevos, la jerarquía intacta y un pequeño desplazamiento para que no quede encima del original.
- **Exportar árbol a un archivo...**: un `.json` con las imágenes incluidas (igual que *Exportar este widget a un archivo...* y *Exportar todos los widgets a un archivo...*). Para usarlo en otro set, cámbiate a él y usa *Agregar widgets desde un archivo*.

## Fuentes

Las notas de ejemplo usan **Segoe Print**, una letra de Windows que no se puede redistribuir. Fuera de Windows (o si no la tienes) se sustituye sola por una fuente libre
parecida. Widget Arena trae tres, con licencia SIL Open Font License (están en `defaults/fonts/`, con su licencia): **Kalam** (la más parecida, redonda y ancha),
**Patrick Hand** (clara y compacta) y **Caveat** (estrecha y caligráfica).

- La primera vez que abres el programa te lo pregunta en una ventana con muestras: cada opción enseña una nota escrita con esa fuente, y eliges la que quieres como **fuente predeterminada** (la de las notas nuevas y la que sustituye a una que falta).
  Puedes cambiarla cuando quieras en *icono de bandeja → Ajustes → Apariencia → Fuente predeterminada...*.
- Si falta alguna de las tres, el programa la descarga sola, en segundo plano, de esta misma página (`dl/fonts/`) y comprueba su huella sha256. Junto con la comprobación de versiones, son las únicas conexiones que hace por su cuenta;
  sin red no pasa nada y lo reintenta pasadas unas horas. Para desactivarla, define la variable de entorno `WA_OFFLINE=1`.
- Al **exportar un pack** te pregunta por las fuentes que usa: las del sistema no se pueden incluir, las libres se marcan solas y las demás solo se incluyen si confirmas que tienes derecho.

## Packs de widgets

Un **pack** (`.wapack`, un zip) reúne widgets y sets de widgets ya colocados, con las imágenes que usan, para compartir o estrenar.
Abre *icono de bandeja → Guardar y cargar → Packs de widgets...* (o arrastra un `.wapack` a la ventana *Guardar y cargar*): ves sus widgets con vista previa y los agregas a los tuyos
o a tus sets. Las notas base no guardan imagen: se vuelven a dibujar y se pueden seguir editando. También puedes **exportar lo que ya tienes**
(*Exportar mis widgets y sets...*), y tus notas, widgets y sets de siempre se leen sin cambios.

Con el primer arranque se instala un pack de ejemplo, **Notas de colores** (8 colores y dos tableros). Descárgalo también desde la página: `dl/notas-de-colores.wapack`.
El formato está descrito en [docs/FORMATO-WAPACK.md](docs/FORMATO-WAPACK.md); los demás archivos, en [docs/FORMATOS-ARCHIVO.md](docs/FORMATOS-ARCHIVO.md).

### Valores iniciales de una instalación nueva

Quien reparte el programa puede dejar ajustados los cables (grosor, peso de la cuerda, tamaño, curvatura...), la jerarquía, los tonos y los atajos: en el programa, *Guardar y cargar → Configuración y atajos → Guardar mi configuración como la de las instalaciones nuevas...* crea un `config.json`; déjalo en `defaults/`. Se aplica una sola vez, en el primer arranque, y no pisa nada que ya exista. Esos mismos valores son los que usa un set que no trae un ajuste propio (los ajustes son de cada set).

## Gestos y atajos más útiles

| Gesto | Qué hace |
|---|---|
| Clic derecho en una nota | Menú del widget: capas, aspecto, relaciones, clonar, gestión de widgets, eliminar |
| Arrastrar | Mover el widget (los hijos con posición ligada lo siguen) |
| **Ctrl** + arrastrar sobre otra nota | Enlazar: pasa a ser **hija** de la nota donde sueltas |
| **Alt** + arrastrar sobre otra nota | Enlazar: pasa a ser **padre** de la nota donde sueltas |
| **Ctrl + Alt + Win** + arrastrar | Mover el widget con todos sus descendientes |
| **Ctrl + Alt + Mayús** + arrastrar | Crear un hijo bajo el cursor |
| Doble clic | Ocultar el widget (pide confirmación). Un widget animado, en cambio, reacciona |
| **Ctrl + 1…0** | Cargar el set de widgets número N |
| **Ctrl + Alt + B** | Navegador de todos tus widgets |
| **F1** | Guía de gestos y atajos completa |

## Icono de la bandeja

Al pasar el ratón por el icono aparecen la **versión y el número de pack** del programa y el **número (ranura) y nombre del set de widgets activo**.
Doble clic en el icono:

| Gesto | Qué hace |
|---|---|
| Doble clic | Mostrar u ocultar todos los widgets |
| **Mayús** + doble clic | Widget nuevo (el predeterminado) |
| **Ctrl** + doble clic | Set de widgets anterior de la rotación |
| **Alt** + doble clic | Set de widgets siguiente de la rotación |
| **Ctrl + Alt** + doble clic, o clic central | Navegador de widgets |

La **rotación** es la lista de sets por la que se mueven Ctrl / Alt + doble clic, *Set siguiente / anterior* y **Ctrl + Mayús + ↑ / ↓**. Se elige en
*icono de bandeja → Sets de widgets → Elegir los sets de la rotación...* (o en *Atajos de teclado → Gestos*): marca los sets y ordénalos. Los que entran
llevan una marca ↻ en el menú *Sets de widgets*. Sin lista elegida rotan todos, por orden alfabético. Cada gesto se puede cambiar en *Atajos de teclado → Gestos*.

Mantén **Ctrl**, **Alt**, **Mayús** o **Win** sobre una nota y aparece un recuadro con lo que hace cada gesto.
Los atajos se pueden cambiar en *icono de bandeja → Ajustes → Atajos de teclado*.

## Ejecutar sin instalar (para desarrollo)

```bash
python widget_arena.py        # Python 3.12 o superior
```

La primera vez comprueba que están `numpy` y `PySide6` y ofrece instalarlos. `herramientas.py` (también por doble clic) instala, desinstala,
compila un ejecutable o deja el programa en modo portable.

## Cómo está montado

- `widget_arena.py`: el programa (un solo archivo).
- `herramientas.py`: instalar / desinstalar / compilar / librerías de cualquier `.py` de la carpeta.
- `defaults/`: lo que se copia en el primer arranque (notas de bienvenida, perfil de ejemplo, estilo de nota y el pack de ejemplo en `defaults/packs/`).
- `docs/FORMATO-WAPACK.md`: especificación del formato de los packs.
- `docs/FORMATOS-ARCHIVO.md`: especificación de `.waset`, `.wawidget`, `.wapaper` y `.waframe`.
- `py-installer.toml`: los instaladores (Windows, Linux y macOS), `update.json` y la página los hace [py-installer](https://github.com/enderHugin/py-installer). Descargan `uv` y un Python 3.12 propio.
- `tools/pyi_post_install.py`: el paso propio al instalar (dónde están tus notas, restos del instalador anterior, el lanzador con registro y, en Linux, las librerías del sistema para Qt).
- `site/`: la página con el botón único. `tools/site_extras.py` añade fuentes, packs de ejemplo, la tienda (`tienda/`) y el sitemap. `tools/build_site.sh` lo monta todo en local.
- `.github/workflows/pages.yml`: publica la página en GitHub Pages en cada cambio; calcula las URLs solo.

### Activar la página (una sola vez)
En el repositorio: **Settings → Pages → Build and deployment → Source: GitHub Actions**. Después, cada `push` a `main` la publica.

## Apoyar el proyecto

Es gratis y sin anuncios. Si te resulta útil, puedes apoyar el proyecto:

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Apoyar-ff5e5b?logo=ko-fi&logoColor=white&style=for-the-badge)](https://ko-fi.com/jaimeluisolguinmesina)

**En el móvil:** en el menú de Widget Arena, *Ver mis widgets en el móvil* enseña un QR que abre `<web>/ver/`, una página para ver tus widgets con la lupa y escribir en tus notas. Va cifrada con el código de tu grupo y no hace falta cuenta.

**Linux con Wayland** (GNOME o KDE en Debian 12, Ubuntu, Fedora…): Widget Arena se abre con XWayland (`QT_QPA_PLATFORM=xcb;wayland`), porque en Wayland un programa no puede colocar sus ventanas. Si XWayland no está, se abre con Wayland. Para forzar Wayland: `WIDGET_ARENA_WAYLAND=1`.

## Si algo no funciona: los registros

Si el acceso del menú no abre nada o el instalador falla, hay archivos de registro que dicen por qué. Si el programa no llega a abrirse, además sale una ventana con el motivo.

| Qué | Windows | Linux | macOS |
|---|---|---|---|
| Instalación | `%LOCALAPPDATA%\WidgetArena\logs\instalacion.log` | `~/.local/share/WidgetArena/logs/instalacion.log` | `~/Library/Application Support/WidgetArena/logs/instalacion.log` |
| Arranque (lo que pasa al pulsar el icono) | `%LOCALAPPDATA%\Programs\WidgetArena\arranque.log` | `~/.local/share/WidgetArena/app/arranque.log` | `~/Library/Application Support/WidgetArena/app/arranque.log` |
| El programa en marcha | `%APPDATA%\WidgetArena\data\logs\` | `~/.local/share/WidgetArena/data/logs/` | `~/Library/Application Support/WidgetArena/data/logs/` |

Si abres una incidencia, adjunta `instalacion.log` y `arranque.log`.

## Licencia

MIT. Ver [LICENSE](LICENSE).
