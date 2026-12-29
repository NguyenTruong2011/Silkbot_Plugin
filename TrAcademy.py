# Name: TrAcademy
# Description: Academy characters at the selection screen: pick one under level 40, create new ones, delete them at 40-50
# Author: Silkbot
# Version: 1.1
#
# Silkbot edition of the phBot plugin 'xAcademy' (xAcademy.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it. Two lines are changed for
# Silkbot, each marked "Silkbot:": the VTC character list has the iSRO layout, and deleting characters is off
# until it is ticked (it was on by default). The window is laid out after the user's drawing (2026-11-15):
# "run a command" and "play a sound" are gone, four "at level N" actions and the graduation level are new.
# The config is per character ("<character>TrAcademy", Manager started the bot with a character) or per profile
# ("Profile-<profile>TrAcademy", no character: academy accounts), loaded at the start (2026-11-15).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.
# 1.1 (S69, 2026-12-26): the settings are saved 1 s after the last change (2 s before), like every other plugin.

__silkbot_name__ = 'TrAcademy'

from phBot import *
import QtBind
from threading import Timer
from datetime import datetime
from datetime import timedelta
import struct
import random
import json
import os
import subprocess

pName = 'xAcademy'
pVersion = '1.0'
pUrl = 'https://raw.githubusercontent.com/JellyBitz/phBot-xPlugins/master/xAcademy.py'

# User settings
SEQUENCE_DEFAULT_NUMBER = 100 # If Custom Nickname is set like "Jelly", it will try to create "Jelly100","Jelly101", ...
NOTIFICATION_SOUND_PATH = 'c:\\Windows\\Media\\chimes.wav'

# ______________________________ Initializing ______________________________ #

# Globals
isCreatingCharacter = False
isDeletingCharacter = False
CreatingNickname = ""
isRestarted = False

# Graphic user interface
# Silkbot: layout of the user's drawing (2026-11-15). Left: what to do at the selection screen, then up to four
# "at level N" actions; right: the config profile, character creation and what to do when it fails.
# The "at level N" actions and the graduation level are only saved for now: what they do is agreed next.
gui = QtBind.init(__name__,pName)

_x = 10
cbxEnabled = QtBind.createCheckBox(gui,'cbx_rules_changed','Enabled Academy',_x,10)
cbxSelectChar = QtBind.createCheckBox(gui,'cbxDoNothing','Select ( if level < 40 )',_x,36)
cbxSelectCharOnAcademy = QtBind.createCheckBox(gui,'cbxDoNothing','Select ( if level 40~50 and has academy )',_x,58)
cbxDeleteChar = QtBind.createCheckBox(gui,'cbxDoNothing','Delete ( if level 40~50 )',_x,80)

# Profiles (top right)
lblProfileName = QtBind.createLabel(gui,"Config profile name :",320,12)
tbxProfileName = QtBind.createLineEdit(gui,"",440,9,110,19)
btnSaveConfig = QtBind.createButton(gui,'btnSaveConfig_clicked',"  Save  ",560,7)
btnLoadConfig = QtBind.createButton(gui,'btnLoadConfig_clicked',"  Load  ",640,7)

# Next action at a required level: four rows of two lines
lblLevelActions = QtBind.createLabel(gui,"Next action at required level.",_x,106)
QtBind.setToolTip(gui,lblLevelActions,"Only while Start Bot runs") # Silkbot (user, 2026-11-15): notes are tooltips
LEVEL_ACTIONS = 4
LEVEL_OPERATORS = ["<", "<=", "=", ">", ">=", "between"] # "between A and B": both ends count (user, 2026-11-15)
cbxLevel = []
cmbOperator = []
tbxLevel = []
tbxLevel2 = []
cbxReturnTown = []
cbxLeader = []
tbxLeader = []
cbxReverseLeader = []
for _i in range(LEVEL_ACTIONS):
	_y = 126 + _i*50
	cbxLevel.append(QtBind.createCheckBox(gui,'cbx_rules_changed','',_x,_y))
	QtBind.setToolTip(gui,cbxLevel[-1],"Only while Start Bot runs")
	QtBind.createLabel(gui,"If Level",_x+24,_y+2)
	cmbOperator.append(QtBind.createCombobox(gui,_x+78,_y-3,84)) # Silkbot: the size of the other boxes of the page
	for _op in LEVEL_OPERATORS:
		QtBind.append(gui,cmbOperator[-1],_op)
	tbxLevel.append(QtBind.createLineEdit(gui,"",_x+168,_y-1,40,19,numeric=True)) # Silkbot: digits only
	QtBind.createLabel(gui,"and",_x+214,_y+2)
	tbxLevel2.append(QtBind.createLineEdit(gui,"",_x+242,_y-1,40,19,numeric=True)) # only used by "between"
	QtBind.setToolTip(gui,tbxLevel2[-1],"Only used by \"between\"")
	QtBind.createLabel(gui,"Execute",_x+290,_y+2)
	_y += 24
	cbxReturnTown.append(QtBind.createCheckBox(gui,'cbxDoNothing','Return town/Out party',_x+24,_y))
	cbxLeader.append(QtBind.createCheckBox(gui,'cbxDoNothing','Leader name',_x+190,_y))
	tbxLeader.append(QtBind.createLineEdit(gui,"",_x+290,_y-1,95,19))
	cbxReverseLeader.append(QtBind.createCheckBox(gui,'cbxDoNothing','Reverse scroll to Leader',_x+395,_y))

# Silkbot (user, 2026-11-15): the game has two graduations, at level 40 and at level 65; fixed levels, two ticks.
cbxGraduate40 = QtBind.createCheckBox(gui,'cbxDoNothing','Auto graduate level 40',_x,330)
QtBind.setToolTip(gui,cbxGraduate40,"At level 40 the trainee graduates; 1 minute later the game and Silkbot are closed (Terminate, no new login). Only while Start Bot runs.")
cbxGraduate65 = QtBind.createCheckBox(gui,'cbxDoNothing','Auto graduate level 65',_x+190,330)
QtBind.setToolTip(gui,cbxGraduate65,"Not working yet: the level 65 graduation has not been recorded. Only saved.")

# Character creation (right)
_x = 330
cbxCreateChar = QtBind.createCheckBox(gui,'cbx_rules_changed','Create characters',_x,36)
QtBind.setToolTip(gui,cbxCreateChar,"Only creates a character when none is under level 40") # Silkbot (user, 2026-11-15)
lblNickname = QtBind.createLabel(gui,"Custom Nickname",_x+170,38)
tbxNickname = QtBind.createLineEdit(gui,"",_x+280,35,110,19)
lblSequence = QtBind.createLabel(gui,"Number sequence",_x+170,62)
tbxSequence = QtBind.createLineEdit(gui,"",_x+280,59,110,19)
lblRace = QtBind.createLabel(gui,"Custom Race",_x+170,86)
cmbxRace = QtBind.createCombobox(gui,_x+280,83,110,19)
QtBind.append(gui,cmbxRace,"CH")
QtBind.append(gui,cmbxRace,"EU")

