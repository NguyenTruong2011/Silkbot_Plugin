# Name: TrAutoTrade
# Description: Automates town-specific trade NPC click sequences and paired travel scripts.
# Author: Silkbot
# Version: 1.2
#
# Silkbot edition of the phBot plugin 'FAutoTrade' (FAutoTrade.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the settings save themselves 1 s after the last change, one file per character (no Save button).
# "Update scripts" is what the Save button did besides saving: it writes the "par" lines into the two trade scripts.
# 1.2 (S69, 2026-12-26): the page in Vietnamese and laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrAutoTrade'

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
    'Command:': 'Tên lệnh:',
    'NPC:': 'NPC:',
    'Load NPC': 'Tìm NPC',
    'NPC X:': 'NPC X:',
    'Get Position Npc': 'Lấy vị trí đứng',
    'Delay': 'Chờ (s)',
    'Rep': 'Lần',
    'Open NPC': 'Mở NPC',
    'Sell Goods': 'Bán hàng',
    'Yes, sell': 'Đồng ý bán',
    'Select Goods': 'Chọn hàng',
    'Trade Pet Slot': 'Ô pet chở hàng',
    'Scale Button': 'Nút số lượng',
    'Star Select': 'Chọn số sao',
    'Confirm': 'Xác nhận',
    'Add/Update': 'Thêm / Lưu',
    'Delete': 'Xóa',
    'Edit': 'Sửa',
    'Auto Start': 'Bắt đầu',
    'Stop': 'Dừng',
    'Saved Commands:': 'Các lệnh đã lưu:',
    'Notifications': 'Thông báo',
    'Town': 'Thành',
    'Command': 'Lệnh',
    'Script': 'Script',
    'Refresh Scripts': 'Làm mới script',
    'Update scripts': 'Cập nhật script',
    'Limit Trade:': 'Số chuyến tối đa:',
    'Done:': 'Đã đi:',
    'Pet:': 'Pet:',
    'Pet Load': 'Tìm pet',
    'Script Death:': 'Script khi chết:',
    'Char Death': 'Khi nhân vật chết',
    'Pet Death': 'Khi pet chở hàng chết',
    'Status:': 'Trạng thái:',
    'Char:': 'Nhân vật:',
    'Window:': 'Cửa sổ:',
    'Idle': 'Đang nghỉ',
    'Ready': 'Sẵn sàng',
    '{} [{} clicks] NPC:{}': '{} [{} lần bấm] NPC: {}',
    'Back': 'Quay lại',
    'Enable Discord': 'Gửi qua Discord',
    'Webhook URL:': 'Địa chỉ webhook:',
    'Test Discord': 'Gửi thử Discord',
    'Enable Telegram': 'Gửi qua Telegram',
    'Bot Token:': 'Token của bot:',
    'Chat ID:': 'Chat ID:',
    'Test Telegram': 'Gửi thử Telegram',
    'Notify me about': 'Báo cho tôi khi',
    'Start / Stop': 'Bắt đầu / dừng',
    'Trip completed / limit': 'Xong chuyến / đủ số chuyến',
    'Character / transport death': 'Nhân vật / pet chở hàng chết',
    'Script / pet errors': 'Lỗi script / pet',
    'Settings are stored per character.': 'Cài đặt được lưu riêng cho từng nhân vật.',
    'Enter a valid Discord webhook URL.': 'Địa chỉ webhook Discord chưa đúng.',
    'Discord test queued.': 'Đã gửi thử Discord.',
    'Enter a valid Telegram token and Chat ID.': 'Token hoặc Chat ID Telegram chưa đúng.',
    'Telegram test queued.': 'Đã gửi thử Telegram.',
    'Discord test notification is working.': 'Thông báo Discord hoạt động tốt.',
    'Telegram test notification is working.': 'Thông báo Telegram hoạt động tốt.',
    'Transport pet could not be summoned.': 'Không gọi được pet chở hàng.',
    'Move mouse to Click {}... (3s)': 'Đưa chuột tới chỗ bấm {}... (3 giây)',
    'Click {}: {},{}': 'Chỗ bấm {}: {},{}',
    'Click {}: x={} y={}': 'Chỗ bấm {}: x={} y={}',
    'Reading in-game position...': 'Đang đọc vị trí trong game...',
    'NPC Stop pos: {},{}': 'Chỗ đứng gần NPC: {},{}',
    'Not in game!': 'Chưa vào game!',
    'No pairs configured!': 'Chưa chọn thành / lệnh / script!',
    'Auto Start!': 'Đã bắt đầu!',
    'AutoTrade started (pair {}).': 'AutoTrade đã bắt đầu (cặp {}).',
    'Stopped.': 'Đã dừng.',
    'AutoTrade stopped.': 'AutoTrade đã dừng.',
    'Stopped. Party left — disable "Leave Party on Stop" in phBot!': 'Đã dừng. Nhân vật đã rời tổ đội!',
    'Stopped. {}': 'Đã dừng. {}',
    'Refreshed!': 'Đã làm mới!',
    'Pets loaded!': 'Đã tìm pet!',
    'NPCs loaded!': 'Đã tìm NPC!',
    'Scripts updated!': 'Đã cập nhật script!',
    'Enter command!': 'Hãy gõ tên lệnh!',
    'Saved: {}': 'Đã lưu: {}',
    'Select a command first!': 'Hãy chọn một lệnh trước!',
    'Editing: {}': 'Đang sửa: {}',
    'No game window!': 'Không thấy cửa sổ game!',
    'Summoning...': 'Đang gọi pet...',
    'Active': 'Đã gọi pet',
    'Failed': 'Không gọi được',
    'Walking near {}...': 'Đang đi tới gần {}...',
    'Clicking ({})...': 'Đang bấm ({})...',
    'Done': 'Xong',
    'Pair {}: {}...': 'Cặp {}: {}...',
    'Training script was not found: {}': 'Không thấy script: {}',
    'Bot started: {}': 'Đã Start Bot: {}',
    'Training script could not be started: {}': 'Không chạy được script: {}',
    'Trip #{} completed.': 'Xong chuyến {}.',
    'Trade limit reached: {}/{} trips.': 'Đã đủ số chuyến: {}/{}.',
    'Done! {} trips completed.': 'Xong! Đã đi {} chuyến.',
    'Transport died → starting: {}': 'Pet chở hàng chết, chạy: {}',
    'Waiting for {}...': 'Chờ tới {}...',
    'Character recovery script started: {}': 'Nhân vật chết, đã chạy script: {}',
    'Recovery script was not found: {}': 'Không thấy script khi chết: {}',
    'Starting bot...': 'Đang Start Bot...',
    'Bot started!': 'Đã Start Bot!',
    'Trip #{} completed; moving to pair {}.': 'Xong chuyến {}, sang cặp {}.',
    'Stopped by user.': 'Bạn đã dừng.',
    'Died — waiting {}s...': 'Đã chết, chờ {} giây...',
    'Return scroll used → waiting 5s...': 'Đã dùng cuộn về thành, chờ 5 giây...',
    'Recovery script could not be started: {}': 'Không chạy được script khi chết: {}',
    'Character died; recovery sequence started.': 'Nhân vật chết, đang xử lý.',
    'Died — starting death sequence...': 'Đã chết, đang xử lý...',
    'Transport died; recovery sequence started.': 'Pet chở hàng chết, đang xử lý.',
    'Transport died → returning to town...': 'Pet chở hàng chết, đang về thành...',
    'Game window input BLOCKED': 'Đã khóa chuột / phím của cửa sổ game',
    'Game window input RELEASED': 'Đã mở khóa chuột / phím của cửa sổ game',
    'block_input error: {}': 'Lỗi khi khóa cửa sổ game: {}',
    'WARNING: unknown pet type for "{}" — using {}': 'Lưu ý: chưa biết loại pet "{}", dùng {}',
    'Pet summoned successfully.': 'Đã gọi pet.',
    'Pet summon failed after all retries!': 'Thử nhiều lần vẫn không gọi được pet!',
    'AutoTransportPet error: {}': 'Lỗi khi gọi pet: {}',
    'Pet not found in bag!': 'Không thấy pet trong túi!',
    'Pet summon error: {}': 'Lỗi khi gọi pet: {}',
    'pet dismiss error: {}': 'Lỗi khi cất pet: {}',
    'Settings loaded.': 'Đã nạp cài đặt.',
    'Discord notification failed ({}).': 'Không gửi được thông báo Discord ({}).',
    'Telegram notification failed ({}).': 'Không gửi được thông báo Telegram ({}).',
    'cap error: {}': 'Lỗi khi lấy chỗ bấm: {}',
    'cap_game_pos error: {}': 'Lỗi khi lấy vị trí: {}',
    'Auto Start → pair {} (town="{}")': 'Bắt đầu cặp {} (thành "{}")',
    'stop_bot error: {}': 'Lỗi khi dừng bot: {}',
    'Auto Stop — everything halted.': 'Đã dừng hết.',
    'Party left after stop: {}': 'Dừng xong thì rời tổ đội: {}',
    'Not found: {}': 'Không thấy: {}',
    'pet check error: {}': 'Lỗi khi xem pet: {}',
    'walk error: {}': 'Lỗi khi đi: {}',
    'Pair {}: town="{}" cmd="{}" scr="{}"': 'Cặp {}: thành "{}" lệnh "{}" script "{}"',
    'Script not found: {}': 'Không thấy script: {}',
    'Starting script "{}"': 'Chạy script "{}"',
    'start error: {}': 'Lỗi khi bắt đầu: {}',
    'Reached {}/{} trips → Auto Stop!': 'Đã đủ {}/{} chuyến, tự dừng!',
    'Transport died → death script: {}': 'Pet chở hàng chết, chạy script: {}',
    'Death script started: {}': 'Đã chạy script khi chết: {}',
    'death script error: {}': 'Lỗi script khi chết: {}',
    'Timeout waiting for "{}" — starting Pair {} anyway': 'Chờ tới "{}" quá lâu, vẫn chạy cặp {}',
    'Died → starting death sequence': 'Đã chết, đang xử lý',
    'Death script not found: {}': 'Không thấy script khi chết: {}',
    'char death error: {}': 'Lỗi khi xử lý nhân vật chết: {}',
    'par: no digit found in arguments {}': 'Lệnh par: không có số trong {}',
    'par {}: invalid pair index': 'Lệnh par {}: không có cặp này',
    'Trip #{} done → par {}': 'Xong chuyến {}, sang cặp {}',
    'Script: par {} → waiting for bot stop then town arrival': 'Script gọi cặp {}: chờ bot dừng rồi chờ tới thành',
    'par {}: waiting for town "{}"...': 'Cặp {}: chờ tới thành "{}"...',
    'par {}: timeout waiting for "{}" — starting anyway': 'Cặp {}: chờ tới "{}" quá lâu, vẫn chạy',
    'par {}: arrived at "{}"': 'Cặp {}: đã tới "{}"',
    'par error: {}': 'Lỗi lệnh par: {}',
    '{} — Ready.': '{} sẵn sàng.',
    'Death detected — waiting {}s...': 'Đã chết, chờ {} giây...',
    'No death script → restarting auto...': 'Không có script khi chết, chạy lại từ đầu...',
    'Transport died → starting death sequence': 'Pet chở hàng chết, đang xử lý',
}
QtBind = SilkbotPage(QtBind, _VI)
log = QtBind.logger(log)


