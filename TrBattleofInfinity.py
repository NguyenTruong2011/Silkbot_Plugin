# Name: TrBattleofInfinity
# Description: Battle of Infinity (Battlefield of Infinity): registers at the Arena Manager, takes the morph, fights the stages, picks the rewards, again until the day's entries are used.
# Author: Silkbot
# Version: 1.3
#
# Silkbot edition (S69, 2026-12-05) of the phBot plugin 'Battle of Infinity' 1.11 (BattleofInfinity.py, first
# written by Bunker141, github.com/Bunker141/Phbot-Plugins). Silkbot's phBot compatibility layer runs it.
# Changed for Silkbot (each place is marked "S69"):
# - no update check on GitHub at load (it pointed at the original author's file);
# - "Terminate Bot when finished" closes Silkbot the Silkbot way (no new login), not with a process kill (the Manager
#   would take that for a crash and log in again);
# - the training centre the plugin moves into the arena to pick the rewards is put back afterwards (Silkbot keeps
#   the centre in the character's settings, phBot switched profiles instead);
# - registration refused 3 times in a row: tried again every 60 s instead of every 4 s (not for "the party master
#   must enter first");
# - NPCs and morphstones are also found by their game code, and only one is used.
# - 1.1 (2026-12-26): the settings save themselves, per character: 1 s after the last change the file
#   User\PyPlugins\Battle of Infinity\<server>_<character>.json is written, only when something really changed.
#   Level and morph are saved too (before: never, and everything else only with Start). What the plugin ticks by
#   itself (by level, solo -> party, "BOI" in a script, finished) is not taken for the player's choice.
# - 1.2 (2026-12-30): the script command BOI only starts the plugin, it never stops one that runs (Training can run a
#   script that ends in a town twice: the second BOI line pressed Stop half a second after the first pressed Start);
#   Start pressed inside the arena no longer leaves the button on "Stop" with nothing running.
# - 1.3 (2026-12-31): "Party mode profile" and "Training profile" change the Silkbot profile (empty = the profile in
#   use stays); entries used up: party mode only when "Change to party mode" is ticked, "Terminate Bot when finished"
#   works at every level, and with nothing ticked the plugin stops instead of registering every 60 s.
# Script command, as in phBot: BOI,solo,A / BOI,party,B (walk / town scripts).

__silkbot_name__ = 'TrBattleofInfinity'

from phBot import *
import QtBind
from threading import Timer
import struct
import json
import os
import urllib.request
import random
from operator import add, sub

name = 'Battle of Infinity'
version = 1.3  # S69: Silkbot numbers its plugins from 1.0 (the phBot original was 1.11)
NewestVersion = 0
RegRefusals = 0  # S69: registrations refused in a row
RegSlowDelay = 60000  # S69: ms between tries after 3 refusals in a row
SavedArea = None  # S69: the training area before the plugin moved it into the arena
path = get_config_dir() + name + "\\"

# S69 (2026-12-26): settings that save themselves, see SilkbotAutosave
PlayerChoice = None   # (level, morph) the player ticked; None = never chosen: by level
PluginChoice = None   # (level, morph) the plugin ticked by itself; not saved

Started = False
Registering = False
Attacking = False
Picking = False
WaitingforParty = False
Inside = False
SkillDelay = 500
RegDelay = 4000
DelayCounter = 0
ChangeAreaAttempts = 0
MoveAttempts = 0
GettingMorph = False
Backup = None
UnstuckAfter = 3.0
AttackAttempts = 0

SoloCount = 0
PartyCount = 0

CastSkills = []
ActiveSkills = []
MorphID = 0

gui = QtBind.init(__name__, name)

# S69 (2026-12-05): laid out again for Silkbot (user's screenshot: boxes and labels on top of each other). Silkbot's
# check boxes are 22 px high and as wide as their text, wider than phBot's, and a label made before an input box
# covered it. Three columns on the left (level, morph A, morph B), rows 24 px apart, the options from x 465, every
# input box beside its label. Checked with a scratch drawing of the same SDUI controls: no control overlaps another.
lbl = QtBind.createLabel(gui,'Attack Radius',465,17)
txtRadius = QtBind.createLineEdit(gui,"40",555,15,50,22)

lbl = QtBind.createLabel(gui,'Wait for',465,47)
txtPartyMembers = QtBind.createLineEdit(gui,"1",520,45,40,22)
lbl = QtBind.createLabel(gui,'party members to enter before starting',566,47)
lbl = QtBind.createLabel(gui,'* do not count this character',465,70)

cbxChange = QtBind.createCheckBox(gui, 'cbxChange_clicked','Change to party mode when solo is complete', 465, 100)
lbl = QtBind.createLabel(gui,'Party mode profile',490,128)
txtPartyProfile = QtBind.createLineEdit(gui,"",606,126,120,22)

cbxFinished = QtBind.createCheckBox(gui, 'cbxFinished_clicked','Return and start bot when finished', 465, 158)
lbl = QtBind.createLabel(gui,'Training profile',490,186)
txtFinishedProfile = QtBind.createLineEdit(gui,"",606,184,120,22)
cbxTerminate = QtBind.createCheckBox(gui, 'cbxTerminate_clicked','Terminate Bot when finished', 465, 216)
cbxUseHighSkills = QtBind.createCheckBox(gui, 'cbxUseHighSkills_','Always Use Highest Skills', 465, 246)
cbxRandomTarget = QtBind.createCheckBox(gui, 'cbxRandomTarget_','Select Random Target', 465, 276)

lbl = QtBind.createLabel(gui,'Current Stage:',10,277)
# S69: a Silkbot label keeps the width of its first text; made with the longest text it shows ("Finished"), then 0.
lblStage = QtBind.createLabel(gui,'Finished',100,277)
QtBind.setText(gui,lblStage,'0')

