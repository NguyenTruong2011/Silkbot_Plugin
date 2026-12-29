# Name: TrUniqueNotifier
# Description: Notifies you when configured unique monsters appear.
# Author: Silkbot
# Version: 1.2
#
# Silkbot edition of the phBot plugin 'FUniqueNotifier' (FUniqueNotifier.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the settings save themselves 1 s after the last change, one file per character (no Save button).
# 1.2 (S69, 2026-12-26): the page laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrUniqueNotifier'

from phBot import *
import phBotChat
import QtBind
import json
import os
import re
import time


pName = 'FUniqueNotifier'
pVersion = '1.2'

EVENT_UNIQUE_SPAWN = 0
MESSAGE_INTERVAL = 1.0

recipients = []
message_queue = []
last_message_time = 0.0


# -----------------------------------------------------------------------------
# GUI
# -----------------------------------------------------------------------------
gui = QtBind.init(__name__, 'FUniqueNotifier')

QtBind.createLabel(gui, '%s v%s' % (__silkbot_name__, pVersion), 10, 10)
QtBind.createLabel(gui, 'Tells your party or guild when a unique appears.', 165, 10)
QtBind.createLineEdit(gui, '', 10, 35, 750, 1)

QtBind.createLabel(gui, 'Players to tell (a comma between two names):', 10, 45)
recipient_input = QtBind.createLineEdit(gui, '', 10, 68, 300, 22)
add_recipient_button = QtBind.createButton(gui, 'add_recipients', 'Add', 320, 67)
remove_recipient_button = QtBind.createButton(gui, 'remove_recipient', 'Remove selected', 405, 67)
clear_recipients_button = QtBind.createButton(gui, 'clear_recipients', 'Clear list', 530, 67)

recipient_list = QtBind.createList(gui, 10, 100, 750, 130)
recipient_count_label = QtBind.createLabel(gui, 'Total recipients: 0000', 10, 238)
QtBind.setText(gui, recipient_count_label, 'Total recipients: 0')

QtBind.createLabel(gui, 'Also tell:', 10, 272)
notify_party_checkbox = QtBind.createCheckBox(gui, '', 'Send to party', 80, 270)
notify_guild_checkbox = QtBind.createCheckBox(gui, '', 'Send to guild', 200, 270)

QtBind.createLabel(gui, 'One message is sent per second.', 10, 300)
status_label = QtBind.createLabel(gui, '<table width="740"><tr><td>Ready</td></tr></table>', 10, 325)
QtBind.setText(gui, status_label, u'Ready')


def set_status(text):
    QtBind.setText(gui, status_label, text)


def refresh_recipient_list():
    QtBind.clear(gui, recipient_list)
    for index, name in enumerate(recipients):
        QtBind.append(gui, recipient_list, '%02d. %s' % (index + 1, name))
    QtBind.setText(gui, recipient_count_label, 'Total recipients: %d' % len(recipients))


def normalize_names(text):
    names = []
    for value in re.split(r'[,;\r\n]+', text):
        name = value.strip()
        if name:
            names.append(name)
    return names


def add_recipients():
    entered_names = normalize_names(QtBind.text(gui, recipient_input))
    if not entered_names:
        set_status(u'Enter at least one player name')
        return

    existing = set(name.lower() for name in recipients)
    added = 0
    for name in entered_names:
        if name.lower() not in existing:
            recipients.append(name)
            existing.add(name.lower())
            added += 1

    QtBind.clear(gui, recipient_input)
    refresh_recipient_list()
    if added:
        set_status(u'Added %d recipient(s)' % added)
    else:
        set_status(u'These players are already listed')


def remove_recipient():
    index = QtBind.currentIndex(gui, recipient_list)
    if index < 0 or index >= len(recipients):
        set_status(u'Select a recipient to remove')
        return

    removed = recipients.pop(index)
    refresh_recipient_list()
    set_status(u'Removed %s' % removed)


def clear_recipients():
    del recipients[:]
    refresh_recipient_list()
    set_status(u'Recipient list cleared')