import ctypes, ctypes.wintypes

import time, threading, json, os, struct
import webbrowser
import urllib.request, urllib.parse


pName    = 'FAutoTrade'
pVersion = '1.2'
DISCORD_URL = ''


WM_MOUSEMOVE   = 0x0200

WM_LBUTTONDOWN = 0x0201

WM_LBUTTONUP   = 0x0202

MK_LBUTTON     = 0x0001

user32   = ctypes.windll.user32



# ============================================================



# ============================================================

_input_blocked  = False

_input_lock     = threading.Lock()

GWL_STYLE       = -16

WS_DISABLED     = 0x08000000



def _block_input(block: bool):


    global _input_blocked

    with _input_lock:

        if block == _input_blocked:

            return

        hwnd = _get_hwnd()

        if not hwnd:

            return

        try:

            style = user32.GetWindowLongW(hwnd, GWL_STYLE)

            if block:

                new_style = style | WS_DISABLED

            else:

                new_style = style & ~WS_DISABLED

            user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)

            _input_blocked = block

            state = 'BLOCKED 🔒' if block else 'RELEASED 🔓'

            log(f'[AutoTrade] Game window input {state}')

        except Exception as e:

            log(f'[AutoTrade] ❌ block_input error: {e}')





# ============================================================

#  GUI

# ============================================================

gui = QtBind.init(__name__, pName)



# ── Dummy vars ──────────────────────────────────────────────

tbx_cmd = tbx_npc = btn_load_npcs = None

tbx_npc_x = tbx_npc_y = btn_cap_npc = None

tbx_max_trips = lbl_trips_done = None

tbx_x1 = tbx_y1 = tbx_d1 = tbx_r1 = None

tbx_x2 = tbx_y2 = tbx_d2 = tbx_r2 = None

tbx_x3 = tbx_y3 = tbx_d3 = tbx_r3 = None

tbx_x4 = tbx_y4 = tbx_d4 = tbx_r4 = None

tbx_x5 = tbx_y5 = tbx_d5 = tbx_r5 = None

tbx_x6 = tbx_y6 = tbx_d6 = tbx_r6 = None

tbx_x7 = tbx_y7 = tbx_d7 = tbx_r7 = None

btn_cap1 = btn_cap2 = btn_cap3 = btn_cap4 = btn_cap5 = None

tbx_x8 = tbx_y8 = tbx_d8 = tbx_r8 = None

btn_cap6 = btn_cap7 = btn_cap8 = None

btn_add = btn_del = None

chk_pairs = btn_refresh_scripts = btn_save_pairs = None

tbx_town1 = tbx_pc1 = tbx_ps1 = None

tbx_town2 = tbx_pc2 = tbx_ps2 = None

lbl_status = lbl_char = lbl_window = None



QtBind.createLabel(gui, 'Command:', 10, 10)
tbx_cmd = QtBind.createLineEdit(gui, '', 75, 8, 125, 22)
QtBind.createLabel(gui, 'NPC:', 210, 10)
tbx_npc = QtBind.createCombobox(gui, 245, 7, 150, 22)
btn_load_npcs = QtBind.createButton(gui, 'btn_load_npcs_cb', 'Load NPC', 405, 7)
QtBind.createLabel(gui, '%s v%s' % (__silkbot_name__, pVersion), 520, 10)
QtBind.createLabel(gui, 'Made By Silkbot', 665, 10)

# NPC Stop Position
QtBind.createLabel(gui, 'NPC X:', 10, 38)
tbx_npc_x = QtBind.createLineEdit(gui, '0', 75, 36, 50, 22)
QtBind.createLabel(gui, 'Y:', 130, 38)
tbx_npc_y = QtBind.createLineEdit(gui, '0', 150, 36, 50, 22)
btn_cap_npc = QtBind.createButton(gui, 'btn_cap_npc_cb', 'Get Position Npc', 210, 35)

# Clicks
QtBind.createLabel(gui, 'X', 30, 61)
QtBind.createLabel(gui, 'Y', 85, 61)
QtBind.createLabel(gui, 'Delay', 140, 61)
QtBind.createLabel(gui, 'Rep', 190, 61)

QtBind.createLabel(gui, '1:', 10, 86)
tbx_x1 = QtBind.createLineEdit(gui, '0', 30, 84, 50, 22)
tbx_y1 = QtBind.createLineEdit(gui, '0', 85, 84, 50, 22)
tbx_d1 = QtBind.createLineEdit(gui, '1.0', 140, 84, 45, 22)
tbx_r1 = QtBind.createLineEdit(gui, '1', 190, 84, 35, 22)
btn_cap1 = QtBind.createButton(gui, 'btn_cap1_cb', 'Open NPC', 235, 83)

QtBind.createLabel(gui, '2:', 10, 111)
tbx_x2 = QtBind.createLineEdit(gui, '0', 30, 109, 50, 22)
tbx_y2 = QtBind.createLineEdit(gui, '0', 85, 109, 50, 22)
tbx_d2 = QtBind.createLineEdit(gui, '1.0', 140, 109, 45, 22)
tbx_r2 = QtBind.createLineEdit(gui, '1', 190, 109, 35, 22)
btn_cap2 = QtBind.createButton(gui, 'btn_cap2_cb', 'Sell Goods', 235, 108)

QtBind.createLabel(gui, '3:', 10, 136)
tbx_x3 = QtBind.createLineEdit(gui, '0', 30, 134, 50, 22)
tbx_y3 = QtBind.createLineEdit(gui, '0', 85, 134, 50, 22)
tbx_d3 = QtBind.createLineEdit(gui, '1.0', 140, 134, 45, 22)
tbx_r3 = QtBind.createLineEdit(gui, '1', 190, 134, 35, 22)
btn_cap3 = QtBind.createButton(gui, 'btn_cap3_cb', 'Yes, sell', 235, 133)

QtBind.createLabel(gui, '4:', 10, 161)
tbx_x4 = QtBind.createLineEdit(gui, '0', 30, 159, 50, 22)
tbx_y4 = QtBind.createLineEdit(gui, '0', 85, 159, 50, 22)
tbx_d4 = QtBind.createLineEdit(gui, '1.0', 140, 159, 45, 22)
tbx_r4 = QtBind.createLineEdit(gui, '1', 190, 159, 35, 22)
btn_cap4 = QtBind.createButton(gui, 'btn_cap4_cb', 'Select Goods', 235, 158)

QtBind.createLabel(gui, '5:', 10, 186)
tbx_x5 = QtBind.createLineEdit(gui, '0', 30, 184, 50, 22)
tbx_y5 = QtBind.createLineEdit(gui, '0', 85, 184, 50, 22)
tbx_d5 = QtBind.createLineEdit(gui, '1.0', 140, 184, 45, 22)
tbx_r5 = QtBind.createLineEdit(gui, '1', 190, 184, 35, 22)
btn_cap5 = QtBind.createButton(gui, 'btn_cap5_cb', 'Trade Pet Slot', 235, 183)

QtBind.createLabel(gui, '6:', 10, 211)
tbx_x6 = QtBind.createLineEdit(gui, '0', 30, 209, 50, 22)
tbx_y6 = QtBind.createLineEdit(gui, '0', 85, 209, 50, 22)
tbx_d6 = QtBind.createLineEdit(gui, '1.0', 140, 209, 45, 22)
tbx_r6 = QtBind.createLineEdit(gui, '1', 190, 209, 35, 22)
btn_cap6 = QtBind.createButton(gui, 'btn_cap6_cb', 'Scale Button', 235, 208)

QtBind.createLabel(gui, '7:', 10, 236)
tbx_x7 = QtBind.createLineEdit(gui, '0', 30, 234, 50, 22)
tbx_y7 = QtBind.createLineEdit(gui, '0', 85, 234, 50, 22)
tbx_d7 = QtBind.createLineEdit(gui, '1.0', 140, 234, 45, 22)
tbx_r7 = QtBind.createLineEdit(gui, '1', 190, 234, 35, 22)
btn_cap7 = QtBind.createButton(gui, 'btn_cap7_cb', 'Star Select', 235, 233)

QtBind.createLabel(gui, '8:', 10, 261)
tbx_x8 = QtBind.createLineEdit(gui, '0', 30, 259, 50, 22)
tbx_y8 = QtBind.createLineEdit(gui, '0', 85, 259, 50, 22)
tbx_d8 = QtBind.createLineEdit(gui, '1.0', 140, 259, 45, 22)
tbx_r8 = QtBind.createLineEdit(gui, '1', 190, 259, 35, 22)
btn_cap8 = QtBind.createButton(gui, 'btn_cap8_cb', 'Confirm', 235, 258)

btn_add = QtBind.createButton(gui, 'btn_add_cb', 'Add/Update', 10, 290)
btn_del = QtBind.createButton(gui, 'btn_del_cb', 'Delete', 110, 290)
QtBind.createButton(gui, 'btn_edit_cmd_cb', 'Edit', 195, 290)
btn_auto_start = QtBind.createButton(gui, 'btn_auto_start_cb', 'Auto Start', 280, 290)
btn_stop_auto = QtBind.createButton(gui, '_stop_auto_action', 'Stop', 365, 290)

# Saved Commands list
QtBind.createLabel(gui, 'Saved Commands:', 390, 38)
lst_cmds = QtBind.createList(gui, 390, 62, 370, 85)
btn_notifications = QtBind.createButton(gui, 'show_notifications_cb', 'Notifications', 390, 155)

chk_pairs = None
QtBind.createLabel(gui, 'Town', 390, 185)
QtBind.createLabel(gui, 'Command', 495, 185)
QtBind.createLabel(gui, 'Script', 600, 185)
tbx_town1 = QtBind.createCombobox(gui, 390, 209, 100, 22)
tbx_pc1 = QtBind.createCombobox(gui, 495, 209, 100, 22)
tbx_ps1 = QtBind.createCombobox(gui, 600, 209, 160, 22)
tbx_town2 = QtBind.createCombobox(gui, 390, 236, 100, 22)
tbx_pc2 = QtBind.createCombobox(gui, 495, 236, 100, 22)
tbx_ps2 = QtBind.createCombobox(gui, 600, 236, 160, 22)
for _t in ['Jangan', 'Donwhang', 'Hotan']:
    QtBind.append(gui, tbx_town1, _t)
    QtBind.append(gui, tbx_town2, _t)
btn_refresh_scripts = QtBind.createButton(gui, 'btn_refresh_scripts_cb', 'Refresh Scripts', 495, 290)
btn_save_pairs = QtBind.createButton(gui, 'btn_save_pairs_cb', 'Update scripts', 625, 290)

