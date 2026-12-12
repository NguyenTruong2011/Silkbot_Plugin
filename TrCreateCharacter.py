# Name: TrCreateCharacter
# Description: Fills the free character slots of an account and enters every new character once (x2 EXP after 12 h)
# Author: Silkbot
# Version: 1.0
#
# Silkbot plugin (2026-11-17, user). The character creation is TrAcademy's (JellyBitz's xAcademy): check the name
# (0x7007 04), create (0x7007 01), ask for the list (0x7007 02), read VTC's list (0xB007, iSRO layout).
# The user's rules:
#   - one config "Sample" for every account started without a character; changes in the window only count after
#     Save. The number goes up by 1 by itself after every name used (created or taken) and only the number is
#     written then (several bots at once share it under a lock file).
#   - name = prefix + number (at least 2 digits) + suffix (optional); more than 12 characters = an error; a taken
#     name = the next number, at most 20 tries, then stop and say so. Race CH or EU.
#   - only the free slots are filled; then every character the plugin created is entered ONCE: 10 s in the game,
#     a return scroll, then the connection is closed and the bot's normal relog brings the next one (no Restart).
#     Characters the plugin did not create are never touched.
#   - all entered: the bot is closed for good, no new login (the player looks after 12 h).
# What was created / entered is kept per game account in state_<account>.json.
# Silkbot itself enters the first character when no character is given (even with "Auto select character" off):
# while the plugin is on, it turns that choice off for the profile (see _stop_silkbot_pick).

__silkbot_name__ = 'TrCreateCharacter'

from phBot import *
import QtBind
import struct
import json
import os
import re
import time

pName = 'TrCreateCharacter'
pVersion = '1.0'

MAX_SLOTS = 4
MAX_NAME = 12
MAX_TRIES = 20          # names tried in one login (taken or refused)
TRY_GAP = 1.0           # seconds between two name checks
LIST_AFTER_CREATE = 2.5 # seconds after a creation before the list is asked again
IN_GAME_WAIT = 10.0     # seconds in the game before the return scroll
TELEPORT_WAIT = 30.0    # seconds the return scroll may take
SELECT_WAIT = 90.0      # seconds from the selection to the character data
MAX_SELECTS = 3         # selections of one character that never reached the game: it is left out
CONFIG_NAME = 'Sample'

DEFAULTS = {"Enabled": False, "Prefix": "", "Number": 1, "Digits": 2, "Suffix": "", "Race": "CH"}

# ______________________________ Pure rules (tested without Silkbot) ______________________________ #

_NAME_PART = re.compile(r'^[A-Za-z0-9]*$')


def make_name(prefix, number, digits, suffix):
	return str(prefix) + str(int(number)).zfill(max(2, int(digits))) + str(suffix)


def config_error(cfg):
	"""'' when the saved settings can make a name, else what is wrong (for the log and the window)."""
	prefix = str(cfg.get("Prefix", ""))
	suffix = str(cfg.get("Suffix", ""))
	if not prefix:
		return "the prefix is empty"
	if not _NAME_PART.match(prefix) or not _NAME_PART.match(suffix):
		return "prefix and suffix may only have letters A-Z and digits"
	try:
		digits = int(cfg.get("Digits", 2))
		number = int(cfg.get("Number", 1))
	except Exception:
		return "number / digits are not numbers"
	if digits < 2:
		return "at least 2 digits"
	name = make_name(prefix, number, digits, suffix)
	if len(name) > MAX_NAME:
		return "the name " + name + " is longer than " + str(MAX_NAME) + " characters"
	return ""


def decide(chars, state):
	"""What to do at the selection screen: ('create', None) / ('enter', name) / ('finish', why)."""
	names = [c['name'] for c in chars]
	created = state.get("created", [])
	entered = state.get("entered", [])
	selects = state.get("selects", {})
	if len(chars) < MAX_SLOTS and not state.get("stop_create"):
		return ('create', None)
	for c in chars:
		n = c['name']
		if n in created and n not in entered and not c.get('is_deleting') and selects.get(n, 0) < MAX_SELECTS:
			return ('enter', n)
	if any(n in created for n in names):
		return ('finish', "every character this plugin created was entered once")
	return ('finish', "no free character slot and no character created by this plugin")


