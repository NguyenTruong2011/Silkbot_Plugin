# Name: TrRewardsCollector
# Description: Nhận quà trong hộp thư (thư thưởng của hệ thống): bấm một nút, hoặc tự nhận khi có thư mới.
# Author: Silkbot
# Version: 1.2
#
# S69 (2026-12-31, user: "chuyển đổi cái này lại thành dùng cho silkbot ... dùng cho việc nhận thưởng của vtc").
# Same job as the phBot plugin RewardsCollector (Bunker141); written new for Silkbot from packets recorded on SROVN:
#   list    C 0x70DE 05            S 0xB0DE 01 05 <u16 mails> 00 01, then the mails; refused: 0xB0DE 02 05 <code>
#   notice  S 0x38DD 01 01 <mail>
#   take    C 0x70DF 01 <u64 id>   S 0xB0DF 01 01 <u64 id> <u32 new end date>, then 0xB034 (the item in the bag)
#   delete  C 0x70DE 04 01 <u64 id>   S 0xB0DE 01 04 01 <u64 id> 01 00 00
#   mail    <u64 id> 00 <u16 n><sender> <u16 n><title, UTF-16> <u32 sent> <u32 end> <u8 items> <u32 item id>...
# One request at a time, the next one only after the answer and a pause. All requests, log lines and changes of the
# page are made in event_loop; the packet thread only writes down what it saw.
# 1.1 (2027-01-01, user: "chỉ nhận được khi trong thành thôi"): works only in a town; a known list stays
# known after a teleport (new mails are announced by 0x38DD); laid out for the real page, 764 x 388.
# 1.2 (2027-01-01, user: "lần đầu lỗi, phải phù thì mới hết lỗi"): the server gives the list ONCE per map load (measured:
# refused 0xB0DE 02 05 07 DC also 30 s later, fine after the next teleport). The mailbox opened in the game uses it up. So the
# list Silkbot kept (S69_MailboxGuard.S69_Known) is read first; an older Silkbot: wait for the next teleport, no retry by time.
# Updates: Silkbot's own button PyPlugins > Cập nhật (repository Silkbot_Plugin); this page only says that there is one.

__silkbot_name__ = 'TrRewardsCollector'

from phBot import *
import QtBind
import re
import struct
import threading
import time
import urllib.request

name = 'TrRewardsCollector'
version = '1.2'
UPDATE_URL = 'https://raw.githubusercontent.com/NguyenTruong2011/Silkbot_Plugin/main/TrRewardsCollector.py'

MIN_FREE = 3         # fewer free bag cells than this: nothing more is taken
FIRST_CELL = 17      # the server itself puts nothing into the cells 13-16
GAP = 1.0            # seconds between an answer and the next request
ANSWER = 5.0         # seconds to wait for an answer
AFTER_TELEPORT = 5.0
LIST_TRIES = 3       # lists refused in one round, each after another teleport: then it stops
OUT_OF_TOWN = 20.0   # a running round waits this long for the town (loading screen), then it stops
MAX_REFUSED = 3      # refusals in a row

TITLES = {'UIIT_VENEFICA_PARTY_REWARD_TITLE': 'Thưởng PT Venefica', 'UIIT_INFINITY_SERVER_TITLE': 'Thưởng Vô Cực Chiến Trường'}

_guard = None        # Silkbot's own copy of the mailbox list (S69_MailboxGuard), None = an older Silkbot


def _load_guard():
    global _guard
    try:
        import importlib
        import sys
        import clr  # noqa: F401
        saved = sys.modules.pop('RSBot', None)
        try:
            guard = importlib.import_module('RSBot.Core.Network').S69_MailboxGuard
            _guard = guard if hasattr(guard, 'S69_Known') else None
        finally:
            if saved is not None:
                sys.modules['RSBot'] = saved
    except Exception:
        _guard = None


_load_guard()

