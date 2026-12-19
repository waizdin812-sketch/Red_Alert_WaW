#define UNICODE
#define _UNICODE
#define _WIN32_WINNT 0x0601
#include <windows.h>
#include <shellapi.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <wchar.h>
#include <stdarg.h>
#include <time.h>

static FILE *log_file;
static wchar_t output_dir[MAX_PATH];

static void log_line(const wchar_t *format, ...) {
    SYSTEMTIME now;
    GetLocalTime(&now);
    fwprintf(log_file, L"%04u-%02u-%02u %02u:%02u:%02u.%03u ",
             now.wYear, now.wMonth, now.wDay, now.wHour, now.wMinute,
             now.wSecond, now.wMilliseconds);
    va_list args;
    va_start(args, format);
    vfwprintf(log_file, format, args);
    va_end(args);
    fputws(L"\r\n", log_file);
    fflush(log_file);
}

static void append_integrity(HANDLE process, const wchar_t *label) {
    HANDLE token = NULL;
    if (!OpenProcessToken(process, TOKEN_QUERY, &token)) {
        log_line(L"integrity label=%ls result=unavailable error=%lu", label, GetLastError());
        return;
    }
    BYTE buffer[SECURITY_MAX_SID_SIZE + sizeof(TOKEN_MANDATORY_LABEL)];
    DWORD size = 0;
    if (GetTokenInformation(token, TokenIntegrityLevel, buffer, sizeof(buffer), &size)) {
        PTOKEN_MANDATORY_LABEL integrity = (PTOKEN_MANDATORY_LABEL)buffer;
        DWORD count = *GetSidSubAuthorityCount(integrity->Label.Sid);
        DWORD rid = count ? *GetSidSubAuthority(integrity->Label.Sid, count - 1) : 0;
        TOKEN_ELEVATION elevation = {0};
        DWORD elevation_size = sizeof(elevation);
        GetTokenInformation(token, TokenElevation, &elevation, sizeof(elevation), &elevation_size);
        log_line(L"integrity label=%ls rid=0x%lx elevated=%u", label, rid, elevation.TokenIsElevated);
    } else {
        log_line(L"integrity label=%ls result=unavailable error=%lu", label, GetLastError());
    }
    CloseHandle(token);
}

typedef struct GamePidList {
    const DWORD *pids;
    DWORD count;
} GamePidList;

static BOOL is_game_pid(DWORD pid, const DWORD *pids, DWORD count);

static BOOL CALLBACK record_window(HWND window, LPARAM context) {
    DWORD pid = 0;
    GetWindowThreadProcessId(window, &pid);
    GamePidList *games = (GamePidList *)context;
    if (!is_game_pid(pid, games->pids, games->count)) return TRUE;
    HANDLE process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
    wchar_t image[MAX_PATH] = L"?", title[256] = L"", klass[128] = L"";
    DWORD length = MAX_PATH;
    if (process) QueryFullProcessImageNameW(process, 0, image, &length);
    GetWindowTextW(window, title, 256);
    GetClassNameW(window, klass, 128);
    RECT rect = {0};
    GetWindowRect(window, &rect);
    LONG_PTR style = GetWindowLongPtrW(window, GWL_STYLE);
    LONG_PTR exstyle = GetWindowLongPtrW(window, GWL_EXSTYLE);
    log_line(L"window hwnd=0x%p pid=%lu image=%ls visible=%d iconic=%d rect=%ld,%ld,%ld,%ld style=0x%llx exstyle=0x%llx class=%ls title=%ls",
             window, pid, image, IsWindowVisible(window), IsIconic(window),
             rect.left, rect.top, rect.right, rect.bottom,
             (unsigned long long)style, (unsigned long long)exstyle, klass, title);
    if (process) CloseHandle(process);
    return TRUE;
}

static DWORD find_game_processes(DWORD *pids, DWORD capacity) {
    HANDLE snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snapshot == INVALID_HANDLE_VALUE) return 0;
    PROCESSENTRY32W entry = { sizeof(entry) };
    DWORD count = 0;
    if (Process32FirstW(snapshot, &entry)) {
        do {
            if (_wcsicmp(entry.szExeFile, L"gamemd.exe") == 0 && count < capacity)
                pids[count++] = entry.th32ProcessID;
        } while (Process32NextW(snapshot, &entry));
    }
    CloseHandle(snapshot);
    return count;
}

