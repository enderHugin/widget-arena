#!/usr/bin/env bash
# construir.sh
# Hace la app de Android sin Gradle, en sus dos formas:
#   - site/app/widget-arena.apk y widget-arena.json, para la web: se pone al dia sola (src-web)
#   - widget-arena.aab, para Google Play: el mismo programa sin actualizador ni permiso de instalar (src-play; fuera del repositorio:
#     en WA_AAB o, si no se dice, junto a la clave)
# Herramientas: aapt2 + javac + d8 + zipalign + apksigner del SDK de Android, y bundletool.jar (en ANDROID_HOME).
#   ANDROID_HOME=/ruta/al/sdk  WA_APK_CLAVE=/ruta/fuera/del/repo/clave.p12  WA_APK_PASS=...  bash android/construir.sh 3 1.0.3
# (1: versionCode, que tiene que subir en cada version; 2: versionName). La clave de firma NUNCA va en el repositorio: con otra
# clave, Android no deja actualizar la app (habria que desinstalarla y perder el codigo guardado).
# Para las pruebas: WA_APK_SALIDA=carpeta deja ahi lo de la web y no la toca; WA_APP_WEB=http://... es donde mira si hay otra version.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(dirname "$AQUI")"
VC="${1:?versionCode}"
VN="${2:?versionName}"
: "${ANDROID_HOME:?falta ANDROID_HOME}" "${WA_APK_CLAVE:?falta WA_APK_CLAVE}" "${WA_APK_PASS:?falta WA_APK_PASS}"
BT="$ANDROID_HOME/build-tools/36.0.0"
JAR="$ANDROID_HOME/platforms/android-36/android.jar"
SALIDA="${WA_APK_SALIDA:-$RAIZ/site/app}"
AAB="${WA_AAB:-$(dirname "$WA_APK_CLAVE")/widget-arena.aab}"
WEB="${WA_APP_WEB:-https://enderhugin.github.io/widget-arena/app/}"
[ -n "${WA_APK_SALIDA:-}" ] || [ "$WEB" = "https://enderhugin.github.io/widget-arena/app/" ] || { echo "WA_APP_WEB es solo para pruebas"; exit 1; }
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
D8="$ANDROID_HOME/cmdline-tools/latest/bin/d8"; [ -x "$D8" ] || D8="$BT/d8"          # (el de cmdline-tools es mas nuevo: el de build-tools 34 se atasca con clases de javac 21)
mkdir -p "$T/res" "$SALIDA"
"$BT/aapt2" compile --dir "$AQUI/res" -o "$T/res/"

