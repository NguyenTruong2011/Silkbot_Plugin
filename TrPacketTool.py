# Name: TrPacketTool
# Description: Packet inspector / injector. Send raw client or server packets, with a filter list to log only the opcodes you care about.
# Author: Silkbot
# Version: 1.2
#
# Silkbot edition of the phBot plugin 'xPackeTool' (xPacketTool.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the settings save themselves 1 s after the last change; one file for every character, the other running
# Silkbots follow.
# 1.2 (S69, 2026-12-26): the page laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrPacketTool'

from phBot import *
import QtBind
import json
import os
import webbrowser

pName = 'xPackeTool'
pVersion = '1.2'
pAuthor = 'Silkbot'
pUrl = 'https://raw.githubusercontent.com/Vette1123/phbot-plugins/main/xPacketTool.py'
# GitHub: https://github.com/Vette1123

GITHUB_URL = 'https://github.com/NguyenTruong2011/Silkbot_Stable'
def btn_github_clicked():
	try:
		webbrowser.open(GITHUB_URL)
	except Exception:
		pass

# ______________________________ Initializing ______________________________ #

# Graphic user interface
gui = QtBind.init(__name__,pName)
lblInject = QtBind.createLabel(gui,'Send a packet through the bot, or show the packets in the log.',10,10)
btnGithub = QtBind.createButton(gui,'btn_github_clicked','Silkbot',690,8)

# Injection
lblOpcode = QtBind.createLabel(gui,'Opcode:',10,45)
txtOpcode = QtBind.createLineEdit(gui,"",70,43,64,22)
cbxEncrypted = QtBind.createCheckBox(gui, 'cbxEnc_clicked','Encrypted',160,43)
lblData = QtBind.createLabel(gui,'Data:',10,75)
txtData = QtBind.createLineEdit(gui,"",70,73,420,22)
btnInjectClient = QtBind.createButton(gui,'btnInjectClient_clicked',"Inject to client",70,103)
btnInjectServer = QtBind.createButton(gui,'btnInjectServer_clicked',"Inject to server",190,103)

QtBind.createLineEdit(gui,"",510,43,1,340) # Separator line

# Filter
cbxSro = QtBind.createCheckBox(gui, 'cbxShowClient_checked','Show client packets [C->S]',530,43)
cbxShowClient = False
cbxJmx = QtBind.createCheckBox(gui, 'cbxShowServer_checked','Show server packets [S->C]',530,67)
cbxShowServer = False

lblOpcodes = QtBind.createLabel(gui,"Opcodes in this list:",530,103)
cbxDontShow = QtBind.createCheckBox(gui, 'cbxDontShow_clicked',"Don't show",530,127)
cbxOnlyShow = QtBind.createCheckBox(gui, 'cbxOnlyShow_clicked',"Only show",640,127)
QtBind.setChecked(gui,cbxDontShow,True) # using two checkbox like radiobutton
cbxDontShow_checked = True
tbxOpcodes = QtBind.createLineEdit(gui,"",530,157,100,22)
btnAddOpcode = QtBind.createButton(gui,'btnAddOpcode_clicked',"Add",640,155)
lstOpcodes = QtBind.createList(gui,530,187,230,160)
lstOpcodesData = []
btnRemOpcode = QtBind.createButton(gui,'btnRemOpcode_clicked',"Remove",530,355)

# ______________________________ Methods ______________________________ #

# The settings: the filter
def readSettings():
	return {'DontShow': cbxDontShow_checked, 'FilteredOpcodes': lstOpcodesData}

def showSettings(data):
	global lstOpcodesData, cbxDontShow_checked
	lstOpcodesData = list(data.get("FilteredOpcodes") or [])
	QtBind.clear(gui,lstOpcodes)
	for opcode in lstOpcodesData:
		QtBind.append(gui,lstOpcodes,'0x{:02X}'.format(opcode))
	cbxDontShow_checked = bool(data.get("DontShow", True))
	QtBind.setChecked(gui,cbxDontShow,cbxDontShow_checked)
	QtBind.setChecked(gui,cbxOnlyShow,not cbxDontShow_checked)

# Checkbox "Show Client Packets" checked
def cbxShowClient_checked(checked):
	global cbxShowClient
	cbxShowClient = checked

# Checkbox "Show Server Packets" checked
def cbxShowServer_checked(checked):
	global cbxShowServer
	cbxShowServer = checked

# Inject packet on button clicked
def btnInjectServer_clicked():
	btnInjectPacket(inject_joymax)

# Inject packet on button clicked
def btnInjectClient_clicked():
	btnInjectPacket(inject_silkroad)

