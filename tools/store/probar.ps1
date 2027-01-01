# probar.ps1 - firma el paquete con un certificado de prueba, lo instala y comprueba que Widget Arena vive bien dentro
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Foto($n) { $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height; [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0, 0, 0, 0, $i.Size); $i.Save("$pwd\$n.png") }
function Bien($c, $t) { if ($c) { "ok    $t" } else { "FALLO $t"; $script:mal++ } }
$script:mal = 0
# primero, la carpeta tal cual (sin instalar), para ver los errores
$env:WIDGET_ARENA_DATA = "$pwd\datos"; $env:WIDGET_ARENA_NO_BOOTSTRAP = '1'
$d = Start-Process "$pwd\paquete\python\python.exe" -ArgumentList '-X', 'faulthandler', "$pwd\paquete\app\widget_arena.py" -PassThru -RedirectStandardOutput suelto-out.log -RedirectStandardError suelto-err.log
Start-Sleep 40; Foto 'suelto'; Bien (-not $d.HasExited) "suelto: sigue abierto ($($d.ExitCode))"
Get-Content suelto-out.log, suelto-err.log | Select-Object -Last 40
if (-not $d.HasExited) { Stop-Process $d -Force }; Get-Process QtWebEngineProcess, python -ErrorAction SilentlyContinue | Where-Object Path -like "$pwd*" | Stop-Process -Force
$env:WIDGET_ARENA_DATA = "$pwd\datos2"
$d = Start-Process "$pwd\paquete\python\python.exe" -ArgumentList "$pwd\tools\store\foto_calendario.py", "$pwd\paquete\app", "$pwd\calendario.png" -PassThru -Wait -RedirectStandardOutput cal-out.log -RedirectStandardError cal-err.log
Get-Content cal-out.log, cal-err.log | Select-Object -Last 12; Bien ((Get-Content cal-out.log -Raw) -match "CALENDARIOS \['sq\|\d+\|75', 'sq day\|\d+\|32'\]") 'los dos calendarios LED se abren, cada uno en su modo'
# el reloj LED abierto con doble clic y con el foco en su pagina (en Linux tumbaba el programa hasta el pack 283)
$env:WIDGET_ARENA_DATA = "$pwd\datos3"
foreach ($f in '', '1') {
  $env:WA_FILTRO = $f
  $d = Start-Process "$pwd\paquete\python\python.exe" -ArgumentList "$pwd\tools\store\foco_web.py", "$pwd\paquete\app", "$pwd\site\widgets\reloj-led.wawidget" -PassThru -Wait -RedirectStandardOutput "foco$f-out.log" -RedirectStandardError "foco$f-err.log"
  $va = (Get-Content "foco$f-out.log" -Raw) -match 'FOCO WEB OK'
  if ($f) { "dato  con el filtro de antes: $(if ($va) { 'tambien aguanta en Windows' } else { "se cierra ($($d.ExitCode))" })" } else { Get-Content "foco$f-out.log", "foco$f-err.log" | Select-Object -Last 12; Bien $va 'reloj LED abierto con doble clic y con el foco: sigue vivo' }
}
Remove-Item Env:WA_FILTRO
Remove-Item Env:WIDGET_ARENA_DATA, Env:WIDGET_ARENA_NO_BOOTSTRAP
$id = Get-Content tools\store\identidad.json -Raw | ConvertFrom-Json          # la misma identidad que el paquete
$c = New-SelfSignedCertificate -Type Custom -Subject $id.editor -KeyUsage DigitalSignature -CertStoreLocation Cert:\CurrentUser\My -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')
Export-Certificate -Cert $c -FilePath prueba.cer | Out-Null; Import-Certificate -FilePath prueba.cer -CertStoreLocation Cert:\LocalMachine\TrustedPeople | Out-Null
Copy-Item WidgetArena.msix firmado.msix; & "$env:KIT\signtool.exe" sign /fd SHA256 /sha1 $c.Thumbprint firmado.msix | Select-Object -Last 2
$t = Get-Date; Add-AppxPackage firmado.msix; $p = Get-AppxPackage $id.nombre
Bien ($null -ne $p) "instalado en $([int]((Get-Date) - $t).TotalSeconds) s: $($p.PackageFullName)"
if (-not $p) { Get-AppxLastError; exit 1 }
$casa = "$env:USERPROFILE\WidgetArena"
New-Item -ItemType Directory -Force "$casa\data\tienda" | Out-Null; Set-Content "$casa\data\tienda\regalo-arbol-avisado" 1          # que la prueba no sume un arbol en valivan.shop
Remove-Item Env:CI
Start-Process "shell:AppsFolder\$($p.PackageFamilyName)!App"
for ($i = 0; $i -lt 60 -and -not (Test-Path "$casa\data\widget_set.json"); $i++) { Start-Sleep 2 }
Start-Sleep 25; Foto 'store-1'
$pr = Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like "$($p.InstallLocation)*" }
$pr | Select-Object ProcessId, Name, CommandLine | Format-Table -Wrap | Out-String -Width 200
Bien ($pr | Where-Object Name -eq 'pythonw.exe') 'el programa sigue abierto'
Bien (Test-Path "$casa\data\widget_set.json") "las notas estan en $casa"
Bien (-not (Test-Path "$env:APPDATA\WidgetArena")) 'nada en AppData'
# un archivo con doble clic
Copy-Item paquete\app\defaults\regalos\arbol.wawidget "$env:USERPROFILE\arbol.wawidget"
$antes = (Get-Content "$casa\data\widget_set.json" -Raw).Length
cmd /c assoc .wawidget; Start-Process "$env:USERPROFILE\arbol.wawidget"; Start-Sleep 25; Foto 'store-2'
Copy-Item site\widgets\reloj-led.wawidget "$env:USERPROFILE\reloj-led.wawidget"; $uno = (Get-Process pythonw).Id
Start-Process "$env:USERPROFILE\reloj-led.wawidget"; Start-Sleep 25; Foto 'store-2b'
Bien ($uno -and (Get-Process -Id $uno -ErrorAction SilentlyContinue)) 'tras abrir el arbol y el reloj con doble clic, el programa es el mismo y sigue abierto'
Bien ((Get-Content "$casa\data\widget_set.json" -Raw).Length -gt $antes) 'y los dos han quedado en el escritorio'
# lo que pide la tienda: nada que instale o actualice programas, y las licencias dentro
$ap = Join-Path $p.InstallLocation 'app'
Bien (-not (Test-Path "$ap\herramientas.py") -and -not (Test-Path "$ap\pyi_update.py")) 'sin actualizador ni instalador dentro'
Bien ((Test-Path "$ap\LICENCIAS.md") -and (Test-Path "$ap\licencias\LGPL-3.txt")) 'las licencias van dentro'
# el arranque con Windows, desde dentro del paquete
@'
import asyncio
from winrt.windows.applicationmodel import StartupTask, Package
print('paquete', Package.current.id.full_name)
async def f():
    t = await StartupTask.get_async('WidgetArena'); print('antes', t.state.name)
    print('encender', (await t.request_enable_async()).name)
    t.disable(); print('apagar', (await StartupTask.get_async('WidgetArena')).state.name)