QtBind.createLabel(gui, 'Limit Trade:', 10, 322)
tbx_max_trips = QtBind.createLineEdit(gui, '0', 115, 320, 48, 22)
QtBind.createLabel(gui, 'Done:', 170, 322)
lbl_trips_done = QtBind.createLabel(gui, '0', 220, 322, 45)
QtBind.createLabel(gui, 'Pet:', 280, 322)
cbx_pet = QtBind.createCombobox(gui, 315, 319, 170, 22)
QtBind.createButton(gui, 'btn_load_pets_g1_cb', 'Pet Load', 495, 319)

QtBind.createLabel(gui, 'Script Death:', 10, 351)
tbx_death_scr = QtBind.createCombobox(gui, 110, 348, 160, 22)
chk_char_death = QtBind.createCheckBox(gui, '', 'Char Death', 280, 349)
chk_pet_death = QtBind.createCheckBox(gui, '', 'Pet Death', 495, 349)
QtBind.setChecked(gui, chk_char_death, True)
QtBind.setChecked(gui, chk_pet_death, True)

QtBind.createLabel(gui, 'Status:', 10, 380)
lbl_status = QtBind.createLabel(gui, 'Idle', 80, 380, 300)
QtBind.createLabel(gui, 'Char:', 390, 380)
lbl_char = QtBind.createLabel(gui, '—', 455, 380, 120)
QtBind.createLabel(gui, 'Window:', 585, 380)
lbl_window = QtBind.createLabel(gui, '—', 650, 380, 110)
lbl_death_status = QtBind.createLabel(gui, 'Idle', 10, 404, 370)
lbl_pet_status = QtBind.createLabel(gui, '—', 390, 404, 370)

# Notification settings open as a page of their own inside this tab.
_NOTIFY_OFFSCREEN_X = -3000
_notification_widgets = []

def _notification_widget(widget, x, y):
    _notification_widgets.append((widget, x, y))
    QtBind.move(gui, widget, _NOTIFY_OFFSCREEN_X, y)
    return widget

_notification_widget(
    QtBind.createLabel(gui, '<b>Notifications</b>',
                       _NOTIFY_OFFSCREEN_X, 10), 10, 10)
_notification_widget(
    QtBind.createButton(gui, 'hide_notifications_cb', 'Back', _NOTIFY_OFFSCREEN_X, 5),
    685, 8)

chk_notify_discord = _notification_widget(
    QtBind.createCheckBox(gui, 'notification_setting_changed_cb', 'Enable Discord',
                          _NOTIFY_OFFSCREEN_X, 45), 10, 45)
_notification_widget(
    QtBind.createLabel(gui, 'Webhook URL:', _NOTIFY_OFFSCREEN_X, 75), 10, 76)
tbx_notify_discord_webhook = _notification_widget(
    QtBind.createLineEdit(gui, '', _NOTIFY_OFFSCREEN_X, 70, 430, 22), 130, 74)
_notification_widget(
    QtBind.createButton(gui, 'test_discord_notification_cb', 'Test Discord',
                        _NOTIFY_OFFSCREEN_X, 68), 580, 73)

chk_notify_telegram = _notification_widget(
    QtBind.createCheckBox(gui, 'notification_setting_changed_cb', 'Enable Telegram',
                          _NOTIFY_OFFSCREEN_X, 110), 10, 115)
_notification_widget(
    QtBind.createLabel(gui, 'Bot Token:', _NOTIFY_OFFSCREEN_X, 140), 10, 146)
tbx_notify_telegram_token = _notification_widget(
    QtBind.createLineEdit(gui, '', _NOTIFY_OFFSCREEN_X, 135, 330, 22), 130, 144)
_notification_widget(
    QtBind.createLabel(gui, 'Chat ID:', _NOTIFY_OFFSCREEN_X, 170), 10, 176)
tbx_notify_telegram_chat_id = _notification_widget(
    QtBind.createLineEdit(gui, '', _NOTIFY_OFFSCREEN_X, 165, 180, 22), 130, 174)
_notification_widget(
    QtBind.createButton(gui, 'test_telegram_notification_cb', 'Test Telegram',
                        _NOTIFY_OFFSCREEN_X, 133), 580, 143)

_notification_widget(
    QtBind.createLabel(gui, '<b>Notify me about</b>',
                       _NOTIFY_OFFSCREEN_X, 195), 10, 215)
chk_notify_start_stop = _notification_widget(
    QtBind.createCheckBox(gui, 'notification_setting_changed_cb', 'Start / Stop',
                          _NOTIFY_OFFSCREEN_X, 218), 10, 240)
chk_notify_trips = _notification_widget(
    QtBind.createCheckBox(gui, 'notification_setting_changed_cb', 'Trip completed / limit',
                          _NOTIFY_OFFSCREEN_X, 218), 165, 240)
chk_notify_deaths = _notification_widget(
    QtBind.createCheckBox(gui, 'notification_setting_changed_cb',
                          'Character / transport death', _NOTIFY_OFFSCREEN_X, 218),
    400, 240)
chk_notify_errors = _notification_widget(
    QtBind.createCheckBox(gui, 'notification_setting_changed_cb', 'Script / pet errors',
                          _NOTIFY_OFFSCREEN_X, 245), 10, 266)

lbl_notification_status = _notification_widget(
    QtBind.createLabel(gui, 'Settings are stored per character.', _NOTIFY_OFFSCREEN_X, 300, 740), 10, 300)

# ── Click fields list (used by form helpers & cap callbacks) ──
_CLICK_FIELDS = None  # will be set after GUI creation



# Constant click groups — defined once at module level

_CLICK_GROUPS = [(0, 3), (3, 8)]



QtBind.append(gui, cbx_pet, '')




_CLICK_FIELDS = [

    (tbx_x1,tbx_y1,tbx_d1,tbx_r1),

    (tbx_x2,tbx_y2,tbx_d2,tbx_r2),

    (tbx_x3,tbx_y3,tbx_d3,tbx_r3),

    (tbx_x4,tbx_y4,tbx_d4,tbx_r4),

    (tbx_x5,tbx_y5,tbx_d5,tbx_r5),

    (tbx_x6,tbx_y6,tbx_d6,tbx_r6),

    (tbx_x7,tbx_y7,tbx_d7,tbx_r7),

    (tbx_x8,tbx_y8,tbx_d8,tbx_r8),

]



# ============================================================

#  State — single definition (no duplicates)

# ============================================================

_stop_flag           = False

_running             = False

_commands            = {}

_current_pair        = 0

_trips_done          = 0

_pair_running        = False

_auto_running        = False

_bot_was_running     = False

_bot_start_time      = 0.0

_death_triggered     = False

_pet_death_triggered = False

_transport_died_flag = False

_was_auto_running    = False

_death_script_running = False

_teleport_time           = 0.0

_last_transport_seen     = time.time()

_transport_missing_count = 0

_TRANSPORT_MISSING_THRESHOLD = 12

_TRANSPORT_TELEPORT_GRACE   = 45

_script_teleporting      = False

_script_teleport_time    = 0.0

_SCRIPT_TELEPORT_GUARD   = 60

_script_pause_flag   = False

_pending_pair_idx    = -1

_pair_lock           = threading.Lock()

_death_lock          = threading.Lock()

_teleporting_now     = False

_gate_crossing       = False

_gold_before_teleport = -1

_notification_settings = {
    'discord_enabled': False,
    'discord_webhook': '',
    'telegram_enabled': False,
    'telegram_bot_token': '',
    'telegram_chat_id': '',
    'notify_start_stop': True,
    'notify_trips': True,
    'notify_deaths': True,
    'notify_errors': True,
}
_NOTIFICATION_DEFAULTS = dict(_notification_settings)
_notification_last_sent = {}
_notification_lock = threading.Lock()

# ============================================================

#  Transport Pet

# ============================================================

_PET_TYPE_IDS = {0x11EC, 0x11ED}



_PET_NAME_TYPE_MAP = [

    (['elephant', 'white_elephant', 'cos_t_elephant'], 0x11ED),

    (['fire_bull', 'firebull', 'bull'],                0x11EC),

    (['donkey',   'cos_t_donkey'],                     0x11EC),

    (['horse',    'cos_t_horse'],                      0x11EC),

    (['camel',    'cos_t_camel'],                      0x11EC),

]



def _pet_get_type_id(item):

    for key in ('id', 'model', 'type_id', 'object_id'):

        val = item.get(key)

        if val and isinstance(val, int) and val in _PET_TYPE_IDS:

            return val

    sn   = item.get('servername', '').lower()

    name = item.get('name', '').lower()

    combined = sn + ' ' + name

    for keywords, type_id in _PET_NAME_TYPE_MAP:

        if any(kw in combined for kw in keywords):

            return type_id

    log(f'[AutoTrade] ⚠️ WARNING: unknown pet type for "{item.get("name","?")}" — using 0x11EC')

    return 0x11EC



def _pet_find_slot():

    try:

        name_filter = QtBind.text(gui, cbx_pet).strip().lower()

        if not name_filter: return -1, None

        inv = get_inventory()

        if not inv: return -1, None

        items = inv.get('items', [])

        for idx, item in enumerate(items):

            if not item: continue

            item_name  = item.get('name', '').lower()

            servername = item.get('servername', '').lower()

            type_id    = item.get('id') or item.get('model') or 0

            name_match = name_filter in item_name or name_filter in servername

            type_match = type_id in _PET_TYPE_IDS

            kw_match   = any(x in servername for x in [

                'cos_t_', 'cos_p_', 'transport', 'donkey', 'horse', 'camel', 'elephant', 'bull'

            ])

            if (name_match and (type_match or kw_match)) or type_match:

                return idx, item

        return -1, None

    except Exception as e:

        log(f'[AutoTrade] pet_find_slot error: {e}')

        return -1, None



def _pet_get_active():

    try:

        pets = get_pets()

        if not pets: return None

        for pet_id, pet in pets.items():

            if pet.get('type') in ('transport', 'horse'):

                return pet_id, pet

        return None

    except: return None



def _pet_summon_with_retry(max_tries=3, wait=5):


    for attempt in range(1, max_tries + 1):

        if _pet_get_active():

            return True

        _pet_summon_once()

        time.sleep(wait)

    if _pet_get_active():

        log('[AutoTrade] ✅ Pet summoned successfully.')

        return True

    log('[AutoTrade] ❌ Pet summon failed after all retries!')
    _queue_notification('Transport pet could not be summoned.', 'errors')
    return False



def _pet_summon_once():


    if _pet_get_active():

        return True


    try:

        import AutoTransportPet as _atp

        pet_name = QtBind.text(gui, cbx_pet).strip()

        if pet_name:

            QtBind.setText(_atp.gui, _atp.tbx_name, pet_name)

        _atp.btn_find_cb()

        time.sleep(0.3)

        _atp.btn_summon_cb()

        return True

    except ImportError: pass

    except Exception as e: log(f'[AutoTrade] ❌ AutoTransportPet error: {e}')

    # inject packet

    slot, item = _pet_find_slot()

    if slot == -1:

        log('[AutoTrade] ❌ Pet not found in bag!')

        return False

    try:

        type_id = _pet_get_type_id(item)

        data = struct.pack('<B', slot) + struct.pack('<H', type_id)

        inject_joymax(0x704C, data, False)

        return True

    except Exception as e:

        log(f'[AutoTrade] ❌ Pet summon error: {e}')

        return False



