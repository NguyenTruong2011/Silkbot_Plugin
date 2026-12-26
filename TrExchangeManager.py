# Name: TrExchangeManager
# Description: Automatically accepts exchange requests from trusted nearby players or optionally from all nearby guild members.
# Author: Silkbot
# Version: 1.4
#
# Silkbot edition of the phBot plugin 'FExchangeManager' (FExchangeManager.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it.
# 1.4 (S69, 2026-12-26): the settings save themselves 1 s after the last change, one file per character (no Save button).
# A list copied to another character reaches its running Silkbot by itself.
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrExchangeManager'

from phBot import *
import phBotChat
import QtBind

import json
import os
import re
import struct
import time
import webbrowser


pName = 'FExchangeManager'
pVersion = '1.3'  # S69 (2026-12-19): 1.1 buttons placed apart; 1.2 tick "Auto approve reply"; 1.3 texts in Vietnamese (user)
DISCORD_URL = ''

SERVER_GAME_PETITION_REQUEST = 0x3080
CLIENT_GAME_PETITION_RESPONSE = 0x3080
SERVER_EXCHANGE_STARTED = 0x3085
SERVER_EXCHANGE_REMOTE_CONFIRMED = 0x3086
SERVER_EXCHANGE_COMPLETED = 0x3087
SERVER_EXCHANGE_CANCELED = 0x3088
SERVER_INVENTORY_OPERATION_RESPONSE = 0xB034
SERVER_EXCHANGE_CONFIRM_RESPONSE = 0xB082
SERVER_EXCHANGE_APPROVE_RESPONSE = 0xB083
SERVER_EXCHANGE_EXIT_RESPONSE = 0xB084
CLIENT_INVENTORY_OPERATION = 0x7034
CLIENT_EXCHANGE_CONFIRM_REQUEST = 0x7082
CLIENT_EXCHANGE_APPROVE_REQUEST = 0x7083
CLIENT_EXCHANGE_CANCEL_REQUEST = 0x7084
EXCHANGE_PETITION_TYPE = 1
CHAT_PRIVATE = 2
EXCHANGE_ADD_ITEM = 4
MAX_EXCHANGE_ITEM_SLOTS = 12
COMMAND_TIMEOUT_SECONDS = 60.0
ACTION_DELAY_SECONDS = 0.65
ACTION_TIMEOUT_SECONDS = 5.0

COLOR_PRIMARY = '#5b57e0'
COLOR_TEXT = '#2b3038'
COLOR_MUTED = '#9aa0ac'
COLOR_SUCCESS = '#1f9d63'
COLOR_WARNING = '#c98a1a'
COLOR_ERROR = '#d93a4d'
OFFSCREEN_X = 3000

allowed_players = []
item_filters = []
list_mode = 'players'
copy_target_paths = []
pending_requester_uid = 0
pending_requester_name = ''
active_requester_uid = 0
active_requester_name = ''
command_sender = ''
command_item_name = ''
command_expires_at = 0.0
transfer_slots = []
awaiting_inventory_slot = -1
next_action_at = 0.0
action_deadline = 0.0
automatic_transfer = False
local_confirm_sent = False
local_confirmed = False
remote_confirmed = False
approve_sent = False
added_stack_count = 0
skipped_stack_count = 0
# S69 (2026-12-19, user): "Auto approve reply" - answer the trusted player's Confirm with our
# Confirm, then Approve, also when this character puts nothing into the window.
reply_active = False


def fixed_width_text(content, width):
    return (
        '<table width="{0}" cellspacing="0" cellpadding="0">'
        '<tr><td>{1}</td></tr></table>'
    ).format(width, content)


gui = QtBind.init(__name__, pName)
QtBind.createLabel(
    gui,
    u'<font color="%s" size="4"><b>⇄ %s</b></font>' %
    (COLOR_PRIMARY, pName),
    12,
    6
)
QtBind.createLabel(
    gui, '<font color="%s">v%s</font>' % (COLOR_MUTED, pVersion), 205, 12)
QtBind.createLabel(
    gui, u'<font color="%s"><b>⚜ Silkbot</b></font>' %
    COLOR_PRIMARY, 565, 11)
QtBind.createLineEdit(gui, '', 12, 30, 696, 1)

list_header_label = QtBind.createLabel(
    gui, fixed_width_text(
        '<font color="%s"><b>NGƯỜI CHƠI TIN CẬY</b></font>' % COLOR_PRIMARY,
        385),
    12, 43)
list_help_label = QtBind.createLabel(
    gui,
    fixed_width_text(
        '<font color="%s">Người trong danh sách ở gần luôn được nhận lời.</font>' %
        COLOR_MUTED, 385),
    12,
    63
)
player_input = QtBind.createLineEdit(gui, '', 12, 87, 210, 22)
btn_add = QtBind.createButton(gui, 'add_player_clicked', 'Thêm người', 228, 85)
btn_remove = QtBind.createButton(
    gui, 'remove_player_clicked', 'Xóa', 320, 85)
