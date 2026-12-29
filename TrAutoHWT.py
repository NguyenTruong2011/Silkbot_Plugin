# Name: TrAutoHWT
# Description: Automates repeatable solo and party HWT runs from entry through dungeon completion, exit, and final return to normal botting.
# Author: Silkbot
# Version: 1.2
#
# Silkbot edition of the phBot plugin 'FAutoHWT' (FAutoHWT.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the settings save themselves 1 s after the last change, one file per character (no Save button).
# The old file (Servers\<server>\<character>.json) is read while there is no new one.
# 1.2 (S69, 2026-12-26): the page in Vietnamese and laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrAutoHWT'

# -*- coding: utf-8 -*-
from phBot import *
import QtBind


# ---- Silkbot page v1: begin (the same block in every plugin that has it; source: scripts/plugin-page.py) ----
# S69 (2026-12-26, user): the plugin's code keeps working with its own English words (it compares them, saves them);
# only what the player sees is Vietnamese. {} in a text stands for a changing part. Pictures that Silkbot draws as an
# empty box and the author's own title colours are left out (green / orange / red states stay), and a widget "parked" far
# to the right goes to the left instead (no scroll bar).
import html as _pg_html
import re as _pg_re


class SilkbotPage:
    OFF = -3000
    PICTURES = _pg_re.compile('[\U00010000-\U0010ffff\u21a9\u21ba\u21bb\u2300-\u23ff\u2500-\u2712\u2715-\u27bf\u2b00-\u2bff\ufe0f]+')
    COLOURS = _pg_re.compile(r'\s*color="#(5b57e0|2b3038|9aa0ac|6b7280|6f7782|6976c9)"', _pg_re.I)
    PREFIX = _pg_re.compile(r'(\[\d\d:\d\d:\d\d\]\s+|\d\d:\d\d:\d\d\s+|\[\w+\]\s+|Plugin: )(\S.*)', _pg_re.S)

    def __init__(self, qt, texts):
        self._qt, self._texts, self._shapes = qt, {}, []
        self._seen, self._was, self._at, self._under = {}, {}, {}, None
        for key, value in texts.items():
            if '{}' in key:
                shape = '(.*?)'.join(_pg_re.escape(part) for part in key.split('{}'))
                self._shapes.append((len(key), _pg_re.compile(shape, _pg_re.S), value.split('{}')))
            else:
                self._texts[key] = value
        self._shapes.sort(key=lambda shape: -shape[0])

    def __getattr__(self, name):
        return getattr(self._qt, name)

    # texts
    def vi(self, text):
        text = str(text)
        if text not in self._seen:
            if len(self._seen) > 2000:
                self._seen.clear()
            if _pg_re.match(r'\s*<(table|font|b)\b', text):
                parts = _pg_re.split(r'(<[^>]+>)', text)
                for i in range(0, len(parts), 2):
                    if parts[i].strip():
                        core = _pg_html.escape(self._line(_pg_html.unescape(parts[i])), quote=False)
                        parts[i] = (' ' if parts[i][0] == ' ' else '') + core + (' ' if parts[i][-1] == ' ' else '')
                self._seen[text] = self.COLOURS.sub('', ''.join(parts))
            else:
                self._seen[text] = self._line(text)
        return self._seen[text]

    def _line(self, text, depth=0):
        plain = self.PICTURES.sub('', text)
        core = ' '.join(plain.split())
        if core in self._texts:
            return self._texts[core]
        if depth < 4 and any(c.isalpha() for c in core):
            for _, shape, value in self._shapes:
                found = shape.fullmatch(core)
                if found:
                    line = value[0]
                    for part, after in zip(found.groups(), value[1:]):
                        line += self._line(part, depth + 1) + after
                    return line
            found = self.PREFIX.fullmatch(plain.strip())
            if found:
                return found.group(1) + self._line(found.group(2), depth + 1)
        return plain.strip() or text.strip()

    def logger(self, log):
        return lambda text: log(self.vi(text))

    def _shown(self, widget, text):
        shown = self.vi(text)
        was = self._was.setdefault(widget, {})
        if widget.kind not in ('list', 'combo') or len(was) > 5000:
            was.clear()
        was[shown] = str(text)
        return shown

    def _word(self, widget, shown):
        return self._was.get(widget, {}).get(shown, shown)

    # places
    def _x(self, x):
        return self.OFF if x >= 900 else x

    def _made(self, widget, x, y):
        self._at[widget] = (self._x(x), y)
        return widget

    def move(self, gui, widget, x, y):
        self._at[widget] = (self._x(x), y)
        if self._under is None or widget not in self._under:
            self._qt.move(gui, widget, self._x(x), y)

    def cover(self, gui, page):
        """A page of its own on top of the plugin's page: everything that is not in `page` is parked."""
        self._under = {w for w in self._at if w not in set(page)}
        for widget in self._under:
            self._qt.move(gui, widget, self.OFF, self._at[widget][1])

    def uncover(self, gui):
        under, self._under = self._under or (), None
        for widget in under:
            self._qt.move(gui, widget, *self._at[widget])

    # widgets
    def createLabel(self, gui, text, x, y, width=None, lines=1):
        """width = the room of a label whose text changes (Silkbot sizes a label only once, by its first text),
        lines = how many lines that text may take."""
        if not width:
            return self._made(self._qt.createLabel(gui, self.vi(text), self._x(x), y), x, y)
        room = '<table width="%d"><tr><td>%s</td></tr></table>' % (width, '<br>'.join(['x'] * lines))
        label = self._made(self._qt.createLabel(gui, room, self._x(x), y), x, y)
        self.setText(gui, label, text)
        return label

    def createButton(self, gui, function, text, x, y):
        return self._made(self._qt.createButton(gui, function, self.vi(text), self._x(x), y), x, y)

    def createCheckBox(self, gui, function, text, x, y):
        return self._made(self._qt.createCheckBox(gui, function, self.vi(text), self._x(x), y), x, y)

    def createLineEdit(self, gui, text, x, y, *size):
        return self._made(self._qt.createLineEdit(gui, text, self._x(x), y, *size), x, y)

    def createCombobox(self, gui, x, y, *size):
        return self._made(self._qt.createCombobox(gui, self._x(x), y, *size), x, y)

    def createList(self, gui, x, y, *size):
        return self._made(self._qt.createList(gui, self._x(x), y, *size), x, y)

    def setText(self, gui, widget, text):
        shown = text if widget.kind == 'edit' else self._shown(widget, text)
        if widget.kind in ('edit', 'combo', 'list') or shown != widget.value:
            self._qt.setText(gui, widget, shown)

    def text(self, gui, widget):
        return self._word(widget, self._qt.text(gui, widget))

    def append(self, gui, widget, text):
        self._qt.append(gui, widget, self._shown(widget, text))

    def clear(self, gui, widget):
        self._was.pop(widget, None)
        self._qt.clear(gui, widget)

    def getItems(self, gui, widget):
        return [self._word(widget, item) for item in self._qt.getItems(gui, widget)]

    def remove(self, gui, widget, text):
        self._qt.remove(gui, widget, self.vi(text))
# ---- Silkbot page v1: end ----


