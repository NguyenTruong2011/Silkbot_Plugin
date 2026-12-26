# Name: TrAutoPetClock
# Description: Monitors Pick Pets and safely renews expired or expiring pets with available clocks.
# Author: Silkbot
# Version: 1.2
#
# Silkbot edition of the phBot plugin 'FAutoPetClock' (FAutoPetClock.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the settings save themselves 1 s after the last change, one file per character (no Save button).
# 1.2 (S69, 2026-12-26): the page in Vietnamese and laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrAutoPetClock'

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
    'AUTOMATION SETTINGS': 'CÀI ĐẶT',
    'Enable automatic monitoring': 'Tự theo dõi pet',
    'Revive expired Pick Pets': 'Hồi sinh pet hết hạn',
    'Prioritize expired Pets first': 'Ưu tiên pet hết hạn trước',
    'Extend pets near expiration': 'Gia hạn pet sắp hết hạn',
    'Verify dead Pets by summon test': 'Gọi thử để biết pet chết',
    'Near-expiry threshold': 'Sắp hết hạn khi còn',
    'hours': 'giờ',
    'Inventory scan every': 'Xem túi mỗi',
    'sec': 'giây',
    'Clock priority': 'Dùng đồng hồ',
    'Shortest duration first': 'Loại ngắn ngày trước',
    'Longest duration first': 'Loại dài ngày trước',
    'Inventory slot order': 'Theo thứ tự ô túi',
    'Test Pets Now': 'Thử pet ngay',
    'Pause': 'Tạm dừng',
    'Resume': 'Chạy tiếp',
    'Custom Pets': 'Pet tự thêm',
    'LIVE STATUS': 'TRẠNG THÁI',
    'Status': 'Trạng thái',
    'WAITING FOR CHARACTER': 'CHỜ NHÂN VẬT VÀO GAME',
    'Pick Pets': 'Pet nhặt đồ',
    '{} detected': '{} con',
    'Expired': 'Hết hạn',
    '{} waiting': '{} con đang chờ',
    'Clocks': 'Đồng hồ',
    '{} available': 'còn {}',
    'Current': 'Đang làm',
    'No active operation': 'Không có việc gì',
    'Last scan': 'Xem túi lúc',
    'Not scanned yet': 'Chưa xem',
    'PICK PET INVENTORY': 'PET NHẶT ĐỒ TRONG TÚI',
    'RECENT ACTIVITY': 'NHẬT KÝ',
    'CUSTOM PICK PETS': 'PET TỰ THÊM',
    'Back': 'Quay lại',
    'Enable custom Pick Pets': 'Dùng thêm các pet ở danh sách này',
    'Use an exact servername (safest), or * for a verified family.': 'Ghi đúng mã vật phẩm của pet (an toàn nhất), hoặc dùng * cho cả một nhóm pet.',
    'Example: {} or {}': 'Ví dụ: {} hoặc {}',
    'Add Pattern': 'Thêm',
    'Remove Selected': 'Bỏ dòng đã chọn',
    'Custom pet support is disabled.': 'Đang tắt pet tự thêm.',
    'No custom patterns configured.': 'Chưa thêm pet nào.',
    '{} custom pattern(s) enabled.': 'Đang dùng {} mã pet tự thêm.',
    'Use ITEM_...SCROLL with optional * wildcard; no spaces or ?.': 'Ghi dạng ITEM_...SCROLL, có thể dùng *, không có dấu cách và dấu ?.',
    'This pattern is already configured.': 'Mã này đã có trong danh sách.',
    'Pattern added. Save Settings to keep it.': 'Đã thêm.',
    'Select a configured pattern to remove.': 'Hãy chọn một dòng để bỏ.',
    'Removed {}. Save Settings to keep the change.': 'Đã bỏ {}.',
    'Character settings loaded.': 'Đã nạp cài đặt của nhân vật.',
    'Settings could not be loaded; defaults restored: {}': 'Không đọc được cài đặt, dùng mặc định: {}',
    'Active Pick Pet inspection error: {}': 'Lỗi khi xem pet đang gọi: {}',
    'PAUSED AFTER TEST FAILURE': 'TẠM DỪNG VÌ THỬ PET LỖI',
    'Automatic processing paused for safety.': 'Đã tạm dừng cho an toàn.',
    'PET TEST COMPLETE': 'ĐÃ THỬ PET XONG',
    'Alive {} | Expired {}': 'Còn sống {} | Hết hạn {}',
    'Pet test result: {} alive, {} expired. No Clock was used.': 'Kết quả thử: {} con còn sống, {} con hết hạn. Chưa dùng đồng hồ nào.',
    'Summon verification cycle completed.': 'Đã gọi thử xong.',
    'Could not restore the Pick Pet that was active before testing.': 'Không gọi lại được pet đang dùng trước khi thử.',
    'RESTORING ORIGINAL PET': 'ĐANG GỌI LẠI PET CŨ',
    'Restoring the previously active Pick Pet from slot {}.': 'Đang gọi lại pet cũ ở ô {}.',
    'Skipped {}: summon request could not be built.': 'Bỏ qua {}: không tạo được lệnh gọi.',
    'TESTING PET': 'ĐANG THỬ PET',
    '{} (attempt {}/{})': '{} (lần {}/{})',
    'Summon-testing {} from slot {} (attempt {}/{}).': 'Gọi thử {} ở ô {} (lần {}/{}).',
    'Summon test stopped: multiple active Pick Pets detected.': 'Dừng thử: đang có nhiều pet nhặt đồ được gọi.',
    'Summon test stopped: active Pick Pet cannot be restored safely.': 'Dừng thử: không chắc gọi lại được pet đang dùng.',
    'CLOSING ACTIVE PET': 'ĐANG CẤT PET',
    'Active Pick Pet': 'Pet đang gọi',
    'Closing the active Pick Pet before summon verification.': 'Cất pet đang gọi trước khi thử.',
    'Server reported an expired summon; retrying {} immediately (attempt {}/{}).': 'Server báo pet hết hạn, thử lại {} ngay (lần {}/{}).',
    'Retrying summon test for {} (attempt {}/{}).': 'Gọi thử lại {} (lần {}/{}).',
    'Pet summon retry could not be sent.': 'Không gửi được lệnh gọi lại pet.',
    '{} marked expired after {} failed summon attempts.': '{}: gọi {} lần không được, coi là hết hạn.',
    'Clock verification failed; no additional Clock will be used.': 'Không xác nhận được đồng hồ, không dùng thêm cái nào.',
    'Active Pick Pet could not be closed.': 'Không cất được pet đang gọi.',
    '{} is alive; summon test succeeded.': '{} còn sống, gọi được.',
    'Tested Pick Pet could not be closed.': 'Không cất được pet vừa thử.',
    'Original Pick Pet restored successfully.': 'Đã gọi lại pet cũ.',
    'Original Pick Pet could not be restored.': 'Không gọi lại được pet cũ.',
    'UNKNOWN': 'CHƯA BIẾT',
    'EXPIRED': 'HẾT HẠN',
    'ALIVE': 'CÒN SỐNG',
    'UNTESTED': 'CHƯA THỬ',
    'SUMMONED': 'ĐANG GỌI',
    'ACTIVE': 'CÒN HẠN',
    'No Pick Pet scrolls detected.': 'Không thấy pet nhặt đồ nào trong túi.',
    'Slot {} | {} | {} | {}': 'Ô {} | {} | {} | {}',
    'Item slot is outside the one-byte packet range.': 'Ô túi nằm ngoài mức cho phép.',
    'Clock packet could not be built: {}': 'Không tạo được lệnh dùng đồng hồ: {}',
    'static Clock item data is unavailable': 'chưa có dữ liệu của đồng hồ',
    'unsupported locale for targeted Clock use: {}': 'server này chưa hỗ trợ dùng đồng hồ: {}',
    'WAITING FOR SERVER': 'CHỜ SERVER TRẢ LỜI',
    '{} (slot {})': '{} (ô {})',
    'Requested {} for {} (slots {} -> {}).': 'Dùng {} cho {} (ô {} -> {}).',
    'MONITORING': 'ĐANG THEO DÕI',
    'PAUSED AFTER FAILURE': 'TẠM DỪNG VÌ LỖI',
    'RETRY DELAY': 'CHỜ THỬ LẠI',
    'Duration confirmed for {}: {}.': '{} đã được gia hạn: {}.',
    'Server accepted the Clock, but duration update was not confirmed.': 'Server đã nhận đồng hồ nhưng chưa thấy hạn mới của pet.',
    'SCAN COMPLETE': 'ĐÃ XEM TÚI',
    'NO CLOCKS AVAILABLE': 'HẾT ĐỒNG HỒ',
    '{} pet(s) waiting': '{} con đang chờ',
    'MONITORING ENABLED': 'ĐÃ BẬT THEO DÕI',
    'MONITORING DISABLED': 'ĐANG TẮT THEO DÕI',
    'Manual inventory scan completed.': 'Đã xem túi xong.',
    'SCAN FAILED': 'LỖI XEM TÚI',
    'Manual scan error: {}': 'Lỗi khi xem túi: {}',
    'AN OPERATION IS ALREADY ACTIVE': 'ĐANG CÓ VIỆC KHÁC CHẠY',
    'JOIN THE GAME BEFORE TESTING': 'HÃY VÀO GAME TRƯỚC',
    'NO PICK PETS FOUND': 'KHÔNG THẤY PET NHẶT ĐỒ',
    'PET TEST COULD NOT START': 'KHÔNG THỬ PET ĐƯỢC',
    'Check active Pick Pet detection': 'Xem lại pet đang gọi',
    'Manual pet test could not start because the active Pick Pet cannot be restored safely.': 'Không thử pet được vì không chắc gọi lại được pet đang dùng.',
    'Manual pet test started. Clock use is disabled for this test.': 'Bắt đầu thử pet. Lần thử này không dùng đồng hồ.',
    'PET TEST FAILED': 'THỬ PET LỖI',
    'Manual pet test error: {}': 'Lỗi khi thử pet: {}',
    'PAUSED': 'TẠM DỪNG',
    'Automatic processing paused for this session.': 'Đã tạm dừng.',
    'Automatic processing resumed.': 'Đã chạy tiếp.',
    'WAITING FOR CONNECTION': 'CHỜ KẾT NỐI',
    'Server accepted the Clock for {}; summon verification queued.': 'Server đã nhận đồng hồ cho {}, sẽ gọi thử lại.',
    'VERIFYING PET DURATION': 'ĐANG XEM HẠN CỦA PET',
    'Server accepted the Clock; verifying duration update.': 'Server đã nhận đồng hồ, đang xem hạn mới.',
    'Server rejected the Clock (status {}).': 'Server từ chối đồng hồ (mã {}).',
    'Timed out waiting for the server response.': 'Chờ server trả lời quá lâu.',
    'MONITORING ERROR': 'LỖI KHI THEO DÕI',
    'Event loop error: {}': 'Lỗi: {}',
    'Join the game to inspect Pick Pets.': 'Vào game để xem pet nhặt đồ.',
    'Automatic monitoring is disabled by default.': 'Mặc định chưa bật tự theo dõi.',
}
QtBind = SilkbotPage(QtBind, _VI)
log = QtBind.logger(log)


