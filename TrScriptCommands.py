# Name: TrScriptCommands
# Description: Script commands of phBot's ScriptCommands plugin for Silkbot, and the recorder of CustomNPC commands.
# Author: Silkbot
# Version: 1.1
#
# Silkbot edition of the phBot plugin 'ScriptCommands' 1.6 (S69, 2026-11-26).
# - CustomNPC,name is run by Silkbot itself (the bot is not stopped, the walking packets of a recording are left out,
#   the NPC is found again after a maintenance). This plugin RECORDS the commands: type a name, Start recording,
#   click the NPC in the game and go through its dialog, Stop recording.
# - The recordings are kept in <Silkbot>\User\Config\Scripts\CustomNPC.json, the same format as phBot's CustomNPC.json
#   (a phBot file can be copied there; phBot reads Silkbot's file too).
# - The other commands are phBot's, written against Silkbot's phBot layer. Left out (no such function in Silkbot):
#   GoClientless, OpenphBot, DismountPet, UnsummonPet, ResetWeapons, ChangeBotOption.
# A script command of a plugin returns the milliseconds the script waits before its next line (0 = go on).

__silkbot_name__ = 'TrScriptCommands'

from phBot import *
import QtBind
from threading import Timer
import datetime
from datetime import timedelta
import json
import os
import struct

name = 'TrScriptCommands'
version = 1.1

# <Silkbot>\Data\Python\Plugins\TrScriptCommands.py -> <Silkbot>
_base = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
# All settings are in User\Config in newer Silkbots; an older Silkbot has User\Scripts.
_user = os.path.join(_base, 'User')
_config = os.path.join(_user, 'Config')
SCRIPTS = os.path.join(_config if os.path.isfile(os.path.join(_config, 'layout.txt')) else _user, 'Scripts')
RECORDINGS = os.path.join(SCRIPTS, 'CustomNPC.json')

StartBotAt = 0
CloseBotAt = 0
CheckStartTime = False
CheckCloseTime = False
SkipCommand = False
delay_counter = 0
BtnStart = False
Recording = False
RecordedPackets = []
RecordedNpc = None

gui = QtBind.init(__name__, name)
LvlSaveName = QtBind.createLabel(gui, 'Save Name ', 10, 13)
SaveName = QtBind.createLineEdit(gui, "", 80, 10, 120, 20)
RecordBtn = QtBind.createButton(gui, 'button_start', ' Start Recording ', 220, 10)
cbxShowPackets = QtBind.createCheckBox(gui, 'cbxAuto_clicked', 'Show Packets ', 330, 10)
Display = QtBind.createList(gui, 20, 50, 280, 180)
ShowCommandsBtn = QtBind.createButton(gui, 'button_ShowCmds', ' Saved Cmds ', 20, 240)
DeleteCommandsBtn = QtBind.createButton(gui, 'button_DelCmds', ' Delete Cmd ', 120, 240)
ShowPacketsBtn = QtBind.createButton(gui, 'button_ShowPackets', ' Show Packets ', 220, 240)
lblHelp = QtBind.createLabel(gui, 'Script line: CustomNPC,<name>', 330, 50)
lblFile = QtBind.createLabel(gui, 'File: ' + os.path.relpath(RECORDINGS, _base), 330, 70)


def cbxAuto_clicked(checked):
	pass


def _file(name_or_path):
	# a file name of the script folder, or a full path
	if os.path.isabs(name_or_path):
		return name_or_path
	return os.path.join(SCRIPTS, name_or_path)


def _load():
	if not os.path.exists(RECORDINGS):
		return {}
	try:
		with open(RECORDINGS, 'r', encoding='utf-8-sig') as f:
			data = json.load(f)
			return data if isinstance(data, dict) else {}
	except Exception as ex:
		log('Plugin: CustomNPC.json cannot be read (%s)' % ex)
		return None


def _save(data):
	os.makedirs(SCRIPTS, exist_ok=True)
	temp = RECORDINGS + '.tmp'
	with open(temp, 'w', encoding='utf-8') as f:
		f.write(json.dumps(data, indent=4))
	os.replace(temp, RECORDINGS)


def ResetSkip():
	global SkipCommand
	SkipCommand = False


# LeaveParty
def LeaveParty(args):
	if get_party():
		leave_party()
		log('Plugin: Leaving Party')
	return 0


# Notification,title,message
def Notification(args):
	if len(args) == 3:
		show_notification(args[1], args[2])
		return 0
	log('Plugin: Incorrect Notification command')
	return 0


# NotifyList,message
def NotifyList(args):
	if len(args) == 2:
		create_notification(args[1])
		return 0
	log('Plugin: Incorrect NotifyList command')
	return 0


# PlaySound,ding.wav (a file of User\Config\Scripts, or a full path)
def PlaySound(args):
	if len(args) < 2:
		return 0
	file = _file(args[1])
	if os.path.exists(file):
		play_wav(file)
		log('Plugin: Playing [%s]' % args[1])
		return 0
	log('Plugin: Sound file [%s] doesnt exist' % file)
	return 0


