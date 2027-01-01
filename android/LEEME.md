<!-- LEEME.md -->
# Widget Arena para Android

La app es la página «Mis widgets» (`site/ver/`) dentro de una WebView, con tres cosas más:

- **Recuerda tu código** (lo guarda la propia página, dentro de la app) y se abre directamente en tus ordenadores.
- **Accesos directos**: la página le pasa la lista de tus ordenadores (`WAApp.equipos`) y, manteniendo pulsado el icono, se entra en uno (`?equipo=<id>`).
- **Escanear el QR** del ordenador desde la propia app (la página lo lee con jsQR; la app le da la cámara solo a ella). Android pide el permiso la primera vez.
- **Entrar con un código**: el enlace del QR del ordenador, «Compartir» un enlace o un código con la app, o «Abrir en la app de Android» desde la página en el navegador (el código llega como dato aparte, `S.codigo`, nunca en la dirección que se pide a la web).

Cualquier otra página se abre en el navegador. Con un certificado malo (una wifi con portal) no sigue: enseña «Sin conexión».

## Construirla

Sin Gradle: `aapt2`, `javac`, `d8`, `zipalign` y `apksigner` del SDK de Android (plataforma 36 y build-tools 36.0.0), y [bundletool](https://github.com/google/bundletool/releases) como `bundletool.jar` en la carpeta del SDK.

```
ANDROID_HOME=/ruta/al/sdk WA_APK_CLAVE=/ruta/fuera/del/repo/clave.p12 WA_APK_PASS=... bash android/construir.sh <versionCode> <versionName>
```

Hace dos paquetes con lo mismo dentro: `site/app/widget-arena.apk` para la web, con su huella (`?v=`) en los enlaces, y `widget-arena.aab` para
Google Play, que se guarda junto a la clave, fuera del repositorio (o donde diga `WA_AAB`). `versionCode` tiene que subir en cada versión.

`.github/workflows/android.yml` los construye con una clave de usar y tirar y los prueba en Android 11 y 16. El de Android 16 es el paquete de Google Play.

Al darla de alta en Google Play hay que elegir **usar nuestra propia clave** como clave de firma de la app. Así, quien la instaló desde la web puede actualizarla desde Play sin desinstalar.

**La clave de firma no va nunca en el repositorio.** Android solo deja actualizar la app si la nueva versión está firmada con la misma clave; con otra, habría que desinstalarla (y volver a escribir el código).