import json
import os
import re
import struct
import time
import webbrowser


pName = 'FAutoPetClock'
pVersion = '1.2'
DISCORD_URL = ''

COLOR_PRIMARY = '#5b57e0'
# Balanced blue-violet chosen instead of near-black so text remains visible on
# both phBot's Light and Dark themes.
COLOR_TEXT = '#6976c9'
COLOR_MUTED = '#9aa0ac'
COLOR_SUCCESS = '#1f9d63'
COLOR_WARNING = '#c98a1a'
COLOR_ERROR = '#d93a4d'

DEFAULT_SETTINGS = {
    'automatic_monitoring': False,
    'revive_expired_pets': True,
    'prioritize_expired_pets': True,
    'extend_near_expiry': False,
    'detect_expired_by_summon': True,
    'enable_custom_pets': False,
    'custom_pet_patterns': [],
    'near_expiry_hours': 6,
    'scan_interval_seconds': 10,
    'clock_priority': 'Shortest duration first'
}

# Enable temporarily when diagnosing Clock packets; disabled for normal use.
DEBUG_PACKET_LOGGING = False
REPEATED_LOG_INTERVAL_SECONDS = 60.0
last_diagnostic_logs = {}

RESPONSE_TIMEOUT_SECONDS = 10.0
VERIFY_TIMEOUT_SECONDS = 12.0
FAILED_TARGET_COOLDOWN_SECONDS = 60.0
MIN_SCAN_INTERVAL_SECONDS = 2
MAX_SCAN_INTERVAL_SECONDS = 300
MIN_THRESHOLD_HOURS = 1
MAX_THRESHOLD_HOURS = 23
MAX_ACTIVITY_LINES = 60
OFFSCREEN_X = -3000
SUMMON_TEST_TIMEOUT_SECONDS = 9.0
UNSUMMON_TIMEOUT_SECONDS = 9.0
MAX_SUMMON_TEST_ATTEMPTS = 2
# Pick Pet summon item-use TID observed on locale 22:
# client 0x704C = [inventory slot] CD 10.
DEFAULT_PICK_PET_SUMMON_TAIL = b'\xCD\x10'
# Manually verified locale 22 Clock item-use TID: ED 66 on the wire.
LOCALE22_CLOCK_USE_TID = 0x66ED
EXPIRED_SUMMON_RESPONSE = b'\x02\xA4\x18'

settings = dict(DEFAULT_SETTINGS)
settings_loading = False
paused = False
last_scan_time = 0.0
pending_operation = None
failed_targets = {}
last_snapshot = {'pets': [], 'clocks': []}
activity_lines = []
custom_pet_patterns = []
summon_test = None
summon_test_states = {}
clock_verification_targets = set()


def fixed_width_text(content, width):
    return (
        '<table width="{0}" cellspacing="0" cellpadding="0">'
        '<tr><td>{1}</td></tr></table>'
    ).format(width, content)


def html_escape(value):
    return (str(value).replace('&', '&amp;').replace('<', '&lt;')
            .replace('>', '&gt;').replace('"', '&quot;'))


def packet_hex(data):
    return ' '.join('%02X' % value for value in bytes(data or b''))


gui = QtBind.init(__name__, pName)

QtBind.createLabel(gui, '<b>%s v%s</b>' % (__silkbot_name__, pVersion), 10, 10)
QtBind.createLabel(gui, 'Made By Silkbot', 665, 10)
QtBind.createLineEdit(gui, '', 10, 37, 750, 1)

QtBind.createLabel(gui, '<b>AUTOMATION SETTINGS</b>', 10, 48)
chk_monitor = QtBind.createCheckBox(gui, 'monitor_changed', 'Enable automatic monitoring', 10, 72)
chk_revive = QtBind.createCheckBox(gui, 'setting_changed', 'Revive expired Pick Pets', 10, 96)
chk_expired_first = QtBind.createCheckBox(gui, 'setting_changed', 'Prioritize expired Pets first', 200, 96)
chk_extend = QtBind.createCheckBox(gui, 'setting_changed', 'Extend pets near expiration', 10, 120)
chk_summon_test = QtBind.createCheckBox(gui, 'setting_changed', 'Verify dead Pets by summon test', 200, 120)

