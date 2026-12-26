# Name: TrCopyPickup
# Description: Copies the Items > Lọc vật phẩm marks (pick, pet pick, sell, store, take, guild store / take, amounts) of this character to other characters.
# Author: Silkbot
# Version: 1.1
#
# S69 (2026-12-19, user: "copy sang các cài đặt nhặt đồ này sang cho nhân vật khác ... set 1 nv xong họ sẽ copy qua").
# User's rules: one profile at a time (characters may share no profile), several characters of it; only the marks of
# Lọc vật phẩm are copied (the pickup tab and the shop list stay each character's); only those keys of the target's
# settings file change, the profile stays, no backup; a target whose Silkbot runs takes them at once. The work is
# Silkbot's own S69_PickupCopy (core); this window only chooses. The copy runs on a thread of its own; the window is
# only updated by event_loop.
# 1.1 (2026-12-26, user): always in Vietnamese; the page laid out for Silkbot.

__silkbot_name__ = 'TrCopyPickup'

from phBot import *
import QtBind
import sys
import threading
import time

name = 'TrCopyPickup'
version = 1.1

# --------------------------------------------------------------------------------------------------------------------
# Silkbot's core (pythonnet)

_core = None
_comp = None


def _load_core():
    global _core, _comp
    try:
        import importlib
        import clr  # noqa: F401
        saved = sys.modules.pop("RSBot", None)
        try:
            _core = importlib.import_module("RSBot.Core")
            _comp = importlib.import_module("RSBot.Core.Components")
        finally:
            if saved is not None:
                sys.modules["RSBot"] = saved
        return True
    except Exception:
        _core = None
        return False


_load_core()


def _copier():
    try:
        return getattr(_comp, 'S69_PickupCopy', None)
    except Exception:
        return None


def _vn():
    return True  # 2026-12-26, user: Vietnamese, whatever Silkbot's language is


_TEXT = {
    'source': ('Nguồn: %s (profile %s)', 'From: %s (profile %s)'),
    'no_source': ('Nguồn: chưa có nhân vật trong game', 'From: no character in the game yet'),
    'profile': ('Profile', 'Profile'),
    'refresh': ('Làm mới', 'Refresh'),
    'chars': ('Nhân vật trong profile', 'Characters of the profile'),
    'targets': ('Sẽ chép sang', 'Copy to'),
    'add': ('Thêm >', 'Add >'),
    'remove': ('< Bỏ', '< Remove'),
    'add_all': ('Thêm hết', 'Add all'),
    'remove_all': ('Bỏ hết', 'Remove all'),
    'copy': ('Chép đánh dấu nhặt đồ', 'Copy item marks'),
    'confirm': ('Bấm lần nữa để chép', 'Press again to copy'),
    'what': ('Chép: nhặt / pet nhặt / bán / cất kho / lấy kho / kho guild / số lượng / nhặt tối đa.',
             'Copies: pick / pet pick / sell / store / take / guild storage / amounts / pick limit.'),
    'what2': ('(Vật Phẩm > Lọc vật phẩm). Chỉ đổi phần này trong file của nhân vật đích.',
              '(Items > Item filter). Only this part of the target\'s settings file changes.'),
    'log': ('Kết quả', 'Result'),
    'old_silkbot': ('Silkbot này chưa có chức năng chép (cần bản Silkbot mới hơn).', 'This Silkbot cannot copy yet (a newer Silkbot is needed).'),
    'nothing': ('Chưa chọn nhân vật nào.', 'No character chosen.'),
    'busy': ('Đang chép, chờ chút.', 'Copying, please wait.'),
    'done': ('Xong.', 'Done.'),
    'failed': ('Lỗi: %s', 'Error: %s'),
}


def T(key, *args):
    vi, en = _TEXT[key]
    text = vi if _vn() else en
    return text % args if args else text


def _debug(text):
    try:
        _core.Log.Debug("[TrCopyPickup] " + text)
    except Exception:
        pass


# --------------------------------------------------------------------------------------------------------------------
# State (window thread only, except _pending)

_lock = threading.RLock()
_pending = []           # result lines (drained by event_loop)
_busy = [False]
_confirm_until = [0.0]
_profile_shown = [None]
_profiles_shown = []
_source_shown = [None]


def _say(text):
    with _lock:
        _pending.append(time.strftime('%H:%M:%S ') + text)
    _debug(text)


# --------------------------------------------------------------------------------------------------------------------
# Window

gui = QtBind.init(__name__, name)

# the label takes its longest text: a label is sized once
lblSource = QtBind.createLabel(gui, '<table width="750"><tr><td>%s</td></tr></table>' % T('no_source'), 10, 10)
lblProfile = QtBind.createLabel(gui, T('profile'), 10, 43)
cmbProfile = QtBind.createCombobox(gui, 80, 40, 240, 22)
btnRefresh = QtBind.createButton(gui, 'refresh_clicked', T('refresh'), 330, 39)

