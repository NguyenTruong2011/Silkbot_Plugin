# Name: TrWheelManager
# Description: Combines Fate, Fortune, and Pen equipment rolling into one safely coordinated phBot plugin.
# Author: Silkbot
# Version: 1.1
#
# Silkbot edition of the phBot plugin 'FWheelManager' (FWheelManager.py).
# The plugin's code below is the author's, unchanged; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the page in Vietnamese and laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrWheelManager'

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
    'Queue & Start →': 'Hàng chờ / Chạy',
    '← Item Setup': 'Quay lại chọn đồ',
    'Refresh': 'Làm mới',
    'Select Item': 'Chọn món này',
    'Test One Roll': 'Quay thử 1 lần',
    'START': 'Bắt đầu',
    'STOP': 'Dừng',
    'Debug to TXT': 'Ghi debug',
    'Debug Folder': 'Thư mục debug',
    'Add Item to Queue': 'Thêm vào hàng chờ',
    'Add / Update': 'Thêm / Sửa',
    'Remove Target': 'Xóa mục tiêu',
    'Remove Item': 'Xóa món',
    'Clear Queue': 'Xóa hết',
    'All targets (AND)': 'Đủ mọi mục tiêu',
    'Any target (OR)': 'Một mục tiêu là đủ',
    '{} ITEM SETUP': '{}: CHỌN ĐỒ',
    '{} AUTOMATION QUEUE': '{}: HÀNG CHỜ',
    '{} / SETUP': '{} / CHỌN ĐỒ',
    '{} / QUEUE': '{} / HÀNG CHỜ',
    'TARGET BLUE LINES': 'SỐ DÒNG XANH CẦN ĐẠT',
    'AVAILABLE STATS': 'CHỈ SỐ CÓ THỂ CHỌN',
    'ITEM TARGETS': 'MỤC TIÊU CỦA MÓN',
    'Ready': 'Sẵn sàng',
    'No item selected': 'Chưa chọn món nào',
    'No verified result yet': 'Chưa có kết quả nào',
    'Durability': 'Độ bền',
    'Attack Rate': 'Tỉ lệ đánh trúng',
    'Evade Block': 'Né đỡ',
    'Critical': 'Chí mạng',
    'Evade Critical': 'Né chí mạng',
    'Block': 'Tỉ lệ đỡ',
    'Block Rate': 'Tỉ lệ đỡ',
    'Parry Ratio': 'Tỉ lệ né',
    'HP/MP Recovery': 'Hồi HP/MP',
    'Frostbite Resist': 'Kháng tê cóng',
    'Fire Resist': 'Kháng cháy',
    'Lightning Resist': 'Kháng sét',
    'Poison Resist': 'Kháng độc',
    'Zombie Resist': 'Kháng thây ma',
    'Stun Resist': 'Kháng choáng',
    'CSMP Resist': 'Kháng CSMP',
    'Disease Resist': 'Kháng bệnh',
    'Sleep Resist': 'Kháng ngủ',
    'Fear Resist': 'Kháng sợ hãi',
    'Combustion Resist': 'Kháng thiêu đốt',
    'Slot {} | +{} | {}': 'Ô {} | +{} | {}',
    '{} Slot {} | {} | {}': '{} Ô {} | {} | {}',
    'Slot {}: {} blue line(s)': 'Ô {}: {} dòng xanh',
    'blue {}': 'dòng xanh {}',
    'ALL: {}': 'Đủ hết: {}',
    'ANY: {}': 'Một là đủ: {}',
    '{} >= {} total': '{}: tổng từ {}',
    '{} x{}': '{} x{}',
    'Debug capture stopped: file unavailable or 10 MB limit reached': 'Đã dừng ghi debug: không ghi được file hoặc file đã tới 10 MB',
    'Debug saved in Log/FWheelManager; use Debug Folder': 'Đã lưu debug trong Log/FWheelManager, bấm "Thư mục debug" để mở',
    'Debug TXT: Log/FWheelManager (Debug Folder opens location)': 'Đang ghi debug vào Log/FWheelManager (bấm "Thư mục debug" để mở)',
    'Could not create debug TXT in the phBot Log folder': 'Không tạo được file debug trong thư mục Log',
    'Debug folder opened; send the latest FWheelManager_debug_*.txt': 'Đã mở thư mục debug, gửi file FWheelManager_debug_*.txt mới nhất',
    'Could not open debug folder: check phBot Log/FWheelManager': 'Không mở được thư mục debug: xem Log/FWheelManager',
    '{}: {} eligible inventory item(s) found': '{}: thấy {} món dùng được trong túi',
    'Select an inventory item first': 'Hãy chọn một món trong túi trước',
    '{} item selected; configure its target': 'Đã chọn món cho {}, giờ đặt mục tiêu cho nó',
    'Select a stat first': 'Hãy chọn một chỉ số trước',
    'Target value is outside the allowed range': 'Mục tiêu nằm ngoài mức cho phép',
    'Target updated: {}': 'Đã sửa mục tiêu: {}',
    'Target added: {}': 'Đã thêm mục tiêu: {}',
    'Select a target to remove': 'Hãy chọn mục tiêu cần xóa',
    'Removed {} target': 'Đã xóa mục tiêu {}',
    'Blue-line target must be between 1 and 32': 'Số dòng xanh phải từ 1 tới 32',
    'Add at least one stat target': 'Hãy thêm ít nhất một mục tiêu',
    '{} queue target updated': 'Đã sửa mục tiêu trong hàng chờ {}',
    'Item added to the {} queue': 'Đã thêm món vào hàng chờ {}',
    'Stop the active operation before editing a queue': 'Hãy dừng việc đang chạy rồi mới sửa hàng chờ',
    'Select a queued item first': 'Hãy chọn một món trong hàng chờ trước',
    'Queued item removed': 'Đã xóa món khỏi hàng chờ',
    'Stop the active operation before clearing a queue': 'Hãy dừng việc đang chạy rồi mới xóa hàng chờ',
    '{} queue cleared': 'Đã xóa hết hàng chờ {}',
    'All {} targets reached': '{}: mọi món đã đạt mục tiêu',
    'Item moved or changed at slot {}': 'Món ở ô {} đã bị chuyển hoặc thay đổi',
    '{} consumable not found': 'Trong túi không có vật phẩm {}',
    'Inventory slot is outside packet range': 'Ô túi nằm ngoài mức cho phép',
    '{} is rolling slot {}...': '{}: đang quay ô {}...',
    '{} operation is already active': '{} đang chạy rồi',
    'Add at least one item to the {} queue': 'Hãy thêm ít nhất một món vào hàng chờ {}',
    'All {} queue items are already complete': 'Mọi món trong hàng chờ {} đã xong',
    'Queued item changed at slot {}': 'Món trong hàng chờ ở ô {} đã thay đổi',
    '{} automation started': '{}: đã bắt đầu',
    'One-roll {} test sent; waiting for 0xB151...': '{}: đã gửi lần quay thử, chờ server trả lời...',
    'Operation stopped': 'Đã dừng',
    'No operation is running': 'Không có gì đang chạy',
    'Item classification is unavailable': 'Không biết loại của món này',
    'Impossible stat(s): {}': 'Món này không thể có: {}',
    'No active item; operation stopped': 'Không còn món nào, đã dừng',
    'Fate response could not be verified': 'Fate: không đọc được trả lời của server',
    'Pen response could not be verified': 'Pen: không đọc được trả lời của server',
    'Fortune response had no verified stats': 'Fortune: trả lời của server không có chỉ số nào đọc được',
    '{} slot {} response processed': '{}: đã nhận kết quả ô {}',
    'One-roll {} test completed': '{}: đã quay thử xong',
    'Packet processing failed; operation stopped': 'Lỗi khi đọc gói tin, đã dừng',
    'Disconnected; operation stopped': 'Mất kết nối, đã dừng',
    'Disconnected': 'Mất kết nối',
    'Unknown code {}': 'Mã lạ {}',
}
QtBind = SilkbotPage(QtBind, _VI)
log = QtBind.logger(log)