# If creating a character fails (no room on the account)
_x = 560
lblFullCharacters = QtBind.createLabel(gui,"If character creation fails:",_x,126)
cbxExit = QtBind.createCheckBox(gui,'cbxDoNothing','Close bot',_x+10,150)
cbxNotification_Full = QtBind.createCheckBox(gui,'cbxDoNothing','Show notification',_x+10,174)
cbxLog_Full = QtBind.createCheckBox(gui,'cbxDoNothing','Log into a file',_x+10,198)

# Silkbot: the user's interface rules (2026-11-15).
# A: nothing below "Enabled Academy" can be changed while it is off (the config profile row stays usable).
# A1: nickname, sequence and race only with "Enabled Academy" and "Create characters".
# A2: each "If Level" row and its second line only when that row's own tick is on (four separate rows).
# A3: the level boxes take digits only (numeric=True above).
def _set_enabled(widgets, enabled):
	for widget in widgets:
		QtBind.setEnabled(gui,widget,enabled)

def refresh_rules():
	on = QtBind.isChecked(gui,cbxEnabled)
	_set_enabled([cbxSelectChar,cbxSelectCharOnAcademy,cbxDeleteChar,cbxCreateChar,cbxGraduate40,cbxGraduate65,
		cbxExit,cbxNotification_Full,cbxLog_Full] + cbxLevel, on)
	_set_enabled([tbxNickname,tbxSequence,cmbxRace], on and QtBind.isChecked(gui,cbxCreateChar))
	for i in range(LEVEL_ACTIONS):
		row = on and QtBind.isChecked(gui,cbxLevel[i])
		_set_enabled([cmbOperator[i],tbxLevel[i],cbxReturnTown[i],cbxLeader[i],tbxLeader[i],cbxReverseLeader[i]], row)
		_set_enabled([tbxLevel2[i]], row and QtBind.text(gui,cmbOperator[i]) == "between")

def cbx_rules_changed(checked):
	refresh_rules()

# ______________________________ Methods ______________________________ #

# Return folder path
def getPath():
	return get_config_dir()+pName+"\\"

# Return character configs path (JSON)
def getConfig(name):
	if not name:
		name = pName;
	return getPath()+name+".json"

# Load default configs
def loadDefaultConfig():
	# Clear data
	QtBind.setText(gui,tbxProfileName,"")
	QtBind.setChecked(gui,cbxEnabled,False)

	QtBind.setChecked(gui,cbxSelectChar,True)
	QtBind.setChecked(gui,cbxCreateChar,True)
	QtBind.setChecked(gui,cbxDeleteChar,False) # Silkbot: off until ticked (deletes characters)
	QtBind.setChecked(gui,cbxSelectCharOnAcademy,False)

	QtBind.setText(gui,tbxNickname,"")
	QtBind.setText(gui,tbxSequence,str(SEQUENCE_DEFAULT_NUMBER))
	QtBind.setText(gui,cmbxRace,"CH")

	QtBind.setChecked(gui,cbxNotification_Full,False)
	QtBind.setChecked(gui,cbxLog_Full,False)
	for i in range(LEVEL_ACTIONS):
		QtBind.setChecked(gui,cbxLevel[i],False)
		QtBind.setIndex(gui,cmbOperator[i],LEVEL_OPERATORS.index("="))
		QtBind.setText(gui,tbxLevel[i],"")
		QtBind.setText(gui,tbxLevel2[i],"")
		QtBind.setChecked(gui,cbxReturnTown[i],False)
		QtBind.setChecked(gui,cbxLeader[i],False)
		QtBind.setText(gui,tbxLeader[i],"")
		QtBind.setChecked(gui,cbxReverseLeader[i],False)
	QtBind.setChecked(gui,cbxGraduate40,True) # ticked by default (user)
	QtBind.setChecked(gui,cbxGraduate65,False)
	refresh_rules()

	QtBind.setChecked(gui,cbxExit,False)

# Loads all config previously saved
def loadConfigs(fileName=""):
	# Reset config
	loadDefaultConfig()
	# Check config exists to load
	if os.path.exists(getConfig(fileName)):
		data = {}
		with open(getConfig(fileName),"r") as f:
			data = json.load(f)

		# Load all data
		QtBind.setText(gui,tbxProfileName,fileName)

		if "Enabled" in data and data['Enabled']:
			QtBind.setChecked(gui,cbxEnabled,True)

		if "SelectChar" in data and not data['SelectChar']:
			QtBind.setChecked(gui,cbxSelectChar,False)
		if "CreateChar" in data and not data['CreateChar']:
			QtBind.setChecked(gui,cbxCreateChar,False)
		if "DeleteChar" in data and not data['DeleteChar']:
			QtBind.setChecked(gui,cbxDeleteChar,False)
		if "SelectCharOnAcademy" in data and data['SelectCharOnAcademy']:
			QtBind.setChecked(gui,cbxSelectCharOnAcademy,True)

		if "Nickname" in data:
			QtBind.setText(gui,tbxNickname,data["Nickname"])
		if "Sequence" in data and data["Sequence"]:
			QtBind.setText(gui,tbxSequence,data["Sequence"])
		if "Race" in data:
			QtBind.setText(gui,cmbxRace,data["Race"])

		if "NotificationFull" in data and data['NotificationFull']:
			QtBind.setChecked(gui,cbxNotification_Full,True)
		if "SoundFull" in data and data['SoundFull']:
			QtBind.setChecked(gui,cbxNotification_Full,True)
		if "LogFull" in data and data['LogFull']:
			QtBind.setChecked(gui,cbxLog_Full,True)

		for i, action in enumerate(data.get("LevelActions", [])[:LEVEL_ACTIONS]):
			QtBind.setChecked(gui,cbxLevel[i],bool(action.get("Enabled")))
			_op = action.get("Operator","=")
			QtBind.setIndex(gui,cmbOperator[i],LEVEL_OPERATORS.index(_op) if _op in LEVEL_OPERATORS else 2)
			QtBind.setText(gui,tbxLevel[i],str(action.get("Level","")))
			QtBind.setText(gui,tbxLevel2[i],str(action.get("Level2","")))
			QtBind.setChecked(gui,cbxReturnTown[i],bool(action.get("ReturnTown")))
			QtBind.setChecked(gui,cbxLeader[i],bool(action.get("UseLeader")))
			QtBind.setText(gui,tbxLeader[i],str(action.get("Leader","")))
			QtBind.setChecked(gui,cbxReverseLeader[i],bool(action.get("ReverseToLeader")))
		QtBind.setChecked(gui,cbxGraduate40,bool(data.get("Graduate40",True)))
		QtBind.setChecked(gui,cbxGraduate65,bool(data.get("Graduate65",False)))
		refresh_rules()

		if "Exit" in data and data['Exit']:
			QtBind.setChecked(gui,cbxExit,True)
		
		return True
	return False

