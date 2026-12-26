# Name: TrSilkroadBox
# Description: Opens inventory Silkroad Boxes and runs an iSRO-only F10 purchase-and-open loop.
# Author: Silkbot
# Version: 1.1
#
# Silkbot edition of the phBot plugin 'FSilkroadBox' (FSilkroadBox.py).
# The plugin's code below is the author's, unchanged; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the page in Vietnamese and laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrSilkroadBox'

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
    'BOX OPENING': 'MỞ HỘP',
    'Inventory page:': 'Trang túi:',
    'Opening order:': 'Thứ tự mở:',
    'Opening delay:': 'Giãn cách:',
    'Refresh Pages': 'Làm mới trang',
    'Start Opening': 'Bắt đầu mở',
    'Stop': 'Dừng',
    'iSRO PURCHASE AND OPEN': 'MUA RỒI MỞ (CHỈ iSRO)',
    'Quantity / cycle:': 'Số hộp mỗi vòng:',
    'Cycle limit:': 'Số vòng:',
    '0 = infinite': '0 = không giới hạn',
    'Start Loop': 'Bắt đầu mua',
    'Stop Loop': 'Dừng mua',
    'Buy Only': 'Chỉ mua',
    'Open all pages': 'Mở mọi trang',
    'Open page {}': 'Mở trang {}',
    'Sequential': 'Lần lượt',
    'Random': 'Ngẫu nhiên',
    'Ready': 'Sẵn sàng',
    'infinite': 'không giới hạn',
    'Manual: {} / {} | iSRO cycles: {} | purchases: {}': 'Mở tay: {} / {} | Vòng iSRO: {} | Đã mua: {}',
    'Inventory could not be read': 'Không đọc được túi đồ',
    'Inventory read error: {}': 'Lỗi đọc túi đồ: {}',
    'Join the game before scanning': 'Hãy vào game trước',
    'Inventory scanned: {} page(s), {} box(es).': 'Đã xem túi: {} trang, {} hộp.',
    'Completed: {} box(es) opened': 'Xong: đã mở {} hộp',
    'Opening packet error - task stopped': 'Lỗi khi mở hộp, đã dừng',
    'Opening packet error at slot {}: {}': 'Lỗi khi mở hộp ở ô {}: {}',
    'Opening box {} of {}': 'Đang mở hộp {} / {}',
    'Another task is already running': 'Đang có việc khác chạy',
    'Delay must be between 50 and 60000 ms': 'Giãn cách phải từ 50 tới 60000 ms',
    'No Silkroad Boxes found in selected scope': 'Không thấy Silkroad Box nào trong phần đã chọn',
    'Starting box opening...': 'Bắt đầu mở hộp...',
    'Started manual opening of {} box(es).': 'Bắt đầu mở {} hộp.',
    'Inventory unavailable - purchase loop stopped': 'Không đọc được túi đồ, đã dừng mua',
    'Purchase packet error - loop stopped': 'Lỗi khi gửi lệnh mua, đã dừng mua',
    'Purchase packet error: {}': 'Lỗi khi gửi lệnh mua: {}',
    'iSRO F10 request {}/{} sent; waiting for response': 'Đã gửi lệnh mua {}/{}, chờ server trả lời',
    'iSRO F10 purchase request sent.': 'Đã gửi lệnh mua.',
    'F10 response timed out - loop stopped': 'Server không trả lời lệnh mua, đã dừng mua',
    'No new Silkroad Box found - loop stopped': 'Không thấy hộp mới trong túi, đã dừng mua',
    'Purchase confirmed; opening {} new box(es)': 'Đã mua xong, đang mở {} hộp mới',
    'Purchase loop completed': 'Đã mua đủ số vòng',
    'Purchase loop requires iSRO locale 18': 'Mua hộp chỉ dùng được ở server iSRO',
    'Boxes must be >= 1; cycle limit must be >= 0': 'Số hộp phải từ 1, số vòng phải từ 0',
    'Starting iSRO F10 purchase loop...': 'Bắt đầu mua...',
    'Started iSRO purchase-and-open loop: {} request(s) per cycle, {} cycles.': 'Bắt đầu mua rồi mở: {} hộp mỗi vòng, {} vòng.',
    'Buy Only requires iSRO locale 18': 'Mua hộp chỉ dùng được ở server iSRO',
    'Purchase quantity must be at least 1': 'Số hộp mua phải từ 1',
    'Buying {} iSRO Silkroad Box(es)...': 'Đang mua {} hộp...',
    'Started iSRO Buy Only for {} purchase request(s).': 'Bắt đầu mua {} hộp (chỉ mua).',
    'Stopped by user': 'Bạn đã dừng',
    'Nothing is currently running': 'Không có gì đang chạy',
    'Stop the active task before refreshing': 'Hãy dừng việc đang chạy rồi mới làm mới',
    'F10 purchase was rejected - loop stopped': 'Server từ chối lệnh mua, đã dừng mua',
    'F10 purchase confirmed ({}/{})': 'Đã mua ({}/{})',
    'F10 response received; checking inventory': 'Server đã trả lời, đang xem túi đồ',
    'Disconnected - task stopped': 'Mất kết nối, đã dừng',
}
QtBind = SilkbotPage(QtBind, _VI)
log = QtBind.logger(log)