import json
import os
import re
import sqlite3
import struct
import webbrowser
import time
from datetime import datetime
from threading import Timer, RLock


pName = 'FWheelManager'
pVersion = '1.1'
DISCORD_URL = ''

OPCODE_REQUEST = 0x7151
OPCODE_RESPONSE = 0xB151
COLOR_PRIMARY = '#5b57e0'
COLOR_TEXT = '#2b3038'
COLOR_MUTED = '#9aa0ac'
COLOR_SUCCESS = '#1f9d63'
COLOR_WARNING = '#c98a1a'
COLOR_ERROR = '#d93a4d'
OFFSCREEN_X = -3000
MAX_LINES = 32
MAX_TARGET_VALUE = 2147483647

MODES = ('fate', 'fortune', 'pen')
MODE_LABELS = {'fate': 'Fate', 'fortune': 'Fortune', 'pen': 'Pen'}
MODE_DELAYS = {'fate': 0.55, 'fortune': 0.45, 'pen': 1.55}
NEXT_ITEM_DELAY = 0.85
CONSUMABLE_NAMES = {
    'fate': ('Wheel of Fate',),
    'fortune': ('Wheel of Fortune',),
    'pen': ('Feather Pen of Fortune',)
}

WEAPON_STATS = ['STR', 'INT', 'Durability', 'Attack Rate', 'Evade Block', 'Critical']
SHIELD_STATS = ['STR', 'INT', 'Durability', 'Evade Critical', 'Block']
ARMOR_STATS = {
    1: ['STR', 'INT', 'Durability', 'Parry Ratio', 'HP', 'MP'],
    2: ['STR', 'INT', 'Durability', 'Parry Ratio'],
    3: ['STR', 'INT', 'Durability', 'Parry Ratio', 'HP', 'MP', 'HP/MP Recovery'],
    4: ['STR', 'INT', 'Durability', 'Parry Ratio', 'HP', 'MP'],
    5: ['STR', 'INT', 'Durability', 'Parry Ratio'],
    6: ['STR', 'INT', 'Durability', 'Parry Ratio']
}
ACCESSORY_BASE_STATS = [
    'STR', 'INT', 'Frostbite Resist', 'Fire Resist', 'Lightning Resist',
    'Poison Resist', 'Zombie Resist'
]
ACCESSORY_STATS = {
    1: ACCESSORY_BASE_STATS + ['CSMP Resist', 'Sleep Resist'],
    2: ACCESSORY_BASE_STATS + ['Stun Resist'],
    3: ACCESSORY_BASE_STATS + ['Disease Resist', 'Fear Resist']
}
WEAPON_NAMES = {
    2: 'Sword', 3: 'Blade', 4: 'Spear', 5: 'Glaive', 6: 'Bow',
    7: 'One-handed Sword', 8: 'Two-handed Sword', 9: 'Axe',
    10: 'Warlock Rod', 11: 'Staff', 12: 'Crossbow', 13: 'Dagger',
    14: 'Harp', 15: 'Cleric Rod'
}
ARMOR_NAMES = {1: 'Head', 2: 'Shoulder', 3: 'Chest', 4: 'Legs', 5: 'Hands', 6: 'Foot'}
ACCESSORY_NAMES = {1: 'Earring', 2: 'Necklace', 3: 'Ring'}

CLASSIC_CODES = {
    0x0A: 'STR', 0x0B: 'INT', 0x0C: 'Durability', 0x0F: 'Evade Critical',
    0x10: 'Parry Ratio', 0x11: 'HP', 0x12: 'MP', 0x13: 'Frostbite Resist',
    0x14: 'Lightning Resist', 0x15: 'Fire Resist', 0x16: 'Poison Resist',
    0x17: 'Zombie Resist', 0x19: 'Block', 0x1A: 'Stun Resist',
    0x1C: 'CSMP Resist', 0x1D: 'Disease Resist', 0x1E: 'Sleep Resist',
    0x1F: 'Fear Resist', 0x39: 'STR', 0x53: 'STR', 0x54: 'STR',
    0x55: 'STR', 0x3A: 'INT', 0x56: 'INT', 0x57: 'INT', 0x58: 'INT',
    0x3B: 'Durability', 0x59: 'Durability', 0x5A: 'Durability',
    0x47: 'Critical', 0x7D: 'Critical', 0x7E: 'Critical',
    0x3C: 'Attack Rate', 0x5C: 'Attack Rate', 0x3D: 'Block Rate',
    0x5F: 'Block Rate', 0x40: 'HP', 0x68: 'HP', 0x41: 'MP', 0x6B: 'MP',
    0x49: 'Stun', 0x4A: 'HP/MP Recovery', 0x4B: 'Combustion',
    0x4C: 'Disease', 0x4D: 'Sleep', 0x4E: 'Fear'
}
# High-degree weapon family verified from this server's Fortune responses.
# These codes overlap with classic meanings, so they must only be applied
# after the selected item has been classified as a weapon.
WEAPON_CONTEXT_CODES = {
    0x69: 'STR', 0x6A: 'INT', 0x6B: 'Durability',
    0x6C: 'Attack Rate', 0x6D: 'Evade Block', 0x77: 'Critical'
}
DG12_CODES = {
    0x0049: 'STR', 0x004F: 'INT', 0x0067: 'Attack Rate',
    0x0073: 'Evade Block', 0x008B: 'HP', 0x0097: 'MP', 0x010C: 'Critical'
}
IGNORED_RESPONSE_STATS = {'Athanasia', 'Solid', 'Luck', 'Repair'}
PEN_STAT_CODES = {
    0x39: 'STR', 0x53: 'STR', 0x54: 'STR', 0x55: 'STR',
    0x3A: 'INT', 0x56: 'INT', 0x57: 'INT', 0x58: 'INT',
    0x3B: 'Durability', 0x59: 'Durability', 0x5A: 'Durability',
    0x3C: 'Attack Rate', 0x5C: 'Attack Rate', 0x3D: 'Evade Block',
    0x5F: 'Evade Block', 0x3E: 'Evade Critical', 0x3F: 'Parry Ratio',
    0x65: 'Parry Ratio', 0x40: 'HP', 0x68: 'HP', 0x41: 'MP', 0x6B: 'MP',
    0x42: 'Frostbite Resist', 0x43: 'Lightning Resist', 0x44: 'Fire Resist',
    0x45: 'Poison Resist', 0x46: 'Zombie Resist', 0x47: 'Critical',
    0x7D: 'Critical', 0x7E: 'Critical', 0x48: 'Block', 0x49: 'Stun Resist',
    0x4A: 'HP/MP Recovery', 0x4B: 'Combustion Resist', 0x4C: 'Disease Resist',
    0x4D: 'Sleep Resist', 0x4E: 'Fear Resist'
}
PEN_STATS = []
for _name in PEN_STAT_CODES.values():
    if _name not in PEN_STATS:
        PEN_STATS.append(_name)

states = {}
for _mode in MODES:
    states[_mode] = {
        'inventory': [], 'queue': [], 'targets': [], 'available': [],
        'selected': None, 'index': 0, 'last_result': None
    }
test_items = {mode: None for mode in MODES}

visible_mode = 'fate'
visible_page = 'setup'
active_mode = None
awaiting_response = False
single_roll = False
timer_token = 0
pending_timer = None
magic_option_codes = {}
magic_option_records = []
magic_database_path = None
magic_database_identity = None
debug_enabled = False
debug_path = None
debug_lock = RLock()
debug_last_request = None
DEBUG_MAX_BYTES = 10 * 1024 * 1024