cbxSolo71to80 = QtBind.createCheckBox(gui, 'cbxSolo71to80_clicked','Solo Level (71-80)', 10, 15)
cbxPT71to80 = QtBind.createCheckBox(gui, 'cbxPT71to80_clicked','Party Level (71-80)', 10, 39)
cbxYeoha = QtBind.createCheckBox(gui, 'cbxYeoha_clicked','Yeoha (A)', 165, 27)
cbxSeiren = QtBind.createCheckBox(gui, 'cbxSeiren_clicked','Seiren (B)', 310, 27)

cbxSolo81to90 = QtBind.createCheckBox(gui, 'cbxSolo81to90_clicked','Solo Level (81-90)', 10, 70)
cbxPT81to90 = QtBind.createCheckBox(gui, 'cbxPT81to90_clicked','Party Level (81-90)', 10, 94)
cbxNiyaShaman = QtBind.createCheckBox(gui, 'cbxNiyaShaman_clicked','Niya Shaman (A)', 165, 82)
cbxSlaveWatcher = QtBind.createCheckBox(gui, 'cbxSlaveWatcher_clicked','Slave Watcher (B)', 310, 82)

cbxSolo91to100 = QtBind.createCheckBox(gui, 'cbxSolo91to100_clicked','Solo Level (91-100)', 10, 125)
cbxPT91to100 = QtBind.createCheckBox(gui, 'cbxPT91to100_clicked','Party Level (91-100)', 10, 149)
cbxDemonShaitan = QtBind.createCheckBox(gui, 'cbxDemonShaitan_clicked','Demon Shaitan (A)', 165, 137)
cbxImhotep = QtBind.createCheckBox(gui, 'cbxImhotep_clicked','Imhotep (B)', 310, 137)

cbxSolo101to110 = QtBind.createCheckBox(gui, 'cbxSolo101to110_clicked','Solo Level (101-110)', 10, 180)
cbxPT101to110 = QtBind.createCheckBox(gui, 'cbxPT101to110_clicked','Party Level (101-110)', 10, 204)
cbxNephthys = QtBind.createCheckBox(gui, 'cbxNephthys_clicked','Nephthys (A)', 165, 192)
cbxTombSnakeLady = QtBind.createCheckBox(gui, 'cbxTombSnakeLady_clicked','Tomb Snake Lady (B)', 310, 192)

buttonStartStop = QtBind.createButton(gui, 'button_start', '  Start  ', 10, 240)

RegCheckBoxes = [cbxSolo71to80,cbxPT71to80,cbxSolo81to90,cbxPT81to90,cbxSolo91to100,cbxPT91to100,cbxSolo101to110,cbxPT101to110]
MorphCheckBoxes = [cbxYeoha,cbxSeiren,cbxNiyaShaman,cbxSlaveWatcher,cbxDemonShaitan,cbxImhotep,cbxNephthys,cbxTombSnakeLady]
# S69: how they are called in the settings file, in the same order
RegNames = ['Solo 71-80','Party 71-80','Solo 81-90','Party 81-90','Solo 91-100','Party 91-100','Solo 101-110','Party 101-110']
MorphNames = ['Yeoha','Seiren','Niya Shaman','Slave Watcher','Demon Shaitan','Imhotep','Nephthys','Tomb Snake Lady']

#type checkboxes
def cbxSolo71to80_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxYeoha,cbxSeiren)
		ClearGUI('Reg',cbxSolo71to80)
def cbxPT71to80_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxYeoha,cbxSeiren)
		ClearGUI('Reg',cbxPT71to80)
def cbxSolo81to90_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxNiyaShaman,cbxSlaveWatcher)
		ClearGUI('Reg',cbxSolo81to90)
def cbxPT81to90_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxNiyaShaman,cbxSlaveWatcher)
		ClearGUI('Reg',cbxPT81to90)
def cbxSolo91to100_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxDemonShaitan,cbxImhotep)
		ClearGUI('Reg',cbxSolo91to100)
def cbxPT91to100_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxDemonShaitan,cbxImhotep)
		ClearGUI('Reg',cbxPT91to100)
def cbxSolo101to110_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxNephthys,cbxTombSnakeLady)
		ClearGUI('Reg',cbxSolo101to110)
def cbxPT101to110_clicked(checked):
	if checked:
		ClearGUI('Morph',cbxNephthys,cbxTombSnakeLady)
		ClearGUI('Reg',cbxPT101to110)

#morph checkboxes...tard proof?
def cbxYeoha_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo71to80) or QtBind.isChecked(gui,cbxPT71to80):
		if checked:
			ClearGUI('Morph',cbxYeoha)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxYeoha,False)
def cbxSeiren_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo71to80) or QtBind.isChecked(gui,cbxPT71to80):
		if checked:
			ClearGUI('Morph',cbxSeiren)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxSeiren,False)
def cbxNiyaShaman_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo81to90) or QtBind.isChecked(gui,cbxPT81to90):
		if checked:
			ClearGUI('Morph',cbxNiyaShaman)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxNiyaShaman,False)
def cbxSlaveWatcher_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo81to90) or QtBind.isChecked(gui,cbxPT81to90):
		if checked:
			ClearGUI('Morph',cbxSlaveWatcher)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxSlaveWatcher,False)
def cbxDemonShaitan_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo91to100) or QtBind.isChecked(gui,cbxPT91to100):
		if checked:
			ClearGUI('Morph',cbxDemonShaitan)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxDemonShaitan,False)
def cbxImhotep_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo91to100) or QtBind.isChecked(gui,cbxPT91to100):
		if checked:
			ClearGUI('Morph',cbxImhotep)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxImhotep,False)
def cbxNephthys_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo101to110) or QtBind.isChecked(gui,cbxPT101to110):
		if checked:
			ClearGUI('Morph',cbxNephthys)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxNephthys,False)
def cbxTombSnakeLady_clicked(checked):
	if QtBind.isChecked(gui,cbxSolo101to110) or QtBind.isChecked(gui,cbxPT101to110):
		if checked:
			ClearGUI('Morph',cbxTombSnakeLady)
	else:
		log('Plugin: Wrong Selection!')
		QtBind.setChecked(gui,cbxTombSnakeLady,False)