import random
import struct
import threading
import time
import webbrowser

pName = 'FSilkroadBox'
pVersion = '1.1'
DISCORD_URL = ''

COLOR_PRIMARY = '#5b57e0'
COLOR_MUTED = '#9aa0ac'
COLOR_SUCCESS = '#2e9d57'
COLOR_WARNING = '#c98a1a'
COLOR_ERROR = '#d64545'

SILKROAD_BOX_SERVERNAME = 'ITEM_PRE_MALL_SILKROAD_BOX'
SILKROAD_BOX_USE_TAIL = b'\x31\x0C\x0E\x05'
INVENTORY_FIRST_SLOT = 13
INVENTORY_PAGE_SIZE = 32
DEFAULT_DELAY_MS = 250
MIN_DELAY_MS = 50
MAX_DELAY_MS = 60000

# Captured from the iSRO F10 flow supplied with this feature request.
ISRO_LOCALE = 18
ISRO_PURCHASE_REQUEST = 0x755D
ISRO_PURCHASE_RESPONSE = 0xB55D
RESPONSE_TIMEOUT_MS = 10000
INVENTORY_SETTLE_MS = 1000
NEXT_PURCHASE_MS = 700
PAGE_ALL = 'Open all pages'
ORDER_SEQUENTIAL = 'Sequential'
ORDER_RANDOM = 'Random'


def fixed_width_text(content, width):
    return ('<table width="{0}" cellspacing="0" cellpadding="0">'
            '<tr><td>{1}</td></tr></table>').format(width, content)


gui = QtBind.init(__name__, pName)
QtBind.createLabel(gui, '<b>%s v%s</b>' % (__silkbot_name__, pVersion), 10, 10)
QtBind.createLabel(gui, 'Made By Silkbot', 665, 10)
QtBind.createLineEdit(gui, '', 10, 37, 750, 1)

QtBind.createLabel(gui, '<b>BOX OPENING</b>', 10, 50)
QtBind.createLabel(gui, 'Inventory page:', 10, 81)
cmb_page = QtBind.createCombobox(gui, 125, 78, 205, 22)
QtBind.createLabel(gui, 'Opening order:', 10, 111)
cmb_order = QtBind.createCombobox(gui, 125, 108, 205, 22)
QtBind.append(gui, cmb_order, ORDER_SEQUENTIAL)
QtBind.append(gui, cmb_order, ORDER_RANDOM)
QtBind.createLabel(gui, 'Opening delay:', 10, 141)
txt_delay = QtBind.createLineEdit(gui, str(DEFAULT_DELAY_MS), 125, 139, 64, 22)
QtBind.createLabel(gui, 'ms', 195, 141)
QtBind.createButton(gui, 'refresh_clicked', 'Refresh Pages', 10, 172)
QtBind.createButton(gui, 'start_clicked', 'Start Opening', 125, 172)
QtBind.createButton(gui, 'stop_clicked', 'Stop', 225, 172)

