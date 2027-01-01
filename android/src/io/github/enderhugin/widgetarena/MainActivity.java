// MainActivity.java
package io.github.enderhugin.widgetarena;

import android.Manifest;
import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ShortcutInfo;
import android.content.pm.ShortcutManager;
import android.graphics.Insets;
import android.graphics.drawable.Icon;
import android.net.Uri;
import android.net.http.SslError;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.SslErrorHandler;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.Toast;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Widget Arena en el movil: la pagina "Mis widgets" (https://enderhugin.github.io/widget-arena/ver/) como una app.
 * Recuerda tu codigo (lo guarda la propia pagina, dentro de la app), y al mantener pulsado el icono salen tus ordenadores
 * para entrar directamente en uno. El enlace del QR del ordenador y "Compartir" con un enlace o un codigo tambien la abren, y
 * "Escanear el QR" lee con la camara el QR del ordenador.
 */
public class MainActivity extends Activity {
    static final String BASE = "https://enderhugin.github.io/widget-arena/ver/";
    static final String EXTRA_EQUIPO = "equipo";
    static final Pattern CODIGO = Pattern.compile("WA(?:[-\\s]*[A-Za-z0-9]){20}");
    static final int PEDIR_CAMARA = 7;
    private WebView web;
    private boolean fallo;
    private PermissionRequest pendiente;
    private Object atras;                                // (OnBackInvokedCallback; Object porque antes de Android 13 no existe)

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        web.setBackgroundColor(0xFF181A1F);
        LinearLayout marco = new LinearLayout(this);
        marco.setOrientation(LinearLayout.VERTICAL);
        marco.setBackgroundColor(0xFF181A1F);
        marco.addView(web, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1));
        View barra = Actualizar.barra(this);             // (la de la web se pone al dia sola; en la de Google Play no hay nada)
        if (barra != null) marco.addView(barra, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        setContentView(marco);
        if (Build.VERSION.SDK_INT >= 35) margenes(marco);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);                    // ahi guarda la pagina tu codigo y lo ultimo que miraste
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setUserAgentString(s.getUserAgentString() + " WidgetArenaApp/" + version());
        web.addJavascriptInterface(new Puente(), "WAApp");
        web.setWebChromeClient(new WebChromeClient() {  // prompt/alert de la pagina, y la camara para "Escanear el QR"
            @Override
            public void onPermissionRequest(final PermissionRequest r) {
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        pedirCamara(r);
                    }
                });
            }

            @Override
            public void onPermissionRequestCanceled(PermissionRequest r) {
                if (pendiente == r) pendiente = null;
            }
        });
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if (nuestra(u)) return false;
                abrirFuera(u);                           // cualquier otra pagina, en el navegador
                return true;
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) sinRed();
            }

            @Override
            public void onReceivedSslError(WebView v, SslErrorHandler h, SslError e) {
                h.cancel();                              // nunca se sigue con un certificado malo (una wifi con portal, por ejemplo)
                sinRed();
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                fallo = false;
            }

            @Override
            public void doUpdateVisitedHistory(WebView v, String url, boolean otra) {
                if (Build.VERSION.SDK_INT >= 33) gestoAtras(v.canGoBack());
            }
        });
        if (b != null) web.restoreState(b);
        else abrir(getIntent());
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        abrir(i);
    }

    @Override
    protected void onResume() {
        super.onResume();
        Actualizar.alVerse(this);
    }

    @Override
    protected void onStop() {
        super.onStop();
        Actualizar.alSalir(this);
    }

    @Override
    protected void onSaveInstanceState(Bundle b) {
        super.onSaveInstanceState(b);
        web.saveState(b);
    }

    /** Android 15 o mas dibuja la app hasta los bordes: la pagina se queda entre las barras del sistema, la muesca y el teclado. */
    static void margenes(View v) {
        v.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View w, WindowInsets i) {
                Insets m = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                w.setPadding(m.left, m.top, m.right, m.bottom);
                return WindowInsets.CONSUMED;
            }
        });
    }

    /** Android 13 o mas: el gesto de atras solo es nuestro cuando hay una pagina a la que volver; si no, lo hace el sistema (con su animacion). */
    void gestoAtras(boolean nuestro) {
        if (nuestro == (atras != null)) return;
        if (nuestro) {
            OnBackInvokedCallback c = new OnBackInvokedCallback() {
                @Override
                public void onBackInvoked() {
                    if (web.canGoBack()) web.goBack();
                    else finish();
                }
            };
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, c);
            atras = c;
        } else {
            getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback((OnBackInvokedCallback) atras);
            atras = null;
        }
    }

    /** Antes de Android 13. */
    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    /** La pagina pide la camara (para leer el QR): solo la nuestra, y solo la camara. Android pregunta la primera vez. */
    void pedirCamara(PermissionRequest r) {
        boolean cam = false;
        for (String x : r.getResources()) if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(x)) cam = true;
        Uri o = r.getOrigin();
        if (!cam || o == null || !origenNuestro(o)) {
            r.deny();
            return;
        }
        if (Build.VERSION.SDK_INT < 23 || checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
            r.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
        } else {
            if (pendiente != null) pendiente.deny();
            pendiente = r;
            requestPermissions(new String[]{Manifest.permission.CAMERA}, PEDIR_CAMARA);
        }
    }

    @Override
    public void onRequestPermissionsResult(int codigo, String[] permisos, int[] res) {
        super.onRequestPermissionsResult(codigo, permisos, res);
        if (codigo != PEDIR_CAMARA || pendiente == null) return;
        if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) pendiente.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
        else pendiente.deny();
        pendiente = null;
    }

    static boolean origenNuestro(Uri o) {
        return "https".equals(o.getScheme()) && "enderhugin.github.io".equals(o.getHost());
    }

    static boolean puerta(Uri u) {
        return u != null && "https".equals(u.getScheme()) && "enderhugin.github.io".equals(u.getHost())
                && u.getPath() != null && u.getPath().startsWith("/widget-arena/m");
    }

    static boolean nuestra(Uri u) {
        return u != null && "https".equals(u.getScheme()) && "enderhugin.github.io".equals(u.getHost())
                && u.getPath() != null && u.getPath().startsWith("/widget-arena/ver");
    }

    void abrirFuera(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (Exception e) {
            Toast.makeText(this, "No hay ningún navegador para abrir " + u, Toast.LENGTH_LONG).show();
        }
    }

    /** Lo que hay que cargar segun como se ha abierto la app: el icono, un ordenador (acceso directo), el enlace del QR o algo compartido. */
    void abrir(Intent i) {
        String url = BASE;
        if (i != null) {
            String eq = i.getStringExtra(EXTRA_EQUIPO), cod = i.getStringExtra("codigo");
            Matcher mc = cod == null ? null : CODIGO.matcher(cod);
            if (mc != null && mc.find()) {
                // "Abrir en la app" desde la pagina en el navegador: el codigo llega aparte (nunca en la direccion que se pide a la web)
                url = BASE + "#" + Uri.encode(mc.group().replaceAll("\\s", ""));
            } else if (Intent.ACTION_VIEW.equals(i.getAction()) && puerta(i.getData())) {
                // el QR de "Usar en el movil", abierto directamente en la app: el codigo va despues de "#"
                String f = i.getData().getFragment();
                Matcher m = f == null ? null : CODIGO.matcher(f);
                url = (m != null && m.find()) ? BASE + "#" + Uri.encode(m.group().replaceAll("\\s", "")) : BASE;
            } else if (Intent.ACTION_VIEW.equals(i.getAction()) && nuestra(i.getData())) {
                url = i.getData().toString();
            } else if (Intent.ACTION_SEND.equals(i.getAction())) {
                String t = i.getStringExtra(Intent.EXTRA_TEXT);
                if (t != null) {
                    Matcher m = Pattern.compile("https://enderhugin\\.github\\.io/widget-arena/ver/?\\S*").matcher(t);
                    Matcher c = CODIGO.matcher(t);
                    if (m.find()) url = m.group();
                    else if (c.find()) url = BASE + "#" + Uri.encode(c.group().replaceAll("\\s", ""));
                }
            } else if (eq != null && eq.matches("[\\w.-]{1,80}")) {
                url = BASE + "?equipo=" + Uri.encode(eq);
            }
        }
        fallo = false;
        web.loadUrl(url);
    }

    void sinRed() {
        if (fallo) return;
        fallo = true;
        String html = "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                + "<body style='margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;"
                + "background:#181a1f;color:#e8eaf0;font:16px system-ui,sans-serif;text-align:center;padding:24px;box-sizing:border-box'>"
                + "<p style='font-size:20px;margin:0 0 8px'>Sin conexión</p>"
                + "<p style='color:#9aa0ad;margin:0 0 22px'>Para ver tus widgets hace falta internet.</p>"
                + "<button onclick='location.href=\"" + BASE + "\"' style='font:inherit;padding:10px 22px;border-radius:10px;border:0;"
                + "background:#4aa3ff;color:#07121f;font-weight:600'>Reintentar</button></body></html>";
        web.loadDataWithBaseURL(BASE, html, "text/html", "utf-8", BASE);
    }

    String version() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "?";
        }
    }

    /** Lo que la pagina puede pedirle a la app (window.WAApp). Solo la nuestra llega a cargarse aqui. */
    class Puente {
        @JavascriptInterface
        public String version() {
            return MainActivity.this.version();
        }

        /** La pagina avisa de tus ordenadores: [{"id": ..., "nombre": ...}]. Salen al mantener pulsado el icono de la app. */
        @JavascriptInterface
        public void equipos(String json) {
            if (Build.VERSION.SDK_INT < 25) return;
            try {
                JSONArray a = new JSONArray(json);
                ShortcutManager sm = getSystemService(ShortcutManager.class);
                if (sm == null) return;
                int max = Math.min(4, Math.max(0, sm.getMaxShortcutCountPerActivity()));
                List<ShortcutInfo> l = new ArrayList<>();
                for (int k = 0; k < a.length() && l.size() < max; k++) {
                    JSONObject o = a.getJSONObject(k);
                    String id = o.optString("id", ""), nombre = o.optString("nombre", "Ordenador");
                    if (!id.matches("[\\w.-]{1,80}")) continue;
                    if (nombre.isEmpty()) nombre = "Ordenador";
                    Intent i = new Intent(MainActivity.this, MainActivity.class).setAction(Intent.ACTION_MAIN)
                            .putExtra(EXTRA_EQUIPO, id).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP);
                    l.add(new ShortcutInfo.Builder(MainActivity.this, "eq-" + id)
                            .setShortLabel(nombre.length() > 24 ? nombre.substring(0, 24) : nombre)
                            .setLongLabel(nombre.length() > 40 ? nombre.substring(0, 40) : nombre)
                            .setIcon(Icon.createWithResource(MainActivity.this, R.mipmap.ic_launcher))
                            .setIntent(i).build());
                }
                sm.setDynamicShortcuts(l);
            } catch (Exception ignored) {
            }
        }

        /** Android 12 o mas: se puede pedir que los enlaces de la web (el QR del ordenador) abran la app sin pasar por el navegador. */
        @JavascriptInterface
        public boolean puedeEnlaces() {
            return Build.VERSION.SDK_INT >= 31;
        }

        @JavascriptInterface
        public void enlaces() {
            if (Build.VERSION.SDK_INT < 31) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        startActivity(new Intent(Settings.ACTION_APP_OPEN_BY_DEFAULT_SETTINGS, Uri.parse("package:" + getPackageName())));
                    } catch (Exception e) {
                        Toast.makeText(MainActivity.this, "Ajustes › Aplicaciones › Widget Arena › Abrir de forma predeterminada", Toast.LENGTH_LONG).show();
                    }
                }
            });
        }

        @JavascriptInterface
        public void compartir(final String texto) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, texto);
                    startActivity(Intent.createChooser(i, "Compartir"));
                }
            });
        }

        @JavascriptInterface
        public boolean copiar(final String texto) {
            final ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm == null) return false;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    cm.setPrimaryClip(ClipData.newPlainText("Widget Arena", texto));
                }
            });
            return true;
        }
    }
}