item_manual_input = QtBind.createLineEdit(gui, '', OFFSCREEN_X, 87, 245, 22)
inventory_combo = QtBind.createCombobox(gui, OFFSCREEN_X, 116, 220, 22)
btn_refresh_inventory = QtBind.createButton(
    gui, 'refresh_inventory_clicked', 'Làm mới', OFFSCREEN_X, 114)
btn_add_inventory = QtBind.createButton(
    gui, 'add_inventory_item_clicked', 'Thêm', OFFSCREEN_X, 114)
player_list = QtBind.createList(gui, 12, 116, 385, 115)
item_filter_list = QtBind.createList(gui, OFFSCREEN_X, 145, 385, 86)
btn_list_mode = QtBind.createButton(gui, 'list_mode_clicked', 'Đồ tự đưa', 12, 242)
btn_copy_mode = QtBind.createButton(
    gui, 'copy_mode_clicked', 'Chép sang NV khác', OFFSCREEN_X, 242)
copy_target_combo = QtBind.createCombobox(gui, OFFSCREEN_X, 87, 285, 22)
btn_copy_confirm = QtBind.createButton(
    gui, 'copy_filters_clicked', 'Chép', OFFSCREEN_X, 85)
accept_guild_checkbox = QtBind.createCheckBox(
    gui, 'accept_guild_changed', 'Nhận lời mọi người cùng guild ở gần', 12, 274)
reject_unauthorized_checkbox = QtBind.createCheckBox(
    gui, 'reject_unauthorized_changed', 'Từ chối người lạ', 252, 274)
auto_approve_checkbox = QtBind.createCheckBox(
    gui, 'auto_approve_changed', 'Tự Xác nhận + Đồng ý khi người kia xác nhận', 12, 298)

QtBind.createLineEdit(gui, '', 414, 43, 1, 242)
QtBind.createLabel(
    gui, '<font color="%s"><b>TRẠNG THÁI</b></font>' % COLOR_PRIMARY,
    432, 43)
QtBind.createLabel(gui, '<font color="%s"><b>Tình trạng</b></font>' % COLOR_MUTED,
                   432, 72)
state_label = QtBind.createLabel(
    gui,
    fixed_width_text(
        '<font color="%s"><b>SẴN SÀNG</b></font>' % COLOR_SUCCESS, 258),
    432,
    91
)
QtBind.createLabel(
    gui, '<font color="%s"><b>Người gửi gần nhất</b></font>' % COLOR_MUTED,
    432, 126)
requester_label = QtBind.createLabel(
    gui,
    fixed_width_text('<font color="%s">-</font>' % COLOR_TEXT, 258),
    432,
    145
)
QtBind.createLabel(
    gui, '<font color="%s"><b>Quyền</b></font>' % COLOR_MUTED,
    432, 180)
authorization_label = QtBind.createLabel(
    gui,
    fixed_width_text('<font color="%s">Chờ lời mời</font>' %
                     COLOR_MUTED, 258),
    432,
    199
)
status_label = QtBind.createLabel(
    gui,
    fixed_width_text('<font color="%s">Sẵn sàng</font>' % COLOR_MUTED, 258),
    432,
    250
)


def set_status(message, color=COLOR_MUTED):
    QtBind.setText(
        gui, status_label,
        fixed_width_text('<font color="%s">%s</font>' % (color, message), 258))


def set_state(message, color):
    QtBind.setText(
        gui, state_label,
        fixed_width_text('<font color="%s"><b>%s</b></font>' %
                         (color, message), 258))


def set_requester(name, authorization, color):
    QtBind.setText(
        gui, requester_label,
        fixed_width_text('<font color="%s">%s</font>' % (COLOR_TEXT, name), 258))
    QtBind.setText(
        gui, authorization_label,
        fixed_width_text('<font color="%s">%s</font>' %
                         (color, authorization), 258))


def normalize_name(value):
    return str(value).strip()


def refresh_player_list():
    QtBind.clear(gui, player_list)
    QtBind.clear(gui, item_filter_list)
    for value in allowed_players:
        QtBind.append(gui, player_list, value)
    for value in item_filters:
        QtBind.append(gui, item_filter_list, value)