def cbxTerminate_clicked(checked):
	if checked:
		QtBind.setChecked(gui,cbxFinished,False)

def cbxFinished_clicked(checked):
	if checked:
		QtBind.setChecked(gui,cbxTerminate,False)

def ClearGUI(type,DontClear,DontClear2=None):
	if type == 'Reg':
		for cbx in RegCheckBoxes:
			if cbx != DontClear and cbx != DontClear2:
				QtBind.setChecked(gui,cbx,False)
	elif type == 'Morph':
		for cbx in MorphCheckBoxes:
			if cbx != DontClear and cbx != DontClear2:
				QtBind.setChecked(gui,cbx,False)

def button_start():
	global Started, Registering, Attacking, WaitingforParty, Picking, Inside, RegRefusals
	stop_bot()
	RegRefusals = 0  # S69
	if NewestVersion > int(str(version).replace(".","")):
		log('Plugin: There is an update avaliable for [%s]!' % name)
	if Started == False:
		if OptionsSelected():
			if not get_character_data():  # S69: before, an error in the log
				log('Plugin: Enter the game first')
				return
			if WheresWaldo():  # S69 (1.2): not started, so the button stays "Start"
				log('Plugin: Start the Plugin Outside!')
				return
			Started = True
			QtBind.setText(gui,buttonStartStop,'  Stop  ')
			Registering = True
			return
	elif Started == True:
		StopPlugin()

def StopPlugin():
	global Started, Registering, Attacking, WaitingforParty, Picking, Inside
	Started = False
	Attacking = False
	Registering = False
	WaitingforParty = False
	Picking = False
	Inside = False
	QtBind.setText(gui,buttonStartStop,'  Start  ')
	RestoreTrainingArea()  # S69

# ---- S69 (1.3): Silkbot's own profiles in place of phBot's set_profile ----
def SilkbotCore():
	# RSBot.Core of the running Silkbot; "RSBot" in sys.modules is the Python API, so it is put aside for the import
	import importlib, sys
	saved = sys.modules.pop('RSBot', None)
	try:
		return [importlib.import_module(n) for n in ('RSBot.Core', 'RSBot.Core.Components', 'RSBot.Core.Event')]
	finally:
		if saved is not None:
			sys.modules['RSBot'] = saved

def PluginTicked(core, comp, profile):
	# the plugins of a profile are the ticked ones in its settings file; a file that cannot be read = not ticked
	character = str(comp.ProfileManager.SelectedCharacter or '')
	with open(str(core.GlobalConfig.S69_FileFor(profile, character)), 'r', encoding='utf-8-sig') as f:
		data = json.load(f)
	names = str(data.get('Silkbot.Python.S69_Enabled', data.get('RSBot.Python.S69_Enabled', '')))
	return (__silkbot_name__ + '.py').lower() in [n.strip().lower() for n in names.split('|')]

def ChangeProfile(name, goesOn):
	# goesOn = the plugin works on after the change: it must be ticked in the new profile, else Silkbot switches it off.
	# Refused = the reason in the log, the profile in use stays.
	name = name.strip()
	if not name:
		return False
	try:
		core, comp, event = SilkbotCore()
		found = [str(p) for p in comp.ProfileManager.Profiles if str(p).lower() == name.lower()]
		if not found:
			log('Plugin: There is no profile [%s], the profile in use stays' % name)
			return False
		if found[0] == str(comp.ProfileManager.SelectedProfile):
			return True
		if goesOn and not PluginTicked(core, comp, found[0]):
			log('Plugin: %s is not ticked in profile [%s], the profile in use stays. Tick it there first' % (__silkbot_name__, found[0]))
			return False
		log('Plugin: Changing to profile [%s]' % found[0])
		event.EventManager.FireEvent('OnS69ChangeProfile', found[0])
		return True
	except Exception as ex:
		log('Plugin: The profile could not be changed to [%s] (%s: %s)' % (name, type(ex).__name__, ex))
		return False

def PartyChosen():
	return any(QtBind.isChecked(gui,cbx) for cbx in (cbxPT71to80,cbxPT81to90,cbxPT91to100,cbxPT101to110))

def EntriesUsed():
	# solo used up: party mode when it is ticked; everything used up: AllDone
	if not PartyChosen() and QtBind.isChecked(gui,cbxChange):
		ChangetoParty()
	else:
		AllDone()

def AllDone():
	if QtBind.isChecked(gui,cbxTerminate):
		Terminate()
	elif QtBind.isChecked(gui,cbxFinished):
		ReturntoTraining()
	else:
		StopPlugin()
		log('Plugin: No entries left today, the plugin stops')


def Register():
	if OptionsSelected():
		npcs = get_npcs()
		if npcs:
			for key, npc in npcs.items():
				if npc['servername'] == r"NPC_BATTLE_ARENA_MANAGER":
					type = GetBOIType()
					packet = struct.pack('<I', key)
					inject_joymax(0x7045,packet,False)
					packet += b'\x02'
					packet += struct.pack('<I', type)
					Timer(1.0, inject_joymax, [0x705A,packet,False]).start()
					return
			log('Plugin: You are not near the Arena Manager')
		

def BeginBattle():
	move_to(14675.0, 2592.0, 0.0)
	npcs = get_npcs()
	for key, npc in npcs.items():
		# S69: also by the game code (NPC_MUHAN_SOLO_75_MANAGER ...), whatever language the names come in
		code = npc.get('servername', '')
		if npc['name'] == r"Dungeon Manager" or npc['name'] == r"Zindan Müdürü" or (code.startswith('NPC_MUHAN_') and code.endswith('_MANAGER')):
			packet = struct.pack('<I', key)
			inject_joymax(0x7045,packet,False)
			Timer(2.0, inject_joymax, [0x7588, b'\x01', False]).start()
			Timer(3.0, inject_joymax, [0x704B, packet, False]).start()
			#move to change npcs
			Timer(3.0, move_to, [14709.0, 2592.0, 0.0]).start()
			Timer(8.0, ChangetoMob, ()).start()
			break  # S69: one Dungeon Manager is enough (two in sight sent everything twice)