# What the player sees, in Vietnamese ({} = a changing part)
_VI = {
    'HWT flow': 'Đi HWT tự động',
    'Schedule and Profiles': 'Hẹn giờ, profile',
    'Gate Setup': 'Quay lại',
    'RUN MODE AND LEADER': 'CÁCH CHẠY',
    'Armed (accept leader start)': 'Sẵn sàng (trưởng nhóm gọi thì chạy theo)',
    'Party Leader': 'Trưởng nhóm',
    'Party Member': 'Thành viên',
    'Solo': 'Đi một mình',
    'Leader name': 'Tên trưởng nhóm',
    'GATE ROUTE': 'ĐƯỜNG TỚI CỔNG',
    'Refresh': 'Làm mới',
    'Timeout': 'Chờ tối đa',
    'sec': 'giây',
    'Party stable': 'Đủ người trong',
    'EXPECTED MEMBERS': 'THÀNH VIÊN CẦN CÓ',
    'Add': 'Thêm',
    'Remove': 'Bỏ',
    'Import Auto Party': 'Lấy từ danh sách tự mời PT',
    'Max distance': 'Cách trưởng nhóm tối đa',
    'Leader Start': 'Bắt đầu',
    'Start From Gate': 'Bắt đầu từ cổng',
    'Stop': 'Dừng',
    'Gate:': 'Ở cổng:',
    'Inside:': 'Bên trong:',
    'Party:': 'Tổ đội:',
    'Run:': 'Lượt:',
    'PROFILES': 'PROFILE',
    'Slot profile': 'Profile thường',
    'HWT profile': 'Profile HWT',
    'Custom HWT route': 'Đường trong HWT',
    'Custom return route': 'Đường quay lại',
    'HWT ENTRY': 'VÀO HWT',
    'Runs': 'Số lượt',
    'Difficulty': 'Độ khó',
    'Language': 'Tiếng của game',
    'Start bot after HWT completion': 'Xong HWT thì Start Bot',
    'SCHEDULE': 'HẸN GIỜ',
    'Mode': 'Kiểu',
    'Time': 'Giờ',
    'Tolerance': 'Lệch tối đa',
    'min': 'phút',
    'One-time date': 'Ngày',
    'Selected days': 'Các ngày chọn',
    'Next:': 'Lần tới:',
    'Last key:': 'Lần trước:',
    'Beginner': 'Dễ',
    'Intermediate': 'Vừa',
    'Advanced': 'Khó',
    'Auto': 'Tự nhận',
    'English': 'Tiếng Anh',
    'Turkish': 'Tiếng Thổ Nhĩ Kỳ',
    'Disabled': 'Tắt',
    'Daily': 'Mỗi ngày',
    'One time': 'Một lần',
    'Mon': 'T2',
    'Tue': 'T3',
    'Wed': 'T4',
    'Thu': 'T5',
    'Fri': 'T6',
    'Sat': 'T7',
    'Sun': 'CN',
    'Keep current': 'Giữ nguyên',
    '-- Built-in gate path (default) --': '-- Đường có sẵn tới cổng --',
    '-- Built-in HWT route (default) --': '-- Đường HWT có sẵn --',
    '-- Built-in gate return (default) --': '-- Đường về cổng có sẵn --',
    'IDLE': 'ĐANG NGHỈ',
    'TRAVEL_PROFILE': 'ĐỔI PROFILE',
    'TRAVELING': 'ĐANG TỚI CỔNG',
    'GATE_PROFILE': 'ĐỔI PROFILE HWT',
    'GATE_READY': 'ĐÃ TỚI CỔNG',
    'WAITING_PARTY': 'CHỜ TỔ ĐỘI',
    'LEADER_ENTERING': 'TRƯỞNG NHÓM ĐANG VÀO',
    'MEMBER_ENTERING': 'THÀNH VIÊN ĐANG VÀO',
    'WAITING_INSIDE': 'CHỜ ĐỦ NGƯỜI BÊN TRONG',
    'TRACE_WAIT': 'CHỜ TRACE',
    'RUNNING_HWT': 'ĐANG ĐI HWT',
    'SCRIPT_FINISHED': 'SCRIPT ĐÃ XONG',
    'WAITING_DUNGEON': 'CHỜ XONG HWT',
    'LEADER_EXITING': 'TRƯỞNG NHÓM ĐANG RA',
    'WAITING_EXIT': 'CHỜ RA NGOÀI',
    'RETURNING_GATE': 'ĐANG QUAY LẠI CỔNG',
    'FINALIZING': 'ĐANG KẾT THÚC',
    'COMPLETE': 'ĐÃ XONG',
    'FAILED': 'LỖI',
    '{} - {}': '{} - {}',
    'Ready': 'Sẵn sàng',
    'No teleport command for {}/{}': 'Chưa có lệnh dịch chuyển cho {}/{}',
    'No exit command for {}/{}': 'Chưa có lệnh ra cho {}/{}',
    'Turkish Advanced teleport text is not configured': 'Chưa có lệnh vào mức Khó bằng tiếng Thổ Nhĩ Kỳ',
    'Turkish Advanced exit text is not configured': 'Chưa có lệnh ra mức Khó bằng tiếng Thổ Nhĩ Kỳ',
    'phBot could not start the HWT teleport command': 'Không chạy được lệnh vào HWT',
    'Entering HWT {} ({})': 'Đang vào HWT mức {} ({})',
    'Inside region {}; waiting for party': 'Đã vào vùng {}, chờ tổ đội',
    'Region {}; waiting for gate region {}': 'Đang ở vùng {}, chờ tới vùng cổng {}',
    'Gate NPC not visible': 'Chưa thấy NPC cổng',
    'Gate NPC is {} units away': 'NPC cổng còn cách {} m',
    'Gate confirmed (NPC {} units)': 'Đã tới cổng (NPC cách {} m)',
    'Gate confirmed': 'Đã tới cổng',
    'Gate validation error: {}': 'Lỗi khi xem cổng: {}',
    'Select a valid gate script': 'Hãy chọn script tới cổng',
    'Waiting for phBot pathfinder; retrying shortly': 'Chờ tìm đường, lát nữa thử lại',
    'No phBot path to gate from current location: {}': 'Không tìm được đường tới cổng từ chỗ này: {}',
    'Invalid phBot gate path result: {}': 'Đường tới cổng không dùng được: {}',
    'Built-in phBot gate path': 'đường có sẵn tới cổng',
    'Gate script is empty': 'Script tới cổng đang trống',
    'phBot could not start the gate script': 'Không chạy được script tới cổng',
    'Running city-to-gate route: {}': 'Đang đi tới cổng: {}',
    'Gate script error: {}': 'Lỗi script tới cổng: {}',
    'Select a valid HWT inside script': 'Hãy chọn script đi trong HWT',
    'Built-in {} route': 'đường {} có sẵn',
    'No built-in HWT route for {}; select a custom script': 'Chưa có đường HWT cho mức {}, hãy chọn script riêng',
    'phBot could not start the HWT inside script': 'Không chạy được script trong HWT',
    'Running HWT script: {}': 'Đang chạy script HWT: {}',
    'HWT inside script error: {}': 'Lỗi script trong HWT: {}',
    'Select a valid leader return script': 'Hãy chọn script quay lại cổng',
    'phBot could not generate the built-in return route': 'Không tạo được đường quay lại cổng',
    'Built-in gate return path': 'đường quay lại cổng có sẵn',
    'Already at HWT gate': 'Đang ở cổng HWT rồi',
    'Built-in return route is empty; {}': 'Đường quay lại đang trống: {}',
    'Leader return script could not be started': 'Không chạy được script quay lại cổng',
    'Leader returning to HWT gate: {}': 'Trưởng nhóm đang quay lại cổng: {}',
    'Leader return script error: {}': 'Lỗi script quay lại cổng: {}',
    'Select a Slot Profile for final completion': 'Hãy chọn Profile thường để dùng khi xong',
    'Could not switch to Slot Profile': 'Không đổi được sang Profile thường',
    'Loading Slot Profile': 'Đang đổi sang Profile thường',
    '{}; waiting outside while party continues': '{}, chờ bên ngoài trong khi tổ đội đi tiếp',
    '{}; exiting HWT safely': '{}, đang ra khỏi HWT',
    'Could not switch to profile: {}': 'Không đổi được sang profile: {}',
    'Switching to slot profile': 'Đang đổi sang Profile thường',
    'Switching to HWT profile': 'Đang đổi sang Profile HWT',
    '{}; preparing solo entry': '{}, chuẩn bị vào một mình',
    '{}; waiting for members and Auto Party': '{}, chờ thành viên và tổ đội',
    '{}; waiting for Auto Party': '{}, chờ vào tổ đội',
    'Settings loaded': 'Đã nạp cài đặt',
    '{} phBot profile(s) found': 'Thấy {} profile',
    'No phBot profiles found for this character': 'Không thấy profile nào của nhân vật này',
    'Auto Party import is available on the leader': 'Chỉ trưởng nhóm lấy được danh sách này',
    'Imported {} Auto Party member(s)': 'Đã lấy {} thành viên',
    'Auto Party import failed': 'Không lấy được danh sách tự mời PT',
    '{} gate script(s) found': 'Thấy {} script tới cổng',
    'Only Party Leader or Solo can start': 'Chỉ Trưởng nhóm hoặc Đi một mình mới bấm bắt đầu được',
    'Leader name must match this character': 'Tên trưởng nhóm phải là nhân vật này',
    'Add at least one party member': 'Hãy thêm ít nhất một thành viên',
    'No built-in route for {}; select an HWT script': 'Chưa có đường cho mức {}, hãy chọn script HWT',
    'Select a Slot Profile': 'Hãy chọn Profile thường',
    'A gate run is already active': 'Đang chạy rồi',
    'Start From Gate rejected: {}': 'Không bắt đầu từ cổng được: {}',
    'Stopped manually': 'Bạn đã dừng',
    'Script ended; {}': 'Script đã xong, {}',
    'Leader route finished; preparing exit': 'Trưởng nhóm đi xong, chuẩn bị ra',
    'Unsupported start mode: {}': 'Cách bắt đầu không đúng: {}',
    'Invalid ENTER protocol data': 'Tin gọi vào HWT không đúng',
    'Unsupported ENTER protocol data': 'Tin gọi vào HWT không đúng',
    'Waiting 8 sec for FControl entry': 'Chờ 8 giây để vào cùng trưởng nhóm',
    'Following leader inside HWT': 'Đang theo trưởng nhóm trong HWT',
    'Waiting to leave party and return outside': 'Chờ rời tổ đội để ra ngoài',
    'Next run gate check failed: {}': 'Không bắt đầu được lượt tới: {}',
    'HWT entry could not be confirmed': 'Không xác nhận được là đã vào HWT',
    '{}; continuing with entered members': '{}, đi tiếp với người đã vào',
    'HWT entry stopped by leader': 'Trưởng nhóm dừng việc vào HWT',
    '{}; waiting to return outside': '{}, chờ ra ngoài',
    'HWT entry stopped': 'Đã dừng việc vào HWT',
    'Leader aborted the gate run': 'Trưởng nhóm đã hủy',
    'HWT entry limit reached': 'Đã hết lượt vào HWT',
    'Roster mismatch · missing={} extra={}': 'Tổ đội chưa đúng · thiếu: {} thừa: {}',
    'Wrong party leader: {}': 'Sai chủ tổ đội: {}',
    'unknown': 'không rõ',
    'Configured leader is missing': 'Chưa thấy trưởng nhóm',
    'Leader is outside the HWT gate region': 'Trưởng nhóm chưa ở vùng cổng HWT',
    '{} is in region {}': '{} đang ở vùng {}',
    '{} is not visible near the leader': 'Chưa thấy {} ở gần trưởng nhóm',
    '{} is {} units from leader': '{} cách trưởng nhóm {} m',
    'Leader, roster, region, visibility and distance verified': 'Đã đủ người ở cổng',
    'Inside roster mismatch': 'Bên trong chưa đủ người',
    'Wrong party leader inside HWT': 'Sai chủ tổ đội trong HWT',
    '{} is not in inside region {}': '{} chưa vào vùng {}',
    '{} is not visible inside HWT': 'Chưa thấy {} trong HWT',
    'Inside roster, leader, region and visibility verified': 'Đã đủ người bên trong',
    'Invalid time': 'Giờ không đúng',
    'Invalid date': 'Ngày không đúng',
    'No selected day': 'Chưa chọn ngày',
    'Slot profile switch timed out: {}': 'Đổi Profile thường quá lâu: {}',
    'HWT profile switch timed out: {}': 'Đổi Profile HWT quá lâu: {}',
    'Solo gate verified': 'Đã tới cổng',
    'Party verified; checking {} sec stability': 'Đủ người, chờ {} giây cho chắc',
    'Waiting for gate confirmations': 'Chờ mọi người báo đã tới cổng',
    'Leader inside region {}; waiting for members': 'Trưởng nhóm đã vào vùng {}, chờ thành viên',
    'Solo inside region verified': 'Đã vào trong HWT',
    'Inside party verified; checking {} sec stability': 'Đủ người bên trong, chờ {} giây cho chắc',
    'FControl trace command could not be sent': 'Không gửi được lệnh trace',
    'Trace sent; starting HWT scripts in 10 sec': 'Đã gọi trace, 10 giây nữa chạy script HWT',
    'Waiting for inside confirmations': 'Chờ mọi người báo đã vào',
    'Leader exit teleport could not be started': 'Không chạy được lệnh ra khỏi HWT',
    'Leader exiting HWT ({})': 'Trưởng nhóm đang ra khỏi HWT ({})',
    '{}; waiting for members outside': '{}, chờ thành viên ra ngoài',
    'Final run; waiting for members outside': 'Lượt cuối, chờ thành viên ra ngoài',
    'Leader at gate; waiting for members outside': 'Trưởng nhóm đã ở cổng, chờ thành viên ra ngoài',
    'Leader next-run gate check failed: {}': 'Trưởng nhóm không bắt đầu được lượt tới: {}',
    'Return Scroll could not be used': 'Không dùng được cuộn về thành',
    'Return Scroll used; waiting for town': 'Đã dùng cuộn về thành, chờ về tới thành',
    'HWT cycle complete: {}/{}': 'Đã xong HWT: {}/{} lượt',
    'Slot Profile switch timed out after HWT': 'Đổi Profile thường sau HWT quá lâu',
    'HWT entry timed out after 120 sec': 'Quá 120 giây chưa vào được HWT',
    'Entry timeout; continuing with entered members': 'Chờ quá lâu, đi tiếp với người đã vào',
    'HWT entry timed out': 'Vào HWT quá lâu',
    'HWT trace/script start timed out': 'Chờ trace / script HWT quá lâu',
    'Dungeon completion synchronization timed out': 'Chờ báo xong HWT quá lâu',
    'Final Slot Profile/Return Scroll timed out': 'Đổi profile / dùng cuộn về thành quá lâu',
    'Gate assembly timed out': 'Chờ tập trung ở cổng quá lâu',
    'Disconnected': 'Mất kết nối',
    'HWT script ended without FHWTG_DUNGEON_COMPLETE': 'Script HWT hết mà chưa có lệnh báo xong (FHWTG_DUNGEON_COMPLETE)',
    'Prepare acknowledged by {}': '{} đã sẵn sàng',
    'Assembly check: {}': 'Kiểm tra ở cổng: {}',
    'Inside check: {}': 'Kiểm tra bên trong: {}',
    'Script refresh error: {}': 'Lỗi khi đọc danh sách script: {}',
    'Auto Party import error: {}': 'Lỗi khi lấy danh sách tự mời PT: {}',
    'Active phBot profile JSON was not found': 'không thấy file cài đặt của profile đang dùng',
    'The active profile has no Auto Party invite list': 'profile đang dùng không có danh sách tự mời PT',
}
QtBind = SilkbotPage(QtBind, _VI)
log = QtBind.logger(log)

import phBotChat
import datetime
import json
import os
import time
import webbrowser


pName = 'FAutoHWT'
pVersion = '1.2'
LEGACY_PLUGIN_NAME = 'FHWTGate'
DISCORD_URL = ''

CHAT_PRIVATE = 2
PROTOCOL = '#FHWTG'
PROTOCOL_VERSION = '6'

GATE_REGION = 19019
GATE_SERVERNAME = 'GATE_TOMB_GATE_IN'
GATE_MODEL = 25593
GATE_PATH_TARGET = (-11375.0, -3277.0, 570.0)
DEFAULT_GATE_DISTANCE = 50.0
PREPARE_RETRY_SECONDS = 4.0
PREPARE_MAX_ATTEMPTS = 3
ENTRY_TIMEOUT_SECONDS = 120
FCONTROL_ENTRY_GRACE_SECONDS = 8.0
TRACE_WAIT_SECONDS = 10.0
EXIT_TIMEOUT_SECONDS = 120.0
FINALIZE_TIMEOUT_SECONDS = 90.0
DEBUG_ENABLED = True

COLOR_PRIMARY = '#5b57e0'
COLOR_TEXT = '#2b3038'
COLOR_MUTED = '#9aa0ac'
COLOR_SUCCESS = '#1f9d63'
COLOR_WARNING = '#c98a1a'
COLOR_ERROR = '#d93a4d'

STATE_IDLE = 'IDLE'
STATE_TRAVEL_PROFILE = 'TRAVEL_PROFILE'
STATE_TRAVELING = 'TRAVELING'
STATE_GATE_PROFILE = 'GATE_PROFILE'
STATE_GATE_READY = 'GATE_READY'
STATE_WAITING_PARTY = 'WAITING_PARTY'
STATE_LEADER_ENTERING = 'LEADER_ENTERING'
STATE_MEMBER_ENTERING = 'MEMBER_ENTERING'
STATE_WAITING_INSIDE = 'WAITING_INSIDE'
STATE_TRACE_WAIT = 'TRACE_WAIT'
STATE_RUNNING_HWT = 'RUNNING_HWT'
STATE_SCRIPT_FINISHED = 'SCRIPT_FINISHED'
STATE_WAITING_DUNGEON = 'WAITING_DUNGEON'
STATE_LEADER_EXITING = 'LEADER_EXITING'
STATE_WAITING_EXIT = 'WAITING_EXIT'
STATE_RETURNING_GATE = 'RETURNING_GATE'
STATE_FINALIZING = 'FINALIZING'
STATE_COMPLETE = 'COMPLETE'
STATE_FAILED = 'FAILED'

state = STATE_IDLE
active_run_id = ''
active_leader = ''
expected_members = set()
gate_ready_members = set()
inside_ready_members = set()
pending_prepare = []
prepare_acks = set()
prepare_attempts = {}
prepare_next_at = {}
deadline = 0.0
party_stable_since = 0.0
last_ready_send_at = 0.0
last_validation_detail = ''
last_gate_debug = ''
last_party_debug = ''
pending_gate_detail = ''
profile_deadline = 0.0
schedule_screen = False
last_schedule_key = ''
schedule_next_check_at = 0.0
profile_candidates = []
inside_region = 0
last_inside_send_at = 0.0
last_enter_send_at = 0.0
active_difficulty = ''
active_teleport_language = ''
member_entry_command_at = 0.0
member_entry_command_started = False
active_start_mode = 'TRAVEL'
trace_start_at = 0.0
dungeon_ready_members = set()
outside_ready_members = set()
entry_blocked_members = set()
completed_runs = 0
leader_outside_ready = False
finalize_profile_deadline = 0.0
finalize_return_started = False
finalize_town_since = 0.0
early_finish_reason = ''
gate_path_retry_at = 0.0