def parse_list(data):
	"""0xB007 02 (VTC = iSRO layout) -> list of {'name', 'level', 'is_deleting'}; TrAcademy's reader."""
	index = 2
	chars = []
	n = data[index]
	index += 1
	for i in range(n):
		c = {}
		index += 4 # model id
		length = struct.unpack_from('<H', data, index)[0]
		index += 2
		c['name'] = struct.unpack_from('<' + str(length) + 's', data, index)[0].decode('cp1252')
		index += length
		index += 2 + struct.unpack_from('<H', data, index)[0] # iSRO: second name
		index += 1 # scale
		c['level'] = data[index]
		index += 1
		index += 8 + 2 + 2 + 2 # exp, str, int, stat points
		index += 4 # iSRO
		index += 4 + 4 # hp, mp
		index += 2 # iSRO
		c['is_deleting'] = data[index]
		index += 1
		index += 4 # iSRO
		if c['is_deleting']:
			index += 4 # minutes left
		index += 1 # guild member class
		if data[index]:
			index += 1
			index += 2 + struct.unpack_from('<H', data, index)[0] # guild name
		else:
			index += 1
		index += 1 # academy member class
		count = data[index]
		index += 1 + count * 5 # items
		count = data[index]
		index += 1 + count * 5 # avatars
		chars.append(c)
	return chars

# ______________________________ Files ______________________________ #


def _dir():
	path = get_config_dir() + pName + os.sep
	if not os.path.exists(path):
		os.makedirs(path)
	return path


def _read_json(path, default):
	try:
		with open(path, 'r', encoding='utf-8') as f:
			return json.load(f)
	except Exception:
		return default


def _write_json(path, data):
	tmp = path + '.tmp'
	with open(tmp, 'w', encoding='utf-8') as f:
		json.dump(data, f, indent=2)
	os.replace(tmp, path)


def load_config():
	cfg = dict(DEFAULTS)
	cfg.update(_read_json(_dir() + CONFIG_NAME + '.json', {}))
	return cfg


class _Lock:
	"""A lock file next to the config: several bots of one PC take numbers from one Sample."""

	def __init__(self, path):
		self.path = path
		self.fd = None

	def __enter__(self):
		deadline = time.time() + 5
		while True:
			try:
				self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
				return self
			except FileExistsError:
				try:
					if time.time() - os.path.getmtime(self.path) > 30:
						os.remove(self.path) # left by a bot that died
						continue
				except Exception:
					pass
				if time.time() > deadline:
					return self # go on without it rather than stop the account
				time.sleep(0.05)

	def __exit__(self, *args):
		if self.fd is not None:
			os.close(self.fd)
			try:
				os.remove(self.path)
			except Exception:
				pass


def take_number():
	"""The next name from the saved Sample; its number + 1 is written at once (nothing else of the file)."""
	path = _dir() + CONFIG_NAME + '.json'
	with _Lock(path + '.lock'):
		saved = _read_json(path, {})
		cfg = dict(DEFAULTS)
		cfg.update(saved)
		error = config_error(cfg)
		if error:
			return None, error
		number = int(cfg["Number"])
		saved["Number"] = number + 1
		_write_json(path, saved)
	_show_number(number + 1)
	return make_name(cfg["Prefix"], number, cfg["Digits"], cfg["Suffix"]), ""


def _account():
	"""The game account the bot logs in with (-a of the Manager's command line)."""
	args = get_command_line_args()
	for i in range(1, len(args)):
		a = args[i].strip('"')
		if a.lower() in ("-a", "--account") and i + 1 < len(args):
			return args[i + 1].strip('"').strip()
	return ""


def _state_path():
	account = re.sub(r'[^A-Za-z0-9_.-]', '_', _account())
	return _dir() + 'state_' + account + '.json' if account else ""


def load_state():
	path = _state_path()
	state = _read_json(path, {}) if path else {}
	state.setdefault("created", [])
	state.setdefault("entered", [])
	state.setdefault("selects", {})
	return state


def save_state(state):
	path = _state_path()
	if path:
		_write_json(path, state)

# ______________________________ Window ______________________________ #

