// Only terminals carrying the exact per-run title marker can be targeted.
const TERMINALS = new Set([
    'org.gnome.console', 'kgx', 'org.gnome.terminal', 'gnome-terminal-server',
    'org.gnome.ptyxis', 'ptyxis', 'xterm', 'uxterm', 'kitty', 'alacritty', 'konsole',
]);

export function maximizeTaggedWindow(windows, token, modern, bothFlags) {
    if (!/^Bad Apple [0-9a-f]{32}$/.test(token))
        return false;
    const matches = windows.filter(window => {
        const names = [window.get_gtk_application_id?.(), window.get_wm_class?.()];
        return window.get_title()?.includes(token) && names.some(name =>
            TERMINALS.has((name ?? '').toLowerCase().replace(/\.desktop$/, '')));
    });
    if (matches.length !== 1 || !matches[0].can_maximize())
        return false;
    const window = matches[0];
    if (window.is_fullscreen())
        window.unmake_fullscreen();
    if (modern)
        window.maximize();
    else
        window.maximize(bothFlags);
    // No focus, geometry or monitor change: Mutter maximizes on the current monitor.
    return true;
}