OFFSCREEN_X = -2000
SCHEDULE_MODES = ('Disabled', 'Daily', 'Selected days', 'One time')
DAY_KEYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
HWT_DIFFICULTIES = ('Beginner', 'Intermediate', 'Advanced')
BUILTIN_INSIDE_SCRIPTS = {
    'Beginner': '''
walk,10917,4593,724
walk,10933,4593,650
walk,10955,4593,650
AttackArea2,250
walk,10957,4593,650
walk,10969,4593,652
walk,10990,4593,701
walk,11008,4593,724
walk,11024,4593,751
walk,11048,4593,743
walk,11074,4593,743
walk,11089,4593,757
walk,11103,4593,737
walk,11128,4593,660
walk,11141,4594,674
walk,11156,4595,712
walk,11176,4597,739
wait,300
walk,11182,4578,737
walk,11191,4567,739
walk,11198,4553,770
wait,200
walk,11196,4539,812
walk,11196,4521,829
walk,11199,4501,812
wait,300
walk,11191,4499,812
walk,11171,4500,812
walk,11155,4503,812
walk,11136,4507,812
walk,11120,4509,812
wait,300
walk,11120,4496,812
walk,11122,4480,812
walk,11126,4472,827
walk,11126,4462,827
walk,11125,4439,801
walk,11122,4418,801
walk,11118,4398,801
walk,11115,4383,809
walk,11111,4361,801
walk,11107,4338,793
walk,11099,4310,801
walk,11094,4290,801
walk,11086,4275,801
walk,11085,4269,793
AttackArea2,250
walk,11089,4268,801
walk,11113,4269,801
walk,11125,4268,801
AttackArea2,250
walk,11129,4267,801
walk,11155,4269,801
walk,11167,4269,793
AttackArea2,250
walk,11163,4271,801
walk,11152,4283,801
walk,11147,4297,801
walk,11142,4321,795
walk,11139,4345,798
walk,11135,4370,809
walk,11130,4397,801
walk,11128,4418,801
walk,11126,4437,801
walk,11127,4453,827
walk,11126,4477,812
walk,11125,4490,812
walk,11120,4508,812
wait,300
walk,11134,4507,812
walk,11159,4504,812
walk,11180,4502,812
walk,11199,4500,812
wait,300
walk,11198,4509,812
walk,11197,4526,828
walk,11197,4543,806
walk,11197,4557,770
walk,11192,4566,739
walk,11185,4574,739
walk,11170,4594,739
walk,11171,4599,739
walk,11179,4610,737
walk,11189,4624,739
walk,11196,4632,770
walk,11199,4638,784
wait,222
walk,11197,4647,813
walk,11195,4659,828
walk,11195,4674,815
walk,11198,4686,815
wait,300
walk,11187,4686,815
walk,11163,4682,815
walk,11145,4680,815
walk,11121,4678,815
wait,300
walk,11120,4681,815
walk,11123,4694,815
walk,11125,4718,833
walk,11125,4742,808
walk,11128,4768,806
walk,11133,4790,806
walk,11136,4809,814
walk,11141,4827,808
walk,11145,4851,798
walk,11148,4869,798
walk,11150,4880,806
walk,11156,4897,806
walk,11167,4907,806
walk,11168,4917,798
AttackArea2,250
walk,11162,4917,806
walk,11136,4919,806
walk,11126,4918,806
AttackArea2,250
walk,11122,4918,806
walk,11095,4917,806
walk,11084,4917,798
AttackArea2,250
walk,11091,4911,806
walk,11100,4895,806
walk,11102,4880,806
walk,11109,4848,798
walk,11114,4824,808
walk,11119,4799,814
walk,11122,4778,806
walk,11124,4759,806
walk,11125,4736,819
walk,11126,4721,832
walk,11125,4698,815
walk,11123,4680,815
walk,11122,4679,815
wait,300
walk,11128,4679,815
walk,11145,4681,815
walk,11172,4684,815
walk,11199,4686,815
wait,300
walk,11199,4681,815
walk,11197,4670,823
walk,11194,4653,828
walk,11192,4640,806
walk,11191,4629,770
walk,11192,4624,739
walk,11195,4619,739
wait,111
walk,11203,4612,739
walk,11209,4603,739
walk,11220,4590,739
wait,222
walk,11225,4587,739
walk,11230,4587,739
walk,11244,4591,739
walk,11267,4593,772
walk,11282,4593,810
walk,11301,4593,829
walk,11324,4593,815
walk,11343,4593,830
walk,11369,4592,805
walk,11386,4592,803
walk,11414,4593,810
walk,11434,4593,830
walk,11454,4592,814
walk,11467,4589,814
walk,11469,4591,814
wait,300
walk,11467,4603,814
walk,11463,4622,814
walk,11459,4640,814
wait,300
walk,11463,4640,814
walk,11477,4636,822
walk,11488,4635,830
walk,11510,4634,806
walk,11532,4635,804
walk,11552,4634,804
walk,11572,4635,804
walk,11591,4635,804
walk,11607,4634,804
walk,11629,4635,804
walk,11647,4635,817
walk,11674,4635,804
AttackArea2,250
walk,11677,4635,804
walk,11693,4635,804
walk,11714,4635,804
walk,11731,4635,830
walk,11753,4635,815
walk,11768,4640,815
wait,300
walk,11768,4633,815
walk,11766,4618,815
walk,11765,4600,815
walk,11764,4574,815
walk,11763,4555,815
walk,11763,4535,831
walk,11763,4517,830
walk,11763,4507,830
walk,11764,4488,706
walk,11764,4464,624
walk,11764,4440,624
AttackArea2,250
walk,11745,4425,624
walk,11731,4408,624
AttackArea2,250
walk,11740,4384,624
walk,11764,4375,624
AttackArea2,250
walk,11787,4382,624
walk,11798,4408,624
AttackArea2,250
walk,11784,4432,624
walk,11765,4409,624
AttackArea2,250
walk,11764,4405,624
walk,11764,4384,624
walk,11765,4358,624
walk,11764,4323,721
AttackArea2,250
walk,11763,4315,778
wait,2000
FHWTG_DUNGEON_COMPLETE
''',
    'Intermediate': '''
walk,10909,5937,724
walk,10917,5937,724
walk,10932,5937,650
walk,10943,5937,651
walk,10952,5950,651
AttackArea,250
walk,10959,5944,650
walk,10964,5936,650
AttackArea,250
walk,10978,5937,650
walk,10989,5938,696
walk,10998,5937,724
walk,11019,5937,741
walk,11033,5937,751
walk,11054,5937,743
walk,11075,5937,747
walk,11090,5937,757
walk,11105,5937,737
walk,11126,5937,660
walk,11154,5937,703
walk,11165,5937,739
walk,11174,5937,739
walk,11179,5950,737
walk,11190,5959,739
walk,11196,5970,751
walk,11196,5983,795
walk,11196,5995,827
walk,11196,6009,829
walk,11197,6024,815
walk,11195,6029,815
walk,11184,6028,815
walk,11168,6027,815
walk,11147,6026,815
walk,11130,6024,815
walk,11124,6025,815
walk,11124,6035,815
walk,11125,6048,815
walk,11126,6060,833
walk,11125,6074,831
walk,11125,6090,806
walk,11125,6115,806
walk,11125,6143,814
walk,11125,6163,814
walk,11126,6185,806
walk,11125,6204,806
walk,11126,6221,806
walk,11126,6239,806
walk,11127,6255,806
walk,11127,6260,806
AttackArea,250
walk,11128,6272,806
walk,11140,6270,806
walk,11146,6263,806
AttackArea,250
walk,11147,6249,806
walk,11135,6239,806
walk,11128,6238,806
walk,11115,6238,806
walk,11099,6245,806
walk,11089,6246,806
AttackArea,250
walk,11108,6240,806
walk,11120,6236,806
walk,11126,6232,806
walk,11125,6214,806
walk,11126,6192,806
walk,11125,6173,806
walk,11125,6155,818
walk,11125,6141,814
walk,11126,6123,806
walk,11126,6101,806
walk,11125,6079,822
walk,11125,6064,833
walk,11125,6044,815
walk,11125,6030,815
walk,11123,6025,815
walk,11134,6025,815
walk,11152,6025,815
walk,11173,6028,815
walk,11189,6029,815
walk,11196,6027,815
walk,11197,6014,822
walk,11196,6002,828
walk,11195,5986,806
walk,11196,5973,770
walk,11190,5961,739
walk,11180,5953,737
walk,11173,5946,739
walk,11174,5938,739
walk,11177,5927,739
walk,11179,5919,737
walk,11186,5913,739
walk,11194,5909,739
walk,11196,5904,756
walk,11195,5891,798
walk,11195,5877,828
walk,11196,5863,828
walk,11197,5849,812
walk,11195,5845,812
walk,11184,5846,812
walk,11166,5846,812
walk,11157,5847,812
walk,11136,5848,812
walk,11124,5847,812
walk,11125,5831,812
walk,11125,5817,823
walk,11126,5801,827
walk,11126,5783,801
walk,11126,5763,801
walk,11126,5745,801
walk,11126,5729,813
walk,11125,5716,814
walk,11125,5689,802
walk,11125,5689,802
walk,11126,5668,801
walk,11125,5651,801
walk,11125,5627,801
walk,11125,5619,801
AttackArea,250
walk,11148,5618,801
walk,11155,5619,801
AttackArea,250
walk,11123,5616,801
walk,11103,5612,801
walk,11092,5613,801
AttackArea,250
walk,11117,5620,801
walk,11125,5628,801
walk,11125,5644,801
walk,11126,5661,801
walk,11126,5681,801
walk,11126,5697,801
walk,11126,5714,814
walk,11126,5728,814
walk,11125,5759,801
walk,11125,5782,801
walk,11125,5801,827
walk,11125,5815,827
walk,11125,5837,812
walk,11125,5847,812
walk,11131,5850,812
walk,11157,5848,812
walk,11178,5848,812
walk,11194,5849,812
walk,11196,5858,815
walk,11196,5871,828
walk,11195,5887,806
walk,11195,5900,770
walk,11202,5912,739
walk,11207,5920,739
walk,11209,5930,739
walk,11210,5937,739
walk,11221,5938,739
walk,11242,5937,739
walk,11260,5937,741
walk,11275,5937,797
walk,11289,5937,828
walk,11304,5938,829
walk,11324,5937,815
walk,11340,5938,827
walk,11356,5937,829
walk,11370,5937,805
walk,11389,5937,803
walk,11414,5937,810
walk,11433,5937,830
walk,11457,5938,814
walk,11465,5937,814
walk,11464,5960,814
walk,11462,5977,814
walk,11469,5980,814
walk,11481,5979,829
walk,11498,5979,830
walk,11518,5979,804
walk,11545,5979,804
walk,11563,5979,804
walk,11583,5979,804
walk,11601,5979,804
walk,11621,5979,804
walk,11633,5979,804
AttackArea,250
walk,11640,5960,804
walk,11649,5956,804
AttackArea,250
walk,11653,5978,817
walk,11654,5989,812
AttackArea,250
walk,11670,5981,804
walk,11690,5979,804
walk,11712,5979,804
walk,11727,5979,826
walk,11745,5979,831
walk,11759,5978,815
walk,11765,5976,815
walk,11764,5960,815
walk,11763,5941,815
walk,11763,5913,815
walk,11764,5892,815
walk,11763,5875,831
walk,11764,5857,830
walk,11764,5850,830
walk,11764,5836,734
walk,11764,5836,730
walk,11764,5822,634
walk,11764,5803,624
walk,11750,5783,624
walk,11741,5773,624
AttackArea,250
walk,11742,5767,626
walk,11750,5752,624
AttackArea,250
walk,11764,5747,625
walk,11784,5751,624
walk,11789,5753,624
AttackArea,250
walk,11786,5739,624
walk,11776,5731,624
walk,11766,5714,624
walk,11765,5700,624
walk,11765,5681,627
walk,11764,5676,655
walk,11765,5670,701
walk,11764,5663,746
walk,11764,5658,779
walk,11764,5655,804
walk,11764,5653,821
walk,11764,5650,830
walk,11764,5648,830
wait,5000
FHWTG_DUNGEON_COMPLETE
''',
}
TELEPORT_LANGUAGES = ('Auto', 'English', 'Turkish')


def fixed_width_text(content, width):
    return (
        '<table width="{0}" cellspacing="0" cellpadding="0">'
        '<tr><td>{1}</td></tr></table>'
    ).format(width, content)


def _safe_name(value):
    value = str(value or '').strip()
    for character in '<>:"/\\|?*':
        value = value.replace(character, '_')
    return value.strip(' .') or 'Unknown'


def _own_name():
    return str((get_character_data() or {}).get('name') or '').strip()


def _base_path():
    return os.path.join(get_config_dir(), pName)


def _scripts_path():
    return os.path.join(_base_path(), 'Scripts')


def _legacy_base_path():
    return os.path.join(get_config_dir(), LEGACY_PLUGIN_NAME)


def _legacy_scripts_path():
    return os.path.join(_legacy_base_path(), 'Scripts')


def _old_settings(server, name):
    # version 1.0: one folder per server; before that the same under the plugin's older name
    path = ''
    for base in (_base_path(), _legacy_base_path()):
        path = os.path.join(base, 'Servers', _safe_name(server), _safe_name(name) + '.json')
        if os.path.isfile(path):
            break
    return path


def _kept(widget, key):
    # a saved script that is not in the folder at the moment stays saved
    chosen = str(QtBind.text(gui, widget) or '').strip()
    old = str((autosave.saved or {}).get(key) or '')
    if chosen and not chosen.startswith('--'):
        return chosen
    return old if old and old not in QtBind.getItems(gui, widget) else ''


def _script_path(file_name):
    current = os.path.join(_scripts_path(), file_name)
    if os.path.isfile(current):
        return current
    return os.path.join(_legacy_scripts_path(), file_name)


def _ensure_folders():
    for folder in (_base_path(), _scripts_path()):
        if not os.path.isdir(folder):
            os.makedirs(folder)


def _is_leader_role():
    return QtBind.isChecked(gui, cbxLeader)


def _is_solo_role():
    return QtBind.isChecked(gui, cbxSolo)


def _is_controller_role():
    return _is_leader_role() or _is_solo_role()


def _is_member_role():
    return QtBind.isChecked(gui, cbxMember)


def _leader_name():
    return QtBind.text(gui, tbxLeaderName).strip()


def _member_names():
    if _is_solo_role():
        return []
    names = []
    seen = set()
    own = _own_name().lower()
    leader = _leader_name().lower()
    for item in QtBind.getItems(gui, lstMembers):
        name = str(item or '').strip()
        lowered = name.lower()
        if name and lowered not in seen and lowered not in (own, leader):
            names.append(name)
            seen.add(lowered)
    return names


def _active_member_names():
    return [name for name in _member_names()
            if name.lower() not in entry_blocked_members]


def _selected_script():
    value = QtBind.text(gui, cmbScript).strip()
    return '' if value.startswith('--') else value


def _selected_inside_script():
    value = QtBind.text(gui, cmbInsideScript).strip()
    return '' if value.startswith('--') else value


def _selected_return_script():
    value = QtBind.text(gui, cmbReturnScript).strip()
    return '' if value.startswith('--') else value


def _runs_per_cycle():
    try:
        return max(1, min(20, int(QtBind.text(gui, tbxRuns).strip())))
    except Exception:
        return 5


def _timeout_seconds():
    try:
        return max(60, min(1800, int(QtBind.text(gui, tbxTimeout).strip())))
    except Exception:
        return 900


def _stable_seconds():
    try:
        return max(2, min(30, int(QtBind.text(gui, tbxStable).strip())))
    except Exception:
        return 5


def _max_distance():
    try:
        return max(10.0, min(150.0, float(QtBind.text(gui, tbxDistance).strip())))
    except Exception:
        return DEFAULT_GATE_DISTANCE


def _travel_profile():
    return _selected_phbot_profile(cmbTravelProfile)


def _gate_profile():
    return _selected_phbot_profile(cmbGateProfile)


def _after_profile():
    return _selected_phbot_profile(cmbAfterProfile)


def _selected_phbot_profile(widget):
    selected = str(QtBind.text(gui, widget) or '').strip()
    for candidate in profile_candidates:
        if candidate['label'] == selected:
            return candidate['name']
    return None


def _fill_profile_combobox(widget, wanted):
    values = list(profile_candidates)
    if wanted not in [item['name'] for item in values]:
        wanted = None
    values.sort(key=lambda item: (
        0 if item['name'] == wanted else 1,
        item['label'].lower()))
    QtBind.clear(gui, widget)
    for candidate in values:
        QtBind.append(gui, widget, candidate['label'])
    QtBind.setIndex(gui, widget, 0)  # S69: the wanted one is first; phBot chooses it by itself


