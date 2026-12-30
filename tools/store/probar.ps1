# probar.ps1 - firma el paquete con un certificado de prueba, lo instala y comprueba que Widget Arena vive bien dentro
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Foto($n) { $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height; [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0, 0, 0, 0, $i.Size); $i.Save("$pwd\$n.png") }
function Bien($c, $t) { if ($c) { "ok    $t" } else { "FALLO $t"; $script:mal++ } }
$script:mal = 0
$c = New-SelfSignedCertificate -Type Custom -Subject 'CN=WidgetArena-Prueba' -KeyUsage DigitalSignature -CertStoreLocation Cert:\CurrentUser\My -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')
Export-Certificate -Cert $c -FilePath prueba.cer | Out-Null; Import-Certificate -FilePath prueba.cer -CertStoreLocation Cert:\LocalMachine\TrustedPeople | Out-Null
Copy-Item WidgetArena.msix firmado.msix; & "$env:KIT\signtool.exe" sign /fd SHA256 /sha1 $c.Thumbprint firmado.msix | Select-Object -Last 2
$t = Get-Date; Add-AppxPackage firmado.msix; $p = Get-AppxPackage enderHugin.WidgetArena
Bien ($null -ne $p) "instalado en $([int]((Get-Date) - $t).TotalSeconds) s: $($p.PackageFullName)"
if (-not $p) { Get-AppxLastError; exit 1 }
$casa = "$env:USERPROFILE\WidgetArena"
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