def debug_write(message):
    global debug_enabled
    with debug_lock:
        if not debug_enabled or not debug_path:
            return
        try:
            if os.path.getsize(debug_path) >= DEBUG_MAX_BYTES:
                raise ValueError('Debug file reached 10 MB; start a new capture')
            with open(debug_path, 'a', encoding='utf-8') as output:
                output.write('%s %s\n' % (datetime.now().isoformat(), message))
        except Exception:
            debug_enabled = False
            QtBind.setChecked(gui, chk_debug, False)
            set_status('Debug capture stopped: file unavailable or 10 MB limit reached', COLOR_ERROR)


def debug_changed(checked):
    global debug_enabled, debug_path, debug_last_request
    with debug_lock:
        if not checked:
            debug_write('CAPTURE STOPPED')
            debug_enabled = False
            set_status('Debug saved in Log/FWheelManager; use Debug Folder', COLOR_MUTED)
            return
        try:
            folder = os.path.join(get_log_dir(), pName)
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, '%s_debug_%s_%d.txt' % (
                pName, datetime.now().strftime('%Y%m%d_%H%M%S_%f'), os.getpid()))
            with open(path, 'x', encoding='utf-8') as output:
                output.write('%s v%s diagnostic capture\n' % (pName, pVersion))
            debug_path = path
            debug_enabled = True
            debug_last_request = None
            character = get_character_data() or {}
            debug_write('SESSION ' + json.dumps({
                'server': character.get('server'), 'locale': get_locale(),
                'database': magic_database_path, 'database_codes': len(magic_option_codes),
                'mode_delays': MODE_DELAYS, 'active_mode': active_mode,
                'awaiting_response': awaiting_response}, ensure_ascii=True))
            set_status('Debug TXT: Log/FWheelManager (Debug Folder opens location)', COLOR_SUCCESS)
        except Exception:
            debug_enabled = False
            QtBind.setChecked(gui, chk_debug, False)
            set_status('Could not create debug TXT in the phBot Log folder', COLOR_ERROR)


def debug_folder_clicked():
    try:
        folder = os.path.dirname(debug_path) if debug_path else os.path.join(get_log_dir(), pName)
        os.makedirs(folder, exist_ok=True)
        os.startfile(folder)
        set_status('Debug folder opened; send the latest FWheelManager_debug_*.txt', COLOR_SUCCESS)
    except Exception:
        set_status('Could not open debug folder: check phBot Log/FWheelManager', COLOR_ERROR)


def debug_packet(direction, opcode, data, source):
    global debug_last_request
    if not debug_enabled:
        return
    try:
        with debug_lock:
            now = time.monotonic()
            details = {'source': source, 'active_mode': active_mode,
                       'awaiting_response': awaiting_response, 'bytes': len(data),
                       'hex': ' '.join('%02X' % value for value in data[:4096]),
                       'truncated': len(data) > 4096}
            if direction == 'TX':
                debug_last_request = (now, source)
                if len(data) >= 5 and data[:3] == b'\x02\x19\x02':
                    for label, slot in (('item', data[3]), ('consumable', data[4])):
                        item = find_inventory_item(slot) or {}
                        details[label] = dict((key, item.get(key)) for key in
                                              ('model', 'name', 'servername', 'quantity', 'plus'))
                        details[label]['slot'] = slot
                if source == 'plugin' and active_mode:
                    details['target'] = active_item(active_mode)
            elif debug_last_request:
                details['ms_since_last_observed_request'] = round((now - debug_last_request[0]) * 1000, 1)
                details['last_request_source'] = debug_last_request[1]
                debug_last_request = None
            debug_write('%s 0x%04X %s' % (direction, opcode, json.dumps(details, ensure_ascii=True)))
    except Exception as error:
        debug_write('Capture metadata error: %s' % error)


def plugin_log(message):
    log('[%s] %s' % (pName, str(message)))


def readonly_database(path):
    uri = 'file:' + os.path.abspath(path).replace('\\', '/') + '?mode=ro'
    try:
        return sqlite3.connect(uri, uri=True)
    except Exception:
        # Some phBot embedded Python/SQLite builds do not expose URI mode.
        # query_only keeps the compatibility connection unable to mutate data.
        connection = sqlite3.connect(path)
        connection.execute('PRAGMA query_only = ON')
        return connection


def phbot_root_candidates():
    candidates = []
    raw_paths = [os.getcwd(), os.path.dirname(os.path.abspath(__file__))]
    for getter in (get_config_dir, get_log_dir):
        try:
            folder = getter()
        except Exception:
            folder = None
        if folder:
            raw_paths.append(os.path.dirname(os.path.normpath(folder)))
    for path in raw_paths:
        current = os.path.abspath(path)
        for unused in range(3):
            if current not in candidates:
                candidates.append(current)
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
    return candidates


def normalized_identity(value):
    return ''.join(character.lower() for character in str(value or '') if character.isalnum())


def server_entry_matches(key, entry, active_server):
    active = normalized_identity(active_server)
    if not active:
        return False
    candidates = [key, entry.get('division')]
    candidates.extend(entry.get('servers', []))
    for candidate in candidates:
        value = normalized_identity(candidate)
        if value == active:
            return True
        if len(value) >= 4 and (value in active or active in value):
            return True
    return False


def normalized_path(value):
    return os.path.normcase(os.path.normpath(str(value or '').replace('/', os.sep)))


def active_database_path():
    locale = int(get_locale())
    character = get_character_data() or {}
    server = str(character.get('server') or '')
    if locale not in (18, 56) and not server:
        return None
    searched = []
    scan_errors = []
    for bot_path in phbot_root_candidates():
        data_path = os.path.join(bot_path, 'Data')
        if not os.path.isdir(data_path):
            continue
        searched.append(bot_path)
        if locale in (18, 56):
            filename = 'iSRO.db3' if locale == 18 else 'TRSRO.db3'
            path = os.path.join(data_path, filename)
            if os.path.isfile(path):
                return path
            continue
        try:
            with open(os.path.join(bot_path, 'vSRO.json'), 'r', encoding='utf-8') as source:
                servers = json.load(source)
        except Exception:
            continue
        media_path = None
        matched_entry = None
        for key, entry in servers.items():
            if server_entry_matches(key, entry, server):
                matched_entry = entry
                media_path = entry.get('path')
                break
        if not media_path:
            continue
        try:
            names = sorted(name for name in os.listdir(data_path) if name.lower().endswith('.db3'))
        except Exception:
            continue
        for name in names:
            path = os.path.join(data_path, name)
            connection = None
            try:
                connection = readonly_database(path)
                database_paths = connection.execute(
                    'SELECT v FROM data WHERE k=?', ('path',)).fetchall()
                if any(normalized_path(row[0]) == normalized_path(media_path)
                       for row in database_paths):
                    return path
            except Exception as error:
                if len(scan_errors) < 3:
                    scan_errors.append('%s: %s' % (name, error))
            finally:
                if connection:
                    connection.close()
    if searched:
        plugin_log('No active database match for locale=%d server=%r under: %s' % (
            locale, server, ', '.join(searched)))
    if scan_errors:
        plugin_log('Database scan error(s): %s' % ' | '.join(scan_errors))
    return None