def refresh_list_mode():
    if list_mode == 'players':
        QtBind.setText(
            gui, list_header_label,
            fixed_width_text(
                '<font color="%s"><b>NGƯỜI CHƠI TIN CẬY</b></font>' %
                COLOR_PRIMARY, 385))
        QtBind.setText(
            gui, list_help_label,
            fixed_width_text(
                '<font color="%s">Người trong danh sách ở gần luôn được nhận lời.</font>' %
                COLOR_MUTED, 385))
        QtBind.setText(gui, btn_add, 'Thêm người')
        QtBind.setText(gui, btn_remove, 'Xóa')
        QtBind.setText(gui, btn_list_mode, 'Đồ tự đưa')
        QtBind.move(gui, player_input, 12, 87)
        QtBind.move(gui, item_manual_input, OFFSCREEN_X, 87)
        QtBind.move(gui, inventory_combo, OFFSCREEN_X, 87)
        QtBind.move(gui, btn_refresh_inventory, OFFSCREEN_X, 85)
        QtBind.move(gui, btn_add_inventory, OFFSCREEN_X, 114)
        QtBind.move(gui, btn_add, 228, 85)
        QtBind.move(gui, btn_remove, 320, 85)
        QtBind.move(gui, btn_list_mode, 12, 242)
        QtBind.move(gui, player_list, 12, 116)
        QtBind.move(gui, item_filter_list, OFFSCREEN_X, 145)
        QtBind.move(gui, btn_copy_mode, OFFSCREEN_X, 242)
        QtBind.move(gui, copy_target_combo, OFFSCREEN_X, 87)
        QtBind.move(gui, btn_copy_confirm, OFFSCREEN_X, 85)
    elif list_mode == 'items':
        QtBind.setText(
            gui, list_header_label,
            fixed_width_text(
                '<font color="%s"><b>ĐỒ TỰ ĐƯA</b></font>' %
                COLOR_PRIMARY, 385))
        QtBind.setText(
            gui, list_help_label,
            fixed_width_text(
                '<font color="%s">Gõ tên món đồ hoặc chọn từ túi đồ.</font>' %
                COLOR_MUTED, 385))
        QtBind.setText(gui, btn_add, 'Thêm tên gõ')
        QtBind.setText(gui, btn_remove, 'Xóa')
        QtBind.setText(gui, btn_list_mode, 'Người chơi')
        QtBind.move(gui, player_input, OFFSCREEN_X, 87)
        QtBind.move(gui, item_manual_input, 12, 87)
        QtBind.move(gui, inventory_combo, 12, 116)
        QtBind.move(gui, btn_refresh_inventory, 240, 114)
        QtBind.move(gui, btn_add_inventory, 323, 114)
        QtBind.move(gui, btn_add, 265, 85)
        QtBind.move(gui, btn_list_mode, 12, 242)
        QtBind.move(gui, btn_remove, 95, 242)
        QtBind.move(gui, player_list, OFFSCREEN_X, 116)
        QtBind.move(gui, item_filter_list, 12, 145)
        QtBind.move(gui, btn_copy_mode, 178, 242)
        QtBind.move(gui, copy_target_combo, OFFSCREEN_X, 87)
        QtBind.move(gui, btn_copy_confirm, OFFSCREEN_X, 85)
        refresh_inventory_items()
    else:
        QtBind.setText(
            gui, list_header_label,
            fixed_width_text(
                '<font color="%s"><b>CHÉP DANH SÁCH ĐỒ</b></font>' %
                COLOR_PRIMARY, 385))
        QtBind.setText(
            gui, list_help_label,
            fixed_width_text(
                '<font color="%s">Chọn nhân vật nhận danh sách.</font>' %
                COLOR_MUTED, 385))
        QtBind.setText(gui, btn_list_mode, 'Quay lại')
        QtBind.move(gui, player_input, OFFSCREEN_X, 87)
        QtBind.move(gui, item_manual_input, OFFSCREEN_X, 87)
        QtBind.move(gui, inventory_combo, OFFSCREEN_X, 87)
        QtBind.move(gui, btn_refresh_inventory, OFFSCREEN_X, 85)
        QtBind.move(gui, btn_add_inventory, OFFSCREEN_X, 114)
        QtBind.move(gui, btn_add, OFFSCREEN_X, 85)
        QtBind.move(gui, btn_remove, OFFSCREEN_X, 85)
        QtBind.move(gui, player_list, OFFSCREEN_X, 116)
        QtBind.move(gui, item_filter_list, OFFSCREEN_X, 145)
        QtBind.move(gui, copy_target_combo, 12, 87)
        QtBind.move(gui, btn_copy_confirm, 307, 85)
        QtBind.move(gui, btn_copy_mode, OFFSCREEN_X, 242)
        refresh_copy_targets()
        return
    QtBind.clear(gui, player_input)
    refresh_player_list()


def get_config_path():
    character = get_character_data()
    if not character or not character.get('name'):
        return None
    folder = os.path.join(get_config_dir(), pName)
    identity = '%s_%s' % (
        character.get('server', 'UnknownServer'), character.get('name'))
    filename = re.sub(r'[<>:"/\\|?*]', '_', str(identity)) + '.json'
    return os.path.join(folder, filename)


def read_settings():
    return {
        'allowed_players': allowed_players,
        'item_filters': item_filters,
        'accept_guild_members': QtBind.isChecked(gui, accept_guild_checkbox),
        'reject_unauthorized': QtBind.isChecked(gui, reject_unauthorized_checkbox),
        'auto_approve_reply': QtBind.isChecked(gui, auto_approve_checkbox)
    }


def unique_names(values):
    names = []
    for value in values if isinstance(values, list) else []:
        name = normalize_name(value)
        if name and name.lower() not in [known.lower() for known in names]:
            names.append(name)
    return names