# SetScript,Mobs103.txt (a file of User\Config\Scripts, or a full path): the Training walk script
def SetScript(args):
	if len(args) < 2:
		return 0
	file = _file(args[1])
	if os.path.exists(file):
		set_training_script(file)
		log('Plugin: Changing Script to [%s]' % file)
		return 0
	log('Plugin: Script [%s] doesnt exist' % file)
	return 0


# CloseBot / CloseBot,in,5 / CloseBot,at,05:30
def CloseBot(args):
	global CloseBotAt, CheckCloseTime
	if len(args) == 1:
		Terminate()
		return 0
	if len(args) < 3:
		log('Plugin: Incorrect CloseBot command')
		return 0
	CheckCloseTime = True
	if args[1] == 'in':
		CloseBotAt = str(datetime.datetime.now() + timedelta(minutes=int(args[2])))[11:16]
		log('Plugin: Closing Bot At [%s]' % CloseBotAt)
	elif args[1] == 'at':
		CloseBotAt = args[2]
		log('Plugin: Closing Bot At [%s]' % CloseBotAt)
	return 0


def Terminate():
	log('Plugin: Closing bot...')
	terminate()


# StartBot,in,5 / StartBot,at,05:30: stops the bot now and starts it at that time
def StartBot(args):
	global StartBotAt, CheckStartTime, SkipCommand
	if SkipCommand:
		SkipCommand = False
		return 0
	if len(args) < 3:
		log('Plugin: Incorrect StartBot command')
		return 0
	stop_bot()
	CheckStartTime = True
	if args[1] == 'in':
		StartBotAt = str(datetime.datetime.now() + timedelta(minutes=int(args[2])))[11:16]
		log('Plugin: Starting Bot At [%s]' % StartBotAt)
	elif args[1] == 'at':
		StartBotAt = args[2]
		log('Plugin: Starting Bot At [%s]' % StartBotAt)
	return 0


# StopStart: stops the bot and starts it again 1 second later
def StopStart(args):
	global SkipCommand
	if SkipCommand:
		SkipCommand = False
		return 0
	stop_bot()
	Timer(1.0, start_bot, ()).start()
	Timer(30.0, ResetSkip, ()).start()
	SkipCommand = True
	return 0


# StartTrace,player
def StartTrace(args):
	global SkipCommand
	if SkipCommand:
		SkipCommand = False
		return 0
	if len(args) == 2:
		stop_bot()
		if start_trace(args[1]):
			log('Plugin: Starting to trace [%s]' % args[1])
			return 0
		log('Plugin: Player [%s] is not near.. Continuing' % args[1])
		SkipCommand = True
		Timer(1.0, start_bot, ()).start()
		Timer(30.0, ResetSkip, ()).start()
		return 0
	log('Plugin: Incorrect StartTrace format')
	return 0


# RemoveSkill,skillname: ends an active buff
def RemoveSkill(args):
	if len(args) < 2:
		return 0
	for ID, skill in get_active_skills().items():
		if skill['name'] == args[1]:
			inject_joymax(0x7074, b'\x01\x05' + struct.pack('<I', ID) + b'\x00', False)
			log('Plugin: Removing skill [%s]' % args[1])
			return 0
	log('Plugin: Skill is not active')
	return 0


# Drop,itemname: drops the first stack of that item (never a worn item: slots 0-12 are skipped)
def Drop(args):
	if len(args) < 2:
		return 0
	items = get_inventory()['items']
	for slot, item in enumerate(items):
		if slot < 13 or not item:
			continue
		if item['name'] == args[1]:
			log('Plugin: Dropping item [%s][%s]' % (item['quantity'], item['name']))
			inject_joymax(0x7034, b'\x07' + struct.pack('B', slot), True)
			return 0
	log('Plugin: You Dont Have any Items to Drop')
	return 0


# SetArea,trainingareaname
def SetArea(args):
	if len(args) == 2:
		set_training_area(args[1])
		log('Plugin: Training area changed to [%s]' % args[1])
		return 0
	log('Plugin: Please specify a training area name')
	return 0


def CalcRadiusFromME(Px, Py):
	my = get_position()
	return ((my['x'] - Px) ** 2 + (my['y'] - Py) ** 2) ** 0.5


# ExchangePlayer,playername (a party member within 20 m)
def ExchangePlayer(args):
	if len(args) != 2:
		log('Plugin: Please specify a player to trade with! Cant Exchange')
		return 0
	party = get_party()
	if not party:
		log('Plugin: You are not in a party!, Cant Exchange')
		return 0
	for key, player in party.items():
		if player['name'] == args[1]:
			if player.get('player_id', 0) <= 0 or CalcRadiusFromME(player['x'], player['y']) > 20:
				log('Plugin: Player [%s] is out of range! Cant Exchange' % player['name'])
				return 0
			log('Plugin: Exchanging with [%s]' % player['name'])
			inject_joymax(0x7081, struct.pack('<I', player['player_id']), True)
			return 0
	log('Plugin: Player [%s] is not in your party! Cant Exchange' % args[1])
	return 0