_lock = threading.RLock()  # never held while something is logged or sent
_turn = threading.Lock()   # Silkbot may call event_loop again while the last call still runs
_lines = []          # result lines, shown by event_loop
_mails = {}          # id -> {'title', 'system', 'items'}
_claimed = {}        # id -> True: taken already (kept in the settings: a taken mail stays in the box for days)
_refused = set()     # ids refused since the character entered: not asked again
_answers = []        # (kind, ok, id, bytes) for the running round
_flags = {'list': False, 'list_at': 0.0, 'moved_at': 0.0, 'notice': False, 'auto_at': 0.0, 'who': '', 'look': True, 'newest': None, 'order': ''}
_run = {}            # the running round, {} = none
_shown = {}


def _say(text):
    with _lock:
        _lines.append(time.strftime('%H:%M:%S ') + text)


# --------------------------------------------------------------------------------------------------------------------
# Packets

def _read_mail(data, at):
    """One mail from its id on -> (id, mail, the place behind it). Too short: struct.error."""
    (mail_id,) = struct.unpack_from('<Q', data, at)
    at += 9
    (size,) = struct.unpack_from('<H', data, at)
    sender = data[at + 2:at + 2 + size].decode('cp1252', 'replace')
    at += 2 + size
    (size,) = struct.unpack_from('<H', data, at)
    title = data[at + 2:at + 2 + size * 2].decode('utf-16-le', 'replace')
    at += 2 + size * 2 + 8
    (count,) = struct.unpack_from('<B', data, at)
    items = struct.unpack_from('<%dI' % count, data, at + 1)
    return mail_id, {'title': title, 'system': 'UIIT_' in sender, 'items': list(items)}, at + 1 + count * 4


def _read_list(data):
    mails, at = {}, 6
    try:
        while at < len(data):
            mail_id, mail, at = _read_mail(data, at + 1)
            mails[mail_id] = mail
    except struct.error:
        pass
    return struct.unpack_from('<H', data, 2)[0], mails


def _read_known():
    """The list the game got before this plugin was switched on, and what happened to the mails since. Sends nothing."""
    if _guard is None or _flags['list']:
        return
    try:
        packets = [str(p).split(' ', 1) for p in _guard.S69_Known()]
    except Exception:
        return
    with _lock:
        said, notice = len(_lines), _flags['notice']
        for opcode, data in packets:
            try:
                _packet(int(opcode, 16), bytes.fromhex(data))
            except (ValueError, struct.error, IndexError):
                pass
        del _lines[said:], _answers[:]
        _flags['notice'] = notice


def _ids(data, at, count):
    """`count` equal blocks from `at` to the end, each beginning with a mail id."""
    size = (len(data) - at) // count if count else 0
    if count > 1 and size >= 8 and (len(data) - at) % count == 0:
        return [struct.unpack_from('<Q', data, at + i * size)[0] for i in range(count)]
    return [struct.unpack_from('<Q', data, at)[0]] if len(data) >= at + 8 else []


def handle_joymax(opcode, data):
    if opcode not in (0x38DD, 0xB0DE, 0xB0DF) or len(data) < 2:
        return True
    try:
        with _lock:
            _packet(opcode, data)
    except (struct.error, IndexError):
        _say('Gói tin 0x%04X lạ: %s' % (opcode, data[:24].hex(' ').upper()))
    return True


def _packet(opcode, data):
    ok = data[0] == 1
    if opcode == 0x38DD:
        if ok and data[1] == 1:
            mail_id, mail, _ = _read_mail(data, 2)
            _mails[mail_id] = mail
            if mail['system'] and mail['items']:
                _flags['notice'] = True
                _say('Có thư mới: %s' % _title(mail))
    elif opcode == 0xB0DE and data[1] == 5:
        if ok:
            count, mails = _read_list(data)
            _mails.update(mails)
            _flags.update(list=True, list_at=time.time())
            if count > len(_mails):
                _say('Server báo %d thư, plugin đọc được %d.' % (count, len(_mails)))
        _answers.append(('list', ok, 0, data))
    elif opcode == 0xB0DE and data[1] == 4:
        ids = _ids(data[:-3], 3, data[2]) if ok and len(data) > 3 else []
        for mail_id in ids:
            _mails.pop(mail_id, None)
        _answers.append(('delete', ok, ids[0] if ids else 0, data))
    elif opcode == 0xB0DF:
        ids = _ids(data, 2, data[1]) if ok else []
        for mail_id in ids:
            _claimed[mail_id] = True
        _answers.append(('take', ok, ids[0] if ids else 0, data))