def canonical_magic_option(name, display):
    key = str(name or '').upper()
    exact = {
        'MATTR_STR': 'STR', 'MATTR_INT': 'INT', 'MATTR_DUR': 'Durability',
        'MATTR_HR': 'Attack Rate', 'MATTR_ER': 'Parry Ratio',
        'MATTR_EVADE_BLOCK': 'Evade Block', 'MATTR_EVADE_CRITICAL': 'Evade Critical',
        'MATTR_BLOCKRATE': 'Block', 'MATTR_CRITICAL': 'Critical',
        'MATTR_HP': 'HP', 'MATTR_MP': 'MP', 'MATTR_REGENHPMP': 'HP/MP Recovery',
        'MATTR_RESIST_FROSTBITE': 'Frostbite Resist',
        'MATTR_RESIST_BURN': 'Fire Resist', 'MATTR_RESIST_ESHOCK': 'Lightning Resist',
        'MATTR_RESIST_POISON': 'Poison Resist', 'MATTR_RESIST_ZOMBIE': 'Zombie Resist',
        'MATTR_RESIST_CSMP': 'CSMP Resist', 'MATTR_RESIST_SLEEP': 'Sleep Resist',
        'MATTR_RESIST_STUN': 'Stun Resist', 'MATTR_RESIST_DISEASE': 'Disease Resist',
        'MATTR_RESIST_FEAR': 'Fear Resist', 'MATTR_ATHANASIA': 'Athanasia',
        'MATTR_SOLID': 'Solid', 'MATTR_LUCK': 'Luck', 'MATTR_REPAIR': 'Repair'
    }
    return exact.get(key)


def load_magic_option_codes():
    global magic_option_codes, magic_option_records
    global magic_database_path, magic_database_identity
    character = get_character_data() or {}
    identity = (int(get_locale()), str(character.get('server') or ''))
    if magic_database_identity == identity:
        return bool(magic_option_codes)
    magic_database_identity = identity
    magic_option_codes = {}
    magic_option_records = []
    magic_database_path = active_database_path()
    if not magic_database_path:
        plugin_log('Active magic-option database could not be identified; using built-in layouts')
        return False
    connection = None
    try:
        connection = readonly_database(magic_database_path)
        for option_id, name, degree, items, display in connection.execute(
                'SELECT id,name,degree,items,display FROM magicoption'):
            canonical = canonical_magic_option(name, display)
            if canonical:
                record = {
                    'name': canonical, 'degree': int(degree or 0), 'items': str(items or '')
                }
                magic_option_codes[int(option_id)] = record
                magic_option_records.append(record)
        plugin_log('Loaded %d magic-option codes from active database %s' % (
            len(magic_option_codes), os.path.basename(magic_database_path)))
        return bool(magic_option_codes)
    except Exception as error:
        magic_option_codes = {}
        magic_option_records = []
        plugin_log('Could not load active magic-option database: %s' % error)
        return False
    finally:
        if connection:
            connection.close()


def fixed_width_text(content, width):
    return ('<table width="{0}" cellspacing="0" cellpadding="0">'
            '<tr><td>{1}</td></tr></table>').format(width, content)


def html_safe(value):
    return str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def set_status(message, color=COLOR_MUTED):
    debug_write('STATUS %s' % message)
    QtBind.setText(gui, lbl_status, fixed_width_text(
        '<font color="%s"><b>%s</b></font>' % (color, html_safe(message)), 740))


def set_result(mode, message, color=COLOR_MUTED):
    debug_write('RESULT %s: %s' % (mode, message))
    states[mode]['last_result'] = message
    QtBind.setText(gui, result_labels[mode], fixed_width_text(
        '<font color="%s">%s</font>' % (color, html_safe(message)), 740))


def discord_clicked():
    try:
        webbrowser.open(DISCORD_URL)
        set_status('Opening Discord invite...', COLOR_SUCCESS)
    except Exception as error:
        plugin_log('Discord link error: %s' % error)
        set_status('Could not open Discord invite', COLOR_ERROR)


def item_degree(item_data):
    servername = str(item_data.get('servername') or '')
    for token in re.findall(r'(?:^|_)(\d{1,2})(?:_|$)', servername):
        degree = int(token)
        if 1 <= degree <= 15:
            return degree
    return None


def item_magic_categories(tid2, tid3):
    if tid2 == 6:
        return {'weapon'}
    if tid2 == 4:
        return {'shield'}
    if tid2 in (1, 2, 3, 9, 10, 11):
        categories = {'armor'}
        piece = {1: 'helm', 3: 'mail', 4: 'pants'}.get(tid3)
        if piece:
            categories.add(piece)
        return categories
    if tid2 in (5, 12):
        categories = {'accessory'}
        subtype = {1: 'earring', 2: 'necklace', 3: 'ring'}.get(tid3)
        if subtype:
            categories.add(subtype)
        return categories
    return set()


def database_available_stats(item_data, tid2, tid3):
    if not load_magic_option_codes():
        return []
    categories = item_magic_categories(tid2, tid3)
    if not categories:
        return []
    degree = item_degree(item_data)
    matching = []
    if degree is not None:
        matching = [record for record in magic_option_records if record['degree'] == degree]
    if not matching:
        matching = magic_option_records
    result = []
    for record in matching:
        option_categories = set(value.strip().lower() for value in record['items'].split(',') if value.strip())
        name = record['name']
        if categories.isdisjoint(option_categories) or name in IGNORED_RESPONSE_STATS:
            continue
        if name not in result:
            result.append(name)
    return result


def item_classification(item):
    try:
        data = get_item(int(item.get('model', 0)))
    except Exception:
        data = None
    if not data or int(data.get('tid1', 0)) != 1:
        return None
    tid2 = int(data.get('tid2', 0))
    tid3 = int(data.get('tid3', 0))
    if tid2 == 6 and tid3 in WEAPON_NAMES:
        fallback = list(WEAPON_STATS)
        return ('Weapon', WEAPON_NAMES[tid3], database_available_stats(data, tid2, tid3) or fallback)
    if tid2 == 4 and tid3 in (1, 2):
        fallback = list(SHIELD_STATS)
        return ('Shield', 'Chinese Shield' if tid3 == 1 else 'European Shield',
                database_available_stats(data, tid2, tid3) or fallback)
    if tid2 in (1, 2, 3, 9, 10, 11) and tid3 in ARMOR_STATS:
        family = {1: 'Garment', 2: 'Protector', 3: 'Armor', 9: 'Robe', 10: 'Light Armor', 11: 'Heavy Armor'}[tid2]
        fallback = list(ARMOR_STATS[tid3])
        return ('Armor', '%s %s' % (family, ARMOR_NAMES[tid3]),
                database_available_stats(data, tid2, tid3) or fallback)
    if tid2 in (5, 12) and tid3 in ACCESSORY_STATS:
        race = 'Chinese' if tid2 == 5 else 'European'
        fallback = list(ACCESSORY_STATS[tid3])
        return ('Accessory', '%s %s' % (race, ACCESSORY_NAMES[tid3]),
                database_available_stats(data, tid2, tid3) or fallback)
    return None


def inventory_snapshot(mode):
    inventory = get_inventory()
    if not inventory or 'items' not in inventory:
        return []
    result = []
    for slot, item in enumerate(inventory['items']):
        if slot < 13 or not item:
            continue
        classification = item_classification(item)
        if not classification:
            continue
        copied = dict(item)
        copied['slot'] = slot
        copied['subtype'] = classification[1]
        copied['available_stats'] = classification[2]
        result.append(copied)
    return result


def find_inventory_item(slot):
    inventory = get_inventory()
    items = inventory.get('items', []) if inventory else []
    return items[slot] if 0 <= slot < len(items) else None


def find_consumable_slot(mode):
    inventory = get_inventory()
    if not inventory or 'items' not in inventory:
        return None
    names = CONSUMABLE_NAMES[mode]
    for slot, item in enumerate(inventory['items']):
        item_name = str(item.get('name', '')) if item else ''
        if any(name in item_name for name in names):
            return slot
    return None


def selected_item(mode):
    widget = inventory_lists[mode]
    index = QtBind.currentIndex(gui, widget)
    values = states[mode]['inventory']
    return values[index] if 0 <= index < len(values) else None