static BOOL is_game_pid(DWORD pid, const DWORD *pids, DWORD count) {
    for (DWORD i = 0; i < count; ++i)
        if (pids[i] == pid) return TRUE;
    return FALSE;
}

static void record_display(void) {
    DEVMODEW mode = {0};
    mode.dmSize = sizeof(mode);
    if (EnumDisplaySettingsW(NULL, ENUM_CURRENT_SETTINGS, &mode)) {
        log_line(L"display device=%ls width=%lu height=%lu frequency=%lu bits=%lu orientation=%lu",
                 mode.dmDeviceName, mode.dmPelsWidth, mode.dmPelsHeight,
                 mode.dmDisplayFrequency, mode.dmBitsPerPel, mode.dmDisplayOrientation);
    } else {
        log_line(L"display unavailable error=%lu", GetLastError());
    }
    DISPLAY_DEVICEW device = {0};
    device.cb = sizeof(device);
    for (DWORD index = 0; EnumDisplayDevicesW(NULL, index, &device, 0); ++index) {
        log_line(L"adapter name=%ls description=%ls id=%ls key=%ls flags=0x%lx",
                 device.DeviceName, device.DeviceString, device.DeviceID,
                 device.DeviceKey, device.StateFlags);
        DISPLAY_DEVICEW monitor = {0};
        monitor.cb = sizeof(monitor);
        for (DWORD monitor_index = 0;
             EnumDisplayDevicesW(device.DeviceName, monitor_index, &monitor, EDD_GET_DEVICE_INTERFACE_NAME);
             ++monitor_index) {
            log_line(L"monitor name=%ls description=%ls id=%ls flags=0x%lx",
                     monitor.DeviceName, monitor.DeviceString, monitor.DeviceID,
                     monitor.StateFlags);
            ZeroMemory(&monitor, sizeof(monitor));
            monitor.cb = sizeof(monitor);
        }
        ZeroMemory(&device, sizeof(device));
        device.cb = sizeof(device);
    }
}

static void record_ddraw_settings(void) {
    const wchar_t *keys[] = {L"fullscreen", L"windowed", L"renderer", L"nonexclusive",
                             L"noactivateapp", L"width", L"height", L"hook", L"vsync"};
    for (DWORD i = 0; i < sizeof(keys) / sizeof(keys[0]); ++i) {
        wchar_t value[256] = L"<missing>";
        GetPrivateProfileStringW(L"ddraw", keys[i], L"<missing>", value,
                                 sizeof(value) / sizeof(value[0]), L"ddraw.ini");
        log_line(L"ddraw_setting %ls=%ls", keys[i], value);
    }
}

static void copy_if_present(const wchar_t *name) {
    wchar_t source[MAX_PATH], destination[MAX_PATH];
    wsprintfW(source, L"%ls\\%ls", output_dir, name);
    wsprintfW(destination, L"%ls\\%ls", output_dir, name);
    if (_wcsicmp(name, L"diagnostic.log") == 0) return;
    wchar_t root[MAX_PATH];
    GetCurrentDirectoryW(MAX_PATH, root);
    wsprintfW(source, L"%ls\\%ls", root, name);
    if (CopyFileW(source, destination, FALSE))
        log_line(L"artifact copied=%ls", name);
    else
        log_line(L"artifact missing=%ls error=%lu", name, GetLastError());
}