def get_character():
    data = get_character_data()
    if data and data.get('name'):
        return data
    return None


def read_settings():
    return {
        'recipients': list(recipients),
        'notify_party': QtBind.isChecked(gui, notify_party_checkbox),
        'notify_guild': QtBind.isChecked(gui, notify_guild_checkbox)
    }


def load_default_settings():
    del recipients[:]
    del message_queue[:]
    QtBind.setChecked(gui, notify_party_checkbox, False)
    QtBind.setChecked(gui, notify_guild_checkbox, False)
    QtBind.clear(gui, recipient_input)
    refresh_recipient_list()


def show_settings(data):
    load_default_settings()
    existing = set()
    for value in data.get('recipients') or []:
        name = str(value).strip()
        if name and name.lower() not in existing:
            recipients.append(name)
            existing.add(name.lower())
    QtBind.setChecked(gui, notify_party_checkbox, bool(data.get('notify_party', False)))
    QtBind.setChecked(gui, notify_guild_checkbox, bool(data.get('notify_guild', False)))
    refresh_recipient_list()
    set_status(u'Settings loaded' if data else u'New character settings')


def joined_game():
    autosave.enter()


def disconnected():
    del message_queue[:]
    set_status(u'Waiting for connection')


def queue_notification(channel, target, text):
    message_queue.append((channel, target, text))


def handle_event(t, data):
    if t != EVENT_UNIQUE_SPAWN:
        return

    unique_name = str(data).strip()
    if not unique_name:
        return

    party_message = 'Unique [ %s ] is HERE' % unique_name
    private_message = 'Unique [ %s ] is next to me' % unique_name

    if QtBind.isChecked(gui, notify_party_checkbox):
        queue_notification('party', None, party_message)
    if QtBind.isChecked(gui, notify_guild_checkbox):
        queue_notification('guild', None, party_message)
    for recipient in list(recipients):
        queue_notification('private', recipient, private_message)

    queued = int(QtBind.isChecked(gui, notify_party_checkbox))
    queued += int(QtBind.isChecked(gui, notify_guild_checkbox))
    queued += len(recipients)
    if queued:
        set_status(u'%d message(s) queued for %s' % (queued, unique_name))
        log('[%s] %d notification(s) queued for %s.' % (pName, queued, unique_name))
    else:
        set_status(u'%s found; no notification targets' % unique_name)


def event_loop():
    global last_message_time

    autosave.tick()

    if not message_queue:
        return

    now = time.time()
    if now - last_message_time < MESSAGE_INTERVAL:
        return

    channel, target, text = message_queue.pop(0)
    try:
        if channel == 'party':
            phBotChat.Party(text)
        elif channel == 'guild':
            phBotChat.Guild(text)
        elif channel == 'private' and target:
            phBotChat.Private(target, text)
        last_message_time = now
        if message_queue:
            set_status(u'%d message(s) remaining' % len(message_queue))
        else:
            set_status(u'All notifications sent')
    except Exception as error:
        last_message_time = now
        log('[%s] Chat send error: %s' % (pName, error))
        set_status(u'A notification could not be sent')


log('[%s] Loaded - ⚜ Made By Silkbot' % pName)

# ---- Silkbot autosave v2: begin (the same block in every plugin that saves by itself; source: scripts/plugin-autosave.py) ----
# S69 (2026-12-26, user): a plugin saves its settings by itself 1 s after the last change, only when something is
# different, into its own folder in User\PyPlugins: <server>_<character>.json, or settings.json when every character
# shares them. A file that another Silkbot has changed is read again.
import json as _as_json
import os as _as_os
import re as _as_re
import time as _as_time