def _refresh_profiles(wanted_travel=None, wanted_gate=None, wanted_after=None):
    global profile_candidates
    character = get_character_data() or {}
    server = str(character.get('server') or '').strip()
    name = str(character.get('name') or '').strip()
    root = get_config_dir()
    if not server or not name or not root:
        profile_candidates = [{'name': None, 'label': 'Keep current'}]
        for widget in (cmbTravelProfile, cmbGateProfile, cmbAfterProfile):
            _fill_profile_combobox(widget, None)
        return False

    prefix = '%s_%s' % (server, name)
    found = {'': 'Default'}
    try:
        for file_name in os.listdir(root):
            if file_name == prefix + '.json':
                found[''] = 'Default'
                continue
            marker = prefix + '.'
            if not file_name.startswith(marker) or not file_name.endswith('.json'):
                continue
            profile = file_name[len(marker):-5]
            if profile:
                found[profile] = profile
    except Exception as error:
        log('[%s] phBot profile scan error: %s' % (pName, error))
        return False

    profile_candidates = [{'name': None, 'label': 'Keep current'}]
    profile_candidates.extend(
        {'name': profile, 'label': label}
        for profile, label in sorted(found.items(), key=lambda item: item[1].lower()))
    _fill_profile_combobox(cmbTravelProfile, wanted_travel)
    _fill_profile_combobox(cmbGateProfile, wanted_gate)
    _fill_profile_combobox(cmbAfterProfile, wanted_after)
    return True


def _schedule_mode():
    value = QtBind.text(gui, cmbScheduleMode).strip()
    return value if value in SCHEDULE_MODES else 'Disabled'


def _schedule_time():
    value = QtBind.text(gui, tbxScheduleTime).strip()
    try:
        return datetime.datetime.strptime(value, '%H:%M').time()
    except Exception:
        return None


def _schedule_date():
    value = QtBind.text(gui, tbxScheduleDate).strip()
    try:
        return datetime.datetime.strptime(value, '%Y-%m-%d').date()
    except Exception:
        return None


def _schedule_tolerance():
    try:
        return max(0, min(60, int(QtBind.text(gui, tbxTolerance).strip())))
    except Exception:
        return 2


def _selected_days():
    return [key for key, widget in zip(DAY_KEYS, schedule_day_widgets)
            if QtBind.isChecked(gui, widget)]


def _hwt_difficulty():
    value = QtBind.text(gui, cmbDifficulty).strip()
    return value if value in HWT_DIFFICULTIES else 'Beginner'


def _teleport_language():
    value = QtBind.text(gui, cmbTeleportLanguage).strip()
    return value if value in TELEPORT_LANGUAGES else 'Auto'


def _resolved_teleport_language():
    configured = _teleport_language()
    if configured != 'Auto':
        return configured
    for npc in (get_npcs() or {}).values():
        name = str(npc.get('name') or '').lower()
        if 'krallar vadisi' in name:
            return 'Turkish'
        if 'kings valley' in name:
            return 'English'
    return 'English'


def _entry_command(difficulty):
    language = _resolved_teleport_language()
    english = {
        'Beginner': 'teleport,Kings Valley,Pharaoh tomb (beginner)',
        'Intermediate': 'teleport,Kings Valley,Pharaoh tomb (intermediate)',
        'Advanced': 'teleport,Kings Valley,Pharaoh tomb (advance)'
    }
    turkish = {
        'Beginner': "teleport,Krallar Vadisi,Pharaoh'nun mezarı (düşük)",
        'Intermediate': "teleport,Krallar Vadisi,Pharaoh'nun mezarı (orta)"
    }
    if language == 'Turkish' and difficulty == 'Advanced':
        return '', language, 'Turkish Advanced teleport text is not configured'
    command = (turkish if language == 'Turkish' else english).get(difficulty, '')
    if not command:
        return '', language, 'No teleport command for %s/%s' % (language, difficulty)
    return command, language, ''


def _exit_command(difficulty):
    language = active_teleport_language or _resolved_teleport_language()
    english = {
        'Beginner': 'teleport,Pharaoh tomb (beginner),Kings Valley',
        'Intermediate': 'teleport,Pharaoh tomb (intermediate),Kings Valley',
        'Advanced': 'teleport,Pharaoh tomb (advance),Kings Valley'
    }
    turkish = {
        'Beginner': "teleport,Pharaoh'nun mezarı (düşük),Krallar Vadisi",
        'Intermediate': "teleport,Pharaoh'nun mezarı (orta),Krallar Vadisi"
    }
    if language == 'Turkish' and difficulty == 'Advanced':
        return '', language, 'Turkish Advanced exit text is not configured'
    command = (turkish if language == 'Turkish' else english).get(difficulty, '')
    return (command, language, '') if command else (
        '', language, 'No exit command for %s/%s' % (language, difficulty))


def _start_entry_teleport(difficulty, target_state):
    global active_teleport_language
    command, language, error = _entry_command(difficulty)
    if error:
        _fail(error)
        return False
    active_teleport_language = language
    stop_bot()
    stop_script()
    result = start_script(command + '\n')
    if result is False:
        _fail('phBot could not start the HWT teleport command')
        return False
    _set_status(target_state, 'Entering HWT %s (%s)' % (difficulty, language),
                COLOR_WARNING)
    _debug('Entry teleport started: difficulty=%s language=%s command=%s' %
           (difficulty, language, command))
    return True


def _confirm_member_inside(position):
    global last_inside_send_at
    stop_script()
    inside_ready_members.add(_own_name().lower())
    _send_private(active_leader, 'INSIDE_READY', _own_name())
    last_inside_send_at = time.time()
    _set_status(STATE_WAITING_INSIDE,
                'Inside region %s; waiting for party' % inside_region,
                COLOR_SUCCESS)
    _debug('Member entry confirmed: position=%s npcs=%s' %
           (position, get_npcs()))


def _party_type():
    try:
        value = get_party_type() or {}
        return int(value.get('type', -1))
    except Exception:
        return -1


def _debug(message):
    if DEBUG_ENABLED:
        log('[%s][DEBUG] %s' % (pName, message))


def _party_debug_snapshot():
    party = get_party() or {}
    rows = []
    leader = ''
    for party_id, member in sorted(party.items(), key=lambda item: str(item[0])):
        name = str(member.get('name') or '?')
        if bool(member.get('leader')):
            leader = name
        rows.append('%s{id=%s,leader=%s,uid=%s,r=%s,x=%.1f,y=%.1f}' % (
            name, party_id, bool(member.get('leader')),
            member.get('player_id', 0), member.get('region', 0),
            float(member.get('x', 0.0)), float(member.get('y', 0.0))))
    return 'type=%s leader=%s members=[%s]' % (
        _party_type(), leader or '-', '; '.join(rows))


def _distance(x1, y1, x2, y2):
    return ((float(x2) - float(x1)) ** 2 +
            (float(y2) - float(y1)) ** 2) ** 0.5


def _gate_evidence():
    position = get_position() or {}
    try:
        if int(position.get('region', 0)) != GATE_REGION:
            return False, 'Region %s; waiting for gate region %s' % (
                position.get('region', '?'), GATE_REGION)
        nearest = None
        for npc in (get_npcs() or {}).values():
            servername = str(npc.get('servername') or '')
            model = int(npc.get('model', 0) or 0)
            if servername != GATE_SERVERNAME and model != GATE_MODEL:
                continue
            if int(npc.get('region', GATE_REGION)) != GATE_REGION:
                continue
            distance = _distance(position['x'], position['y'], npc['x'], npc['y'])
            if nearest is None or distance < nearest:
                nearest = distance
        if nearest is None:
            return False, 'Gate NPC not visible'
        if nearest > _max_distance():
            return False, 'Gate NPC is %.1f units away' % nearest
        return True, 'Gate confirmed (NPC %.1f units)' % nearest
    except Exception as error:
        return False, 'Gate validation error: %s' % error


def _set_status(new_state, detail, color):
    global state
    state = new_state
    QtBind.setText(
        gui, lblStatus,
        fixed_width_text(
            '<font color="{0}"><b>{1}</b></font><br>'
            '<font color="{2}">{3}</font>'.format(
                color, new_state, COLOR_TEXT, detail),
            740))
    log('[%s] %s - %s' % (pName, new_state, detail))
    _update_live()


def _update_live():
    party = get_party() or {}
    party_names = set()
    for member in party.values():
        name = str(member.get('name') or '').strip().lower()
        if name:
            party_names.add(name)
    own = _own_name().lower()
    expected = set(expected_members)
    expected.add(own) if own else None
    ready_total = len(gate_ready_members)
    inside_total = len(inside_ready_members)
    expected_total = len(expected)
    party_total = len(party_names.intersection(expected))
    QtBind.setText(
        gui, lblReady,
        fixed_width_text(
            '<font color="{0}"><b>Gate:</b> {1}/{2} · <b>Inside:</b> {3}/{2}</font>'.format(
                COLOR_TEXT, ready_total, expected_total, inside_total), 740))
    QtBind.setText(
        gui, lblParty,
        fixed_width_text(
            '<font color="{0}"><b>Party:</b> {1}/{2} · <b>Run:</b> {3}/{4}</font>'.format(
                COLOR_TEXT, party_total, expected_total, completed_runs,
                _runs_per_cycle()), 740))


def _send_private(target, command, argument=''):
    if not active_run_id or not target:
        return False
    message = '%s|%s|%s|%s' % (
        PROTOCOL, PROTOCOL_VERSION, active_run_id, command)
    if argument:
        message += '|' + str(argument)
    result = phBotChat.Private(target, message)
    log('[%s] Private protocol -> %s: %s (result=%s)' %
        (pName, target, command, result))
    return result


def _run_gate_script():
    global gate_path_retry_at
    file_name = _selected_script()
    try:
        if file_name:
            if os.path.basename(file_name) != file_name:
                _fail('Select a valid gate script')
                return False
            path = _script_path(file_name)
            _debug('Gate script requested: character=%s path=%s region=%s position=%s' % (
                _own_name(), path, (get_position() or {}).get('region'), get_position()))
            with open(path, 'r', encoding='utf-8-sig') as handle:
                script = handle.read()
            route_name = file_name
        else:
            position = get_position() or {}
            commands = generate_script(GATE_REGION, *GATE_PATH_TARGET)
            if commands is False:
                gate_path_retry_at = time.time() + 5.2
                _set_status(STATE_TRAVELING,
                            'Waiting for phBot pathfinder; retrying shortly',
                            COLOR_WARNING)
                _debug('Built-in gate path deferred by phBot pathfinder cooldown')
                return True
            if commands is None:
                _fail('No phBot path to gate from current location: %s' % position)
                return False
            if not isinstance(commands, list) or not commands:
                _fail('Invalid phBot gate path result: %s' % type(commands).__name__)
                return False
            gate_path_retry_at = 0.0
            script = '\n'.join(commands)
            route_name = 'Built-in phBot gate path'
        if not script.strip():
            _fail('Gate script is empty')
            return False
        if 'FHWTG_GATE_READY' not in script:
            log('[%s] Gate script has no callback; automatic region/NPC detection will be used.' % pName)
        stop_bot()
        stop_script()
        if start_script(script) is False:
            _fail('phBot could not start the gate script')
            return False
        _set_status(STATE_TRAVELING, 'Running city-to-gate route: %s' % route_name,
                    COLOR_WARNING)
        _debug('Gate route accepted by phBot: %s (%d chars)' % (route_name, len(script)))
        return True
    except Exception as error:
        _fail('Gate script error: %s' % error)
        return False


def _run_inside_script():
    global deadline
    file_name = _selected_inside_script()
    try:
        if file_name:
            if os.path.basename(file_name) != file_name:
                _fail('Select a valid HWT inside script')
                return False
            with open(_script_path(file_name), 'r', encoding='utf-8-sig') as handle:
                script = handle.read()
            route_name = file_name
        else:
            difficulty = _hwt_difficulty()
            script = BUILTIN_INSIDE_SCRIPTS.get(difficulty, '')
            route_name = 'Built-in %s route' % difficulty
        if not script.strip():
            _fail('No built-in HWT route for %s; select a custom script' %
                  _hwt_difficulty())
            return False
        stop_bot()
        stop_script()
        if start_script(script) is False:
            _fail('phBot could not start the HWT inside script')
            return False
        deadline = 0.0
        _set_status(STATE_RUNNING_HWT,
                    'Running HWT script: %s' % route_name, COLOR_SUCCESS)
        _debug('HWT inside script accepted: character=%s route=%s chars=%s region=%s' %
               (_own_name(), route_name, len(script),
                (get_position() or {}).get('region')))
        return True
    except Exception as error:
        _fail('HWT inside script error: %s' % error)
        return False


def _run_return_script():
    file_name = _selected_return_script()
    try:
        if file_name:
            if os.path.basename(file_name) != file_name:
                _fail('Select a valid leader return script')
                return False
            with open(_script_path(file_name), 'r',
                      encoding='utf-8-sig') as handle:
                script = handle.read()
            route_name = file_name
        else:
            commands = generate_script(GATE_REGION, *GATE_PATH_TARGET)
            if not isinstance(commands, list):
                _fail('phBot could not generate the built-in return route')
                return False
            script = '\n'.join(commands)
            route_name = 'Built-in gate return path'
            if not script.strip():
                confirmed, detail = _gate_evidence()
                if confirmed:
                    _set_status(STATE_RETURNING_GATE,
                                'Already at HWT gate', COLOR_SUCCESS)
                    return True
                _fail('Built-in return route is empty; %s' % detail)
                return False
        if not script.strip() or start_script(script) is False:
            _fail('Leader return script could not be started')
            return False
        _set_status(STATE_RETURNING_GATE, 'Leader returning to HWT gate: %s' %
                    route_name,
                    COLOR_WARNING)
        return True
    except Exception as error:
        _fail('Leader return script error: %s' % error)
        return False


def _begin_finalize():
    global finalize_profile_deadline, finalize_return_started, deadline
    global finalize_town_since
    stop_bot()
    stop_script()
    stop_trace()
    profile = _travel_profile()
    if profile is None:
        _fail('Select a Slot Profile for final completion')
        return False
    if str(get_profile() or '') != profile and set_profile(profile) is False:
        _fail('Could not switch to Slot Profile')
        return False
    finalize_profile_deadline = time.time() + 30.0
    finalize_return_started = False
    finalize_town_since = 0.0
    deadline = time.time() + FINALIZE_TIMEOUT_SECONDS
    _set_status(STATE_FINALIZING, 'Loading Slot Profile', COLOR_WARNING)
    return True