gui = QtBind.init(__name__, pName)
_x = 10
cbxEnabled = QtBind.createCheckBox(gui, 'cbx_changed', 'Enabled (fill the free slots, enter each new character once)', _x, 10)
QtBind.createLabel(gui, 'Prefix', _x, 44)
tbxPrefix = QtBind.createLineEdit(gui, '', _x + 70, 41, 110, 19)
QtBind.createLabel(gui, 'Number', _x, 70)
tbxNumber = QtBind.createLineEdit(gui, '1', _x + 70, 67, 60, 19, numeric=True)
QtBind.createLabel(gui, 'Digits', _x + 140, 70)
tbxDigits = QtBind.createLineEdit(gui, '2', _x + 190, 67, 40, 19, numeric=True)
QtBind.createLabel(gui, 'Suffix', _x, 96)
tbxSuffix = QtBind.createLineEdit(gui, '', _x + 70, 93, 110, 19)
QtBind.createLabel(gui, 'Race', _x, 122)
cmbxRace = QtBind.createCombobox(gui, _x + 70, 119, 60, 19)
QtBind.append(gui, cmbxRace, 'CH')
QtBind.append(gui, cmbxRace, 'EU')
lblNext = QtBind.createLabel(gui, 'Next name: -', _x, 152)
btnSave = QtBind.createButton(gui, 'btnSave_clicked', '  Save  ', _x, 178)
lblSaved = QtBind.createLabel(gui, 'Config: ' + CONFIG_NAME + ' (used by every account started without a character)', _x + 90, 182)

QtBind.setToolTip(gui, tbxPrefix, 'Letters A-Z and digits. The name is prefix + number + suffix, at most 12 characters.')
QtBind.setToolTip(gui, tbxNumber, 'The next number. It goes up by 1 by itself after every name used.')
QtBind.setToolTip(gui, tbxDigits, 'At least 2: 2 = 01, 02 ...')
QtBind.setToolTip(gui, tbxSuffix, 'Optional.')
QtBind.setToolTip(gui, btnSave, 'Changes count only after Save. In the Manager: Character empty, Auto select character off.')


def cbx_changed(checked):
	pass


def _gui_config():
	cfg = dict(DEFAULTS)
	cfg["Enabled"] = QtBind.isChecked(gui, cbxEnabled)
	cfg["Prefix"] = QtBind.text(gui, tbxPrefix).strip()
	cfg["Suffix"] = QtBind.text(gui, tbxSuffix).strip()
	cfg["Race"] = 'EU' if QtBind.text(gui, cmbxRace) == 'EU' else 'CH'
	try:
		cfg["Number"] = int(QtBind.text(gui, tbxNumber) or 1)
		cfg["Digits"] = int(QtBind.text(gui, tbxDigits) or 2)
	except Exception:
		pass
	return cfg


def _show_config(cfg):
	QtBind.setChecked(gui, cbxEnabled, bool(cfg["Enabled"]))
	QtBind.setText(gui, tbxPrefix, str(cfg["Prefix"]))
	QtBind.setText(gui, tbxNumber, str(cfg["Number"]))
	QtBind.setText(gui, tbxDigits, str(cfg["Digits"]))
	QtBind.setText(gui, tbxSuffix, str(cfg["Suffix"]))
	QtBind.setIndex(gui, cmbxRace, 1 if cfg["Race"] == 'EU' else 0)


def _show_number(number):
	try:
		QtBind.setText(gui, tbxNumber, str(number))
	except Exception:
		pass


def btnSave_clicked():
	cfg = _gui_config()
	error = config_error(cfg)
	if error:
		log("Plugin: [" + pName + "] Not saved: " + error + ".")
		return
	path = _dir() + CONFIG_NAME + '.json'
	with _Lock(path + '.lock'):
		_write_json(path, cfg)
	if cfg["Enabled"]:
		_stop_silkbot_pick()
	log("Plugin: [" + pName + "] Config " + CONFIG_NAME + " saved (next name " + make_name(cfg["Prefix"], cfg["Number"], cfg["Digits"], cfg["Suffix"]) + ").")


_preview = [None]


def _refresh_preview():
	cfg = _gui_config()
	error = config_error(cfg)
	text = 'Next name: ' + (make_name(cfg["Prefix"], cfg["Number"], cfg["Digits"], cfg["Suffix"]) if not error else '- (' + error + ')')
	if text != _preview[0]:
		_preview[0] = text
		QtBind.setText(gui, lblNext, text)

# ______________________________ Work ______________________________ #

_run = {
	"phase": "",       # "" / "check" / "create" / "select" / "ingame" / "scroll" / "done"
	"name": "",        # the name being checked / created / entered
	"tries": 0,        # names tried in this login
	"due": 0.0,        # when the next timed step runs
	"next": None,      # that step
	"warned": set(),
}


def _log(text):
	log("Plugin: [" + pName + "] " + text)


def _warn_once(key, text):
	if key not in _run["warned"]:
		_run["warned"].add(key)
		_log(text)


def _later(seconds, step):
	_run["due"] = time.time() + seconds
	_run["next"] = step


