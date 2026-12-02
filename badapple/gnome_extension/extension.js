import Gio from 'gi://Gio';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Config from 'resource:///org/gnome/shell/misc/config.js';
import {maximizeTaggedWindow} from './window.js';

const INTERFACE = `<node>
  <interface name="org.gnome.Shell.Extensions.BadAppleTerminal">
    <method name="Maximize">
      <arg type="s" name="token" direction="in"/>
      <arg type="b" name="matched" direction="out"/>
    </method>
  </interface>
</node>`;

export default class BadAppleMaximize extends Extension {
    enable() {
        this._dbus = Gio.DBusExportedObject.wrapJSObject(INTERFACE, this);
        this._dbus.export(Gio.DBus.session, '/org/gnome/Shell/Extensions/BadAppleTerminal');
    }

    Maximize(token) {
        return maximizeTaggedWindow(
            global.get_window_actors().map(actor => actor.meta_window), token,
            Number.parseInt(Config.PACKAGE_VERSION, 10) >= 49, 3);
    }

    disable() {
        this._dbus?.unexport();
        this._dbus = null;
    }
}