# S69: the morphstones' game codes end with the level and the letter (NPC_MUHAN_CHANGE_SOLO_75_A ...)
MorphCodeEnds = {"Yeoha Morphstone": "_75_A", "Seiren Morphstone": "_75_B", "Niya Shaman Morphstone": "_85_A",
	"Slave Watcher Morphstone": "_85_B", "Demon Shaitan Morphstone": "_95_A", "Imhotep Morphstone": "_95_B",
	"Nephthys Morphstone": "_105_A", "Tomb Snake Lady Morphstone": "_105_B"}

def ChangetoMob():
	SetSkills()
	global Attacking, GettingMorph
	if QtBind.isChecked(gui,cbxYeoha):
		type = "Yeoha Morphstone"
	elif QtBind.isChecked(gui,cbxSeiren):
		type = "Seiren Morphstone"
	elif QtBind.isChecked(gui,cbxNiyaShaman):
		type = "Niya Shaman Morphstone"
	elif QtBind.isChecked(gui,cbxSlaveWatcher):
		type = "Slave Watcher Morphstone"
	elif QtBind.isChecked(gui,cbxDemonShaitan):
		type = "Demon Shaitan Morphstone"
	elif QtBind.isChecked(gui,cbxImhotep):
		type = "Imhotep Morphstone"
	elif QtBind.isChecked(gui,cbxNephthys):
		type = "Nephthys Morphstone"
	elif QtBind.isChecked(gui,cbxTombSnakeLady):
		type = "Tomb Snake Lady Morphstone"
	npcs = get_npcs()
	codeEnd = MorphCodeEnds.get(type, '')  # S69
	for key, npc in npcs.items():
		code = npc.get('servername', '')
		if npc['name'] == type or (codeEnd and code.startswith('NPC_MUHAN_CHANGE_') and code.endswith(codeEnd)):
			GettingMorph = True
			packet = b'\x03'
			packet += struct.pack('<I', key)
			inject_joymax(0x7588,packet,False)
			#move to attack area
			Timer(1.0, move_to, [14730.0, 2587.0, 0.0]).start()
			Timer(5.0, move_to, [14737.0, 2593.0, 0.0]).start()
			Timer(6.0, StartAttack, ()).start()
			break  # S69: one morph request, not one per morphstone in sight

def StartAttack():
	global Attacking
	Attacking = True

def StartReg():
	global Registering
	Registering = True

def SetSkills():
	global CastSkills
	if QtBind.isChecked(gui,cbxUseHighSkills):
		CastSkills = [34605,34604]
	elif QtBind.isChecked(gui,cbxSolo71to80):
		if QtBind.isChecked(gui,cbxYeoha):
			CastSkills = [34575,34574]
		elif QtBind.isChecked(gui,cbxSeiren):
			CastSkills = [34577,34576]
	elif QtBind.isChecked(gui,cbxPT71to80):
		if QtBind.isChecked(gui,cbxYeoha):
			CastSkills = [34583,34582]
		elif QtBind.isChecked(gui,cbxSeiren):
			CastSkills = [34585,34584]

	elif QtBind.isChecked(gui,cbxSolo81to90):
		if QtBind.isChecked(gui,cbxNiyaShaman):
			CastSkills = [34579,34578]
		elif QtBind.isChecked(gui,cbxSlaveWatcher):
			CastSkills = [34581,34580]
	elif QtBind.isChecked(gui,cbxPT81to90):
		if QtBind.isChecked(gui,cbxNiyaShaman):
			CastSkills = [34587,34586]
		elif QtBind.isChecked(gui,cbxSlaveWatcher):
			CastSkills = [34589,34588]

	elif QtBind.isChecked(gui,cbxSolo91to100):
		if QtBind.isChecked(gui,cbxDemonShaitan):
			CastSkills = [34591,34590]
		elif QtBind.isChecked(gui,cbxImhotep):
			CastSkills = [34593,34592]
	elif QtBind.isChecked(gui,cbxPT91to100):
		if QtBind.isChecked(gui,cbxDemonShaitan):
			CastSkills = [34599,34598]
		elif QtBind.isChecked(gui,cbxImhotep):
			CastSkills = [34601,34600]

	elif QtBind.isChecked(gui,cbxSolo101to110):
		if QtBind.isChecked(gui,cbxNephthys):
			CastSkills = [34595,34594]
		elif QtBind.isChecked(gui,cbxTombSnakeLady):
			CastSkills = [34597,34596]
	elif QtBind.isChecked(gui,cbxPT101to110):
		if QtBind.isChecked(gui,cbxNephthys):
			CastSkills = [34603,34602]
		elif QtBind.isChecked(gui,cbxTombSnakeLady):
			CastSkills = [34605,34604]

def GetBOIType():
	if QtBind.isChecked(gui,cbxSolo71to80):
		return 228
	elif QtBind.isChecked(gui,cbxSolo81to90):
		return 229
	elif QtBind.isChecked(gui,cbxSolo91to100):
		return 232
	elif QtBind.isChecked(gui,cbxSolo101to110):
		return 233
	elif QtBind.isChecked(gui,cbxPT71to80):
		return 230
	elif QtBind.isChecked(gui,cbxPT81to90):
		return 231
	elif QtBind.isChecked(gui,cbxPT91to100):
		return 234
	elif QtBind.isChecked(gui,cbxPT101to110):
		return 235

def AttackMob(Skill,MobID):
	if MobID > 0:
		packet = b'\x01\x04'
		packet += struct.pack('<I',Skill)
		packet += b'\x01'
		packet += struct.pack('<I',MobID)
		inject_joymax(0x7074,packet,False)

		

def RemoveSkill(SkillID):
	if SkillID in ActiveSkills:
		ActiveSkills.remove(SkillID)