def _core():
	import sys
	import importlib
	import clr  # noqa: F401
	saved = sys.modules.pop("RSBot", None)
	try:
		return importlib.import_module("RSBot.Core")
	finally:
		if saved is not None:
			sys.modules["RSBot"] = saved


_PICK_KEYS = ("RSBot.General.CharacterAutoSelectFirst", "RSBot.General.CharacterAutoSelectHigher")


def _stop_silkbot_pick():
	"""Silkbot enters the first (or highest) character by itself when the Manager gives no character, even with
	"Auto select character" off (its character list handler only looks at these two keys; seen 2026-11-17 10:18:
	it entered the plugin's first new character). While this plugin is on, only the plugin picks: both keys off for
	this profile."""
	try:
		from System import Boolean, String
		core = _core()
		changed = []
		for key in _PICK_KEYS:
			if core.GlobalConfig.Exists(key) and str(core.GlobalConfig.Get[String](key, String("false"))).lower() == "true":
				core.GlobalConfig.Set[Boolean](key, Boolean(False))
				changed.append(key.split(".")[-1])
		if changed:
			_log("Silkbot's own character choice turned off for this profile (" + ", ".join(changed) + "): the plugin picks the character.")
		return True
	except Exception as ex:
		_log("Could not turn Silkbot's own character choice off: " + str(ex) + ". Nothing is done.")
		return False


def _launch_character():
	args = get_command_line_args()
	for i in range(1, len(args)):
		a = args[i].strip('"')
		if a.lower() in ("-c", "--character") and i + 1 < len(args):
			return args[i + 1].strip('"').strip()
	return ""


def _ask_list():
	inject_joymax(0x7007, b'\x02', False)


def _check_next_name():
	if _run["tries"] >= MAX_TRIES:
		state = load_state()
		state["stop_create"] = True
		save_state(state)
		_log("Stopped: " + str(MAX_TRIES) + " names tried in this login, none could be created. The characters already created are entered now.")
		_run["phase"] = ""
		_ask_list()
		return
	name, error = take_number()
	if not name:
		_warn_once("cfg", "Nothing is created: " + error + " (window, then Save).")
		_run["phase"] = ""
		return
	_run["tries"] += 1
	_run["name"] = name
	_run["phase"] = "check"
	_log("Checking the name " + name + " (" + str(_run["tries"]) + "/" + str(MAX_TRIES) + ").")
	p = b'\x04' + struct.pack('<H', len(name)) + name.encode('ascii')
	inject_joymax(0x7007, p, False)


def _create(name):
	race = load_config().get("Race", "CH")
	if race == 'EU':
		codes = ['CHAR_EU_MAN_NOBLE', 'ITEM_EU_M_HEAVY_01_BA_A_DEF', 'ITEM_EU_M_HEAVY_01_LA_A_DEF', 'ITEM_EU_M_HEAVY_01_FA_A_DEF', 'ITEM_EU_SWORD_01_A_DEF']
	else:
		codes = ['CHAR_CH_MAN_ADVENTURER', 'ITEM_CH_M_HEAVY_01_BA_A_DEF', 'ITEM_CH_M_HEAVY_01_LA_A_DEF', 'ITEM_CH_M_HEAVY_01_FA_A_DEF', 'ITEM_CH_SWORD_01_A_DEF']
	model = get_monster_string(codes[0])
	items = [get_item_string(c) for c in codes[1:]]
	if not model or not all(items):
		_log("Error: the game data has no " + race + " starting model / items; nothing is created.")
		_run["phase"] = ""
		return
	_run["phase"] = "create"
	_log("Creating " + name + " (" + race + ").")
	p = b'\x01' + struct.pack('<H', len(name)) + name.encode('ascii') + struct.pack('<I', model['model']) + struct.pack('<B', 0)
	for item in items:
		p += struct.pack('<I', item['model'])
	inject_joymax(0x7007, p, False)