def _finish_early(reason):
    global early_finish_reason, deadline
    if not active_run_id:
        return
    early_finish_reason = reason
    stop_script()
    if _is_member_role():
        _send_private(active_leader, 'ENTRY_BLOCKED', reason)
        deadline = 0.0
        _set_status(STATE_WAITING_EXIT,
                    '%s; waiting outside while party continues' % reason,
                    COLOR_WARNING)
        return

    current_region = int((get_position() or {}).get('region', 0) or 0)
    if _is_leader_role():
        for member in _member_names():
            _send_private(member, 'ENTRY_ABORT', reason)
    if current_region > 0 and current_region != GATE_REGION:
        dungeon_ready_members.add(_own_name().lower())
        deadline = time.time() + EXIT_TIMEOUT_SECONDS
        _set_status(STATE_WAITING_DUNGEON,
                    '%s; exiting HWT safely' % reason,
                    COLOR_WARNING)
        return
    if _is_leader_role():
        for member in _member_names():
            _send_private(member, 'FINALIZE_EARLY', reason)
    _begin_finalize()


def _apply_profile(profile_name, target_state, detail):
    global profile_deadline
    if profile_name is None:
        return False
    current = str(get_profile() or '')
    if current == profile_name:
        _debug('Profile already active: %s' % profile_name)
        return False
    stop_bot()
    stop_script()
    if set_profile(profile_name) is False:
        _fail('Could not switch to profile: %s' % profile_name)
        return True
    profile_deadline = time.time() + 30.0
    _set_status(target_state, detail, COLOR_WARNING)
    _debug('Profile switch requested: current=%s target=%s' % (current, profile_name))
    return True


def _start_travel_flow():
    if _apply_profile(_travel_profile(), STATE_TRAVEL_PROFILE,
                      'Switching to slot profile'):
        return
    _run_gate_script()


def _finish_gate_confirmation(detail):
    global deadline, last_ready_send_at, pending_gate_detail
    own = _own_name().lower()
    pending_gate_detail = ''
    deadline = time.time() + _timeout_seconds()
    gate_ready_members.add(own)
    if _is_controller_role():
        _set_status(STATE_WAITING_PARTY,
                    ('%s; preparing solo entry' % detail if _is_solo_role()
                     else '%s; waiting for members and Auto Party' % detail),
                    COLOR_WARNING)
    else:
        _send_private(active_leader, 'GATE_READY', _own_name())
        last_ready_send_at = time.time()
        _set_status(STATE_GATE_READY,
                    '%s; waiting for Auto Party' % detail, COLOR_SUCCESS)


def _apply_after_profile():
    profile = _after_profile()
    if not QtBind.isChecked(gui, cbxApplyAfter) or profile is None:
        return
    try:
        if str(get_profile() or '') != profile:
            stop_bot()
            stop_script()
            result = set_profile(profile)
            _debug('After-completion profile requested: %s result=%s' %
                   (profile, result))
    except Exception as error:
        log('[%s] After-completion profile error: %s' % (pName, error))


def _begin_run(run_id, leader):
    global active_run_id, active_leader, deadline, party_stable_since
    active_run_id = run_id
    active_leader = leader
    deadline = time.time() + _timeout_seconds()
    party_stable_since = 0.0
    gate_ready_members.clear()
    if _is_controller_role():
        expected_members.clear()
        expected_members.update(name.lower() for name in _member_names())
    else:
        expected_members.clear()
    _start_travel_flow()


def _fail(reason):
    global deadline, party_stable_since
    deadline = 0.0
    party_stable_since = 0.0
    stop_script()
    _set_status(STATE_FAILED, reason, COLOR_ERROR)


def _reset(detail='Ready'):
    global active_run_id, active_leader, deadline, party_stable_since
    global last_ready_send_at, last_validation_detail
    global last_gate_debug, last_party_debug, pending_gate_detail, profile_deadline
    global inside_region, last_inside_send_at, last_enter_send_at, active_difficulty
    global member_entry_command_at, member_entry_command_started
    global active_start_mode
    global trace_start_at
    global completed_runs, leader_outside_ready, finalize_profile_deadline
    global finalize_return_started, finalize_town_since, active_teleport_language
    global early_finish_reason, gate_path_retry_at
    stop_script()
    active_run_id = ''
    active_leader = ''
    deadline = 0.0
    party_stable_since = 0.0
    last_ready_send_at = 0.0
    last_validation_detail = ''
    last_gate_debug = ''
    last_party_debug = ''
    pending_gate_detail = ''
    profile_deadline = 0.0
    inside_region = 0
    last_inside_send_at = 0.0
    last_enter_send_at = 0.0
    active_difficulty = ''
    member_entry_command_at = 0.0
    member_entry_command_started = False
    active_start_mode = 'TRAVEL'
    trace_start_at = 0.0
    completed_runs = 0
    leader_outside_ready = False
    finalize_profile_deadline = 0.0
    finalize_return_started = False
    finalize_town_since = 0.0
    active_teleport_language = ''
    early_finish_reason = ''
    gate_path_retry_at = 0.0
    pending_prepare[:] = []
    prepare_acks.clear()
    prepare_attempts.clear()
    prepare_next_at.clear()
    expected_members.clear()
    gate_ready_members.clear()
    inside_ready_members.clear()
    dungeon_ready_members.clear()
    outside_ready_members.clear()
    entry_blocked_members.clear()
    _set_status(STATE_IDLE, detail, COLOR_MUTED)


def read_settings():
    return {
        'role': ('solo' if _is_solo_role() else
                 ('leader' if _is_leader_role() else 'member')),
        'leader': _leader_name(),
        'members': _member_names(),
        'script': _kept(cmbScript, 'script'),
        'inside_script': _kept(cmbInsideScript, 'inside_script'),
        'return_script': _kept(cmbReturnScript, 'return_script'),
        'runs_per_cycle': _runs_per_cycle(),
        'start_bot_after_hwt': QtBind.isChecked(gui, cbxStartBotAfter),
        'timeout': _timeout_seconds(),
        'stable_seconds': _stable_seconds(),
        'max_distance': _max_distance(),
        'travel_profile': _travel_profile(),
        'gate_profile': _gate_profile(),
        'after_profile': _after_profile(),
        'profile_selection_v2': True,
        'apply_after': QtBind.isChecked(gui, cbxApplyAfter),
        'hwt_difficulty': _hwt_difficulty(),
        'teleport_language': _teleport_language(),
        'schedule_mode': _schedule_mode(),
        'schedule_time': QtBind.text(gui, tbxScheduleTime).strip(),
        'schedule_date': QtBind.text(gui, tbxScheduleDate).strip(),
        'schedule_days': _selected_days(),
        'schedule_tolerance': _schedule_tolerance(),
        'last_schedule_key': last_schedule_key,
        'armed': QtBind.isChecked(gui, cbxArmed)
    }


def show_settings(data):
    global last_schedule_key
    try:
        role = data.get('role', 'member')
        QtBind.setChecked(gui, cbxLeader, role == 'leader')
        QtBind.setChecked(gui, cbxMember, role == 'member')
        QtBind.setChecked(gui, cbxSolo, role == 'solo')
        QtBind.setChecked(gui, cbxArmed, bool(data.get('armed', bool(data))))
        QtBind.setText(gui, tbxLeaderName, str(data.get('leader') or ''))
        QtBind.setText(gui, tbxTimeout, str(data.get('timeout') or 900))
        QtBind.setText(gui, tbxStable, str(data.get('stable_seconds') or 5))
        QtBind.setText(gui, tbxDistance, str(data.get('max_distance') or 50))
        QtBind.setText(gui, tbxRuns, str(data.get('runs_per_cycle') or 5))
        QtBind.setChecked(gui, cbxStartBotAfter,
                          bool(data.get('start_bot_after_hwt', False)))
        profile_v2 = bool(data.get('profile_selection_v2', False))
        travel_profile = data.get('travel_profile')
        gate_profile = data.get('gate_profile')
        after_profile = data.get('after_profile')
        if not profile_v2:
            travel_profile = travel_profile or None
            gate_profile = gate_profile or None
            after_profile = after_profile or None
        if not data:
            travel_profile = get_profile()
        _refresh_profiles(travel_profile, gate_profile, after_profile)
        QtBind.setChecked(gui, cbxApplyAfter, bool(data.get('apply_after', False)))
        QtBind.setText(gui, cmbDifficulty,
                       str(data.get('hwt_difficulty') or 'Beginner'))
        QtBind.setText(gui, cmbTeleportLanguage,
                       str(data.get('teleport_language') or 'Auto'))
        QtBind.setText(gui, cmbScheduleMode, str(data.get('schedule_mode') or 'Disabled'))
        QtBind.setText(gui, tbxScheduleTime, str(data.get('schedule_time') or '05:00'))
        QtBind.setText(gui, tbxScheduleDate, str(data.get('schedule_date') or ''))
        QtBind.setText(gui, tbxTolerance, str(data.get('schedule_tolerance', 2)))
        selected_days = set(data.get('schedule_days') or [])
        for key_name, widget in zip(DAY_KEYS, schedule_day_widgets):
            QtBind.setChecked(gui, widget, key_name in selected_days)
        last_schedule_key = str(data.get('last_schedule_key') or '')
        QtBind.clear(gui, lstMembers)
        for name in data.get('members', []):
            QtBind.append(gui, lstMembers, str(name))
        refresh_scripts(str(data.get('script') or ''),
                        str(data.get('inside_script') or ''),
                        str(data.get('return_script') or ''))
        if state == STATE_IDLE:
            _set_status(STATE_IDLE, 'Settings loaded', COLOR_MUTED)
    except Exception as error:
        refresh_scripts()
        _refresh_profiles(get_profile(), None, None)
        log('[%s] Config load error: %s' % (pName, error))


def refresh_scripts(preferred=None, preferred_inside=None, preferred_return=None):
    selected = preferred if preferred is not None else _selected_script()
    selected_inside = (preferred_inside if preferred_inside is not None
                       else _selected_inside_script())
    selected_return = (preferred_return if preferred_return is not None
                       else _selected_return_script())
    scripts = []
    try:
        _ensure_folders()
        for scripts_folder in (_scripts_path(), _legacy_scripts_path()):
            if not os.path.isdir(scripts_folder):
                continue
            for file_name in os.listdir(scripts_folder):
                path = os.path.join(scripts_folder, file_name)
                if (os.path.isfile(path) and file_name.lower().endswith('.txt')
                        and file_name not in scripts):
                    scripts.append(file_name)
        scripts.sort(key=lambda value: value.lower())
        QtBind.clear(gui, cmbScript)
        QtBind.append(gui, cmbScript, '-- Built-in gate path (default) --')
        for file_name in scripts:
            QtBind.append(gui, cmbScript, file_name)
        QtBind.setText(gui, cmbScript,
                       selected if selected in scripts
                       else '-- Built-in gate path (default) --')
        QtBind.clear(gui, cmbInsideScript)
        QtBind.append(gui, cmbInsideScript, '-- Built-in HWT route (default) --')
        for file_name in scripts:
            QtBind.append(gui, cmbInsideScript, file_name)
        QtBind.setText(
            gui, cmbInsideScript,
            selected_inside if selected_inside in scripts
            else '-- Built-in HWT route (default) --')
        QtBind.clear(gui, cmbReturnScript)
        QtBind.append(gui, cmbReturnScript,
                      '-- Built-in gate return (default) --')
        for file_name in scripts:
            QtBind.append(gui, cmbReturnScript, file_name)
        QtBind.setText(gui, cmbReturnScript,
                       selected_return if selected_return in scripts
                       else '-- Built-in gate return (default) --')
    except Exception as error:
        log('[%s] Script refresh error: %s' % (pName, error))
    return scripts


def role_leader_changed(checked):
    if checked:
        QtBind.setChecked(gui, cbxMember, False)
        QtBind.setChecked(gui, cbxSolo, False)


def role_member_changed(checked):
    if checked:
        QtBind.setChecked(gui, cbxLeader, False)
        QtBind.setChecked(gui, cbxSolo, False)


def role_solo_changed(checked):
    if checked:
        QtBind.setChecked(gui, cbxLeader, False)
        QtBind.setChecked(gui, cbxMember, False)


def armed_changed(checked):
    # The value is persisted with the Save button. Keeping this callback
    # explicit avoids relying on an undocumented empty QtBind callback.
    pass


def schedule_mode_changed(*args):
    _update_schedule_labels()


def schedule_setting_changed(checked):
    _update_schedule_labels()


def refresh_profiles_clicked():
    travel = _travel_profile()
    gate = _gate_profile()
    after = _after_profile()
    if _refresh_profiles(travel, gate, after):
        _set_status(state, '%d phBot profile(s) found' % (len(profile_candidates) - 1),
                    COLOR_SUCCESS)
    else:
        _set_status(state, 'No phBot profiles found for this character', COLOR_ERROR)


def show_schedule_clicked():
    global schedule_screen
    schedule_screen = True
    for widget, x, y in gate_screen_widgets:
        QtBind.move(gui, widget, OFFSCREEN_X, y)
    for widget, x, y in schedule_screen_widgets:
        QtBind.move(gui, widget, x, y)
    QtBind.move(gui, btnSchedule, OFFSCREEN_X, 8)
    QtBind.move(gui, btnGateBack, 520, 8)
    _update_schedule_labels()


def show_gate_clicked():
    global schedule_screen
    schedule_screen = False
    for widget, x, y in schedule_screen_widgets:
        QtBind.move(gui, widget, OFFSCREEN_X, y)
    for widget, x, y in gate_screen_widgets:
        QtBind.move(gui, widget, x, y)
    QtBind.move(gui, btnGateBack, OFFSCREEN_X, 8)
    QtBind.move(gui, btnSchedule, 520, 8)


def add_member_clicked():
    name = QtBind.text(gui, tbxMemberName).strip()
    existing = set(item.lower() for item in QtBind.getItems(gui, lstMembers))
    if name and name.lower() not in existing:
        QtBind.append(gui, lstMembers, name)
        QtBind.setText(gui, tbxMemberName, '')


def remove_member_clicked():
    selected = QtBind.text(gui, lstMembers).strip()
    if selected:
        QtBind.remove(gui, lstMembers, selected)