SelectedMob = 0
def UseSkill():
	global ActiveSkills, SkillDelay, Backup, AttackAttempts, SelectedMob
	if Started:
		SkillDelay = 500
		for skill in CastSkills:
			if skill not in ActiveSkills:
				MobID = GetMobID()
				if MobID == None:
					return
				SelectedMob = MobID
				if MobID > 0:
					AttackAttempts += 1
					if AttackAttempts >= 3:
						MovetoRandomPoint()
						AttackAttempts = 0
						if Backup:
							Backup.cancel()
					AttackMob(skill,MobID)
					#skill cooldown minus alittle
					SkillDelay = 3000
					#for your viewing pleasure
					SelectMob(MobID)
					Backup = Timer(UnstuckAfter, UseSkill)
					Backup.start()
					return

def SelectMob(targetID):
	packet = struct.pack('<I',targetID)
	inject_joymax(0x7045,packet,False)

def GetMobID():
	global MoveAttempts
	MobIDs = []
	AttackRadius = int(QtBind.text(gui,txtRadius))
	Mobs = get_monsters()
	if Mobs:
		for key, mob in Mobs.items():
			dist = CalcRadiusFromME(mob['x'],mob['y'])
			if dist < AttackRadius:
				if QtBind.isChecked(gui,cbxRandomTarget):
					MobIDs.append(key)
				else:
					return key
			else:
				if QtBind.isChecked(gui,cbxRandomTarget):
					continue
				else:
					return 0
		if QtBind.isChecked(gui,cbxRandomTarget):
			if SelectedMob in MobIDs:
				return SelectedMob
			return random.choice(MobIDs) if MobIDs else None
			
	elif not AtAttackArea():
		#move back to center
		if MoveAttempts <= 5:
			MoveAttempts += 1
			move_to(14737.0, 2593.0, 0.0)
		else:
			MovetoRandomPoint()
	return 0

def MovetoRandomPoint():
	global MoveAttempts
	number = random.randint(1,10)
	ops = (add, sub)
	operator = random.choice(ops)
	X = operator(get_character_data()['x'], number)
	operator = random.choice(ops)
	Y = operator(get_character_data()['y'], number)
	move_to(X, Y, 0.0)
	log('Plugin: Possibly Stuck.. Moving')
	MoveAttempts = 0


def AtAttackArea():
	X = 14737.0
	Y = 2593.0
	px = get_character_data()['x']
	py = get_character_data()['y']
	if px == X and py == Y:
		return True
	else:
		return False

def MovetoPick():
	global SavedArea
	if SavedArea is None:  # S69: keep the player's training area, it is put back when the pick-up is over
		SavedArea = get_training_area() or {}
	move_to(14762.0, 2592.0, 0.0)
	move_to(14762.0, 2592.0, 0.0)
	set_training_position(0, 14762.0, 2592.0, 0)
	Timer(2.0, ConfirmAreaChanged,()).start()

def ConfirmAreaChanged():
	global ChangeAreaAttempts
	training_area = get_training_area()
	Setx = training_area['x']
	Sety = training_area['y']
	if Setx == 14762.0 and Sety == 2592.0:
		start_bot()
		ChangeAreaAttempts = 0
		return True
	elif ChangeAreaAttempts < 5:
		log('Plugin: Training Area Failed to move.. Retrying')
		ChangeAreaAttempts += 1
		MovetoPick()
		return
	log('Plugin: Failed to move training area')
	ChangeAreaAttempts = 0
	start_bot()


def RestoreTrainingArea():
	# S69: Silkbot keeps the training centre in the character's settings; the arena centre the pick-up needed must
	# not stay there (Start Bot would walk to the arena later). Called when the pick-up is over, on Stop, at the end.
	global SavedArea
	area = SavedArea
	SavedArea = None
	if not area or not area.get('region'):
		return
	set_training_position(area['region'], area['x'], area['y'], area.get('z', 0.0))
	if area.get('radius'):
		set_training_radius(area['radius'])
	log('Plugin: Training area set back to X %d Y %d (radius %d)' % (area['x'], area['y'], area.get('radius') or 0))


def CalcRadiusFromME(Px,Py):
	my = get_position()
	dist = ((my['x'] - Px)**2 + (my['y'] - Py)**2)**0.5
	return dist

def WheresWaldo():
	region = get_character_data()['region']
	if region == 27091 or region == 27092:
		return True


def party_count():
	pt = get_party()
	count = 0
	if pt:
		for key, char in pt.items():
			count += 1
	return count - 1

def CheckforParty():
	global WaitingforParty
	WaitFor = int(QtBind.text(gui,txtPartyMembers))
	MembersInside = 0
	party = get_party()
	if WaitingforParty and Started:
		if party:
			for key, player in party.items():
				if player['player_id'] > 0:
					MembersInside += 1
					if MembersInside >= WaitFor:
						log('Plugin: All party members have entered.. beginning battle')
						WaitingforParty = False
						Timer(5.0, BeginBattle, ()).start()
						return
			log('Plugin: Not all party members have entered..Waiting')
			Timer(5.0, CheckforParty, ()).start()

def OptionsSelected():
	if QtBind.isChecked(gui,cbxSolo71to80) or QtBind.isChecked(gui,cbxSolo81to90) or QtBind.isChecked(gui,cbxSolo91to100) or QtBind.isChecked(gui,cbxSolo101to110) or QtBind.isChecked(gui,cbxPT71to80) or QtBind.isChecked(gui,cbxPT81to90) or QtBind.isChecked(gui,cbxPT91to100) or QtBind.isChecked(gui,cbxPT101to110):
		return True
	log('Plugin: Please select all the required options')
	return False

# script command BOI,type,morph
#ex..BOI,solo,A .... BOI,party,B
def StartFromScript():
	# S69 (1.2): the button starts AND stops; a script line only starts, however often it runs.
	if not Started:
		button_start()
	elif not Inside:
		stop_bot()  # the plugin already registers: the bot must not walk the character away

