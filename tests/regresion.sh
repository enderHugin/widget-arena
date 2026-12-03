#!/bin/bash
# regresion.sh — todas las pruebas, 6 a la vez. Solo muestra las que fallan (y el final de su salida).
# uso: tests/regresion.sh [app.py]
# Ojo: t199, t203, t210b, t211, t211b y t215 miden tiempos, comparan imagenes o simulan clics y a veces fallan solo por la carga de ir en paralelo:
# si falla una de esas, repitela sola con runtest.sh antes de darla por rota.
H=$(cd "$(dirname "$0")" && pwd); APP=${1:-$(dirname "$H")/widget_arena.py}
run() { if [ "$1" = t210b.py ]; then export QT_QPA_PLATFORM="offscreen:configfile=$H/pantallas_2.json"; fi
  r=$(timeout 300 "$H/runtest.sh" "$1" "$APP" 400 2>&1)
  if echo "$r" | grep -q "FIN OK\|^smoke ok [0-9]* True\|^OK$\|^FIN$\|^saved$\|^ok$"; then echo "PASS $1"; else echo "FAIL $1"; echo "$r" | grep -v "QRhi\|RHI\|Vulkan\|GBM\|dbus\|SystemTray\|qt.core\|GPUInfo\|predeterminado\|Sandboxing" | tail -15; fi; }
export -f run; export H APP
cd "$H"; ls smoke.py t[0-9]*.py | xargs -P 6 -I{} bash -c 'run {}' | grep -v "^PASS"; echo "--- regresion terminada"
