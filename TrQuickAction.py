# Name: TrQuickAction
# Description: Buttons for quick actions in the game (X2HH, horse, return / reverse scroll, pets, Devil's Spirit), also while clientless.
# Author: Silkbot
# Version: 1.3
#
# S69 (2026-12-12, user): players that run clientless cannot click in the game, and a script only for "x2hh,on" or a
# dismount takes too long. Every button calls what Silkbot already does (X2hh, Player.SummonVehicle, Cos.Dismount /
# Mount, return / reverse scrolls, pet summon / unsummon, the Thần Quỷ tab's cast with all its guards).
# Limits (user's answer): one press of a button per 3 s, at most 20 presses a minute for the whole plugin; X2HH 25 s
# (the server needs that long to switch), summon / unsummon of a pet 30 s. Over the limit = the buttons are greyed and
# the plugin's own log says so. The work runs on a thread of its own and never touches the window (the window is only
# updated by event_loop); a .NET call from a button would hold the window up to 5 s.
# 1.3 (2026-12-26): the page laid out for Silkbot (the X2HH line is no longer cut).

__silkbot_name__ = 'TrQuickAction'

from phBot import *
import QtBind
import sys
import threading
import time

name = 'TrQuickAction'
version = 1.3

# --------------------------------------------------------------------------------------------------------------------
# Silkbot's core (pythonnet), as the phBot layer reaches it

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

_types = {}


def _type(full):
    # a type of a plugin assembly (Silkbot.Players, Silkbot.Protection) by its full name, through reflection
    if full in _types:
        return _types[full]
    t = None
    try:
        from System import AppDomain
        for a in AppDomain.CurrentDomain.GetAssemblies():
            t = a.GetType(full)
            if t is not None:
                break
    except Exception:
        t = None
    _types[full] = t
    return t


def _call(full, method, *args):
    from System import Array, Object
    t = _type(full)
    if t is None:
        raise Exception("type " + full + " not found")
    m = t.GetMethod(method)
    return m.Invoke(None, Array[Object](list(args)) if args else None)


def _prop(full, prop):
    t = _type(full)
    if t is None:
        return None
    return t.GetProperty(prop).GetValue(None)


def _player():
    try:
        return _core.Game.Player if _core is not None and bool(_core.Game.Ready) else None
    except Exception:
        return None


def _debug(text):
    try:
        _core.Log.Debug("[TrQuickAction] " + text)
    except Exception:
        pass

# --------------------------------------------------------------------------------------------------------------------
# Texts (Vietnamese or English, by Silkbot's language)


def _vn():
    try:
        return str(_core.Kernel.Language or "").lower().startswith("vn")
    except Exception:
        return True


