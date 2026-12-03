@echo off
rem Widget Arena - instalador para Windows (no necesita permisos de administrador ni Python).
rem Este archivo es un .cmd con un script de PowerShell dentro: lo extrae y lo ejecuta.
title Widget Arena - instalador
set "WA_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:WA_SELF); $i=$t.IndexOf('#'+'#PS##'); $p=Join-Path $env:TEMP 'widget-arena-setup.ps1'; [IO.File]::WriteAllText($p,$t.Substring($i),(New-Object Text.UTF8Encoding $true)); & powershell -NoProfile -ExecutionPolicy Bypass -File $p; exit $LASTEXITCODE"
set "WA_RC=%ERRORLEVEL%"
if not "%WA_RC%"=="0" pause
exit /b %WA_RC%
##PS##
# ---------------------------------------------------------------------------------------------
# Widget Arena - instalador de Windows.
# Todo va a carpetas del usuario (sin administrador): consigue un Python propio con "uv", lo prepara y deja el programa
# instalado con sus accesos directos, su icono y su entrada en "Aplicaciones instaladas". Volver a ejecutarlo actualiza.
# ---------------------------------------------------------------------------------------------
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }

$Base  = '__BASE_URL__'
$Producto = ''      # [PACK226] en dl/instalar-<producto>.cmd: el widget de la tienda que se instala con su codigo (vacio: solo el programa)
$Prefijo  = ''      # las letras con las que empiezan sus codigos (TIM)
$Root  = Join-Path $env:LOCALAPPDATA 'WidgetArena'
$Bin   = Join-Path $Root 'bin'
$Rt    = Join-Path $Root 'runtime'
$Stage = Join-Path $Root 'stage'
$Prog  = Join-Path $env:LOCALAPPDATA 'Programs\WidgetArena'
$RegKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\WidgetArena'
$Total = 5
$LogDir  = Join-Path $Root 'logs'
$LogFile = Join-Path $LogDir 'instalacion.log'
try { New-Item -ItemType Directory -Force -Path $LogDir | Out-Null; Start-Transcript -Path $LogFile -Append -Force | Out-Null } catch { }

function Step([int]$n, [string]$text) {
    Write-Host ''
    Write-Host ("[{0}/{1}] {2}" -f $n, $Total, $text) -ForegroundColor Cyan
}
function Say([string]$text) { Write-Host ('      ' + $text) }

function Get-File([string]$url, [string]$dest) {
    $last = $null
    for ($try = 1; $try -le 3; $try++) {
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $dest
            if ((Get-Item $dest).Length -gt 0) { return }
        } catch {
            $last = $_
            # disco lleno: no es la conexion, y reintentar no sirve de nada
            if ([string]$_ -match 'espacio en disco|not enough space|disk.*full|0x80070070') {
                $drv = Split-Path -Qualifier $env:LOCALAPPDATA
                throw ('El disco ' + $drv + ' esta lleno: no cabe ni un archivo pequeno.' + "`n`n" + 'Libera espacio (vacia la Papelera, borra descargas o programas que no uses) y vuelve a ejecutar el instalador: continuara donde lo dejo.')
            }
        }
        Start-Sleep -Seconds (2 * $try)
    }
    throw ("No se pudo descargar " + $url + " (" + $last + "). Comprueba tu conexion a internet.")
}

function Invoke-Native([string]$exe, [string[]]$argList) {
    & $exe @argList
    if ($LASTEXITCODE -ne 0) { throw ("Fallo: " + (Split-Path $exe -Leaf) + " " + ($argList -join ' ') + " (codigo " + $LASTEXITCODE + ")") }
}