lblChars = QtBind.createLabel(gui, T('chars'), 10, 73)
lblTargets = QtBind.createLabel(gui, T('targets'), 450, 73)
lstChars = QtBind.createList(gui, 10, 97, 310, 150)
btnAdd = QtBind.createButton(gui, 'add_clicked', T('add'), 345, 100)
btnRemove = QtBind.createButton(gui, 'remove_clicked', T('remove'), 345, 130)
btnAddAll = QtBind.createButton(gui, 'add_all_clicked', T('add_all'), 345, 180)
btnRemoveAll = QtBind.createButton(gui, 'remove_all_clicked', T('remove_all'), 345, 210)
lstTargets = QtBind.createList(gui, 450, 97, 310, 150)

btnCopy = QtBind.createButton(gui, 'copy_clicked', T('copy'), 10, 256)
lblWhat = QtBind.createLabel(gui, T('what'), 10, 285)
lblWhat2 = QtBind.createLabel(gui, T('what2'), 10, 309)
lblLog = QtBind.createLabel(gui, T('log'), 10, 334)
lstLog = QtBind.createList(gui, 10, 358, 750, 70)

QtBind.setToolTip(gui, btnCopy, T('what') + ' ' + T('what2'))


def _items(widget):
    try:
        return [str(x) for x in QtBind.getItems(gui, widget)]
    except Exception:
        return []


def _fill_profiles():
    copier = _copier()
    names = []
    if copier is not None:
        try:
            names = [str(x) for x in copier.Profiles()]
        except Exception as ex:
            _say(T('failed', ex))
    current = str(QtBind.text(gui, cmbProfile) or '')
    QtBind.clear(gui, cmbProfile)
    for n in names:
        QtBind.append(gui, cmbProfile, n)
    _profiles_shown[:] = names
    want = current
    if not want and copier is not None:
        try:
            want = str(copier.SourceProfile or '')
        except Exception:
            want = ''
    if want in names:
        QtBind.setIndex(gui, cmbProfile, names.index(want))
    elif names:
        QtBind.setIndex(gui, cmbProfile, 0)
    _profile_shown[0] = None  # the characters are read again by event_loop


def _fill_characters(profile):
    copier = _copier()
    QtBind.clear(gui, lstChars)
    QtBind.clear(gui, lstTargets)  # user: several characters only of one profile
    if copier is None or not profile:
        return
    try:
        for n in copier.Characters(profile):
            QtBind.append(gui, lstChars, str(n))
    except Exception as ex:
        _say(T('failed', ex))


def refresh_clicked():
    _fill_profiles()


def add_clicked():
    chosen = str(QtBind.text(gui, lstChars) or '')
    if chosen and chosen not in _items(lstTargets):
        QtBind.append(gui, lstTargets, chosen)


def remove_clicked():
    chosen = str(QtBind.text(gui, lstTargets) or '')
    if chosen:
        QtBind.remove(gui, lstTargets, chosen)


def add_all_clicked():
    have = _items(lstTargets)
    for n in _items(lstChars):
        if n not in have:
            QtBind.append(gui, lstTargets, n)


def remove_all_clicked():
    QtBind.clear(gui, lstTargets)


def copy_clicked():
    copier = _copier()
    if copier is None:
        _say(T('old_silkbot'))
        return
    if _busy[0]:
        _say(T('busy'))
        return
    targets = _items(lstTargets)
    profile = str(QtBind.text(gui, cmbProfile) or '')
    if not targets or not profile:
        _say(T('nothing'))
        return

    now = time.time()
    if now > _confirm_until[0]:
        _confirm_until[0] = now + 5.0
        QtBind.setText(gui, btnCopy, T('confirm'))
        return

    _confirm_until[0] = 0.0
    QtBind.setText(gui, btnCopy, T('copy'))
    _busy[0] = True

    def work():
        try:
            from System.Collections.Generic import List
            from System import String
            names = List[String]()
            for n in targets:
                names.Add(n)
            for line in copier.CopyTo(profile, names):
                _say(str(line))
            _say(T('done'))
        except Exception as ex:
            _say(T('failed', ex))
        finally:
            _busy[0] = False

    threading.Thread(target=work, daemon=True).start()


def _drain_log():
    with _lock:
        lines = list(_pending)
        del _pending[:]
    for line in lines:
        QtBind.append(gui, lstLog, line)


def event_loop():
    _drain_log()

    copier = _copier()
    source = None
    if copier is not None:
        try:
            who = str(copier.SourceName or '')
            source = T('source', who, str(copier.SourceProfile or '')) if who else T('no_source')
        except Exception:
            source = T('no_source')
    else:
        source = T('old_silkbot')
    if source != _source_shown[0]:
        _source_shown[0] = source
        QtBind.setText(gui, lblSource, source)

    if not _profiles_shown and copier is not None:
        _fill_profiles()

    profile = str(QtBind.text(gui, cmbProfile) or '')
    if profile != _profile_shown[0]:
        _profile_shown[0] = profile
        _fill_characters(profile)

    if _confirm_until[0] and time.time() > _confirm_until[0]:
        _confirm_until[0] = 0.0
        QtBind.setText(gui, btnCopy, T('copy'))


log('Plugin: ' + name + ' v' + str(version) + ' successfully loaded')
# silkbot-seal: k1 YLxCkgxpBDxcOhzuqm49MEmki2oL6aBMblGv_ZZEB01pQtS8TTbPF3CWNnTibnPJ_eH_2mO9IWH7gHSJCKYLRg