def _active_profile_path():
    character = get_character_data() or {}
    server = str(character.get('server') or '').strip()
    name = str(character.get('name') or '').strip()
    if not server or not name:
        return ''
    profile = str(get_profile() or '').strip()
    file_name = '%s_%s.%s.json' % (server, name, profile) if profile else '%s_%s.json' % (server, name)
    return os.path.join(get_config_dir(), file_name)


def import_party_clicked():
    if not _is_leader_role():
        _set_status(STATE_FAILED, 'Auto Party import is available on the leader', COLOR_ERROR)
        return
    path = _active_profile_path()
    try:
        if not path or not os.path.isfile(path):
            raise IOError('Active phBot profile JSON was not found')
        with open(path, 'r', encoding='utf-8-sig') as handle:
            data = json.load(handle)
        party_data = data.get('Party') or {}
        imported = []
        seen = set()
        own = _own_name().lower()
        for value in (party_data.get('InviteList') or [])[:7]:
            name = str(value or '').strip()
            if name.endswith('$'):
                name = name[:-1]
            lowered = name.lower()
            if name and lowered != own and lowered not in seen:
                imported.append(name)
                seen.add(lowered)
        if not imported:
            raise ValueError('The active profile has no Auto Party invite list')
        QtBind.clear(gui, lstMembers)
        for name in imported:
            QtBind.append(gui, lstMembers, name)
        _debug('Auto Party import path=%s invite_type=%s members=%s' % (
            path, party_data.get('PartyInviteType', 'unknown'), ','.join(imported)))
        _set_status(STATE_IDLE, 'Imported %d Auto Party member(s)' % len(imported), COLOR_SUCCESS)
    except Exception as error:
        _set_status(STATE_FAILED, 'Auto Party import failed', COLOR_ERROR)
        log('[%s] Auto Party import error: %s' % (pName, error))


def refresh_clicked():
    scripts = refresh_scripts()
    _set_status(STATE_IDLE, '%d gate script(s) found' % len(scripts), COLOR_MUTED)


def _start_run(start_mode):
    global active_run_id, active_leader, deadline, party_stable_since
    global last_validation_detail, last_gate_debug, last_party_debug
    global pending_gate_detail, profile_deadline
    global inside_region, last_inside_send_at, last_enter_send_at, active_difficulty
    global member_entry_command_at, member_entry_command_started
    global active_start_mode
    global trace_start_at
    global completed_runs, leader_outside_ready, finalize_profile_deadline
    global finalize_return_started, finalize_town_since, active_teleport_language
    global early_finish_reason, gate_path_retry_at
    if not _is_controller_role():
        _set_status(STATE_FAILED, 'Only Party Leader or Solo can start', COLOR_ERROR)
        return
    own = _own_name()
    leader = own if _is_solo_role() else _leader_name()
    members = [] if _is_solo_role() else _member_names()
    if not own or (not _is_solo_role() and own.lower() != leader.lower()):
        _set_status(STATE_FAILED, 'Leader name must match this character', COLOR_ERROR)
        return
    if not _is_solo_role() and not members:
        _set_status(STATE_FAILED, 'Add at least one party member', COLOR_ERROR)
        return
    if (not _selected_inside_script() and
            _hwt_difficulty() not in BUILTIN_INSIDE_SCRIPTS):
        _set_status(STATE_FAILED,
                    'No built-in route for %s; select an HWT script' %
                    _hwt_difficulty(), COLOR_ERROR)
        return
    if _travel_profile() is None:
        _set_status(STATE_FAILED, 'Select a Slot Profile', COLOR_ERROR)
        return
    if state not in (STATE_IDLE, STATE_COMPLETE, STATE_FAILED):
        _set_status(state, 'A gate run is already active', COLOR_WARNING)
        return
    gate_detail = ''
    if start_mode == 'GATE':
        gate_confirmed, gate_detail = _gate_evidence()
        if not gate_confirmed:
            _set_status(STATE_FAILED,
                        'Start From Gate rejected: %s' % gate_detail,
                        COLOR_ERROR)
            return
    active_run_id = '%s-%d' % (own.lower(), int(time.time()))
    active_leader = own
    party_stable_since = 0.0
    last_validation_detail = ''
    last_gate_debug = ''
    last_party_debug = ''
    pending_gate_detail = ''
    profile_deadline = 0.0
    inside_region = 0
    last_inside_send_at = 0.0
    last_enter_send_at = 0.0
    active_difficulty = ''
    member_entry_command_at = 0.0
    member_entry_command_started = False
    active_start_mode = start_mode
    trace_start_at = 0.0
    completed_runs = 0
    leader_outside_ready = False
    finalize_profile_deadline = 0.0
    finalize_return_started = False
    finalize_town_since = 0.0
    active_teleport_language = ''
    early_finish_reason = ''
    gate_path_retry_at = 0.0
    expected_members.clear()
    expected_members.update(name.lower() for name in members)
    pending_prepare[:] = list(members)
    prepare_acks.clear()
    prepare_attempts.clear()
    prepare_next_at.clear()
    for member in members:
        prepare_attempts[member.lower()] = 0
        prepare_next_at[member.lower()] = time.time()
    deadline = time.time() + _timeout_seconds()
    gate_ready_members.clear()
    inside_ready_members.clear()
    dungeon_ready_members.clear()
    outside_ready_members.clear()
    entry_blocked_members.clear()
    _debug('Run started: id=%s mode=%s leader=%s members=%s script=%s timeout=%s stable=%s distance=%s' % (
        active_run_id, active_start_mode, active_leader, ','.join(members), _selected_script(),
        _timeout_seconds(), _stable_seconds(), _max_distance()))
    if active_start_mode == 'GATE':
        _confirm_gate(gate_detail)
    else:
        _start_travel_flow()


def start_clicked():
    _start_run('TRAVEL')


def start_from_gate_clicked():
    _start_run('GATE')


def stop_clicked():
    if active_run_id and _is_leader_role():
        for member in _member_names():
            _send_private(member, 'ABORT')
    _reset('Stopped manually')


def discord_clicked():
    try:
        webbrowser.open(DISCORD_URL)
        _set_status(state, 'Opening Discord invite...', COLOR_SUCCESS)
    except Exception as error:
        _set_status(state, 'Could not open Discord invite', COLOR_ERROR)
        log('[%s] Discord link error: %s' % (pName, error))


# Add this command as the final line of every city-to-gate walk script.
def FHWTG_GATE_READY(args):
    global deadline, last_ready_send_at
    if not active_run_id or state not in (STATE_TRAVELING, STATE_GATE_READY,
                                          STATE_WAITING_PARTY):
        return 0
    confirmed, detail = _gate_evidence()
    if not confirmed:
        _set_status(STATE_TRAVELING, 'Script ended; %s' % detail, COLOR_WARNING)
        return 1000
    _confirm_gate(detail)
    return 0


def FHWTG_DUNGEON_COMPLETE(args):
    global deadline, last_inside_send_at
    if not active_run_id or state not in (STATE_RUNNING_HWT,
                                          STATE_SCRIPT_FINISHED):
        return 0
    if not _is_controller_role():
        log('[%s] Dungeon completion callback ignored on a party member' % pName)
        return 0
    stop_script()
    dungeon_ready_members.add(_own_name().lower())
    deadline = time.time() + EXIT_TIMEOUT_SECONDS
    _set_status(STATE_WAITING_DUNGEON,
                'Leader route finished; preparing exit', COLOR_WARNING)
    return 0


def _confirm_gate(detail):
    global pending_gate_detail
    own = _own_name().lower()
    if own in gate_ready_members:
        return
    stop_script()
    _debug('Gate confirmation accepted: character=%s detail=%s position=%s npcs=%s' % (
        _own_name(), detail, get_position(), get_npcs()))
    pending_gate_detail = detail
    if _apply_profile(_gate_profile(), STATE_GATE_PROFILE,
                      'Switching to HWT profile'):
        return
    _finish_gate_confirmation(detail)


def handle_chat(t, player, msg):
    global active_run_id, active_leader, deadline, last_ready_send_at
    global inside_region, last_inside_send_at, active_difficulty
    global member_entry_command_at, member_entry_command_started
    global active_start_mode
    global completed_runs
    global early_finish_reason, gate_path_retry_at
    if t != CHAT_PRIVATE or not player or not msg or not msg.startswith(PROTOCOL + '|'):
        return False
    parts = msg.split('|', 4)
    if len(parts) < 4 or parts[1] != PROTOCOL_VERSION:
        return True
    run_id = parts[2]
    command = parts[3].upper()
    argument = parts[4] if len(parts) > 4 else ''
    _debug('Protocol received: sender=%s run=%s command=%s argument=%s state=%s' % (
        player, run_id, command, argument or '-', state))
    configured_leader = _leader_name()

    if command == 'PREPARE':
        if (not QtBind.isChecked(gui, cbxArmed) or _is_controller_role() or
                not configured_leader or player.lower() != configured_leader.lower()):
            return True
        if active_run_id == run_id and active_leader.lower() == player.lower():
            _send_private(active_leader, 'PREPARE_ACK', _own_name())
            return True
        if state not in (STATE_IDLE, STATE_COMPLETE, STATE_FAILED):
            return True
        requested_mode = argument.upper() if argument else 'TRAVEL'
        if requested_mode not in ('TRAVEL', 'GATE'):
            _fail('Unsupported start mode: %s' % requested_mode)
            return True
        if _travel_profile() is None:
            _set_status(STATE_FAILED, 'Select a Slot Profile', COLOR_ERROR)
            return True
        active_run_id = run_id
        active_leader = player
        active_start_mode = requested_mode
        deadline = time.time() + _timeout_seconds()
        gate_ready_members.clear()
        inside_ready_members.clear()
        inside_region = 0
        last_inside_send_at = 0.0
        member_entry_command_at = 0.0
        member_entry_command_started = False
        _send_private(active_leader, 'PREPARE_ACK', _own_name())
        if active_start_mode == 'GATE':
            gate_confirmed, gate_detail = _gate_evidence()
            if not gate_confirmed:
                _fail('Start From Gate rejected: %s' % gate_detail)
                return True
            _confirm_gate(gate_detail)
        else:
            _start_travel_flow()
        return True

    if not active_run_id or run_id != active_run_id:
        return True
    if command == 'GATE_READY' and _is_leader_role():
        sender = player.lower()
        if sender in expected_members:
            gate_ready_members.add(sender)
            _update_live()
    elif command == 'PREPARE_ACK' and _is_leader_role():
        if player.lower() in expected_members:
            prepare_acks.add(player.lower())
        log('[%s] Prepare acknowledged by %s' % (pName, player))
    elif command == 'ENTER' and player.lower() == active_leader.lower():
        if _is_leader_role():
            return True
        try:
            difficulty, region_text = argument.split(';', 1)
            expected_region = int(region_text)
        except Exception:
            _fail('Invalid ENTER protocol data')
            return True
        if difficulty not in HWT_DIFFICULTIES or expected_region <= 0:
            _fail('Unsupported ENTER protocol data')
            return True
        if state == STATE_WAITING_INSIDE and inside_region == expected_region:
            _send_private(active_leader, 'INSIDE_READY', _own_name())
            last_inside_send_at = time.time()
            return True
        if state == STATE_MEMBER_ENTERING and inside_region == expected_region:
            return True
        inside_region = expected_region
        active_difficulty = difficulty
        deadline = time.time() + ENTRY_TIMEOUT_SECONDS
        position = get_position() or {}
        current_region = int(position.get('region', 0) or 0)
        if current_region == inside_region:
            _confirm_member_inside(position)
            return True
        member_entry_command_at = time.time() + FCONTROL_ENTRY_GRACE_SECONDS
        member_entry_command_started = False
        _set_status(STATE_MEMBER_ENTERING,
                    'Waiting 8 sec for FControl entry', COLOR_WARNING)
        _debug('FControl entry grace started: current_region=%s target_region=%s' %
               (current_region, inside_region))
    elif command == 'INSIDE_READY' and _is_leader_role():
        sender = player.lower()
        if sender in expected_members:
            inside_ready_members.add(sender)
            _update_live()
    elif command == 'TRACE_PREPARE' and player.lower() == active_leader.lower():
        deadline = 0.0
        _set_status(STATE_WAITING_DUNGEON,
                    'Following leader inside HWT', COLOR_SUCCESS)
    elif command == 'EXIT_MEMBERS' and player.lower() == active_leader.lower():
        deadline = time.time() + EXIT_TIMEOUT_SECONDS
        _set_status(STATE_WAITING_EXIT,
                    'Waiting to leave party and return outside', COLOR_WARNING)
    elif command == 'OUTSIDE_READY' and _is_leader_role():
        if player.lower() in expected_members:
            outside_ready_members.add(player.lower())
    elif command == 'NEXT_RUN' and player.lower() == active_leader.lower():
        try:
            completed_runs = int(argument)
        except Exception:
            pass
        gate_ready_members.clear()
        inside_ready_members.clear()
        dungeon_ready_members.clear()
        confirmed, detail = _gate_evidence()
        if not confirmed:
            _fail('Next run gate check failed: %s' % detail)
        else:
            _confirm_gate(detail)
    elif command == 'FINALIZE' and player.lower() == active_leader.lower():
        try:
            completed_runs = int(argument)
        except Exception:
            pass
        _begin_finalize()
    elif command == 'ENTRY_BLOCKED' and _is_leader_role():
        entry_blocked_members.add(player.lower())
        early_finish_reason = argument or 'HWT entry could not be confirmed'
        deadline = time.time() + ENTRY_TIMEOUT_SECONDS
        _set_status(STATE_WAITING_INSIDE,
                    '%s; continuing with entered members' % early_finish_reason,
                    COLOR_WARNING)
        _debug('Entry-blocked member excluded from current run: %s' % player)
    elif command == 'ENTRY_ABORT' and player.lower() == active_leader.lower():
        early_finish_reason = argument or 'HWT entry stopped by leader'
        deadline = time.time() + EXIT_TIMEOUT_SECONDS
        _set_status(STATE_WAITING_EXIT,
                    '%s; waiting to return outside' % early_finish_reason,
                    COLOR_WARNING)
    elif command == 'FINALIZE_EARLY' and player.lower() == active_leader.lower():
        early_finish_reason = argument or 'HWT entry stopped'
        _begin_finalize()
    elif command == 'ABORT' and player.lower() == active_leader.lower():
        _reset('Leader aborted the gate run')
    return True


