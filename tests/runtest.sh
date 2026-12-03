#!/bin/bash
# runtest.sh — ejecuta UNA prueba sobre una copia limpia del programa (sin pantalla: Qt offscreen)
# uso: tests/runtest.sh tNNN.py [app.py] [lineas]
#   app.py: el widget_arena.py a probar (por defecto el del repo); lineas: cuantas lineas finales mostrar (40)
# La prueba pasa si su salida acaba en "FIN OK" (smoke.py: "smoke ok <pack> True").
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$H")
APP=${2:-$R/widget_arena.py}
D=$(mktemp -d "${TMPDIR:-/tmp}/wa_t_XXXX"); cp "$APP" $D/widget_arena.py; cp $R/herramientas.py $R/pyi_update.py $H/head.py $D/ 2>/dev/null || true
cd $H; WA_REPO=$R env -u WA_STAGE python3 -u "$1" $D 2>&1 | grep -v "DEBUG\|INFO\|This plugin\|Deprec\|ev = \|propagate" | tail -${3:-40}