def format_item(item):
    return 'Slot %d | +%s | %s' % (item['slot'], item.get('plus', 0), item.get('name', 'Unknown'))


def refresh_inventory(mode):
    state = states[mode]
    state['inventory'] = inventory_snapshot(mode)
    QtBind.clear(gui, inventory_lists[mode])
    for item in state['inventory']:
        suffix = ' | %s' % item['subtype'] if mode == 'fortune' else ''
        QtBind.append(gui, inventory_lists[mode], format_item(item) + suffix)
    set_status('%s: %d eligible inventory item(s) found' % (
        MODE_LABELS[mode], len(state['inventory'])),
        COLOR_SUCCESS if state['inventory'] else COLOR_WARNING)


def fate_refresh_inventory(): refresh_inventory('fate')
def fortune_refresh_inventory(): refresh_inventory('fortune')
def pen_refresh_inventory(): refresh_inventory('pen')


def inspect_item(mode):
    state = states[mode]
    item = selected_item(mode)
    if not item:
        set_status('Select an inventory item first', COLOR_WARNING)
        return
    state['selected'] = {'slot': item['slot'], 'model': item['model']}
    QtBind.setText(gui, selected_labels[mode], fixed_width_text(
        '<font color="%s"><b>%s</b></font>' % (COLOR_TEXT, html_safe(format_item(item))), 350))
    if mode in ('fortune', 'pen'):
        state['available'] = list(item['available_stats'])
        if all(name in state['available'] for name in ('STR', 'INT')):
            state['available'].insert(state['available'].index('INT') + 1, 'STR+INT')
        state['targets'] = []
        QtBind.clear(gui, stat_lists[mode])
        QtBind.clear(gui, target_lists[mode])
        for name in state['available']:
            QtBind.append(gui, stat_lists[mode], name)
    set_status('%s item selected; configure its target' % MODE_LABELS[mode], COLOR_MUTED)


def fate_inspect(): inspect_item('fate')
def fortune_inspect(): inspect_item('fortune')
def pen_inspect(): inspect_item('pen')


def refresh_targets(mode):
    QtBind.clear(gui, target_lists[mode])
    for target in states[mode]['targets']:
        if mode == 'fortune':
            text = '%s x%d' % (target['name'], target['count'])
        else:
            text = '%s >= %d total' % (target['name'], target['value'])
        QtBind.append(gui, target_lists[mode], text)


def add_stat_target(mode):
    name = QtBind.text(gui, stat_lists[mode])
    if not name:
        set_status('Select a stat first', COLOR_WARNING)
        return
    try:
        value = int(QtBind.text(gui, target_inputs[mode]).strip())
    except Exception:
        value = 0
    maximum = MAX_LINES if mode == 'fortune' else MAX_TARGET_VALUE
    if value < 1 or value > maximum:
        set_status('Target value is outside the allowed range', COLOR_ERROR)
        return
    key = 'count' if mode == 'fortune' else 'value'
    for target in states[mode]['targets']:
        if target['name'] == name:
            target[key] = value
            refresh_targets(mode)
            set_status('Target updated: %s' % name, COLOR_SUCCESS)
            return
    states[mode]['targets'].append({'name': name, key: value})
    refresh_targets(mode)
    set_status('Target added: %s' % name, COLOR_SUCCESS)


def fortune_add_target(): add_stat_target('fortune')
def pen_add_target(): add_stat_target('pen')


def remove_stat_target(mode):
    index = QtBind.currentIndex(gui, target_lists[mode])
    if index < 0 or index >= len(states[mode]['targets']):
        set_status('Select a target to remove', COLOR_WARNING)
        return
    removed = states[mode]['targets'].pop(index)
    refresh_targets(mode)
    set_status('Removed %s target' % removed['name'], COLOR_MUTED)


def fortune_remove_target(): remove_stat_target('fortune')
def pen_remove_target(): remove_stat_target('pen')


def queue_item(mode):
    state = states[mode]
    item = selected_item(mode)
    if not item:
        set_status('Select an inventory item first', COLOR_WARNING)
        return
    queued = {
        'slot': item['slot'], 'model': item['model'],
        'name': item.get('name', 'Unknown'), 'completed': False
    }
    if mode == 'fate':
        try:
            target = int(QtBind.text(gui, target_inputs[mode]).strip())
        except Exception:
            target = 0
        if target < 1 or target > MAX_LINES:
            set_status('Blue-line target must be between 1 and 32', COLOR_ERROR)
            return
        queued.update({'target': target, 'last_count': None})
    else:
        if not state['targets']:
            set_status('Add at least one stat target', COLOR_WARNING)
            return
        queued['targets'] = [dict(value) for value in state['targets']]
        if mode == 'fortune':
            match_index = QtBind.currentIndex(gui, match_logic_widgets[mode])
            queued['match'] = 'any' if match_index == 1 else 'all'
        if mode == 'pen':
            queued['totals'] = {}
    for index, existing in enumerate(state['queue']):
        if existing['slot'] == queued['slot']:
            state['queue'][index] = queued
            refresh_queue(mode)
            set_status('%s queue target updated' % MODE_LABELS[mode], COLOR_SUCCESS)
            return
    state['queue'].append(queued)
    refresh_queue(mode)
    set_status('Item added to the %s queue' % MODE_LABELS[mode], COLOR_SUCCESS)


def fate_queue_item(): queue_item('fate')
def fortune_queue_item(): queue_item('fortune')
def pen_queue_item(): queue_item('pen')


def target_summary(mode, item):
    if mode == 'fate':
        current = '?' if item['last_count'] is None else item['last_count']
        return 'blue %s/%d' % (current, item['target'])
    if mode == 'fortune':
        logic = str(item.get('match', 'all')).upper()
        return '%s: %s' % (logic, ', '.join(
            '%s x%d' % (x['name'], x['count']) for x in item['targets']))
    return ', '.join('%s %s/%d' % (
        x['name'], item['totals'].get(x['name'], '?'), x['value']) for x in item['targets'])


def refresh_queue(mode):
    QtBind.clear(gui, queue_lists[mode])
    state = states[mode]
    for index, item in enumerate(state['queue']):
        if item.get('completed', False):
            marker = u'✓'
        elif active_mode == mode and index == state['index']:
            marker = '>'
        else:
            marker = ' '
        QtBind.append(gui, queue_lists[mode], '%s Slot %d | %s | %s' % (
            marker, item['slot'], target_summary(mode, item), item['name']))


def remove_queue_item(mode):
    if active_mode is not None:
        set_status('Stop the active operation before editing a queue', COLOR_WARNING)
        return
    index = QtBind.currentIndex(gui, queue_lists[mode])
    if index < 0 or index >= len(states[mode]['queue']):
        set_status('Select a queued item first', COLOR_WARNING)
        return
    del states[mode]['queue'][index]
    refresh_queue(mode)
    set_status('Queued item removed', COLOR_MUTED)


def clear_queue(mode):
    if active_mode is not None:
        set_status('Stop the active operation before clearing a queue', COLOR_WARNING)
        return
    states[mode]['queue'][:] = []
    refresh_queue(mode)
    set_status('%s queue cleared' % MODE_LABELS[mode], COLOR_MUTED)


def fate_remove_queue(): remove_queue_item('fate')
def fortune_remove_queue(): remove_queue_item('fortune')
def pen_remove_queue(): remove_queue_item('pen')
def fate_clear_queue(): clear_queue('fate')
def fortune_clear_queue(): clear_queue('fortune')
def pen_clear_queue(): clear_queue('pen')


def invalidate_timer():
    global pending_timer, timer_token, awaiting_response
    timer_token += 1
    awaiting_response = False
    if pending_timer:
        try:
            pending_timer.cancel()
        except Exception:
            pass
    pending_timer = None