def handle_joymax(opcode, data):
    if (opcode == 0xB05A and len(data) >= 3 and
            data[0] == 0x02 and data[1] == 0x27 and data[2] == 0x1C and
            state in (STATE_LEADER_ENTERING, STATE_MEMBER_ENTERING,
                      STATE_WAITING_INSIDE)):
        _debug('HWT entry-limit response captured: 0xB05A %s' %
               ' '.join('%02X' % value for value in data))
        _finish_early('HWT entry limit reached')
    return True


def _party_validation():
    own = _own_name().lower()
    required = set(expected_members)
    required.add(own)
    party = get_party() or {}
    actual = set()
    leaders = []
    by_name = {}
    for member in party.values():
        name = str(member.get('name') or '').strip().lower()
        if name:
            actual.add(name)
            by_name[name] = member
            if bool(member.get('leader')):
                leaders.append(name)
    if actual != required:
        missing = sorted(required - actual)
        extra = sorted(actual - required)
        return False, 'Roster mismatch · missing=%s extra=%s' % (
            ','.join(missing) or '-', ','.join(extra) or '-')
    if len(leaders) != 1 or leaders[0] != active_leader.lower():
        return False, 'Wrong party leader: %s' % (leaders[0] if leaders else 'unknown')
    leader = by_name.get(active_leader.lower())
    if not leader:
        return False, 'Configured leader is missing'
    if int(leader.get('region', 0)) != GATE_REGION:
        return False, 'Leader is outside the HWT gate region'
    for name in sorted(required):
        member = by_name[name]
        if int(member.get('region', 0)) != GATE_REGION:
            return False, '%s is in region %s' % (member.get('name'), member.get('region'))
        if int(member.get('player_id', 0) or 0) <= 0:
            return False, '%s is not visible near the leader' % member.get('name')
        distance = _distance(leader['x'], leader['y'], member['x'], member['y'])
        if distance > _max_distance():
            return False, '%s is %.1f units from leader' % (member.get('name'), distance)
    return True, 'Leader, roster, region, visibility and distance verified'


def _inside_party_validation(expected_region):
    required = set(expected_members) - set(entry_blocked_members)
    required.add(_own_name().lower())
    allowed = required | set(entry_blocked_members)
    party = get_party() or {}
    actual = set()
    leaders = []
    by_name = {}
    for member in party.values():
        name = str(member.get('name') or '').strip().lower()
        if not name:
            continue
        actual.add(name)
        by_name[name] = member
        if bool(member.get('leader')):
            leaders.append(name)
    if not required.issubset(actual) or not actual.issubset(allowed):
        return False, 'Inside roster mismatch'
    if len(leaders) != 1 or leaders[0] != active_leader.lower():
        return False, 'Wrong party leader inside HWT'
    for name in sorted(required):
        member = by_name[name]
        if int(member.get('region', 0) or 0) != expected_region:
            return False, '%s is not in inside region %s' % (
                member.get('name'), expected_region)
        if int(member.get('player_id', 0) or 0) <= 0:
            return False, '%s is not visible inside HWT' % member.get('name')
    return True, 'Inside roster, leader, region and visibility verified'


def _schedule_due(now):
    mode = _schedule_mode()
    target_time = _schedule_time()
    if mode == 'Disabled' or target_time is None:
        return False, ''
    if mode == 'Selected days' and DAY_KEYS[now.weekday()] not in _selected_days():
        return False, ''
    if mode == 'One time':
        target_date = _schedule_date()
        if target_date is None or now.date() != target_date:
            return False, ''
    scheduled = datetime.datetime.combine(now.date(), target_time)
    delta_seconds = (now - scheduled).total_seconds()
    tolerance_seconds = _schedule_tolerance() * 60
    if delta_seconds < 0 or delta_seconds > tolerance_seconds:
        return False, ''
    key = '%s|%s|%s' % (mode, now.date().isoformat(), target_time.strftime('%H:%M'))
    return key != last_schedule_key, key


def _next_schedule_text(now=None):
    now = now or datetime.datetime.now()
    mode = _schedule_mode()
    target_time = _schedule_time()
    if mode == 'Disabled':
        return 'Disabled'
    if target_time is None:
        return 'Invalid time'
    if mode == 'One time':
        target_date = _schedule_date()
        return ('Invalid date' if target_date is None else
                '%s %s' % (target_date.isoformat(), target_time.strftime('%H:%M')))
    for offset in range(0, 8):
        date_value = now.date() + datetime.timedelta(days=offset)
        candidate = datetime.datetime.combine(date_value, target_time)
        if candidate <= now:
            continue
        if mode == 'Selected days' and DAY_KEYS[candidate.weekday()] not in _selected_days():
            continue
        return candidate.strftime('%Y-%m-%d %H:%M')
    return 'No selected day'


def _update_schedule_labels():
    QtBind.setText(
        gui, lblNextRun,
        fixed_width_text('<font color="%s"><b>Next:</b> %s</font>' %
                         (COLOR_TEXT, _next_schedule_text()), 360))
    QtBind.setText(
        gui, lblLastRun,
        fixed_width_text('<font color="%s"><b>Last key:</b> %s</font>' %
                         (COLOR_MUTED, last_schedule_key or '-'), 360))


def event_loop():
    global deadline, party_stable_since, last_ready_send_at
    global last_validation_detail
    global last_gate_debug, last_party_debug, profile_deadline
    global last_schedule_key, schedule_next_check_at
    global inside_region, last_inside_send_at, last_enter_send_at, active_difficulty
    global member_entry_command_at, member_entry_command_started
    global trace_start_at
    global completed_runs, leader_outside_ready
    global finalize_profile_deadline, finalize_return_started, finalize_town_since
    global early_finish_reason, gate_path_retry_at
    autosave.tick()
    now = time.time()

    if now >= schedule_next_check_at:
        schedule_next_check_at = now + 1.0
        _update_schedule_labels()
        if (_is_controller_role() and QtBind.isChecked(gui, cbxArmed) and
                state in (STATE_IDLE, STATE_COMPLETE, STATE_FAILED)):
            due, schedule_key = _schedule_due(datetime.datetime.now())
            if due:
                last_schedule_key = schedule_key
                _debug('Scheduled run triggered: %s' % schedule_key)
                start_clicked()

    if state == STATE_TRAVEL_PROFILE:
        if str(get_profile() or '') == _travel_profile():
            profile_deadline = 0.0
            _debug('Slot profile confirmed: %s' % _travel_profile())
            _run_gate_script()
        elif profile_deadline and now >= profile_deadline:
            profile_deadline = 0.0
            _fail('Slot profile switch timed out: %s' % _travel_profile())

    if state == STATE_GATE_PROFILE:
        if str(get_profile() or '') == _gate_profile():
            profile_deadline = 0.0
            _debug('HWT profile confirmed: %s' % _gate_profile())
            _finish_gate_confirmation(pending_gate_detail or 'Gate confirmed')
        elif profile_deadline and now >= profile_deadline:
            profile_deadline = 0.0
            _fail('HWT profile switch timed out: %s' % _gate_profile())

    if (active_run_id and state == STATE_TRAVELING and
            gate_path_retry_at and now >= gate_path_retry_at):
        gate_path_retry_at = 0.0
        _debug('Retrying built-in gate path after phBot pathfinder cooldown')
        _run_gate_script()

    if _is_leader_role() and active_run_id:
        for target in list(pending_prepare):
            lowered = target.lower()
            if lowered in prepare_acks:
                pending_prepare.remove(target)
                continue
            attempts = prepare_attempts.get(lowered, 0)
            if attempts >= PREPARE_MAX_ATTEMPTS:
                continue
            if now >= prepare_next_at.get(lowered, 0.0):
                _send_private(target, 'PREPARE', active_start_mode)
                prepare_attempts[lowered] = attempts + 1
                prepare_next_at[lowered] = now + PREPARE_RETRY_SECONDS
                break

    if active_run_id and state == STATE_TRAVELING:
        confirmed, detail = _gate_evidence()
        gate_debug = '%s|%s' % (confirmed, detail)
        if gate_debug != last_gate_debug:
            last_gate_debug = gate_debug
            _debug('Gate probe changed: %s position=%s' % (gate_debug, get_position()))
        if confirmed:
            _confirm_gate(detail)

    if (_is_member_role() and active_run_id and
            state == STATE_GATE_READY and now - last_ready_send_at >= 5.0):
        _send_private(active_leader, 'GATE_READY', _own_name())
        last_ready_send_at = now

    if (_is_controller_role() and active_run_id and
            state == STATE_WAITING_PARTY):
        party_debug = _party_debug_snapshot()
        if party_debug != last_party_debug:
            last_party_debug = party_debug
            _debug('Party snapshot changed: %s' % party_debug)
        own = _own_name().lower()
        all_ready = expected_members.issubset(gate_ready_members) and own in gate_ready_members
        party_valid, validation_detail = ((True, 'Solo gate verified')
                                           if _is_solo_role()
                                           else _party_validation())
        if all_ready and party_valid:
            if not party_stable_since:
                party_stable_since = now
                _set_status(STATE_WAITING_PARTY,
                            'Party verified; checking %d sec stability' % _stable_seconds(),
                            COLOR_WARNING)
            elif now - party_stable_since >= _stable_seconds():
                party_stable_since = 0.0
                inside_ready_members.clear()
                inside_region = 0
                active_difficulty = _hwt_difficulty()
                deadline = now + ENTRY_TIMEOUT_SECONDS
                _debug('Gate assembly complete; leader entry starting: difficulty=%s' %
                       active_difficulty)
                _start_entry_teleport(active_difficulty, STATE_LEADER_ENTERING)
        else:
            party_stable_since = 0.0
            detail = ('Waiting for gate confirmations' if not all_ready
                      else validation_detail)
            if detail != last_validation_detail:
                last_validation_detail = detail
                log('[%s] Assembly check: %s' % (pName, detail))

    if (_is_controller_role() and active_run_id and
            state == STATE_LEADER_ENTERING):
        position = get_position() or {}
        current_region = int(position.get('region', 0) or 0)
        if current_region > 0 and current_region != GATE_REGION:
            stop_script()
            inside_region = current_region
            inside_ready_members.add(_own_name().lower())
            deadline = now + ENTRY_TIMEOUT_SECONDS
            argument = '%s;%s' % (active_difficulty, inside_region)
            for member in _member_names():
                _send_private(member, 'ENTER', argument)
            last_enter_send_at = now
            _set_status(STATE_WAITING_INSIDE,
                        'Leader inside region %s; waiting for members' % inside_region,
                        COLOR_WARNING)
            _debug('Leader entry confirmed: position=%s npcs=%s' %
                   (position, get_npcs()))

    if (_is_member_role() and active_run_id and
            state == STATE_MEMBER_ENTERING):
        position = get_position() or {}
        current_region = int(position.get('region', 0) or 0)
        if inside_region > 0 and current_region == inside_region:
            _confirm_member_inside(position)
        elif (not member_entry_command_started and member_entry_command_at and
              now >= member_entry_command_at):
            if current_region == GATE_REGION:
                gate_confirmed, gate_detail = _gate_evidence()
                if gate_confirmed:
                    member_entry_command_started = True
                    _debug('FControl grace expired at stable gate; starting FAutoHWT fallback entry')
                    _start_entry_teleport(active_difficulty, STATE_MEMBER_ENTERING)
                else:
                    _debug('Fallback entry deferred; gate scene is not stable: %s' %
                           gate_detail)
                    member_entry_command_at = now + 1.0
            elif current_region <= 0:
                # A zero/unknown region commonly means the teleport scene is loading.
                # Never issue a second teleport until a stable region is available.
                pass

    if (_is_member_role() and active_run_id and
            state == STATE_WAITING_INSIDE and
            now - last_inside_send_at >= 5.0):
        _send_private(active_leader, 'INSIDE_READY', _own_name())
        last_inside_send_at = now

    if (_is_controller_role() and active_run_id and
            state == STATE_WAITING_INSIDE):
        required = set(expected_members) - set(entry_blocked_members)
        required.add(_own_name().lower())
        if now - last_enter_send_at >= 5.0:
            argument = '%s;%s' % (active_difficulty, inside_region)
            for member in _active_member_names():
                if member.lower() not in inside_ready_members:
                    _send_private(member, 'ENTER', argument)
            last_enter_send_at = now
        all_inside_ready = required.issubset(inside_ready_members)
        party_valid, validation_detail = ((True, 'Solo inside region verified')
                                           if _is_solo_role()
                                           else _inside_party_validation(inside_region))
        if all_inside_ready and party_valid:
            if not party_stable_since:
                party_stable_since = now
                _set_status(STATE_WAITING_INSIDE,
                            'Inside party verified; checking %d sec stability' %
                            _stable_seconds(), COLOR_WARNING)
            elif now - party_stable_since >= _stable_seconds():
                party_stable_since = 0.0
                if _is_solo_role():
                    _debug('Solo inside verification complete; starting HWT script')
                    _run_inside_script()
                else:
                    for member in _active_member_names():
                        _send_private(member, 'TRACE_PREPARE')
                    trace_result = phBotChat.Party('T')
                    if trace_result is False:
                        for member in _member_names():
                            _send_private(member, 'ABORT')
                        _fail('FControl trace command could not be sent')
                        return
                    trace_start_at = now + TRACE_WAIT_SECONDS
                    deadline = trace_start_at + 30.0
                    _set_status(STATE_TRACE_WAIT,
                                'Trace sent; starting HWT scripts in 10 sec',
                                COLOR_WARNING)
                    _debug('FControl trace command sent: channel=Party result=%s region=%s' %
                           (trace_result, inside_region))
        else:
            party_stable_since = 0.0
            detail = ('Waiting for inside confirmations' if not all_inside_ready
                      else validation_detail)
            if detail != last_validation_detail:
                last_validation_detail = detail
                log('[%s] Inside check: %s' % (pName, detail))

    if (_is_leader_role() and active_run_id and state == STATE_TRACE_WAIT and
            trace_start_at and now >= trace_start_at):
        trace_start_at = 0.0
        _run_inside_script()

    if (_is_controller_role() and active_run_id and
            state == STATE_WAITING_DUNGEON):
        if _own_name().lower() in dungeon_ready_members:
            command, language, error = _exit_command(active_difficulty)
            if error:
                _fail(error)
            else:
                stop_script()
                if start_script(command + '\n') is False:
                    _fail('Leader exit teleport could not be started')
                else:
                    deadline = now + EXIT_TIMEOUT_SECONDS
                    _set_status(STATE_LEADER_EXITING,
                                'Leader exiting HWT (%s)' % language,
                                COLOR_WARNING)
                    _debug('Leader exit command started: %s' % command)

    if (_is_controller_role() and active_run_id and state == STATE_LEADER_EXITING):
        current_region = int((get_position() or {}).get('region', 0) or 0)
        if current_region == GATE_REGION:
            stop_script()
            leader_outside_ready = True
            outside_ready_members.clear()
            for member in _member_names():
                _send_private(member, 'EXIT_MEMBERS')
            lp_result = True if _is_solo_role() else phBotChat.Party('LP')
            deadline = now + EXIT_TIMEOUT_SECONDS
            _debug('Member leave-party command sent: result=%s' % lp_result)
            if early_finish_reason or completed_runs + 1 >= _runs_per_cycle():
                _set_status(STATE_WAITING_EXIT,
                            ('%s; waiting for members outside' % early_finish_reason
                             if early_finish_reason else
                             'Final run; waiting for members outside'),
                            COLOR_WARNING)
            else:
                _run_return_script()

    if (_is_member_role() and active_run_id and
            state == STATE_WAITING_EXIT):
        current_region = int((get_position() or {}).get('region', 0) or 0)
        if current_region == GATE_REGION and now - last_inside_send_at >= 5.0:
            _send_private(active_leader, 'OUTSIDE_READY', _own_name())
            last_inside_send_at = now

    if (_is_controller_role() and active_run_id and state == STATE_RETURNING_GATE):
        confirmed, detail = _gate_evidence()
        if confirmed:
            stop_script()
            leader_outside_ready = True
            _set_status(STATE_WAITING_EXIT,
                        'Leader at gate; waiting for members outside',
                        COLOR_WARNING)

    if (_is_controller_role() and active_run_id and state == STATE_WAITING_EXIT):
        if (leader_outside_ready and
                expected_members.issubset(outside_ready_members)):
            if not early_finish_reason:
                completed_runs += 1
            _debug('HWT run completed: %s/%s' %
                   (completed_runs, _runs_per_cycle()))
            if early_finish_reason or completed_runs >= _runs_per_cycle():
                for member in _member_names():
                    if early_finish_reason:
                        _send_private(member, 'FINALIZE_EARLY', early_finish_reason)
                    else:
                        _send_private(member, 'FINALIZE', str(completed_runs))
                _begin_finalize()
            else:
                gate_ready_members.clear()
                inside_ready_members.clear()
                dungeon_ready_members.clear()
                outside_ready_members.clear()
                leader_outside_ready = False
                for member in _member_names():
                    _send_private(member, 'NEXT_RUN', str(completed_runs))
                confirmed, detail = _gate_evidence()
                if confirmed:
                    _finish_gate_confirmation(detail)
                else:
                    _fail('Leader next-run gate check failed: %s' % detail)

    if state == STATE_FINALIZING:
        slot_profile = _travel_profile()
        if str(get_profile() or '') == slot_profile:
            finalize_profile_deadline = 0.0
            if not finalize_return_started:
                result = use_return_scroll()
                if result is False:
                    _fail('Return Scroll could not be used')
                else:
                    finalize_return_started = True
                    _set_status(STATE_FINALIZING,
                                'Return Scroll used; waiting for town',
                                COLOR_WARNING)
            else:
                current_region = int((get_position() or {}).get('region', 0) or 0)
                if current_region > 0 and current_region != GATE_REGION:
                    if not finalize_town_since:
                        finalize_town_since = now
                    elif now - finalize_town_since >= 5.0:
                        deadline = 0.0
                        if QtBind.isChecked(gui, cbxStartBotAfter):
                            start_bot()
                        completion_detail = (early_finish_reason or
                                             'HWT cycle complete: %s/%s' %
                                             (completed_runs, _runs_per_cycle()))
                        _set_status(STATE_COMPLETE, completion_detail,
                                    COLOR_SUCCESS)
                else:
                    finalize_town_since = 0.0
        elif finalize_profile_deadline and now >= finalize_profile_deadline:
            _fail('Slot Profile switch timed out after HWT')

    if deadline and now >= deadline and state not in (STATE_IDLE, STATE_COMPLETE, STATE_FAILED):
        if state in (STATE_LEADER_ENTERING, STATE_MEMBER_ENTERING):
            _finish_early('HWT entry timed out after 120 sec')
        elif state == STATE_WAITING_INSIDE and _is_controller_role():
            missing_members = (set(expected_members) -
                               set(inside_ready_members))
            if missing_members:
                entry_blocked_members.update(missing_members)
                early_finish_reason = 'HWT entry timed out after 120 sec'
                deadline = 0.0
                party_stable_since = 0.0
                _set_status(STATE_WAITING_INSIDE,
                            'Entry timeout; continuing with entered members',
                            COLOR_WARNING)
                _debug('Timed-out members excluded from current run: %s' %
                       ','.join(sorted(missing_members)))
            else:
                _finish_early('HWT entry timed out after 120 sec')
        elif state in (STATE_LEADER_EXITING,
                     STATE_WAITING_EXIT, STATE_RETURNING_GATE):
            _fail('HWT entry timed out')
        elif state == STATE_TRACE_WAIT:
            _fail('HWT trace/script start timed out')
        elif state == STATE_WAITING_DUNGEON:
            _fail('Dungeon completion synchronization timed out')
        elif state == STATE_FINALIZING:
            _fail('Final Slot Profile/Return Scroll timed out')
        else:
            _fail('Gate assembly timed out')
    _update_live()