# --------------------------------------------------------------------------------------------------------------------
# The round: list (when it is not known yet), then mail after mail

def _title(mail):
    code = mail['title'].replace('$&^#', '')
    return TITLES.get(code, code.replace('UIIT_', '').replace('_', ' ').strip() or 'không có tiêu đề')


def _items(mail):
    names = []
    for model in mail['items']:
        item = get_item(model)
        names.append(item['name'] if item and item.get('name') else 'vật phẩm %d' % model)
    return ', '.join(names)


def _free_cells():
    return sum(1 for item in get_inventory()['items'][FIRST_CELL:] if not item)


def _waiting():
    with _lock:
        return [i for i in sorted(_mails) if _mails[i]['system'] and _mails[i]['items'] and i not in _claimed and i not in _refused]


def _town():
    try:
        return bool(in_town())
    except NameError:  # a Silkbot without this answer
        return True


def _start(ask):
    """ask = the list may be asked for. After a notice the mail is known already."""
    if ask:
        _read_known()
    with _lock:
        del _answers[:]
        _flags['notice'] = False
        _flags['auto_at'] = 0.0
        known = _flags['list'] and (bool(_waiting()) or _flags['moved_at'] <= _flags['list_at'])
    _run.clear()
    _run.update(todo='list' if ask and not known else 'take', wait='', id=0, at=0.0, taken=0, refused=0, tries=0, begun=time.time(), out=0.0, held=0.0)


def _stop(text):
    taken = _run.get('taken', 0)
    _run.clear()
    _say(text + (' Đã nhận %d thư.' % taken if taken else ''))


def _send(kind, mail_id, opcode, payload):
    with _lock:
        del _answers[:]
    _run.update(wait=kind, id=mail_id, at=time.time() + ANSWER)
    inject_joymax(opcode, payload, False)


def _answer():
    """The answer to the request on its way, None = not yet."""
    with _lock:
        for answer in _answers:
            kind, ok, mail_id, _ = answer
            if kind == _run['wait'] and (not ok or mail_id == _run['id']):
                del _answers[:]
                return answer
    return None


def _round(now):
    if _run['wait']:
        answer = _answer()
        if answer is None:
            if now >= _run['at']:
                what = {'list': 'đọc hộp thư', 'take': 'nhận thư', 'delete': 'xóa thư'}[_run['wait']]
                _stop('Server không trả lời lệnh %s: dừng.' % what)
            return
        kind, ok, _, data = answer
        _run.update(wait='', at=now + GAP)
        _answered(kind, ok, data)
        return
    if _run['held']:  # the list was refused: the next teleport, or the list the game itself got
        if _flags['list_at'] > _run['begun']:
            _run.update(held=0.0, todo='take', at=now)
        elif _flags['moved_at'] > _run['held']:
            _run.update(held=0.0, at=now + AFTER_TELEPORT)
        else:
            return
    if not _town():  # also while a map loads
        _run['out'] = _run['out'] or now
        if now - _run['out'] >= OUT_OF_TOWN:
            _stop('Nhân vật không ở trong thành: dừng nhận.')
        return
    _run['out'] = 0.0
    if _run['todo'] == 'list' and _flags['list_at'] > _run['begun']:
        _run.update(todo='take', at=now)  # the game itself asked for it meanwhile
    if now < _run['at']:
        return

    if _run['todo'] == 'list':
        _send('list', 0, 0x70DE, b'\x05')
        return
    if _run['todo'] == 'delete':
        _run['todo'] = 'take'
        _send('delete', _run['id'], 0x70DE, b'\x04\x01' + struct.pack('<Q', _run['id']))
        return

    waiting = _waiting()
    if not waiting:
        _stop('Xong.' if _run['taken'] else 'Không có thư thưởng nào để nhận.')
        return
    free = _free_cells()
    if free < MIN_FREE:
        _stop('Túi còn %d ô trống (cần ít nhất %d): dừng nhận, còn %d thư.' % (free, MIN_FREE, len(waiting)))
        return
    _send('take', waiting[0], 0x70DF, b'\x01' + struct.pack('<Q', waiting[0]))