# Todo lo de Widget Arena que este abierto, este donde este instalado: el programa (python con widget_arena.py, o un .exe
# compilado) y sus procesos de paginas web. Si quedara alguno, tendria cogidas las librerias (la instalacion quedaria a medias) y,
# al abrir el programa nuevo, el codigo de compra le llegaria a el en vez de al nuevo.
function Get-WaProcs {
    $all = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue)
    $main = @($all | Where-Object { $_.ProcessId -ne $PID -and (
        ($_.Name -like 'python*' -and $_.CommandLine -and $_.CommandLine -like '*widget_arena*.py*' -and $_.CommandLine -notlike '*herramientas.py*') -or
        ($_.Name -like 'widget*arena*.exe') ) })
    $ids = @($main | ForEach-Object { $_.ProcessId })
    $web = @($all | Where-Object { $_.Name -eq 'QtWebEngineProcess.exe' -and (($ids -contains $_.ParentProcessId) -or
        ($_.ExecutablePath -and ($_.ExecutablePath -like ($Prog + '\*') -or $_.ExecutablePath -like ($Root + '\*')))) })
    return @($main + $web)
}

# Espacio libre en el disco donde se instala (los datos del usuario): sin el, las librerias quedan a medias. Hace falta menos si ya
# estan (actualizar o reparar). Las descargas van a una cache propia que se borra al terminar bien (si falla, se aprovecha al reintentar).
function Test-Space {
    $drv = Split-Path -Qualifier $env:LOCALAPPDATA
    $free = $null
    try { $free = [math]::Floor((Get-PSDrive -Name $drv.TrimEnd(':') -ErrorAction Stop).Free / 1MB) } catch { return }
    $need = 1600
    if (Test-Path (Join-Path $Prog '.venv\Lib\site-packages\PySide6\Qt6Core.dll')) { $need = 1000 }   # actualizar o reparar
    Say ('espacio libre en ' + $drv + ' ' + $free + ' MB (hacen falta unos ' + $need + ' MB)')
    if ($free -lt $need) {
        throw ('No hay espacio suficiente en el disco ' + $drv + ' quedan ' + $free + ' MB y hacen falta unos ' + $need + ' MB.' + "`n`n" +
               'Libera espacio (vacia la Papelera, borra descargas o programas que no uses) y vuelve a ejecutar el instalador: continuara donde lo dejo.')
    }
}

