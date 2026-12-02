// Optional real compositor test: run with gnome-shell-test-tool --headless --extension ZIP.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import * as Scripting from 'resource:///org/gnome/shell/ui/scripting.js';

export const METRICS = {};

export async function run() {
    const token = 'Bad Apple ' + 'c'.repeat(32);
    const terminal = Gio.Subprocess.new(['kgx', '--title', token, '--', 'sleep', '20'], Gio.SubprocessFlags.NONE);
    try {
        let window;
        for (let attempt = 0; attempt < 30; attempt++) {
            window = global.get_window_actors().map(actor => actor.meta_window)
                .find(candidate => candidate.get_title()?.includes(token));
            if (window)
                break;
            await Scripting.sleep(100);
        }
        if (!window)
            throw new Error('Test terminal did not appear');
        const monitor = window.get_monitor();
        const result = await new Promise((resolve, reject) => {
            Gio.DBus.session.call('org.gnome.Shell', '/org/gnome/Shell/Extensions/BadAppleTerminal',
                'org.gnome.Shell.Extensions.BadAppleTerminal', 'Maximize', new GLib.Variant('(s)', [token]),
                new GLib.VariantType('(b)'), Gio.DBusCallFlags.NONE, 3000, null,
                (connection, reply) => {
                    try {
                        resolve(connection.call_finish(reply).deep_unpack()[0]);
                    } catch (error) {
                        reject(error);
                    }
                });
        });
        await Scripting.sleep(300);
        if (!result || !window.is_maximized() || window.is_fullscreen() || window.get_monitor() !== monitor)
            throw new Error('Terminal did not maximize with decorations on its original monitor');
        console.log('PASS: actual GNOME terminal maximized on the same monitor through D-Bus');
    } finally {
        terminal.force_exit();
    }
}