def _answered(kind, ok, data):
    code = data[:8].hex(' ').upper()
    if kind == 'list':
        _run['todo'] = 'take'
        if not ok:
            if _waiting():
                _say('Server không cho đọc hộp thư (%s): chỉ nhận các thư đã biết.' % code)
            elif _flags['list']:
                pass  # the list known before still counts: nothing to take
            elif _run['tries'] < LIST_TRIES:
                _run['tries'] += 1
                _run.update(todo='list', held=time.time())
                _say('Hộp thư đã được đọc trong lần vào map này (%s): plugin tự nhận sau lần dịch chuyển kế tiếp, không cần bấm lại.' % code)
            else:
                _stop('Server vẫn không cho đọc hộp thư (%s): dừng.' % code)
        return
    if kind == 'delete':
        if not ok:
            _say('Server không cho xóa thư (%s).' % code)
        return

    with _lock:
        mail = _mails.get(_run['id']) or {'title': '', 'items': []}
    if ok:
        _run['taken'] += 1
        _run['refused'] = 0
        _say('Đã nhận: %s (%s)' % (_items(mail), _title(mail)))
        if QtBind.isChecked(gui, chkDelete):
            _run['todo'] = 'delete'
        return
    with _lock:
        _refused.add(_run['id'])
    _run['refused'] += 1
    _say('Server từ chối thư: %s (%s, mã %s)' % (_items(mail), _title(mail), code))
    if _run['refused'] >= MAX_REFUSED:
        _stop('Bị từ chối %d lần liền: dừng.' % MAX_REFUSED)


# --------------------------------------------------------------------------------------------------------------------
# A new version on GitHub (read once, on a thread of its own; nothing is written)

def _numbers(text):
    return tuple(int(part) for part in text.split('.') if part.isdigit())


def _look_for_update():
    try:
        request = urllib.request.Request(UPDATE_URL, headers={'User-Agent': 'Silkbot-Plugins/1'})
        with urllib.request.urlopen(request, timeout=10) as answer:
            head = answer.read(2000).decode('utf-8', 'replace')
        found = re.search(r'^# Version: *([0-9.]+)', head, re.M)
        _flags['newest'] = found.group(1) if found else ''
    except Exception:
        _flags['newest'] = ''


def _version_text():
    newest = _flags['newest']
    if newest and _numbers(newest) > _numbers(version):
        return 'Có bản mới %s (đang dùng %s): bấm nút Cập nhật ở tab PyPlugins.' % (newest, version)
    return 'Phiên bản %s%s' % (version, ' (mới nhất)' if newest else '')


# --------------------------------------------------------------------------------------------------------------------
# Window

def _wide(text):
    """A label is sized once: made 740 wide."""
    return '<table width="740"><tr><td>%s</td></tr></table>' % text


gui = QtBind.init(__name__, name)

btnTake = QtBind.createButton(gui, 'take_clicked', 'Nhận tất cả (trong thành)', 10, 8)
btnStop = QtBind.createButton(gui, 'stop_clicked', 'Dừng', 200, 8)
lblState = QtBind.createLabel(gui, _wide('Chưa đọc hộp thư'), 10, 38)
chkAuto = QtBind.createCheckBox(gui, 'tick_changed', 'Tự nhận khi có thư thưởng mới (5 giây sau lần dịch chuyển về thành kế tiếp)', 10, 62)
chkDelete = QtBind.createCheckBox(gui, 'tick_changed', 'Xóa thư sau khi nhận xong', 10, 86)
lblLog = QtBind.createLabel(gui, 'Kết quả', 10, 112)
lstLog = QtBind.createList(gui, 10, 134, 745, 218)
lblVersion = QtBind.createLabel(gui, _wide('Phiên bản ' + version), 10, 356)


def tick_changed(checked=False):
    pass  # read when it is needed; saved by autosave


def take_clicked():
    _flags['order'] = 'take'


def stop_clicked():
    _flags['order'] = 'stop'