function Stop-Running {
    for ($round = 0; $round -lt 3; $round++) {
        $p = @(Get-WaProcs)
        if ($p.Count -eq 0) { return }
        if ($round -eq 0) { Say ('cerrando Widget Arena (' + $p.Count + ' procesos abiertos)') }
        foreach ($x in $p) { Stop-Process -Id $x.ProcessId -Force -ErrorAction SilentlyContinue }
        foreach ($x in $p) { Wait-Process -Id $x.ProcessId -Timeout 5 -ErrorAction SilentlyContinue }
        Start-Sleep -Milliseconds 500
    }
    for ($ask = 0; $ask -lt 3; $ask++) {
        $p = @(Get-WaProcs)
        if ($p.Count -eq 0) { return }
        Show-Box ('Hay un Widget Arena abierto que no se puede cerrar desde aqui (' + (($p | ForEach-Object { $_.Name + ' ' + $_.ProcessId }) -join ', ') + ").`n`nCierralo (icono junto al reloj > Salir, o desde el Administrador de tareas) y pulsa Aceptar.") 'Warning'
        foreach ($x in @(Get-WaProcs)) { Stop-Process -Id $x.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 1
    }
    if (@(Get-WaProcs).Count -gt 0) { throw 'Sigue abierto Widget Arena y no se puede instalar encima. Cierralo y vuelve a ejecutar el instalador.' }
}

# Librerias completas: cada archivo que dice su lista (RECORD) esta en su sitio. Devuelve los paquetes a los que les falta algo
# ('PySide6_WebEngine==6.12.1.140 ...'). Una instalacion interrumpida deja paquetes que se importan pero no arrancan.
function Test-QtLibs([string]$vpy) {
    # Devuelve 'PySide6==x.y.z' si a las librerias de Qt les falta algo (o '' si estan completas): cada archivo de su lista (RECORD)
    # y los de las paginas web, que un intento interrumpido puede dejar sin copiar aunque el paquete parezca instalado. No se
    # importa PySide6 (si esta roto podria cerrarse sin decir nada): solo se miran archivos.
    $chk = Join-Path $Stage 'comprobar_qt.py'
    Set-Content -Path $chk -Encoding ASCII -Value @'
import importlib.metadata as m, importlib.util, os
bad = False
for d in ('shiboken6', 'PySide6', 'PySide6_Essentials', 'PySide6_Addons', 'PySide6_WebEngine', 'PySide6_Pdf'):
    try:
        dist = m.distribution(d)
    except Exception:
        continue
    if any('__pycache__' not in str(f) and not os.path.exists(str(f.locate())) for f in (dist.files or [])):
        bad = True
try:
    base = list(importlib.util.find_spec('PySide6').submodule_search_locations)[0]
    if os.path.exists(os.path.join(base, 'Qt6WebEngineCore.dll')) or os.path.exists(os.path.join(base, 'QtWebEngineCore.pyd')):
        for f in ('resources/qtwebengine_resources.pak', 'QtWebEngineProcess.exe', 'Qt6WebEngineCore.dll', 'QtWebEngineCore.pyd'):
            if not os.path.exists(os.path.join(base, f)):
                bad = True
except Exception:
    bad = True
try:
    v = m.version('PySide6')
except Exception:
    v = ''
print(('PySide6==' + v if v else 'PySide6') if bad else 'OK')
'@
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $out = (& $vpy $chk 2>$null | Out-String).Trim()
    $ErrorActionPreference = $old
    if ($out -eq 'OK') { return '' }
    if (-not $out) { return 'PySide6' }                # ni siquiera pudo mirar: se reinstala
    return $out
}

# [PACK226] codigo de compra: PREFIJO-XXXX-XXXX-XXXX-XXXX (16 en base 32 de Crockford, el ultimo de control). Devuelve '' si no vale.
function Test-Codigo([string]$t, [string]$pre) {
    $A = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
    $s = ($t.ToUpper() -replace '[^A-Z0-9]', '')
    if ($pre -and $s.StartsWith($pre) -and $s.Length -eq ($pre.Length + 16)) { $s = $s.Substring($pre.Length) }
    $s = $s.Replace('O', '0').Replace('I', '1').Replace('L', '1')
    if ($s.Length -ne 16) { return '' }
    $sum = 0
    for ($i = 0; $i -lt 15; $i++) {
        $v = $A.IndexOf([string]$s[$i])
        if ($v -lt 0) { return '' }
        $sum += ($i + 1) * $v
    }
    if ($A.IndexOf([string]$s[15]) -lt 0 -or [string]$A[$sum % 31] -ne [string]$s[15]) { return '' }
    return ($pre + '-' + $s.Substring(0, 4) + '-' + $s.Substring(4, 4) + '-' + $s.Substring(8, 4) + '-' + $s.Substring(12, 4))
}

function Read-Codigo([string]$nombre, [string]$pre) {
    try { Add-Type -AssemblyName Microsoft.VisualBasic } catch { return '' }
    $msg = 'Escribe el codigo de compra de ' + $nombre + ' (te llego por correo; empieza por ' + $pre + '-).' + "`n`nPuedes copiarlo del correo y pegarlo aqui."
    for ($i = 0; $i -lt 6; $i++) {
        $t = [Microsoft.VisualBasic.Interaction]::InputBox($msg, ('Instalar ' + $nombre), '')
        if (-not $t) { return '' }
        $c = Test-Codigo $t $pre
        if ($c) { return $c }
        $msg = 'Ese codigo no esta bien escrito: son ' + $pre + '- y 16 letras y numeros (la O vale como cero, y la I o la L como uno).' + "`n`nRevisalo y vuelve a escribirlo:"
    }
    return ''
}

function Show-Box([string]$text, [string]$icon) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        [void][Windows.Forms.MessageBox]::Show($text, 'Widget Arena', 'OK', $icon)
    } catch { }
}