_TEXT = {
    'x2hh': ('X2HH:', 'X2HH:'),
    'on': ('Bật X2HH', 'X2HH on'),
    'off': ('Tắt X2HH', 'X2HH off'),
    'x2_on': ('Đang BẬT', 'ON'),
    'x2_off': ('Đang TẮT', 'OFF'),
    'x2_left': ('%s · còn %s', '%s · %s left'),
    'x2_days': ('%d ngày %d giờ', '%d d %d h'),
    'x2_hours': ('%d giờ %d phút', '%d h %d min'),
    'x2_minutes': ('%d phút', '%d min'),
    'x2_exp': ('%s · EXP %d phút (hôm qua %d + hôm nay %d) · lúc %s', '%s · EXP %d min (yesterday %d + today %d) · at %s'),
    'x2_exp_guess': ('%s · EXP ~%d phút (hôm qua %d + hôm nay %d) · tạm tính từ %s', '%s · EXP ~%d min (yesterday %d + today %d) · estimated since %s'),
    'x2_expired': ('%s · hết hạn', '%s · expired'),
    'x2_unknown': ('Chưa biết (nhân vật không có X2HH?)', 'Not known (no X2HH on this character?)'),
    'horse': ('Ngựa:', 'Horse:'),
    'mount': ('Lên ngựa', 'Mount horse'),
    'dismount': ('Xuống ngựa', 'Dismount'),
    'ridefellow': ('Cưỡi Fellow', 'Ride Fellow'),
    'town': ('Về thành:', 'Town:'),
    'returnscroll': ('Dùng cuộn về thành', 'Use return scroll'),
    'reverse': ('Reverse:', 'Reverse:'),
    'rev_return': ('Điểm về thành', 'Last return point'),
    'rev_death': ('Nơi chết', 'Death point'),
    'rev_member': ('Tới thành viên PT', 'To party member'),
    'pet': ('Pet:', 'Pet:'),
    'growth_on': ('Gọi pet tấn công', 'Summon attack pet'),
    'growth_off': ('Cất pet tấn công', 'Unsummon attack pet'),
    'fellow_on': ('Gọi Fellow', 'Summon Fellow'),
    'fellow_off': ('Cất Fellow', 'Unsummon Fellow'),
    'spirit': ('Thần Quỷ:', 'Spirit:'),
    'spirit_cast': ('Dùng skill Thần Quỷ ngay', "Use Spirit skill now"),
    'log': ('Nhật ký thao tác', 'Action log'),
    'log_tip': ('Mỗi nút bấm tối đa 1 lần / 3 giây, cả bảng tối đa 20 lần / phút; X2HH 25 giây; gọi / cất pet 30 giây.',
                'Each button at most once per 3 s, the whole panel at most 20 presses a minute; X2HH 25 s; pet summon / unsummon 30 s.'),
    # log lines
    'too_many': ('Bạn đã gửi quá nhiều yêu cầu trong 1 phút (%d lần). Chờ %d giây rồi bấm lại.',
                 'Too many requests in 1 minute (%d). Wait %d s and press again.'),
    'wait_btn': ('%s: chờ %d giây nữa mới bấm lại được.', '%s: wait %d s before pressing it again.'),
    'busy': ('%s: lệnh trước vẫn đang chạy.', '%s: the previous press is still running.'),
    'notingame': ('Nhân vật chưa vào game.', 'The character is not in the game.'),
    'error': ('%s: lỗi (%s).', '%s: error (%s).'),
    'x2_sent': ('X2HH: đã gửi lệnh %s, chờ server xác nhận...', 'X2HH: %s sent, waiting for the server...'),
    'x2_done': ('X2HH: server xác nhận %s.', 'X2HH: the server says %s.'),
    'x2_nodone': ('X2HH: server chưa xác nhận sau 25 giây.', 'X2HH: no answer from the server after 25 s.'),
    'x2_already': ('X2HH: đã %s rồi.', 'X2HH: already %s.'),
    'x2_wait': ('X2HH: lần bật/tắt trước chưa xong, chờ %s giây.', 'X2HH: the last switch is not confirmed yet, wait %s s.'),
    'x2_unknown_log': ('X2HH: chưa biết trạng thái (nhân vật không có X2HH?), không gửi gì.',
                       'X2HH: state not known (no X2HH on this character?), nothing sent.'),
    'mount_no': ('Lên ngựa: không gọi được ngựa (không có ngựa trong túi, đang đánh nhau, hoặc đang có xe nghề).',
                 'Mount: no horse summoned (none in the bag, fighting, or a job transport is out).'),
    'mount_ok': ('Lên ngựa: đã dùng ngựa.', 'Mount: horse item used.'),
    'dismount_none': ('Xuống ngựa: nhân vật không cưỡi gì.', 'Dismount: the character rides nothing.'),
    'dismount_ok': ('Xuống ngựa: đã gửi lệnh xuống.', 'Dismount: sent.'),
    'fellow_none': ('Cưỡi Fellow: chưa gọi Fellow.', 'Ride Fellow: no Fellow out.'),
    'fellow_far': ('Cưỡi Fellow: Fellow cách %d m (phải dưới 5 m).', 'Ride Fellow: the Fellow is %d m away (must be under 5 m).'),
    'fellow_ride_ok': ('Cưỡi Fellow: đã gửi lệnh cưỡi.', 'Ride Fellow: sent.'),
    'riding': ('%s: nhân vật đang cưỡi.', '%s: the character is riding.'),
    'dead': ('%s: nhân vật đang chết.', '%s: the character is dead.'),
    'scrolling': ('%s: đang đọc một cuộn khác.', '%s: another scroll is being read.'),
    'intown': ('Cuộn về thành: nhân vật đang ở trong thành.', 'Return scroll: the character is in a town.'),
    'noscroll': ('%s: không có cuộn trong túi.', '%s: no scroll in the bag.'),
    'scroll_ok': ('%s: đã dùng cuộn.', '%s: scroll used.'),
    'scroll_refused': ('%s: server không nhận.', '%s: the server refused it.'),
    'nomember': ('Reverse: chọn một thành viên PT trước.', 'Reverse: choose a party member first.'),
    'noparty': ('Reverse: không ở trong PT.', 'Reverse: not in a party.'),
    'rev_member_ok': ('Reverse: đã dùng cuộn tới %s.', 'Reverse: scroll used to %s.'),
    'rev_member_no': ('Reverse: không dùng được tới %s (xem log Silkbot).', 'Reverse: could not be used to %s (see Silkbot log).'),
    'pet_none_item': ('%s: không có pet loại này trong túi (hoặc pet đã chết).', '%s: no such pet in the bag (or it is dead).'),
    'pet_used': ('%s: đã gửi lệnh gọi.', '%s: summon sent.'),
    'pet_off': ('%s: đã gửi lệnh cất.', '%s: unsummon sent.'),
    'spirit_on': ('Thần Quỷ: đã bật %s.', 'Spirit: %s is on.'),
    'spirit_no': ('Thần Quỷ: %s', 'Spirit: %s'),
}