def event_loop():
	global delay_counter, CheckStartTime, SkipCommand, CheckCloseTime
	if CheckStartTime:
		delay_counter += 500
		if delay_counter >= 60000:
			delay_counter = 0
			if str(datetime.datetime.now())[11:16] == StartBotAt:
				CheckStartTime = False
				SkipCommand = True
				log('Plugin: Starting Bot')
				start_bot()
	elif CheckCloseTime:
		delay_counter += 500
		if delay_counter >= 60000:
			delay_counter = 0
			if str(datetime.datetime.now())[11:16] == CloseBotAt:
				CheckCloseTime = False
				Terminate()


# ----------------- the recorder of CustomNPC commands -----------------

def button_start():
	global BtnStart, RecordedPackets, Recording, RecordedNpc
	if len(QtBind.text(gui, SaveName).strip()) <= 0:
		log('Plugin: Please Enter a Name for the Custom Script Command')
		return
	if not BtnStart:
		BtnStart = True
		Recording = False
		RecordedPackets = []
		RecordedNpc = None
		QtBind.setText(gui, RecordBtn, ' Stop Recording ')
		log('Plugin: Started, Please Select the NPC to start recording')
	else:
		BtnStart = False
		Recording = False
		QtBind.setText(gui, RecordBtn, ' Start Recording ')
		if RecordedPackets:
			SaveNPCPackets(QtBind.text(gui, SaveName).strip(), RecordedPackets, RecordedNpc)
			log('Plugin: Recording Finished')
		else:
			log('Plugin: Nothing was recorded (no NPC was selected)')
		RecordedPackets = []
		Timer(1.0, button_ShowCmds, ()).start()


def button_ShowCmds():
	QtBind.clear(gui, Display)
	data = _load()
	if not data:
		log('Plugin: No Commands Currently Saved')
		return
	for n in data:
		QtBind.append(gui, Display, n)


def button_DelCmds():
	Name = QtBind.text(gui, Display)
	if not Name:
		return
	data = _load()
	if data is None:
		return
	if Name in data:
		del data[Name]
		_save(data)
		log('Plugin: Custom NPC Command [%s] Deleted' % Name)
	else:
		log('Plugin: Custom NPC Command [%s] does not exist' % Name)
	Timer(1.0, button_ShowCmds, ()).start()


def button_ShowPackets():
	Name = QtBind.text(gui, Display)
	if not Name:
		return
	data = _load() or {}
	if Name in data:
		QtBind.clear(gui, Display)
		for packet in data[Name].get('Packets', []):
			QtBind.append(gui, Display, packet)
		npc = data[Name].get('S69_Npc')
		if npc:
			QtBind.append(gui, Display, 'NPC: %s (%s, %s)' % (npc.get('Code'), npc.get('X'), npc.get('Y')))


def SaveNPCPackets(Name, Packets, Npc):
	data = _load()
	if data is None:
		log('Plugin: not saved, CustomNPC.json cannot be read')
		return
	entry = {'Packets': Packets}
	if Npc:
		entry['S69_Npc'] = Npc
	data[Name] = entry
	_save(data)
	log('Plugin: Custom NPC Command [%s] Saved (%d packets)' % (Name, len(Packets)))


def _npc_of(uid):
	# who the selected NPC is: Silkbot finds it again by its kind and place after a maintenance (new id)
	try:
		npc = get_npcs().get(uid)
		if not npc:
			return None
		return {'RecordedUid': uid, 'Code': npc.get('servername', ''), 'Region': int(npc.get('region', 0)),
				'X': round(float(npc.get('x', 0)), 1), 'Y': round(float(npc.get('y', 0)), 1)}
	except Exception:
		return None


def _text(opcode, data):
	return '0x' + '{:04X}'.format(opcode) + ':' + ' '.join('{:02X}'.format(x) for x in data)


def handle_silkroad(opcode, data):
	global Recording, RecordedPackets, RecordedNpc
	if data is None or not BtnStart:
		return True
	# the recording starts at the first select of an object (an NPC); walking and keep-alive are not kept
	if opcode == 0x7045 or opcode == 0x7C45:
		if not Recording:
			Recording = True
			if len(data) >= 4:
				RecordedNpc = _npc_of(struct.unpack_from('<I', bytes(data), 0)[0])
			log('Plugin: Recording Started')
	if Recording and opcode not in (0x2002, 0x7021):
		RecordedPackets.append(_text(opcode, data))
		if QtBind.isChecked(gui, cbxShowPackets):
			log('Plugin: Recorded ' + RecordedPackets[-1])
	return True


log('Plugin: [%s] Version %s Loaded' % (name, version))

# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 nyXuKYG3dy-1QaGIQrakRbawfb5xD5ku9gcgWjcKcJaQxxquqZzFGWoROpIGjwU7BrTfGs23o_BuVwEbQm-R8Q