def show_settings(data):
    allowed_players[:] = unique_names(data.get('allowed_players'))
    item_filters[:] = unique_names(data.get('item_filters'))
    QtBind.setChecked(gui, accept_guild_checkbox, bool(data.get('accept_guild_members', False)))
    QtBind.setChecked(gui, reject_unauthorized_checkbox, bool(data.get('reject_unauthorized', False)))
    QtBind.setChecked(gui, auto_approve_checkbox, bool(data.get('auto_approve_reply', False)))
    refresh_list_mode()
    if data:
        set_status('Đã tải cài đặt', COLOR_SUCCESS)
    else:
        set_status('Nhân vật chưa có cài đặt', COLOR_MUTED)


def party_name_from_uid(player_uid):
    party = get_party() or {}
    for member in party.values():
        try:
            if int(member.get('player_id', 0)) == player_uid:
                return normalize_name(member.get('name', ''))
        except (TypeError, ValueError):
            continue
    return ''


def nearby_player_name_from_uid(player_uid):
    players = get_players() or {}
    player = players.get(str(player_uid))
    if player is None:
        player = players.get(player_uid)
    if isinstance(player, dict):
        return normalize_name(player.get('name', ''))
    return ''


def guild_contains_name(name):
    key = name.lower()
    guild = get_guild() or {}
    for member in guild.values():
        if normalize_name(member.get('name', '')).lower() == key:
            return True
    return False


def is_command_authorized(name):
    if is_allowed(name):
        return True
    return (QtBind.isChecked(gui, accept_guild_checkbox) and
            guild_contains_name(name))


def resolve_requester(player_uid):
    party_name = party_name_from_uid(player_uid)
    if party_name:
        return party_name

    nearby_name = nearby_player_name_from_uid(player_uid)
    return nearby_name


def is_allowed(name):
    key = name.lower()
    return any(value.lower() == key for value in allowed_players)


def add_player_clicked():
    if list_mode == 'players':
        value = normalize_name(QtBind.text(gui, player_input))
    else:
        value = normalize_name(QtBind.text(gui, item_manual_input))
    if not value:
        set_status('Nhập tên người chơi hoặc món đồ', COLOR_WARNING)
        return
    values = allowed_players if list_mode == 'players' else item_filters
    if any(existing.lower() == value.lower() for existing in values):
        set_status('Tên này đã có trong danh sách', COLOR_WARNING)
        return
    values.append(value)
    if list_mode == 'players':
        QtBind.clear(gui, player_input)
    else:
        QtBind.clear(gui, item_manual_input)
    refresh_player_list()
    set_status('Đã thêm %s' % value, COLOR_SUCCESS)


def remove_player_clicked():
    list_widget = player_list if list_mode == 'players' else item_filter_list
    index = QtBind.currentIndex(gui, list_widget)
    values = allowed_players if list_mode == 'players' else item_filters
    if index < 0 or index >= len(values):
        set_status('Chọn một dòng để xóa', COLOR_WARNING)
        return
    name = values.pop(index)
    refresh_player_list()
    set_status('Đã xóa %s' % name, COLOR_SUCCESS)


def list_mode_clicked():
    global list_mode
    if list_mode == 'players':
        list_mode = 'items'
    elif list_mode == 'items':
        list_mode = 'players'
    else:
        list_mode = 'items'
    refresh_list_mode()
    set_status('Đang sửa %s' %
               ('danh sách đồ tự đưa' if list_mode == 'items' else 'danh sách người tin cậy'),
               COLOR_MUTED)


def copy_mode_clicked():
    global list_mode
    list_mode = 'copy'
    refresh_list_mode()


def refresh_copy_targets():
    del copy_target_paths[:]
    QtBind.clear(gui, copy_target_combo)
    current_path = get_config_path()
    folder = os.path.join(get_config_dir(), pName)
    if not os.path.isdir(folder):
        set_status('Chưa có nhân vật nào lưu cài đặt', COLOR_WARNING)
        return
    current_normalized = os.path.normcase(os.path.abspath(current_path)) \
        if current_path else ''
    for filename in sorted(os.listdir(folder)):
        if not filename.lower().endswith('.json'):
            continue
        path = os.path.abspath(os.path.join(folder, filename))
        if os.path.normcase(path) == current_normalized:
            continue
        copy_target_paths.append(path)
        QtBind.append(gui, copy_target_combo, os.path.splitext(filename)[0])
    if copy_target_paths:
        set_status('Có %d nhân vật để chép sang' % len(copy_target_paths),
                   COLOR_SUCCESS)
    else:
        set_status('Không có nhân vật khác đã lưu cài đặt', COLOR_WARNING)


def copy_filters_clicked():
    index = QtBind.currentIndex(gui, copy_target_combo)
    if index < 0 or index >= len(copy_target_paths):
        set_status('Chọn nhân vật nhận danh sách', COLOR_WARNING)
        return
    target_path = copy_target_paths[index]
    try:
        with open(target_path, 'r') as config_file:
            target_data = json.load(config_file)
        if not isinstance(target_data, dict):
            raise ValueError('Target settings root must be an object')
        target_data['item_filters'] = list(item_filters)
        temp_path = target_path + '.tmp'
        with open(temp_path, 'w') as config_file:
            json.dump(target_data, config_file, indent=4, sort_keys=True)
        os.replace(temp_path, target_path)
        target_name = os.path.splitext(os.path.basename(target_path))[0]
        set_status('Đã chép danh sách đồ sang %s' % target_name, COLOR_SUCCESS)
        log('[%s] Copied %d item filter(s) to config [%s].' %
            (pName, len(item_filters), target_name))
    except (OSError, IOError, ValueError, TypeError) as error:
        set_status('Không chép được danh sách đồ', COLOR_ERROR)
        log('[%s] Item filter copy error: %s' % (pName, error))