QtBind.createLabel(gui, 'Near-expiry threshold', 10, 150)
txt_threshold = QtBind.createLineEdit(gui, '6', 140, 148, 48, 22)
QtBind.createLabel(gui, 'hours', 194, 150)

QtBind.createLabel(gui, 'Inventory scan every', 10, 177)
txt_scan_interval = QtBind.createLineEdit(gui, '10', 140, 175, 48, 22)
QtBind.createLabel(gui, 'sec', 194, 177)

QtBind.createLabel(gui, 'Clock priority', 10, 205)
cmb_priority = QtBind.createCombobox(gui, 140, 202, 210, 22)
QtBind.append(gui, cmb_priority, 'Shortest duration first')
QtBind.append(gui, cmb_priority, 'Longest duration first')
QtBind.append(gui, cmb_priority, 'Inventory slot order')

btn_scan = QtBind.createButton(gui, 'test_pets_clicked', 'Test Pets Now', 10, 234)
btn_pause = QtBind.createButton(gui, 'pause_clicked', 'Pause', 115, 234)
btn_custom_pets = QtBind.createButton(gui, 'show_custom_pets_clicked', 'Custom Pets', 205, 234)

QtBind.createLineEdit(gui, '', 400, 48, 1, 210)
QtBind.createLabel(gui, '<b>LIVE STATUS</b>', 420, 48)
QtBind.createLabel(gui, 'Status', 420, 74)
lbl_status = QtBind.createLabel(gui, fixed_width_text('<b>WAITING FOR CHARACTER</b>', 245), 515, 74)
QtBind.createLabel(gui, 'Pick Pets', 420, 102)
lbl_pet_count = QtBind.createLabel(gui, fixed_width_text('0 detected', 245), 515, 102)
QtBind.createLabel(gui, 'Expired', 420, 130)
lbl_expired_count = QtBind.createLabel(gui, fixed_width_text('0 waiting', 245), 515, 130)
QtBind.createLabel(gui, 'Clocks', 420, 158)
lbl_clock_count = QtBind.createLabel(gui, fixed_width_text('0 available', 245), 515, 158)
QtBind.createLabel(gui, 'Current', 420, 186)
lbl_current = QtBind.createLabel(gui, fixed_width_text('No active operation', 245), 515, 186)
QtBind.createLabel(gui, 'Last scan', 420, 214)
lbl_last_scan = QtBind.createLabel(gui, fixed_width_text('Not scanned yet', 245), 515, 214)

QtBind.createLineEdit(gui, '', 10, 267, 750, 1)
QtBind.createLabel(gui, '<b>PICK PET INVENTORY</b>', 10, 273)
QtBind.createLabel(gui, '<b>RECENT ACTIVITY</b>', 390, 273)
lst_pets = QtBind.createList(gui, 10, 297, 370, 130)
lst_activity = QtBind.createList(gui, 390, 297, 370, 130)

# Custom-pet configuration is a separate overlay page so the primary monitoring
# screen stays readable in phBot's fixed-width plugin area.
custom_title = QtBind.createLabel(gui, '<b>CUSTOM PICK PETS</b>', OFFSCREEN_X, 10)
custom_back = QtBind.createButton(gui, 'hide_custom_pets_clicked', 'Back', OFFSCREEN_X, 8)
chk_custom_pets = QtBind.createCheckBox(gui, 'setting_changed', 'Enable custom Pick Pets', OFFSCREEN_X, 45)
custom_help = QtBind.createLabel(
    gui, 'Use an exact servername (safest), or * for a verified family.', OFFSCREEN_X, 76)
custom_example = QtBind.createLabel(
    gui, 'Example: ITEM_HELL_GRAB_BATMAN_SCROLL or ITEM_HELL_GRAB_*_SCROLL', OFFSCREEN_X, 100)
txt_custom_pattern = QtBind.createLineEdit(gui, '', OFFSCREEN_X, 131, 430, 22)
btn_add_custom = QtBind.createButton(gui, 'add_custom_pattern_clicked', 'Add Pattern', OFFSCREEN_X, 130)
btn_remove_custom = QtBind.createButton(gui, 'remove_custom_pattern_clicked', 'Remove Selected', OFFSCREEN_X, 130)
lst_custom_patterns = QtBind.createList(gui, OFFSCREEN_X, 163, 750, 180)
custom_status = QtBind.createLabel(
    gui, fixed_width_text('Custom pet support is disabled.', 740), OFFSCREEN_X, 355)

CUSTOM_PANEL_LAYOUT = (
    (custom_title, 10, 10),
    (custom_back, 685, 8),
    (chk_custom_pets, 10, 45),
    (custom_help, 10, 76),
    (custom_example, 10, 100),
    (txt_custom_pattern, 10, 131),
    (btn_add_custom, 450, 130),
    (btn_remove_custom, 545, 130),
    (lst_custom_patterns, 10, 163),
    (custom_status, 10, 355)
)


def plugin_log(message):
    log('[%s] %s' % (pName, message))


def diagnostic_log(key, message, activity=False):
    now = time.monotonic()
    previous = last_diagnostic_logs.get(key)
    if previous is not None and now - previous < REPEATED_LOG_INTERVAL_SECONDS:
        return
    last_diagnostic_logs[key] = now
    if activity:
        add_activity(message)
    else:
        plugin_log(message)


def debug_packet(message):
    if DEBUG_PACKET_LOGGING:
        add_activity(message)


def set_status(message, color=COLOR_MUTED):
    QtBind.setText(
        gui, lbl_status,
        fixed_width_text(
            '<font color="%s"><b>%s</b></font>' %
            (color, html_escape(message)), 245))


def set_current(message, color=COLOR_TEXT):
    QtBind.setText(
        gui, lbl_current,
        fixed_width_text('<font color="%s">%s</font>' %
                         (color, html_escape(message)), 245))


def set_custom_status(message, color=COLOR_MUTED):
    QtBind.setText(
        gui, custom_status,
        fixed_width_text('<font color="%s">%s</font>' %
                         (color, html_escape(message)), 740))


def refresh_custom_pattern_list():
    QtBind.clear(gui, lst_custom_patterns)
    if not custom_pet_patterns:
        QtBind.append(gui, lst_custom_patterns, 'No custom patterns configured.')
    else:
        for pattern in custom_pet_patterns:
            QtBind.append(gui, lst_custom_patterns, pattern)
    if settings.get('enable_custom_pets', False):
        set_custom_status('%d custom pattern(s) enabled.' %
                          len(custom_pet_patterns), COLOR_SUCCESS)
    else:
        set_custom_status('Custom pet support is disabled.', COLOR_MUTED)


def add_activity(message):
    timestamp = time.strftime('%H:%M:%S')
    line = '[%s] %s' % (timestamp, message)
    activity_lines.append(line)
    if len(activity_lines) > MAX_ACTIVITY_LINES:
        del activity_lines[:-MAX_ACTIVITY_LINES]
    QtBind.clear(gui, lst_activity)
    for entry in activity_lines:
        QtBind.append(gui, lst_activity, entry)
    plugin_log(message)


def clamp_int(value, default, minimum, maximum):
    try:
        value = int(str(value).strip())
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(maximum, value))


def get_character_key():
    try:
        character = get_character_data() or {}
    except Exception:
        return None
    server = str(character.get('server') or '').strip()
    name = str(character.get('name') or '').strip()
    if not server or not name:
        return None
    return server, name


