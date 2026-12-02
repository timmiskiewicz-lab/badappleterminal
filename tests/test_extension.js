import {maximizeTaggedWindow} from '../badapple/gnome_extension/window.js';

function assert(condition, message) {
    if (!condition)
        throw new Error(message);
}
const token = 'Bad Apple ' + 'a'.repeat(32);
const calls = [];
const window = {
    get_title: () => token,
    get_gtk_application_id: () => 'org.gnome.Console',
    get_wm_class: () => 'org.gnome.Console',
    can_maximize: () => true,
    is_fullscreen: () => false,
    maximize: (...args) => calls.push(['maximize', ...args]),
    unmake_fullscreen: () => calls.push(['unfullscreen']),
};
assert(maximizeTaggedWindow([window], token, true, 3), 'current GNOME terminal should match');
assert(JSON.stringify(calls) === '[["maximize"]]', 'GNOME 49+ uses no maximize flags');
calls.length = 0;
assert(maximizeTaggedWindow([window], token, false, 3), 'older GNOME terminal should match');
assert(JSON.stringify(calls) === '[["maximize",3]]', 'older GNOME uses BOTH flags');
calls.length = 0;
assert(!maximizeTaggedWindow([window], 'Bad Apple wrong', true, 3), 'invalid token accepted');
assert(!maximizeTaggedWindow([window], 'Bad Apple ' + 'b'.repeat(32), true, 3), 'unrelated title accepted');
assert(!maximizeTaggedWindow([window, window], token, true, 3), 'ambiguous title accepted');
const browser = {...window, get_gtk_application_id: () => 'org.mozilla.firefox', get_wm_class: () => 'firefox'};
assert(!maximizeTaggedWindow([browser], token, true, 3), 'non-terminal app accepted');
assert(calls.length === 0, 'unrelated window was changed');
assert(maximizeTaggedWindow([{...window, is_fullscreen: () => true}], token, true, 3), 'fullscreen terminal should leave fullscreen');
assert(JSON.stringify(calls) === '[["unfullscreen"],["maximize"]]', 'decorations should be restored before maximizing');
console.log('GNOME window selection and maximization: OK');