# Keep old name as alias for backward compat with GUI buttons

_pet_summon = _pet_summon_once



def _pet_dismiss():

    result = _pet_get_active()

    if not result:

        return

    pet_id, pet = result

    try:

        inject_joymax(0x7061, struct.pack('<I', pet_id), False)

    except Exception as e:

        log(f'[AutoTrade] ❌ pet dismiss error: {e}')



def _populate_pet_combobox():


    try:

        inv = get_inventory()

        if not inv or not cbx_pet: return

        items = [i for i in inv.get('items', []) if i]

        if not items: return

        cur = ''

        try: cur = QtBind.text(gui, cbx_pet).strip() or (autosave.saved or {}).get('pet_name', '')

        except: pass

        QtBind.clear(gui, cbx_pet)

        QtBind.append(gui, cbx_pet, '')

        added = set()

        for it in items:

            sn   = it.get('servername', '').upper()

            name = it.get('name', '')

            if not name: continue

            is_transport = ('COS_T' in sn or

                            any(x in sn for x in ['DONKEY','HORSE','CAMEL','ELEPHANT',

                                                    'BULL','KUNLUN','RHINOCEROS','BEHEMOTH',

                                                    'BUFFALO','LIZARD','MAHRAGA']))

            if is_transport and name not in added:

                QtBind.append(gui, cbx_pet, name)

                added.add(name)

        if cur and cur in added:

            try: QtBind.setText(gui, cbx_pet, cur)

            except: pass

        elif added:

            try: QtBind.setText(gui, cbx_pet, list(added)[0])

            except: pass

    except Exception as e:

        pass



# ============================================================

#  Scripts Helper

# ============================================================

def _get_available_scripts():

    scripts = []

    try:

        plugin_dir = os.path.dirname(os.path.realpath(__file__))


        default_scripts_dir = os.path.join(plugin_dir, 'scripts')

        if not os.path.exists(default_scripts_dir):

            os.makedirs(default_scripts_dir)

        possible_paths = [

            default_scripts_dir,

            os.path.join(plugin_dir, 'Scripts'),

            get_config_dir() + "Scripts\\",

            os.path.join(plugin_dir, 'AutoTrade', 'Script'),

        ]

        for d in possible_paths:

            try:

                d = os.path.abspath(d)

                if os.path.exists(d):

                    for f in os.listdir(d):

                        if f.endswith('.txt') or f.endswith('.py'):

                            if f not in scripts:

                                scripts.append(f)

            except:

                pass

    except: pass

    return sorted(scripts)



def _refresh_scripts_comboboxes():

    scripts = _get_available_scripts()

    for cb in [tbx_ps1, tbx_ps2]:

        _refill_combobox(cb, scripts)



def _refresh_cmd_comboboxes():

    cmds = list(_commands.keys())

    for cb in [tbx_pc1, tbx_pc2]:

        _refill_combobox(cb, cmds)



def _refill_combobox(cb, items):


    try:

        cur = QtBind.text(gui, cb)

        QtBind.clear(gui, cb)

        QtBind.append(gui, cb, '')

        for item in items:

            QtBind.append(gui, cb, item)

        if cur:

            QtBind.setText(gui, cb, cur)

    except:

        pass



# ============================================================

#  Config

# ============================================================

def _cfg_dir():

    try:

        base = get_config_dir()

        if base:

            d = os.path.join(base, pName)

            if not os.path.exists(d): os.makedirs(d)

            return d

    except: pass


    d = os.path.join(os.path.dirname(os.path.realpath(__file__)), pName)

    if not os.path.exists(d): os.makedirs(d)

    return d



def _old_settings(server, name):

    # older versions also wrote <character>_<server>.json

    return os.path.join(_cfg_dir(), f"{name}_{server}.json")



def _kept(widget, old):

    # a saved name that is not in the list at the moment (script, command, pet) stays saved

    text = QtBind.text(gui, widget).strip()

    old = str(old or '')

    return old if not text and old and old not in QtBind.getItems(gui, widget) else text



def _read_settings():

    saved = autosave.saved or {}

    old = (saved.get('pairs') or []) + [{}, {}]

    pairs = []

    for i,(town_tbx,pc,ps) in enumerate([(tbx_town1,tbx_pc1,tbx_ps1),(tbx_town2,tbx_pc2,tbx_ps2)]):

        pairs.append({'town':_kept(town_tbx, old[i].get('town')),

                      'cmd':_kept(pc, old[i].get('cmd')),

                      'scr':_kept(ps, old[i].get('scr'))})

    _read_notification_settings_from_gui()

    return {'commands':_commands,'pairs':pairs,

            'death_script':_kept(tbx_death_scr, saved.get('death_script')),

            'death_enabled': True,

            'char_death_enabled': QtBind.isChecked(gui, chk_char_death),

            'pet_death_enabled':  QtBind.isChecked(gui, chk_pet_death),

            'pet_name':_kept(cbx_pet, saved.get('pet_name')),

            'limit_trade':QtBind.text(gui,tbx_max_trips).strip(),

            'notifications':dict(_notification_settings)}



def _show_settings(data):

    global _commands

    _commands = dict(data.get('commands') or {})

    _refresh_list(); _refresh_cmd_comboboxes()

    _refresh_scripts_comboboxes()

    _refresh_death_scripts()

    pairs = (data.get('pairs') or []) + [{}, {}]

    for i,(town_tbx,pc,ps) in enumerate([(tbx_town1,tbx_pc1,tbx_ps1),(tbx_town2,tbx_pc2,tbx_ps2)]):

        _choose(town_tbx,pairs[i].get('town',''))

        _choose(pc,pairs[i].get('cmd',''))

        _choose(ps,pairs[i].get('scr',''))

    _choose(tbx_death_scr,data.get('death_script',''))

    QtBind.setChecked(gui, chk_char_death, bool(data.get('char_death_enabled', True)))

    QtBind.setChecked(gui, chk_pet_death,  bool(data.get('pet_death_enabled',  True)))

    _choose(cbx_pet,data.get('pet_name',''))

    _populate_pet_combobox()

    QtBind.setText(gui,tbx_max_trips,str(data.get('limit_trade','0')))

    notifications = data.get('notifications')

    for key in _notification_settings:

        _notification_settings[key] = _NOTIFICATION_DEFAULTS[key]

        if isinstance(notifications, dict) and key in notifications:

            _notification_settings[key] = notifications[key]

    _apply_notification_settings_to_gui()

    _refresh_npc_combobox()

    if data: log('[AutoTrade] Settings loaded.')



def _choose(widget, text):

    # the entry of a list box, nothing when it is not in the list

    items = QtBind.getItems(gui, widget)

    QtBind.setIndex(gui, widget, items.index(text) if text in items else -1)



# ============================================================

#  Helpers

# ============================================================

def _set_status(txt):

    try: QtBind.setText(gui,lbl_status,str(txt))

    except: pass



def _set_pet_status(txt):
    try: QtBind.setText(gui,lbl_pet_status,str(txt))
    except: pass

def _set_notification_status(txt):
    try: QtBind.setText(gui, lbl_notification_status, str(txt))
    except: pass

def _apply_notification_settings_to_gui():
    try:
        QtBind.setChecked(gui, chk_notify_discord,
                          bool(_notification_settings['discord_enabled']))
        QtBind.setText(gui, tbx_notify_discord_webhook,
                       str(_notification_settings['discord_webhook']))
        QtBind.setChecked(gui, chk_notify_telegram,
                          bool(_notification_settings['telegram_enabled']))
        QtBind.setText(gui, tbx_notify_telegram_token,
                       str(_notification_settings['telegram_bot_token']))
        QtBind.setText(gui, tbx_notify_telegram_chat_id,
                       str(_notification_settings['telegram_chat_id']))
        QtBind.setChecked(gui, chk_notify_start_stop,
                          bool(_notification_settings['notify_start_stop']))
        QtBind.setChecked(gui, chk_notify_trips,
                          bool(_notification_settings['notify_trips']))
        QtBind.setChecked(gui, chk_notify_deaths,
                          bool(_notification_settings['notify_deaths']))
        QtBind.setChecked(gui, chk_notify_errors,
                          bool(_notification_settings['notify_errors']))
    except Exception:
        pass

def _discord_webhook_valid(url):
    url = (url or '').strip().lower()
    return (url.startswith('https://discord.com/api/webhooks/') or
            url.startswith('https://discordapp.com/api/webhooks/'))

def _telegram_credentials_valid(token, chat_id):
    token = (token or '').strip()
    chat_id = (chat_id or '').strip()
    return bool(token and ':' in token and chat_id)

def _notification_title():
    try:
        ch = get_character_data()
        if ch and ch.get('name'):
            return 'FAutoTrade - %s' % ch.get('name')
    except Exception:
        pass
    return 'FAutoTrade'

def _send_discord_worker(webhook, title, message):
    try:
        payload = json.dumps({
            'username': 'FAutoTrade',
            'embeds': [{
                'title': title,
                'description': message,
                'color': 15158332,
                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            }]
        }).encode('utf-8')
        request = urllib.request.Request(
            webhook, data=payload,
            headers={'Content-Type': 'application/json',
                     'User-Agent': 'FAutoTrade/2.1'},
            method='POST')
        with urllib.request.urlopen(request, timeout=10) as response:
            response.read(1)
    except Exception as error:
        # Never include exception text: HTTP errors may expose credential URLs.
        log('[FAutoTrade] Discord notification failed (%s).' %
            type(error).__name__)

def _send_telegram_worker(token, chat_id, title, message):
    try:
        url = 'https://api.telegram.org/bot%s/sendMessage' % token
        payload = urllib.parse.urlencode({
            'chat_id': chat_id,
            'text': '%s\n%s' % (title, message),
            'disable_web_page_preview': 'true'
        }).encode('utf-8')
        request = urllib.request.Request(
            url, data=payload,
            headers={'Content-Type': 'application/x-www-form-urlencoded',
                     'User-Agent': 'FAutoTrade/2.1'},
            method='POST')
        with urllib.request.urlopen(request, timeout=10) as response:
            response.read(1)
    except Exception as error:
        # The Telegram token is part of the URL, so only log the error type.
        log('[FAutoTrade] Telegram notification failed (%s).' %
            type(error).__name__)