asyncio.run(f())
'@ | Set-Content "$env:USERPROFILE\arranque.py"
Invoke-CommandInDesktopPackage -PackageFamilyName $p.PackageFamilyName -AppId App -Command cmd.exe -Args "/c `"`"$($p.InstallLocation)\python\python.exe`" `"$env:USERPROFILE\arranque.py`" > `"$env:USERPROFILE\arranque.log`" 2>&1`""
Start-Sleep 10; Get-Content "$env:USERPROFILE\arranque.log"
Bien ((Get-Content "$env:USERPROFILE\arranque.log" -Raw) -match 'encender ENABLED') 'se puede encender el arranque con Windows'
Get-ChildItem "$casa\logs" -ErrorAction SilentlyContinue | ForEach-Object { Copy-Item $_.FullName "$pwd\$($_.BaseName).log" }
Get-ChildItem "$casa\logs\*" | Get-Content | Select-String 'ERROR|Traceback|AVISO|WARN' | Select-Object -Last 25
# reabrir y desinstalar
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 3
Start-Process "shell:AppsFolder\$($p.PackageFamilyName)!App"; Start-Sleep 25; Foto 'store-3'
Bien (Get-Process pythonw -ErrorAction SilentlyContinue) 'se vuelve a abrir'
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2
Remove-AppxPackage $p.PackageFullName; Bien (Test-Path "$casa\data\widget_set.json") 'al desinstalar, las notas se quedan'
"fallos: $script:mal"; if ($script:mal) { exit 1 }
exit 0
