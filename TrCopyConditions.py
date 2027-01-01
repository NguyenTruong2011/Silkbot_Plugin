# Name: TrCopyConditions
# Description: Chép toàn bộ luật Conditions của nhân vật này sang nhân vật khác.
# Author: Silkbot
# Version: 1.1
#
# S69 (2027-01-01, user: "chép tất cả tại nhân vật đang chọn qua nhân vật như TrCopyPickup"). Same window and way as
# TrCopyPickup: one profile at a time, several characters of it; every rule (switched off ones too) is added behind the
# target's (user: "ghi thêm ... chứ ko phải ghi đè"), a rule the target has is skipped, nothing else changes; a target whose Silkbot runs takes them at once. The work is
# Silkbot's own S69_ConditionsCopy / S69_PickupCopy (core); this window only chooses. The copy runs on a thread of its
# own; the window is only updated by event_loop.
# 1.1: laid out for the real page, 764 x 388 (user: "bị lỗi form": scroll bars, smeared).
# Updates: Silkbot's own button PyPlugins > Cập nhật (repository Silkbot_Plugin).

__silkbot_name__ = 'TrCopyConditions'

from phBot import *
import QtBind
import re
import sys
import threading
import time

name = 'TrCopyConditions'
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


def _rules():
    return getattr(_comp, 'S69_ConditionsCopy', None) if _comp is not None else None


def _vn():
    return True  # 2026-12-26, user: Vietnamese, whatever Silkbot's language is


_TEXT = {
    'source': ('Nguồn: %s (profile %s), %s luật', 'From: %s (profile %s), %s rules'),
    'no_source': ('Nguồn: chưa có nhân vật trong game', 'From: no character in the game yet'),
    'profile': ('Profile', 'Profile'),
    'refresh': ('Làm mới', 'Refresh'),
    'chars': ('Nhân vật trong profile', 'Characters of the profile'),
    'targets': ('Sẽ chép sang', 'Copy to'),
    'add': ('Thêm >', 'Add >'),
    'remove': ('< Bỏ', '< Remove'),
    'add_all': ('Thêm hết', 'Add all'),
    'remove_all': ('Bỏ hết', 'Remove all'),
    'copy': ('Chép thêm toàn bộ luật', 'Add every rule'),
    'confirm': ('Bấm lần nữa để chép', 'Press again to copy'),
    'no_rules': ('Nhân vật này chưa có luật Conditions nào, không có gì để chép.', 'This character has no Conditions rule: nothing to copy.'),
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


# Silkbot's answers are English; the page is Vietnamese.
_ANSWERS = (
    (r'^(.+): this is the character the values come from, skipped\.$', r'\1: là nhân vật nguồn, bỏ qua.'),
    (r'^(.+): its Silkbot runs, it takes the values now\.$', r'\1: Silkbot đang chạy, đã gửi sang, nhân vật nhận ngay.'),
    (r'^(.+): its Silkbot is busy with another command, try again\.$', r'\1: Silkbot đang bận lệnh khác, hãy chép lại.'),
    (r'^(.+): settings file updated\.$', r'\1: đã chép vào file cài đặt.'),
    (r'^(.+): no settings file in profile (.+)\.$', r'\1: không có file cài đặt trong profile \2.'),
    (r'^(.+): not copied \((.+)\)\.$', r'\1: chưa chép được (\2).'),
    (r'^No character is loaded in this Silkbot: nothing copied\.$', 'Chưa có nhân vật trong game, chưa chép gì.'),
    (r'^This character has no Conditions rule: nothing copied\.$', 'Nhân vật này chưa có luật Conditions nào, chưa chép gì.'),
)


def _answer(line):
    for pattern, text in _ANSWERS:
        if re.match(pattern, line):
            return re.sub(pattern, text, line)
    return line


def _debug(text):
    try:
        _core.Log.Debug("[TrCopyConditions] " + text)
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
lblSource = QtBind.createLabel(gui, '<table width="740"><tr><td>%s</td></tr></table>' % T('no_source'), 10, 6)
lblProfile = QtBind.createLabel(gui, T('profile'), 10, 35)
cmbProfile = QtBind.createCombobox(gui, 80, 32, 240, 22)
btnRefresh = QtBind.createButton(gui, 'refresh_clicked', T('refresh'), 330, 31)

lblChars = QtBind.createLabel(gui, T('chars'), 10, 62)
lblTargets = QtBind.createLabel(gui, T('targets'), 445, 62)
lstChars = QtBind.createList(gui, 10, 84, 310, 125)
btnAdd = QtBind.createButton(gui, 'add_clicked', T('add'), 345, 84)
btnRemove = QtBind.createButton(gui, 'remove_clicked', T('remove'), 345, 112)
btnAddAll = QtBind.createButton(gui, 'add_all_clicked', T('add_all'), 345, 152)
btnRemoveAll = QtBind.createButton(gui, 'remove_all_clicked', T('remove_all'), 345, 180)
lstTargets = QtBind.createList(gui, 445, 84, 310, 125)

# a button is sized once, to the text it is made with: the longer one
btnCopy = QtBind.createButton(gui, 'copy_clicked', T('copy'), 10, 216)
lblLog = QtBind.createLabel(gui, T('log'), 10, 246)
lstLog = QtBind.createList(gui, 10, 268, 745, 110)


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
    rules = _rules()
    if rules is None:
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

    if str(QtBind.text(gui, lblSource) or '') != T('no_source') and int(rules.Count) == 0:
        _say(T('no_rules'))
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
            for line in rules.CopyTo(profile, names):
                _say(_answer(str(line)))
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
    rules = _rules()
    if copier is not None and rules is not None:
        try:
            who = str(copier.SourceName or '')
            source = T('source', who, str(copier.SourceProfile or ''), int(rules.Count)) if who else T('no_source')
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
# silkbot-seal: k2 YfP1XYuBHb0wWATppdXlSdRqOxIejfgdjywsjRaZ_s5iOTho-XEO_Z-jBuykGpyX1wCscHF8xcsMJ81H-QJCEw