_SPIRIT_WHY = {
    'notingame': ('nhân vật chưa vào game.', 'the character is not in the game.'),
    'dead': ('nhân vật đang chết.', 'the character is dead.'),
    'scroll': ('đang đọc cuộn.', 'a scroll is being read.'),
    'riding': ('đang cưỡi ngựa / xe.', 'riding a horse / transport.'),
    'enhancing': ('đang cường hóa Thần Quỷ.', 'the spirit is being enhanced.'),
    'noworn': ('không đeo Thần Quỷ.', "no Devil's / Angel's Spirit worn."),
    'expired': ('Thần Quỷ đã hết hạn.', 'the spirit has expired.'),
    'arrival': ('vừa dịch chuyển / đăng nhập, chờ %s giây.', 'just teleported / logged in, wait %s s.'),
    'cannotact': ('nhân vật đang bị hóa đá / choáng.', 'the character is petrified / stunned.'),
    'gap': ('vừa dùng skill, chờ %s giây.', 'a skill was just used, wait %s s.'),
    'noskill': ('Thần Quỷ không có skill ở mức cộng này.', 'the spirit has no skill at this plus.'),
    'buffon': ('skill đang chạy rồi.', 'the skill is on already.'),
    'cooldown': ('skill đang hồi, dùng lại lúc %s.', 'the skill is cooling down, ready at %s.'),
    'paused': ('skill đang tạm dừng sau một lần server từ chối / không trả lời (xem log Silkbot).',
               'the skill is paused after a refusal / no answer (see Silkbot log).'),
    'busy': ('bot đang dùng skill Thần Quỷ.', 'the bot is casting a spirit skill.'),
    'answer': ('server không bật skill (%s).', 'the server did not turn the skill on (%s).'),
}


def T(key, *args):
    vi, en = _TEXT[key]
    text = vi if _vn() else en
    return text % args if args else text


# --------------------------------------------------------------------------------------------------------------------
# Limits

PER_BUTTON_S = 3.0
PER_MINUTE = 20
X2HH_S = 25.0
PET_S = 30.0

_presses = []          # times of the presses of the last minute
_last_press = {}       # button key -> time
_last_kind = {}        # 'x2hh' / 'growth' / 'fellow' -> time
_running = set()       # keys whose work runs now
_lock = threading.RLock()
_pending = []          # log lines for the window (drained by event_loop)
_minute_said = [0.0]


def _say(text):
    with _lock:
        _pending.append(time.strftime('%H:%M:%S ') + text)
    _debug(text)


def _minute_left(now):
    with _lock:
        while _presses and now - _presses[0] >= 60.0:
            _presses.pop(0)
        if len(_presses) < PER_MINUTE:
            return 0
        return int(60.0 - (now - _presses[0])) + 1