try {
    Write-Host ''
    Write-Host '  ==============================' -ForegroundColor Yellow
    Write-Host '        Widget Arena'              -ForegroundColor Yellow
    Write-Host '  ==============================' -ForegroundColor Yellow
    Write-Host '  Se instala solo para tu usuario. No hace falta nada mas: ni Python ni permisos de administrador.'
    Write-Host '  La primera vez descarga unos cientos de MB (las librerias de Qt); puede tardar unos minutos.'

    $Codigo = ''                                       # [PACK226] el codigo del widget de la tienda (se pide antes de la espera larga)
    if ($Producto) {
        Write-Host ''
        Write-Host ('  Este instalador pone a ' + $Producto + ' en tu escritorio.') -ForegroundColor Yellow
        if ($env:WA_CODIGO) { $Codigo = Test-Codigo $env:WA_CODIGO $Prefijo }
        if (-not $Codigo) { $Codigo = Read-Codigo $Producto $Prefijo }
        if ($Codigo) {
            Say ('codigo de ' + $Producto + ': ' + $Codigo.Substring(0, $Prefijo.Length + 5) + '...')
        } else {
            Show-Box ('Sin codigo se instala solo Widget Arena.' + "`n`n" + 'Cuando lo tengas, abre el menu de su icono (junto al reloj) y elige Canjear codigo.') 'Information'
        }
    }

    Say ('registro de esta instalacion: ' + $LogFile)
    Say ('Windows ' + [Environment]::OSVersion.Version + ' | PowerShell ' + $PSVersionTable.PSVersion + ' | procesador ' + $env:PROCESSOR_ARCHITECTURE + ' | usuario ' + $env:USERNAME)
    Say ('programa en ' + $Prog)
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'Widget Arena necesita un Windows de 64 bits.' }
    New-Item -ItemType Directory -Force -Path $Root, $Bin, $Rt, $Stage | Out-Null
    Stop-Running
    Test-Space
    $env:PIP_CACHE_DIR = Join-Path $Root 'cache\pip'     # descargas de pip en una cache propia (se borra al terminar bien)

    # --- 1) uv: una herramienta de un solo archivo que descarga y gestiona Python -----------------------------------
    Step 1 'Preparando el gestor de Python (uv)'
    $uv = Join-Path $Bin 'uv.exe'
    $uvOk = $false
    if (Test-Path $uv) { try { & $uv --version | Out-Null; $uvOk = ($LASTEXITCODE -eq 0) } catch { $uvOk = $false } }
    if ($uvOk) {
        Say 'ya estaba instalado'
    } else {
        $zip = Join-Path $Root 'uv.zip'
        # Siempre la version de 64 bits Intel/AMD: en Windows ARM funciona (emulada) y evita librerias que aun no existen para ARM.
        Get-File 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip' $zip
        $tmp = Join-Path $Root 'uv-tmp'
        if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
        Expand-Archive -Path $zip -DestinationPath $tmp -Force
        $found = Get-ChildItem -Path $tmp -Recurse -Filter 'uv.exe' | Select-Object -First 1
        if (-not $found) { throw 'El archivo descargado de uv no contiene uv.exe.' }
        Copy-Item $found.FullName $uv -Force
        Remove-Item -Recurse -Force $tmp, $zip
        Say 'listo'
    }

    # --- 2) Python 3.12 propio (no toca el Python que tengas instalado) ---------------------------------------------
    Step 2 'Preparando Python 3.12'
    $env:UV_PYTHON_INSTALL_DIR = $Rt
    $env:UV_CACHE_DIR = Join-Path $Root 'cache'
    $env:UV_PYTHON_PREFERENCE = 'only-managed'
    $env:UV_PYTHON_DOWNLOADS = 'automatic'
    $env:UV_NO_PROGRESS = '1'
    # uv no lee el proxy de Windows: si PowerShell si llega a GitHub por uno, se lo pasamos.
    if (-not ($env:HTTPS_PROXY -or $env:https_proxy)) {
        try {
            $sp = [Net.WebRequest]::GetSystemWebProxy(); $tu = [Uri]'https://github.com'
            if (-not $sp.IsBypassed($tu)) { $pu = $sp.GetProxy($tu); if ($pu -and $pu.AbsoluteUri -ne $tu.AbsoluteUri) { $env:HTTPS_PROXY = $pu.AbsoluteUri; Say ('proxy del sistema: ' + $pu.AbsoluteUri) } }
        } catch { }
    }
    function Run-Uv([string[]]$uvArgs) {
        $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        try { $o = & $uv @uvArgs 2>&1 | ForEach-Object { [string]$_ }; $rc = $LASTEXITCODE } catch { $o = @([string]$_); $rc = 99 }
        $ErrorActionPreference = $old
        $o | ForEach-Object { Write-Host ('      ' + $_) }
        return @{ rc = $rc; out = @($o) }
    }
    $py = $null; $uvTail = ''
    $tries = @(
        @{ n = 'normal'; dir = $Rt; env = @{} },
        @{ n = 'carpeta nueva y certificados de Windows'; dir = (Join-Path $Root 'py2'); env = @{ UV_SYSTEM_CERTS = '1' } },
        @{ n = 'carpeta corta y conexion lenta'; dir = (Join-Path $env:LOCALAPPDATA 'WA-py'); env = @{ UV_SYSTEM_CERTS = '1'; UV_HTTP_TIMEOUT = '300'; UV_CONCURRENT_DOWNLOADS = '1' } }
    )
    foreach ($t in $tries) {
        foreach ($k in $t.env.Keys) { Set-Item -Path ('Env:' + $k) -Value $t.env[$k] }
        if ($t -ne $tries[0]) { Say ('reintentando con ' + $t.n + '...') }
        # una carpeta de un intento anterior a medias (sin Lib\os.py) hace que uv falle al escribir dentro de ella
        New-Item -ItemType Directory -Force -Path $t.dir | Out-Null
        $env:UV_PYTHON_INSTALL_DIR = $t.dir
        Get-ChildItem -LiteralPath $t.dir -Directory -Filter 'cpython-3.12*' -ErrorAction SilentlyContinue |
            Where-Object { -not (Test-Path (Join-Path $_.FullName 'Lib\os.py')) } |
            ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue }
        $r = Run-Uv @('python', 'install', '3.12')
        if ($r.rc -eq 0) {
            $f = & $uv python find 3.12
            if ($LASTEXITCODE -eq 0 -and $f) { $py = ([string]@($f)[0]).Trim(); break }
        }
        $uvTail = (($r.out | Where-Object { $_.Trim() } | Select-Object -Last 4) -join ' | ')
        Start-Sleep -Seconds 2
    }
    if (-not $py -or -not (Test-Path $py)) {
        # Plan B: bajar Python con PowerShell (que si respeta tu proxy y tus certificados) y descomprimirlo con tar.
        Say 'uv no pudo bajar Python; probando una descarga directa...'
        try {
            $rel = Invoke-RestMethod -UseBasicParsing -Uri 'https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest'
            $as = @($rel.assets | Where-Object { $_.name -match '^cpython-3\.12\.\d+\+\d+-x86_64-pc-windows-msvc-install_only\.tar\.gz$' }) | Select-Object -First 1
            if (-not $as) { $as = @($rel.assets | Where-Object { $_.name -match '^cpython-3\.12\.\d+\+\d+-x86_64-pc-windows-msvc-install_only_stripped\.tar\.gz$' }) | Select-Object -First 1 }
            if (-not $as) { throw 'no hay Python 3.12 para Windows en la ultima version publicada' }
            $tgz = Join-Path $Root 'python-3.12.tar.gz'
            Get-File $as.browser_download_url $tgz
            $dest = Join-Path $Rt 'manual-3.12'
            if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
            New-Item -ItemType Directory -Force -Path $dest | Out-Null
            & tar.exe -xzf $tgz -C $dest
            if ($LASTEXITCODE -ne 0) { throw ('tar fallo (codigo ' + $LASTEXITCODE + ')') }
            $cand = Join-Path $dest 'python\python.exe'
            if (-not (Test-Path $cand)) { throw 'el archivo descargado no contiene python.exe' }
            & $cand -c "import sys; assert sys.version_info[:2] == (3, 12)"
            if ($LASTEXITCODE -ne 0) { throw 'el Python descargado no arranca' }
            $py = $cand
        } catch { $uvTail += ' | descarga directa: ' + $_.Exception.Message }
    }
    if (-not $py -or -not (Test-Path $py)) {
        throw ('No se pudo conseguir Python 3.12. Puede ser Windows Defender (acceso controlado a carpetas) u otro antivirus que borra archivos mientras se descomprimen, o un proxy o cortafuegos que bloquea GitHub. Prueba a pausar el antivirus unos minutos y vuelve a ejecutar el instalador. Ultimos mensajes: ' + $uvTail)
    }
    Say $py

    # --- 3) el programa --------------------------------------------------------------------------------------------
    Step 3 'Descargando Widget Arena'
    foreach ($f in @('widget_arena.py', 'herramientas.py', 'pyi_update.py', 'VERSION')) { Get-File ($Base + '/dl/' + $f) (Join-Path $Stage $f) }
    Get-File ($Base + '/dl/icon.ico') (Join-Path $Stage 'icon.ico')
    # notas de bienvenida (opcional: si no se pueden bajar, el programa arranca igual, solo que vacio)
    try {
        $dz = Join-Path $Stage 'defaults.zip'
        Get-File ($Base + '/dl/defaults.zip') $dz
        Expand-Archive -LiteralPath $dz -DestinationPath $Stage -Force
    } catch { Say 'no se pudieron bajar las notas de bienvenida (se omiten)' }
    # fuente predeterminada: el programa la pregunta, con muestras, la primera vez que se abre. Solo si defines WA_FONT (instalacion desatendida) se fija aqui.
    if ($env:WA_FONT -and (Test-Path (Join-Path $Stage 'defaults'))) {
        try {
            $dd = Join-Path $Stage 'defaults\data'
            New-Item -ItemType Directory -Force -Path $dd | Out-Null
            $js = '{"default_font": "' + ($env:WA_FONT -replace '[\\"]', '') + '", "asked": true}'
            [IO.File]::WriteAllText((Join-Path $dd 'fuentes.json'), $js, (New-Object Text.UTF8Encoding $false))
            Say ('fuente predeterminada: ' + $env:WA_FONT)
        } catch { Say 'no se pudo fijar la fuente (se preguntara al abrir el programa)' }
    }
    $version = (Get-Content (Join-Path $Stage 'VERSION') -Raw).Trim()
    Say ('version ' + $version)

    # --- 4) instalacion (carpeta del programa, datos, entorno con sus librerias y accesos directos) -------------------
    Step 4 'Instalando el programa y sus librerias (la parte lenta)'
    # un entorno a medias de un intento anterior (python.exe sin pyvenv.cfg) se rehace solo
    $oldVenv = Join-Path $Prog '.venv'
    if ((Test-Path $oldVenv) -and -not (Test-Path (Join-Path $oldVenv 'pyvenv.cfg'))) {
        Say 'entorno anterior incompleto: se borra para rehacerlo'
        Remove-Item -LiteralPath $oldVenv -Recurse -Force -ErrorAction SilentlyContinue
    }
    Stop-Running                                       # por si se abrio mientras descargaba
    Invoke-Native $py @('-u', (Join-Path $Stage 'herramientas.py'), 'install', 'widget_arena.py', '--mode', 'script', '--desktop', '--menu', '--venv', 'yes')

    # --- 5) icono, "Aplicaciones instaladas" y desinstalador -------------------------------------------------------
    Step 5 'Terminando: icono y desinstalador'
    Copy-Item (Join-Path $Stage 'icon.ico') (Join-Path $Prog 'widget_arena.ico') -Force
    Copy-Item (Join-Path $Stage 'pyi_update.py') (Join-Path $Prog 'pyi_update.py') -Force   # actualizador comun (py-installer)
    $manFile = Join-Path $Prog 'install_manifest.json'
    if (-not (Test-Path $manFile)) { throw 'La instalacion no termino (no hay manifiesto).' }
    $man = Get-Content $manFile -Raw | ConvertFrom-Json
    $vpy = Join-Path $Prog '.venv\Scripts\python.exe'

    # [PACK226] una instalacion anterior interrumpida puede haber dejado Qt a medias: se comprueba archivo a archivo y se repara
    $rotos = Test-QtLibs $vpy
    if ($rotos) {
        Say ('librerias incompletas (' + $rotos + '): se reinstalan')
        Stop-Running
        Invoke-Native $vpy @('-m', 'pip', 'install', '--force-reinstall', $rotos)          # con sus dependencias: Essentials, Addons, WebEngine...
        $rotos = Test-QtLibs $vpy
        if ($rotos) { throw ('Las librerias de Qt siguen incompletas (' + $rotos + '). Cierra Widget Arena y vuelve a ejecutar el instalador; si se repite, puede que el antivirus este bloqueando archivos.') }
        Say 'librerias reparadas'
    }
    $sh = New-Object -ComObject WScript.Shell
    foreach ($lnk in @($man.shortcuts)) {
        if ($lnk -and (Test-Path $lnk)) {
            $s = $sh.CreateShortcut($lnk)
            $s.IconLocation = (Join-Path $Prog 'widget_arena.ico') + ',0'
            $s.Description = 'Widget Arena'
            $s.Save()
        }
    }

    $un = @'