# Save specific value at config
def saveConfigs(fileName="", auto=False):
	data = {}
	# Save all data
	data["Enabled"] = QtBind.isChecked(gui,cbxEnabled)

	data["SelectChar"] = QtBind.isChecked(gui,cbxSelectChar)
	data["CreateChar"] = QtBind.isChecked(gui,cbxCreateChar)
	data["DeleteChar"] = QtBind.isChecked(gui,cbxDeleteChar)
	data["SelectCharOnAcademy"] = QtBind.isChecked(gui,cbxSelectCharOnAcademy)

	data["Nickname"] = QtBind.text(gui,tbxNickname)
	sequence = QtBind.text(gui,tbxSequence)
	if sequence.isnumeric():
		data["Sequence"] = sequence
	else:
		data["Sequence"] = str(SEQUENCE_DEFAULT_NUMBER)
		if not auto: # the box is not touched while somebody may be typing in it
			QtBind.setText(gui,tbxSequence,data["Sequence"])
	data["Race"] = QtBind.text(gui,cmbxRace)

	data["NotificationFull"] = QtBind.isChecked(gui,cbxNotification_Full)
	data["LogFull"] = QtBind.isChecked(gui,cbxLog_Full)
	data["LevelActions"] = [{
		"Enabled": QtBind.isChecked(gui,cbxLevel[i]),
		"Operator": QtBind.text(gui,cmbOperator[i]) or "=",
		"Level": QtBind.text(gui,tbxLevel[i]).strip(),
		"Level2": QtBind.text(gui,tbxLevel2[i]).strip(),
		"ReturnTown": QtBind.isChecked(gui,cbxReturnTown[i]),
		"UseLeader": QtBind.isChecked(gui,cbxLeader[i]),
		"Leader": QtBind.text(gui,tbxLeader[i]).strip(),
		"ReverseToLeader": QtBind.isChecked(gui,cbxReverseLeader[i]),
	} for i in range(LEVEL_ACTIONS)]
	data["Graduate40"] = QtBind.isChecked(gui,cbxGraduate40)
	data["Graduate65"] = QtBind.isChecked(gui,cbxGraduate65)
	data["Exit"] = QtBind.isChecked(gui,cbxExit)
	text = json.dumps(data,indent=4,sort_keys=True)
	if auto:
		return text
	# Overrides
	with open(getConfig(fileName),"w") as f:
		f.write(text)
	_auto["seen"] = text
	_auto["pending"] = None

# Silkbot (user, 2026-11-15: settings made in the window were gone at the next login, "Save" had not been pressed):
# the window is saved by itself, like Silkbot's own tabs, 2 s after its last change, into the config named in
# "Config profile name". What the window showed when it was first looked at is not written.
_auto = {"seen": None, "pending": None, "since": 0.0}

def _auto_save(now):
	try:
		text = saveConfigs("", True)
	except Exception:
		return
	if _auto["seen"] is None:
		_auto["seen"] = text
		return
	if text == _auto["seen"]:
		_auto["pending"] = None
		return
	if text != _auto["pending"]:
		_auto["pending"] = text
		_auto["since"] = now
		return
	if now - _auto["since"] < 1.0:
		return
	name = QtBind.text(gui,tbxProfileName)
	try:
		with open(getConfig(name),"w") as f:
			f.write(text)
		log("Plugin: [TrAcademy] Settings saved"+(" ["+name+"]" if name else "")+".")
	except Exception as ex:
		log("Plugin: [TrAcademy] The settings could not be saved: "+str(ex))
	_auto["seen"] = text
	_auto["pending"] = None

# Button event
def btnSaveConfig_clicked():
	# Check the config name
	strConfigName = QtBind.text(gui,tbxProfileName)
	saveConfigs(strConfigName)
	if strConfigName:
		log('Plugin: Profile ['+strConfigName+'] config has been saved')
	else:
		log("Plugin: Configs has been saved")

# Button event
def btnLoadConfig_clicked():
	# Check the config name
	strConfigName = QtBind.text(gui,tbxProfileName)
	if loadConfigs(strConfigName):
		if strConfigName:
			log("Plugin: Profile ["+strConfigName+"] config has been loaded")
		else:
			log("Plugin: Configs has been loaded")
	elif strConfigName:
		log("Plugin: Profile ["+strConfigName+"] not found")

# Create the character by injecting
def CreateCharacter():
	# select class
	race = QtBind.text(gui,cmbxRace)
	if race != 'EU':
		race = 'CH'

		model = get_monster_string('CHAR_CH_MAN_ADVENTURER')
		chest = get_item_string('ITEM_CH_M_HEAVY_01_BA_A_DEF')
		legs = get_item_string('ITEM_CH_M_HEAVY_01_LA_A_DEF')
		shoes = get_item_string('ITEM_CH_M_HEAVY_01_FA_A_DEF')
		weapon = get_item_string('ITEM_CH_SWORD_01_A_DEF')
	else:
		race = 'EU'

		model = get_monster_string('CHAR_EU_MAN_NOBLE')
		chest = get_item_string('ITEM_EU_M_HEAVY_01_BA_A_DEF')
		legs = get_item_string('ITEM_EU_M_HEAVY_01_LA_A_DEF')
		shoes = get_item_string('ITEM_EU_M_HEAVY_01_FA_A_DEF')
		weapon = get_item_string('ITEM_EU_SWORD_01_A_DEF')

	if not model or not chest or not legs or not shoes or not weapon:
		log('Plugin: Error, the CodeName has changed on this server')
		return

	global isCreatingCharacter
	isCreatingCharacter = True
	log('Plugin: Creating character ['+CreatingNickname+'] ('+race+')')
	p = b'\x01'
	p += struct.pack('<H', len(CreatingNickname))
	p += CreatingNickname.encode('ascii')
	p += struct.pack('<I', model['model'])
	p += struct.pack('<B', 0)
	p += struct.pack('<I', chest['model'])
	p += struct.pack('<I', legs['model'])
	p += struct.pack('<I', shoes['model'])
	p += struct.pack('<I', weapon['model'])
	# Try to create character
	inject_joymax(0x7007,p, False)

	# Wait 2.5s to request character list
	Timer(2.5,Inject_RequestCharacterList).start()

# Inject Packet
def Inject_RequestCharacterList():
	inject_joymax(0x7007,b'\x02',False)

# Inject Packet
def Inject_DeleteCharacter(charName):
	p = b'\x03'
	p += struct.pack('<H', len(charName))
	p += charName.encode('ascii')
	inject_joymax(0x7007,p, False)

# Inject Packet
def Inject_CheckName(charName):
	p = b'\x04'
	p += struct.pack('<H', len(charName))
	p += charName.encode('ascii')
	inject_joymax(0x7007,p, False)

# Generate a random (male) game of thrones name!
def GetRandomNick():
	# Adding names with max. 12 letters
	names = ["Aegon","Aerys","Aemon","Aeron","Alliser","Areo","Bran","Bronn","Benjen","Brynden","Beric","Balon","Bowen","Craster","Davos","Daario","Doran","Darrik","Dyron","Eddard","Edric","Euron","Edmure","Gendry","Gilly","Gregor","GreyWorm","Hoster","Jon","Jaime","Jorah","Joffrey","Jeor","Jaqen","Jojen","Janos","Kevan","Khal","Lancel","Loras","Maekar","Mace","Mance","Nestor","Oberyn","Petyr","Podrick","Quentyn","Robert","Robb","Ramsay","Roose","Rickon","Rickard","Rhaegar","Renly","Rodrik","Randyll","Samwell","Sandor","Stannis","Stefon","Tywin","Tyrion","Theon","Tormund","Trystane","Tommen","Val","Varys","Viserys","Victarion","Vimar","Walder","Wyman","Yoren","Yohn","Zane"]
	name = names[random.randint(0,len(names)-1)]
	# Fill with discord style
	if len(name) < 12:
		maxWidth = 12-len(name)
		if maxWidth > 4 :
			maxWidth = 4
		numbers = pow(10,maxWidth)-1
		name = str(name)+(str(random.randint(0,numbers))).zfill(maxWidth)
	return name