def read_gui_settings():
    known = autosave.saved or DEFAULT_SETTINGS  # a number that is empty or half typed keeps the saved one
    selected_priority = str(QtBind.text(gui, cmb_priority) or '').strip()
    priorities = (
        'Shortest duration first',
        'Longest duration first',
        'Inventory slot order'
    )
    if selected_priority not in priorities:
        selected_priority = DEFAULT_SETTINGS['clock_priority']
    return {
        'automatic_monitoring': bool(QtBind.isChecked(gui, chk_monitor)),
        'revive_expired_pets': bool(QtBind.isChecked(gui, chk_revive)),
        'prioritize_expired_pets': bool(
            QtBind.isChecked(gui, chk_expired_first)),
        'extend_near_expiry': bool(QtBind.isChecked(gui, chk_extend)),
        'detect_expired_by_summon': bool(
            QtBind.isChecked(gui, chk_summon_test)),
        'enable_custom_pets': bool(QtBind.isChecked(gui, chk_custom_pets)),
        'custom_pet_patterns': list(custom_pet_patterns),
        'near_expiry_hours': clamp_int(
            QtBind.text(gui, txt_threshold),
            known.get('near_expiry_hours', DEFAULT_SETTINGS['near_expiry_hours']),
            MIN_THRESHOLD_HOURS, MAX_THRESHOLD_HOURS),
        'scan_interval_seconds': clamp_int(
            QtBind.text(gui, txt_scan_interval),
            known.get('scan_interval_seconds', DEFAULT_SETTINGS['scan_interval_seconds']),
            MIN_SCAN_INTERVAL_SECONDS, MAX_SCAN_INTERVAL_SECONDS),
        'clock_priority': selected_priority
    }


def apply_settings_to_gui():
    global settings_loading
    settings_loading = True
    try:
        QtBind.setChecked(gui, chk_monitor, settings['automatic_monitoring'])
        QtBind.setChecked(gui, chk_revive, settings['revive_expired_pets'])
        QtBind.setChecked(
            gui, chk_expired_first, settings['prioritize_expired_pets'])
        QtBind.setChecked(gui, chk_extend, settings['extend_near_expiry'])
        QtBind.setChecked(
            gui, chk_summon_test, settings['detect_expired_by_summon'])
        QtBind.setChecked(gui, chk_custom_pets, settings['enable_custom_pets'])
        QtBind.setText(gui, txt_threshold, str(settings['near_expiry_hours']))
        QtBind.setText(gui, txt_scan_interval,
                       str(settings['scan_interval_seconds']))
        QtBind.setText(gui, cmb_priority, settings['clock_priority'])
    finally:
        settings_loading = False


def apply_page():
    # the page has not changed for a second: the plugin works with what it shows
    global settings
    settings = read_gui_settings()


def show_settings(loaded):
    global settings, paused, custom_pet_patterns
    global summon_test, last_scan_time
    last_scan_time = 0.0
    failed_targets.clear()
    clock_verification_targets.clear()
    settings = dict(DEFAULT_SETTINGS)
    try:
        for key in DEFAULT_SETTINGS:
            if key in loaded:
                settings[key] = loaded[key]
        settings['automatic_monitoring'] = bool(settings['automatic_monitoring'])
        settings['revive_expired_pets'] = bool(settings['revive_expired_pets'])
        settings['prioritize_expired_pets'] = bool(
            settings['prioritize_expired_pets'])
        settings['extend_near_expiry'] = bool(settings['extend_near_expiry'])
        settings['detect_expired_by_summon'] = bool(
            settings['detect_expired_by_summon'])
        settings['enable_custom_pets'] = bool(settings['enable_custom_pets'])
        loaded_patterns = settings.get('custom_pet_patterns') or []
        if not isinstance(loaded_patterns, list):
            loaded_patterns = []
        custom_pet_patterns = []
        for value in loaded_patterns:
            pattern = normalize_custom_pattern(value)
            if pattern and pattern not in custom_pet_patterns:
                custom_pet_patterns.append(pattern)
        settings['custom_pet_patterns'] = list(custom_pet_patterns)
        settings['near_expiry_hours'] = clamp_int(
            settings['near_expiry_hours'], DEFAULT_SETTINGS['near_expiry_hours'],
            MIN_THRESHOLD_HOURS, MAX_THRESHOLD_HOURS)
        settings['scan_interval_seconds'] = clamp_int(
            settings['scan_interval_seconds'],
            DEFAULT_SETTINGS['scan_interval_seconds'],
            MIN_SCAN_INTERVAL_SECONDS, MAX_SCAN_INTERVAL_SECONDS)
        if settings['clock_priority'] not in (
                'Shortest duration first', 'Longest duration first',
                'Inventory slot order'):
            settings['clock_priority'] = DEFAULT_SETTINGS['clock_priority']
        summon_test = None
        summon_test_states.clear()
        paused = False
        QtBind.setText(gui, btn_pause, 'Pause')
        apply_settings_to_gui()
        refresh_custom_pattern_list()
        add_activity('Character settings loaded.')
    except (OSError, IOError, ValueError, TypeError) as error:
        settings = dict(DEFAULT_SETTINGS)
        custom_pet_patterns = []
        summon_test = None
        summon_test_states.clear()
        apply_settings_to_gui()
        refresh_custom_pattern_list()
        add_activity('Settings could not be loaded; defaults restored: %s' % error)


def normalize_custom_pattern(value):
    pattern = str(value or '').strip().upper()
    if not pattern or len(pattern) > 160:
        return ''
    if not pattern.startswith('ITEM_') or 'SCROLL' not in pattern:
        return ''
    if not re.match(r'^[A-Z0-9_*]+$', pattern):
        return ''
    return pattern


def custom_pattern_matches(servername, pattern):
    expression = '^%s$' % re.escape(pattern).replace(r'\*', '.*')
    return re.match(expression, servername, re.IGNORECASE) is not None


def is_configured_custom_pet_servername(servername):
    if not settings.get('enable_custom_pets', False):
        return False
    candidates = [str(servername or '').upper()]
    if candidates[0] and not candidates[0].endswith('_SCROLL'):
        candidates.append(candidates[0] + '_SCROLL')
    return any(custom_pattern_matches(candidate, pattern)
               for candidate in candidates
               for pattern in custom_pet_patterns)


def is_pick_pet_scroll(item):
    servername = str(item.get('servername') or '').upper()
    standard_pet = ('COS_P_' in servername and 'SCROLL' in servername
                    and 'COS_P_EXTENSION' not in servername)
    if standard_pet:
        return True
    if not settings.get('enable_custom_pets', False):
        return False
    return is_configured_custom_pet_servername(servername)


def is_reincarnation_clock(item):
    servername = str(item.get('servername') or '').upper()
    return servername.startswith('ITEM_COS_P_EXTENSION')


def pick_pet_server_key(servername):
    """Normalize active-pet and summon-scroll server names for comparison."""
    servername = str(servername or '').upper()
    if not servername or 'COS_P_EXTENSION' in servername:
        return ''
    marker = 'COS_P_'
    marker_index = servername.find(marker)
    if marker_index >= 0:
        key = servername[marker_index + len(marker):]
    else:
        key = servername
        if key.startswith('ITEM_'):
            key = key[5:]
    scroll_index = key.find('_SCROLL')
    if scroll_index >= 0:
        key = key[:scroll_index]
    return key.strip('_')


def pet_keys_match(left, right):
    if not left or not right:
        return False
    return (left == right or left.startswith(right + '_')
            or right.startswith(left + '_')
            or left.endswith('_' + right)
            or right.endswith('_' + left))


def expiration_value(item):
    try:
        return int(item.get('expiration'))
    except (TypeError, ValueError, AttributeError):
        return None


def clock_duration_days(item):
    servername = str(item.get('servername') or '').upper()
    match = re.search(r'_(\d+)D(?:$|_)', servername)
    if match:
        try:
            return int(match.group(1))
        except (TypeError, ValueError):
            pass
    return 9999


def target_key(item):
    return '%s|%s|%s' % (
        item.get('slot'), item.get('model'), item.get('servername'))