QtBind.createLineEdit(gui, '', 365, 50, 1, 150)
QtBind.createLabel(gui, '<b>iSRO PURCHASE AND OPEN</b>', 390, 50)
QtBind.createLabel(gui, 'Quantity / cycle:', 390, 81)
txt_purchase_count = QtBind.createLineEdit(gui, '1', 505, 79, 64, 22)
QtBind.createLabel(gui, 'Cycle limit:', 390, 111)
txt_cycle_limit = QtBind.createLineEdit(gui, '0', 505, 109, 64, 22)
QtBind.createLabel(gui, '0 = infinite', 575, 111)
QtBind.createLabel(gui, 'Opening delay:', 390, 141)
txt_purchase_delay = QtBind.createLineEdit(gui, str(DEFAULT_DELAY_MS), 505, 139, 64, 22)
QtBind.createLabel(gui, 'ms', 575, 141)
QtBind.createButton(gui, 'purchase_start_clicked', 'Start Loop', 390, 172)
QtBind.createButton(gui, 'purchase_stop_clicked', 'Stop Loop', 505, 172)
QtBind.createButton(gui, 'purchase_only_clicked', 'Buy Only', 620, 172)

QtBind.createLineEdit(gui, '', 10, 210, 750, 1)
lbl_status = QtBind.createLabel(gui, fixed_width_text('Ready', 740), 10, 220)
lbl_progress = QtBind.createLabel(gui, fixed_width_text(
    'Manual: 0 / 0 | iSRO cycles: 0 | purchases: 0', 740), 10, 246)
lst_activity = QtBind.createList(gui, 10, 274, 750, 145)

state_lock = threading.RLock()
timer = None
generation = 0
running = False
mode = None
slots = []
slot_index = 0
selected_delay_ms = DEFAULT_DELAY_MS
pending_ui = []

purchase_boxes = 0
purchase_limit = 0
purchase_cycle = 0
purchase_in_cycle = 0
purchase_total = 0
purchase_waiting = False
purchase_baseline = {}


def _queue(kind, value):
    with state_lock:
        pending_ui.append((kind, value))


def _set_status(text, color=COLOR_MUTED):
    QtBind.setText(gui, lbl_status, fixed_width_text(
        '<font color="%s"><b>%s</b></font>' % (color, str(text)), 740))


def _set_progress():
    limit = 'infinite' if purchase_limit == 0 else str(purchase_limit)
    QtBind.setText(gui, lbl_progress, fixed_width_text(
        'Manual: %s / %s | iSRO cycles: %s / %s | purchases: %s' %
        (slot_index, len(slots), purchase_cycle, limit, purchase_total), 740))


def _activity(text):
    text = str(text)
    log('[%s] %s' % (pName, text))
    QtBind.append(gui, lst_activity, '%s  %s' % (time.strftime('%H:%M:%S'), text))
    items = QtBind.getItems(gui, lst_activity)
    if items and len(items) > 80:
        QtBind.removeAt(gui, lst_activity, 0)


def _inventory():
    try:
        data = get_inventory()
    except Exception as error:
        _set_status('Inventory could not be read', COLOR_ERROR)
        _activity('Inventory read error: %s' % error)
        return None
    if not data or not isinstance(data.get('items'), list):
        _set_status('Join the game before scanning', COLOR_WARNING)
        return None
    return data


def _quantity(item):
    try:
        return max(1, int(item.get('quantity', 1) or 1))
    except Exception:
        return 1


def _is_box(item):
    return isinstance(item, dict) and str(item.get('servername') or '').lower() == \
        SILKROAD_BOX_SERVERNAME.lower()