# Get the sequence previously saved or start a new one if not
def GetSequence():	
	sequence = QtBind.text(gui,tbxSequence)
	# Check valid value
	if sequence.isnumeric():
		sequence = int(sequence)
	else:
		sequence = SEQUENCE_DEFAULT_NUMBER

	QtBind.setText(gui,tbxSequence,str(sequence+1))
	saveConfigs(QtBind.text(gui,tbxProfileName))
	
	return sequence

# Check the name length and sequence and return it
def GetNickSequence(nickname):
	seq = str(GetSequence())
	nick = nickname+seq
	nickLength = len(nick)
	if nickLength > 12: # as max. character restriction
		nickLength -= 12
		nick = nickname[:-nickLength]+seq
	return nick

# Check nickname if is available
def createNickname():
	global CreatingNickname
	customName = QtBind.text(gui,tbxNickname) 
	if customName:
		CreatingNickname = GetNickSequence(customName)
	else:
		CreatingNickname = GetRandomNick()
	log("Plugin: Checking nickname ["+CreatingNickname+"]")
	Inject_CheckName(CreatingNickname)

# Kill the bot process
def KillBot():
	log("Plugin: Closing bot...")
	# Suicide :(
	os.kill(os.getpid(),9)

# Execute another bot with the same command line arguments as this one
def RestartBotWithCommandLine():
	# Flag to indicate it can be executed only once
	global isRestarted
	if isRestarted:
		return
	isRestarted = True
	# Get the path and arguments from the current bot
	cmd = ' '.join(get_command_line_args())
	# Run on subprocess to avoid lock
	subprocess.Popen(cmd)
	# Start a timer to close this one
	log("Plugin: Your bot will be closed at 5 seconds..")
	Timer(5.0,KillBot).start()

# ______________________________ Events ______________________________ #

# All packets received from game server will be passed to this function
# Returning True will keep the packet and False will not forward it to the game client
def handle_joymax(opcode,data):
	# Silkbot: Party Matching answers for the "Leader name" step
	if opcode == 0xB06C:
		_on_party_list(data)
		return True
	if opcode == 0xB06D:
		_on_join_result(data)
		return True
	if opcode == 0xB04C:
		_on_item_use(data)
		return True
	if opcode == 0xB475:
		_on_graduate(data)
		return True
	# SERVER_CHARACTER_SELECTION_RESPONSE
	if opcode == 0xB007 and QtBind.isChecked(gui,cbxEnabled):
		# Filter packet parsing
		locale = get_locale()
		if locale == 22:
			locale = 18 # Silkbot: VTC's 0xB007 has the iSRO layout (checked on a recorded list, 2026-11-15)
		try:
			global isCreatingCharacter, isDeletingCharacter
			index = 0 # cursor
			action = data[index]
			index+=1
			success = data[index]
			index+=1
			if action == 1:
				if isCreatingCharacter:
					isCreatingCharacter = False
					if success == 1:
						log("Plugin: Character created successfully!")
					else:
						log("Plugin: Character creation failed")
			elif action == 3:
				if isDeletingCharacter:
					isDeletingCharacter = False
					if success == 1:
						log("Plugin: Character deleted successfully!")
					else:
						log("Plugin: Character deletion failed")
			elif action == 4:
				if isCreatingCharacter:
					if success == 1:
						log("Plugin: Nickname available!")
						CreateCharacter()
					else:
						log("Plugin: Nickname has been already taken!")
						Timer(1.0,createNickname).start()
			elif action == 2:
				if success == 1:
					# Main process
					charList = []
					# Check all characters at selection screen
					nChars = data[index]
					index+=1
					log("Plugin: xAcademy character list: "+ ("None" if not nChars else ""))
					for i in range(nChars):
						# Build character object
						character = {}
						character['model_id'] = struct.unpack_from('<I',data,index)[0]
						index+=4 # model id
						# ReadAscii() / ushort (2) + string (length)
						charLength = struct.unpack_from('<H',data,index)[0]
						index+=2 # name length
						character['name'] = struct.unpack_from('<' + str(charLength) + 's',data,index)[0].decode('cp1252')
						index+= charLength # name
						
						# Parsing differences on iSRO, jSRO and TrSRO
						if locale == 18 or locale == 54 or locale == 56:
							index+=2+struct.unpack_from('<H',data,index)[0]
						
						index+=1 # scale
						character['level'] = data[index]
						index+=1 # level
						index+=8 # exp
						index+=2 # str
						index+=2 # int
						index+=2 # stats

						if locale == 18 or locale == 54 or locale == 56:
							index+=4

						index+=4 # hp
						index+=4 # mp

						if locale == 18 or locale == 54 or locale == 56:
							index+=2

						character['is_deleting'] = data[index]
						index+=1 # isDeleting

						if locale == 18 or locale == 54 or locale == 56:
							index+=4

						if character['is_deleting']:
							minutesLeft = struct.unpack_from('<I',data,index)[0]
							character['deleted_at'] = datetime.now() + timedelta(minutes=minutesLeft)
							index+=4 # minutes left
						
						index+=1 # guildMemberClass
						# isGuildRenameRequired
						if data[index]:
							index+=1
							# guildName
							strLength = struct.unpack_from('<H', data, index)[0]
							index+=(2 + strLength)
						else:
							index+=1

						character['academy_type'] = data[index]
						index+=1 # academyMemberClass
						forCount = data[index]
						index+=1 # item count
						for j in range(forCount):
							index+=4 # RefItemID
							index+=1 # plus
						forCount = data[index]
						index+=1# avatar item count
						for j in range(forCount):
							index+=4 # RefItemID
							index+=1 # plus
						
						# Show info about character
						charList.append(character)
						log(str(i+1)+") "+character['name']+" (Lv."+str(character['level'])+")"+(" [* "+character['deleted_at'].strftime('%H:%M %d/%m/%Y')+"]" if character['is_deleting'] else ""))

					if locale == 18 or locale == 54 or locale == 56:
						index+=1 # unkByte01 / Remove warning

					# Warning to check if the packet has been parsed successfully
					try:
						if i == (nChars-1):
							data[index]
							log("Plugin: [Warning] Packet partially parsed.")
					except:
						try:
							data[index-1]
							# Smooth parsing
						except:
							log("Plugin: [Warning] Packet partially parsed.")

					# Make sure it's not a parsing error
					try:
						# call event
						OnCharacterList(charList)
					except Exception as innerEx:
						log("Plugin: "+str(innerEx))
		except Exception as ex:
			log("Plugin: Error ["+str(ex)+"] - "+pName+" doesn't work at this server!")
			log("If you need support, send me all this via private message:")
			log("Data [" + ("None" if not data else ' '.join('{:02X}'.format(x) for x in data))+"] Locale ["+str(locale)+"]")
	return True