def summon_tail_for(item):
    if not item or not is_pick_pet_scroll(item):
        return None
    return DEFAULT_PICK_PET_SUMMON_TAIL


def active_pick_pets():
    result = []
    try:
        for pet_id, pet in (get_pets() or {}).items():
            if not pet:
                continue
            servername = str(pet.get('servername') or '').upper()
            if (pet.get('type') == 'pick' or 'COS_P_' in servername
                    or is_configured_custom_pet_servername(servername)):
                entry = dict(pet)
                entry['id'] = int(pet_id)
                result.append(entry)
    except Exception as error:
        diagnostic_log('active-pet-error', 'Active Pick Pet inspection error: %s' % error)
    return result


def active_pet_matches_item(pet, item):
    return pet_keys_match(
        pick_pet_server_key(pet.get('servername')),
        pick_pet_server_key(item.get('servername')))


def inject_pet_summon(item):
    slot = int(item['slot'])
    tail = summon_tail_for(item)
    if slot < 0 or slot > 255 or not tail:
        return False
    inject_joymax(0x704C, struct.pack('<B', slot) + tail, True)
    return True


def inject_pet_unsummon(pet):
    inject_joymax(0x7116, struct.pack('<I', int(pet['id'])), False)


def find_matching_inventory_pet(reference, pets=None):
    if pets is None:
        pets, unused_clocks = scan_inventory()
    exact = [item for item in pets
             if item.get('model') == reference.get('model')
             and item.get('servername') == reference.get('servername')]
    for item in exact:
        if item.get('slot') == reference.get('slot'):
            return item
    return exact[0] if exact else None


def finish_summon_test(message, failed=False):
    global summon_test, last_scan_time, paused
    manual_only = bool(summon_test and summon_test.get('manual_only'))
    add_activity(message)
    summon_test = None
    last_scan_time = 0.0
    set_current('No active operation')
    if failed:
        paused = True
        QtBind.setText(gui, btn_pause, 'Resume')
        set_status('PAUSED AFTER TEST FAILURE', COLOR_ERROR)
        add_activity('Automatic processing paused for safety.')
    elif manual_only:
        paused = True
        QtBind.setText(gui, btn_pause, 'Resume')
        pets, clocks = scan_inventory()
        refresh_snapshot_gui(pets, clocks)
        alive = sum(1 for item in pets
                    if summon_test_states.get(target_key(item)) == 'alive')
        dead = sum(1 for item in pets
                   if summon_test_states.get(target_key(item)) == 'dead')
        set_status('PET TEST COMPLETE', COLOR_SUCCESS)
        set_current('Alive %d | Expired %d' % (alive, dead), COLOR_SUCCESS)
        add_activity(
            'Pet test result: %d alive, %d expired. No Clock was used.' %
            (alive, dead))
    else:
        set_status('MONITORING', COLOR_SUCCESS)


def restore_original_pet_or_finish():
    global summon_test
    original = summon_test.get('original') if summon_test else None
    if not original:
        finish_summon_test(
            'Summon verification cycle completed.',
            bool(summon_test and summon_test.get('failure_after_restore')))
        return
    pets, unused_clocks = scan_inventory()
    item = find_matching_inventory_pet(original, pets)
    if not item or not inject_pet_summon(item):
        finish_summon_test(
            'Could not restore the Pick Pet that was active before testing.',
            True)
        return
    summon_test['phase'] = 'waiting-restore'
    summon_test['current'] = dict(item)
    summon_test['deadline'] = time.time() + SUMMON_TEST_TIMEOUT_SECONDS
    set_status('RESTORING ORIGINAL PET', COLOR_WARNING)
    set_current(item.get('name') or item.get('servername'), COLOR_WARNING)
    add_activity('Restoring the previously active Pick Pet from slot %d.' %
                 item['slot'])


def start_next_summon_test():
    global summon_test
    while summon_test and summon_test['queue']:
        item = summon_test['queue'].pop(0)
        if target_key(item) in summon_test_states:
            continue
        summon_test['current'] = dict(item)
        summon_test['attempt'] = 1
        summon_test['phase'] = 'waiting-summon'
        summon_test['deadline'] = time.time() + SUMMON_TEST_TIMEOUT_SECONDS
        if not inject_pet_summon(item):
            add_activity('Skipped %s: summon request could not be built.' %
                         (item.get('name') or item.get('servername')))
            summon_test['current'] = None
            summon_test['phase'] = 'starting'
            continue
        set_status('TESTING PET', COLOR_WARNING)
        set_current('%s (attempt 1/%d)' %
                    (item.get('name') or item.get('servername'),
                     MAX_SUMMON_TEST_ATTEMPTS), COLOR_WARNING)
        add_activity('Summon-testing %s from slot %d (attempt 1/%d).' %
                     (item.get('name') or item.get('servername'), item['slot'],
                      MAX_SUMMON_TEST_ATTEMPTS))
        return
    restore_original_pet_or_finish()


def begin_summon_test_cycle(pets, manual_only=False):
    global summon_test
    candidates = [dict(item) for item in pets
                  if target_key(item) not in summon_test_states
                  and summon_tail_for(item)]
    if not candidates:
        return False

    active = active_pick_pets()
    if len(active) > 1:
        diagnostic_log('multiple-active-pets',
                       'Summon test stopped: multiple active Pick Pets detected.', True)
        return False

    original = None
    if active:
        matches = [item for item in pets
                   if summon_tail_for(item)
                   if active_pet_matches_item(active[0], item)]
        if not matches:
            diagnostic_log(
                'unrestorable-active-pet',
                'Summon test stopped: active Pick Pet cannot be restored safely.', True)
            return False
        original = dict(matches[0])
        summon_test_states[target_key(original)] = 'alive'
        candidates = [item for item in candidates
                      if target_key(item) != target_key(original)]

    summon_test = {
        'phase': 'starting',
        'queue': candidates,
        'current': None,
        'attempt': 0,
        'original': original,
        'failure_after_restore': False,
        'manual_only': bool(manual_only),
        'deadline': 0.0
    }
    if active:
        inject_pet_unsummon(active[0])
        summon_test['phase'] = 'waiting-initial-close'
        summon_test['deadline'] = time.time() + UNSUMMON_TIMEOUT_SECONDS
        set_status('CLOSING ACTIVE PET', COLOR_WARNING)
        set_current(active[0].get('name') or 'Active Pick Pet', COLOR_WARNING)
        add_activity('Closing the active Pick Pet before summon verification.')
    else:
        start_next_summon_test()
    return True


def reject_current_summon_test(immediate=False):
    if not summon_test or summon_test.get('phase') != 'waiting-summon':
        return
    current = summon_test.get('current')
    if not current:
        return
    if summon_test['attempt'] < MAX_SUMMON_TEST_ATTEMPTS:
        summon_test['attempt'] += 1
        summon_test['deadline'] = time.time() + SUMMON_TEST_TIMEOUT_SECONDS
        set_current('%s (attempt %d/%d)' %
                    (current.get('name') or current.get('servername'),
                     summon_test['attempt'], MAX_SUMMON_TEST_ATTEMPTS),
                    COLOR_WARNING)
        if immediate:
            add_activity(
                'Server reported an expired summon; retrying %s immediately (attempt %d/%d).' %
                (current.get('name') or current.get('servername'),
                 summon_test['attempt'], MAX_SUMMON_TEST_ATTEMPTS))
        else:
            add_activity('Retrying summon test for %s (attempt %d/%d).' %
                         (current.get('name') or current.get('servername'),
                          summon_test['attempt'], MAX_SUMMON_TEST_ATTEMPTS))
        if not inject_pet_summon(current):
            finish_summon_test('Pet summon retry could not be sent.', True)
        return

    summon_test_states[target_key(current)] = 'dead'
    add_activity('%s marked expired after %d failed summon attempts.' %
                 (current.get('name') or current.get('servername'),
                  MAX_SUMMON_TEST_ATTEMPTS))
    if target_key(current) in clock_verification_targets:
        clock_verification_targets.discard(target_key(current))
        summon_test['failure_after_restore'] = True
        summon_test['queue'] = []
        add_activity(
            'Clock verification failed; no additional Clock will be used.')
    start_next_summon_test()