def refresh_inventory_items():
    QtBind.clear(gui, inventory_combo)
    inventory = get_inventory() or {}
    items = inventory.get('items') or []
    size = min(int(inventory.get('size', len(items))), len(items))
    names = {}
    for slot in range(13, size):
        item = items[slot]
        if not item:
            continue
        name = normalize_name(item.get('name', ''))
        if name:
            names.setdefault(name.lower(), name)
    for key in sorted(names):
        QtBind.append(gui, inventory_combo, names[key])
    set_status('Đã đọc %d tên đồ trong túi' % len(names), COLOR_SUCCESS)


def refresh_inventory_clicked():
    refresh_inventory_items()


def add_inventory_item_clicked():
    value = normalize_name(QtBind.text(gui, inventory_combo))
    if not value:
        set_status('Chọn một món trong túi', COLOR_WARNING)
        return
    if any(existing.lower() == value.lower() for existing in item_filters):
        set_status('Món này đã có trong danh sách', COLOR_WARNING)
        return
    item_filters.append(value)
    refresh_player_list()
    set_status('Đã thêm %s' % value, COLOR_SUCCESS)


def accept_guild_changed(checked):
    if checked:
        set_status('Sẽ nhận lời người cùng guild ở gần', COLOR_SUCCESS)
    else:
        set_status('Không nhận lời theo guild', COLOR_MUTED)


def reject_unauthorized_changed(checked):
    if checked:
        set_status('Sẽ từ chối người lạ', COLOR_WARNING)
    else:
        set_status('Người lạ: để bạn tự trả lời', COLOR_MUTED)


def auto_approve_changed(checked):
    if checked:
        set_status('Sẽ tự Xác nhận và Đồng ý với người tin cậy', COLOR_SUCCESS)
    else:
        set_status('Xác nhận / Đồng ý: bạn tự bấm', COLOR_MUTED)


def discord_clicked():
    try:
        webbrowser.open(DISCORD_URL)
        set_status('Đang mở Discord...', COLOR_SUCCESS)
    except Exception as error:
        set_status('Không mở được Discord', COLOR_ERROR)
        log('[%s] Discord link error: %s' % (pName, error))


def send_private(player, message):
    try:
        phBotChat.Private(player, message)
    except Exception as error:
        log('[%s] Private message error: %s' % (pName, error))


def clear_command():
    global command_sender, command_item_name, command_expires_at
    command_sender = ''
    command_item_name = ''
    command_expires_at = 0.0


def clear_transfer_state():
    global pending_requester_name, active_requester_name
    global transfer_slots, awaiting_inventory_slot
    global next_action_at, action_deadline, automatic_transfer
    global local_confirm_sent, local_confirmed, remote_confirmed, approve_sent
    global added_stack_count, skipped_stack_count, reply_active
    pending_requester_name = ''
    active_requester_name = ''
    del transfer_slots[:]
    awaiting_inventory_slot = -1
    next_action_at = 0.0
    action_deadline = 0.0
    automatic_transfer = False
    local_confirm_sent = False
    local_confirmed = False
    remote_confirmed = False
    approve_sent = False
    added_stack_count = 0
    skipped_stack_count = 0
    reply_active = False


def reset_exchange_state(message='Ready'):
    global pending_requester_uid, active_requester_uid
    pending_requester_uid = 0
    active_requester_uid = 0
    clear_transfer_state()
    clear_command()
    set_state('SẴN SÀNG', COLOR_SUCCESS)
    set_status(message, COLOR_MUTED)


def cancel_automatic_exchange(reason):
    global automatic_transfer, awaiting_inventory_slot
    automatic_transfer = False
    awaiting_inventory_slot = -1
    inject_joymax(CLIENT_EXCHANGE_CANCEL_REQUEST, b'', False)
    set_state('ĐÃ HỦY CHUYỂN ĐỒ', COLOR_ERROR)
    set_status(reason, COLOR_ERROR)
    log('[%s] Automatic exchange cancelled: %s' % (pName, reason))
    if active_requester_name:
        send_private(active_requester_name, 'Đã hủy trao đổi: %s' % reason)
    clear_command()


def matching_inventory_slots(item_names):
    inventory = get_inventory() or {}
    items = inventory.get('items') or []
    size = min(int(inventory.get('size', len(items))), len(items))
    wanted = set(name.lower() for name in item_names)
    result = []
    for slot in range(13, size):
        item = items[slot]
        if item and normalize_name(item.get('name', '')).lower() in wanted:
            result.append(slot)
    return result