# Called after character list is loaded
def OnCharacterList(CharList):
	# Check chars conditions
	for character in CharList:
		# Avoid check chars being deleted
		if not character['is_deleting']:
			charName = character['name']
			charLevel = character['level']
			charAcademyType = character['academy_type']

			# Conditions for select the character between 40~50 and still on academy
			if charLevel >= 40 and charLevel <= 50 and charAcademyType != 0:
				# Check setting
				if QtBind.isChecked(gui,cbxSelectCharOnAcademy):
					log("Plugin: Selecting character ["+charName+"] (Still on Academy)")
					select_character(charName)
					return

			# Condition for deleting character between 40~50
			if charLevel >= 40 and charLevel <= 50:
				# Check setting
				if QtBind.isChecked(gui,cbxDeleteChar):
					# Try to delete it
					global isDeletingCharacter
					isDeletingCharacter = True
					log("Plugin: Deleting character ["+charName+"] (Between level 40 and 50)")
					Inject_DeleteCharacter(charName)
					# Asking the character list to avoid phbot getting stupid on popup window
					Timer(3.0,Inject_RequestCharacterList).start()
					return

			# Condition to check if character is below 40
			if charLevel < 40:
				# Check setting
				if QtBind.isChecked(gui,cbxSelectChar):
					# Silkbot (user, 2026-11-17): the HIGHEST level under 40, not the first of the list (36, 1, 1, 1 ->
					# the 36; the server's order is not known). Same level: the first of the list.
					best = character
					for other in CharList:
						if not other['is_deleting'] and other['level'] < 40 and other['level'] > best['level']:
							best = other
					charName = best['name']
					log("Plugin: Selecting character ["+charName+"] (Lv."+str(best['level'])+", highest lower than level 40)")
					select_character(charName)
					return

	# Silkbot (user, 2026-11-15): a character is only created when none under level 40 is left (one being deleted
	# does not count); with one, nothing is created and the character is chosen as before (the "Select" tick or
	# Silkbot's own character selection).
	under40 = [c['name'] for c in CharList if not c['is_deleting'] and c['level'] < 40]
	if under40:
		log("Plugin: A character under level 40 exists ("+under40[0]+"): no new character is created.")
		return

	# No conditions triggered
	if len(CharList) < 4:
		# Check setting
		if QtBind.isChecked(gui,cbxCreateChar):
			global isCreatingCharacter
			isCreatingCharacter = True
			# Wait 3 seconds, then start looking for nicknames
			Timer(3.0,createNickname).start()
	else:
		errMessage = "Plugin: Not enough space to create a new character!"
		log(errMessage)

		# Try to show notification
		if QtBind.isChecked(gui,cbxNotification_Full):
			show_notification(pName+' v'+pVersion,errMessage)

		# Log into the file
		if QtBind.isChecked(gui,cbxLog_Full):
			from datetime import datetime
			logText = datetime.now().strftime('%m/%d/%Y - %H:%M:%S')+': '+errMessage
			profileName = QtBind.text(gui,tbxProfileName)
			logText += '\nProfile being used: '+ (profileName if profileName else 'None')
			with open(getPath()+'_log.txt','a') as f:
				f.write(logText)

		# Exit from bot
		if QtBind.isChecked(gui,cbxExit):
			log("Plugin: Your bot will be closed at 5 seconds..")
			Timer(5.0,KillBot).start()

# ______________________________ Silkbot: academy steps ______________________________ #
# The user's rules (2026-11-15). A trainee levels at a guardian's training place; at a level it moves on to another
# guardian. An "If Level" row runs its ticked steps once per character, in this order:
#   "Return town/Out party": return scroll (only out of town) -> wait 10 s -> leave the party (only in town)
#   "Leader name": ask to join the leader's party through Party Matching (in or out of town); not found or refused:
#       again every 20 s (the leader may be disconnected); the next step waits for it
#   "Reverse scroll to Leader": only in town and in the party; to the party's first row (the leader)
# A row that has run is marked done for this character in a file (survives a power cut and a new login) and runs again
# only after its condition stopped being true or its settings were changed. A row stopped half way goes on from
# its step. One row at a time. The bot itself is left alone (a trainee's Training does nothing but accept).
# Only while Start Bot runs.
# Graduation (user, 2026-11-15; packets recorded 17:58:01, A1NSL100): only the trainee can graduate; the game asks
# for a rating of the guardian and then sends one request, 0x7475 04 (answer 0xB475 01). With "Auto graduate level
# 40" (ticked by default) a trainee of level 40-64 of an academy sends it, and 1 minute after the server said yes the account is closed for
# good (Terminate: game and Silkbot closed, no new login by the Manager or Auto login). Also only while Start Bot
# runs; while it runs the level rows wait.
import time as _time

STEP_GAP = 1.0 # seconds between two steps of the engine
JOIN_RETRY = 20.0 # seconds between two searches for the leader's party
PAGE_GAP = 1.5 # seconds between two pages of Party Matching
RETURN_TIMEOUT = 90.0

_state = None # {"name": character, "rows": [{"sig","done","step"}]}
_row_active = -1
_step_since = 0.0
_last_tick = 0.0
_scroll_used = False
_left_party = False
_join = {"next": 0.0, "page": 0, "pages": 1, "waiting": False, "asked": 0.0, "found": None}
_noted = set()
_waiting_bot = [False]
GRAD_RETRY = 60.0 # seconds before the request is sent again when no answer came
GRAD_TRIES = 3 # requests per login at most
GRAD_EXIT = 60.0 # seconds from "graduated" to Terminate (user)
_town_centre = [False] # this row run already made the town its training centre
_grad = {"name": None, "sent": 0.0, "tries": 0, "done": 0.0, "off": False, "closing": False}
_ops_seen = [None]
_rev = {"sent": 0.0, "tries": 0, "next": 0.0, "arrived": False}
REVERSE_WAIT = 30.0 # seconds for the teleport after a reverse scroll
TOWN_WAIT = 10.0 # seconds in town before a done row goes to the leader again
_again = {"check": False, "town": None, "town_since": 0.0}
REVERSE_TRIES = 3

def _note(key, text):
	# one log line per key and step, not one per tick
	if key in _noted:
		return
	_noted.add(key)
	log("Plugin: [TrAcademy] " + text)

def _row(i):
	return {
		"on": QtBind.isChecked(gui,cbxLevel[i]),
		"op": QtBind.text(gui,cmbOperator[i]) or "=",
		"level": QtBind.text(gui,tbxLevel[i]).strip(),
		"level2": QtBind.text(gui,tbxLevel2[i]).strip(),
		"town": QtBind.isChecked(gui,cbxReturnTown[i]),
		"use_leader": QtBind.isChecked(gui,cbxLeader[i]),
		"leader": QtBind.text(gui,tbxLeader[i]).strip(),
		"reverse": QtBind.isChecked(gui,cbxReverseLeader[i]),
	}