def process_summon_test():
    global summon_test
    if not summon_test:
        return
    now = time.time()
    phase = summon_test['phase']
    active = active_pick_pets()

    if phase == 'waiting-initial-close':
        if not active:
            start_next_summon_test()
        elif now > summon_test['deadline']:
            finish_summon_test('Active Pick Pet could not be closed.', True)
        return

    current = summon_test.get('current')
    matching = [pet for pet in active
                if current and active_pet_matches_item(pet, current)]
    if phase == 'waiting-summon':
        if matching:
            summon_test_states[target_key(current)] = 'alive'
            clock_verification_targets.discard(target_key(current))
            add_activity('%s is alive; summon test succeeded.' %
                         (current.get('name') or current.get('servername')))
            inject_pet_unsummon(matching[0])
            summon_test['phase'] = 'waiting-test-close'
            summon_test['deadline'] = now + UNSUMMON_TIMEOUT_SECONDS
            return
        if now <= summon_test['deadline']:
            return
        reject_current_summon_test(False)
        return

    if phase == 'waiting-test-close':
        if not matching:
            start_next_summon_test()
        elif now > summon_test['deadline']:
            finish_summon_test('Tested Pick Pet could not be closed.', True)
        return

    if phase == 'waiting-restore':
        if matching:
            finish_summon_test(
                'Original Pick Pet restored successfully.',
                bool(summon_test.get('failure_after_restore')))
        elif now > summon_test['deadline']:
            finish_summon_test('Original Pick Pet could not be restored.', True)


def scan_inventory():
    inventory = get_inventory() or {}
    items = inventory.get('items') or []
    try:
        first_slot = int(inventory.get('first', 13))
    except (TypeError, ValueError):
        first_slot = 13
    pets = []
    clocks = []
    for slot, item in enumerate(items):
        if slot < first_slot or not isinstance(item, dict) or not item:
            continue
        entry = dict(item)
        entry['slot'] = slot
        if is_reincarnation_clock(item):
            clocks.append(entry)
        elif is_pick_pet_scroll(item):
            pets.append(entry)

    active_pet_keys = []
    try:
        for pet in (get_pets() or {}).values():
            if not pet:
                continue
            servername = str(pet.get('servername') or '').upper()
            pet_key = pick_pet_server_key(servername)
            # Some custom servers expose collection pets as type "none" even
            # though their stable server name still belongs to COS_P_.
            if pet_key and (pet.get('type') == 'pick' or 'COS_P_' in servername
                            or is_configured_custom_pet_servername(servername)):
                active_pet_keys.append(pet_key)
    except Exception as error:
        diagnostic_log('active-pet-error', 'Active Pick Pet inspection error: %s' % error)

    for item in pets:
        scroll_key = pick_pet_server_key(item.get('servername'))
        item['summoned'] = any(
            pet_keys_match(scroll_key, active_key)
            for active_key in active_pet_keys)
    return pets, clocks


def format_remaining(seconds):
    if seconds is None:
        return 'UNKNOWN'
    if seconds <= 0:
        return 'EXPIRED'
    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    minutes = (seconds % 3600) // 60
    if days:
        return '%dd %02dh %02dm' % (days, hours, minutes)
    return '%02dh %02dm' % (hours, minutes)


def refresh_snapshot_gui(pets, clocks):
    if settings.get('detect_expired_by_summon', False):
        expired_count = sum(
            1 for item in pets
            if summon_test_states.get(target_key(item)) == 'dead')
    else:
        expired_count = sum(1 for item in pets
                            if not item.get('summoned')
                            if expiration_value(item) is not None
                            and expiration_value(item) <= 0)
    clock_count = 0
    for item in clocks:
        clock_count += max(1, clamp_int(item.get('quantity'), 1, 1, 999999))
    QtBind.setText(
        gui, lbl_pet_count,
        fixed_width_text('<font color="%s">%d detected</font>' %
                         (COLOR_TEXT, len(pets)), 245))
    QtBind.setText(
        gui, lbl_expired_count,
        fixed_width_text('<font color="%s">%d waiting</font>' %
                         (COLOR_ERROR if expired_count else COLOR_TEXT,
                          expired_count), 245))
    QtBind.setText(
        gui, lbl_clock_count,
        fixed_width_text('<font color="%s">%d available</font>' %
                         (COLOR_SUCCESS if clocks else COLOR_WARNING,
                          clock_count), 245))
    QtBind.setText(
        gui, lbl_last_scan,
        fixed_width_text('<font color="%s">%s</font>' %
                         (COLOR_TEXT, time.strftime('%H:%M:%S')), 245))

    QtBind.clear(gui, lst_pets)
    if not pets:
        QtBind.append(gui, lst_pets, 'No Pick Pet scrolls detected.')
    for item in pets:
        remaining = expiration_value(item)
        tested_state = summon_test_states.get(target_key(item))
        if settings.get('detect_expired_by_summon', False) and tested_state:
            state = 'EXPIRED' if tested_state == 'dead' else 'ALIVE'
        elif settings.get('detect_expired_by_summon', False):
            state = 'UNTESTED'
        elif item.get('summoned'):
            state = 'SUMMONED'
        elif remaining is None:
            state = 'UNKNOWN'
        elif remaining <= 0:
            state = 'EXPIRED'
        else:
            state = 'ACTIVE'
        QtBind.append(
            gui, lst_pets,
            'Slot %d | %s | %s | %s' %
            (item['slot'], item.get('name') or item.get('servername'), state,
             format_remaining(remaining)))


def eligible_targets(pets, now):
    threshold_seconds = int(settings['near_expiry_hours']) * 3600
    expired_targets = []
    near_expiry_targets = []
    for item in pets:
        remaining = expiration_value(item)
        if item.get('summoned'):
            continue
        key = target_key(item)
        retry_at = failed_targets.get(key, 0.0)
        if retry_at > now:
            continue
        verified_dead = (
            settings.get('detect_expired_by_summon', False)
            and summon_test_states.get(key) == 'dead')
        if verified_dead and settings['revive_expired_pets']:
            entry = dict(item)
            entry['reason'] = 'summon-verified-expired'
            expired_targets.append(entry)
        elif settings.get('detect_expired_by_summon', False):
            # In summon-test mode, an unreliable inventory expiration must
            # never override the observed result of an actual summon attempt.
            continue
        elif remaining is None:
            continue
        elif remaining <= 0 and settings['revive_expired_pets']:
            entry = dict(item)
            entry['reason'] = 'expired'
            expired_targets.append(entry)
        elif (remaining > 0 and remaining <= threshold_seconds
              and settings['extend_near_expiry']):
            entry = dict(item)
            entry['reason'] = 'near-expiry'
            near_expiry_targets.append(entry)
    expired_targets.sort(
        key=lambda item: (expiration_value(item), item['slot']))
    near_expiry_targets.sort(
        key=lambda item: (expiration_value(item), item['slot']))
    if settings.get('prioritize_expired_pets', True):
        # Keep the queues physically separate so an active/near-expiry pet can
        # never interleave with the expired-pet revival queue.
        return expired_targets + near_expiry_targets
    return sorted(
        expired_targets + near_expiry_targets,
        key=lambda item: item['slot'])