def _queue_notification(message, event='errors', force_discord=False,
                        force_telegram=False):
    message = QtBind.vi(message)
    option_key = {
        'start_stop': 'notify_start_stop',
        'trips': 'notify_trips',
        'deaths': 'notify_deaths',
        'errors': 'notify_errors'
    }.get(event, 'notify_errors')

    with _notification_lock:
        settings = dict(_notification_settings)
        if not force_discord and not force_telegram:
            if not settings.get(option_key, True):
                return False
            dedupe_key = '%s:%s' % (event, message)
            now = time.time()
            if now - _notification_last_sent.get(dedupe_key, 0) < 3:
                return False
            _notification_last_sent[dedupe_key] = now

    title = _notification_title()
    queued = False
    webhook = settings.get('discord_webhook', '').strip()
    token = settings.get('telegram_bot_token', '').strip()
    chat_id = settings.get('telegram_chat_id', '').strip()

    if ((force_discord or
         (settings.get('discord_enabled') and not force_telegram)) and
            _discord_webhook_valid(webhook)):
        threading.Thread(target=_send_discord_worker,
                         args=(webhook, title, message), daemon=True).start()
        queued = True
    if ((force_telegram or
         (settings.get('telegram_enabled') and not force_discord)) and
            _telegram_credentials_valid(token, chat_id)):
        threading.Thread(target=_send_telegram_worker,
                         args=(token, chat_id, title, message), daemon=True).start()
        queued = True
    return queued

def show_notifications_cb():
    _apply_notification_settings_to_gui()
    QtBind.cover(gui, [widget for widget, x, y in _notification_widgets])
    for widget, x, y in _notification_widgets:
        QtBind.move(gui, widget, x, y)
    _set_notification_status('Settings are stored per character.')

def hide_notifications_cb():
    for widget, x, y in _notification_widgets:
        QtBind.move(gui, widget, _NOTIFY_OFFSCREEN_X, y)
    QtBind.uncover(gui)

def discord_clicked():
    try:
        webbrowser.open(DISCORD_URL)
        _set_status('Opening Discord invite...')
    except Exception as error:
        log('[%s] Discord link error: %s' % (pName, error))
        _set_status('Could not open Discord invite')

def notification_setting_changed_cb(checked=False):
    if (QtBind.isChecked(gui, chk_notify_discord) and
            not _discord_webhook_valid(QtBind.text(gui, tbx_notify_discord_webhook))):
        _set_notification_status('Enter a valid Discord webhook URL.')
    elif (QtBind.isChecked(gui, chk_notify_telegram) and
            not _telegram_credentials_valid(QtBind.text(gui, tbx_notify_telegram_token),
                                            QtBind.text(gui, tbx_notify_telegram_chat_id))):
        _set_notification_status('Enter a valid Telegram token and Chat ID.')
    else:
        _set_notification_status('Settings are stored per character.')
    return True

def _read_notification_settings_from_gui():
    with _notification_lock:
        _notification_settings.update({
            'discord_enabled': QtBind.isChecked(gui, chk_notify_discord),
            'discord_webhook': QtBind.text(gui, tbx_notify_discord_webhook).strip(),
            'telegram_enabled': QtBind.isChecked(gui, chk_notify_telegram),
            'telegram_bot_token': QtBind.text(gui, tbx_notify_telegram_token).strip(),
            'telegram_chat_id': QtBind.text(gui, tbx_notify_telegram_chat_id).strip(),
            'notify_start_stop': QtBind.isChecked(gui, chk_notify_start_stop),
            'notify_trips': QtBind.isChecked(gui, chk_notify_trips),
            'notify_deaths': QtBind.isChecked(gui, chk_notify_deaths),
            'notify_errors': QtBind.isChecked(gui, chk_notify_errors),
        })

def test_discord_notification_cb():
    webhook = QtBind.text(gui, tbx_notify_discord_webhook).strip()
    if not _discord_webhook_valid(webhook):
        _set_notification_status('Enter a valid Discord webhook URL.')
        return
    with _notification_lock:
        _notification_settings['discord_webhook'] = webhook
    _queue_notification('Discord test notification is working.',
                        force_discord=True)
    _set_notification_status('Discord test queued.')

def test_telegram_notification_cb():
    token = QtBind.text(gui, tbx_notify_telegram_token).strip()
    chat_id = QtBind.text(gui, tbx_notify_telegram_chat_id).strip()
    if not _telegram_credentials_valid(token, chat_id):
        _set_notification_status('Enter a valid Telegram token and Chat ID.')
        return
    with _notification_lock:
        _notification_settings['telegram_bot_token'] = token
        _notification_settings['telegram_chat_id'] = chat_id
    _queue_notification('Telegram test notification is working.',
                        force_telegram=True)
    _set_notification_status('Telegram test queued.')

def _get_hwnd():
    try:

        c=get_client()

        if c and c.get('window') and c['window']!=0: return c['window']

    except: pass

    try:

        h=user32.FindWindowW('Silkroad Online Application',None)

        if h: return h

    except: pass

    return None



def _make_lparam(x,y): return (y<<16)|(x&0xFFFF)



def _post_click_no_ctrl(hwnd, x, y):

    pt = ctypes.wintypes.POINT(x, y)

    user32.ScreenToClient(hwnd, ctypes.byref(pt))

    lp = _make_lparam(pt.x, pt.y)

    user32.PostMessageW(hwnd, WM_MOUSEMOVE,   0,         lp)

    user32.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp)

    time.sleep(0.05)

    user32.PostMessageW(hwnd, WM_LBUTTONUP,   0,         lp)



def _capture_pos(num,tbx_x,tbx_y):

    _set_status(f'Move mouse to Click {num}... (3s)')

    time.sleep(3)

    try:

        pt=ctypes.wintypes.POINT(); user32.GetCursorPos(ctypes.byref(pt))

        QtBind.setText(gui,tbx_x,str(pt.x)); QtBind.setText(gui,tbx_y,str(pt.y))

        _set_status(f'Click {num}: {pt.x},{pt.y}')

        log(f'[AutoTrade] Click {num}: x={pt.x} y={pt.y}')

    except Exception as e: log(f'[AutoTrade] cap error: {e}')



def _refresh_list():

    try:

        QtBind.clear(gui,lst_cmds)

        for cmd,entry in _commands.items():

            n=len([c for c in entry.get('clicks',[]) if c['x']!=0 or c['y']!=0])

            QtBind.append(gui,lst_cmds,f"{cmd}  [{n} clicks] NPC:{entry.get('npc','—')}")

    except: pass



def _form_to_entry():

    clicks = []

    for tx, ty, td, tr in _CLICK_FIELDS:

        try:

            clicks.append({

                'x': int(QtBind.text(gui, tx)),

                'y': int(QtBind.text(gui, ty)),

                'd': float(QtBind.text(gui, td)),

                'r': max(1, int(QtBind.text(gui, tr)))

            })

        except:

            clicks.append({'x': 0, 'y': 0, 'd': 1.0, 'r': 1})

    try:

        npc_stop_x = int(QtBind.text(gui, tbx_npc_x))

        npc_stop_y = int(QtBind.text(gui, tbx_npc_y))

    except:

        npc_stop_x = npc_stop_y = 0

    return {

        'npc': QtBind.text(gui, tbx_npc).strip(),

        'npc_stop_x': npc_stop_x,

        'npc_stop_y': npc_stop_y,

        'clicks': clicks

    }



def _entry_to_form(entry):

    QtBind.setText(gui, tbx_npc, entry.get('npc', ''))

    try: QtBind.setText(gui, tbx_npc_x, str(entry.get('npc_stop_x', 0)))

    except: pass

    try: QtBind.setText(gui, tbx_npc_y, str(entry.get('npc_stop_y', 0)))

    except: pass

    for i, c in enumerate(entry.get('clicks', [])):

        if i >= len(_CLICK_FIELDS): break

        tx, ty, td, tr = _CLICK_FIELDS[i]

        QtBind.setText(gui, tx, str(c.get('x', 0)))

        QtBind.setText(gui, ty, str(c.get('y', 0)))

        QtBind.setText(gui, td, str(c.get('d', 1.0)))

        QtBind.setText(gui, tr, str(c.get('r', 1)))



# ============================================================

#  Cap + GUI Callbacks

# ============================================================


def _make_cap_cb(num, tx, ty):

    def _cb():

        threading.Thread(target=_capture_pos, args=(num, tx, ty), daemon=True).start()

    _cb.__name__ = f'btn_cap{num}_cb'

    return _cb



btn_cap1_cb = _make_cap_cb(1, tbx_x1, tbx_y1)

btn_cap2_cb = _make_cap_cb(2, tbx_x2, tbx_y2)

btn_cap3_cb = _make_cap_cb(3, tbx_x3, tbx_y3)

btn_cap4_cb = _make_cap_cb(4, tbx_x4, tbx_y4)

btn_cap5_cb = _make_cap_cb(5, tbx_x5, tbx_y5)

btn_cap6_cb = _make_cap_cb(6, tbx_x6, tbx_y6)

btn_cap7_cb = _make_cap_cb(7, tbx_x7, tbx_y7)

btn_cap8_cb = _make_cap_cb(8, tbx_x8, tbx_y8)



def _capture_game_pos(tbx_x, tbx_y):


    _set_status('Reading in-game position...')

    try:

        pos = get_position()

        if pos:

            gx = int(pos.get('x', 0))

            gy = int(pos.get('y', 0))

            QtBind.setText(gui, tbx_x, str(gx))

            QtBind.setText(gui, tbx_y, str(gy))

            _set_status(f'NPC Stop pos: {gx},{gy}')

        else:

            _set_status('Not in game!')

    except Exception as e:

        log(f'[AutoTrade] cap_game_pos error: {e}')



def btn_cap_npc_cb():

    threading.Thread(target=_capture_game_pos, args=(tbx_npc_x, tbx_npc_y), daemon=True).start()

def btn_auto_start_cb():

    global _pair_running, _auto_running, _trips_done, _last_transport_seen, _teleport_time, _transport_missing_count

    if _auto_running:

        return


    _trips_done = 0

    try: QtBind.setText(gui, lbl_trips_done, '0')

    except: pass


    _last_transport_seen     = time.time()

    _teleport_time           = time.time()

    _transport_missing_count = 0

    _auto_running = True

    _pair_running = False

    try:

        import phBotChat

        phBotChat.ClientNotice('AutoTrade - Silkbot')

    except: pass

    pairs = _get_pairs()

    if not pairs:

        _set_status('No pairs configured!')

        _auto_running = False

        return


    current_town = _get_current_town()

    matched_idx = 0

    for i, (town, cmd, scr) in enumerate(pairs):

        if town and (town in current_town or current_town in town):

            matched_idx = i

            break

    log(f'[AutoTrade] Auto Start → pair {matched_idx + 1} (town="{current_town}")')

    _set_status('Auto Start!')
    _queue_notification('AutoTrade started (pair %s).' % (matched_idx + 1),
                        'start_stop')
    threading.Thread(target=_run_pair, args=(matched_idx,), daemon=True).start()