def _sig(row):
	return json.dumps(row, sort_keys=True)

MAX_LEVEL = 200

def _range(row):
	# The levels a row is for, both ends counted; None = row off or not filled in.
	if not row["on"] or not row["level"].isdigit():
		return None
	n = int(row["level"])
	op = row["op"]
	if op == "between":
		if not row.get("level2","").isdigit():
			return None
		m = int(row["level2"])
		return (min(n, m), max(n, m))
	return {"<": (1, n-1), "<=": (1, n), "=": (n, n), ">": (n+1, MAX_LEVEL), ">=": (n, MAX_LEVEL)}.get(op)

def _holds(level, row):
	r = _range(row)
	return r is not None and r[0] <= level <= r[1]

def _winner(rows, level):
	# The user's rule (2026-11-15) for rows that overlap ("= 1", ">= 20", ">= 34" at level 35): one row only, the
	# one made for the fewest levels (the most exact); two alike: the lower row. It does not depend on the order
	# the rows were typed in. -1 = no row is for this level.
	best = -1
	for i, row in enumerate(rows):
		if not _holds(level, row) or not _steps(row):
			continue
		r = _range(row)
		if best < 0 or (r[1] - r[0]) <= (_range(rows[best])[1] - _range(rows[best])[0]):
			best = i
	return best

def _warn_overlap(rows):
	for a in range(len(rows)):
		for b in range(a+1, len(rows)):
			ra, rb = _range(rows[a]), _range(rows[b])
			if ra and rb and ra[0] <= rb[1] and rb[0] <= ra[1]:
				log("Plugin: [TrAcademy] Rows %d and %d are both for levels %d-%d: there the row for fewer levels is used. Use \"between\" to keep them apart." % (a+1, b+1, max(ra[0], rb[0]), min(ra[1], rb[1])))

def _steps(row):
	steps = []
	if row["town"]:
		steps += ["return", "wait", "leave"]
	if row["use_leader"] and row["leader"]:
		steps.append("join")
	if row["reverse"]:
		steps.append("reverse")
	return steps

def _state_file(name):
	return getPath() + "state_" + name + ".json"

def _load_state(name):
	global _state
	_state = {"name": name, "rows": [{"sig": "", "done": False, "step": 0} for i in range(LEVEL_ACTIONS)]}
	try:
		if os.path.exists(_state_file(name)):
			with open(_state_file(name),"r") as f:
				data = json.load(f)
			for i, r in enumerate(data.get("rows", [])[:LEVEL_ACTIONS]):
				_state["rows"][i].update(r)
	except Exception as ex:
		log("Plugin: [TrAcademy] state of " + name + " not read (" + str(ex) + "), starting fresh")

def _save_state():
	try:
		with open(_state_file(_state["name"]),"w") as f:
			f.write(json.dumps(_state, indent=2))
	except Exception as ex:
		log("Plugin: [TrAcademy] state not saved: " + str(ex))

def _party_names():
	return [str(m.get("name","")) for m in get_party().values()]

def _next_step(i):
	global _step_since, _scroll_used, _left_party
	_state["rows"][i]["step"] += 1
	_save_state()
	_step_since = _time.time()
	_scroll_used = False
	_left_party = False

def _finish(i, row):
	global _row_active
	_state["rows"][i]["done"] = True
	_state["rows"][i]["step"] = 0
	_save_state()
	_town_centre[0] = False
	_row_active = -1
	_again["check"] = False
	log("Plugin: [TrAcademy] Row " + str(i+1) + " (level " + row["op"] + " " + row["level"] + ") done.")

def event_loop():
	global _last_tick, _row_active, _step_since
	now = _time.time()
	if now - _last_tick < STEP_GAP:
		return
	_last_tick = now
	ops = [QtBind.text(gui,cmbOperator[i]) for i in range(LEVEL_ACTIONS)]
	if ops != _ops_seen[0]:
		_ops_seen[0] = ops
		refresh_rules() # the second level box follows "between"
	_auto_save(now)
	if not QtBind.isChecked(gui,cbxEnabled):
		return
	# Silkbot (user, 2026-11-15): the "If Level" rows only run while Start Bot runs (a row half done waits).
	if get_status() != "botting":
		if not _waiting_bot[0]:
			_waiting_bot[0] = True
			log("Plugin: [TrAcademy] The level rows wait for Start Bot.")
		return
	_waiting_bot[0] = False
	data = get_character_data()
	if not data or not data.get("name"):
		return
	if _state is None or _state["name"] != data["name"]:
		_load_state(data["name"])
		_row_active = -1
		_town_centre[0] = False
		_again["check"] = True
		_again["town"] = None
	level = int(data.get("level") or 0)
	if _graduate_tick(data["name"], level, now):
		return

	# Marks: a row whose settings changed starts fresh; a done row whose condition is no longer true may run again.
	rows = [_row(i) for i in range(LEVEL_ACTIONS)]
	changed = False
	for i, row in enumerate(rows):
		st = _state["rows"][i]
		if st["sig"] != _sig(row):
			st.update({"sig": _sig(row), "done": False, "step": 0})
			changed = True
		elif st["done"] and not _holds(level, row):
			st.update({"done": False, "step": 0})
			changed = True
	if changed:
		_save_state()
		_warn_overlap(rows)
	win = _winner(rows, level)

	# Came to town (first tick after the login, or from outside: died and returned) -> look at the done rows again.
	town_now = in_town()
	if _again["town"] is None or (town_now and not _again["town"]):
		_again["town_since"] = now
		if _again["town"] is not None:
			_again["check"] = True
	_again["town"] = town_now
	if _row_active < 0 and _again["check"]:
		_go_again(rows, level, town_now, now)

	if _row_active < 0:
		for i, row in enumerate(rows):
			if i == win and not _state["rows"][i]["done"]:
				_row_active = i
				_step_since = now
				log("Plugin: [TrAcademy] Level " + str(level) + ": row " + str(i+1) + " (level " + row["op"] + " " + row["level"] + "), steps " + ", ".join(_steps(row)) + ".")
				break
		if _row_active < 0:
			return

	i = _row_active
	row = rows[i]
	steps = _steps(row)
	step = _state["rows"][i]["step"]
	if step >= len(steps):
		_finish(i, row)
		return
	_do_step(i, row, steps[step], now)