def _do(order):
    if order == 'take':
        if _run:
            _say('Đang nhận, chờ chút.')
        elif not get_character_data():
            _say('Nhân vật chưa vào game.')
        elif not _town():
            _say('Chỉ nhận thư khi nhân vật đang ở trong thành: về thành rồi bấm lại.')
        else:
            with _lock:
                _refused.clear()  # the player asks again
            _start(True)
    elif _run:
        _stop('Đã dừng.' if order == 'stop' else 'Mất kết nối: dừng nhận.')


def _show(widget, text):
    if _shown.get(widget) != text:
        _shown[widget] = text
        QtBind.setText(gui, widget, text)


def _state_text():
    waiting = len(_waiting())
    if _run and _run['held']:
        return 'Đang chờ lần dịch chuyển kế tiếp để đọc hộp thư'
    if _run:
        return 'Đang nhận: đã nhận %d, còn %d thư' % (_run['taken'], waiting)
    if waiting:
        return 'Thư thưởng chưa nhận: %d' % waiting
    return 'Không còn thư thưởng nào chưa nhận' if _flags['list'] else 'Chưa đọc hộp thư'


def _show_lines():
    with _lock:
        lines = _lines[:]
        del _lines[:]
    for line in lines:
        QtBind.append(gui, lstLog, line)
        if len(QtBind.getItems(gui, lstLog)) > 200:
            QtBind.removeAt(gui, lstLog, 0)
        log('[%s] %s' % (name, line))


# --------------------------------------------------------------------------------------------------------------------
# Settings: the two ticks and the mails taken already, per character

def read_settings():
    with _lock:
        claimed = [str(i) for i in list(_claimed)[-300:]]
    return {'auto': bool(QtBind.isChecked(gui, chkAuto)), 'delete': bool(QtBind.isChecked(gui, chkDelete)), 'claimed': claimed}


def show_settings(data):
    QtBind.setChecked(gui, chkAuto, bool(data.get('auto', False)))
    QtBind.setChecked(gui, chkDelete, bool(data.get('delete', False)))
    with _lock:
        now = dict(_claimed)
        _claimed.clear()
        for mail_id in data.get('claimed') or []:
            if str(mail_id).isdigit():
                _claimed[int(mail_id)] = True
        _claimed.update(now)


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

autosave = SilkbotAutosave(name, read_settings, show_settings)


# --------------------------------------------------------------------------------------------------------------------
# What Silkbot calls

def _same_character():
    """Another character: the mails of the one before are forgotten."""
    char = get_character_data()
    who = '%s/%s' % (char.get('server', ''), char['name']) if char and char.get('name') else ''
    if not who:
        return
    with _lock:
        if _flags['who'] and who != _flags['who']:
            _mails.clear()
            _claimed.clear()
            _flags.update(notice=False, auto_at=0.0)
        _flags.update(who=who, look=False)
    _read_known()


def joined_game():
    autosave.enter()
    with _lock:
        _refused.clear()
        _flags.update(look=True, list=False)  # mails may have come while the character was away
    _same_character()
    teleported()


def teleported():
    with _lock:
        _flags['moved_at'] = time.time()
        if _flags['notice']:
            _flags['auto_at'] = time.time() + AFTER_TELEPORT


def disconnected():
    _flags['order'] = 'lost'


def event_loop():
    if not _turn.acquire(False):
        return
    try:
        _loop()
    finally:
        _turn.release()


def _loop():
    if _flags['look']:
        _same_character()
    autosave.tick()
    now = time.time()
    order, _flags['order'] = _flags['order'], ''
    if order:
        _do(order)
    if _run:
        _round(now)
    elif _flags['auto_at'] and now >= _flags['auto_at'] and _town():
        _flags.update(auto_at=0.0, notice=False)
        if QtBind.isChecked(gui, chkAuto) and _waiting():
            _start(False)
    _show(lblState, _state_text())
    _show(lblVersion, _version_text())
    _show_lines()


threading.Thread(target=_look_for_update, daemon=True).start()
log('[%s] v%s' % (name, version))

# ---- Silkbot: entry points for this plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 5qu3J2bGSvGKR4xwzdO5tgCs9wESEPmwo0VGcxP6Hwpce5anfcERFjOO628NIPyYVM2N4oeEdDctMjzE6DhEag