static BOOL save_resource(int id, const wchar_t *name) {
    HRSRC resource = FindResourceW(NULL, MAKEINTRESOURCEW(id), RT_RCDATA);
    if (!resource) return FALSE;
    DWORD size = SizeofResource(NULL, resource), written = 0;
    const void *data = LockResource(LoadResource(NULL, resource));
    HANDLE file = CreateFileW(name, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (!data || file == INVALID_HANDLE_VALUE) return FALSE;
    BOOL ok = WriteFile(file, data, size, &written, NULL) && written == size;
    CloseHandle(file);
    return ok;
}

static void monitor_until_exit(HANDLE syringe) {
    DWORD last_foreground_pid = 0, last_game_count = 0;
    HWND last_foreground = NULL;
    DWORD last_width = 0, last_height = 0, last_frequency = 0;
    ULONGLONG last_heartbeat = 0;
    ULONGLONG deadline = GetTickCount64() + 20ULL * 60ULL * 1000ULL;
    for (;;) {
        DWORD pids[16] = {0};
        DWORD game_count = find_game_processes(pids, 16);
        HWND foreground = GetForegroundWindow();
        DWORD foreground_pid = 0;
        GetWindowThreadProcessId(foreground, &foreground_pid);
        wchar_t foreground_image[MAX_PATH] = L"?", title[256] = L"", klass[128] = L"";
        HANDLE foreground_process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, foreground_pid);
        DWORD image_len = MAX_PATH;
        if (foreground_process) QueryFullProcessImageNameW(foreground_process, 0, foreground_image, &image_len);
        GetWindowTextW(foreground, title, 256);
        GetClassNameW(foreground, klass, 128);
        if (foreground != last_foreground || foreground_pid != last_foreground_pid) {
            log_line(L"foreground hwnd=0x%p pid=%lu image=%ls class=%ls game_title=%ls game_foreground=%d",
                     foreground, foreground_pid, foreground_image, klass,
                     is_game_pid(foreground_pid, pids, game_count) ? title : L"<external window>",
                     is_game_pid(foreground_pid, pids, game_count));
            GamePidList games = {pids, game_count};
            EnumWindows(record_window, (LPARAM)&games);
            last_foreground = foreground;
            last_foreground_pid = foreground_pid;
        }
        if (foreground_process) CloseHandle(foreground_process);
        if (game_count != last_game_count) {
            log_line(L"game_processes count=%lu pids=%lu,%lu,%lu,%lu", game_count,
                     pids[0], pids[1], pids[2], pids[3]);
            last_game_count = game_count;
            GamePidList games = {pids, game_count};
            EnumWindows(record_window, (LPARAM)&games);
            for (DWORD i = 0; i < game_count; ++i) {
                HANDLE game = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pids[i]);
                if (game) { append_integrity(game, L"gamemd"); CloseHandle(game); }
            }
        }
        DEVMODEW mode = {0};
        mode.dmSize = sizeof(mode);
        if (EnumDisplaySettingsW(NULL, ENUM_CURRENT_SETTINGS, &mode) &&
            (mode.dmPelsWidth != last_width || mode.dmPelsHeight != last_height ||
             mode.dmDisplayFrequency != last_frequency)) {
            log_line(L"display_change width=%lu height=%lu frequency=%lu bits=%lu",
                     mode.dmPelsWidth, mode.dmPelsHeight, mode.dmDisplayFrequency,
                     mode.dmBitsPerPel);
            last_width = mode.dmPelsWidth;
            last_height = mode.dmPelsHeight;
            last_frequency = mode.dmDisplayFrequency;
        }
        if (GetTickCount64() - last_heartbeat >= 1000) {
            log_line(L"heartbeat foreground_pid=%lu game_count=%lu syringe_running=%d",
                     foreground_pid, game_count,
                     WaitForSingleObject(syringe, 0) == WAIT_TIMEOUT);
            GamePidList games = {pids, game_count};
            EnumWindows(record_window, (LPARAM)&games);
            last_heartbeat = GetTickCount64();
        }
        if (WaitForSingleObject(syringe, 0) != WAIT_TIMEOUT && game_count == 0) break;
        if (GetTickCount64() >= deadline) {
            log_line(L"monitor_timeout minutes=20; close the game and launcher to finish collection");
            while (game_count) {
                Sleep(1000);
                game_count = find_game_processes(pids, 16);
            }
            break;
        }
        Sleep(100);
    }
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR command, int show) {
    (void)instance; (void)previous; (void)command; (void)show;
    wchar_t root[MAX_PATH], path[MAX_PATH];
    DWORD length = GetModuleFileNameW(NULL, root, MAX_PATH);
    if (!length || length >= MAX_PATH) return 1;
    wchar_t *slash = wcsrchr(root, L'\\');
    if (!slash) return 1;
    *slash = 0;
    if (!SetCurrentDirectoryW(root)) return 1;
    HANDLE mutex = CreateMutexW(NULL, TRUE, L"WAWFixedSpawnDisplayDiagnostic");
    if (!mutex || GetLastError() == ERROR_ALREADY_EXISTS) {
        if (mutex) CloseHandle(mutex);
        MessageBoxW(NULL, L"诊断启动器已经运行。", L"显示模式诊断", MB_OK | MB_ICONINFORMATION);
        return 1;
    }

    SYSTEMTIME now;
    GetLocalTime(&now);
    wsprintfW(output_dir, L"%ls\\DisplayModeDiagnostic_%04u%02u%02u_%02u%02u%02u",
              root, now.wYear, now.wMonth, now.wDay, now.wHour, now.wMinute, now.wSecond);
    if (!CreateDirectoryW(output_dir, NULL)) return 1;
    wsprintfW(path, L"%ls\\diagnostic.log", output_dir);
    log_file = _wfopen(path, L"wt, ccs=UTF-16LE");
    if (!log_file) return 1;
    log_line(L"diagnostic_start root=%ls", root);
    log_line(L"os_version=%lu.%lu build=%lu", GetVersion() & 0xff, (GetVersion() >> 8) & 0xff,
             (GetVersion() >> 16) & 0xffff);
    HANDLE self = GetCurrentProcess();
    append_integrity(self, L"launcher");
    record_display();
    record_ddraw_settings();
    copy_if_present(L"ddraw.ini");
    if (GetFileAttributesW(L"Syringe.exe") == INVALID_FILE_ATTRIBUTES ||
        GetFileAttributesW(L"gamemd.exe") == INVALID_FILE_ATTRIBUTES ||
        GetFileAttributesW(L"CnCNet-Spawner-NP2.dll") == INVALID_FILE_ATTRIBUTES) {
        log_line(L"preflight_failed missing_required_game_file=1");
        fclose(log_file);
        MessageBoxW(NULL, L"请将诊断启动器放在包含 Syringe、gamemd 和 Spawner 的游戏目录。",
                    L"显示模式诊断", MB_OK | MB_ICONERROR);
        return 1;
    }
    DWORD existing[16] = {0};
    if (find_game_processes(existing, 16)) {
        log_line(L"preflight_failed gamemd_already_running=1");
        fclose(log_file);
        MessageBoxW(NULL, L"请先关闭已经运行的游戏，再启动诊断对局。",
                    L"显示模式诊断", MB_OK | MB_ICONWARNING);
        return 1;
    }
    if (!save_resource(101, L"spawn.ini") || !save_resource(102, L"spawnmap.ini")) {
        log_line(L"configuration_error unable to extract embedded spawn files");
        fclose(log_file);
        MessageBoxW(NULL, L"无法写入固定测试局配置。", L"显示模式诊断", MB_OK | MB_ICONERROR);
        return 1;
    }
    log_line(L"spawn_files_written=1");

    STARTUPINFOW startup = { sizeof(startup) };
    PROCESS_INFORMATION process = {0};
    wchar_t executable[MAX_PATH] = L"Syringe.exe";
    wchar_t line[2048] = L"\"Syringe.exe\" \"gamemd.exe\" -SPAWN -LOG";
    log_line(L"launch_executable=%ls launch_arguments=%ls cwd=%ls", executable, line, root);
    append_integrity(self, L"launcher_before_create_process");
    if (!CreateProcessW(executable, line, NULL, NULL, TRUE, CREATE_NEW_PROCESS_GROUP,
                        NULL, root, &startup, &process)) {
        log_line(L"create_process_failed error=%lu", GetLastError());
        fclose(log_file);
        MessageBoxW(NULL, L"无法启动 Syringe。诊断日志已保存在输出目录。", L"显示模式诊断", MB_OK | MB_ICONERROR);
        return 1;
    }
    CloseHandle(process.hThread);
    log_line(L"syringe_shell_pid=%lu", process.dwProcessId);
    HANDLE syringe_process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, process.dwProcessId);
    if (syringe_process) { append_integrity(syringe_process, L"syringe"); CloseHandle(syringe_process); }
    monitor_until_exit(process.hProcess);
    DWORD exit_code = 0;
    GetExitCodeProcess(process.hProcess, &exit_code);
    log_line(L"syringe_shell_exit_code=%lu", exit_code);
    CloseHandle(process.hProcess);
    copy_if_present(L"ddraw.ini");
    copy_if_present(L"RA2MD.INI");
    copy_if_present(L"spawn.ini");
    copy_if_present(L"spawnmap.ini");
    copy_if_present(L"syringe.log");
    copy_if_present(L"DEBUG.txt");
    copy_if_present(L"except.txt");
    copy_if_present(L"ddraw.log");
    log_line(L"diagnostic_complete directory=%ls", output_dir);
    fclose(log_file);
    ShellExecuteW(NULL, L"open", output_dir, NULL, NULL, SW_SHOWNORMAL);
    MessageBoxW(NULL, L"诊断完成。请将打开的 DisplayModeDiagnostic 文件夹压缩后发回。",
                L"显示模式诊断", MB_OK | MB_ICONINFORMATION);
    ReleaseMutex(mutex);
    CloseHandle(mutex);
    return 0;
}