Add-Type -AssemblyName System.Windows.Forms
$r = [Windows.Forms.MessageBox]::Show('¿Desinstalar Widget Arena?', 'Widget Arena', 'YesNo', 'Question')
if ($r -ne 'Yes') { exit 0 }
$d = [Windows.Forms.MessageBox]::Show("¿Borrar también tus notas y ajustes?`n`nSi dices que no, se conservan por si vuelves a instalarlo.", 'Widget Arena', 'YesNo', 'Question')
try {
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -and $_.Name -like 'python*' -and $_.CommandLine -like '*Programs\WidgetArena*widget_arena.py*' -and $_.ProcessId -ne $PID } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
} catch { }
Start-Sleep -Milliseconds 800
$a = @('-u', '__PROG__\herramientas.py', 'uninstall', 'widget_arena.py', '--program-dir', '__PROG__')
if ($d -eq 'Yes') { $a += '--remove-data' }
try { & '__PY__' @a } catch { }
Remove-Item -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\WidgetArena' -Recurse -Force -ErrorAction SilentlyContinue
Start-Process -WindowStyle Hidden -FilePath cmd.exe -ArgumentList '/c ping -n 4 127.0.0.1 >nul & rmdir /s /q "__ROOT__"'
[void][Windows.Forms.MessageBox]::Show('Widget Arena se ha desinstalado.', 'Widget Arena', 'OK', 'Information')
'@
    $un = $un.Replace('__PROG__', $Prog).Replace('__PY__', $py).Replace('__ROOT__', $Root)
    [IO.File]::WriteAllText((Join-Path $Root 'uninstall.ps1'), $un, (New-Object Text.UTF8Encoding $true))

    New-Item -Path $RegKey -Force | Out-Null
    $vals = @{
        DisplayName     = 'Widget Arena'
        DisplayVersion  = $version
        Publisher       = 'Widget Arena'
        InstallLocation = $Prog
        DisplayIcon     = (Join-Path $Prog 'widget_arena.ico')
        UninstallString = ('powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + (Join-Path $Root 'uninstall.ps1') + '"')
        URLInfoAbout    = $Base
    }
    foreach ($k in $vals.Keys) { New-ItemProperty -Path $RegKey -Name $k -Value $vals[$k] -PropertyType String -Force | Out-Null }
    New-ItemProperty -Path $RegKey -Name NoModify -Value 1 -PropertyType DWord -Force | Out-Null
    New-ItemProperty -Path $RegKey -Name NoRepair -Value 1 -PropertyType DWord -Force | Out-Null

    Remove-Item -Recurse -Force $Stage -ErrorAction SilentlyContinue

    # Comprobacion: ¿cargan de verdad las librerias? (si no, se dice aqui y no con un programa que "no hace nada")
    Say 'comprobando que las librerias cargan...'
    $smoke = ''; $smokeRc = 1
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try {
        $env:QT_QPA_PLATFORM = 'offscreen'
        $smoke = (& $vpy -c "import numpy; from PySide6 import QtWidgets, QtWebEngineWidgets; print('QT_OK')" 2>&1 | Out-String)
        $smokeRc = $LASTEXITCODE
    } catch { $smoke = [string]$_ }
    $ErrorActionPreference = $old
    Remove-Item Env:\QT_QPA_PLATFORM -ErrorAction SilentlyContinue
    if ($smokeRc -ne 0 -or $smoke -notmatch 'QT_OK') {
        Write-Host $smoke -ForegroundColor Yellow
        $hint = ''
        if ($smoke -match 'DLL load failed') { $hint = "`n`nFalta el componente 'Microsoft Visual C++ Redistributable'. Instalalo desde https://aka.ms/vs/17/release/vc_redist.x64.exe y abre Widget Arena desde el menu Inicio." }
        $tl = ($smoke -split "`n" | Where-Object { $_.Trim() } | Select-Object -Last 6) -join "`n"
        try { Stop-Transcript | Out-Null } catch { }
        Show-Box ("Widget Arena se ha instalado, pero sus librerias no cargan en este equipo, asi que no se abrira todavia.`n`n" + $tl + $hint + "`n`nRegistro: " + $LogFile) 'Warning'
        exit 2
    }
    Say 'librerias correctas'
    Remove-Item -Recurse -Force (Join-Path $Root 'cache') -ErrorAction SilentlyContinue        # las descargas ya no hacen falta: espacio libre

    Write-Host ''
    Write-Host '  Listo. Widget Arena esta instalado.' -ForegroundColor Green
    Write-Host '  Lo encuentras en el menu Inicio y en el escritorio. Se abre ahora; busca su icono junto al reloj.'
    $cmd = @($man.command)
    $argStr = '"' + $cmd[1] + '"'
    if ($Codigo) { $argStr += ' --canjear ' + $Codigo }        # [PACK226] al abrirse canjea el codigo: el widget aparece en el escritorio
    Start-Process -FilePath $cmd[0] -ArgumentList $argStr -WorkingDirectory $Prog
    Start-Sleep -Seconds 2
    if ($Codigo) {
        Show-Box ("Listo. Widget Arena se esta abriendo y en unos segundos aparecera " + $Producto + " en tu escritorio.`n`nPara cambiarlo de sitio, arrastralo. Mas opciones: clic derecho sobre el, o el icono de Widget Arena junto al reloj.") 'Information'
    } else {
        Show-Box ("Widget Arena esta instalado y se esta abriendo.`n`nBusca su icono junto al reloj (si no lo ves, en las flechas de iconos ocultos). Tambien lo tienes en el menu Inicio y en el escritorio.`n`nSi alguna vez no se abre, mira su registro: " + (Join-Path $Prog 'arranque.log')) 'Information'
    }
    try { Stop-Transcript | Out-Null } catch { }
    exit 0
}
catch {
    Write-Host ''
    Write-Host ('  ERROR: ' + $_.Exception.Message) -ForegroundColor Red
    Write-Host ('  ' + $_.ScriptStackTrace) -ForegroundColor DarkGray
    Show-Box ("No se pudo completar la instalacion:`n`n" + $_.Exception.Message + "`n`nPuedes volver a ejecutar el instalador: continuara donde lo dejo.`n`nRegistro: " + $LogFile) 'Error'
    try { Stop-Transcript | Out-Null } catch { }
    exit 1
}