def BOI(args):
	if Started:  # S69 (1.2): the running match keeps its choices
		log('Plugin: Battle of infinity is already running, the BOI line changes nothing')
		Timer(1.0, StartFromScript, ()).start()
		return 0
	ClearGUI('Morph',None)
	ClearGUI('Reg',None)
	type = args[1]
	morph = args[2]
	lvl =  get_character_data()['level']
	if lvl >= 71 and lvl <= 80:
		if type == 'solo':
			QtBind.setChecked(gui,cbxSolo71to80,True)
		if type == 'party':
			QtBind.setChecked(gui,cbxPT71to80,True)
		if morph == 'A':
			QtBind.setChecked(gui,cbxYeoha,True)
		if morph == 'B':
			QtBind.setChecked(gui,cbxSeiren,True)
	elif lvl >= 81 and lvl <= 90:
		if type == 'solo':
			QtBind.setChecked(gui,cbxSolo81to90,True)
		if type == 'party':
			QtBind.setChecked(gui,cbxPT81to90,True)
		if morph == 'A':
			QtBind.setChecked(gui,cbxNiyaShaman,True)
		if morph == 'B':
			QtBind.setChecked(gui,cbxSlaveWatcher,True)
	elif lvl >= 91 and lvl <= 100:
		if type == 'solo':
			QtBind.setChecked(gui,cbxSolo91to100,True)
		if type == 'party':
			QtBind.setChecked(gui,cbxPT91to100,True)
		if morph == 'A':
			QtBind.setChecked(gui,cbxDemonShaitan,True)
		if morph == 'B':
			QtBind.setChecked(gui,cbxImhotep,True)
	elif lvl >= 101 and lvl <= 110:
		if type == 'solo':
			QtBind.setChecked(gui,cbxSolo101to110,True)
		if type == 'party':
			QtBind.setChecked(gui,cbxPT101to110,True)
		if morph == 'A':
			QtBind.setChecked(gui,cbxNephthys,True)
		if morph == 'B':
			QtBind.setChecked(gui,cbxTombSnakeLady,True)
	NotePluginChoice()  # S69: the script's choice, the player's saved one stays
	log('Plugin: Setting Battle of infinity settings')
	Timer(1.0, StartFromScript, ()).start()
	return 0

def RemoveMorph():
	skills = get_active_skills()
	for ID, skill in skills.items():
		if skill['servername'].startswith('SKILL_MUHAN'):
			packet = b'\x01\x05'
			packet += struct.pack('<I', ID)
			packet += b'\x00'
			inject_joymax(0x7074,packet,False)
			

def ChangetoParty():
	global RegRefusals
	RegRefusals = 0  # S69: the refusals of the solo entries do not slow down the party entries
	log('Plugin: Solo is done, changing to party mode')
	ClearGUI('Morph',None)
	ClearGUI('Reg',None)
	lvl =  get_character_data()['level']
	ChangeProfile(QtBind.text(gui,txtPartyProfile), True)
	if lvl >= 71 and lvl <= 80:
		QtBind.setChecked(gui,cbxPT71to80,True)
		QtBind.setChecked(gui,cbxYeoha,True)
	elif lvl >= 81 and lvl <= 90:
		QtBind.setChecked(gui,cbxPT81to90,True)
		QtBind.setChecked(gui,cbxNiyaShaman,True)
	elif lvl >= 91 and lvl <= 100:
		QtBind.setChecked(gui,cbxPT91to100,True)
		QtBind.setChecked(gui,cbxDemonShaitan,True)
	elif lvl >= 101 and lvl <= 110:
		QtBind.setChecked(gui,cbxPT101to110,True)
		QtBind.setChecked(gui,cbxNephthys,True)
	NotePluginChoice()  # S69: solo is done for today, the player's saved choice stays


def ReturntoTraining():
	global Started, Registering, Attacking, WaitingforParty, Picking, PartyCount, SoloCount, Inside
	if QtBind.isChecked(gui,cbxFinished):
		log('Plugin: Returning to training area')
		ClearGUI('Morph',None)
		ClearGUI('Reg',None)
		NotePluginChoice()  # S69
		Started = False
		Attacking = False
		Registering = False
		WaitingforParty = False
		Picking = False
		Inside = False
		PartyCount = 0
		SoloCount = 0
		QtBind.setText(gui,buttonStartStop,'  Start  ')
		RestoreTrainingArea()  # S69: Start Bot below must go to the player's own training place
		ChangeProfile(QtBind.text(gui,txtFinishedProfile), False)
		Timer(1.0, use_return_scroll, ()).start()
		Timer(10.0, start_bot, ()).start()

#conditions
def SoloDone():
	if SoloCount >= 2:
		return True
	else:
		return False

def PartyDone():
	if PartyCount >= 2:
		return True
	else:
		return False



def teleported():
	global Registering, Attacking, Picking, WaitingforParty, SoloCount, PartyCount, Inside, RegRefusals
	if Started:
		if Registering:
			RegRefusals = 0  # S69: entered
			if QtBind.isChecked(gui,cbxSolo71to80) or QtBind.isChecked(gui,cbxSolo81to90) or QtBind.isChecked(gui,cbxSolo91to100) or QtBind.isChecked(gui,cbxSolo101to110):
				SoloCount += 1
				PartyCount = 0
			if QtBind.isChecked(gui,cbxPT71to80) or QtBind.isChecked(gui,cbxPT81to90) or QtBind.isChecked(gui,cbxPT91to100) or QtBind.isChecked(gui,cbxPT101to110):
				PartyCount += 1
				SoloCount = 0
			Registering = False
			Inside = True
			log('Plugin: Successfully Entered the Battle')
			if not get_party():
				Timer(5.0, BeginBattle, ()).start()
			else:
				WaitingforParty = True
				log('Plugin: Waiting for Party Members to Enter')
				Timer(8.0, CheckforParty, ()).start()
		#failed
		elif Attacking:
			Inside = False
			if PartyCount >= 2:
				Timer(0.1, ReturntoTraining, ()).start()
			Attacking = False
			Timer(5.0, StartReg, ()).start()
			QtBind.setText(gui,lblStage,'0')
		#successful
		elif Picking:
			if PartyCount >= 2:
				Timer(0.1, ReturntoTraining, ()).start()
			Timer(5.0, StartReg, ()).start()
			Picking = False
			Inside = False
			stop_bot()
			RestoreTrainingArea()  # S69: the pick-up is over
			QtBind.setText(gui,lblStage,'0')
			log('Plugin: Battle of Infinity loop finished')
		#party didnt enter
		elif WaitingforParty:
			if PartyCount >= 2:
				Timer(0.1, ReturntoTraining, ()).start()
			log('Plugin: Party member didnt enter in time')
			WaitingforParty = False
			Timer(5.0, StartReg, ()).start()
			Inside = False
			QtBind.setText(gui,lblStage,'0')

