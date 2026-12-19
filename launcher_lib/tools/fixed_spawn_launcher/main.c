#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>

static int fail(const wchar_t *message) {
    wchar_t text[1024];
    wsprintfW(text, L"%s (Windows error %lu)", message, GetLastError());
    MessageBoxW(NULL, text, L"Fixed Spawn Launcher", MB_OK | MB_ICONERROR);
    return 1;
}

static BOOL save_resource(int id, const wchar_t *name) {
    HRSRC resource = FindResourceW(NULL, MAKEINTRESOURCEW(id), RT_RCDATA);
    if (!resource) return FALSE;
    DWORD size = SizeofResource(NULL, resource), written = 0;
    const void *data = LockResource(LoadResource(NULL, resource));
    if (!data) return FALSE;
    HANDLE file = CreateFileW(name, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return FALSE;
    BOOL ok = WriteFile(file, data, size, &written, NULL) && written == size;
    DWORD error = GetLastError();
    CloseHandle(file);
    SetLastError(error);
    return ok;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR command, int show) {
    wchar_t directory[32768];
    DWORD length = GetModuleFileNameW(NULL, directory, 32768);
    if (!length || length >= 32768) return fail(L"Cannot locate launcher directory");
    wchar_t *slash = wcsrchr(directory, 92);
    if (!slash) return fail(L"Invalid launcher directory");
    *slash = 0;
    if (!SetCurrentDirectoryW(directory)) return fail(L"Cannot use launcher directory");
    BOOL extract_only = wcscmp(command, L"--extract-only") == 0;
    if (!extract_only && (GetFileAttributesW(L"Syringe.exe") == INVALID_FILE_ATTRIBUTES ||
                         GetFileAttributesW(L"gamemd.exe") == INVALID_FILE_ATTRIBUTES))
        return fail(L"Place this EXE beside Syringe.exe and gamemd.exe");
    HANDLE mutex = CreateMutexW(NULL, TRUE, L"WAWFixedSpawnLauncher");
    if (!mutex) return fail(L"Cannot create launch lock");
    if (GetLastError() == ERROR_ALREADY_EXISTS) { MessageBoxW(NULL, L"Previous launch is still running.", L"Fixed Spawn Launcher", MB_OK); CloseHandle(mutex); return 0; }
    int result = 0;
    if (!save_resource(101, L"spawn.ini") || !save_resource(102, L"spawnmap.ini")) {
        result = fail(L"Cannot write fixed spawn configuration");
    } else if (!extract_only) {
        STARTUPINFOW startup = {sizeof(startup)};
        PROCESS_INFORMATION process = {0};
        wchar_t shell[32768];
        if (!GetEnvironmentVariableW(L"ComSpec", shell, 32768))
            return fail(L"Cannot locate cmd.exe");
        wchar_t line[32768];
        wsprintfW(line, L"%c%s%c /d /s /c %cSyringe.exe %cgamemd.exe%c -SPAWN%c",
                  34, shell, 34, 34, 34, 34, 34);
        if (!CreateProcessW(shell, line, NULL, NULL, TRUE, 0,
                            NULL, directory, &startup, &process)) {
            result = fail(L"Cannot start Syringe.exe");
        } else {
            CloseHandle(process.hThread);
            WaitForSingleObject(process.hProcess, INFINITE);
            DWORD code = 0; GetExitCodeProcess(process.hProcess, &code); if (code) { SetLastError(code); result = fail(L"Syringe exited with an error"); }
            CloseHandle(process.hProcess);
        }
    }
    ReleaseMutex(mutex);
    CloseHandle(mutex);
    return result;
}