def joined_game():
    autosave.enter()


def disconnected():
    if state not in (STATE_IDLE, STATE_COMPLETE):
        _fail('Disconnected')


def finished():
    if state == STATE_TRAVELING:
        stop_script()
    elif state == STATE_RUNNING_HWT:
        _fail('HWT script ended without FHWTG_DUNGEON_COMPLETE')


gui = QtBind.init(__name__, pName)
gate_screen_widgets = []
schedule_screen_widgets = []
schedule_day_widgets = []

QtBind.createLabel(gui, '<b>%s v%s</b>' % (__silkbot_name__, pVersion), 10, 10)
QtBind.createLabel(gui, 'Made By Silkbot', 665, 10)
QtBind.createLineEdit(gui, '', 10, 37, 750, 1)
QtBind.createLabel(gui, 'HWT flow', 165, 10)
btnSchedule = QtBind.createButton(gui, 'show_schedule_clicked', 'Schedule and Profiles', 520, 8)
btnGateBack = QtBind.createButton(gui, 'show_gate_clicked', 'Gate Setup', OFFSCREEN_X, 8)


def _put(widget, x, y):
    gate_screen_widgets.append((widget, x, y))
    return widget


def _put_later(widget, x, y):
    schedule_screen_widgets.append((widget, x, y))
    QtBind.move(gui, widget, OFFSCREEN_X, y)
    return widget


def _gate_label(text, x, y, width=None, lines=1):
    return _put(QtBind.createLabel(gui, text, x, y, width, lines), x, y)


def _later_label(text, x, y, width=None):
    return _put_later(QtBind.createLabel(gui, text, x, y, width), x, y)


_gate_label('<b>RUN MODE AND LEADER</b>', 10, 48)
cbxArmed = _put(QtBind.createCheckBox(gui, 'armed_changed', 'Armed (accept leader start)', 10, 72), 10, 72)
cbxLeader = _put(QtBind.createCheckBox(gui, 'role_leader_changed', 'Party Leader', 10, 96), 10, 96)
cbxMember = _put(QtBind.createCheckBox(gui, 'role_member_changed', 'Party Member', 135, 96), 135, 96)
cbxSolo = _put(QtBind.createCheckBox(gui, 'role_solo_changed', 'Solo', 270, 96), 270, 96)
QtBind.setChecked(gui, cbxArmed, True)
QtBind.setChecked(gui, cbxMember, True)
_gate_label('Leader name', 10, 126)
tbxLeaderName = _put(QtBind.createLineEdit(gui, '', 135, 124, 215, 22), 135, 124)

_gate_label('<b>GATE ROUTE</b>', 10, 156)
cmbScript = _put(QtBind.createCombobox(gui, 10, 180, 255, 22), 10, 180)
btnRefresh = _put(QtBind.createButton(gui, 'refresh_clicked', 'Refresh', 275, 179), 275, 179)
_gate_label('Timeout', 10, 212)
tbxTimeout = _put(QtBind.createLineEdit(gui, '900', 135, 210, 48, 22), 135, 210)
_gate_label('sec', 189, 212)
_gate_label('Party stable', 10, 238)
tbxStable = _put(QtBind.createLineEdit(gui, '5', 135, 236, 48, 22), 135, 236)
_gate_label('sec', 189, 238)

_put(QtBind.createLineEdit(gui, '', 375, 48, 1, 210), 375, 48)
_gate_label('<b>EXPECTED MEMBERS</b>', 400, 48)
tbxMemberName = _put(QtBind.createLineEdit(gui, '', 400, 73, 190, 22), 400, 73)
btnAddMember = _put(QtBind.createButton(gui, 'add_member_clicked', 'Add', 600, 72), 600, 72)
btnRemoveMember = _put(QtBind.createButton(gui, 'remove_member_clicked', 'Remove', 685, 72), 685, 72)
lstMembers = _put(QtBind.createList(gui, 400, 103, 360, 95), 400, 103)
btnImportParty = _put(QtBind.createButton(gui, 'import_party_clicked', 'Import Auto Party', 400, 206), 400, 206)
_gate_label('Max distance', 400, 238)
tbxDistance = _put(QtBind.createLineEdit(gui, '50', 560, 236, 48, 22), 560, 236)

_put(QtBind.createLineEdit(gui, '', 10, 268, 750, 1), 10, 268)
btnStart = _put(QtBind.createButton(gui, 'start_clicked', 'Leader Start', 10, 278), 10, 278)
btnStartFromGate = _put(QtBind.createButton(gui, 'start_from_gate_clicked', 'Start From Gate', 135, 278), 135, 278)
btnStop = _put(QtBind.createButton(gui, 'stop_clicked', 'Stop', 275, 278), 275, 278)
lblStatus = _gate_label('<b>IDLE</b><br>Ready', 10, 312, 740, 3)
lblReady = _gate_label('<b>Gate:</b> 0/0 · <b>Inside:</b> 0/0', 10, 370, 740)
lblParty = _gate_label('<b>Party:</b> 0/0 · <b>Run:</b> 0/0', 10, 396, 740)

# Schedule & Profiles screen (created offscreen, shown with QtBind.move).
_later_label('<b>PROFILES</b>', 10, 48)
btnRefreshProfiles = _put_later(QtBind.createButton(gui, 'refresh_profiles_clicked', 'Refresh', 275, 46), 275, 46)
_later_label('Slot profile', 10, 81)
cmbTravelProfile = _put_later(QtBind.createCombobox(gui, 135, 78, 215, 22), 135, 78)
_later_label('HWT profile', 10, 111)
cmbGateProfile = _put_later(QtBind.createCombobox(gui, 135, 108, 215, 22), 135, 108)
_later_label('Custom HWT route', 10, 141)
cmbInsideScript = _put_later(QtBind.createCombobox(gui, 135, 138, 215, 22), 135, 138)
_later_label('Custom return route', 10, 171)
cmbReturnScript = _put_later(QtBind.createCombobox(gui, 135, 168, 215, 22), 135, 168)
# not used by the plugin yet, never shown
cmbAfterProfile = QtBind.createCombobox(gui, OFFSCREEN_X, 134, 180, 20)
cbxApplyAfter = QtBind.createCheckBox(
    gui, 'schedule_setting_changed', 'Apply after dungeon (future)', OFFSCREEN_X, 166)

_later_label('<b>HWT ENTRY</b>', 10, 206)
_later_label('Runs', 10, 233)
tbxRuns = _put_later(QtBind.createLineEdit(gui, '5', 135, 231, 48, 22), 135, 231)
_later_label('Difficulty', 10, 263)
cmbDifficulty = _put_later(QtBind.createCombobox(gui, 135, 260, 140, 22), 135, 260)
for difficulty in HWT_DIFFICULTIES:
    QtBind.append(gui, cmbDifficulty, difficulty)
QtBind.setText(gui, cmbDifficulty, 'Beginner')
_later_label('Language', 10, 293)
cmbTeleportLanguage = _put_later(QtBind.createCombobox(gui, 135, 290, 140, 22), 135, 290)
for teleport_language in TELEPORT_LANGUAGES:
    QtBind.append(gui, cmbTeleportLanguage, teleport_language)
QtBind.setText(gui, cmbTeleportLanguage, 'Auto')
cbxStartBotAfter = _put_later(QtBind.createCheckBox(
    gui, 'schedule_setting_changed', 'Start bot after HWT completion', 10, 322), 10, 322)

_put_later(QtBind.createLineEdit(gui, '', 375, 48, 1, 296), 375, 48)
_later_label('<b>SCHEDULE</b>', 400, 48)
_later_label('Mode', 400, 81)
cmbScheduleMode = _put_later(QtBind.createCombobox(gui, 490, 78, 170, 22), 490, 78)
for schedule_mode in SCHEDULE_MODES:
    QtBind.append(gui, cmbScheduleMode, schedule_mode)
QtBind.setText(gui, cmbScheduleMode, 'Disabled')
_later_label('Time', 400, 111)
tbxScheduleTime = _put_later(QtBind.createLineEdit(gui, '05:00', 490, 109, 64, 22), 490, 109)
_later_label('Tolerance', 580, 111)
tbxTolerance = _put_later(QtBind.createLineEdit(gui, '2', 660, 109, 48, 22), 660, 109)
_later_label('min', 714, 111)
_later_label('One-time date', 400, 141)
tbxScheduleDate = _put_later(QtBind.createLineEdit(gui, '', 490, 139, 110, 22), 490, 139)
_later_label('Selected days', 400, 171)
for index, day_key in enumerate(DAY_KEYS):
    schedule_day_widgets.append(_put_later(QtBind.createCheckBox(
        gui, 'schedule_setting_changed', day_key, 400 + index * 50, 195), 400 + index * 50, 195))
lblNextRun = _later_label('<b>Next:</b> Disabled', 400, 233, 360)
lblLastRun = _later_label('<b>Last key:</b> -', 400, 259, 360)

refresh_scripts()
_refresh_profiles(get_profile(), None, None)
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


autosave = SilkbotAutosave(pName, read_settings, show_settings, old=_old_settings)


# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 FaDVb4Mf0Uv06PP6RmBCgDUAGG4dIb8w50Ug-ejeBX2K28ZECsze0xlzXXdRGcbO0NP5lqc7YwW1uWE63CflyQ
