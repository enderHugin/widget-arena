/* instalador.c - "Instalar el arbol.exe": abre el instalador de siempre (la ventana con el dibujo y la barra) sin consola.
   Lleva dentro, como recurso, el guion de PowerShell del .cmd publicado; lo deja en una carpeta temporal propia, lo ejecuta, espera y lo borra. */
#include <windows.h>
#include <wchar.h>

static int fallo(const wchar_t *t) { MessageBoxW(NULL, t, L"Valivan", MB_OK | MB_ICONERROR); return 1; }

int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, PWSTR args, int show)
{
    (void)p; (void)show;
    HRSRC r = FindResourceW(h, MAKEINTRESOURCEW(1), RT_RCDATA);
    HGLOBAL g = r ? LoadResource(h, r) : NULL;
    if (!g) return fallo(L"El instalador est\u00e1 incompleto. Desc\u00e1rgalo otra vez.");
    wchar_t tmp[MAX_PATH], dir[MAX_PATH + 64], ps1[MAX_PATH + 96], ps[MAX_PATH + 64], sys[MAX_PATH], pf[MAX_PATH], mod[3 * MAX_PATH], *cmd;
    if (!GetTempPathW(MAX_PATH, tmp)) return fallo(L"No se encuentra la carpeta temporal.");
    swprintf(dir, MAX_PATH + 64, L"%lsvalivan-%lu-%lu", tmp, GetCurrentProcessId(), GetTickCount());
    if (!CreateDirectoryW(dir, NULL)) return fallo(L"No se puede escribir en la carpeta temporal.");
    swprintf(ps1, MAX_PATH + 96, L"%ls\\instalar.ps1", dir);
    HANDLE f = CreateFileW(ps1, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    DWORD n = SizeofResource(h, r), w = 0;
    BOOL bien = f != INVALID_HANDLE_VALUE && WriteFile(f, LockResource(g), n, &w, NULL) && w == n;
    if (f != INVALID_HANDLE_VALUE) CloseHandle(f);
    if (!bien) { DeleteFileW(ps1); RemoveDirectoryW(dir); return fallo(L"No se puede escribir en la carpeta temporal."); }
    wchar_t yo[MAX_PATH + 1] = L"";
    if (GetModuleFileNameW(NULL, yo, MAX_PATH)) SetEnvironmentVariableW(L"PYI_EXE", yo);          /* la ventana usa el icono de este .exe */
    GetSystemDirectoryW(sys, MAX_PATH);
    swprintf(ps, MAX_PATH + 64, L"%ls\\WindowsPowerShell\\v1.0\\powershell.exe", sys);
    if (GetEnvironmentVariableW(L"ProgramFiles", pf, MAX_PATH)) {          /* los modulos de Windows PowerShell 5.1, como en el .cmd */
        swprintf(mod, 3 * MAX_PATH, L"%ls\\WindowsPowerShell\\Modules;%ls\\WindowsPowerShell\\v1.0\\Modules", pf, sys);
        SetEnvironmentVariableW(L"PSModulePath", mod);
    }
    size_t l = wcslen(ps) + wcslen(ps1) + wcslen(args) + 96;
    cmd = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, l * sizeof(wchar_t));
    swprintf(cmd, l, L"\"%ls\" -NoProfile -ExecutionPolicy Bypass -File \"%ls\" %ls", ps, ps1, args);
    STARTUPINFOW si; PROCESS_INFORMATION pi; DWORD rc = 1;
    ZeroMemory(&si, sizeof si); si.cb = sizeof si;
    AllowSetForegroundWindow(ASFW_ANY);
    if (CreateProcessW(ps, cmd, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) {
        WaitForSingleObject(pi.hProcess, INFINITE);
        GetExitCodeProcess(pi.hProcess, &rc);
        CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    } else fallo(L"No se puede abrir PowerShell, que hace falta para instalar.");
    DeleteFileW(ps1); RemoveDirectoryW(dir);
    return (int)rc;
}
