<!-- LEEME.md -->
# Widget Arena para Android

La app es la página «Mis widgets» (`site/ver/`) dentro de una WebView, con tres cosas más:

- **Recuerda tu código** (lo guarda la propia página, dentro de la app) y se abre directamente en tus ordenadores.
- **Accesos directos**: la página le pasa la lista de tus ordenadores (`WAApp.equipos`) y, manteniendo pulsado el icono, se entra en uno (`?equipo=<id>`).
- **Escanear el QR** del ordenador desde la propia app (la página lo lee con jsQR; la app le da la cámara solo a ella). Android pide el permiso la primera vez.
- **Entrar con un código**: el enlace del QR del ordenador, «Compartir» un enlace o un código con la app, o «Abrir en la app de Android» desde la página en el navegador (el código llega como dato aparte, `S.codigo`, nunca en la dirección que se pide a la web).

Cualquier otra página se abre en el navegador. Con un certificado malo (una wifi con portal) no sigue: enseña «Sin conexión».

## Construirla

Sin Gradle: `aapt2`, `javac`, `d8`, `zipalign` y `apksigner` del SDK de Android (plataforma 34 y build-tools 34.0.0).

```
ANDROID_HOME=/ruta/al/sdk WA_APK_CLAVE=/ruta/fuera/del/repo/clave.p12 WA_APK_PASS=... bash android/construir.sh <versionCode> <versionName>
```

Deja `site/app/widget-arena.apk` y pone su huella (`?v=`) en los enlaces de la web. `versionCode` tiene que subir en cada versión.

**La clave de firma no va nunca en el repositorio.** Android solo deja actualizar la app si la nueva versión está firmada con la misma clave; con otra, habría que desinstalarla (y volver a escribir el código).