def prepare_automatic_transfer(requested_items, cancel_if_empty):
    global automatic_transfer, transfer_slots, next_action_at
    global added_stack_count, skipped_stack_count
    slots = matching_inventory_slots(requested_items)
    if not slots:
        missing = ', '.join(requested_items)
        if cancel_if_empty:
            cancel_automatic_exchange('Không có món: %s' % missing)
        else:
            set_state('ĐANG TRAO ĐỔI', COLOR_SUCCESS)
            set_status('Trong túi không có món nào trong danh sách', COLOR_WARNING)
            log('[%s] No inventory items matched configured filters.' % pName)
        return
    added_stack_count = 0
    skipped_stack_count = max(0, len(slots) - MAX_EXCHANGE_ITEM_SLOTS)
    transfer_slots[:] = slots[:MAX_EXCHANGE_ITEM_SLOTS]
    automatic_transfer = True
    next_action_at = time.time() + ACTION_DELAY_SECONDS
    set_state('ĐANG BỎ ĐỒ', COLOR_WARNING)
    display_items = ', '.join(requested_items)
    set_status('Chờ bỏ %d ô đồ' % len(transfer_slots),
               COLOR_WARNING)
    log('[%s] Queued %d inventory item slot(s) matching [%s] for %s; %d remain '
        'beyond the 12-item exchange window.' %
        (pName, len(transfer_slots), display_items,
         active_requester_name, skipped_stack_count))


def continue_with_added_stacks(reason):
    global awaiting_inventory_slot, action_deadline, next_action_at
    global skipped_stack_count
    remaining = len(transfer_slots)
    if remaining:
        del transfer_slots[:]
        skipped_stack_count += remaining
    awaiting_inventory_slot = -1
    action_deadline = 0.0
    next_action_at = time.time() + ACTION_DELAY_SECONDS
    set_state('CHUYỂN MỘT PHẦN', COLOR_WARNING)
    set_status('Đã bỏ %d ô đồ; tiếp tục trao đổi' % added_stack_count,
               COLOR_WARNING)
    log('[%s] %s; continuing with %d successfully added item slot(s).' %
        (pName, reason, added_stack_count))


def reply_wanted():
    # The window was opened with a trusted player (active_requester_uid is only set
    # for an authorized request) and this character is not adding items itself.
    return (active_requester_uid and not automatic_transfer and
            QtBind.isChecked(gui, auto_approve_checkbox))


def maybe_send_reply_confirm():
    global reply_active, local_confirm_sent, action_deadline
    if not reply_wanted() or not remote_confirmed or local_confirm_sent:
        return
    # Only after the other player confirmed: its items are fixed from then on.
    inject_joymax(CLIENT_EXCHANGE_CONFIRM_REQUEST, b'', False)
    reply_active = True
    local_confirm_sent = True
    action_deadline = time.time() + ACTION_TIMEOUT_SECONDS
    set_state('ĐANG XÁC NHẬN', COLOR_WARNING)
    set_status('%s đã xác nhận; đang xác nhận' % active_requester_name, COLOR_WARNING)
    log('[%s] Auto approve reply: %s confirmed, sending Confirm.' %
        (pName, active_requester_name))


def maybe_send_approve():
    global approve_sent, action_deadline
    if ((automatic_transfer or reply_active) and local_confirmed and
            remote_confirmed and not approve_sent):
        inject_joymax(CLIENT_EXCHANGE_APPROVE_REQUEST, b'', False)
        approve_sent = True
        action_deadline = time.time() + ACTION_TIMEOUT_SECONDS
        set_state('ĐANG ĐỒNG Ý', COLOR_WARNING)
        set_status('Hai bên đã xác nhận; đang đồng ý', COLOR_WARNING)
        if reply_active:
            log('[%s] Auto approve reply: sending Approve.' % pName)


def handle_chat(t, player, msg):
    global command_sender, command_item_name, command_expires_at
    if t != CHAT_PRIVATE or not player or not msg:
        return
    text = normalize_name(msg)
    command_match = re.match(r'^EXC\s+(.+)$', text, re.IGNORECASE)
    if not command_match:
        return
    item_name = command_match.group(1).strip()
    sender = normalize_name(player)
    if not item_name:
        send_private(sender, 'Cách dùng: EXC <tên món đồ>')
        return
    if not is_command_authorized(sender):
        log('[%s] Ignored unauthorized EXC command from %s.' % (pName, sender))
        send_private(sender, 'Lệnh trao đổi bị từ chối: bạn không có trong danh sách.')
        return
    if active_requester_uid:
        if sender.lower() != active_requester_name.lower():
            send_private(sender, 'Đang bận: đang trao đổi với người khác.')
            return
        if automatic_transfer or local_confirm_sent:
            send_private(sender, 'Đang bận: đã bắt đầu chuyển đồ.')
            return
        command_sender = sender
        command_item_name = item_name
        command_expires_at = time.time() + COMMAND_TIMEOUT_SECONDS
        prepare_automatic_transfer([item_name], True)
        send_private(sender, 'Đang bỏ %s vào cửa sổ trao đổi.' % item_name)
        return
    if pending_requester_uid:
        send_private(sender, 'Đang bận: đang có trao đổi khác.')
        return
    command_sender = sender
    command_item_name = item_name
    command_expires_at = time.time() + COMMAND_TIMEOUT_SECONDS
    set_state('LỆNH SẴN SÀNG', COLOR_SUCCESS)
    set_status('Chờ %s gửi trao đổi' % sender, COLOR_WARNING)
    log('[%s] EXC command accepted from %s for item [%s].' %
        (pName, sender, item_name))
    send_private(sender, 'Đã sẵn sàng đưa %s. Hãy gửi trao đổi.' % item_name)