def select_clock(clocks):
    priority = settings.get('clock_priority')
    if priority == 'Inventory slot order':
        return sorted(clocks, key=lambda item: item['slot'])[0]
    if priority == 'Longest duration first':
        return sorted(
            clocks,
            key=lambda item: (-clock_duration_days(item), item['slot']))[0]
    return sorted(
        clocks,
        key=lambda item: (clock_duration_days(item), item['slot']))[0]


def get_item_use_tid(item):
    item_data = get_item(int(item.get('model', 0) or 0))
    if not item_data:
        return None, None
    tid = (int(bool(item_data.get('cash_item'))) + (3 * 4)
           + (int(item_data.get('tid1', 0)) * 32)
           + (int(item_data.get('tid2', 0)) * 128)
           + (int(item_data.get('tid3', 0)) * 2048))
    return tid, item_data


def build_clock_packet(clock, pet_slot):
    clock_slot = int(clock['slot'])
    locale = int(get_locale())
    if locale == 22:
        # Verified manual vSRO capture:
        # [Clock slot][two-byte item-use TID][Pick Pet scroll slot].
        return (struct.pack(
            '<BHB', clock_slot, LOCALE22_CLOCK_USE_TID, pet_slot),
                LOCALE22_CLOCK_USE_TID)
    if locale == 18:
        tid, item_data = get_item_use_tid(clock)
        if tid is None:
            raise ValueError('static Clock item data is unavailable')
        packet = struct.pack(
            '<BBBBB',
            clock_slot,
            (3 << 4) + int(bool(item_data.get('cash_item'))),
            int(item_data.get('tid1', 0)) * 4,
            int(item_data.get('tid2', 0)),
            int(item_data.get('tid3', 0)))
        return packet + struct.pack('<B', pet_slot), tid
    raise ValueError('unsupported locale for targeted Clock use: %s' % locale)


def start_clock_operation(target, clock):
    global pending_operation
    clock_slot = int(clock['slot'])
    pet_slot = int(target['slot'])
    if clock_slot < 0 or clock_slot > 255 or pet_slot < 0 or pet_slot > 255:
        add_activity('Item slot is outside the one-byte packet range.')
        failed_targets[target_key(target)] = time.time() + FAILED_TARGET_COOLDOWN_SECONDS
        return False

    try:
        packet, use_tid = build_clock_packet(clock, pet_slot)
    except Exception as error:
        add_activity('Clock packet could not be built: %s' % error)
        failed_targets[target_key(target)] = (
            time.time() + FAILED_TARGET_COOLDOWN_SECONDS)
        return False
    pending_operation = {
        'phase': 'waiting-response',
        'clock_slot': clock_slot,
        'clock_name': clock.get('name') or clock.get('servername'),
        'pet_slot': pet_slot,
        'pet_model': target.get('model'),
        'pet_servername': target.get('servername'),
        'pet_name': target.get('name') or target.get('servername'),
        'previous_expiration': expiration_value(target),
        'reason': target.get('reason'),
        'use_tid': use_tid,
        'deadline': time.time() + RESPONSE_TIMEOUT_SECONDS,
        'target_key': target_key(target)
    }
    inject_joymax(0x704C, packet, True)
    set_status('WAITING FOR SERVER', COLOR_WARNING)
    set_current('%s (slot %d)' %
                (pending_operation['pet_name'], pet_slot), COLOR_WARNING)
    add_activity('Requested %s for %s (slots %d -> %d).' %
                 (pending_operation['clock_name'], pending_operation['pet_name'],
                  clock_slot, pet_slot))
    debug_packet('CLOCK REQUEST 0x704C: %s' % packet_hex(packet))
    return True


def find_pending_pet(pets):
    if not pending_operation:
        return None
    for item in pets:
        if item['slot'] == pending_operation['pet_slot']:
            if (item.get('model') == pending_operation['pet_model']
                    and item.get('servername') ==
                    pending_operation['pet_servername']):
                return item
    matches = [item for item in pets
               if item.get('model') == pending_operation['pet_model']
               and item.get('servername') == pending_operation['pet_servername']]
    if len(matches) == 1:
        return matches[0]
    return None


def finish_operation(success, message, pause_on_failure=False):
    global pending_operation, last_scan_time, paused
    if pending_operation and not success:
        failed_targets[pending_operation['target_key']] = (
            time.time() + FAILED_TARGET_COOLDOWN_SECONDS)
    add_activity(message)
    pending_operation = None
    set_current('No active operation')
    last_scan_time = 0.0
    if success:
        set_status('MONITORING', COLOR_SUCCESS)
    else:
        if pause_on_failure:
            paused = True
            QtBind.setText(gui, btn_pause, 'Resume')
            set_status('PAUSED AFTER FAILURE', COLOR_ERROR)
            add_activity('Automatic processing paused for safety.')
        else:
            set_status('RETRY DELAY', COLOR_ERROR)


def verify_pending_operation():
    if not pending_operation or pending_operation['phase'] != 'verifying':
        return
    pets, clocks = scan_inventory()
    last_snapshot['pets'] = pets
    last_snapshot['clocks'] = clocks
    refresh_snapshot_gui(pets, clocks)
    item = find_pending_pet(pets)
    if item:
        current_expiration = expiration_value(item)
        previous = pending_operation['previous_expiration']
        if current_expiration is not None:
            if previous is None:
                verified = current_expiration > 0
            elif previous <= 0:
                verified = current_expiration > 0
            else:
                verified = current_expiration > previous + 60
            if verified:
                finish_operation(
                    True,
                    'Duration confirmed for %s: %s.' %
                    (pending_operation['pet_name'],
                     format_remaining(current_expiration)))
                return
    if time.time() > pending_operation['deadline']:
        finish_operation(
            False, 'Server accepted the Clock, but duration update was not confirmed.',
            True)


def perform_scan(allow_action):
    global last_snapshot
    pets, clocks = scan_inventory()
    last_snapshot = {'pets': pets, 'clocks': clocks}
    refresh_snapshot_gui(pets, clocks)
    if not allow_action:
        set_status('SCAN COMPLETE', COLOR_SUCCESS)
        return

    if settings.get('detect_expired_by_summon', False):
        untested = [item for item in pets
                    if target_key(item) not in summon_test_states]
        if untested and begin_summon_test_cycle(pets):
            return

    now = time.time()
    targets = eligible_targets(pets, now)
    if not targets:
        set_status('MONITORING', COLOR_SUCCESS)
        set_current('No active operation')
        return
    if not clocks:
        set_status('NO CLOCKS AVAILABLE', COLOR_WARNING)
        set_current('%d pet(s) waiting' % len(targets), COLOR_WARNING)
        return
    start_clock_operation(targets[0], select_clock(clocks))


def discord_clicked():
    try:
        webbrowser.open(DISCORD_URL)
        set_status('OPENING DISCORD INVITE', COLOR_SUCCESS)
    except Exception as error:
        plugin_log('Discord link error: %s' % error)
        set_status('COULD NOT OPEN DISCORD', COLOR_ERROR)


def show_custom_pets_clicked():
    refresh_custom_pattern_list()
    QtBind.cover(gui, [widget for widget, x, y in CUSTOM_PANEL_LAYOUT])
    for widget, x, y in CUSTOM_PANEL_LAYOUT:
        QtBind.move(gui, widget, x, y)


def hide_custom_pets_clicked():
    for widget, unused_x, y in CUSTOM_PANEL_LAYOUT:
        QtBind.move(gui, widget, OFFSCREEN_X, y)
    QtBind.uncover(gui)