def schedule_request(delay, mode):
    global pending_timer
    token = timer_token
    def callback():
        if active_mode == mode and token == timer_token:
            send_request(mode)
    pending_timer = Timer(delay, callback)
    pending_timer.daemon = True
    pending_timer.start()


def active_item(mode):
    if single_roll and test_items.get(mode):
        return test_items[mode]
    state = states[mode]
    return state['queue'][state['index']] if 0 <= state['index'] < len(state['queue']) else None


def next_pending_index(mode, start=0):
    queue = states[mode]['queue']
    for index in range(max(0, start), len(queue)):
        if not queue[index].get('completed', False):
            return index
    return None


def send_request(mode):
    global awaiting_response
    if active_mode != mode or awaiting_response:
        return
    item = active_item(mode)
    if not item:
        stop_operation('All %s targets reached' % MODE_LABELS[mode], COLOR_SUCCESS)
        return
    live = find_inventory_item(item['slot'])
    if not live or live.get('model') != item['model']:
        stop_operation('Item moved or changed at slot %d' % item['slot'], COLOR_ERROR)
        return
    consumable_slot = find_consumable_slot(mode)
    if consumable_slot is None:
        stop_operation('%s consumable not found' % MODE_LABELS[mode], COLOR_ERROR)
        return
    if item['slot'] > 255 or consumable_slot > 255:
        stop_operation('Inventory slot is outside packet range', COLOR_ERROR)
        return
    awaiting_response = True
    request = b'\x02\x19\x02' + bytes([item['slot'], consumable_slot])
    debug_packet('TX', OPCODE_REQUEST, request, 'plugin')
    inject_joymax(OPCODE_REQUEST, request, False)
    set_status('%s is rolling slot %d...' % (MODE_LABELS[mode], item['slot']), COLOR_WARNING)


def start_mode(mode):
    global active_mode, single_roll
    if active_mode is not None:
        set_status('%s operation is already active' % MODE_LABELS[active_mode], COLOR_WARNING)
        return
    state = states[mode]
    if not state['queue']:
        set_status('Add at least one item to the %s queue' % MODE_LABELS[mode], COLOR_WARNING)
        return
    pending_index = next_pending_index(mode)
    if pending_index is None:
        set_status('All %s queue items are already complete' % MODE_LABELS[mode], COLOR_SUCCESS)
        refresh_queue(mode)
        return
    for item in state['queue']:
        if item.get('completed', False):
            continue
        live = find_inventory_item(item['slot'])
        if not live or live.get('model') != item['model']:
            set_status('Queued item changed at slot %d' % item['slot'], COLOR_ERROR)
            return
    if find_consumable_slot(mode) is None:
        set_status('%s consumable not found' % MODE_LABELS[mode], COLOR_ERROR)
        return
    state['index'] = pending_index
    active_mode = mode
    single_roll = False
    invalidate_timer()
    refresh_all_queues()
    set_status('%s automation started' % MODE_LABELS[mode], COLOR_SUCCESS)
    send_request(mode)


def test_mode(mode):
    global active_mode, single_roll
    if active_mode is not None:
        set_status('%s operation is already active' % MODE_LABELS[active_mode], COLOR_WARNING)
        return
    item = selected_item(mode)
    if not item:
        set_status('Select an inventory item first', COLOR_WARNING)
        return
    test_items[mode] = {
        'slot': item['slot'], 'model': item['model'], 'name': item.get('name', 'Unknown'),
        'target': 1, 'last_count': None, 'targets': [], 'totals': {}
    }
    active_mode = mode
    single_roll = True
    invalidate_timer()
    send_request(mode)
    set_status('One-roll %s test sent; waiting for 0xB151...' % MODE_LABELS[mode], COLOR_WARNING)


def fate_start(): start_mode('fate')
def fortune_start(): start_mode('fortune')
def pen_start(): start_mode('pen')
def fate_test(): test_mode('fate')
def fortune_test(): test_mode('fortune')
def pen_test(): test_mode('pen')


def stop_operation(message='Operation stopped', color=COLOR_WARNING):
    global active_mode, single_roll
    old_mode = active_mode
    if old_mode:
        test_items[old_mode] = None
    active_mode = None
    single_roll = False
    invalidate_timer()
    if old_mode:
        refresh_queue(old_mode)
    set_status(message, color)


def stop_clicked():
    if active_mode is None:
        set_status('No operation is running', COLOR_MUTED)
    else:
        stop_operation()


def parse_fate(data):
    if len(data) < 43 or data[0] != 1 or data[2] != 1:
        return None
    count = data[26]
    if count < 1 or count > MAX_LINES + 1:
        return None
    blue_count = count - 1
    return (data[4], blue_count) if len(data) >= 43 + blue_count * 8 else None