def event_loop():
	global DelayCounter
	autosave.tick()  # S69
	if Started and Attacking:
		DelayCounter += 500
		if DelayCounter >= SkillDelay:
			DelayCounter = 0
			UseSkill()
			return
	if Started and Registering:
		DelayCounter += 500
		# S69: after 3 refusals in a row the registration is tried every 60 s, not every 4 s
		if DelayCounter >= (RegDelay if RegRefusals < 3 else RegSlowDelay):
			DelayCounter = 0
			if QtBind.isChecked(gui,cbxPT71to80) or QtBind.isChecked(gui,cbxPT81to90)  or QtBind.isChecked(gui,cbxPT91to100) or QtBind.isChecked(gui,cbxPT101to110):
				partycount = party_count()
				WaitFor = int(QtBind.text(gui,txtPartyMembers))
				if partycount >= WaitFor:
					Register()
				else:
					log('Plugin: Waiting for Party Members before registering')
			else:
				Register()


def handle_joymax(opcode, data):
	global Attacking, Picking, GettingMorph, Backup, AttackAttempts, RegRefusals
	if opcode == 0xB05A and Registering:
		if data[0] == 2 and data[2] == 28:
			response = data[1]
			# S69: count refusals in a row; "the party master must enter first" (40) is waited for at the old pace
			if response != 40:
				RegRefusals += 1
				if RegRefusals == 3:
					log('Plugin: Registration refused 3 times in a row (code %d): trying again every %d s' % (response, RegSlowDelay // 1000))
			if response == 60:
				log('Plugin: You cannot re-enter the Dungeon yet!')	
			elif response == 42:
				log('Plugin: You are not in a Party!')
			elif response == 44:
				log('Plugin: You are not the required level to enter!')
			elif response == 39:
				log("Plugin: You've entered too many times!")
				EntriesUsed()  # S69 (1.3)
			elif response == 40:
				log("Plugin: The Party Master must enter first!")
				if PartyCount >= 2:
					AllDone()  # S69 (1.3)
			elif response == 66:
				log("Plugin: You cannot be in a party to enter solo")
				if QtBind.isChecked(gui,cbxSolo71to80) or QtBind.isChecked(gui,cbxSolo81to90) or QtBind.isChecked(gui,cbxSolo91to100) or QtBind.isChecked(gui,cbxSolo101to110):
					#leave party
					inject_joymax(0x7061,b'',False)
					log('Plugin: Leaving Party')


	#Skill added...maybe not perfect
	elif opcode == 0xB0BD and Inside and not Picking:
		global MorphID
		if GettingMorph:
			SelfID = get_character_data()['player_id']
			packetIndex = 0
			PlayerID  = struct.unpack_from("<I",data,packetIndex)[0]
			if SelfID == PlayerID:
				packetIndex = 8
				MorphID = struct.unpack_from("<I",data,packetIndex)[0]
				GettingMorph = False
	#Skill removed
	elif opcode == 0xB072 and Inside and not Picking:
		packetIndex = 1
		SkillID  = struct.unpack_from("<I",data,packetIndex)[0]
		if SkillID == MorphID:
			log('Plugin: Morph lost.. Morphing Again')
			Attacking = False
			Timer(1.0, move_to, [14709.0, 2592.0, 0.0]).start()
			Timer(3.0, ChangetoMob, ()).start()	
	#died
	elif opcode == 0x3011 and Attacking:
		p = b'\x81' 
		inject_joymax(0x3053,p,True)
		Attacking = False
		Timer(3.0, move_to, [14709.0, 2592.0, 0.0]).start()
		Timer(7.0, ChangetoMob, ()).start()
	#stage
	elif opcode == 0x3592 and Inside:
		if data[0] == 255 and data[1] == 65:
			stage = int(data[2])
			if stage:
				QtBind.setText(gui,lblStage,str(stage))
		elif data[0] == 255 and data[1] == 66:
			if data[2] == 1:
				QtBind.setText(gui,lblStage,'Finished')
				Attacking = False
				Picking = True
				RemoveMorph()
				MovetoPick()
				
	#skill logging
	elif opcode == 0xB070 and Attacking:
		if data[1] == 2:
			packetIndex = 3
			Skill  = struct.unpack_from("H",data,packetIndex)[0]
			packetIndex = 7
			AttackerID  = struct.unpack_from("<I",data,packetIndex)[0]
			SelfID = get_character_data()['player_id']
			if AttackerID == SelfID:
				ActiveSkills.append(Skill)
				if Backup:
					Backup.cancel()
				AttackAttempts = 0
				CoolDown = 5
				Timer(CoolDown,RemoveSkill,[Skill]).start()
				


	return True


def Online():
	if get_character_data()['player_id'] > 0:
		return True
	else:
		return False

def joined_game():
	autosave.enter()  # S69


# ---- S69 (2026-12-26, user): settings per character that save themselves ----
def CurrentChoice():
	reg = [n for n, cbx in zip(RegNames, RegCheckBoxes) if QtBind.isChecked(gui,cbx)]
	morph = [n for n, cbx in zip(MorphNames, MorphCheckBoxes) if QtBind.isChecked(gui,cbx)]
	return (reg[0] if reg else '', morph[0] if morph else '')

def NotePluginChoice():
	# The plugin ticked level / morph by itself: not the player's choice, never saved as such.
	global PluginChoice
	PluginChoice = CurrentChoice()

def Number(box, key, default):
	# A box that is empty or half typed keeps the number of the file.
	try:
		return int(QtBind.text(gui,box))
	except ValueError:
		return (autosave.saved or {}).get(key, default)

def ReadSettings():
	data = {}
	data["AttackRadius"] = Number(txtRadius, "AttackRadius", 40)
	data["PartyAmount"] = Number(txtPartyMembers, "PartyAmount", 1)
	data["PartyMode"] = QtBind.isChecked(gui,cbxChange)
	data["PartyProfile"] = QtBind.text(gui,txtPartyProfile)
	data["Finished"] = QtBind.isChecked(gui,cbxFinished)
	data["TrainingAreaProfile"] = QtBind.text(gui,txtFinishedProfile)
	data["Terminate"] = QtBind.isChecked(gui,cbxTerminate)
	data["UseHighSkills"] = QtBind.isChecked(gui,cbxUseHighSkills)
	data["RandomTarget"] = QtBind.isChecked(gui,cbxRandomTarget)
	choice = CurrentChoice()
	if choice == PluginChoice:
		choice = PlayerChoice
	if choice is not None:
		data["Level"], data["Morph"] = choice
	return data

def ShowSettings(data):
	global PlayerChoice, PluginChoice
	QtBind.setText(gui,txtRadius,str(data.get("AttackRadius",40)))
	QtBind.setText(gui,txtPartyMembers,str(data.get("PartyAmount",1)))
	QtBind.setChecked(gui,cbxChange,data.get("PartyMode",False))
	QtBind.setText(gui,txtPartyProfile,data.get("PartyProfile",""))
	QtBind.setChecked(gui,cbxFinished,data.get("Finished",False))
	QtBind.setText(gui,txtFinishedProfile,data.get("TrainingAreaProfile",""))
	QtBind.setChecked(gui,cbxTerminate,data.get("Terminate",False))
	QtBind.setChecked(gui,cbxUseHighSkills,data.get("UseHighSkills",False))
	QtBind.setChecked(gui,cbxRandomTarget,data.get("RandomTarget",False))
	PlayerChoice = (data["Level"], data["Morph"]) if "Level" in data and "Morph" in data else None
	PluginChoice = None
	ClearGUI('Morph',None)
	ClearGUI('Reg',None)
	if PlayerChoice:
		# level first: a morph can only be ticked beside its level
		if PlayerChoice[0] in RegNames:
			QtBind.setChecked(gui,RegCheckBoxes[RegNames.index(PlayerChoice[0])],True)
		if PlayerChoice[1] in MorphNames:
			QtBind.setChecked(gui,MorphCheckBoxes[MorphNames.index(PlayerChoice[1])],True)
	else:
		LevelChoice()
		NotePluginChoice()

def NotePlayerChoice():
	# The page stands still and shows something else than the plugin ticked: the player's own choice.
	global PlayerChoice, PluginChoice
	choice = CurrentChoice()
	if choice != PluginChoice:
		PlayerChoice = choice
		PluginChoice = None

def LevelChoice():
	lvl =  get_character_data()['level']
	if lvl >= 71 and lvl <= 80:
		QtBind.setChecked(gui,cbxSolo71to80,True)
		QtBind.setChecked(gui,cbxYeoha,True)
	elif lvl >= 81 and lvl <= 90:
		QtBind.setChecked(gui,cbxSolo81to90,True)
		QtBind.setChecked(gui,cbxNiyaShaman,True)
	elif lvl >= 91 and lvl <= 100:
		QtBind.setChecked(gui,cbxSolo91to100,True)
		QtBind.setChecked(gui,cbxDemonShaitan,True)
	elif lvl >= 101 and lvl <= 110:
		QtBind.setChecked(gui,cbxSolo101to110,True)
		QtBind.setChecked(gui,cbxNephthys,True)



def CheckForUpdate():
	global NewestVersion
	#avoid request spam
	if NewestVersion == 0:
		try:
			req = urllib.request.Request('https://raw.githubusercontent.com/Bunker141/Phbot-Plugins/master/BattleofInfinity.py', headers={'User-Agent': 'Mozilla/5.0'})
			with urllib.request.urlopen(req) as f:
				lines = str(f.read().decode("utf-8")).split()
				for num, line in enumerate(lines):
					if line == 'version':
						NewestVersion = int(lines[num+2].replace(".",""))
						CurrentVersion = int(str(version).replace(".",""))
						if NewestVersion > CurrentVersion:
							log('Plugin: There is an update avaliable for [%s]!' % name)
		except:
			pass

def Terminate():
	# S69: Silkbot's own "Terminate" (as the Conditions action): no new login, the game and Silkbot are closed.
	# os.kill(os.getpid(), 9) looked like a crash, and the Manager would have logged the character in again.
	RestoreTrainingArea()
	log('Plugin: Battle of Infinity is over for today: closing Silkbot (Terminate Bot when finished)')
	terminate('Battle of Infinity finished')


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

autosave = SilkbotAutosave(name, ReadSettings, ShowSettings, still=NotePlayerChoice)

log('Plugin: [%s] Version %s Loaded' % (name,version))


if not os.path.exists(path):
	os.makedirs(path)
	log('Plugin: [%s] folder has been created' % name)


# S69: no CheckForUpdate() here: it asked the original author's GitHub file at every load. Silkbot plugins are
# updated with Silkbot.
# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 _jr8HPnxGNf6wOwI17xWEh0F_QeITz7n-_sSYasg28eBFcUQ6RrfMCLnpeY8v_LLWhu54jRBoyHjWohsbO1s2A
