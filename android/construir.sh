#!/usr/bin/env bash
# construir.sh
# Hace la app de Android (site/app/widget-arena.apk) sin Gradle: aapt2 + javac + d8 + zipalign + apksigner del SDK de Android.
#   ANDROID_HOME=/ruta/al/sdk  WA_APK_CLAVE=/ruta/fuera/del/repo/clave.p12  WA_APK_PASS=...  bash android/construir.sh 3 1.0.3
# (1: versionCode, que tiene que subir en cada version; 2: versionName). La clave de firma NUNCA va en el repositorio: con otra
# clave, Android no deja actualizar la app (habria que desinstalarla y perder el codigo guardado).
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(dirname "$AQUI")"
VC="${1:?versionCode}"
VN="${2:?versionName}"
: "${ANDROID_HOME:?falta ANDROID_HOME}" "${WA_APK_CLAVE:?falta WA_APK_CLAVE}" "${WA_APK_PASS:?falta WA_APK_PASS}"
BT="$ANDROID_HOME/build-tools/34.0.0"
JAR="$ANDROID_HOME/platforms/android-34/android.jar"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/res" "$T/gen" "$T/cls" "$T/dex"
"$BT/aapt2" compile --dir "$AQUI/res" -o "$T/res/"
"$BT/aapt2" link -o "$T/base.apk" -I "$JAR" --manifest "$AQUI/AndroidManifest.xml" --java "$T/gen" \
    --min-sdk-version 24 --target-sdk-version 34 --version-code "$VC" --version-name "$VN" "$T"/res/*.flat
javac -encoding UTF-8 --release 8 -nowarn -classpath "$JAR" -d "$T/cls" $(find "$AQUI/src" "$T/gen" -name '*.java') 2>&1 | grep -v "^warning: \[options\]\|^[0-9] warning" || true
D8="$ANDROID_HOME/cmdline-tools/latest/bin/d8"; [ -x "$D8" ] || D8="$BT/d8"          # (el de cmdline-tools es mas nuevo: el de build-tools 34 se atasca con clases de javac 21)
"$D8" --release --min-api 24 --lib "$JAR" --output "$T/dex" $(find "$T/cls" -name '*.class')
cp "$T/base.apk" "$T/sin.apk"
(cd "$T/dex" && zip -q -j "$T/sin.apk" classes.dex)
"$BT/zipalign" -f -p 4 "$T/sin.apk" "$T/alineada.apk"
mkdir -p "$RAIZ/site/app"
"$BT/apksigner" sign --v4-signing-enabled false --ks "$WA_APK_CLAVE" --ks-pass "env:WA_APK_PASS" --ks-key-alias wa --out "$RAIZ/site/app/widget-arena.apk" "$T/alineada.apk"
"$BT/apksigner" verify --print-certs "$RAIZ/site/app/widget-arena.apk" | grep -i "SHA-256" | head -1
ls -la "$RAIZ/site/app/widget-arena.apk"
# la web pide la app con su huella (?v=...): asi nadie descarga la version de antes guardada en su navegador
python3 - "$RAIZ" <<'PY'
import hashlib, re, sys
raiz = sys.argv[1]
h = hashlib.sha1(open(raiz + '/site/app/widget-arena.apk', 'rb').read()).hexdigest()[:10]
kb = max(1, round(len(open(raiz + '/site/app/widget-arena.apk', 'rb').read()) / 1024))
for f in ('site/index.html', 'site/ver/index.html', 'site/m/index.html'):
    p = raiz + '/' + f
    s = open(p, encoding='utf-8').read()
    n = re.sub(r'app/widget-arena\.apk(?:\?v=[0-9a-f]+)?"', 'app/widget-arena.apk?v=%s"' % h, s)
    n = re.sub(r'\.apk · \d+ KB', '.apk · %d KB' % kb, n)
    if n != s:
        open(p, 'w', encoding='utf-8').write(n)
print('huella de la app en la web:', h, kb, 'KB')
PY