# Inject packet to the direction specified
def btnInjectPacket(IProxySend):
	strOpcode = QtBind.text(gui,txtOpcode)
	strData = QtBind.text(gui,txtData)
	# Opcode or Data is not empty
	if strOpcode and strData:
		data = bytearray()
		opcode = int(strOpcode,16)
		strData = strData.replace(' ','')
		strDataLen = len(strData)
		# Make sure is raw of bytes
		if not strDataLen % 2 == 0:
			log("Plugin: Error, data needs to be a raw of bytes")
			return
		# Add bytes as pairs
		for i in range(0,int(strDataLen),2):
			data.append(int(strData[i:i+2],16))
		# Check encryption
		encrypted = QtBind.isChecked(gui,cbxEncrypted)
		# Show injection log
		log("Plugin: Injecting packet"+(' (Encrypted)' if encrypted else '')+" :")
		log("(Opcode) 0x" + '{:02X}'.format(opcode) + " (Data) "+ ("None" if not data else ' '.join('{:02X}'.format(x) for x in data)))
		IProxySend(opcode,data,encrypted)

# Checkbox "Don't show" checked
def cbxDontShow_clicked(checked):
	cbxDontShow_editConfig(checked)
	QtBind.setChecked(gui,cbxOnlyShow,not checked)
	
# Checkbox "Only Show" checked
def cbxOnlyShow_clicked(checked):
	cbxDontShow_editConfig(not checked)
	QtBind.setChecked(gui,cbxDontShow,not checked)

# Edit Key "DontShow" into the config file
def	cbxDontShow_editConfig(checked):
	global cbxDontShow_checked
	cbxDontShow_checked = checked
	
# Button "Add" clicked
def btnAddOpcode_clicked():
	# Avoid empty data
	opcode = QtBind.text(gui,tbxOpcodes)
	if not opcode:
		return
	# Try to normalize it
	try:
		opcode = int(opcode,16)
	except Exception as ex:
		log("Plugin: Error ["+str(ex)+"]")
		return
	# Check if is already added
	global lstOpcodesData
	if not opcode in lstOpcodesData:
		lstOpcodesData.append(opcode)
		strOpcode = '0x{:02X}'.format(opcode)
		QtBind.append(gui,lstOpcodes,strOpcode)
		QtBind.setText(gui, tbxOpcodes,"")
		log("Plugin: Added opcode ["+strOpcode+"]")

# Button "Remove" clicked
def btnRemOpcode_clicked():
	selectedIndex = QtBind.currentIndex(gui,lstOpcodes)
	if selectedIndex >= 0:
		strOpcode = '0x{:02X}'.format(lstOpcodesData[selectedIndex])
		del lstOpcodesData[selectedIndex]
		QtBind.removeAt(gui,lstOpcodes,selectedIndex)
		log("Plugin: Removed opcode ["+strOpcode+"]")

# return True if can log/show the packet
def CanShowPacket(opcode):
	if opcode in lstOpcodesData:
		if not cbxDontShow_checked:
			return True
	elif cbxDontShow_checked:
		return True
	return False

# ______________________________ Events ______________________________ #

# Inject packet through Script. All his data is separated by comma, encrypted will be false if it's not specified.
# Example 1: "inject,Opcode,ItsEncrypted?,Data?,Data?,Data?,..."
# Example 2: "inject,3091,False,0" or "inject,3091,0" (which means greet action)
def inject(args):
	argCount = len(args)
	if argCount < 2:
		log("Plugin: Incorrect structure to inject packet")
		return 0
	# Check packet structure
	opcode = int(args[1],16)
	data = bytearray()
	encrypted = False
	dataIndex = 2
	if argCount >= 3:
		enc = args[2].lower()
		if enc == 'true' or enc == 'false':
			encrypted = enc == "true"
			dataIndex +=1
	# Create packet data and inject it
	for i in range(dataIndex, argCount):
		data.append(int(args[i],16))
	# Show injection log
	log("Plugin: Injecting packet"+(' (Encrypted)' if encrypted else '')+" :")
	log("(Opcode) 0x" + '{:02X}'.format(opcode) + " (Data) "+ ("None" if not data else ' '.join('{:02X}'.format(x) for x in data)))
	# inject it
	inject_joymax(opcode,data,encrypted)
	return 0

# Called every 500ms
def event_loop():
	autosave.tick()

# All packets received from Silkroad will be passed to this function
# Returning True will keep the packet and False will not forward it to the game server
def handle_silkroad(opcode, data):
	if cbxShowClient:
		if CanShowPacket(opcode):
			log("Client: (Opcode) 0x" + '{:02X}'.format(opcode) + " (Data) "+ ("None" if not data else ' '.join('{:02X}'.format(x) for x in data)))
	return True

# All packets received from game server will be passed to this function
# Returning True will keep the packet and False will not forward it to the game client
def handle_joymax(opcode, data):
	if cbxShowServer:
		if CanShowPacket(opcode):
			log("Server: (Opcode) 0x" + '{:02X}'.format(opcode) + " (Data) "+ ("None" if not data else ' '.join('{:02X}'.format(x) for x in data)))
	return True

# Plugin loaded
log('Plugin: '+pName+' v'+pVersion+' succesfully loaded')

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


autosave = SilkbotAutosave(pName, readSettings, showSettings, shared=True, old=get_config_dir()+pName+'.json')


# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k1 dLpIEgXgoGxBCYGqB-Nn1frxv4NXJhTMZPxsOnXFgOBDE0hszigzn2v3zzVwQaItrMGRp-61dUTQ9hduhhK2LQ
