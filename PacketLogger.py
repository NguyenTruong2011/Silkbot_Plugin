# Name: PacketLogger
# Description: Ghi lại gói tin khi bạn thao tác bằng tay (vào LHKG, nói chuyện với cột triệu hồi, mời thành viên)
# Author: Silkbot
# Version: 1.0

import os
import time
import Silkbot

# Movement, HP/MP, spawn and combat packets flood the file and are not needed to learn a dialog flow.
NOISY = {"0xB021", "0x3057", "0x30BF", "0x3015", "0x3016", "0x3017", "0x3018", "0x3019",
         "0x2002", "0xB070", "0xB071", "0x3056", "0x30D0", "0x3054"}

folder = os.path.join(Silkbot.get_config_dir(), "Logs", "Packets")
os.makedirs(folder, exist_ok=True)
path = os.path.join(folder, "packets_" + time.strftime("%Y%m%d_%H%M%S") + ".txt")
out = open(path, "a", encoding="utf-8")


def write(line):
    out.write(time.strftime("%H:%M:%S ") + line + "\n")
    out.flush()


def on_packet_from_client(opcode, data):
    write("CLIENT->SERVER " + str(opcode) + " " + str(data))


def on_packet_from_server(opcode, data):
    if str(opcode) not in NOISY:
        write("SERVER->CLIENT " + str(opcode) + " " + str(data))


def note(text):
    write("===== " + text)
    Silkbot.log("[PacketLogger] " + text)


def dump_npcs():
    note("NPC xung quanh:")
    for npc in Silkbot.get_npcs():
        write("  NPC uid=%s model=%s servername=%s name=%s" % (npc["uid"], npc["model"], npc["servername"], npc["name"]))


def mark_gate():
    note("BUOC 1: chuan bi noi chuyen voi Cong dich chuyen")
    dump_npcs()


def mark_pillar():
    note("BUOC 2: chuan bi noi chuyen voi Cot trieu hoi")
    dump_npcs()


def mark_summon():
    note("BUOC 3: chuan bi bam Trieu tap")
    for member in Silkbot.get_party():
        write("  MEMBER uid=%s player_id=%s name=%s" % (member["uid"], member["player_id"], member["name"]))


gui = Silkbot.GUI("PacketLogger")
gui.Label("Bấm nút tương ứng NGAY TRƯỚC mỗi bước, rồi thao tác bằng tay trong game.", 10, 10, None, None)
gui.Button("1. Trước khi vào cổng", 10, 40, 180, 30, mark_gate)
gui.Button("2. Trước khi nói chuyện với cột", 10, 80, 180, 30, mark_pillar)
gui.Button("3. Trước khi bấm Triệu tập", 10, 120, 180, 30, mark_summon)
gui.Label("File: " + path, 10, 165, None, None)

note("Bat dau ghi goi tin vao " + path)
# silkbot-seal: k1 U2mCwJ4oiuzqviP_lnJwTRQRy0rTDGmYU3NpJi8GC4pHGXKDKDajyjWmZ8ysxu0HfYoFF40Us5EGHqchaMSakQ