class SilkbotAutosave:
    """read() -> dict of what the page shows; show(dict) puts it on the page, {} = the plugin's defaults;
    old = settings of an older version, used while there is no file: a path, or old(server, name) -> path or dict;
    shared = one file for every character; still() is called while the page has not changed for 1 s.
    The plugin calls tick() in event_loop and, when its settings belong to a character, enter() in joined_game."""

    DELAY = 1.0

    def __init__(self, folder, read, show, old=None, still=None, shared=False):
        self.folder = _as_os.path.join(get_config_dir(), folder)
        self.read, self.show, self.old, self.still, self.shared = read, show, old, still, shared
        self.file = None  # the settings file; None = the settings are not on the page yet, nothing is saved
        self.load_at = _as_time.time() + 1.0
        self.saved = None  # the settings as they are in the file
        self.text = self.seen = ''
        self.stamp = None
        self.changed_at = 0.0
        self.busy = False
        self.error = ''

    def enter(self):
        """A character enters the game: the last change still goes to the character before, then the page is loaded."""
        try:
            if self.file is not None:
                self._write(self._page())
        except Exception as ex:
            self._report(ex)
        self.file = None
        self.load_at = _as_time.time() + 4.0

    def tick(self):
        if self.busy:
            return
        self.busy = True
        try:
            self._look(_as_time.time())
        except Exception as ex:  # never stops the plugin's own work
            self._report(ex)
        finally:
            self.busy = False

    def _page(self):
        return _as_json.dumps(self.read(), sort_keys=True)

    def _look(self, now):
        if self.file is None:
            if now >= self.load_at:
                self.load_at = now + 1.0
                self._load(now)
            return
        page = self._page()
        if page != self.seen:
            self.seen, self.changed_at = page, now
        elif now - self.changed_at >= self.DELAY:
            if page == self.text and self._stamp(self.file) != self.stamp:
                self._load(now)
            else:
                self._write(page)
            if self.still:
                self.still()

    def _load(self, now):
        server = name = ''
        file = self.file or _as_os.path.join(self.folder, 'settings.json')
        if not self.shared and self.file is None:
            char = get_character_data()
            if not char or not char.get('name'):
                return
            server, name = char.get('server', ''), char['name']
            file = _as_re.sub(r'[<>:"/\\|?*]', '_', '%s_%s' % (server, name)) + '.json'
            file = _as_os.path.join(self.folder, file)
        stamp = self._stamp(file)
        data = self._read_file(file)
        if data is None and self.file is not None:  # read again: a file that is gone or broken changes nothing
            self.stamp = stamp
            return
        if data is None and self.old:
            old = self.old(server, name) if callable(self.old) else self.old
            data = old if isinstance(old, dict) else self._read_file(old) if old else None
        self.saved = data
        self.show(data or {})
        self.text = self.seen = self._page()
        self.saved = _as_json.loads(self.text)
        self.changed_at, self.stamp, self.file = now, stamp, file

    def _stamp(self, file):
        try:
            return _as_os.stat(file).st_mtime_ns
        except OSError:
            return None

    def _read_file(self, file):
        if not _as_os.path.exists(file):
            return None
        with open(file, 'r', encoding='utf-8') as f:  # in use at this moment: tried again at the next look
            try:
                data = _as_json.load(f)
            except ValueError as ex:
                self._report(ex)
                return None
        return data if isinstance(data, dict) else None

    def _write(self, page):
        if page == self.text:
            return
        data = _as_json.loads(page)
        changed_at, self.changed_at = self.changed_at, _as_time.time() + 4.0  # writing fails: again 5 s later
        _as_os.makedirs(self.folder, exist_ok=True)
        part = '%s.%d.tmp' % (self.file, _as_os.getpid())
        with open(part, 'w', encoding='utf-8') as f:
            _as_json.dump(data, f, indent=4, sort_keys=True)
        _as_os.replace(part, self.file)
        self.text, self.saved, self.stamp, self.changed_at = page, data, self._stamp(self.file), changed_at

    def _report(self, ex):
        text = '%s: %s' % (type(ex).__name__, ex)
        if text != self.error:
            self.error = text
            log('Plugin: [%s] settings: %s' % (__silkbot_name__, text))
# ---- Silkbot autosave v2: end ----


autosave = SilkbotAutosave(pName, read_settings, show_settings)


# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 FwTjx4tq7Z6em4aB0Wax8PeAYFIMMYqsVCIRqHyOtU0-GggCeIYhpulx5JY44tPsrXGBFVtFXL4ihdcALpceGQ