def _page_for_slot(slot):
    if slot < INVENTORY_FIRST_SLOT:
        return 0
    return ((slot - INVENTORY_FIRST_SLOT) // INVENTORY_PAGE_SIZE) + 1


def _box_quantities(inventory, page=None):
    result = {}
    for slot, item in enumerate(inventory.get('items', [])):
        if _is_box(item) and (page is None or _page_for_slot(slot) == page):
            result[slot] = _quantity(item)
    return result


def _slots_from_quantities(quantities):
    result = []
    for slot, quantity in quantities.items():
        result.extend([slot] * quantity)
    return result


def _new_box_slots(inventory, baseline):
    result = []
    for slot, quantity in _box_quantities(inventory).items():
        result.extend([slot] * max(0, quantity - baseline.get(slot, 0)))
    return result


def _read_positive(widget, allow_zero=False):
    try:
        value = int(str(QtBind.text(gui, widget) or '').strip())
    except Exception:
        return None
    if value < 0 or (not allow_zero and value == 0):
        return None
    return value


def _read_delay(widget):
    value = _read_positive(widget)
    if value is None or value < MIN_DELAY_MS or value > MAX_DELAY_MS:
        return None
    return value


def _selected_page():
    value = str(QtBind.text(gui, cmb_page) or PAGE_ALL)
    if value == PAGE_ALL:
        return None
    try:
        return int(value.split()[-1])
    except Exception:
        return None


def _refresh_pages(log_result=False):
    inventory = _inventory()
    if inventory is None:
        return False
    usable = max(0, int(inventory.get('size', 0) or 0) - INVENTORY_FIRST_SLOT)
    pages = (usable + INVENTORY_PAGE_SIZE - 1) // INVENTORY_PAGE_SIZE if usable else 0
    QtBind.clear(gui, cmb_page)
    QtBind.append(gui, cmb_page, PAGE_ALL)
    for page in range(1, pages + 1):
        QtBind.append(gui, cmb_page, 'Open page %s' % page)
    if log_result:
        _activity('Inventory scanned: %s page(s), %s box(es).' %
                  (pages, len(_slots_from_quantities(_box_quantities(inventory)))))
    return True


def _cancel_timer():
    global timer
    if timer:
        try:
            timer.cancel()
        except Exception:
            pass
    timer = None


def _schedule(delay_ms, callback, current_generation):
    global timer
    timer = threading.Timer(delay_ms / 1000.0, callback, (current_generation,))
    timer.daemon = True
    timer.start()


def _finish(message, color):
    global running, mode, timer, purchase_waiting
    running = False
    mode = None
    timer = None
    purchase_waiting = False
    _queue('status', (message, color))
    _queue('progress', None)
    _queue('activity', message)


def _open_step(current_generation):
    global slot_index
    with state_lock:
        if not running or current_generation != generation:
            return
        if slot_index >= len(slots):
            if mode == 'purchase':
                _purchase_boxes_opened(current_generation)
            else:
                _finish('Completed: %s box(es) opened' % len(slots), COLOR_SUCCESS)
            return
        slot = slots[slot_index]
        try:
            inject_joymax(0x704C, struct.pack('<B', slot) + SILKROAD_BOX_USE_TAIL, True)
        except Exception as error:
            _finish('Opening packet error - task stopped', COLOR_ERROR)
            _queue('activity', 'Opening packet error at slot %s: %s' % (slot, error))
            return
        slot_index += 1
        _queue('status', ('Opening box %s of %s' % (slot_index, len(slots)), COLOR_WARNING))
        _queue('progress', None)
        _schedule(selected_delay_ms, _open_step, current_generation)


def start_clicked():
    global running, mode, generation, slots, slot_index, selected_delay_ms
    if running:
        _set_status('Another task is already running', COLOR_WARNING)
        return
    delay = _read_delay(txt_delay)
    if delay is None:
        _set_status('Delay must be between 50 and 60000 ms', COLOR_ERROR)
        return
    inventory = _inventory()
    if inventory is None:
        return
    selected = _selected_page()
    opening_slots = _slots_from_quantities(_box_quantities(inventory, selected))
    if not opening_slots:
        _set_status('No Silkroad Boxes found in selected scope', COLOR_WARNING)
        return
    if str(QtBind.text(gui, cmb_order) or ORDER_SEQUENTIAL) == ORDER_RANDOM:
        random.shuffle(opening_slots)
    with state_lock:
        slots, slot_index, selected_delay_ms = opening_slots, 0, delay
        running, mode = True, 'manual'
        generation += 1
        current_generation = generation
    _set_progress()
    _set_status('Starting box opening...', COLOR_WARNING)
    _activity('Started manual opening of %s box(es).' % len(slots))
    _schedule(0, _open_step, current_generation)


def _purchase_request(current_generation):
    global purchase_waiting, purchase_baseline
    with state_lock:
        if (not running or mode not in ('purchase', 'purchase_only') or
                current_generation != generation):
            return
        inventory = _inventory()
        if inventory is None:
            _finish('Inventory unavailable - purchase loop stopped', COLOR_ERROR)
            return
        purchase_baseline = _box_quantities(inventory)
        purchase_waiting = True
        try:
            inject_joymax(ISRO_PURCHASE_REQUEST, b'', True)
        except Exception as error:
            _finish('Purchase packet error - loop stopped', COLOR_ERROR)
            _queue('activity', 'Purchase packet error: %s' % error)
            return
        _queue('status', ('iSRO F10 request %s/%s sent; waiting for response' %
                          (purchase_in_cycle + 1, purchase_boxes), COLOR_WARNING))
        _queue('activity', 'iSRO F10 purchase request sent.')
        _schedule(RESPONSE_TIMEOUT_MS, _purchase_timeout, current_generation)


def _purchase_timeout(current_generation):
    with state_lock:
        if (running and mode in ('purchase', 'purchase_only') and
                current_generation == generation and purchase_waiting):
            _finish('F10 response timed out - loop stopped', COLOR_ERROR)


def _check_purchased_box(current_generation):
    global purchase_waiting, slots, slot_index
    with state_lock:
        if not running or mode != 'purchase' or current_generation != generation:
            return
        purchase_waiting = False
        inventory = _inventory()
        if inventory is None:
            _finish('Inventory unavailable - purchase loop stopped', COLOR_ERROR)
            return
        new_slots = _new_box_slots(inventory, purchase_baseline)
        if not new_slots:
            _finish('No new Silkroad Box found - loop stopped', COLOR_ERROR)
            return
        slots, slot_index = new_slots, 0
        _queue('status', ('Purchase confirmed; opening %s new box(es)' %
                          len(new_slots), COLOR_SUCCESS))
        _queue('progress', None)
        _schedule(selected_delay_ms, _open_step, current_generation)


def _purchase_boxes_opened(current_generation):
    global purchase_in_cycle, purchase_total, purchase_cycle
    purchase_in_cycle += 1
    purchase_total += 1
    if purchase_in_cycle < purchase_boxes:
        _queue('progress', None)
        _schedule(NEXT_PURCHASE_MS, _purchase_request, current_generation)
        return
    purchase_cycle += 1
    purchase_in_cycle = 0
    _queue('progress', None)
    if purchase_limit and purchase_cycle >= purchase_limit:
        _finish('Purchase loop completed', COLOR_SUCCESS)
    else:
        _schedule(NEXT_PURCHASE_MS, _purchase_request, current_generation)


def purchase_start_clicked():
    global running, mode, generation, selected_delay_ms, purchase_boxes
    global purchase_limit, purchase_cycle, purchase_in_cycle, purchase_total
    if get_locale() != ISRO_LOCALE:
        _set_status('Purchase loop requires iSRO locale 18', COLOR_ERROR)
        return
    boxes = _read_positive(txt_purchase_count)
    limit = _read_positive(txt_cycle_limit, True)
    delay = _read_delay(txt_purchase_delay)
    if boxes is None or limit is None:
        _set_status('Boxes must be >= 1; cycle limit must be >= 0', COLOR_ERROR)
        return
    if delay is None:
        _set_status('Delay must be between 50 and 60000 ms', COLOR_ERROR)
        return
    with state_lock:
        if running:
            _set_status('Another task is already running', COLOR_WARNING)
            return
        running, mode = True, 'purchase'
        selected_delay_ms = delay
        purchase_boxes, purchase_limit = boxes, limit
        purchase_cycle, purchase_in_cycle, purchase_total = 0, 0, 0
        generation += 1
        current_generation = generation
    _set_progress()
    _set_status('Starting iSRO F10 purchase loop...', COLOR_WARNING)
    _activity('Started iSRO purchase-and-open loop: %s request(s) per cycle, '
              '%s cycles.' % (boxes, 'infinite' if limit == 0 else limit))
    _schedule(0, _purchase_request, current_generation)


def purchase_only_clicked():
    global running, mode, generation, purchase_boxes, purchase_limit
    global purchase_cycle, purchase_in_cycle, purchase_total
    if get_locale() != ISRO_LOCALE:
        _set_status('Buy Only requires iSRO locale 18', COLOR_ERROR)
        return
    quantity = _read_positive(txt_purchase_count)
    if quantity is None:
        _set_status('Purchase quantity must be at least 1', COLOR_ERROR)
        return
    with state_lock:
        if running:
            _set_status('Another task is already running', COLOR_WARNING)
            return
        running, mode = True, 'purchase_only'
        purchase_boxes, purchase_limit = quantity, 1
        purchase_cycle, purchase_in_cycle, purchase_total = 0, 0, 0
        generation += 1
        current_generation = generation
    _set_progress()
    _set_status('Buying %s iSRO Silkroad Box(es)...' % quantity, COLOR_WARNING)
    _activity('Started iSRO Buy Only for %s purchase request(s).' % quantity)
    _schedule(0, _purchase_request, current_generation)


def _stop(message, color=COLOR_WARNING):
    global running, generation, purchase_waiting, mode
    with state_lock:
        was_running = running
        running, purchase_waiting, mode = False, False, None
        generation += 1
        _cancel_timer()
    if was_running:
        _set_status(message, color)
        _activity(message)


def stop_clicked():
    if running:
        _stop('Stopped by user')
    else:
        _set_status('Nothing is currently running', COLOR_MUTED)


def purchase_stop_clicked():
    stop_clicked()


def refresh_clicked():
    if running:
        _set_status('Stop the active task before refreshing', COLOR_WARNING)
    else:
        _refresh_pages(True)


def handle_joymax(opcode, data):
    global purchase_waiting
    if opcode != ISRO_PURCHASE_RESPONSE:
        return True
    with state_lock:
        if not (running and mode in ('purchase', 'purchase_only') and
                purchase_waiting):
            return True
        if not data or data[0] != 1:
            _finish('F10 purchase was rejected - loop stopped', COLOR_ERROR)
            return True
        current_generation = generation
        purchase_waiting = False
        _cancel_timer()
        if mode == 'purchase_only':
            _queue('status', ('F10 purchase confirmed (%s/%s)' %
                              (purchase_total + 1, purchase_boxes), COLOR_SUCCESS))
            _purchase_boxes_opened(current_generation)
            return True
        _queue('status', ('F10 response received; checking inventory', COLOR_SUCCESS))
        _schedule(INVENTORY_SETTLE_MS, _check_purchased_box, current_generation)
    return True


def event_loop():
    with state_lock:
        updates = list(pending_ui)
        del pending_ui[:]
    for kind, value in updates:
        if kind == 'status':
            _set_status(value[0], value[1])
        elif kind == 'progress':
            _set_progress()
        elif kind == 'activity':
            _activity(value)


def discord_clicked():
    try:
        webbrowser.open(DISCORD_URL)
        _set_status('Opening Discord invite...', COLOR_SUCCESS)
    except Exception as error:
        log('[%s] Discord link error: %s' % (pName, error))
        _set_status('Could not open Discord invite', COLOR_ERROR)


def teleported():
    _refresh_pages(False)


def disconnected():
    if running:
        _stop('Disconnected - task stopped', COLOR_ERROR)


def finished():
    global running, generation, purchase_waiting, mode
    with state_lock:
        running, purchase_waiting, mode = False, False, None
        generation += 1
        _cancel_timer()


QtBind.append(gui, cmb_page, PAGE_ALL)
_refresh_pages(False)

log('[%s] Loaded - ⚜ Made By Silkbot' % pName)

# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k1 bSCmRIg-nwLn88JdQ-ewNV77UDWBoub1pEpKgFPz1dHelZmUz1OSxCI1uJz1YYVsqU6zjZA4032N1x77k0hirA