def _press(key, label, work, kind=None, kind_gap=0.0):
    # called on the window thread by a button: the checks, then the work on a thread of its own
    now = time.time()
    if _player() is None:
        _say(T('notingame'))
        return
    left = _minute_left(now)
    if left > 0:
        if now - _minute_said[0] > 5.0:
            _minute_said[0] = now
            _say(T('too_many', PER_MINUTE, left))
        return
    gap = PER_BUTTON_S
    since = now - _last_press.get(key, 0.0)
    if since < gap:
        _say(T('wait_btn', label, int(gap - since) + 1))
        return
    if kind is not None:
        since = now - _last_kind.get(kind, 0.0)
        if since < kind_gap:
            _say(T('wait_btn', label, int(kind_gap - since) + 1))
            return
    with _lock:
        if key in _running:
            _say(T('busy', label))
            return
        _running.add(key)
        _presses.append(now)
    _last_press[key] = now
    if kind is not None:
        _last_kind[kind] = now

    def run():
        try:
            work()
        except Exception as ex:
            _say(T('error', label, str(ex)))
        finally:
            with _lock:
                _running.discard(key)

    threading.Thread(target=run, name='TrQuickAction-' + key, daemon=True).start()

# --------------------------------------------------------------------------------------------------------------------
# The work (worker threads only: never QtBind here)

_X2 = 'RSBot.Players.X2hh'


def _x2_state():
    try:
        v = _prop(_X2, 'S69_Active')
        return None if v is None else bool(v)
    except Exception:
        return None


# S69 (2026-12-24, a player: "Thêm thời gian x2HH còn bao nhiêu phút"): the time left the server gave with the last
# X2HH status (0x3206), counted down by the bot (X2hh.S69_SecondsLeft, the same number as the Manager's X2HH column).
# -1 = no status in this login: nothing is shown.
def _x2_left():
    try:
        return int(_call(_X2, 'S69_SecondsLeft'))
    except Exception:
        return -1


# S69 (2026-12-24, user): the EXP time of X2HH ("bàn tay vàng bạc"), as the server last sent it (login, teleport, X2HH on /
# off); the game counts it down while fighting, the bot does not guess. Old Silkbot without X2hh.S69_ExpTime: service time.
def _x2_exp():
    try:
        # S69 (2026-12-24): a 4th part "1" = counted down by the bot while fighting since the server's last packet
        parts = str(_call(_X2, 'S69_ExpTime') or '').split('|')
        if len(parts) >= 3:
            return int(parts[0]) // 60, int(parts[1]) // 60, parts[2], len(parts) > 3 and parts[3] == '1'
    except Exception:
        pass
    return None