def _stop_auto_action():

    global _pair_running, _auto_running, _bot_was_running, _stop_flag

    global _pet_death_triggered, _transport_died_flag, _was_auto_running, _death_triggered

    global _transport_missing_count, _running, _script_pause_flag, _pending_pair_idx

    global _npc_triggered_cmd, _death_script_running




    _auto_running            = False

    _was_auto_running        = False

    _pair_running            = False

    _bot_was_running         = False

    _stop_flag               = True

    _running                 = False

    _pet_death_triggered     = False

    _transport_died_flag     = False

    _death_triggered         = False

    _death_script_running    = False

    _transport_missing_count = 0

    _script_pause_flag       = False

    _pending_pair_idx        = -1

    _resurrecting            = False



    _set_status('⏹️ Stopped.')




    def _bg_stop():

        global _stop_flag




        _party_members_before = []

        try:

            pm = get_party()

            if pm:

                for mid, mdata in pm.items():

                    n = mdata.get('name', '')

                    if n:

                        _party_members_before.append(n)

        except: pass




        try: stop_bot()

        except Exception as e: log(f'[AutoTrade] stop_bot error: {e}')




        try: inject_joymax(0x704B, b'\x92\x00\x00\x00', False)

        except: pass




        time.sleep(0.3)

        _stop_flag = False



        log('[AutoTrade] ⏹️ Auto Stop — everything halted.')
        _queue_notification('AutoTrade stopped.', 'start_stop')



        if _party_members_before:

            time.sleep(3)

            try:

                pm_after = get_party()

                current = set()

                if pm_after:

                    for mid, mdata in pm_after.items():

                        current.add(mdata.get('name', ''))

                missing = [m for m in _party_members_before if m not in current]

                if missing:

                    log(f'[AutoTrade] ⚠️ Party left after stop: {missing}')

                    _set_status('Stopped. ⚠️ Party left — disable "Leave Party on Stop" in phBot!')

            except: pass



    threading.Thread(target=_bg_stop, daemon=True).start()



def btn_refresh_scripts_cb():

    _refresh_scripts_comboboxes()

    _refresh_cmd_comboboxes()

    _refresh_death_scripts()

    _set_status('Refreshed!')



def btn_load_pets_g1_cb():


    _populate_pet_combobox()

    _set_status('Pets loaded!')




_KNOWN_NPCS = [

    'Specialty Trader Jodaesan',

    'Specialty Shop Elder Leegak',

    'Specialty Trader Sanmok',

]



def _refresh_npc_combobox():

    try:

        cur = QtBind.text(gui, tbx_npc)

        QtBind.clear(gui, tbx_npc)

        QtBind.append(gui, tbx_npc, '')

        added = set()

        for n in _KNOWN_NPCS:

            QtBind.append(gui, tbx_npc, n)

            added.add(n.lower())

        try:

            npcs = get_npcs()

            if npcs:

                for npc_id, info in npcs.items():

                    name = info.get('name', '')

                    sname = info.get('servername', '').upper()

                    if not name: continue

                    if any(x in sname for x in ('GATE','WAREHOUSE','STORAGE')): continue

                    if name.lower() not in added:

                        QtBind.append(gui, tbx_npc, name)

                        added.add(name.lower())

        except: pass

        if cur: QtBind.setText(gui, tbx_npc, cur)

    except: pass



def btn_load_npcs_cb():

    _refresh_npc_combobox()

    _set_status('NPCs loaded!')



def _refresh_death_scripts():

    _refill_combobox(tbx_death_scr, _get_available_scripts())



def _set_death_status(txt):

    try: QtBind.setText(gui, lbl_death_status, str(txt))

    except: pass



def btn_save_pairs_cb():


    _auto_append_par_to_scripts()



def _auto_append_par_to_scripts():


    try:

        pairs = _get_pairs()

        total = len(pairs)

        if total == 0: return

        for i, (town, cmd, scr) in enumerate(pairs):

            if not scr: continue

            scr_path = _resolve_script_path(scr)

            if not scr_path or not os.path.exists(scr_path): continue

            next_idx = (i + 1) % total

            par_line = f'par,{next_idx + 1}'

            with open(scr_path, 'r', encoding='utf-8', errors='ignore') as f:

                content = f.read()


            clean_lines = [l for l in content.splitlines() if not l.strip().lower().startswith('par,')]


            result = '\n'.join(clean_lines).rstrip() + f'\n{par_line}\n'

            with open(scr_path, 'w', encoding='utf-8') as f:

                f.write(result)

        _set_status('Scripts updated!')

    except Exception as e:

        log(f'[AutoTrade] _auto_append_par error: {e}')



def btn_add_cb():

    cmd = QtBind.text(gui, tbx_cmd).strip().lower()

    if not cmd: _set_status('Enter command!'); return

    _commands[cmd] = _form_to_entry()

    _refresh_list(); _refresh_cmd_comboboxes()

    _set_status(f'Saved: {cmd}')



def btn_del_cb():

    try:

        idx = QtBind.currentIndex(gui, lst_cmds)

        keys = list(_commands.keys())

        if idx < 0 or idx >= len(keys): return

        del _commands[keys[idx]]

        _refresh_list(); _refresh_cmd_comboboxes()

    except: pass



def lst_cmds_cb(v):

    try:

        idx=QtBind.currentIndex(gui,lst_cmds); keys=list(_commands.keys())

        if idx<0 or idx>=len(keys): return

        cmd=keys[idx]; QtBind.setText(gui,tbx_cmd,cmd); _entry_to_form(_commands[cmd])

    except: pass



def btn_edit_cmd_cb():


    try:

        idx = QtBind.currentIndex(gui, lst_cmds)

        keys = list(_commands.keys())

        if idx < 0 or idx >= len(keys):

            _set_status('Select a command first!')

            return

        cmd = keys[idx]

        QtBind.setText(gui, tbx_cmd, cmd)

        _entry_to_form(_commands[cmd])

        _set_status(f'Editing: {cmd}')

    except Exception as e:

        log(f'[AutoTrade] ❌ btn_edit_cmd_cb error: {e}')



# ============================================================

#  Run Logic

# ============================================================

def _do_run(cmd_name):

    global _running, _stop_flag

    cmd = cmd_name.strip().lower()

    if cmd not in _commands:

        log(f'[AutoTrade] Not found: {cmd}'); return

    if _running: return

    entry      = _commands[cmd]

    npc_filter = entry.get('npc','').lower()

    clicks_raw = entry.get('clicks',[])

    hwnd       = _get_hwnd()

    if not hwnd: _set_status('No game window!'); return

    _stop_flag = False

    _running   = True



    def _run():

        global _running, _stop_flag


        try:

            pet_name = QtBind.text(gui, cbx_pet).strip() if cbx_pet else ''

            if pet_name and not _pet_get_active():

                _set_pet_status('Summoning...')

                ok = _pet_summon_with_retry(max_tries=3, wait=5)

                _set_pet_status('Active' if ok else 'Failed')

        except Exception as e:

            log(f'[AutoTrade] pet check error: {e}')



        # ── Walk to NPC (stop near NPC, not on top of it) ──

        try:

            npcs = get_npcs()

            if npcs and npc_filter:

                for npc_id, info in npcs.items():

                    name  = info.get('name','').lower()

                    sname = info.get('servername','').upper()

                    if npc_filter not in name: continue

                    if any(x in sname for x in ('GATE','WAREHOUSE','STORAGE')): continue

                    nx, ny = info.get('x',0), info.get('y',0)




                    npc_stop_x = entry.get('npc_stop_x', 0)

                    npc_stop_y = entry.get('npc_stop_y', 0)

                    if npc_stop_x != 0 or npc_stop_y != 0:

                        tx, ty = npc_stop_x, npc_stop_y

                    else:


                        _STOP_DIST = 120

                        try:

                            cur_pos = get_position()

                            if cur_pos:

                                cx, cy = cur_pos.get('x', nx), cur_pos.get('y', ny)

                                dx, dy = nx - cx, ny - cy

                                dist = (dx**2 + dy**2) ** 0.5

                                if dist > _STOP_DIST:

                                    ratio = (dist - _STOP_DIST) / dist

                                    tx = int(cx + dx * ratio)

                                    ty = int(cy + dy * ratio)

                                else:

                                    tx, ty = cx, cy

                            else:

                                tx, ty = nx, ny

                        except:

                            tx, ty = nx, ny



                    _set_status(f'Walking near {info.get("name")}...')

                    move_to(tx, ty, 0)


                    dl = time.time() + 30

                    while time.time() < dl:

                        pos = get_position()

                        if pos:

                            px, py = pos.get('x',0), pos.get('y',0)


                            if abs(px - tx) < 80 and abs(py - ty) < 80: break


                            if abs(px - nx) < 150 and abs(py - ny) < 150: break

                        time.sleep(0.5)

                    time.sleep(0.5)

                    inject_joymax(0x7045, struct.pack('<I',npc_id), False)

                    time.sleep(5)

                    break

        except Exception as e: log(f'[AutoTrade] walk error: {e}')



        # ── Clicks ──

        def _do_group(start, end):


            for _repeat in range(2):

                for c in clicks_raw[start:end]:

                    if _stop_flag or not _running: return

                    x, y, d, r = c['x'], c['y'], c.get('d', 1.0), c.get('r', 1)

                    if x == 0 and y == 0: continue

                    for _ in range(r):

                        if _stop_flag or not _running: return

                        _post_click_no_ctrl(hwnd, x, y)

                        time.sleep(d)



        _set_status(f'Clicking ({cmd})...')

        _block_input(True)

        try:

            for (gs, ge) in _CLICK_GROUPS:

                if _stop_flag or not _running: break


                group_clicks = clicks_raw[gs:ge]

                if any(c['x'] != 0 or c['y'] != 0 for c in group_clicks):

                    _do_group(gs, ge)

        finally:

            _block_input(False)




        for _ in range(3):

            try: inject_joymax(0x704B, b'\x92\x00\x00\x00', False)

            except: pass

            time.sleep(0.3)

        _running   = False

        _stop_flag = False

        _set_status('Done')



    threading.Thread(target=_run, daemon=True).start()



# ============================================================

#  Script Pairs

# ============================================================

def _get_pairs():

    pairs = []

    for town_tbx,pc,ps in [(tbx_town1,tbx_pc1,tbx_ps1),(tbx_town2,tbx_pc2,tbx_ps2)]:

        try:

            town = QtBind.text(gui,town_tbx).strip().lower()

            cmd  = QtBind.text(gui,pc).strip().lower()

            scr  = QtBind.text(gui,ps).strip()

            if cmd and scr: pairs.append((town,cmd,scr))

        except: pass

    return pairs



def _resolve_script_path(scr):


    plugin_dir = os.path.dirname(os.path.realpath(__file__))

    candidates = [

        scr,

        os.path.join(plugin_dir, 'scripts', scr),

        os.path.join(plugin_dir, 'Scripts', scr),

        os.path.join(plugin_dir, 'AutoTrade', 'Script', scr),

    ]


    try:

        cfg = get_config_dir()

        if cfg:

            candidates.append(os.path.join(cfg, 'Scripts', scr))

            candidates.append(os.path.join(cfg, 'scripts', scr))

            candidates.append(cfg + 'Scripts\\' + scr)

    except:

        pass

    for p in candidates:

        try:

            if os.path.exists(p):

                return p

        except:

            pass

    return None