enlaza() {          # enlaza web|play ...
    local que=$1; shift
    "$BT/aapt2" link -I "$JAR" --manifest "$T/$que/AndroidManifest.xml" \
        --min-sdk-version 24 --target-sdk-version 36 --version-code "$VC" --version-name "$VN" "$@" "$T"/res/*.flat
}
compila() {         # compila web|play
    local que=$1 d="$T/$1"
    mkdir -p "$d/gen/io/github/enderhugin/widgetarena" "$d/cls" "$d/dex"
    python3 - "$que" "$AQUI/AndroidManifest.xml" "$d/AndroidManifest.xml" "$WEB" <<'PY'
import re, sys
que, de, a, web = sys.argv[1:]
s = open(de, encoding='utf-8').read()
if que == 'play':
    s, n = re.subn(r'[ \t]*<!-- SOLO WEB.*?<!-- FIN SOLO WEB -->\n', '', s, flags=re.S)
    assert n == 2 and 'Actualizar' not in s and 'INSTALL' not in s
elif web.startswith('http://'):                  # (solo las pruebas)
    s = s.replace('<application\n', '<application\n        android:usesCleartextTraffic="true"\n', 1)
open(a, 'w', encoding='utf-8').write(s)
PY
    enlaza "$que" -o "$d/base.apk" --java "$d/gen"
    if [ "$que" = web ]; then
        printf '// Web.java\npackage io.github.enderhugin.widgetarena;\nfinal class Web { static final String APP = "%s"; }\n' "$WEB" > "$d/gen/io/github/enderhugin/widgetarena/Web.java"
    fi
    javac -encoding UTF-8 --release 8 -nowarn -classpath "$JAR" -d "$d/cls" $(find "$AQUI/src" "$AQUI/src-$que" "$d/gen" -name '*.java') 2> "$d/javac.log" || { cat "$d/javac.log"; exit 1; }
    "$D8" --release --min-api 24 --lib "$JAR" --output "$d/dex" $(find "$d/cls" -name '*.class')
}

# ---- la de la web
compila web
cp "$T/web/base.apk" "$T/sin.apk"
(cd "$T/web/dex" && zip -q -j "$T/sin.apk" classes.dex)
"$BT/zipalign" -f -p 4 "$T/sin.apk" "$T/alineada.apk"
"$BT/apksigner" sign --v4-signing-enabled false --ks "$WA_APK_CLAVE" --ks-pass "env:WA_APK_PASS" --ks-key-alias wa --out "$SALIDA/widget-arena.apk" "$T/alineada.apk"
"$BT/apksigner" verify --print-certs "$SALIDA/widget-arena.apk" | grep -i "SHA-256" | head -1
# lo que mira la app instalada para saber si hay otra version
python3 - "$SALIDA" "$VC" "$VN" <<'PY'
import hashlib, json, sys
d = open(sys.argv[1] + '/widget-arena.apk', 'rb').read()
with open(sys.argv[1] + '/widget-arena.json', 'w') as f:
    json.dump({'version': int(sys.argv[2]), 'nombre': sys.argv[3], 'tam': len(d), 'sha256': hashlib.sha256(d).hexdigest()}, f)
    f.write('\n')
PY
ls -la "$SALIDA/widget-arena.apk"; cat "$SALIDA/widget-arena.json"

# ---- la de Google Play
compila play
if grep -rqaE "PackageInstaller|REQUEST_INSTALL|JobService" "$T/play/dex" "$T/play/AndroidManifest.xml"; then echo "el paquete de Google Play lleva el actualizador"; exit 1; fi
enlaza play --proto-format -o "$T/proto.apk"
mkdir -p "$T/mod/manifest" "$T/mod/dex"
(cd "$T/mod" && unzip -q "$T/proto.apk" && mv AndroidManifest.xml manifest/ && cp "$T/play/dex/classes.dex" dex/ && zip -q -r "$T/base.zip" manifest dex res resources.pb)
rm -f "$AAB"
java -jar "$ANDROID_HOME/bundletool.jar" build-bundle --modules="$T/base.zip" --output="$AAB"
jarsigner -keystore "$WA_APK_CLAVE" -storetype PKCS12 -storepass:env WA_APK_PASS -sigalg SHA256withRSA -digestalg SHA-256 "$AAB" wa >/dev/null
java -jar "$ANDROID_HOME/bundletool.jar" validate --bundle="$AAB" >/dev/null
jarsigner -verify "$AAB" | grep -m1 "jar verified"
ls -la "$AAB"
[ -z "${WA_APK_SALIDA:-}" ] || exit 0

# la web pide la app con su huella (?v=...): asi nadie descarga la version de antes guardada en su navegador
python3 - "$RAIZ" <<'PY'
import hashlib, re, sys
raiz = sys.argv[1]
d = open(raiz + '/site/app/widget-arena.apk', 'rb').read()
h = hashlib.sha1(d).hexdigest()[:10]
kb = max(1, round(len(d) / 1024))
for f in ('site/index.html', 'site/ver/index.html', 'site/m/index.html'):
    p = raiz + '/' + f
    s = open(p, encoding='utf-8').read()
    n = re.sub(r'app/widget-arena\.apk(?:\?v=[0-9a-f]+)?"', 'app/widget-arena.apk?v=%s"' % h, s)
    n = re.sub(r'\.apk · \d+ KB', '.apk · %d KB' % kb, n)
    if n != s:
        open(p, 'w', encoding='utf-8').write(n)
print('huella de la app en la web:', h, kb, 'KB')
PY
