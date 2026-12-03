# pyi_post_install.py
"""Paso propio de Widget Arena al instalar con py-installer. Lo ejecuta el instalador con el Python del
programa, pasandole la carpeta del programa:

1. Donde viven tus notas (widget_arena_location.json). Si ya existe, no se toca: lo dejo una instalacion
   anterior y apunta a tus notas. Si no, se crea con los sitios de siempre (los mismos que usaba el
   instalador anterior), asi que una instalacion nueva encuentra las notas que ya tuvieras.
2. Restos del instalador anterior (herramientas.py): sus accesos directos con otro nombre ("WidgetArena")
   y su entrada en "Aplicaciones instaladas" de Windows. Los nuevos los pone py-installer justo despues.
3. El lanzador (widget_arena_lanzador.pyw, el de herramientas.py): los accesos directos abren con el
   (launcher en py-installer.toml). Deja un registro del arranque (arranque.log) y, si el programa no
   llega a abrirse, lo dice en una ventana.
4. Linux: las librerias del sistema que necesita la ventana de Qt (pregunta antes de instalarlas).

No borra nunca datos ni notas."""
import json
import os
import sys

APP = "WidgetArena"                     # nombre de las carpetas (el mismo de siempre: ahi estan las notas)
LOC_NAME = "widget_arena_location.json"
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"


def say(msg):
    print(msg, flush=True)


def home():
    return os.path.expanduser("~")


def user_dirs():
    """Los mismos sitios que herramientas.user_dirs (instalador anterior)."""
    if IS_WIN:
        local = os.environ.get("LOCALAPPDATA") or os.path.join(home(), "AppData", "Local")
        roam = os.environ.get("APPDATA") or os.path.join(home(), "AppData", "Roaming")
        return {"program": os.path.join(local, "Programs", APP), "data": os.path.join(roam, APP, "data"),
                "cache": os.path.join(local, APP, "cache")}
    if IS_MAC:
        return {"program": os.path.join(home(), "Applications", APP),
                "data": os.path.join(home(), "Library", "Application Support", APP, "data"),
                "cache": os.path.join(home(), "Library", "Caches", APP)}
    share = os.environ.get("XDG_DATA_HOME") or os.path.join(home(), ".local", "share")
    cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(home(), ".cache")
    return {"program": os.path.join(share, APP, "app"), "data": os.path.join(share, APP, "data"),
            "cache": os.path.join(cache, APP)}


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def location(prog):
    loc = os.path.join(prog, LOC_NAME)
    cur = read_json(loc)
    if cur.get("data_dir"):
        say("tus notas siguen en %s" % cur["data_dir"])
        return
    d = user_dirs()
    old = os.path.join(d["program"], LOC_NAME)
    prev = read_json(old) if not same(d["program"], prog) else {}
    if prev.get("data_dir"):                   # macOS: el instalador anterior ponia el programa en otra carpeta
        data = dict(prev)
        say("notas de la instalacion anterior (%s): %s" % (d["program"], data["data_dir"]))
    else:
        data = {"installed": True, "app": APP, "data_dir": d["data"], "cache_dir": d["cache"]}
        say("notas en %s" % d["data"])
    for k in ("data_dir", "cache_dir"):
        try:
            os.makedirs(data[k], exist_ok=True)
        except (OSError, KeyError):
            pass
    write_json(loc, data)


def old_installer_leftovers(prog):
    man_path = os.path.join(prog, "install_manifest.json")
    man = read_json(man_path)
    links = [t for t in man.get("shortcuts", []) if isinstance(t, str)]
    for t in links:
        if os.path.basename(t).startswith(APP + "."):          # WidgetArena.lnk / .desktop / .command (los nuevos: "Widget Arena")
            try:
                os.remove(t)
                say("acceso directo anterior quitado: %s" % t)
            except FileNotFoundError:
                pass
            except OSError as e:
                say("no se pudo quitar %s: %s" % (t, e))
    if links:
        man["shortcuts"] = []
        man["pyi"] = True                                       # instalado ahora con py-installer (desinstalar: Aplicaciones instaladas)
        try:
            write_json(man_path, man)
        except OSError:
            pass
    if IS_WIN:
        try:
            import winreg
            key = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\%s" % APP
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)     # la entrada nueva es "widget-arena"
            say("entrada anterior de Aplicaciones instaladas quitada")
        except FileNotFoundError:
            pass
        except OSError as e:
            say("no se pudo quitar la entrada anterior de Aplicaciones instaladas: %s" % e)
    # el arranque automatico lo pone el propio programa (menu de la bandeja) y sigue valiendo tal cual


def launcher(prog):
    try:
        sys.path.insert(0, prog)
        import herramientas
        src = herramientas.LAUNCHER_SRC.replace("__APP__", "Widget Arena").replace("__SCRIPT__", "widget_arena.py")
        path = os.path.join(prog, "widget_arena_lanzador.pyw")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        say("lanzador: %s" % path)
    except Exception as e:                                       # sin el se abre directamente (sin registro del arranque)
        say("no se pudo crear el lanzador: %s" % e)


def linux_system_libs(prog):
    if IS_WIN or IS_MAC:
        return
    entry = os.path.join(prog, "widget_arena.py")
    try:
        src = open(entry, encoding="utf-8").read()
    except OSError:
        return
    head = src.split("\n_wa_bootstrap()\n")[0]                 # solo las funciones de arranque, sin abrir el programa
    ns = {"__file__": entry, "__name__": "wa_boot"}
    try:
        exec(compile(head, entry, "exec"), ns)
        ns["_wa_bootstrap_system"]()
    except SystemExit:
        pass
    except Exception as e:
        say("no se pudo comprobar las librerias del sistema: %s" % e)


def main():
    prog = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    location(prog)
    old_installer_leftovers(prog)
    launcher(prog)
    linux_system_libs(prog)
    return 0


if __name__ == "__main__":
    sys.exit(main())