def _run_pair(idx):

    global _current_pair, _pair_running, _bot_was_running, _running, _stop_flag, _bot_start_time

    with _pair_lock:

        if _pair_running:

            return

        _pair_running = True



    try:


        _stop_flag = True

        deadline   = time.time() + 3

        while _running and time.time() < deadline:

            time.sleep(0.1)

        _running   = False

        _stop_flag = False



        if not _auto_running:

            _pair_running = False

            return



        pairs = _get_pairs()

        if not pairs:

            _pair_running = False

            return

        idx           = idx % len(pairs)

        _current_pair = idx

        town, cmd, scr = pairs[idx]

        log(f'[AutoTrade] Pair {idx+1}: town="{town}" cmd="{cmd}" scr="{scr}"')

        _set_status(f'Pair {idx+1}: {cmd}...')

        _bot_start_time = time.time()



        _do_run(cmd)

        dl = time.time() + 120

        while _running and time.time() < dl:

            if not _auto_running:

                _pair_running = False

                return

            time.sleep(0.5)




        if not _auto_running:

            _pair_running = False

            return



        time.sleep(1)




        if not _auto_running:

            _pair_running = False

            return



        scr_path = _resolve_script_path(scr)

        if not scr_path:

            log(f'[AutoTrade] Script not found: {scr}')
            _queue_notification('Training script was not found: %s' % scr,
                                'errors')
            _pair_running = False

            return



        log(f'[AutoTrade] Starting script "{scr}"')

        try:

            set_training_script(scr_path)

            _bot_was_running = True

            _bot_start_time  = time.time()

            start_bot()

            _set_status(f'Bot started: {scr}')

        except Exception as e:

            log(f'[AutoTrade] start error: {e}')
            _queue_notification('Training script could not be started: %s' % scr,
                                'errors')
            _bot_was_running = False

            _pair_running    = False

            return



        _pair_running = False



    except Exception as e:

        log(f'[AutoTrade] _run_pair error: {e}')

        _pair_running = False



def bot_stopped():

    global _pair_running, _bot_was_running, _was_auto_running, _pending_pair_idx, _script_pause_flag

    _bot_was_running  = False

    _pair_running     = False


    if _pending_pair_idx >= 0:

        return


    _was_auto_running = False



def script_finished():

    global _pair_running, _bot_was_running, _pet_death_triggered, _was_auto_running, _trips_done

    global _death_script_running


    _death_script_running = False

    if not _auto_running and not _was_auto_running:

        return


    if _pending_pair_idx >= 0:

        return

    _bot_was_running  = False

    _pair_running     = False

    _was_auto_running = False




    _trips_done += 1
    try: QtBind.setText(gui, lbl_trips_done, str(_trips_done))
    except: pass
    _queue_notification('Trip #%s completed.' % _trips_done, 'trips')



    try:

        max_t = int(QtBind.text(gui, tbx_max_trips).strip()) if tbx_max_trips else 0

    except:

        max_t = 0

    if max_t > 0 and _trips_done >= max_t:

        log(f'[AutoTrade] ✅ Reached {_trips_done}/{max_t} trips → Auto Stop!')
        _queue_notification(
            'Trade limit reached: %s/%s trips.' % (_trips_done, max_t), 'trips')
        _set_status(f'Done! {_trips_done} trips completed.')

        _stop_auto_action()

        return



    def _check_and_restart():

        global _pet_death_triggered

        try: set_training_script('')

        except: pass

        time.sleep(2)



        pairs = _get_pairs()

        if not pairs: return



        next_idx = (_current_pair + 1) % len(pairs)

        next_town, next_cmd, next_scr = pairs[next_idx]




        transport_died = _transport_died_flag



        scr_death = ''

        try:

            scr_death = QtBind.text(gui, tbx_death_scr).strip()

        except:

            pass



        if transport_died and scr_death:

            log(f'[AutoTrade] Transport died → death script: {scr_death}')

            _set_death_status(f'Transport died → starting: {scr_death}')

            _pet_death_triggered = False

            time.sleep(3)

            scr_path = _resolve_script_path(scr_death)

            if scr_path:

                try:

                    set_training_script(scr_path)

                    start_bot()

                    log(f'[AutoTrade] Death script started: {scr_death}')

                    _set_death_status(f'Bot started: {scr_death}')

                except Exception as e:

                    log(f'[AutoTrade] death script error: {e}')

            return




        _pet_death_triggered = False

        _set_status(f'Waiting for {next_town}...')



        if next_town:

            deadline = time.time() + 90

            arrived  = False

            while time.time() < deadline:

                try:

                    current = _get_current_town()

                    if next_town in current or current in next_town:

                        arrived = True

                        break

                except: pass

                time.sleep(2)

            if not arrived:

                log(f'[AutoTrade] Timeout waiting for "{next_town}" — starting Pair {next_idx+1} anyway')



        time.sleep(3)

        if not _auto_running: return

        threading.Thread(target=_run_pair, args=(next_idx,), daemon=True).start()



    threading.Thread(target=_check_and_restart, daemon=True).start()



def _get_current_town():


    try:

        pos = get_position()

        if not pos: return ''

        region = pos.get('region', 0)

        if not region: return ''


        try:

            name = get_zone_name(region)

            return name.lower() if name else ''

        except:

            pass


        return {

            25000: 'jangan', 25257: 'donwhang',

            25514: 'hotan',  24832: 'samarkand',

        }.get(region, '')

    except:

        return ''



def handle_joymax(opcode, data):

    global _gate_crossing, _teleport_time, _script_teleport_time, _script_teleporting

    global _death_triggered, _resurrecting, _was_auto_running

    global _auto_running, _bot_was_running, _pair_running



    if opcode == 0x30BF:

        if not data or data[-1] != 0x02: return True

        if _resurrecting: return True

        if not _auto_running and not _bot_was_running and not _pair_running: return True

        if time.time() - _script_teleport_time < 30: return True


        try:

            if chk_char_death and not QtBind.isChecked(gui, chk_char_death): return True

        except: pass

        try:

            ch = get_character_data()

            if ch:

                char_id   = ch.get('player_id', -1)

                packet_id = int.from_bytes(data[:4], 'little')

                if char_id != -1 and packet_id != char_id: return True

        except: pass



        scr = ''

        try: scr = QtBind.text(gui, tbx_death_scr).strip()

        except: pass

        _death_triggered  = True

        _was_auto_running = _auto_running or _bot_was_running or _pair_running

        _auto_running     = False

        _bot_was_running  = False

        _pair_running     = False



        def _char_death_joymax(_scr=scr):

            global _resurrecting, _death_script_running, _auto_running, _bot_was_running, _death_triggered

            try:

                if _stop_flag: return

                _resurrecting = True

                log('[AutoTrade] Died → starting death sequence')
                _queue_notification(
                    'Character died; recovery sequence started.', 'deaths')
                _set_death_status('Died — starting death sequence...')

                try: inject_joymax(0x3053, b'\x01', True)

                except: pass

                try: stop_bot()

                except: pass

                time.sleep(2)

                if _stop_flag: return

                if _scr:

                    scr_path = _resolve_script_path(_scr)

                    if scr_path:

                        set_training_script(scr_path)

                        _death_script_running = True

                        _auto_running         = True

                        _bot_was_running      = True

                        start_bot()

                        log(f'[AutoTrade] Death script started: {_scr}')
                        _queue_notification(
                            'Character recovery script started: %s' % _scr,
                            'deaths')
                        _set_death_status(f'Bot started: {_scr}')

                    else:
                        log(f'[AutoTrade] Death script not found: {_scr}')
                        _queue_notification(
                            'Recovery script was not found: %s' % _scr,
                            'errors')
                        threading.Thread(target=btn_auto_start_cb, daemon=True).start()

                else:

                    threading.Thread(target=btn_auto_start_cb, daemon=True).start()

            except Exception as e:

                log(f'[AutoTrade] ❌ char death error: {e}')

            finally:

                _death_triggered      = False

                _death_script_running = False

                _resurrecting         = False



        threading.Thread(target=_char_death_joymax, daemon=True).start()



    return True



# ============================================================

#  Chat + Script Commands

# ============================================================

def handle_chat(t, player, msg):

    if not msg: return

    global _pair_running, _bot_was_running


    try:

        me = get_character_data()

        if me and player and player.strip().lower() != me.get('name','').strip().lower():

            return

    except: pass

    cmd = msg.strip().lower()



    if cmd == 'next_pair':

        if _auto_running:

            _bot_was_running = False

            _pair_running    = False

            pairs = _get_pairs()

            if pairs:

                next_idx = (_current_pair + 1) % len(pairs)

                def _delayed_next(_idx=next_idx):

                    try: stop_bot()

                    except: pass

                    time.sleep(1)

                    threading.Thread(target=_run_pair, args=(_idx,), daemon=True).start()

                threading.Thread(target=_delayed_next, daemon=True).start()

        return



    # par 1, par 2...

    if cmd.startswith('par ') and cmd[4:].isdigit():

        idx = int(cmd[4:]) - 1

        _pair_running = False

        pairs = _get_pairs()

        if pairs and 0 <= idx < len(pairs):

            def _delayed_pair(_idx=idx):

                try: stop_bot()

                except: pass

                time.sleep(3)

                threading.Thread(target=_run_pair, args=(_idx,), daemon=True).start()

            threading.Thread(target=_delayed_pair, daemon=True).start()

        return



    if cmd in _commands:

        def _chat_run(_cmd=cmd):

            try: stop_bot()

            except: pass

            time.sleep(1.0)

            _do_run(_cmd)

            deadline = time.time() + 5

            while not _running and time.time() < deadline:

                time.sleep(0.2)

            deadline = time.time() + 120

            while _running and time.time() < deadline:

                time.sleep(0.5)

            _set_status('Starting bot...')

            try:

                start_bot()

                _set_status('Bot started!')

            except Exception as e:

                log(f'[AutoTrade] start error: {e}')

        threading.Thread(target=_chat_run, daemon=True).start()



def handle_script(command, args):

    global _pair_running, _bot_was_running, _script_pause_flag, _teleport_time, _transport_missing_count

    global _script_teleporting, _script_teleport_time, _last_transport_seen



    cmd = command.strip().lower()




    if cmd == 'teleporting' or 'teleport' in cmd:

        global _teleporting_now, _gate_crossing, _gold_before_teleport

        _teleport_time           = time.time()

        _script_teleport_time    = time.time()

        _script_teleporting      = True

        _last_transport_seen     = time.time()

        _transport_missing_count = 0

        _teleporting_now         = True

        _gate_crossing           = True


        try:

            ch = get_character_data()

            _gold_before_teleport = ch.get('gold', -1) if ch else -1

        except:

            _gold_before_teleport = -1


        def _clear_teleporting():

            global _teleporting_now, _script_teleporting

            time.sleep(15)

            _teleporting_now   = False

            _script_teleporting = False

        threading.Thread(target=_clear_teleporting, daemon=True).start()

        return False



    # ── stuck recovery — reset missing counter ──

    if 'stuck' in cmd:

        _last_transport_seen     = time.time()

        _transport_missing_count = 0






    # ── pause ──

    if cmd == 'pause':

        _script_pause_flag = True

        return True




    if cmd in ('nextpar', 'next', 'next_pair'):

        if _auto_running:

            _script_pause_flag = True

            _bot_was_running   = False

            _pair_running      = False

            pairs = _get_pairs()

            if pairs:


                target_idx = (_current_pair + 1) % len(pairs)

                if cmd == 'nextpar' and args and args[0].strip().isdigit():

                    target_idx = (int(args[0].strip()) - 1) % len(pairs)

                elif cmd == 'next' and args and args[0].strip().lower() == 'par':

                    if len(args) >= 2 and args[1].strip().isdigit():

                        target_idx = int(args[1].strip()) - 1

                    target_idx = target_idx % len(pairs)

                def _go_next(_idx=target_idx):

                    try: stop_bot()

                    except: pass

                    time.sleep(1)

                    if _auto_running:

                        threading.Thread(target=_run_pair, args=(_idx,), daemon=True).start()

                threading.Thread(target=_go_next, daemon=True).start()

        return True



    # ── direct command ──

    if cmd in _commands:

        threading.Thread(target=_do_run, args=(cmd,), daemon=True).start()

        return True



    return False



