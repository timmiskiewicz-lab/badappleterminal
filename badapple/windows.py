"""Maximize the calling Windows console without opening or focusing another terminal."""

import time
import uuid


def maximize_console():
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel.GetConsoleWindow.restype = wintypes.HWND
    kernel.GetConsoleTitleW.argtypes = [wintypes.LPWSTR, wintypes.DWORD]
    kernel.SetConsoleTitleW.argtypes = [wintypes.LPCWSTR]
    kernel.SetConsoleTitleW.restype = wintypes.BOOL
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    user.IsWindowVisible.restype = wintypes.BOOL
    user.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
    user.ShowWindowAsync.restype = wintypes.BOOL
    handle = kernel.GetConsoleWindow()
    if handle and user.IsWindowVisible(handle):
        return bool(user.ShowWindowAsync(handle, 3))  # SW_MAXIMIZE; decorations unchanged.

    # ConPTY's GetConsoleWindow() is invisible. Tag the current tab and find its
    # visible Windows Terminal host by that unique title, never by global focus.
    original = ctypes.create_unicode_buffer(32768)
    kernel.GetConsoleTitleW(original, len(original))
    token = "Bad Apple " + uuid.uuid4().hex
    if not kernel.SetConsoleTitleW(token):
        return False
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    matches = []

    @callback_type
    def visit(window, _):
        if not user.IsWindowVisible(window):
            return True
        title, kind = ctypes.create_unicode_buffer(32768), ctypes.create_unicode_buffer(256)
        user.GetWindowTextW(window, title, len(title))
        user.GetClassNameW(window, kind, len(kind))
        if kind.value == "CASCADIA_HOSTING_WINDOW_CLASS" and token in title.value:
            matches.append(window)
        return True

    try:
        for _ in range(20):
            matches.clear()
            user.EnumWindows(visit, 0)
            if len(matches) == 1:
                return bool(user.ShowWindowAsync(matches[0], 3))
            if len(matches) > 1:
                return False
            time.sleep(0.03)
        return False
    finally:
        kernel.SetConsoleTitleW(original.value)