def event_loop():
    global command_expires_at, awaiting_inventory_slot
    global action_deadline, next_action_at, local_confirm_sent
    autosave.tick()
    now = time.time()
    if command_expires_at and now >= command_expires_at and not automatic_transfer:
        expired_sender = command_sender
        clear_command()
        set_state('SẴN SÀNG', COLOR_SUCCESS)
        set_status('Lệnh EXC đã hết hạn', COLOR_WARNING)
        if expired_sender:
            send_private(expired_sender, 'Lệnh trao đổi đã hết hạn.')

    if reply_active and not automatic_transfer:
        # No answer to our Confirm / Approve: give up quietly, the player can finish by hand.
        if action_deadline and now >= action_deadline:
            reply_timed_out()
        return
    if not automatic_transfer:
        return
    if awaiting_inventory_slot >= 0:
        if action_deadline and now >= action_deadline:
            cancel_automatic_exchange('Quá lâu khi bỏ đồ')
        return
    if local_confirm_sent and not local_confirmed:
        if action_deadline and now >= action_deadline:
            cancel_automatic_exchange('Quá lâu khi xác nhận')
        return
    if approve_sent:
        if action_deadline and now >= action_deadline:
            cancel_automatic_exchange('Quá lâu khi đồng ý')
        return
    if next_action_at and now < next_action_at:
        return
    if transfer_slots:
        slot = transfer_slots[0]
        inject_joymax(
            CLIENT_INVENTORY_OPERATION,
            struct.pack('BB', EXCHANGE_ADD_ITEM, slot),
            False
        )
        awaiting_inventory_slot = slot
        action_deadline = now + ACTION_TIMEOUT_SECONDS
        next_action_at = 0.0
        set_status('Đang bỏ ô túi %d' % slot, COLOR_WARNING)
        return
    if not local_confirm_sent:
        inject_joymax(CLIENT_EXCHANGE_CONFIRM_REQUEST, b'', False)
        local_confirm_sent = True
        action_deadline = now + ACTION_TIMEOUT_SECONDS
        set_state('ĐANG XÁC NHẬN', COLOR_WARNING)
        set_status('Đã bỏ đủ đồ; đang xác nhận', COLOR_WARNING)


def reply_timed_out():
    global reply_active, action_deadline
    reply_active = False
    action_deadline = 0.0
    set_state('ĐANG TRAO ĐỔI', COLOR_WARNING)
    set_status('Server không trả lời; bạn tự bấm tiếp', COLOR_WARNING)
    log('[%s] Auto approve reply: no answer within %d s, left to the player.' %
        (pName, int(ACTION_TIMEOUT_SECONDS)))


def handle_unauthorized_request(log_message):
    if QtBind.isChecked(gui, reject_unauthorized_checkbox):
        inject_joymax(CLIENT_GAME_PETITION_RESPONSE, b'\x01\x00', False)
        set_state('ĐÃ TỪ CHỐI', COLOR_ERROR)
        set_status('Đã từ chối trao đổi của người lạ', COLOR_ERROR)
        log('[%s] Rejected exchange request: %s' % (pName, log_message))
        return False

    set_status('Lời mời trao đổi: để bạn tự trả lời', COLOR_WARNING)
    log('[%s] Exchange request left for manual handling: %s' %
        (pName, log_message))
    return True


def joined_game():
    autosave.enter()


def teleported():
    reset_exchange_state('Sẵn sàng nhận trao đổi')


def disconnected():
    reset_exchange_state('Chờ kết nối')
    set_state('MẤT KẾT NỐI', COLOR_MUTED)