def _do_step(i, row, step, now):
	global _scroll_used, _left_party
	town = in_town()
	if step == "return":
		if town:
			_next_step(i)
			return
		if not _scroll_used:
			if not use_return_scroll():
				_note("noscroll" + str(i), "No return scroll could be used: the row waits (again at the next try).")
				return
			_scroll_used = True
			log("Plugin: [TrAcademy] Return scroll used.")
		elif now - _step_since > RETURN_TIMEOUT:
			log("Plugin: [TrAcademy] Not in town " + str(int(RETURN_TIMEOUT)) + " s after the scroll: using it again.")
			_scroll_used = False
			globals()["_step_since"] = now
		return
	if step == "wait":
		if now - _step_since >= 10:
			_next_step(i)
		return
	if step == "leave":
		if not town:
			_note("leave_out" + str(i), "Out of town: leaving the party is only done in town; skipped.")
			_next_step(i)
			return
		if not get_party():
			# In town and out of the party: this place is the training centre, so Training does not walk the
			# character to the old centre (where an earlier reverse scroll arrived) while the leader is searched for.
			if not _town_centre[0]:
				_town_centre[0] = True
				_centre_here("Out of the party in town")
			_next_step(i)
			return
		if not _left_party:
			leave_party()
			_left_party = True
			log("Plugin: [TrAcademy] Left the party.")
		elif now - _step_since > 15:
			_left_party = False # ask again
		return
	if step == "join":
		if town and not _town_centre[0]:
			# Same reason as after leaving the party: Training must not walk away while the leader is searched for.
			_town_centre[0] = True
			_centre_here("Searching for the leader's party in town")
		names = [n.lower() for n in _party_names()]
		if row["leader"].lower() in names:
			log("Plugin: [TrAcademy] In the party of " + row["leader"] + ".")
			_next_step(i)
			return
		_join_tick(row["leader"], now)
		return
	if step == "reverse":
		_reverse_step(i, town, now)
		return

def _graduate_tick(name, level, now):
	# True = graduation runs (or is done): the level rows wait.
	if _grad["name"] != name:
		_grad.update({"name": name, "sent": 0.0, "tries": 0, "done": 0.0, "off": False, "closing": False})
	if _grad["done"]:
		if not _grad["closing"] and now - _grad["done"] >= GRAD_EXIT:
			_grad["closing"] = True
			log("Plugin: [TrAcademy] Graduated " + str(int(GRAD_EXIT)) + " s ago: Terminate (no new login).")
			if not terminate("TrAcademy: graduated"):
				log("Plugin: [TrAcademy] Terminate failed (this Silkbot is older than 2026-11-15 18:00?): close the bot by hand.")
		return True
	if level >= 65 and QtBind.isChecked(gui,cbxGraduate65):
		_note("grad65", "Level " + str(level) + ": the level 65 graduation is not built yet (its packets are not recorded).")
		return False
	if _grad["off"] or not QtBind.isChecked(gui,cbxGraduate40) or not (40 <= level < 65):
		return False
	rank = get_academy_rank()
	if rank < 0:
		_note("grad_none", "Level " + str(level) + ": not in an academy (or the Academy tab has no data yet): no graduation.")
		return False
	if rank == 0:
		_note("grad_guardian", "This character is the guardian of its academy: only a trainee can graduate.")
		return False
	if _grad["sent"] and now - _grad["sent"] < GRAD_RETRY:
		return True
	if _grad["tries"] >= GRAD_TRIES:
		_grad["off"] = True
		log("Plugin: [TrAcademy] Graduation: no answer to " + str(GRAD_TRIES) + " requests; not tried again in this login.")
		return False
	_grad["tries"] += 1
	_grad["sent"] = now
	academy_graduate()
	log("Plugin: [TrAcademy] Level " + str(level) + ": graduation requested (" + str(_grad["tries"]) + "/" + str(GRAD_TRIES) + ").")
	return True

def _on_graduate(data):
	# 0xB475: 01 = graduated; anything else = refused (the code is logged). Only an answer to our own request counts.
	if not _grad["sent"] or _grad["done"] or _time.time() - _grad["sent"] > 30:
		return
	if len(data) >= 1 and data[0] == 1:
		_grad["done"] = _time.time()
		log("Plugin: [TrAcademy] Graduated. Silkbot closes in " + str(int(GRAD_EXIT)) + " s (Terminate, no new login).")
		return
	_grad["off"] = True
	log("Plugin: [TrAcademy] Graduation refused by the server [" + " ".join("%02X" % b for b in data) + "]; not tried again in this login.")

def _centre_here(why):
	pos = get_position()
	if not pos.get("region"):
		return False
	if set_training_position(pos["region"], pos["x"], pos["y"], pos["z"]):
		log("Plugin: [TrAcademy] " + why + ": the training centre is this place now (region %d, x %.0f, y %.0f)." % (pos["region"], pos["x"], pos["y"]))
	else:
		log("Plugin: [TrAcademy] " + why + ", but the training centre could not be set here.")
	return True

# Called by Silkbot when the character entered the game
def joined_game():
	_again["check"] = True
	_again["town"] = None
	_town_centre[0] = False

def _go_again(rows, level, town, now):
	# The user's rules (2026-11-15) for a row that is done while its condition still holds, looked at when the
	# character entered the game and when it came to town (died and returned):
	#   out of town at the login: no scroll; the place becomes the training centre again (a reverse scroll may
	#       have been used right before a disconnect, the centre not set yet);
	#   in town: TOWN_WAIT s later the row runs again from "join the leader's party" (no return scroll, the party
	#       is only joined when the character is not in it), then the reverse scroll to the leader.
	for i, row in enumerate(rows):
		st = _state["rows"][i]
		if i != _winner(rows, level) or not st["done"]:
			continue
		steps = _steps(row)
		first = min([steps.index(x) for x in ("join", "reverse") if x in steps] or [-1])
		if first < 0:
			continue
		if not town:
			if "reverse" in steps:
				_centre_here("Row " + str(i+1) + " is done and the character is out of town")
			_again["check"] = False
			return
		if not _town_centre[0]:
			# At once, not after TOWN_WAIT: Training would walk to the old centre in the meantime.
			_town_centre[0] = True
			_centre_here("Row " + str(i+1) + " is done and the character is in town")
		if now - _again["town_since"] < TOWN_WAIT:
			return # asked again at the next tick
		st.update({"done": False, "step": first})
		_save_state()
		_again["check"] = False
		log("Plugin: [TrAcademy] Row " + str(i+1) + " is done but the character is in town: going to the leader again (" + ", ".join(steps[first:]) + ").")
		return
	_again["check"] = False

def _reverse_reset():
	_rev.update({"sent": 0.0, "tries": 0, "next": 0.0, "arrived": False})

def _reverse_step(i, town, now):
	# Reverse return scroll "to a party member" -> the party's first row (the leader). Only in town and in a party.
	# At most REVERSE_TRIES uses; each waits REVERSE_WAIT s for the teleport.
	if _rev["sent"]:
		if _rev["arrived"]:
			# Silkbot (user, 2026-11-15): Start Bot needs a training centre, and Training walked the character back
			# to the old one (set in town) right after the teleport. The place of arrival becomes the training
			# centre: the trainee stays with the leader.
			if not _centre_here("Teleported to the leader"):
				return # position not known yet: next tick
			_reverse_reset()
			_next_step(i)
		elif now - _rev["sent"] > REVERSE_WAIT:
			_rev["sent"] = 0.0
			_rev["next"] = now
			if _rev["tries"] >= REVERSE_TRIES:
				log("Plugin: [TrAcademy] No teleport after " + str(REVERSE_TRIES) + " reverse scrolls: this step is given up.")
				_reverse_reset()
				_next_step(i)
			else:
				log("Plugin: [TrAcademy] No teleport " + str(int(REVERSE_WAIT)) + " s after the reverse scroll: trying again.")
		return
	if not town:
		# Out of town at this step: the scroll was used before a disconnect, or the character is at the ground
		# already. No scroll; this place is the training centre.
		if not _centre_here("Out of town at the reverse step, no scroll used"):
			return
		_reverse_reset()
		_next_step(i)
		return
	party = list(get_party().values())
	if not party:
		_note("rev_noparty" + str(i), "Not in a party: the reverse scroll to the leader waits.")
		return
	if now < _rev["next"]:
		return
	leader = party[0].get("name","")
	me = (get_character_data() or {}).get("name","")
	if leader.lower() == me.lower():
		log("Plugin: [TrAcademy] This character leads the party: no reverse scroll.")
		_reverse_reset()
		_next_step(i)
		return
	_rev["arrived"] = False
	if reverse_return(2, leader):
		_rev["sent"] = now
		_rev["tries"] += 1
		log("Plugin: [TrAcademy] Reverse scroll to the leader " + leader + " (try " + str(_rev["tries"]) + ").")
	else:
		_rev["next"] = now + REVERSE_WAIT # the layer logged why (no scroll, not in the party...)