def add_custom_pattern_clicked():
    pattern = normalize_custom_pattern(QtBind.text(gui, txt_custom_pattern))
    if not pattern:
        set_custom_status(
            'Use ITEM_...SCROLL with optional * wildcard; no spaces or ?.',
            COLOR_ERROR)
        return
    if pattern in custom_pet_patterns:
        set_custom_status('This pattern is already configured.', COLOR_WARNING)
        return
    custom_pet_patterns.append(pattern)
    settings['custom_pet_patterns'] = list(custom_pet_patterns)
    QtBind.clear(gui, txt_custom_pattern)
    refresh_custom_pattern_list()
    set_custom_status('Pattern added. Save Settings to keep it.', COLOR_SUCCESS)


def remove_custom_pattern_clicked():
    index = QtBind.currentIndex(gui, lst_custom_patterns)
    if index < 0 or index >= len(custom_pet_patterns):
        set_custom_status('Select a configured pattern to remove.', COLOR_WARNING)
        return
    removed = custom_pet_patterns.pop(index)
    settings['custom_pet_patterns'] = list(custom_pet_patterns)
    refresh_custom_pattern_list()
    set_custom_status('Removed %s. Save Settings to keep the change.' % removed,
                      COLOR_SUCCESS)


def monitor_changed(checked):
    if settings_loading:
        return
    settings['automatic_monitoring'] = bool(checked)
    if checked:
        set_status('MONITORING ENABLED', COLOR_SUCCESS)
    else:
        set_status('MONITORING DISABLED', COLOR_MUTED)


def setting_changed(checked):
    if settings_loading:
        return
    settings.update(read_gui_settings())
    if not settings.get('detect_expired_by_summon', False):
        summon_test_states.clear()
    refresh_custom_pattern_list()


def scan_clicked():
    try:
        perform_scan(False)
        add_activity('Manual inventory scan completed.')
    except Exception as error:
        set_status('SCAN FAILED', COLOR_ERROR)
        plugin_log('Manual scan error: %s' % error)


def test_pets_clicked():
    global paused
    try:
        if pending_operation or summon_test:
            set_status('AN OPERATION IS ALREADY ACTIVE', COLOR_WARNING)
            return
        if not get_character_key():
            set_status('JOIN THE GAME BEFORE TESTING', COLOR_WARNING)
            return
        settings['detect_expired_by_summon'] = True
        QtBind.setChecked(gui, chk_summon_test, True)
        pets, clocks = scan_inventory()
        last_snapshot['pets'] = pets
        last_snapshot['clocks'] = clocks
        refresh_snapshot_gui(pets, clocks)
        if not pets:
            set_status('NO PICK PETS FOUND', COLOR_WARNING)
            return
        summon_test_states.clear()
        if not begin_summon_test_cycle(pets, True):
            set_status('PET TEST COULD NOT START', COLOR_WARNING)
            set_current('Check active Pick Pet detection', COLOR_WARNING)
            add_activity(
                'Manual pet test could not start because the active Pick Pet cannot be restored safely.')
            return
        paused = True
        QtBind.setText(gui, btn_pause, 'Resume')
        add_activity('Manual pet test started. Clock use is disabled for this test.')
    except Exception as error:
        set_status('PET TEST FAILED', COLOR_ERROR)
        plugin_log('Manual pet test error: %s' % error)


def pause_clicked():
    global paused
    paused = not paused
    if paused:
        QtBind.setText(gui, btn_pause, 'Resume')
        set_status('PAUSED', COLOR_WARNING)
        add_activity('Automatic processing paused for this session.')
    else:
        QtBind.setText(gui, btn_pause, 'Pause')
        set_status('MONITORING', COLOR_SUCCESS)
        add_activity('Automatic processing resumed.')


def joined_game():
    global last_scan_time, pending_operation, summon_test
    autosave.enter()
    last_scan_time = 0.0
    pending_operation = None
    summon_test = None
    summon_test_states.clear()
    clock_verification_targets.clear()
    set_status('WAITING FOR CHARACTER', COLOR_WARNING)


def disconnected():
    global pending_operation, last_scan_time, summon_test
    pending_operation = None
    summon_test = None
    summon_test_states.clear()
    clock_verification_targets.clear()
    last_scan_time = 0.0
    failed_targets.clear()
    set_status('WAITING FOR CONNECTION', COLOR_MUTED)
    set_current('No active operation')


def handle_silkroad(opcode, data):
    if DEBUG_PACKET_LOGGING and opcode == 0x704C and data:
        raw = bytes(data)
        pets, clocks = scan_inventory()
        clock_slots = set(int(item['slot']) for item in clocks
                          if 0 <= int(item['slot']) <= 255)
        if raw[0] in clock_slots:
            debug_packet('MANUAL CLOCK CAPTURE 0x704C: %s' % packet_hex(raw))
    return True


def handle_joymax(opcode, data):
    if opcode == 0xB04C and data:
        raw = bytes(data)
        if (summon_test
                and summon_test.get('phase') == 'waiting-summon'
                and raw == EXPIRED_SUMMON_RESPONSE):
            debug_packet('SERVER 0xB04C: %s' % packet_hex(raw))
            reject_current_summon_test(True)
            return True
        if not pending_operation:
            return True
        response_tid = None
        if len(raw) >= 6:
            response_tid = struct.unpack_from('<H', raw, 4)[0]
        response_matches = (
            (len(raw) >= 2
             and raw[1] == pending_operation['clock_slot'])
            or (response_tid is not None
                and response_tid == pending_operation.get('use_tid')))
        if (pending_operation['phase'] == 'waiting-response'
                and response_matches):
            debug_packet('SERVER 0xB04C: %s' % packet_hex(raw))
            if raw[0] == 1:
                if settings.get('detect_expired_by_summon', False):
                    clock_verification_targets.add(
                        pending_operation['target_key'])
                    summon_test_states.pop(
                        pending_operation['target_key'], None)
                    finish_operation(
                        True,
                        'Server accepted the Clock for %s; summon verification queued.' %
                        pending_operation['pet_name'])
                    return True
                pending_operation['phase'] = 'verifying'
                pending_operation['deadline'] = time.time() + VERIFY_TIMEOUT_SECONDS
                set_status('VERIFYING PET DURATION', COLOR_WARNING)
                add_activity('Server accepted the Clock; verifying duration update.')
            else:
                status = raw[0]
                finish_operation(
                    False, 'Server rejected the Clock (status %d).' % status, True)
    return True


def event_loop():
    global last_scan_time
    autosave.tick()
    try:
        if autosave.file is None or not get_character_key():
            return

        if summon_test:
            process_summon_test()
            return

        if pending_operation:
            if pending_operation['phase'] == 'waiting-response':
                if time.time() > pending_operation['deadline']:
                    finish_operation(
                        False, 'Timed out waiting for the server response.', True)
            elif pending_operation['phase'] == 'verifying':
                verify_pending_operation()
            return

        if paused or not settings.get('automatic_monitoring', False):
            if paused:
                set_status('PAUSED', COLOR_WARNING)
            else:
                set_status('MONITORING DISABLED', COLOR_MUTED)
            return

        now = time.time()
        if now - last_scan_time < settings['scan_interval_seconds']:
            return
        last_scan_time = now
        perform_scan(True)
    except Exception as error:
        set_status('MONITORING ERROR', COLOR_ERROR)
        diagnostic_log('event-loop-error', 'Event loop error: %s' % error)


apply_settings_to_gui()
refresh_custom_pattern_list()
QtBind.append(gui, lst_pets, 'Join the game to inspect Pick Pets.')
QtBind.append(gui, lst_activity, 'Automatic monitoring is disabled by default.')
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


autosave = SilkbotAutosave(pName, read_gui_settings, show_settings, still=apply_page)


# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k1 puLhYw7WdCfgx2Fs6-A0C9srQrPgYpSFEj2h1BLixc2p-bCNThtf9Eb-LuKv3m_GfalFxPqoXADI4iyo4X1cNQ