def _on_list(chars):
	if _run["phase"] in ("wait", "check", "create", "select", "ingame", "scroll", "done"):
		return # a list asked by somebody else while a step runs
	if not _state_path():
		_warn_once("account", "The game account is not known (no -a on the command line): nothing is done.")
		return
	if _launch_character():
		_warn_once("character", "The bot was started for the character " + _launch_character() + ": nothing is done (Manager: leave Character empty).")
		return
	if not _stop_silkbot_pick():
		return
	state = load_state()
	what, arg = decide(chars, state)
	_log("Character list: " + str(len(chars)) + " of " + str(MAX_SLOTS) + " (" + ", ".join(c['name'] for c in chars) + ") -> " + what + (" " + arg if arg else "") + ".")
	if what == 'create':
		_run["phase"] = "wait"
		_later(TRY_GAP, _check_next_name)
	elif what == 'enter':
		state["selects"][arg] = state["selects"].get(arg, 0) + 1
		save_state(state)
		_run["phase"] = "select"
		_run["name"] = arg
		_run["due"] = time.time() + SELECT_WAIT
		_run["next"] = _select_timeout
		_log("Entering " + arg + " (attempt " + str(state["selects"][arg]) + "/" + str(MAX_SELECTS) + ").")
		select_character(arg)
	else:
		_run["phase"] = "done"
		_log("Done: " + arg + ". Silkbot is closed now, no new login.")
		_later(3.0, lambda: terminate(pName + ": " + arg))


def _select_timeout():
	_leave("no character data " + str(int(SELECT_WAIT)) + " s after selecting " + _run["name"])


def _in_game():
	name = _run["name"]
	state = load_state()
	if name not in state["entered"]:
		state["entered"].append(name)
		save_state(state)
	_run["phase"] = "ingame"
	_log(name + " is in the game (" + str(len(state["entered"])) + " entered). Return scroll in " + str(int(IN_GAME_WAIT)) + " s.")
	_later(IN_GAME_WAIT, _scroll)


def _scroll():
	if use_return_scroll():
		_run["phase"] = "scroll"
		_log("Return scroll used; leaving after the teleport (at most " + str(int(TELEPORT_WAIT)) + " s).")
		_later(TELEPORT_WAIT, lambda: _leave("the teleport did not end in " + str(int(TELEPORT_WAIT)) + " s"))
	else:
		_leave("no return scroll could be used")


def _leave(why):
	_log("Leaving the game (" + why + "): the bot logs in again for the next character.")
	_run["phase"] = ""
	_run["next"] = None
	_run["tries"] = 0
	disconnect()


def teleported():
	if _run["phase"] == "scroll":
		_later(2.0, lambda: _leave("teleport done"))


def disconnected():
	if _run["phase"] != "done":
		_run["phase"] = ""
		_run["next"] = None


def event_loop():
	_refresh_preview()
	step = _run["next"]
	if step is not None and time.time() >= _run["due"]:
		_run["next"] = None
		step()


def handle_joymax(opcode, data):
	if opcode == 0x34A6 and _run["phase"] == "select":
		_in_game()
		return True
	if opcode == 0xB001 and _run["phase"] == "select" and len(data) > 0 and data[0] != 1:
		_leave("selecting " + _run["name"] + " refused [" + ' '.join('{:02X}'.format(x) for x in data) + "]")
		return True
	if opcode != 0xB007 or len(data) < 2 or not load_config().get("Enabled"):
		return True
	action, success = data[0], data[1]
	try:
		if action == 2 and success == 1:
			_on_list(parse_list(data))
		elif action == 4 and _run["phase"] == "check":
			if success == 1:
				_create(_run["name"])
			else:
				_log("The name " + _run["name"] + " is taken [" + ' '.join('{:02X}'.format(x) for x in data) + "]: next number.")
				_run["phase"] = "wait"
				_later(TRY_GAP, _check_next_name)
		elif action == 1 and _run["phase"] == "create":
			if success == 1:
				state = load_state()
				if _run["name"] not in state["created"]:
					state["created"].append(_run["name"])
				save_state(state)
				_log("Created " + _run["name"] + ".")
				_run["phase"] = ""
				_later(LIST_AFTER_CREATE, _ask_list)
			else:
				_log("Creating " + _run["name"] + " refused [" + ' '.join('{:02X}'.format(x) for x in data) + "]: next number.")
				_run["phase"] = "wait"
				_later(TRY_GAP, _check_next_name)
	except Exception as ex:
		_log("Error " + str(ex) + " [" + ' '.join('{:02X}'.format(x) for x in data) + "]")
	return True


log('Plugin: ' + pName + ' v' + pVersion + ' loaded')
_show_config(load_config())
if load_config().get("Enabled") and not _launch_character():
	_stop_silkbot_pick() # before the first character list

# ---- Silkbot: entry points for this plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k1 tvcTawEy4sS_w1l0uBx4EwP0l4rCweJipKZgSHLnHmPr5SBfJ6L0R1Rgi8izynQzK9Ih8YQjomnSqKCsTGqoJg