def _x2_text(word, seconds):
    exp = _x2_exp()
    if exp is not None:
        today, yesterday, at, guessed = exp
        return T('x2_exp_guess' if guessed else 'x2_exp', word, today + yesterday, yesterday, today, at)
    if seconds < 0:
        return word
    if seconds == 0:
        return T('x2_expired', word)
    minutes = seconds // 60
    if minutes >= 24 * 60:
        left = T('x2_days', minutes // (24 * 60), minutes % (24 * 60) // 60)
    elif minutes >= 60:
        left = T('x2_hours', minutes // 60, minutes % 60)
    else:
        left = T('x2_minutes', max(1, minutes))
    return T('x2_left', word, left)


def _x2(on):
    word = T('x2_on' if on else 'x2_off')
    r = str(_call(_X2, 'S69_ByHand', on))
    if r == 'unknown':
        _say(T('x2_unknown_log'))
        return
    if r == 'already':
        _say(T('x2_already', word))
        return
    if r.startswith('wait:'):
        _say(T('x2_wait', r[5:]))
        return
    _say(T('x2_sent', word))
    end = time.time() + X2HH_S
    while time.time() < end:
        time.sleep(0.5)
        if _x2_state() == on:
            _say(T('x2_done', word))
            return
    _say(T('x2_nodone'))


def _alive(p, label):
    if str(p.State.LifeState) != 'Alive':
        _say(T('dead', label))
        return False
    return True


def _mount():
    p = _player()
    if p is None or not _alive(p, T('mount')):
        return
    if p.HasActiveVehicle:
        _say(T('riding', T('mount')))
        return
    _say(T('mount_ok') if p.SummonVehicle() else T('mount_no'))


def _dismount():
    p = _player()
    if p is None:
        return
    v = p.Vehicle
    if v is None:
        _say(T('dismount_none'))
        return
    v.Dismount()
    _say(T('dismount_ok'))


def _ride_fellow():
    p = _player()
    if p is None or not _alive(p, T('ridefellow')):
        return
    f = p.Fellow
    if f is None:
        _say(T('fellow_none'))
        return
    if p.HasActiveVehicle:
        _say(T('riding', T('ridefellow')))
        return
    d = float(f.Position.DistanceTo(p.Position))
    if d > 5.0:
        _say(T('fellow_far', int(d)))
        return
    f.Mount()
    _say(T('fellow_ride_ok'))


def _scroll_ok(p, label):
    if not _alive(p, label):
        return False
    if str(p.State.ScrollState) != 'Cancel':
        _say(T('scrolling', label))
        return False
    return True


def _in_town(p):
    try:
        return bool(_comp.S69_Towns.InTown(p.Position))
    except Exception:
        return False


def _return_scroll():
    label = T('returnscroll')
    p = _player()
    if p is None or not _scroll_ok(p, label):
        return
    if _in_town(p):
        _say(T('intown'))
        return
    if not _has_type(p, 3, 3, 3, 1):
        _say(T('noscroll', label))
        return
    _say(T('scroll_ok', label) if p.UseReturnScroll() else T('scroll_refused', label))


def _has_type(p, a, b, c, d):
    return _item_type(p, a, b, c, d) is not None


def _item_type(p, a, b, c, d):
    try:
        for item in p.Inventory:
            r = item.Record
            if r is not None and int(item.Slot) >= 13 and (int(r.TypeID1), int(r.TypeID2), int(r.TypeID3), int(r.TypeID4)) == (a, b, c, d):
                return item
    except Exception:
        pass
    return None


def _reverse(destination, label):
    p = _player()
    if p is None or not _scroll_ok(p, label):
        return
    item = _item_type(p, 3, 3, 3, 3)
    if item is None:
        _say(T('noscroll', label))
        return
    _say(T('scroll_ok', label) if item.UseTo(destination) else T('scroll_refused', label))


def _reverse_member(member):
    label = T('rev_member')
    p = _player()
    if p is None or not _scroll_ok(p, label):
        return
    if _item_type(p, 3, 3, 3, 3) is None:
        _say(T('noscroll', label))
        return
    ok = reverse_return(2, member)  # the phBot layer's, recorded on VTC (0x759F + 0x704C ... 08 <JID> 02 <slot>)
    _say(T('rev_member_ok', member) if ok else T('rev_member_no', member))


def _pet_item(p, kind_d):
    try:
        for item in p.Inventory:
            r = item.Record
            if r is None or int(item.Slot) < 13:
                continue
            if (int(r.TypeID1), int(r.TypeID2), int(r.TypeID3), int(r.TypeID4)) != (3, 2, 1, kind_d):
                continue
            state = str(item.State)
            if state in ('Summoned', 'Dead'):
                continue
            return item
    except Exception:
        pass
    return None


def _pet(kind_d, label_on, label_off):
    p = _player()
    if p is None:
        return
    pet = p.Growth if kind_d == 1 else p.Fellow
    if pet is not None:
        if kind_d == 3:
            # VTC (recorded 2026-11-20): a fellow is put away with 0x7116 uid; the growth pet with upstream's Terminate
            inject_joymax(0x7116, (int(pet.UniqueId) & 0xFFFFFFFF).to_bytes(4, 'little'), False)
        else:
            pet.Terminate()
        _say(T('pet_off', label_off))
        return
    if not _alive(p, label_on):
        return
    item = _pet_item(p, kind_d)
    if item is None:
        _say(T('pet_none_item', label_on))
        return
    _say(T('pet_used', label_on) if item.Use() else T('scroll_refused', label_on))


def _spirit():
    r = str(_call('RSBot.Protection.Components.Player.S69_SpiritHandler', 'S69_CastByHand'))
    if r.startswith('on:'):
        _say(T('spirit_on', r[3:]))
        return
    parts = r.split(':', 2)
    word = parts[1] if len(parts) > 1 else r
    detail = parts[2] if len(parts) > 2 else ''
    vi, en = _SPIRIT_WHY.get(word, (r, r))
    text = vi if _vn() else en
    if '%s' in text:
        text = text % detail
    _say(T('spirit_no', text))

# --------------------------------------------------------------------------------------------------------------------
# Window

gui = QtBind.init(__name__, name)
OFF = -2000  # a widget moved here is hidden (QtBind has no setVisible)

lblX2 = QtBind.createLabel(gui, T('x2hh'), 10, 14)
btnX2On = QtBind.createButton(gui, 'x2_on_clicked', T('on'), 100, 10)
btnX2Off = QtBind.createButton(gui, 'x2_off_clicked', T('off'), 190, 10)
# a label is sized once: this one takes the longest state line
lblX2State = QtBind.createLabel(gui, '<table width="480"><tr><td>%s</td></tr></table>' % T('x2_unknown'), 285, 14)

lblHorse = QtBind.createLabel(gui, T('horse'), 10, 49)
btnMount = QtBind.createButton(gui, 'mount_clicked', T('mount'), 100, 45)
btnDismount = QtBind.createButton(gui, 'dismount_clicked', T('dismount'), OFF, 45)
btnRideFellow = QtBind.createButton(gui, 'ride_fellow_clicked', T('ridefellow'), 190, 45)

lblTown = QtBind.createLabel(gui, T('town'), 10, 84)
btnReturn = QtBind.createButton(gui, 'return_clicked', T('returnscroll'), 100, 80)

lblRev = QtBind.createLabel(gui, T('reverse'), 10, 119)
btnRevReturn = QtBind.createButton(gui, 'rev_return_clicked', T('rev_return'), 100, 115)
btnRevDeath = QtBind.createButton(gui, 'rev_death_clicked', T('rev_death'), 215, 115)
cmbMember = QtBind.createCombobox(gui, 320, 116, 160, 22)
btnRevMember = QtBind.createButton(gui, 'rev_member_clicked', T('rev_member'), 490, 115)

lblPet = QtBind.createLabel(gui, T('pet'), 10, 154)
btnGrowth = QtBind.createButton(gui, 'growth_clicked', T('growth_off'), 100, 150)
btnFellow = QtBind.createButton(gui, 'fellow_clicked', T('fellow_off'), 250, 150)

lblSpirit = QtBind.createLabel(gui, T('spirit'), 10, 189)
btnSpirit = QtBind.createButton(gui, 'spirit_clicked', T('spirit_cast'), 100, 185)

lblLog = QtBind.createLabel(gui, T('log'), 10, 224)
QtBind.setToolTip(gui, lblLog, T('log_tip'))
lstLog = QtBind.createList(gui, 10, 248, 750, 170)

_shown = {}     # widget -> (x, y) where it is shown now
_texts = {}     # widget -> text set last
_enabled = {}   # widget -> enabled set last
_members = []   # party member names in the combo


def _place(widget, x, y):
    if _shown.get(widget) != (x, y):
        _shown[widget] = (x, y)
        QtBind.move(gui, widget, x, y)


def _text(widget, text):
    if _texts.get(widget) != text:
        _texts[widget] = text
        QtBind.setText(gui, widget, text)


def _enable(widget, on):
    on = bool(on)
    if _enabled.get(widget) != on:
        _enabled[widget] = on
        QtBind.setEnabled(gui, widget, on)


_text(btnGrowth, T('growth_on'))
_text(btnFellow, T('fellow_on'))

# --------------------------------------------------------------------------------------------------------------------
# Buttons (window thread)


def x2_on_clicked():
    _press('x2on', T('on'), lambda: _x2(True), 'x2hh', X2HH_S)


def x2_off_clicked():
    _press('x2off', T('off'), lambda: _x2(False), 'x2hh', X2HH_S)


def mount_clicked():
    _press('mount', T('mount'), _mount)


def dismount_clicked():
    _press('dismount', T('dismount'), _dismount)


def ride_fellow_clicked():
    _press('ridefellow', T('ridefellow'), _ride_fellow)


def return_clicked():
    _press('return', T('returnscroll'), _return_scroll)


def rev_return_clicked():
    _press('revreturn', T('rev_return'), lambda: _reverse(2, T('rev_return')))


def rev_death_clicked():
    _press('revdeath', T('rev_death'), lambda: _reverse(3, T('rev_death')))


def rev_member_clicked():
    member = str(QtBind.text(gui, cmbMember) or '').strip()
    if not member:
        _say(T('nomember'))
        return
    _press('revmember', T('rev_member'), lambda: _reverse_member(member))


def growth_clicked():
    _press('growth', T('growth_on'), lambda: _pet(1, T('growth_on'), T('growth_off')), 'growth', PET_S)


def fellow_clicked():
    _press('fellow', T('fellow_on'), lambda: _pet(3, T('fellow_on'), T('fellow_off')), 'fellow', PET_S)


def spirit_clicked():
    _press('spirit', T('spirit_cast'), _spirit)

# --------------------------------------------------------------------------------------------------------------------
# event_loop: the window follows the game (every 500 ms, Silkbot's call)

_BUTTONS = []


def _all_buttons():
    return [btnX2On, btnX2Off, btnMount, btnDismount, btnRideFellow, btnReturn, btnRevReturn, btnRevDeath,
            btnRevMember, btnGrowth, btnFellow, btnSpirit]


def _drain_log():
    with _lock:
        lines = list(_pending)
        del _pending[:]
    for line in lines:
        QtBind.append(gui, lstLog, line)
    if lines:
        items = QtBind.getItems(gui, lstLog)
        while len(items) > 100:
            QtBind.removeAt(gui, lstLog, 0)
            items = items[1:]


def _party_names(p):
    names = []
    try:
        party = _core.Game.Party
        if party is not None and bool(party.IsInParty):
            for m in party.Members:
                n = str(m.Name)
                if n and n.lower() != str(p.Name).lower():
                    names.append(n)
    except Exception:
        pass
    return names


def _spirit_worn():
    try:
        return _comp.S69_Spirit.Worn() is not None
    except Exception:
        return False


def event_loop():
    _drain_log()
    p = _player()
    now = time.time()
    if p is None:
        for b in _all_buttons():
            _enable(b, False)
        _text(lblX2State, T('x2_unknown'))
        return

    locked = _minute_left(now) > 0

    def ok(key, extra=True):
        return extra and not locked and now - _last_press.get(key, 0.0) >= PER_BUTTON_S and key not in _running

    x2 = _x2_state()
    x2_gap = now - _last_kind.get('x2hh', 0.0) >= X2HH_S
    _text(lblX2State, T('x2_unknown') if x2 is None else _x2_text(T('x2_on') if x2 else T('x2_off'), _x2_left()))
    _enable(btnX2On, ok('x2on', x2 is False and x2_gap))
    _enable(btnX2Off, ok('x2off', x2 is True and x2_gap))

    riding = bool(p.HasActiveVehicle)
    if riding:
        _place(btnMount, OFF, 45)
        _place(btnDismount, 100, 45)
    else:
        _place(btnDismount, OFF, 45)
        _place(btnMount, 100, 45)
    _enable(btnDismount, ok('dismount'))
    _enable(btnMount, ok('mount', _has_type(p, 3, 3, 3, 2)))
    _enable(btnRideFellow, ok('ridefellow', p.Fellow is not None and not riding))

    _enable(btnReturn, ok('return', _has_type(p, 3, 3, 3, 1) and not _in_town(p)))
    has_reverse = _has_type(p, 3, 3, 3, 3)
    _enable(btnRevReturn, ok('revreturn', has_reverse))
    _enable(btnRevDeath, ok('revdeath', has_reverse))

    names = _party_names(p)
    if names != _members:
        current = str(QtBind.text(gui, cmbMember) or '')
        QtBind.clear(gui, cmbMember)
        for n in names:
            QtBind.append(gui, cmbMember, n)
        _members[:] = names
        if current in names:
            QtBind.setIndex(gui, cmbMember, names.index(current))
        elif names:
            QtBind.setIndex(gui, cmbMember, 0)
    _enable(btnRevMember, ok('revmember', has_reverse and len(names) > 0))

    pet_gap = lambda kind: now - _last_kind.get(kind, 0.0) >= PET_S
    _text(btnGrowth, T('growth_off') if p.Growth is not None else T('growth_on'))
    _text(btnFellow, T('fellow_off') if p.Fellow is not None else T('fellow_on'))
    _enable(btnGrowth, ok('growth', pet_gap('growth')))
    _enable(btnFellow, ok('fellow', pet_gap('fellow')))

    _enable(btnSpirit, ok('spirit', _spirit_worn()))


log('Plugin: ' + name + ' v' + str(version) + ' successfully loaded')
# silkbot-seal: k2 jYtvarlDtjXpQ3W4_yoZ4c71J9OBQcPlurRgGNE04sFah3Zlcz8YAUwDw4f6J7reu-uFbzO9qPbDLbHTMyzPcg