def parse_fortune(data, item=None):
    # vSRO responses contain a complete option record section at offset 27:
    # optionCount at 26, followed by [uint32 magicOptionID][uint32 value].
    # Resolve those IDs from the database selected by phBot for the active server.
    if (item is not None and len(data) >= 35 and data[0] == 1 and data[2] == 1 and
            data[4] == item['slot'] and load_magic_option_codes()):
        count = data[26]
        records_start = 27
        records_end = records_start + count * 8
        if 1 <= count <= MAX_LINES + 1 and records_end <= len(data):
            options = []
            for index in range(count):
                group = data[records_start + index * 8:records_start + (index + 1) * 8]
                # Verified leading metadata record in Fortune responses.
                # Match its full bytes and position; unknown stat IDs elsewhere
                # must still pass through the normal safety validation.
                if index == 0 and group == b'\x01\x02\x00\x00\x00\x00\x00\x40':
                    continue
                code = struct.unpack_from('<I', group, 0)[0]
                value = struct.unpack_from('<I', group, 4)[0]
                if code == 0:
                    continue
                option = magic_option_codes.get(code)
                options.append({
                    'name': option['name'] if option else 'Unknown code 0x%08X' % code,
                    'value': value, 'code': code, 'format': 'active-db'
                })
            if options:
                return options
    classification = None
    if item is not None:
        live_item = find_inventory_item(item['slot'])
        classification = item_classification(live_item) if live_item else None
    candidates = []
    for start in range(max(0, len(data) - 7)):
        cursor = start
        options = []
        while cursor + 8 <= len(data):
            group = data[cursor:cursor + 8]
            if (group[0] == 0 or group[1] != 2 or group[2] != 0 or group[3] != 0 or
                    group[4] == 0 or group[5] != 0 or group[6] != 0 or group[7] != 0):
                break
            name = CLASSIC_CODES.get(group[0])
            if classification and classification[0] == 'Weapon':
                name = WEAPON_CONTEXT_CODES.get(group[0], name)
            options.append({'name': name or 'Unknown code 0x%02X' % group[0],
                            'value': group[4]})
            cursor += 8
        if options:
            candidates.append((start, options))
    if candidates:
        candidates.sort(key=lambda entry: (-len(entry[1]), entry[0]))
        return candidates[0][1]
    if len(data) >= 35:
        options = []
        for index in range(len(data[35:]) // 8):
            group = data[35 + index * 8:43 + index * 8]
            code = struct.unpack_from('<I', group, 0)[0]
            if code in DG12_CODES:
                options.append({'name': DG12_CODES[code], 'value': struct.unpack_from('<I', group, 4)[0]})
        return options
    return []


def normalize_fortune_options(item, options):
    classification = item_classification(find_inventory_item(item['slot']))
    if not classification:
        return False, 'Item classification is unavailable'
    available = classification[2]
    for option in options:
        if option['name'] == 'Block Rate' and 'Evade Block' in available:
            option['name'] = 'Evade Block'
        elif option['name'] == 'Block Rate' and 'Block' in available:
            option['name'] = 'Block'
    invalid = sorted(set(option['name'] for option in options
                         if option['name'] not in available and option['name'] not in IGNORED_RESPONSE_STATS))
    if invalid:
        return False, 'Impossible stat(s): %s' % ', '.join(invalid)
    return True, ''


def parse_pen(data, item=None):
    if len(data) < 14 or data[:4] != b'\x01\x02\x01\x02':
        return None
    length = struct.unpack_from('<H', data, 4)[0]
    key_end = 6 + length
    item_start = key_end + 8  # uint32 old value + uint32 new value
    if length < 1 or item_start + 31 > len(data):
        return None
    count_position = item_start + 22
    internal_position = item_start + 30
    records_start = item_start + 31
    count = data[count_position]
    visible = count - 1
    if count < 2 or visible > MAX_LINES or data[internal_position] != 0x40:
        return None
    if records_start + visible * 8 > len(data):
        return None
    # Server-specific Pen responses can use the active database's full uint32
    # magic-option IDs, followed by uint32 values, just like Fortune records.
    if item is not None and load_magic_option_codes():
        totals = {}
        valid = True
        for index in range(visible):
            group = data[records_start + index * 8:records_start + (index + 1) * 8]
            code = struct.unpack_from('<I', group, 0)[0]
            value = struct.unpack_from('<I', group, 4)[0]
            option = magic_option_codes.get(code)
            if not option or value <= 0:
                valid = False
                break
            totals[option['name']] = totals.get(option['name'], 0) + value
        if valid and totals:
            classification = item_classification(find_inventory_item(item['slot']))
            available = classification[2] if classification else []
            invalid = [name for name in totals if
                       name not in available and name not in IGNORED_RESPONSE_STATS]
            if not invalid:
                return data[item_start], totals
    totals = {}
    for index in range(visible):
        group = data[records_start + index * 8:records_start + (index + 1) * 8]
        if (group[1] != 2 or group[2] != 0 or group[3] != 0 or group[4] == 0 or
                group[5] != 0 or group[6] != 0 or group[7] != 0):
            return None
        name = PEN_STAT_CODES.get(group[0])
        if not name:
            return None
        totals[name] = totals.get(name, 0) + group[4]
    return data[item_start], totals


def process_response(data):
    global awaiting_response, single_roll
    mode = active_mode
    if not mode or not awaiting_response:
        return
    awaiting_response = False
    item = active_item(mode)
    if not item:
        stop_operation('No active item; operation stopped', COLOR_ERROR)
        return
    reached = False
    if mode == 'fate':
        parsed = parse_fate(data)
        if not parsed or parsed[0] != item['slot']:
            stop_operation('Fate response could not be verified', COLOR_ERROR)
            return
        item['last_count'] = parsed[1]
        reached = parsed[1] >= item.get('target', 1)
        set_result(mode, 'Slot %d: %d blue line(s)' % (item['slot'], parsed[1]), COLOR_SUCCESS)
    elif mode == 'fortune':
        options = parse_fortune(data, item)
        if not options:
            debug_write('Fortune unverified 0xB151 raw (%d bytes): %s%s' % (
                len(data), ' '.join('%02X' % value for value in data[:512]),
                ' ...' if len(data) > 512 else ''))
            stop_operation('Fortune response had no verified stats', COLOR_ERROR)
            return
        valid, reason = normalize_fortune_options(item, options)
        if not valid:
            debug_write('Fortune unsafe layout 0xB151 raw (%d bytes): %s%s' % (
                len(data), ' '.join('%02X' % value for value in data[:512]),
                ' ...' if len(data) > 512 else ''))
            stop_operation(reason, COLOR_ERROR)
            return
        counts = {}
        for option in options:
            counts[option['name']] = counts.get(option['name'], 0) + 1
        if any(target['name'] == 'STR+INT' for target in item.get('targets', [])):
            counts['STR+INT'] = counts.get('STR', 0) + counts.get('INT', 0)
        target_checks = [counts.get(x['name'], 0) >= x['count']
                         for x in item.get('targets', [])]
        if item.get('match', 'all') == 'any':
            reached = any(target_checks)
        else:
            reached = all(target_checks)
        set_result(mode, ', '.join('%s x%d' % pair for pair in sorted(counts.items())), COLOR_SUCCESS)
    else:
        parsed = parse_pen(data, item)
        if not parsed or parsed[0] != item['slot']:
            debug_write('Pen unverified 0xB151 raw (%d bytes): %s%s' % (
                len(data), ' '.join('%02X' % value for value in data[:512]),
                ' ...' if len(data) > 512 else ''))
            stop_operation('Pen response could not be verified', COLOR_ERROR)
            return
        item['totals'] = parsed[1]
        if any(target['name'] == 'STR+INT' for target in item.get('targets', [])):
            item['totals']['STR+INT'] = parsed[1].get('STR', 0) + parsed[1].get('INT', 0)
        reached = all(parsed[1].get(x['name'], 0) >= x['value'] for x in item.get('targets', []))
        set_result(mode, ', '.join('%s=%d' % pair for pair in sorted(parsed[1].items())), COLOR_SUCCESS)
    plugin_log('%s slot %d response processed' % (MODE_LABELS[mode], item['slot']))
    if single_roll:
        single_roll = False
        stop_operation('One-roll %s test completed' % MODE_LABELS[mode], COLOR_SUCCESS)
        return
    if reached:
        item['completed'] = True
        next_index = next_pending_index(mode, states[mode]['index'] + 1)
        refresh_queue(mode)
        if next_index is None:
            stop_operation('All %s targets reached' % MODE_LABELS[mode], COLOR_SUCCESS)
        else:
            states[mode]['index'] = next_index
            refresh_queue(mode)
            schedule_request(NEXT_ITEM_DELAY, mode)
    else:
        refresh_queue(mode)
        schedule_request(MODE_DELAYS[mode], mode)


def handle_silkroad(opcode, data):
    if opcode == OPCODE_REQUEST:
        debug_packet('TX', opcode, data, 'client-hook')
    return True


def handle_joymax(opcode, data):
    if opcode == OPCODE_RESPONSE:
        debug_packet('RX', opcode, data, 'server')
    try:
        if opcode == OPCODE_RESPONSE and active_mode is not None:
            process_response(data)
    except Exception as error:
        plugin_log('Packet processing error for 0x%04X: %s' % (opcode, error))
        if opcode == OPCODE_RESPONSE and active_mode is not None:
            stop_operation('Packet processing failed; operation stopped', COLOR_ERROR)
    return True


def disconnected():
    if active_mode is not None or awaiting_response:
        stop_operation('Disconnected; operation stopped', COLOR_ERROR)
    else:
        invalidate_timer()
        set_status('Disconnected', COLOR_MUTED)


def move_widgets(widgets, visible):
    for widget, x, y in widgets:
        QtBind.move(gui, widget, x if visible else OFFSCREEN_X, y)


def show_view(mode, page='setup'):
    global visible_mode, visible_page
    visible_mode = mode
    visible_page = page
    for current_mode in MODES:
        move_widgets(setup_widgets[current_mode], current_mode == mode and page == 'setup')
        move_widgets(queue_widgets[current_mode], current_mode == mode and page == 'queue')
    QtBind.setText(gui, lbl_view, fixed_width_text(
        '<font color="%s"><b>%s / %s</b></font>' % (
            COLOR_PRIMARY, MODE_LABELS[mode].upper(), page.upper()), 165))
    refresh_queue(mode)


def show_fate(): show_view('fate', 'setup')
def show_fortune(): show_view('fortune', 'setup')
def show_pen(): show_view('pen', 'setup')
def fate_setup(): show_view('fate', 'setup')
def fortune_setup(): show_view('fortune', 'setup')
def pen_setup(): show_view('pen', 'setup')
def fate_queue(): show_view('fate', 'queue')
def fortune_queue(): show_view('fortune', 'queue')
def pen_queue(): show_view('pen', 'queue')


def refresh_all_queues():
    for mode in MODES:
        refresh_queue(mode)


gui = QtBind.init(__name__, pName)
QtBind.createLabel(gui, '<b>%s v%s</b>' % (__silkbot_name__, pVersion), 10, 10)
QtBind.createButton(gui, 'show_fate', 'Fate', 245, 8)
QtBind.createButton(gui, 'show_fortune', 'Fortune', 330, 8)
QtBind.createButton(gui, 'show_pen', 'Pen', 415, 8)
QtBind.createLabel(gui, 'Made By Silkbot', 665, 10)
QtBind.createLineEdit(gui, '', 10, 37, 750, 1)
chk_debug = QtBind.createCheckBox(gui, 'debug_changed', 'Debug to TXT', 190, 47)
QtBind.createButton(gui, 'debug_folder_clicked', 'Debug Folder', 290, 46)
lbl_view = QtBind.createLabel(gui, fixed_width_text('<font color="%s"><b>FATE / SETUP</b></font>' % COLOR_PRIMARY, 165), 10, 48)
lbl_status = QtBind.createLabel(gui, fixed_width_text('<font color="%s"><b>Ready</b></font>' % COLOR_MUTED, 740), 10, 330)

setup_widgets = {mode: [] for mode in MODES}
queue_widgets = {mode: [] for mode in MODES}
inventory_lists = {}
selected_labels = {}
stat_lists = {}
target_lists = {}
target_inputs = {}
match_logic_widgets = {}
queue_lists = {}
result_labels = {}

for _mode_index, _mode in enumerate(MODES):
    _hidden = _mode != 'fate'
    _x = OFFSCREEN_X if _hidden else 10
    _title = QtBind.createLabel(gui, '<font color="%s"><b>%s ITEM SETUP</b></font>' % (COLOR_PRIMARY, MODE_LABELS[_mode].upper()), _x, 81)
    _refresh = QtBind.createButton(gui, _mode + '_refresh_inventory', '↻ Refresh', _x, 104)
    _inspect = QtBind.createButton(gui, _mode + '_inspect', 'Select Item', OFFSCREEN_X if _hidden else 95, 104)
    _test = QtBind.createButton(gui, _mode + '_test', 'Test One Roll', OFFSCREEN_X if _hidden else 205, 104)
    _queue_page = QtBind.createButton(gui, _mode + '_queue', 'Queue & Start →', OFFSCREEN_X if _hidden else 630, 46)
    _list = QtBind.createList(gui, _x, 135, 370, 150)
    _selected = QtBind.createLabel(gui, fixed_width_text('<font color="%s">No item selected</font>' % COLOR_MUTED, 370), _x, 293)
    inventory_lists[_mode] = _list
    selected_labels[_mode] = _selected
    setup_widgets[_mode].extend([
        (_title, 10, 81), (_refresh, 10, 104), (_inspect, 95, 104), (_test, 205, 104),
        (_queue_page, 630, 46), (_list, 10, 135), (_selected, 10, 293)
    ])
    if _mode == 'fate':
        _target_label = QtBind.createLabel(gui, '<font color="%s"><b>TARGET BLUE LINES</b></font>' % COLOR_PRIMARY, 400 if not _hidden else OFFSCREEN_X, 81)
        _input = QtBind.createLineEdit(gui, '6', 400 if not _hidden else OFFSCREEN_X, 105, 48, 22)
        _add = QtBind.createButton(gui, 'fate_queue_item', 'Add Item to Queue', 460 if not _hidden else OFFSCREEN_X, 104)
        target_inputs[_mode] = _input
        setup_widgets[_mode].extend([(_target_label, 400, 81), (_input, 400, 105), (_add, 460, 104)])
    else:
        _stats_label = QtBind.createLabel(gui, '<font color="%s"><b>AVAILABLE STATS</b></font>' % COLOR_PRIMARY, OFFSCREEN_X, 70)
        _targets_label = QtBind.createLabel(gui, '<font color="%s"><b>ITEM TARGETS</b></font>' % COLOR_PRIMARY, OFFSCREEN_X, 70)
        _stats = QtBind.createList(gui, OFFSCREEN_X, 104, 170, 130)
        _targets = QtBind.createList(gui, OFFSCREEN_X, 104, 180, 130)
        _input = QtBind.createLineEdit(gui, '1' if _mode == 'fortune' else '10', OFFSCREEN_X, 243, 64, 22)
        _add_target = QtBind.createButton(gui, _mode + '_add_target', 'Add / Update', OFFSCREEN_X, 218)
        _remove_target = QtBind.createButton(gui, _mode + '_remove_target', 'Remove Target', OFFSCREEN_X, 248)
        if _mode == 'fortune':
            _match_logic = QtBind.createCombobox(gui, OFFSCREEN_X, 275, 170, 22)
            QtBind.append(gui, _match_logic, 'All targets (AND)')
            QtBind.append(gui, _match_logic, 'Any target (OR)')
            match_logic_widgets[_mode] = _match_logic
            _add_queue = QtBind.createButton(gui, _mode + '_queue_item', 'Add Item to Queue', OFFSCREEN_X, 248)
        else:
            _match_logic = None
            _add_queue = QtBind.createButton(gui, _mode + '_queue_item', 'Add Item to Queue', OFFSCREEN_X, 248)
        stat_lists[_mode] = _stats
        target_lists[_mode] = _targets
        target_inputs[_mode] = _input
        setup_widgets[_mode].extend([
            (_stats_label, 400, 81), (_targets_label, 580, 81), (_stats, 400, 104),
            (_targets, 580, 104), (_input, 400, 243), (_add_target, 475, 242),
            (_remove_target, 580, 242),
            (_add_queue, 580, 275)
        ])
        if _match_logic is not None:
            setup_widgets[_mode].append((_match_logic, 400, 275))

for _mode in MODES:
    _back = QtBind.createButton(gui, _mode + '_setup', '← Item Setup', OFFSCREEN_X, 42)
    _header = QtBind.createLabel(gui, '<font color="%s"><b>%s AUTOMATION QUEUE</b></font>' % (COLOR_PRIMARY, MODE_LABELS[_mode].upper()), OFFSCREEN_X, 70)
    _queue = QtBind.createList(gui, OFFSCREEN_X, 104, 640, 150)
    _remove = QtBind.createButton(gui, _mode + '_remove_queue', 'Remove Item', OFFSCREEN_X, 94)
    _clear = QtBind.createButton(gui, _mode + '_clear_queue', 'Clear Queue', OFFSCREEN_X, 126)
    _start = QtBind.createButton(gui, _mode + '_start', '▶ START', OFFSCREEN_X, 224)
    _stop = QtBind.createButton(gui, 'stop_clicked', '■ STOP', OFFSCREEN_X, 224)
    _result = QtBind.createLabel(gui, fixed_width_text('<font color="%s">No verified result yet</font>' % COLOR_MUTED, 740), OFFSCREEN_X, 297)
    queue_lists[_mode] = _queue
    result_labels[_mode] = _result
    queue_widgets[_mode].extend([
        (_back, 630, 46), (_header, 10, 81), (_queue, 10, 104), (_remove, 660, 104),
        (_clear, 660, 134), (_start, 10, 264), (_stop, 95, 264), (_result, 10, 297)
    ])

log('[%s] Loaded - ⚜ Made By Silkbot' % pName)

# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 ntH_qVjG0-NQKkc4k15pfcqzFKLx7q5l6U7_Za-mWGwrmcw-yRNJffWeq3g71ciWyog61TaQgzMczqoLc39rbw