def handle_joymax(opcode, data):
    global pending_requester_uid, pending_requester_name
    global active_requester_uid, active_requester_name
    global awaiting_inventory_slot, next_action_at, action_deadline
    global local_confirmed, remote_confirmed
    global added_stack_count
    global command_sender, command_item_name, command_expires_at

    if opcode == SERVER_GAME_PETITION_REQUEST:
        if len(data) < 5 or data[0] != EXCHANGE_PETITION_TYPE:
            return True

        pending_requester_uid = 0
        pending_requester_name = ''
        requester_uid = struct.unpack_from('<I', data, 1)[0]
        requester_name = resolve_requester(requester_uid)
        if not requester_name:
            set_requester('UID %u' % requester_uid,
                          'Không thấy tên người chơi ở gần', COLOR_WARNING)
            return handle_unauthorized_request(
                'UID %u could not be resolved' % requester_uid)

        authorization = ''
        if is_allowed(requester_name):
            authorization = 'Người tin cậy'
        elif (QtBind.isChecked(gui, accept_guild_checkbox) and
              guild_contains_name(requester_name)):
            authorization = 'Cùng guild (đã bật)'

        if not authorization:
            set_requester(requester_name, 'Không có quyền', COLOR_WARNING)
            return handle_unauthorized_request(
                '%s is not authorized' % requester_name)

        pending_requester_uid = requester_uid
        pending_requester_name = requester_name
        inject_joymax(CLIENT_GAME_PETITION_RESPONSE, b'\x01\x01', False)
        set_requester(requester_name, authorization, COLOR_SUCCESS)
        set_state('ĐANG NHẬN LỜI', COLOR_WARNING)
        set_status('Đang nhận lời trao đổi với %s' % requester_name, COLOR_SUCCESS)
        log('[%s] Auto-accepted exchange request from %s (UID %u).' %
            (pName, requester_name, requester_uid))

    elif opcode == SERVER_EXCHANGE_STARTED:
        if len(data) >= 4:
            requester_uid = struct.unpack_from('<I', data, 0)[0]
            if pending_requester_uid and requester_uid == pending_requester_uid:
                active_requester_uid = requester_uid
                active_requester_name = pending_requester_name
                pending_requester_uid = 0
                pending_requester_name = ''
                set_state('ĐANG TRAO ĐỔI', COLOR_SUCCESS)
                set_status('Đã mở trao đổi với người tin cậy', COLOR_SUCCESS)
                if (command_sender and
                        command_sender.lower() == active_requester_name.lower() and
                        time.time() < command_expires_at):
                    prepare_automatic_transfer([command_item_name], True)
                elif item_filters:
                    command_sender = active_requester_name
                    command_item_name = ', '.join(item_filters)
                    command_expires_at = 0.0
                    prepare_automatic_transfer(list(item_filters), False)

    elif opcode == SERVER_INVENTORY_OPERATION_RESPONSE:
        if automatic_transfer and awaiting_inventory_slot >= 0:
            if (len(data) >= 4 and data[0] == 1 and
                    data[1] == EXCHANGE_ADD_ITEM and
                    data[2] == awaiting_inventory_slot):
                completed_slot = transfer_slots.pop(0)
                added_stack_count += 1
                awaiting_inventory_slot = -1
                action_deadline = 0.0
                next_action_at = time.time() + ACTION_DELAY_SECONDS
                log('[%s] Added inventory slot %d to exchange slot %d.' %
                    (pName, completed_slot, data[3]))
            elif data and data[0] == 2:
                if added_stack_count:
                    continue_with_added_stacks(
                        'Túi người nhận không nhận thêm đồ')
                else:
                    cancel_automatic_exchange(
                        'Đồ bị từ chối; có thể túi người nhận đã đầy')

    elif opcode == SERVER_EXCHANGE_CONFIRM_RESPONSE:
        if (automatic_transfer or reply_active) and data and data[0] == 1:
            local_confirmed = True
            action_deadline = 0.0
            set_state('CHỜ NGƯỜI KIA', COLOR_WARNING)
            set_status('Chờ người kia xác nhận', COLOR_WARNING)
            maybe_send_approve()

    elif opcode == SERVER_EXCHANGE_REMOTE_CONFIRMED:
        if automatic_transfer:
            remote_confirmed = True
            maybe_send_approve()
        elif reply_wanted():
            remote_confirmed = True
            maybe_send_reply_confirm()

    elif opcode == SERVER_EXCHANGE_APPROVE_RESPONSE:
        if (automatic_transfer or reply_active) and data and data[0] == 1:
            action_deadline = 0.0
            set_state('ĐÃ ĐỒNG Ý', COLOR_SUCCESS)
            set_status('Chờ trao đổi xong', COLOR_SUCCESS)

    elif opcode == SERVER_EXCHANGE_COMPLETED:
        completed_player = active_requester_name
        completed_item = command_item_name
        completed_stacks = added_stack_count
        remaining_stacks = skipped_stack_count
        reset_exchange_state('Trao đổi xong')
        if completed_player and completed_item:
            message = 'Trao đổi xong: %s (%d ô đồ)' % (
                completed_item, completed_stacks)
            if remaining_stacks:
                message += '; còn %d ô đồ' % remaining_stacks
            send_private(completed_player, message)

    elif opcode == SERVER_EXCHANGE_CANCELED:
        reset_exchange_state('Đã hủy trao đổi')

    elif opcode == SERVER_EXCHANGE_EXIT_RESPONSE:
        if data and data[0] in (1, 2):
            reset_exchange_state('Đã đóng trao đổi')

    return True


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
# silkbot-seal: k1 JjC889U81uLdR8sNrbgvF_K9rXt_p6N_V8ygauUgq1344ZXGFwPuZYUCCCdLg7-AjWVaeFedmgqXJ0Fw6qPcsg