# Called by Silkbot after every teleport
def teleported():
	if _rev["sent"]:
		_rev["arrived"] = True

def _on_item_use(data):
	# 0xB04C: 01 = used, 02 <code u16> = refused
	if _rev["sent"] and len(data) >= 3 and data[0] == 2:
		code = struct.unpack_from("<H", data, 1)[0]
		log("Plugin: [TrAcademy] The server refused the reverse scroll (code 0x%04X)." % code)
		_rev["sent"] = 0.0
		_rev["next"] = _time.time() + REVERSE_WAIT
		if _rev["tries"] >= REVERSE_TRIES:
			_rev["next"] = 0.0
			_rev["sent"] = _time.time() - REVERSE_WAIT - 1 # the step gives up at its next tick

def _join_tick(leader, now):
	j = _join
	if j["waiting"]:
		if now - j["asked"] > 15:
			j["waiting"] = False # no answer: search again later
			j["next"] = now + JOIN_RETRY
		return
	if now < j["next"]:
		return
	# Ask for the next page of Party Matching (answer: 0xB06C in handle_joymax).
	j["next"] = now + PAGE_GAP
	inject_joymax(0x706C, struct.pack("<B", j["page"]), False)
	j["leader"] = leader

def _on_party_list(data):
	# 0xB06C: 01 pageCount page count, entries: id u32, leader uid u32, u32, str leader, race, members, settings,
	# purpose, min level, max level, str title (VTC, checked on a recorded list).
	j = _join
	if "leader" not in j or j.get("waiting"):
		return
	try:
		if data[0] != 1:
			return
		pages, page, count = data[1], data[2], data[3]
		i = 4
		for n in range(count):
			pid = struct.unpack_from("<I", data, i)[0]
			i += 12
			ln = struct.unpack_from("<H", data, i)[0]
			name = data[i+2:i+2+ln].decode("cp1258", errors="replace")
			i += 2 + ln + 6
			tl = struct.unpack_from("<H", data, i)[0]
			i += 2 + tl
			if name.lower() == j["leader"].lower():
				log("Plugin: [TrAcademy] " + name + "'s party found (Party Matching " + str(pid) + "): asking to join.")
				inject_joymax(0x706D, struct.pack("<I", pid), False)
				j.update({"waiting": True, "asked": _time.time(), "page": 0})
				return
		if page + 1 < pages:
			j["page"] = page + 1
		else:
			j["page"] = 0
			j["next"] = _time.time() + JOIN_RETRY
			_note("notfound" + j["leader"] + str(int(_time.time() // 300)), j["leader"] + " has no party on Party Matching yet: searching again every 20 s, without a limit (the leader may log in later).")
	except Exception as ex:
		log("Plugin: [TrAcademy] Party Matching list not read: " + str(ex))

def _on_join_result(data):
	# 0xB06D: 01 then 1 accepted, 0 refused, 2 no answer
	j = _join
	if not j.get("waiting"):
		return
	j["waiting"] = False
	accepted = len(data) > 1 and data[0] == 1 and data[1] == 1
	if not accepted:
		j["next"] = _time.time() + JOIN_RETRY
		log("Plugin: [TrAcademy] Join request not accepted: again in 20 s.")
	else:
		log("Plugin: [TrAcademy] Join request accepted.")

# Silkbot: the character the bot was started for (Manager "Character", command line -c / --character), else "".
def _silkbot_launch_character():
	args = get_command_line_args()
	for i in range(1, len(args)):
		a = args[i].strip('"')
		if a.lower() in ("-c", "--character") and i + 1 < len(args):
			return args[i+1].strip('"').strip()
		if a.lower().startswith("--character="):
			return a[12:].strip()
	return ""

# Plugin loading ...
log('Plugin: '+pName+' v'+pVersion+' successfully loaded')

# Check configs folder
if os.path.exists(getPath()):
	useDefaultConfig = True 
	# Try to load config through command line
	bot_args = get_command_line_args()
	if bot_args:
		for i in range(len(bot_args)):
			param = bot_args[i].lower()
			if param.startswith('-xacademy-config='):
				# remove command
				configName = param[17:]
				# try to load config file
				if loadConfigs(configName):
					log("Plugin: "+pName+" profile ["+configName+"] loaded from commandline")
					useDefaultConfig = False
				else:
					log("Plugin: "+pName+" profile ["+configName+"] not found")
				break
	if useDefaultConfig:
		# Silkbot (2026-11-15, user): one config per character when the Manager starts the bot with a character
		# ("NxTrAcademy.json", a guardian), else one per profile ("Profile-hocvienTrAcademy.json", academy accounts
		# leave the character empty because their characters are created and deleted). A name file that does not
		# exist yet: a character starts from the defaults ("Enabled Academy" off), a profile from the old shared
		# xAcademy.json (the settings made before this change). Saves go to that name (the profile name box).
		_launchChar = _silkbot_launch_character()
		_cfgName = (_launchChar if _launchChar else "Profile-" + get_profile()) + "TrAcademy"
		if loadConfigs(_cfgName):
			log("Plugin: "+pName+" config ["+_cfgName+"] loaded")
		else:
			if not _launchChar:
				loadConfigs()
			QtBind.setText(gui,tbxProfileName,_cfgName)
			saveConfigs(_cfgName)
			log("Plugin: "+pName+" config ["+_cfgName+"] created" + ("" if _launchChar else " from the shared config"))

else:
	loadDefaultConfig()
	# Creating configs folder
	os.makedirs(getPath())
	log('Plugin: "'+pName+'" folder has been created')
	# Silkbot: the config of this character / profile (see above), saved under its name from the start.
	_cfgName = (_silkbot_launch_character() or "Profile-" + get_profile()) + "TrAcademy"
	QtBind.setText(gui,tbxProfileName,_cfgName)
	saveConfigs(_cfgName)

# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 lzUVG0k7BhwAL5YCXJxNIrQbA8QUN1wrT_FgTxpX6zyMIpQoCKL0sFk4lVPzLbXYdIN2XmbNut8RFtNAHH-xvQ
