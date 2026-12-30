// lanzador.c - WidgetArena.exe del paquete de la Microsoft Store: abre el programa con el Python que va dentro y le pasa lo recibido (un archivo...).
// x86_64-w64-mingw32-gcc -municode -mwindows -Os -s lanzador.c icono.o -o WidgetArena.exe -lshlwapi
#include <windows.h>
#include <shlwapi.h>
#include <wchar.h>
int WINAPI wWinMain(HINSTANCE a, HINSTANCE b, PWSTR c, int d)
{
    static wchar_t base[32768], cmd[65536], casa[32768];
    (void)a; (void)b; (void)c;
    GetModuleFileNameW(NULL, base, 32767);
    PathRemoveFileSpecW(base);
    const wchar_t *resto = PathGetArgsW(GetCommandLineW());
    _snwprintf(cmd, 65535, L"\"%ls\\python\\pythonw.exe\" \"%ls\\app\\widget_arena.py\" %ls", base, base, resto);
    SetEnvironmentVariableW(L"PYTHONDONTWRITEBYTECODE", L"1");
    SetEnvironmentVariableW(L"WIDGET_ARENA_NO_BOOTSTRAP", L"1");
    if (!GetEnvironmentVariableW(L"USERPROFILE", casa, 32767)) casa[0] = 0;
    STARTUPINFOW si; PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof si); si.cb = sizeof si; si.dwFlags = STARTF_USESHOWWINDOW; si.wShowWindow = (WORD)d;
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, casa[0] ? casa : NULL, &si, &pi)) {
        MessageBoxW(NULL, L"No se pudo abrir Widget Arena. Prueba a repararlo en Ajustes > Aplicaciones.", L"Widget Arena", MB_ICONERROR);
        return 1;
    }
    AllowSetForegroundWindow(pi.dwProcessId);
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    return 0;
}