# ── Script command: par <n> ─────────────────────────────────

def par(arguments):


    global _pair_running, _bot_was_running, _script_pause_flag, _auto_running, _pending_pair_idx, _trips_done

    try:

        idx_str = ''

        for a in arguments:

            if a.strip().isdigit():

                idx_str = a.strip()

                break

        if not idx_str:

            log(f'[AutoTrade] par: no digit found in arguments {arguments}')

            return 0

        idx = int(idx_str) - 1

        pairs = _get_pairs()

        if not pairs or idx < 0 or idx >= len(pairs):

            log(f'[AutoTrade] par {idx+1}: invalid pair index')

            return 0




        _trips_done += 1
        try: QtBind.setText(gui, lbl_trips_done, str(_trips_done))
        except: pass
        log(f'[AutoTrade] Trip #{_trips_done} done → par {idx+1}')
        _queue_notification(
            'Trip #%s completed; moving to pair %s.' % (_trips_done, idx + 1),
            'trips')



        try:

            max_t = int(QtBind.text(gui, tbx_max_trips).strip()) if tbx_max_trips else 0

        except:

            max_t = 0

        if max_t > 0 and _trips_done >= max_t:

            log(f'[AutoTrade] ✅ Reached {_trips_done}/{max_t} trips → Auto Stop!')
            _queue_notification(
                'Trade limit reached: %s/%s trips.' % (_trips_done, max_t),
                'trips')
            _set_status(f'Done! {_trips_done} trips completed.')

            threading.Thread(target=_stop_auto_action, daemon=True).start()

            return 0



        log(f'[AutoTrade] Script: par {idx+1} → waiting for bot stop then town arrival')

        _pending_pair_idx  = idx

        _auto_running      = True

        _script_pause_flag = True

        _pair_running      = False

        _bot_was_running   = False



        def _wait_and_run(_i=idx):

            global _pending_pair_idx, _script_pause_flag




            target_town = pairs[_i][0] if pairs and 0 <= _i < len(pairs) else ''

            deadline_stop = time.time() + 30

            while time.time() < deadline_stop:

                time.sleep(0.5)




                if not _bot_was_running:

                    break

            time.sleep(1)



            if not _auto_running:

                _pending_pair_idx  = -1

                _script_pause_flag = False

                return




            if target_town:

                log(f'[AutoTrade] par {_i+1}: waiting for town "{target_town}"...')

                _set_status(f'Waiting for {target_town}...')

                deadline_town = time.time() + 120

                arrived = False

                while time.time() < deadline_town:

                    if not _auto_running:

                        _pending_pair_idx  = -1

                        _script_pause_flag = False

                        return

                    try:

                        current = _get_current_town()

                        if target_town in current or current in target_town:

                            arrived = True

                            break

                    except:

                        pass

                    time.sleep(2)

                if not arrived:

                    log(f'[AutoTrade] par {_i+1}: timeout waiting for "{target_town}" — starting anyway')

                else:

                    log(f'[AutoTrade] par {_i+1}: arrived at "{target_town}"')



            time.sleep(2)



            _script_pause_flag = False

            _pending_pair_idx  = -1



            if _auto_running:

                threading.Thread(target=_run_pair, args=(_i,), daemon=True).start()



        threading.Thread(target=_wait_and_run, daemon=True).start()

    except Exception as e:

        log(f'[AutoTrade] ❌ par error: {e}')

    return 0



# ============================================================

#  phBot Events

# ============================================================

def joined_game():

    try:

        c = get_client()

        if c and c.get('window'):

            try: QtBind.setText(gui, lbl_window, str(c['window']))

            except: pass

        ch = get_character_data()

        if ch:

            try: QtBind.setText(gui, lbl_char, ch.get('name','—'))

            except: pass

    except: pass


    autosave.enter()


    def _fill_pet_combobox():

        time.sleep(3)

        _populate_pet_combobox()

    threading.Thread(target=_fill_pet_combobox, daemon=True).start()

    _set_status('Ready')

    log(f'[{pName}] v{pVersion} — Ready.')



# ============================================================




# ============================================================

_resurrecting = False



def _handle_death(scr_name, was_auto, wait_sec=5):


    global _resurrecting, _pet_death_triggered, _death_script_running

    global _auto_running, _bot_was_running, _transport_died_flag



    if _resurrecting:

        return

    _resurrecting = True



    def _run():

        global _resurrecting, _pet_death_triggered, _death_script_running

        global _auto_running, _bot_was_running, _transport_died_flag

        try:


            try: stop_bot()

            except: pass

            time.sleep(1)



            if _stop_flag or not _was_auto_running:

                _set_death_status('Stopped by user.')

                return




            log(f'[AutoTrade] Death detected — waiting {wait_sec}s...')

            _set_death_status(f'Died — waiting {wait_sec}s...')

            for _ in range(wait_sec * 2):

                if _stop_flag: return

                time.sleep(0.5)



            if _stop_flag:

                _set_death_status('Stopped by user.')

                return




            try:

                use_return_scroll()

                log('[AutoTrade] Return scroll used → waiting 5s...')

                _set_death_status('Return scroll used → waiting 5s...')

                for _ in range(10):

                    if _stop_flag: return

                    time.sleep(0.5)

                inject_joymax(0x3053, b'\x01', True)

            except:

                pass



            if _stop_flag:

                _set_death_status('Stopped by user.')

                return




            if not was_auto:

                _set_death_status('Stopped by user.')

                return



            if scr_name:

                scr_path = _resolve_script_path(scr_name)

                if scr_path:

                    try:

                        set_training_script(scr_path)

                        _death_script_running = True

                        _auto_running         = True

                        _bot_was_running      = True

                        start_bot()

                        log(f'[AutoTrade] Death script started: {scr_name}')

                        _set_death_status(f'Bot started: {scr_name}')

                    except Exception as e:
                        log(f'[AutoTrade] ❌ death script error: {e}')
                        _queue_notification(
                            'Recovery script could not be started: %s' %
                            scr_name, 'errors')
                        _auto_running = False

                else:

                    log(f'[AutoTrade] Death script not found: {scr_name}')

                    _auto_running = False

                    threading.Thread(target=btn_auto_start_cb, daemon=True).start()

            else:

                log('[AutoTrade] No death script → restarting auto...')

                _auto_running = False

                threading.Thread(target=btn_auto_start_cb, daemon=True).start()

        finally:

            _pet_death_triggered  = False

            _transport_died_flag  = False

            _death_script_running = False

            _resurrecting         = False



    threading.Thread(target=_run, daemon=True).start()





def teleported():

    global _teleport_time, _script_teleporting, _script_teleport_time, _gate_crossing

    _teleport_time        = time.time()

    _script_teleport_time = time.time()

    _script_teleporting   = False

    _gate_crossing        = False



def event_loop():

    autosave.tick()



def handle_event(t, data):

    global _death_triggered, _pet_death_triggered

    global _bot_was_running, _pair_running, _auto_running

    global _transport_died_flag, _was_auto_running




    if t == 7:

        if _resurrecting: return

        # AutoTrade calisiyor mu? Calismiyorsa (elle PvP vb.) tamamen yoksay.

        # handle_joymax(0x30BF)'deki ile ayni guard - yoksa normal olumde de sehre donuyordu.

        if not _auto_running and not _bot_was_running and not _pair_running: return

        try:

            if not QtBind.isChecked(gui, chk_char_death): return

        except: return

        try: inject_joymax(0x3053, b'\x01', True)

        except: pass

        scr = ''

        try: scr = QtBind.text(gui, tbx_death_scr).strip()

        except: pass

        log('[AutoTrade] Died → starting death sequence')
        _queue_notification(
            'Character died; recovery sequence started.', 'deaths')
        _set_death_status('Died — starting death sequence...')

        _death_triggered  = True

        _was_auto_running = _auto_running

        _auto_running     = False

        _bot_was_running  = False

        _pair_running     = False

        _handle_death(scr, _was_auto_running, wait_sec=20)




    elif t == 3:

        if _resurrecting: return

        if _death_script_running: return


        try:

            if not QtBind.isChecked(gui, chk_pet_death):

                return

        except:

            return



        current_region = 0

        try:

            pos = get_position()

            if pos: current_region = pos.get('region', 0)

        except: pass



        def _confirm_transport_death(_region=current_region):

            global _pet_death_triggered, _transport_died_flag, _was_auto_running

            global _bot_was_running, _pair_running, _auto_running



            time.sleep(1.0)



            if not _auto_running or _death_script_running or _stop_flag or _transport_died_flag or _resurrecting:

                return



            try:

                pos = get_position()

                new_region = pos.get('region', 0) if pos else 0

                if new_region != _region and _region != 0:

                    return

            except: pass



            if not _auto_running and not _was_auto_running:

                return



            with _death_lock:

                if _pet_death_triggered or _transport_died_flag or _resurrecting:

                    return

                log('[AutoTrade] ⚡ Transport died → starting death sequence')
                _queue_notification(
                    'Transport died; recovery sequence started.', 'deaths')
                _set_death_status('Transport died → returning to town...')

                _pet_death_triggered = True

                _transport_died_flag = True

                _was_auto_running    = _auto_running

                _bot_was_running     = False

                _pair_running        = False

                _auto_running        = False



            scr = ''

            try: scr = QtBind.text(gui, tbx_death_scr).strip()

            except: pass

            _handle_death(scr, _was_auto_running, wait_sec=20)



        threading.Thread(target=_confirm_transport_death, daemon=True).start()





# ============================================================

#  Startup

# ============================================================


_refresh_scripts_comboboxes()

_refresh_death_scripts()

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


autosave = SilkbotAutosave(pName, _read_settings, _show_settings, old=_old_settings)


# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 p8MW80bg_b6XV7uGH45K2l7689oLOCIN2v9nJLK099rG63buY75AnyCCpDHXtHOJ-vdF46NaRGUH0fulcyRHPA
