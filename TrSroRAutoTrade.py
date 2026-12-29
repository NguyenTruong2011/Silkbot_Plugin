# Name: TrSroRAutoTrade
# Description: Automatically starts and manages trade runs when the configured Specialty Goods Box target is reached.
# Author: Silkbot
# Version: 1.2
#
# Silkbot edition of the phBot plugin 'FSroRAutoTrade' (FSroRAutoTrade.py).
# The plugin's code below is the author's; Silkbot's phBot compatibility layer runs it.
# 1.1 (S69, 2026-12-26): the settings save themselves 1 s after the last change, one file per character (no Save button).
# The old file for all characters (settings.json) is read while a character has none of its own.
# 1.2 (S69, 2026-12-26): the page in Vietnamese and laid out for Silkbot (nothing overlaps or is cut any more).
# Functions of phBot that Silkbot does not have yet are listed in the log when the plugin uses them.

__silkbot_name__ = 'TrSroRAutoTrade'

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
    'Aktif training area yok': 'chưa có bãi',
    'Karakter konumu hazir degil': 'chưa biết vị trí',
    'API hatasi: {}': 'lỗi: {}',
    'Bilinmiyor': 'chưa biết',
    'Trade profili istendi; etkin profil dogrulanacak.': 'Đang đổi sang profile buôn.',
    'START received; trade profile active.': 'Bắt đầu đi, đã đổi sang profile buôn.',
    'Desteklenen script kodlamalariyla okunamadi: {}': 'File script bị lỗi chữ: {}',
    'Kervan scripti: {}': 'Script đi buôn: {}',
    'Telegram returned HTTP {}': 'Telegram báo lỗi {}',
    'Telegram rejected the request': 'Telegram từ chối',
    'Son gorulen yuk: {} kutu.': 'Lúc cuối còn {} hộp.',
    'Job iteminin cikarilmasi hazirlaniyor.': 'Chuẩn bị cởi đồ nghề.',
    'Iceride': 'đang ở trong bãi',
    'Disarida': 'đang ở ngoài bãi',
    'Telegram {} result: {}': 'Telegram ({}): {}',
    'Status': 'Trạng thái',
    'Main': 'Quay lại',
    'Plugin enabled': 'Bật plugin',
    'BOX CONTROL': 'HỘP HÀNG',
    'Total boxes:': 'Số hộp đang có:',
    'Trade target:': 'Đủ bao nhiêu thì đi:',
    'Safety limit (<):': 'Bán xong còn dưới:',
    'Action delay:': 'Giãn cách thao tác:',
    'Check Boxes': 'Đếm hộp',
    'JOB ITEM': 'ĐỒ NGHỀ',
    'Refresh Job Items': 'Làm mới',
    'Keep job item equipped while grinding': 'Vẫn mặc đồ nghề khi train',
    'Required script commands:': 'Script bắt buộc phải có 2 lệnh:',
    'After trade: FSroRAutoTrade_settled': 'Sau khi bán hàng: FSroRAutoTrade_settled',
    'Script end: FSroRAutoTrade_complete': 'Cuối script: FSroRAutoTrade_complete',
    'TRADE SCRIPT': 'SCRIPT ĐI BUÔN',
    'Refresh Scripts': 'Làm mới',
    'Start Trade Manually': 'Đi buôn ngay',
    'Abort Local': 'Dừng',
    'Re-arm This Client': 'Cho chạy lại',
    'LIVE STATUS': 'TÌNH TRẠNG',
    'State:': 'Trạng thái:',
    'Training Area:': 'Bãi huấn luyện:',
    'Party synchronized trade': 'Cả tổ đội cùng đi buôn',
    'This character is coordinator': 'Nhân vật này điều phối',
    'Recover bot after trade errors': 'Lỗi thì tự về thành, train lại',
    'Skip training area check': 'Không cần đang ở trong bãi',
    'Coordinator:': 'Người điều phối:',
    'Required members:': 'Thành viên cần có:',
    'Farm Profile:': 'Profile train:',
    'Trade Profile:': 'Profile buôn:',
    'Profiles': 'Làm mới',
    'CHECK interval:': 'Hỏi lại mỗi:',
    'sec': 'giây',
    'TELEGRAM NOTIFICATIONS': 'THÔNG BÁO QUA TELEGRAM',
    'Bot token:': 'Token của bot:',
    'Chat ID:': 'Chat ID:',
    'NOTIFICATION TYPES': 'BÁO CHO TÔI KHI',
    'Manual event:': 'Gửi thử loại:',
    'Error / detail:': 'Nội dung lỗi:',
    'Send Selected Test': 'Gửi thử',
    'Trade started': 'Bắt đầu đi buôn',
    'Delivery completed': 'Đã giao hàng',
    'Trade completed': 'Đi buôn xong',
    'Character died': 'Nhân vật chết',
    'Transport died': 'Pet chở hàng chết',
    'Disconnected': 'Mất kết nối',
    'Plugin error': 'Plugin bị lỗi',
    'Recovery started': 'Bắt đầu xử lý lỗi',
    'Recovery succeeded': 'Xử lý lỗi xong',
    'Recovery failed': 'Xử lý lỗi không được',
    'Party sync started': 'Tổ đội bắt đầu đi cùng nhau',
    'Party sync cancelled': 'Hủy đi cùng tổ đội',
    'Event: {}': 'Việc: {}',
    'Character: {}': 'Nhân vật: {}',
    'Server: {}': 'Server: {}',
    'State: {}': 'Trạng thái: {}',
    'Error / detail: {}': 'Chi tiết: {}',
    'Date and time: {}': 'Lúc: {}',
    'None': 'không có',
    'IDLE': 'ĐANG NGHỈ',
    'RETURNING': 'ĐANG VỀ THÀNH',
    'LEAVING_PARTY': 'ĐANG RỜI TỔ ĐỘI',
    'EQUIPPING': 'ĐANG MẶC ĐỒ NGHỀ',
    'RUNNING_TRADE': 'ĐANG ĐI BUÔN',
    'UNEQUIPPING': 'ĐANG CỞI ĐỒ NGHỀ',
    'WAITING_ACTION': 'ĐANG CHỜ',
    'SETTLING_POUCH': 'ĐANG ĐẾM LẠI HÀNG',
    'DEATH_RECOVERY': 'ĐANG XỬ LÝ KHI CHẾT',
    'ERROR_RECOVERY': 'ĐANG XỬ LÝ LỖI',
    'ERROR': 'LỖI',
    '=== FSroRAutoTrade LIVE STATUS ===': '=== TÌNH TRẠNG ===',
    'Plugin enabled : {}': 'Bật plugin: {}',
    'State : {}': 'Trạng thái: {}',
    'Cycle active : {}': 'Đang đi buôn: {}',
    'Cycle armed : {}': 'Sẵn sàng cho chuyến kế: {}',
    'Skip training check : {}': 'Không cần ở trong bãi: {}',
    'Pending action : {}': 'Việc đang chờ: {}',
    'Boxes / target : {} / {}': 'Số hộp / cần có: {} / {}',
    'Safety limit : <{}': 'Bán xong còn dưới: {}',
    'Action delay : {} ms': 'Giãn cách thao tác: {} ms',
    'Training status : {}': 'Bãi huấn luyện: {}',
    'Training streak : {}/3': 'Số lần thấy ở trong bãi: {}/3',
    'Position region : {}': 'Region đang đứng: {}',
    'Training region : {}': 'Region của bãi: {}',
    'Distance / radius : {} / {}': 'Cách tâm bãi / bán kính: {} / {}',
    'Selected job item : {}': 'Đồ nghề đã chọn: {}',
    'Selected script : {}': 'Script đã chọn: {}',
    'Sync enabled : {}': 'Đi cùng tổ đội: {}',
    'CHECK interval : {} sec': 'Hỏi lại mỗi: {} giây',
    'Error auto-recovery : {}': 'Tự xử lý lỗi: {}',
    'Sync coordinator : {}': 'Người điều phối: {}',
    'Sync phase / run : {} / {}': 'Bước đồng bộ / mã: {} / {}',
    'READY / expected : {} / {}': 'Đã sẵn sàng / cần có: {} / {}',
    'ACK / expected : {} / {}': 'Đã xác nhận / cần có: {} / {}',
    'Farm / trade profile : {} / {}': 'Profile train / buôn: {} / {}',
    'Trade settled received : {}': 'Đã nhận lệnh bán xong: {}',
    'Trade complete received : {}': 'Đã nhận lệnh hết script: {}',
    'Transport event pending : {}': 'Đang kiểm tra pet chở hàng: {}',
    'Last transport load : {}': 'Hàng trên pet lần cuối: {}',
    'Transport load seen : {}': 'Đã thấy hàng trên pet: {}',
    'Transport delivered : {}': 'Pet đã giao hàng: {}',
    'Automatic trigger blockers : {}': 'Vì sao chưa tự đi: {}',
    'Last update : {}': 'Cập nhật lúc: {}',
    'True': 'có',
    'False': 'không',
    'NONE - ready to trigger': 'không vướng gì, sẵn sàng đi',
    '{}, {}': '{}, {}',
    'Plugin disabled': 'plugin đang tắt',
    'Error/recovery state': 'đang có lỗi',
    'Cycle already active': 'đang đi buôn rồi',
    'Training is not 3/3': 'chưa đứng yên trong bãi',
    'Cycle is not armed': 'chưa sẵn sàng cho chuyến kế',
    'Boxes below target': 'chưa đủ hộp',
    'Invalid box/target value': 'số hộp nhập chưa đúng',
    'Config klasoru hazirlaniyor...': 'Đang chuẩn bị thư mục...',
    'Config klasoru olusturulamadi: {}': 'Không tạo được thư mục: {}',
    'Kontrol bekleniyor.': 'Chưa kiểm tra.',
    'Konum okunamadi: {}': 'Không đọc được vị trí: {}',
    'Aktif training area yok.': 'Chưa có bãi huấn luyện.',
    'Karakter konumu hazir degil.': 'Chưa biết vị trí nhân vật.',
    'Training verisi gecersiz: {}': 'Dữ liệu bãi không đúng: {}',
    'Gecersiz veri: {}': 'Dữ liệu không đúng: {}',
    'Iceride {}m/{}m ({}/3)': 'Trong bãi {} m / {} m ({}/3)',
    'Disarida {}m/{}m': 'Ngoài bãi {} m / {} m',
    'Plugin pasif.': 'Plugin đang tắt.',
    'Plugin aktif.': 'Đã bật plugin.',
    '{} ({} ms bekleniyor)': '{} (chờ {} ms)',
    '{} Otomatik hata kurtarma icin sehir dogrulaniyor.': '{} Đang chờ về thành để tự xử lý.',
    'Training area 3/3 dogrulandi; hata sifirlandi ve kontrol yeniden basladi.': 'Đã trở lại bãi, bỏ qua lỗi cũ và kiểm tra tiếp.',
    'Job pouch okunamadi: {}': 'Không đọc được túi hàng: {}',
    'Job pouch verisi henuz hazir degil.': 'Chưa có thông tin túi hàng.',
    'Transport kontrol edilemedi: {}': 'Không xem được pet chở hàng: {}',
    'Transport yuku teslimat sonrasi bosaldi ({} -> 0).': 'Pet đã giao hết hàng ({} -> 0).',
    'Transport event teleport kaynakli; yok sayildi.': 'Pet biến mất do dịch chuyển, bỏ qua.',
    'Transport event region gecisi kaynakli; yok sayildi.': 'Pet biến mất do đổi vùng, bỏ qua.',
    'Transport halen canli; olum eventi yok sayildi.': 'Pet vẫn còn sống, bỏ qua.',
    'Trade teslimati isaretlendi; pet termination eventi yok sayildi.': 'Đã giao hàng, pet biến mất là bình thường.',
    'Yuk teslim edilip transport kapatildi; event yok sayildi.': 'Đã giao hàng và cất pet, bỏ qua.',
    'Transport olumu dogrulandi; son gorulen yuk {} kutu.': 'Pet chở hàng đã chết, lúc cuối còn {} hộp.',
    'Transport eventi yuk snapshoti olmadigi icin yok sayildi.': 'Chưa từng thấy hàng trên pet, bỏ qua.',
    'Transport eventi alindi (ID: {}); dogrulama bekleniyor.': 'Pet chở hàng biến mất (ID: {}), đang kiểm tra.',
    '{} tam sayi olmali.': '{} phải là số.',
    '{} en az {} olmali.': '{} ít nhất là {}.',
    'Kervan hedefi': 'Số hộp cần có',
    'Komut gecikmesi': 'Giãn cách thao tác',
    'Guvenlik siniri': 'Số hộp còn lại',
    'CHECK araligi': 'Thời gian hỏi lại',
    'phBot profilleri okunamadi: {}': 'Không đọc được danh sách profile: {}',
    'Profil yuklendi: {}': 'Đã nạp cài đặt: {}',
    'Party sync mesaji hatasi: {}': 'Lỗi khi nhắn tổ đội: {}',
    'Party sync mesaji gonderilemedi: {}': 'Không nhắn được cho tổ đội: {}',
    '{} profili secilmedi.': 'Chưa chọn profile {}.',
    '{} profili yuklenemedi: {}': 'Không đổi được sang profile {}: {}',
    '{} profili dogrulanamadi: {}': 'Chưa đổi được sang profile {}: {}',
    'Zaten aktif bir kervan islemi var.': 'Đang đi buôn rồi.',
    'Kervan baslatmak icin once Plugin aktif secenegini acin.': 'Hãy tích Bật plugin trước.',
    'Otomatik kervan icin karakter training area icinde olmali.': 'Nhân vật phải ở trong bãi huấn luyện.',
    'Once kullanilacak job itemini secin.': 'Hãy chọn đồ nghề trước.',
    'Once kervan scriptini secin.': 'Hãy chọn script đi buôn trước.',
    'Secilen kervan scripti bulunamadi.': 'Không thấy script đã chọn.',
    'Bot ve walking durduruldu; return scroll hazirlaniyor.': 'Đã dừng bot, chuẩn bị dùng cuộn về thành.',
    'Return scroll kullaniliyor.': 'Đang dùng cuộn về thành.',
    'Return scroll kullanilamadi veya bulunamadi.': 'Không dùng được cuộn về thành.',
    'Return scroll hatasi: {}': 'Lỗi cuộn về thành: {}',
    'Party bilgisi okunamadi: {}': 'Không đọc được tổ đội: {}',
    'Sehre varildi; partyden cikiliyor.': 'Đã tới thành, đang rời tổ đội.',
    'Sehre varildi; sonraki islem hazirlaniyor.': 'Đã tới thành, chuẩn bị bước kế.',
    'Secilen job itemi envanterde bulunamadi.': 'Không thấy đồ nghề trong túi.',
    'Job itemi zaten giyili; kervan scripti hazirlaniyor.': 'Đã mặc đồ nghề, chuẩn bị chạy script.',
    'Job itemi giyiliyor: {}': 'Đang mặc đồ nghề: {}',
    'Job itemi giyildi; kervan scripti hazirlaniyor.': 'Đã mặc đồ nghề, chuẩn bị chạy script.',
    'Kervan scripti okunamadi: {}': 'Không đọc được script: {}',
    'Kervan scripti bos.': 'Script trống.',
    'Script sonunda FSroRAutoTrade_complete komutu bulunmuyor.': 'Cuối script thiếu lệnh FSroRAutoTrade_complete.',
    'Trade komutundan sonra FSroRAutoTrade_settled komutu bulunmuyor.': 'Sau lệnh bán hàng thiếu FSroRAutoTrade_settled.',
    'Kervan scripti baslatilamadi: {}': 'Không chạy được script: {}',
    'phBot kervan scriptini baslatmayi reddetti.': 'Silkbot không chạy được script này.',
    'Kervan scripti calisiyor: {}': 'Đang chạy script: {}',
    'Tamamlama komutu alindi; karakterin sehirde oldugu dogrulaniyor.': 'Hết script, đang xem đã ở trong thành chưa.',
    'Karakterin sehirde oldugu {} saniyede dogrulanamadi.': 'Sau {} giây vẫn chưa ở trong thành.',
    'Sehir dogrulandi; teslim sonrasi job pouch guncellenmesi bekleniyor.': 'Đã ở trong thành, đang đếm lại hàng.',
    'Kutu guvenlik siniri gecersiz.': 'Số hộp còn lại nhập chưa đúng.',
    'Pouch sabitleniyor: {} kutu ({}/{}), gerekli: <{}': 'Đang đếm lại: còn {} hộp ({}/{}), cần dưới {}',
    'Pouch dogrulandi: {} kutu kaldi.': 'Đã đếm xong: còn {} hộp.',
    'Botun baslatilmasi hazirlaniyor.': 'Chuẩn bị Start Bot.',
    'Teslim sonrasi job pouch {} saniyede okunamadi.': 'Sau {} giây vẫn chưa đọc được túi hàng.',
    'Teslim sonrasi {} kutu kaldi; guvenli kosul <{} saglanmadi.': 'Bán xong còn {} hộp, phải dưới {}.',
    'Job itemi icin bos envanter slotu kontrol ediliyor.': 'Đang tìm ô trống để cởi đồ nghề.',
    "Bos envanter slotunun API'de gorunmesi bekleniyor.": 'Đang chờ có ô trống trong túi.',
    'Job itemi envanter slotu {} konumuna cikariliyor.': 'Đang cởi đồ nghề vào ô {}.',
    'Job itemi cikarildi; bot hazirlaniyor.': 'Đã cởi đồ nghề, chuẩn bị Start Bot.',
    'Farm profiline donulemedi; bot guvenlik icin baslatilmadi.': 'Không trở lại được profile train, không Start Bot cho an toàn.',
    'Farm profili istendi; etkin profil dogrulanacak.': 'Đang trở lại profile train.',
    'Farm profili 5 saniye sonra dogrulanamadi; bot guvenlik icin baslatilmadi.': 'Sau 5 giây chưa trở lại được profile train, không Start Bot cho an toàn.',
    'Trade profili 5 saniye sonra dogrulanamadi.': 'Sau 5 giây chưa đổi được sang profile buôn.',
    'Farm profile request error: {}': 'Lỗi khi đổi profile train: {}',
    'Farm profile verification error: {}': 'Lỗi khi xem profile train: {}',
    'Trade profile request error: {}': 'Lỗi khi đổi profile buôn: {}',
    'Trade profile verification error: {}': 'Lỗi khi xem profile buôn: {}',
    'Bot baslatilamadi: {}': 'Không Start Bot được: {}',
    'phBot botu baslatmayi reddetti.': 'Không Start Bot được.',
    'Kervan tamamlandi; bot bir kez baslatildi.': 'Đi buôn xong, đã Start Bot.',
    'Bot yeniden baslatildi.': 'Đã Start Bot lại.',
    'Karakter sehirde dogrulandi ve bot baslatildi.': 'Nhân vật đã ở trong thành, đã Start Bot.',
    'Sehirde yeniden dogma istegi gonderilemedi: {}': 'Không hồi sinh về thành được: {}',
    'Sehirde yeniden dogma istegi gonderildi ({}/{}).': 'Đang hồi sinh về thành ({}/{}).',
    'Teslimat komutu aktif kervan disinda yok sayildi.': 'Không đi buôn, bỏ qua lệnh bán xong.',
    'Trade teslim edildi; bekleyen pet termination eventi yok sayildi.': 'Đã giao hàng, pet biến mất là bình thường.',
    'Trade teslimat komutu alindi.': 'Đã bán hàng xong.',
    'Tamamlama komutu aktif kervan disinda yok sayildi.': 'Không đi buôn, bỏ qua lệnh hết script.',
    'Kervan tamamlama komutu alindi; sehir kontrol ediliyor.': 'Hết script, đang xem đã ở trong thành chưa.',
    'Olum sonrasi teleport algilandi; sehir dogrulaniyor.': 'Đã hồi sinh, đang xem đã ở trong thành chưa.',
    'Karakter oldu; sehirde yeniden dogma hazirlaniyor.': 'Nhân vật chết, chuẩn bị hồi sinh về thành.',
    'Sehirde yeniden dogma hazirlaniyor.': 'Chuẩn bị hồi sinh về thành.',
    'Olum sonrasi sehirde yeniden dogma baslatildi.': 'Đang hồi sinh về thành.',
    'Kervan dongusu sirasinda baglanti kesildi; otomatik devam iptal edildi.': 'Mất kết nối khi đang đi buôn, không tự đi tiếp.',
    'Aktif kervan veya sync sirasinda baglanti kesildi.': 'Mất kết nối khi đang đi buôn.',
    'Plugin kapatildi/reload edildi; aktif kervan islemi durduruldu.': 'Plugin được tắt hoặc nạp lại, đã dừng đi buôn.',
    'Specialty Goods Box toplam: {}': 'Tổng số hộp hàng: {}',
    '{} job itemi bulundu.': 'Thấy {} đồ nghề.',
    'OUTFIT/job itemi bulunamadi.': 'Không thấy đồ nghề trong túi.',
    '{} script bulundu.': 'Thấy {} script.',
    'Script bulunamadi: {}': 'Không có script nào trong: {}',
    'Bekleyen komut bulunamadi.': 'Không có việc nào đang chờ.',
    'Sehre donus zaman asimina ugradi.': 'Về thành quá lâu.',
    'Partyden cikildi; job itemi hazirlaniyor.': 'Đã rời tổ đội, chuẩn bị mặc đồ nghề.',
    'Partyden cikis zaman asimina ugradi.': 'Rời tổ đội quá lâu.',
    'Job itemi giyme zaman asimina ugradi.': 'Mặc đồ nghề quá lâu.',
    'Kervan scripti zaman asimina ugradi.': 'Script đi buôn chạy quá lâu.',
    'Hata kurtarma: karakter {} saniyede canli ve sehirde dogrulanamadi.': 'Xử lý lỗi: sau {} giây nhân vật vẫn chưa ở trong thành.',
    'Kurtarilabilir hata: karakter sehirde ve canli dogrulandi.': 'Nhân vật đã ở trong thành, xử lý lỗi tiếp.',
    'Hata kurtarma tamamlandi; farm profili ve bot hazirlaniyor.': 'Xử lý lỗi xong, chuẩn bị Start Bot.',
    'Hata kurtarma tamamlandi; job itemi kontrol ediliyor.': 'Xử lý lỗi xong, xem lại đồ nghề.',
    'Olum sonrasi sehre donus {} saniyede tamamlanmadi.': 'Sau {} giây vẫn chưa về được thành.',
    'Sehirde yeniden dogma basarisiz: {} deneme cevapsiz kaldi.': 'Hồi sinh về thành không được sau {} lần thử.',
    'Karakter sehirde ve canli; kasilma duzeni hazirlaniyor.': 'Nhân vật đã ở trong thành, chuẩn bị train lại.',
    'Olum sonrasi sehir dogrulandi; bot hazirlaniyor.': 'Đã về thành, chuẩn bị Start Bot.',
    'Olum sonrasi sehir dogrulandi; job itemi kontrol ediliyor.': 'Đã về thành, xem lại đồ nghề.',
    'Job itemi {} saniyede cikarilamadi; slot {} icin gonderilen tek tasima istegi tamamlanmadi.': 'Sau {} giây vẫn chưa cởi được đồ nghề vào ô {}.',
    'Job itemi {} saniyede cikarilamadi; API bos envanter slotu gostermedi.': 'Sau {} giây vẫn chưa cởi được đồ nghề, túi không có ô trống.',
    'Sync idle.': 'Chưa đi cùng tổ đội.',
    'Coordinator name is empty': 'Chưa ghi tên người điều phối',
    'Farm or trade profile is not selected': 'Chưa chọn profile train hoặc profile buôn',
    'Farm and trade profiles must be different': 'Profile train và profile buôn phải khác nhau',
    'Required members list is empty': 'Chưa ghi thành viên cần có',
    'Required members must include coordinator': 'Danh sách thành viên phải có người điều phối',
    'Waiting READY: {}/{}': 'Chờ sẵn sàng: {}/{}',
    'START rejected locally: {}': 'Chưa đi được: {}',
    'Trade profile could not be activated': 'Không đổi được sang profile buôn',
    'Trade profile could not be verified after 5 seconds': 'Sau 5 giây chưa đổi được sang profile buôn',
    'START received; trade profile active': 'Bắt đầu đi, đã đổi sang profile buôn',
    'Coordinator timeout; waiting for a new CHECK.': 'Người điều phối không trả lời, đang chờ lượt mới.',
    'Coordinator no longer ready: {}': 'Người điều phối chưa sẵn sàng: {}',
    'All READY; waiting final ACK': 'Mọi người đã sẵn sàng, chờ xác nhận',
    'Sync aborted before START: {}': 'Hủy trước khi đi: {}',
    'Sync aborted: ACK timeout': 'Hủy: chờ xác nhận quá lâu',
    'Sync aborted by coordinator: {}': 'Người điều phối đã hủy: {}',
    'Trade completed; farm profile active.': 'Đi buôn xong, đã về profile train.',
    'READY {}; coordinator command pending': 'Sẵn sàng ({} hộp), chờ người điều phối',
    'WAIT: {}': 'Chưa sẵn sàng: {}',
    '{} waiting: {}': '{} chưa sẵn sàng: {}',
    'Waiting ACK: {}/{}': 'Chờ xác nhận: {}/{}',
    'Sync failed: {}': 'Không đi cùng được: {}',
    'Final ACK sent; START pending': 'Đã xác nhận, chờ lệnh đi',
    'PREPARE rejected: {}': 'Chưa chuẩn bị được: {}',
    'Disconnected; sync reset.': 'Mất kết nối, làm lại từ đầu.',
    '{} phBot profiles found.': 'Thấy {} profile.',
    'No phBot profiles found for this character.': 'Không thấy profile nào.',
    'Party synchronization disabled.': 'Đã tắt đi cùng tổ đội.',
    'Coordinator setting changed.': 'Đã đổi người điều phối.',
    'Local operation aborted; Farm Profile restore failed.': 'Đã dừng, nhưng chưa về được profile train.',
    'Local operation stopped, but Farm Profile could not be restored.': 'Đã dừng, nhưng chưa về được profile train.',
    'Local operation aborted; this client is not armed.': 'Đã dừng. Bấm Cho chạy lại khi muốn tự đi tiếp.',
    'Local operation aborted; use Re-arm This Client after fixing the issue.': 'Đã dừng. Bấm Cho chạy lại khi muốn tự đi tiếp.',
    'Cannot re-arm while a local operation is active or not IDLE.': 'Đang có việc dở, chưa cho chạy lại được.',
    'Cannot re-arm until the Farm Profile is restored.': 'Phải trở lại profile train trước.',
    'Local client re-armed; waiting for synchronization.': 'Đã cho chạy lại, chờ tổ đội.',
    'This client is re-armed and ready for normal synchronization checks.': 'Đã cho chạy lại, sẵn sàng tự đi.',
    'Training area check skipped for automatic trade starts.': 'Tự đi buôn cả khi không ở trong bãi.',
    'Training area check required for automatic trade starts.': 'Chỉ tự đi buôn khi đang ở trong bãi.',
    'Ready': 'Sẵn sàng',
    'Enter a valid Bot Token and Chat ID': 'Token hoặc Chat ID chưa đúng',
    'Sending selected Telegram test...': 'Đang gửi thử...',
    'Telegram SSL verification failed; compatibility retry started.': 'Kết nối Telegram bị từ chối chứng chỉ, đang thử cách khác.',
    'Telegram notification skipped: invalid token or Chat ID.': 'Không gửi Telegram: token hoặc Chat ID chưa đúng.',
    'Message sent with verified SSL': 'Đã gửi',
    'Message sent using SSL compatibility mode': 'Đã gửi',
    'Network error: {}': 'Lỗi mạng: {}',
    'SSL compatibility retry failed: {}': 'Vẫn không gửi được: {}',
    'Loaded - Made By Silkbot': 'Đã nạp',
}
QtBind = SilkbotPage(QtBind, _VI)
log = QtBind.logger(log)

import phBotChat
import datetime
import json
import os
import ssl
import struct
import threading
import time
import urllib.error
import urllib.request
import webbrowser


pName = 'FSroRAutoTrade'
pVersion = '1.2'
DISCORD_URL = ''
CHAT_PARTY = 4
SYNC_PROTOCOL = '#FRT'

EVENT_TRANSPORT_DIED = 3
EVENT_DIED = 7

STATE_IDLE = 'IDLE'
STATE_RETURNING = 'RETURNING'
STATE_LEAVING_PARTY = 'LEAVING_PARTY'
STATE_EQUIPPING = 'EQUIPPING'
STATE_RUNNING_TRADE = 'RUNNING_TRADE'
STATE_UNEQUIPPING = 'UNEQUIPPING'
STATE_WAITING_ACTION = 'WAITING_ACTION'
STATE_SETTLING_POUCH = 'SETTLING_POUCH'
STATE_DEATH_RECOVERY = 'DEATH_RECOVERY'
STATE_ERROR_RECOVERY = 'ERROR_RECOVERY'
STATE_ERROR = 'ERROR'

POLL_SECONDS = 1.0
RETURN_TIMEOUT = 90.0
PARTY_TIMEOUT = 20.0
EQUIP_TIMEOUT = 20.0
TRADE_TIMEOUT = 5400.0
CITY_CONFIRM_TIMEOUT = 90.0
DEATH_RECOVERY_TIMEOUT = 60.0
ERROR_RECOVERY_TIMEOUT = 90.0
RESPAWN_RETRY_SECONDS = 5.0
RESPAWN_MAX_ATTEMPTS = 3
RESPAWN_FINAL_WAIT_SECONDS = 10.0
POUCH_SETTLE_TIMEOUT = 30.0
POUCH_SETTLE_INTERVAL = 2.0
POUCH_STABLE_READS = 3
ACTION_RETRY_SECONDS = 3.0
TRANSPORT_DEATH_CONFIRM_SECONDS = 5.0
TRANSPORT_TELEPORT_GRACE_SECONDS = 5.0
TRANSPORT_SNAPSHOT_MAX_AGE = 10.0
DEFAULT_SYNC_CHECK_INTERVAL = 10.0
PROFILE_VERIFY_DELAY = 5.0
SYNC_RESPONSE_TIMEOUT = 30.0
SYNC_PREPARE_TIMEOUT = 30.0

state = STATE_IDLE
state_since = time.time()
last_poll = 0.0
last_action = 0.0
cycle_active = False
cycle_armed = True
unequip_request_sent = False
unequip_destination = -1
trade_command_received = False
trade_settled_received = False
trade_complete_time = 0.0
profile_name = 'default'
settings_loading = False
job_candidates = []
script_candidates = []
training_inside_streak = 0
pending_action = None
pending_action_delay = None
pouch_settle_started = 0.0
pouch_last_poll = 0.0
pouch_last_count = None
pouch_stable_reads = 0
death_teleport_received = False
respawn_attempts = 0
last_respawn_request = 0.0
last_box_count = None
status_panel_open = False
STATUS_OFFSCREEN_X = -3000
pending_transport_death_time = 0.0
pending_transport_death_region = 0
last_teleport_time = 0.0
tracked_transport_id = 0
transport_load_seen = False
transport_unloaded_after_load = False
last_transport_box_count = None
last_transport_snapshot_time = 0.0
profile_candidates = []
trade_profile_active = False
sync_run_id = ''
sync_phase = 'IDLE'
sync_expected_members = set()
sync_ready_members = {}
sync_ack_members = set()
sync_member_aliases = {}
sync_last_check = 0.0
sync_phase_since = 0.0
sync_wait_details = {}
current_language = 'en'
telegram_panel_open = False
telegram_results = []
telegram_last_events = {}
recovery_in_progress = False
TELEGRAM_TIMEOUT = 8
TELEGRAM_EVENT_KEYS = (
    'trade_started', 'delivery', 'trade_completed', 'character_died',
    'transport_died', 'disconnected', 'plugin_error', 'recovery_started',
    'recovery_succeeded', 'recovery_failed', 'sync_started', 'sync_cancelled'
)
TELEGRAM_EVENT_TEXT = {
    'en': {
        'trade_started': 'Trade started', 'delivery': 'Delivery completed',
        'trade_completed': 'Trade completed', 'character_died': 'Character died',
        'transport_died': 'Transport died', 'disconnected': 'Disconnected',
        'plugin_error': 'Plugin error', 'recovery_started': 'Recovery started',
        'recovery_succeeded': 'Recovery succeeded',
        'recovery_failed': 'Recovery failed', 'sync_started': 'Party sync started',
        'sync_cancelled': 'Party sync cancelled'
    },
    'tr': {
        'trade_started': 'Kervan başladı', 'delivery': 'Teslimat gerçekleşti',
        'trade_completed': 'Kervan tamamlandı', 'character_died': 'Karakter öldü',
        'transport_died': 'Transport öldü', 'disconnected': 'Bağlantı kesildi',
        'plugin_error': 'Plugin hatası', 'recovery_started': 'Kurtarma başladı',
        'recovery_succeeded': 'Kurtarma başarılı',
        'recovery_failed': 'Kurtarma başarısız', 'sync_started': 'Party sync başladı',
        'sync_cancelled': 'Party sync iptal edildi'
    }
}


def _config_directory():
    try:
        root = get_config_dir()
    except Exception:
        root = None
    if not root:
        root = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(root, pName)


def _scripts_directory():
    return os.path.join(_config_directory(), 'scripts')


def _settings_path():
    return os.path.join(_config_directory(), 'settings.json')


def _ensure_directories():
    try:
        if not os.path.isdir(_scripts_directory()):
            os.makedirs(_scripts_directory())
        return True
    except Exception as ex:
        log('[%s] Config klasoru olusturulamadi: %s' % (pName, ex))
        return False


def _fixed_width_text(content, width):
    return ('<table width="%d" cellspacing="0" cellpadding="0">'
            '<tr><td>%s</td></tr></table>') % (width, content)


gui = QtBind.init(__name__, pName)

SCRIPTS_SHOWN = 'Config\\PyPlugins\\FSroRAutoTrade\\scripts'
QtBind.createLabel(gui, '<b>%s v%s</b>' % (__silkbot_name__, pVersion), 10, 10)
QtBind.createLabel(gui, 'Made By Silkbot', 665, 10)
QtBind.createLineEdit(gui, '', 10, 37, 750, 1)
btn_status_tab = QtBind.createButton(gui, 'btn_status_tab_clicked', 'Status', 380, 8)
btn_telegram_tab = QtBind.createButton(gui, 'btn_telegram_tab_clicked', 'Telegram', 480, 8)

lbl_box_section = QtBind.createLabel(gui, '<b>BOX CONTROL</b>', 10, 46)
chk_enabled = QtBind.createCheckBox(gui, 'chk_enabled_changed', 'Plugin enabled', 10, 70)
lbl_box_total_title = QtBind.createLabel(gui, 'Total boxes:', 10, 97)
lbl_box_count = QtBind.createLabel(
    gui, _fixed_width_text('<font color="#FF0000"><b>0</b></font>', 80), 150, 97)
lbl_target_title = QtBind.createLabel(gui, 'Trade target:', 10, 123)
txt_target = QtBind.createLineEdit(gui, '80', 150, 121, 48, 22)
lbl_safety_title = QtBind.createLabel(gui, 'Safety limit (<):', 10, 149)
txt_safety = QtBind.createLineEdit(gui, '5', 150, 147, 48, 22)
lbl_delay_title = QtBind.createLabel(gui, 'Action delay:', 10, 175)
txt_action_delay = QtBind.createLineEdit(gui, '2000', 150, 173, 64, 22)
lbl_delay_unit = QtBind.createLabel(gui, 'ms', 220, 175)
btn_check = QtBind.createButton(gui, 'btn_check_clicked', 'Check Boxes', 10, 200)

line_middle = QtBind.createLineEdit(gui, '', 310, 46, 1, 178)
lbl_job_section = QtBind.createLabel(gui, '<b>JOB ITEM</b>', 330, 46)
cmb_job_item = QtBind.createCombobox(gui, 330, 70, 320, 22)
btn_refresh_jobs = QtBind.createButton(gui, 'btn_refresh_jobs_clicked', 'Refresh Job Items', 660, 69)
chk_grind_with_job = QtBind.createCheckBox(
    gui, 'chk_grind_with_job_changed', 'Keep job item equipped while grinding', 330, 100)
lbl_required_commands = QtBind.createLabel(gui, '<b>Required script commands:</b>', 330, 130)
lbl_settled_command = QtBind.createLabel(gui, 'After trade: FSroRAutoTrade_settled', 330, 154)
lbl_complete_command = QtBind.createLabel(gui, 'Script end: FSroRAutoTrade_complete', 330, 178)

lbl_script_section = QtBind.createLabel(gui, '<b>TRADE SCRIPT</b> %s' % SCRIPTS_SHOWN, 10, 234)
cmb_script = QtBind.createCombobox(gui, 10, 258, 400, 22)
btn_refresh_scripts = QtBind.createButton(gui, 'btn_refresh_scripts_clicked', 'Refresh Scripts', 420, 257)
btn_manual = QtBind.createButton(gui, 'btn_manual_clicked', 'Start Trade Manually', 10, 290)
btn_abort = QtBind.createButton(gui, 'btn_abort_clicked', 'Abort Local', 170, 290)
btn_rearm = QtBind.createButton(gui, 'btn_rearm_clicked', 'Re-arm This Client', 265, 290)

lbl_live_section = QtBind.createLabel(gui, '<b>LIVE STATUS</b>', 10, 324)
lbl_state_title = QtBind.createLabel(gui, 'State:', 10, 348)
lbl_state = QtBind.createLabel(
    gui, _fixed_width_text('<font color="#1f9d63"><b>IDLE</b></font>', 480), 150, 348)
lbl_message = QtBind.createLabel(
    gui, _fixed_width_text('<font color="#9aa0ac">Config klasoru hazirlaniyor...</font>', 700), 10, 372)
lbl_training_title = QtBind.createLabel(gui, 'Training Area:', 10, 396)
lbl_training = QtBind.createLabel(
    gui, _fixed_width_text('<font color="#9aa0ac">Kontrol bekleniyor.</font>', 600), 150, 396)

chk_sync_enabled = QtBind.createCheckBox(
    gui, 'chk_sync_enabled_changed', 'Party synchronized trade', STATUS_OFFSCREEN_X, 45)
chk_sync_coordinator = QtBind.createCheckBox(
    gui, 'chk_sync_coordinator_changed', 'This character is coordinator', STATUS_OFFSCREEN_X, 45)
chk_error_recovery = QtBind.createCheckBox(
    gui, 'chk_error_recovery_changed', 'Recover bot after trade errors', STATUS_OFFSCREEN_X, 45)
chk_skip_training = QtBind.createCheckBox(
    gui, 'chk_skip_training_changed', 'Skip training area check', STATUS_OFFSCREEN_X, 45)
lbl_sync_coordinator = QtBind.createLabel(gui, 'Coordinator:', STATUS_OFFSCREEN_X, 77)
txt_sync_coordinator = QtBind.createLineEdit(gui, '', STATUS_OFFSCREEN_X, 72, 180, 22)
lbl_sync_members = QtBind.createLabel(gui, 'Required members:', STATUS_OFFSCREEN_X, 77)
txt_sync_members = QtBind.createLineEdit(gui, '', STATUS_OFFSCREEN_X, 72, 300, 22)
lbl_farm_profile = QtBind.createLabel(gui, 'Farm Profile:', STATUS_OFFSCREEN_X, 112)
cmb_farm_profile = QtBind.createCombobox(gui, STATUS_OFFSCREEN_X, 107, 180, 22)
lbl_trade_profile = QtBind.createLabel(gui, 'Trade Profile:', STATUS_OFFSCREEN_X, 112)
cmb_trade_profile = QtBind.createCombobox(gui, STATUS_OFFSCREEN_X, 107, 180, 22)
btn_refresh_profiles = QtBind.createButton(
    gui, 'btn_refresh_profiles_clicked', 'Profiles', STATUS_OFFSCREEN_X, 106)
lbl_sync_state = QtBind.createLabel(
    gui, _fixed_width_text('<font color="#9aa0ac">Sync idle.</font>', 700),
    STATUS_OFFSCREEN_X, 180)
lbl_sync_check_interval = QtBind.createLabel(
    gui, 'CHECK interval:', STATUS_OFFSCREEN_X, 147)
txt_sync_check_interval = QtBind.createLineEdit(
    gui, '10', STATUS_OFFSCREEN_X, 142, 48, 22)
lbl_sync_check_interval_unit = QtBind.createLabel(
    gui, 'sec', STATUS_OFFSCREEN_X, 147)
lst_status_panel = QtBind.createList(gui, STATUS_OFFSCREEN_X, 210, 750, 230)

lbl_telegram_section = QtBind.createLabel(
    gui, '<b>TELEGRAM NOTIFICATIONS</b>',
    STATUS_OFFSCREEN_X, 42)
lbl_telegram_token = QtBind.createLabel(
    gui, 'Bot token:', STATUS_OFFSCREEN_X, 70)
txt_telegram_token = QtBind.createLineEdit(
    gui, '', STATUS_OFFSCREEN_X, 65, 390, 22)
lbl_telegram_chat = QtBind.createLabel(
    gui, 'Chat ID:', STATUS_OFFSCREEN_X, 104)
txt_telegram_chat = QtBind.createLineEdit(
    gui, '', STATUS_OFFSCREEN_X, 99, 220, 22)
lbl_telegram_types = QtBind.createLabel(
    gui, '<b>NOTIFICATION TYPES</b>',
    STATUS_OFFSCREEN_X, 134)
telegram_divider = QtBind.createLineEdit(gui, '', STATUS_OFFSCREEN_X, 154, 750, 1)

telegram_checkboxes = {}
telegram_checkbox_positions = []
for telegram_index, telegram_key in enumerate(TELEGRAM_EVENT_KEYS):
    telegram_column = telegram_index // 6
    telegram_row = telegram_index % 6
    telegram_x = 10 + (telegram_column * 375)
    telegram_y = 164 + (telegram_row * 25)
    telegram_widget = QtBind.createCheckBox(
        gui, 'telegram_checkbox_changed', TELEGRAM_EVENT_TEXT['en'][telegram_key],
        STATUS_OFFSCREEN_X, telegram_y)
    telegram_checkboxes[telegram_key] = telegram_widget
    telegram_checkbox_positions.append(
        (telegram_widget, telegram_x, telegram_y))

lbl_telegram_test_event = QtBind.createLabel(
    gui, 'Manual event:', STATUS_OFFSCREEN_X, 322)
cmb_telegram_test_event = QtBind.createCombobox(
    gui, STATUS_OFFSCREEN_X, 317, 205, 22)
lbl_telegram_test_state = QtBind.createLabel(
    gui, 'State:', STATUS_OFFSCREEN_X, 322)
txt_telegram_test_state = QtBind.createLineEdit(
    gui, 'RUNNING_TRADE', STATUS_OFFSCREEN_X, 317, 155, 22)
lbl_telegram_test_detail = QtBind.createLabel(
    gui, 'Error / detail:', STATUS_OFFSCREEN_X, 352)
txt_telegram_test_detail = QtBind.createLineEdit(
    gui, '', STATUS_OFFSCREEN_X, 347, 350, 22)
btn_telegram_test = QtBind.createButton(
    gui, 'btn_telegram_test_clicked', 'Send Selected Test', STATUS_OFFSCREEN_X, 382)
lbl_telegram_status = QtBind.createLabel(
    gui, _fixed_width_text('<font color="#9aa0ac">Ready</font>', 350),
    STATUS_OFFSCREEN_X, 408)

sync_panel_positions = (
    (chk_sync_enabled, 10, 46), (chk_sync_coordinator, 250, 46),
    (chk_error_recovery, 470, 46),
    (lbl_sync_coordinator, 10, 78), (txt_sync_coordinator, 120, 76),
    (lbl_sync_members, 320, 78), (txt_sync_members, 460, 76),
    (lbl_farm_profile, 10, 108), (cmb_farm_profile, 120, 105),
    (lbl_trade_profile, 320, 108), (cmb_trade_profile, 460, 105),
    (btn_refresh_profiles, 660, 104),
    (lbl_sync_check_interval, 10, 138), (txt_sync_check_interval, 120, 136),
    (lbl_sync_check_interval_unit, 174, 138), (chk_skip_training, 320, 136),
    (lbl_sync_state, 10, 166), (lst_status_panel, 10, 192)
)

telegram_panel_positions = tuple([
    (lbl_telegram_section, 10, 46),
    (lbl_telegram_token, 10, 74), (txt_telegram_token, 130, 72),
    (lbl_telegram_chat, 10, 102), (txt_telegram_chat, 130, 100),
    (lbl_telegram_types, 10, 132), (telegram_divider, 10, 156),
    (lbl_telegram_test_event, 10, 328), (cmb_telegram_test_event, 130, 325),
    (lbl_telegram_test_state, 350, 328), (txt_telegram_test_state, 440, 326),
    (lbl_telegram_test_detail, 10, 356), (txt_telegram_test_detail, 130, 354),
    (btn_telegram_test, 10, 386), (lbl_telegram_status, 130, 388)
] + telegram_checkbox_positions)

main_panel_positions = tuple((widget, x, y) for widget, x, y in (
    (lbl_box_section, 10, 46), (chk_enabled, 10, 70),
    (lbl_box_total_title, 10, 97), (lbl_box_count, 150, 97),
    (lbl_target_title, 10, 123), (txt_target, 150, 121),
    (lbl_safety_title, 10, 149), (txt_safety, 150, 147),
    (lbl_delay_title, 10, 175), (txt_action_delay, 150, 173),
    (lbl_delay_unit, 220, 175), (btn_check, 10, 200), (line_middle, 310, 46),
    (lbl_job_section, 330, 46), (cmb_job_item, 330, 70),
    (btn_refresh_jobs, 660, 69), (chk_grind_with_job, 330, 100),
    (lbl_required_commands, 330, 130), (lbl_settled_command, 330, 154),
    (lbl_complete_command, 330, 178), (lbl_script_section, 10, 234),
    (cmb_script, 10, 258), (btn_refresh_scripts, 420, 257),
    (btn_manual, 10, 290), (btn_abort, 170, 290), (btn_rearm, 265, 290),
    (lbl_live_section, 10, 324), (lbl_state_title, 10, 348),
    (lbl_state, 150, 348), (lbl_message, 10, 372),
    (lbl_training_title, 10, 396), (lbl_training, 150, 396)
))

TRANSLATIONS = {
    'en': {
        'status': 'Status', 'back': 'Main', 'telegram_tab': 'Telegram',
        'telegram_section': 'TELEGRAM NOTIFICATIONS', 'telegram_token': 'Bot token:',
        'telegram_chat': 'Chat ID:', 'telegram_types': 'NOTIFICATION TYPES',
        'telegram_event': 'Manual event:', 'telegram_state': 'State:',
        'telegram_detail': 'Error / detail:', 'telegram_test': 'Send Selected Test',
        'box_section': '<b>BOX CONTROL</b>',
        'enabled': 'Plugin enabled', 'total': 'Total boxes:',
        'target': 'Trade target:',
        'safety': 'Safety limit (<):',
        'delay': 'Action delay:',
        'check': 'Check Boxes', 'job_section': '<b>JOB ITEM</b>',
        'refresh_jobs': 'Refresh Job Items', 'grind_job': 'Keep job item equipped while grinding',
        'required': '<b>Required script commands:</b>',
        'settled': 'After trade: FSroRAutoTrade_settled',
        'complete': 'Script end: FSroRAutoTrade_complete',
        'script': '<b>TRADE SCRIPT</b> %s' % SCRIPTS_SHOWN,
        'refresh_scripts': 'Refresh Scripts', 
        'manual': 'Start Trade Manually', 'abort': 'Abort Local',
        'rearm': 'Re-arm This Client',
        'live': '<b>LIVE STATUS</b>',
        'state': 'State:',
        'training': 'Training Area:',
        'sync_enabled': 'Party synchronized trade', 'is_coordinator': 'This character is coordinator',
        'error_recovery': 'Recover bot after trade errors',
        'skip_training': 'Skip training area check',
        'coordinator': 'Coordinator:', 'members': 'Required members:',
        'farm': 'Farm Profile:', 'trade': 'Trade Profile:', 'profiles': 'Profiles',
        'sync_interval': 'CHECK interval:', 'seconds': 'sec'
    }
}


def _ui(key):
    return TRANSLATIONS.get(current_language, TRANSLATIONS['en']).get(key, key)


def _selected_telegram_event():
    selected = str(QtBind.text(gui, cmb_telegram_test_event) or '')
    for telegram_key in TELEGRAM_EVENT_KEYS:
        if selected == TELEGRAM_EVENT_TEXT[current_language][telegram_key]:
            return telegram_key
    return TELEGRAM_EVENT_KEYS[0]


def _fill_telegram_event_list(selected_key=None):
    QtBind.clear(gui, cmb_telegram_test_event)
    keys = list(TELEGRAM_EVENT_KEYS)
    if selected_key in keys:
        keys.remove(selected_key)
        keys.insert(0, selected_key)
    for telegram_key in keys:
        QtBind.append(
            gui, cmb_telegram_test_event,
            TELEGRAM_EVENT_TEXT[current_language][telegram_key])


def _apply_language(telegram_selected_key=None):
    pairs = (
        (lbl_box_section, 'box_section'), (chk_enabled, 'enabled'),
        (lbl_box_total_title, 'total'), (lbl_target_title, 'target'),
        (lbl_safety_title, 'safety'), (lbl_delay_title, 'delay'),
        (btn_check, 'check'), (lbl_job_section, 'job_section'),
        (btn_refresh_jobs, 'refresh_jobs'), (chk_grind_with_job, 'grind_job'),
        (lbl_required_commands, 'required'), (lbl_settled_command, 'settled'),
        (lbl_complete_command, 'complete'), (lbl_script_section, 'script'),
        (btn_refresh_scripts, 'refresh_scripts'),
        (btn_manual, 'manual'), (btn_abort, 'abort'), (btn_rearm, 'rearm'),
        (lbl_live_section, 'live'),
        (lbl_state_title, 'state'), (lbl_training_title, 'training'),
        (chk_sync_enabled, 'sync_enabled'), (chk_sync_coordinator, 'is_coordinator'),
        (chk_error_recovery, 'error_recovery'),
        (chk_skip_training, 'skip_training'),
        (lbl_sync_coordinator, 'coordinator'), (lbl_sync_members, 'members'),
        (lbl_farm_profile, 'farm'), (lbl_trade_profile, 'trade'),
        (btn_refresh_profiles, 'profiles'),
        (lbl_sync_check_interval, 'sync_interval'),
        (lbl_sync_check_interval_unit, 'seconds')
    )
    for widget, key in pairs:
        QtBind.setText(gui, widget, _ui(key))
    QtBind.setText(gui, btn_status_tab, _ui('back') if status_panel_open else _ui('status'))
    QtBind.setText(gui, btn_telegram_tab,
                   _ui('back') if telegram_panel_open else _ui('telegram_tab'))
    QtBind.setText(
        gui, lbl_telegram_section,
        '<b>%s</b>' % _ui('telegram_section'))
    QtBind.setText(gui, lbl_telegram_token, _ui('telegram_token'))
    QtBind.setText(gui, lbl_telegram_chat, _ui('telegram_chat'))
    QtBind.setText(
        gui, lbl_telegram_types,
        '<b>%s</b>' % _ui('telegram_types'))
    QtBind.setText(gui, lbl_telegram_test_event,
                   _ui('telegram_event'))
    QtBind.setText(gui, lbl_telegram_test_state,
                   _ui('telegram_state'))
    QtBind.setText(gui, lbl_telegram_test_detail,
                   _ui('telegram_detail'))
    QtBind.setText(gui, btn_telegram_test, _ui('telegram_test'))
    for telegram_key in TELEGRAM_EVENT_KEYS:
        QtBind.setText(
            gui, telegram_checkboxes[telegram_key],
            TELEGRAM_EVENT_TEXT[current_language][telegram_key])
    _fill_telegram_event_list(
        telegram_selected_key or _selected_telegram_event())


def _html_escape(value):
    return str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _set_message(message, write_log=False):
    QtBind.setText(gui, lbl_message,
                   _fixed_width_text(
                       '<font color="#9aa0ac">%s</font>' % _html_escape(message), 700))
    if write_log:
        log('[%s] %s' % (pName, message))


def _set_state(new_state, message):
    global state, state_since, last_action
    state = new_state
    state_since = time.time()
    last_action = 0.0
    color = '#CC0000' if new_state == STATE_ERROR else '#c98a1a'
    if new_state == STATE_IDLE:
        color = '#1f9d63'
    QtBind.setText(gui, lbl_state,
                   _fixed_width_text(
                       '<font color="%s"><b>● %s</b></font>' % (color, new_state), 480))
    _set_message(message, True)


def _set_training_text(message):
    QtBind.setText(gui, lbl_training, _fixed_width_text(
        '<font color="#9aa0ac">%s</font>' % _html_escape(message), 600))


def _set_sync_text(message, color='#9aa0ac'):
    QtBind.setText(gui, lbl_sync_state, _fixed_width_text(
        '<font color="%s">%s</font>' % (color, _html_escape(message)), 700))


def _set_telegram_status(message, color='#9aa0ac'):
    QtBind.setText(gui, lbl_telegram_status, _fixed_width_text(
        '<font color="%s"><b>%s</b></font>' %
        (color, _html_escape(message)), 350))


def _telegram_field_text():
    if current_language == 'tr':
        return {
            'event': 'Olay', 'character': 'Karakter', 'server': 'Sunucu',
            'state': 'Durum', 'detail': 'Hata / açıklama',
            'date': 'Tarih ve saat', 'none': 'Yok'
        }
    return {
        'event': 'Event', 'character': 'Character', 'server': 'Server',
        'state': 'State', 'detail': 'Error / detail',
        'date': 'Date and time', 'none': 'None'
    }


def _telegram_character_and_server():
    try:
        character = get_character_data() or {}
    except Exception:
        character = {}
    return (str(character.get('name') or 'default'),
            str(character.get('server') or '-'))


def _build_telegram_message(event_key, detail='', state_value=None):
    fields = _telegram_field_text()
    character_name, server_name = _telegram_character_and_server()
    detail = str(detail or '').strip() or fields['none']
    state_text = str(state if state_value is None else state_value)
    lines = [
        '🐫 FSroRAutoTrade',
        '%s: %s' % (
            fields['event'], TELEGRAM_EVENT_TEXT[current_language][event_key]),
        '%s: %s' % (fields['character'], character_name),
        '%s: %s' % (fields['server'], server_name),
        '%s: %s' % (fields['state'], state_text),
        '%s: %s' % (fields['detail'], detail),
        '%s: %s' % (
            fields['date'], datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    ]
    return '\n'.join(QtBind.vi(line) for line in lines)


def _telegram_credentials_are_valid(token, chat_id):
    return bool(token and ':' in token and chat_id)


def _telegram_certificate_error(error):
    reason = getattr(error, 'reason', error)
    text = ('%r %r' % (reason, error)).upper()
    return ('CERTIFICATE_VERIFY_FAILED' in text or
            'CERTIFICATE VERIFY FAILED' in text)


def _telegram_request(token, chat_id, message):
    endpoint = 'https://api.telegram.org/bot%s/sendMessage' % token
    payload = json.dumps({
        'chat_id': chat_id, 'text': message,
        'disable_web_page_preview': True
    }).encode('utf-8')
    return urllib.request.Request(
        endpoint, data=payload,
        headers={'Content-Type': 'application/json',
                 'User-Agent': '%s-%s' % (pName, pVersion)})


def _perform_telegram_request(request, context=None):
    if context is None:
        response = urllib.request.urlopen(request, timeout=TELEGRAM_TIMEOUT)
    else:
        response = urllib.request.urlopen(
            request, timeout=TELEGRAM_TIMEOUT, context=context)
    try:
        status_code = response.getcode()
        body = response.read().decode('utf-8', errors='replace')
    finally:
        response.close()
    if status_code != 200:
        raise RuntimeError('Telegram returned HTTP %s' % status_code)
    try:
        result = json.loads(body)
    except Exception:
        result = {}
    if result and not result.get('ok', False):
        raise RuntimeError(str(
            result.get('description') or 'Telegram rejected the request'))


def _telegram_http_error(error):
    try:
        body = error.read().decode('utf-8', errors='replace')
        result = json.loads(body)
        if isinstance(result, dict) and result.get('description'):
            return 'HTTP %s: %s' % (error.code, result.get('description'))
    except Exception:
        pass
    return 'HTTP %s: %s' % (error.code, error.reason)


def _telegram_worker(token, chat_id, message, event_key):
    try:
        request = _telegram_request(token, chat_id, message)
        _perform_telegram_request(request)
        telegram_results.append(
            (True, event_key, 'Message sent with verified SSL'))
        return
    except urllib.error.HTTPError as error:
        telegram_results.append(
            (False, event_key, _telegram_http_error(error)))
        return
    except urllib.error.URLError as error:
        if not _telegram_certificate_error(error):
            telegram_results.append(
                (False, event_key, 'Network error: %s' % error.reason))
            return
        log('[%s] Telegram SSL verification failed; compatibility retry started.' %
            pName)
    except Exception as error:
        if not _telegram_certificate_error(error):
            telegram_results.append(
                (False, event_key, '%s: %s' %
                 (type(error).__name__, error)))
            return
        log('[%s] Telegram SSL verification failed; compatibility retry started.' %
            pName)
    try:
        _perform_telegram_request(request, ssl._create_unverified_context())
        telegram_results.append(
            (True, event_key, 'Message sent using SSL compatibility mode'))
    except urllib.error.HTTPError as error:
        telegram_results.append(
            (False, event_key, _telegram_http_error(error)))
    except Exception as error:
        telegram_results.append(
            (False, event_key, 'SSL compatibility retry failed: %s' % error))


def _send_telegram_notification(event_key, detail='', state_value=None,
                                force=False):
    if event_key not in TELEGRAM_EVENT_KEYS:
        return False
    if not force and not QtBind.isChecked(gui, telegram_checkboxes[event_key]):
        return False
    token = QtBind.text(gui, txt_telegram_token).strip()
    chat_id = QtBind.text(gui, txt_telegram_chat).strip()
    if not _telegram_credentials_are_valid(token, chat_id):
        log('[%s] Telegram notification skipped: invalid token or Chat ID.' % pName)
        return False
    now = time.time()
    signature = '%s|%s|%s' % (event_key, state_value, detail)
    if not force and now - telegram_last_events.get(signature, 0.0) < 5.0:
        return False
    telegram_last_events[signature] = now
    message = _build_telegram_message(event_key, detail, state_value)
    worker = threading.Thread(
        target=_telegram_worker,
        args=(token, chat_id, message, event_key))
    worker.daemon = True
    worker.start()
    return True


def _action_delay_seconds():
    value = _number(txt_action_delay, 0, 'Komut gecikmesi')
    if value is None:
        return 2.0
    return min(value, 60000) / 1000.0


def _schedule_action(action, message, delay_seconds=None):
    global pending_action, pending_action_delay
    pending_action = action
    pending_action_delay = (
        _action_delay_seconds() if delay_seconds is None else float(delay_seconds))
    _set_state(STATE_WAITING_ACTION, '%s (%d ms bekleniyor)' % (
        message, int(pending_action_delay * 1000)))


def _fail(message, allow_recovery=True):
    global cycle_active, cycle_armed, pending_action, pending_transport_death_time
    global recovery_in_progress
    was_recovery = recovery_in_progress or state == STATE_ERROR_RECOVERY
    recovery_enabled = False
    try:
        recovery_enabled = bool(
            allow_recovery and cycle_active and
            QtBind.isChecked(gui, chk_error_recovery) and
            state not in (STATE_DEATH_RECOVERY, STATE_ERROR_RECOVERY))
    except Exception:
        recovery_enabled = False
    pending_action = None
    pending_transport_death_time = 0.0
    try:
        stop_script()
    except Exception:
        pass
    try:
        stop_bot()
    except Exception:
        pass
    _send_telegram_notification('plugin_error', message, state)
    if recovery_enabled:
        cycle_active = True
        cycle_armed = True
        recovery_in_progress = True
        _set_state(STATE_ERROR_RECOVERY,
                   '%s Otomatik hata kurtarma icin sehir dogrulaniyor.' % message)
        _send_telegram_notification(
            'recovery_started', message, STATE_ERROR_RECOVERY)
    else:
        cycle_active = False
        _set_state(STATE_ERROR, message)
        if was_recovery:
            recovery_in_progress = False
            _send_telegram_notification(
                'recovery_failed', message, STATE_ERROR)


def _recover_error_at_training():
    """Kullanici botu manuel baslatip slota donunce gecici hatayi temizler."""
    global cycle_active, cycle_armed, pending_action
    global trade_command_received, trade_settled_received, trade_complete_time
    global pending_transport_death_time, pending_transport_death_region
    global pouch_settle_started, pouch_last_poll
    global pouch_last_count, pouch_stable_reads, death_teleport_received
    global respawn_attempts, last_respawn_request, recovery_in_progress

    cycle_active = False
    cycle_armed = True
    pending_action = None
    trade_command_received = False
    trade_settled_received = False
    trade_complete_time = 0.0
    pending_transport_death_time = 0.0
    _reset_transport_tracking()
    pending_transport_death_region = 0
    pouch_settle_started = 0.0
    pouch_last_poll = 0.0
    pouch_last_count = None
    pouch_stable_reads = 0
    death_teleport_received = False
    respawn_attempts = 0
    last_respawn_request = 0.0
    recovery_in_progress = False
    _set_state(STATE_IDLE,
               'Training area 3/3 dogrulandi; hata sifirlandi ve kontrol yeniden basladi.')


def _iter_items(value):
    if value is None:
        return
    if isinstance(value, (list, tuple)):
        for entry in value:
            for item in _iter_items(entry):
                yield item
        return
    if not isinstance(value, dict):
        return
    if ('name' in value or 'servername' in value or 'model' in value):
        yield value
        return
    if 'items' in value:
        for item in _iter_items(value.get('items')):
            yield item
        return
    for entry in value.values():
        for item in _iter_items(entry):
            yield item


def _quantity(item):
    try:
        value = int(item.get('quantity', 1) or 1)
        return value if value > 0 else 0
    except (TypeError, ValueError):
        return 1


def _is_specialty_box(item):
    name = str(item.get('name') or '').strip().lower()
    servername = str(item.get('servername') or '').strip().lower()
    if 'specialty goods box' in name:
        return True
    return ('specialty' in servername and
            ('goods' in servername or 'box' in servername))


def _read_box_count(show_error=False):
    global last_box_count
    try:
        pouch = get_job_pouch()
    except Exception as ex:
        if show_error:
            _set_message('Job pouch okunamadi: %s' % ex, True)
        return None
    if pouch is None:
        if show_error:
            _set_message('Job pouch verisi henuz hazir degil.', True)
        return None
    total = sum(_quantity(item) for item in _iter_items(pouch)
                if _is_specialty_box(item))
    last_box_count = total
    QtBind.setText(gui, lbl_box_count,
                   _fixed_width_text(
                       '<font color="#FF0000"><b>%d</b></font>' % total, 80))
    return total


def _training_debug_snapshot():
    result = {
        'status': 'Bilinmiyor', 'position_region': '-', 'training_region': '-',
        'distance': '-', 'radius': '-', 'inside': False
    }
    try:
        area = get_training_area()
        position = get_position()
    except Exception as ex:
        result['status'] = 'API hatasi: %s' % ex
        return result
    if not area:
        result['status'] = 'Aktif training area yok'
        return result
    if not position:
        result['status'] = 'Karakter konumu hazir degil'
        return result
    try:
        area_region = int(area.get('region', 0) or 0)
        position_region = int(position.get('region', 0) or 0)
        radius = float(area.get('radius', 50.0) or 50.0)
        dx = float(position.get('x', 0.0)) - float(area.get('x', 0.0))
        dy = float(position.get('y', 0.0)) - float(area.get('y', 0.0))
        distance = (dx * dx + dy * dy) ** 0.5
        inside = distance <= radius
        result.update({
            'status': 'Iceride' if inside else 'Disarida',
            'position_region': position_region,
            'training_region': area_region,
            'distance': '%.1f' % distance,
            'radius': '%.1f' % radius,
            'inside': inside
        })
    except (TypeError, ValueError, KeyError) as ex:
        result['status'] = 'Gecersiz veri: %s' % ex
    return result


def _refresh_status_panel():
    if not status_panel_open:
        return
    training = _training_debug_snapshot()
    target_text = QtBind.text(gui, txt_target) or '-'
    safety_text = QtBind.text(gui, txt_safety) or '-'
    delay_text = QtBind.text(gui, txt_action_delay) or '-'
    job = _selected_job() or {}
    script_name = _selected_script_name() or '-'
    action_name = '-'
    if pending_action:
        action_name = getattr(pending_action, '__name__', str(pending_action))

    tr = current_language == 'tr'
    blockers = []
    if not QtBind.isChecked(gui, chk_enabled):
        blockers.append('Plugin pasif' if tr else 'Plugin disabled')
    if state in (STATE_ERROR, STATE_ERROR_RECOVERY):
        blockers.append('Hata/kurtarma durumu' if tr else 'Error/recovery state')
    if cycle_active:
        blockers.append('Aktif döngü var' if tr else 'Cycle already active')
    skip_training = QtBind.isChecked(gui, chk_skip_training)
    if training_inside_streak < 3 and not skip_training:
        blockers.append('Training 3/3 değil' if tr else 'Training is not 3/3')
    if not cycle_armed:
        blockers.append('Cycle armed kapalı' if tr else 'Cycle is not armed')
    try:
        if last_box_count is None or int(last_box_count) < int(target_text):
            blockers.append('Kutu hedefin altında' if tr else 'Boxes below target')
    except Exception:
        blockers.append('Kutu/hedef geçersiz' if tr else 'Invalid box/target value')

    labels = ({
        'title': '=== FSroRAutoTrade CANLI DURUM ===', 'action': 'Bekleyen aksiyon',
        'boxes': 'Kutu / hedef', 'safety': 'Güvenlik sınırı', 'delay': 'Komut gecikmesi',
        'distance': 'Mesafe / radius', 'job': 'Seçili job itemi', 'script': 'Seçili script',
        'settled': 'Trade settled alındı', 'complete': 'Trade complete alındı',
        'transport_event': 'Transport event bekliyor', 'transport_load': 'Transport son yükü',
        'load_seen': 'Transport yük görüldü', 'delivered': 'Transport teslim edildi',
        'blockers': 'Otomatik tetik engeli', 'updated': 'Son güncelleme',
        'none': 'YOK - tetiklemeye hazır'
    } if tr else {
        'title': '=== FSroRAutoTrade LIVE STATUS ===', 'action': 'Pending action',
        'boxes': 'Boxes / target', 'safety': 'Safety limit', 'delay': 'Action delay',
        'distance': 'Distance / radius', 'job': 'Selected job item', 'script': 'Selected script',
        'settled': 'Trade settled received', 'complete': 'Trade complete received',
        'transport_event': 'Transport event pending', 'transport_load': 'Last transport load',
        'load_seen': 'Transport load seen', 'delivered': 'Transport delivered',
        'blockers': 'Automatic trigger blockers', 'updated': 'Last update',
        'none': 'NONE - ready to trigger'
    })
    rows = [
        labels['title'],
        'Plugin enabled       : %s' % QtBind.isChecked(gui, chk_enabled),
        'State                : %s' % state,
        'Cycle active         : %s' % cycle_active,
        'Cycle armed          : %s' % cycle_armed,
        'Skip training check  : %s' % skip_training,
        '%-21s: %s' % (labels['action'], action_name),
        '%-21s: %s / %s' % (labels['boxes'],
            '-' if last_box_count is None else last_box_count, target_text),
        '%-21s: <%s' % (labels['safety'], safety_text),
        '%-21s: %s ms' % (labels['delay'], delay_text),
        'Training status      : %s' % training['status'],
        'Training streak      : %d/3' % training_inside_streak,
        'Position region      : %s' % training['position_region'],
        'Training region      : %s' % training['training_region'],
        '%-21s: %s / %s' % (labels['distance'], training['distance'], training['radius']),
        '%-21s: %s' % (labels['job'],
            job.get('name') or job.get('servername') or '-'),
        '%-21s: %s' % (labels['script'], script_name),
        'Sync enabled         : %s' % QtBind.isChecked(gui, chk_sync_enabled),
        'CHECK interval       : %s sec' % (
            QtBind.text(gui, txt_sync_check_interval) or '-'),
        'Error auto-recovery  : %s' % QtBind.isChecked(gui, chk_error_recovery),
        'Sync coordinator     : %s' % _coordinator_name(),
        'Sync phase / run     : %s / %s' % (sync_phase, sync_run_id or '-'),
        'READY / expected     : %d / %d' % (
            len(sync_ready_members), len(sync_expected_members)),
        'ACK / expected       : %d / %d' % (
            len(sync_ack_members), len(sync_expected_members)),
        'Farm / trade profile : %s / %s' % (
            _selected_phbot_profile(cmb_farm_profile),
            _selected_phbot_profile(cmb_trade_profile)),
        '%-21s: %s' % (labels['settled'], trade_settled_received),
        '%-21s: %s' % (labels['complete'], trade_command_received),
        '%-21s: %s' % (labels['transport_event'], pending_transport_death_time > 0),
        '%-21s: %s' % (labels['transport_load'],
            '-' if last_transport_box_count is None else last_transport_box_count),
        '%-21s: %s' % (labels['load_seen'], transport_load_seen),
        '%-21s: %s' % (labels['delivered'], transport_unloaded_after_load),
        '%-21s: %s' % (labels['blockers'], ', '.join(blockers) if blockers else labels['none']),
        '%-21s: %s' % (labels['updated'], time.strftime('%H:%M:%S'))
    ]
    QtBind.clear(gui, lst_status_panel)
    for row in rows:
        QtBind.append(gui, lst_status_panel, row)


def _update_training_status():
    """Karakterin aktif training radius'u icinde oldugunu dogrular."""
    global training_inside_streak
    try:
        area = get_training_area()
        position = get_position()
    except Exception as ex:
        training_inside_streak = 0
        _set_training_text('Konum okunamadi: %s' % ex)
        return False

    if not area:
        training_inside_streak = 0
        _set_training_text('Aktif training area yok.')
        return False
    if not position:
        training_inside_streak = 0
        _set_training_text('Karakter konumu hazir degil.')
        return False

    try:
        radius = float(area.get('radius', 50.0) or 50.0)
        dx = float(position.get('x', 0.0)) - float(area.get('x', 0.0))
        dy = float(position.get('y', 0.0)) - float(area.get('y', 0.0))
        distance_squared = dx * dx + dy * dy
        inside = distance_squared <= radius * radius
        distance = distance_squared ** 0.5
    except (TypeError, ValueError, KeyError) as ex:
        training_inside_streak = 0
        _set_training_text('Training verisi gecersiz: %s' % ex)
        return False

    if inside:
        training_inside_streak = min(3, training_inside_streak + 1)
        _set_training_text('Iceride %.1fm/%.1fm (%d/3)' % (
            distance, radius, training_inside_streak))
        return training_inside_streak >= 3

    training_inside_streak = 0
    _set_training_text('Disarida %.1fm/%.1fm' % (distance, radius))
    return False


def _is_in_town():
    """Resmi city API'si olmadigi icin yakin sehir NPC'leriyle dogrular."""
    try:
        position = get_position()
        npcs = get_npcs()
    except Exception:
        return False
    if not position or not npcs:
        return False

    keywords = (
        'STORE', 'WAREHOUSE', 'BLACKSMITH', 'POTION', 'GROCERY',
        'STABLE', 'SMITH', 'ARMOR', 'WEAPON', 'ACCESSORY'
    )
    nearby_count = 0
    for npc in npcs.values():
        try:
            npc_region = int(npc.get('region', 0) or 0)
            position_region = int(position.get('region', 0) or 0)
            if npc_region and position_region and npc_region != position_region:
                continue
            dx = float(position.get('x', 0.0)) - float(npc.get('x', 0.0))
            dy = float(position.get('y', 0.0)) - float(npc.get('y', 0.0))
            if dx * dx + dy * dy > 120.0 * 120.0:
                continue
            nearby_count += 1
            text = ('%s %s' % (
                npc.get('name', ''), npc.get('servername', ''))).upper()
            if any(keyword in text for keyword in keywords):
                return True
        except (TypeError, ValueError):
            continue
    # Return noktalarinda genellikle birden fazla sabit NPC gorunur.
    return nearby_count >= 2


def _transport_is_alive():
    try:
        pets = get_pets()
        if not isinstance(pets, dict):
            return False
        for pet in pets.values():
            if not isinstance(pet, dict):
                continue
            if pet.get('type') not in ('transport', 'horse'):
                continue
            try:
                if float(pet.get('hp', 1) or 0) > 0:
                    return True
            except (TypeError, ValueError):
                return True
    except Exception as ex:
        log('[%s] Transport kontrol edilemedi: %s' % (pName, ex))
    return False


def _reset_transport_tracking():
    global tracked_transport_id, transport_load_seen
    global transport_unloaded_after_load, last_transport_box_count
    global last_transport_snapshot_time
    tracked_transport_id = 0
    transport_load_seen = False
    transport_unloaded_after_load = False
    last_transport_box_count = None
    last_transport_snapshot_time = 0.0


def _poll_transport_load(now):
    """Ayni transport petindeki yuklu kutularin teslimatta bosaldigini izler."""
    global tracked_transport_id, transport_load_seen
    global transport_unloaded_after_load, last_transport_box_count
    global last_transport_snapshot_time
    try:
        pets = get_pets()
    except Exception:
        return
    if not isinstance(pets, dict):
        return

    selected_id = 0
    selected_pet = None
    for pet_id, pet in pets.items():
        if not isinstance(pet, dict):
            continue
        if pet.get('type') == 'transport':
            selected_id, selected_pet = pet_id, pet
            break
        if selected_pet is None and pet.get('type') == 'horse':
            selected_id, selected_pet = pet_id, pet
    if selected_pet is None:
        return

    count = sum(_quantity(item) for item in _iter_items(selected_pet.get('items'))
                if _is_specialty_box(item))
    try:
        selected_id = int(selected_id)
    except (TypeError, ValueError):
        selected_id = str(selected_id)

    # Teleport sonrasi yeni entity ID gelirse onceki petin sifirlanmasi teslimat
    # sayilmaz; yeni pet icin temiz bir snapshot serisi baslatilir.
    if selected_id != tracked_transport_id:
        tracked_transport_id = selected_id
        last_transport_box_count = count
        last_transport_snapshot_time = now
        if count > 0:
            transport_load_seen = True
            transport_unloaded_after_load = False
        return

    previous = last_transport_box_count
    if count > 0:
        transport_load_seen = True
        transport_unloaded_after_load = False
    elif transport_load_seen and previous is not None and previous > 0:
        transport_unloaded_after_load = True
        log('[%s] Transport yuku teslimat sonrasi bosaldi (%d -> 0).' %
            (pName, previous))
    last_transport_box_count = count
    last_transport_snapshot_time = now


def _confirm_pending_transport_death(now):
    global pending_transport_death_time, pending_transport_death_region
    if pending_transport_death_time <= 0:
        return
    if now - pending_transport_death_time < TRANSPORT_DEATH_CONFIRM_SECONDS:
        return

    event_time = pending_transport_death_time
    event_region = pending_transport_death_region
    pending_transport_death_time = 0.0
    pending_transport_death_region = 0
    if not cycle_active:
        return

    if (last_teleport_time and
            abs(last_teleport_time - event_time) <= TRANSPORT_TELEPORT_GRACE_SECONDS):
        _set_message('Transport event teleport kaynakli; yok sayildi.', True)
        return

    try:
        position = get_position()
        current_region = int(position.get('region', 0) or 0) if position else 0
    except Exception:
        current_region = 0
    if event_region and current_region and event_region != current_region:
        _set_message('Transport event region gecisi kaynakli; yok sayildi.', True)
        return

    if _transport_is_alive():
        _set_message('Transport halen canli; olum eventi yok sayildi.', True)
        return

    if trade_settled_received:
        _set_message('Trade teslimati isaretlendi; pet termination eventi yok sayildi.', True)
        return

    snapshot_fresh = (last_transport_snapshot_time > 0 and
                      now - last_transport_snapshot_time <= TRANSPORT_SNAPSHOT_MAX_AGE)
    if (snapshot_fresh and transport_load_seen and
            transport_unloaded_after_load and last_transport_box_count == 0):
        _set_message('Yuk teslim edilip transport kapatildi; event yok sayildi.', True)
        return

    if snapshot_fresh and last_transport_box_count is not None and last_transport_box_count > 0:
        _send_telegram_notification(
            'transport_died',
            'Son gorulen yuk: %d kutu.' % last_transport_box_count,
            state)
        _fail('Transport olumu dogrulandi; son gorulen yuk %d kutu.' %
              last_transport_box_count, False)
        return

    # Pet yuk snapshot'i yoksa despawn ile gercek olumu guvenilir bicimde
    # ayiramayiz. Yanlis pozitif ile tamamlanan kervani kesmek yerine script
    # watchdog'una birak.
    _set_message('Transport eventi yuk snapshoti olmadigi icin yok sayildi.', True)


def _number(widget, minimum, label):
    try:
        value = int(QtBind.text(gui, widget).strip())
    except Exception:
        _set_message('%s tam sayi olmali.' % label, True)
        return None
    if value < minimum:
        _set_message('%s en az %d olmali.' % (label, minimum), True)
        return None
    return value


def _sync_check_interval():
    try:
        return max(2.0, float(QtBind.text(gui, txt_sync_check_interval)))
    except Exception:
        return DEFAULT_SYNC_CHECK_INTERVAL


def _character_name():
    try:
        data = get_character_data()
        if data and data.get('name'):
            return str(data.get('name'))
    except Exception:
        pass
    return 'default'


def _old_settings(server, name):
    # version 1.0: one file for all characters, without the server
    try:
        with open(_settings_path(), 'r') as handle:
            data = json.load(handle)['profiles'][name]
            return data if isinstance(data, dict) else None
    except Exception:
        return None


def _saved_number(widget, minimum, key, default):
    # a number that is empty, half typed or too low keeps the saved one
    try:
        value = int(QtBind.text(gui, widget).strip())
        if value >= minimum:
            return value
    except ValueError:
        pass
    return (autosave.saved or {}).get(key, default)


def _saved_profile(widget, key):
    chosen = _selected_phbot_profile(widget)
    return (autosave.saved or {}).get(key) if chosen is None else chosen


def _selected_job():
    try:
        selected_label = QtBind.text(gui, cmb_job_item)
        for item in job_candidates:
            if item.get('label') == selected_label:
                return item
    except Exception:
        pass
    return None


def _selected_script_name():
    try:
        selected = QtBind.text(gui, cmb_script)
        if selected in script_candidates:
            return selected
    except Exception:
        pass
    return ''


def _read_script_text(path):
    """Walk scriptini Windows varsayilan codec'inden bagimsiz olarak okur."""
    with open(path, 'rb') as handle:
        raw = handle.read()

    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        return raw.decode('utf-16')

    encodings = ('utf-8-sig', 'cp1254', 'cp1256', 'cp1251', 'latin-1')

    last_error = None
    for encoding in encodings:
        try:
            return raw.decode(encoding)
        except (LookupError, UnicodeDecodeError) as ex:
            last_error = ex
    raise UnicodeDecodeError(
        'unknown', raw, 0, len(raw),
        'Desteklenen script kodlamalariyla okunamadi: %s' % last_error)


def _selected_phbot_profile(widget):
    selected = str(QtBind.text(gui, widget) or '').strip()
    for candidate in profile_candidates:
        if candidate['label'] == selected:
            return candidate['name']
    return None


def _fill_profile_combobox(widget, wanted):
    values = list(profile_candidates)
    values.sort(key=lambda item: (
        0 if item['name'] == wanted else 1,
        item['label'].lower()))
    _fill_combobox(widget, values)
    if values and values[0]['name'] == wanted:
        QtBind.setIndex(gui, widget, 0)


def _refresh_profiles(wanted_farm=None, wanted_trade=None):
    global profile_candidates
    try:
        character = get_character_data() or {}
        server = str(character.get('server') or '').strip()
        name = str(character.get('name') or '').strip()
        root = get_config_dir()
    except Exception:
        server, name, root = '', '', None
    if not server or not name or not root:
        profile_candidates = []
        _fill_combobox(cmb_farm_profile, [])
        _fill_combobox(cmb_trade_profile, [])
        return False

    prefix = '%s_%s' % (server, name)
    found = {'': 'Default'}
    try:
        for file_name in os.listdir(root):
            if file_name == prefix + '.json':
                found[''] = 'Default'
                continue
            marker = prefix + '.'
            if not file_name.startswith(marker) or not file_name.endswith('.json'):
                continue
            profile = file_name[len(marker):-5]
            if profile:
                found[profile] = profile
    except Exception as ex:
        _set_message('phBot profilleri okunamadi: %s' % ex, True)
        return False

    profile_candidates = [
        {'name': profile, 'label': label}
        for profile, label in found.items()
    ]
    if wanted_farm is None:
        wanted_farm = get_profile()
    if wanted_trade is None:
        wanted_trade = ''
    _fill_profile_combobox(cmb_farm_profile, wanted_farm)
    _fill_profile_combobox(cmb_trade_profile, wanted_trade)
    return True


def _required_member_names():
    raw = str(QtBind.text(gui, txt_sync_members) or '')
    return set(value.strip().lower() for value in raw.replace(';', ',').split(',')
               if value.strip())


def _profile_values():
    # S69: a job item or a script that is not there at the moment stays saved
    saved = autosave.saved or {}
    job = _selected_job() or {
        'model': saved.get('job_model', 0), 'servername': saved.get('job_servername', '')}
    return {
        'enabled': bool(QtBind.isChecked(gui, chk_enabled)),
        'target': _saved_number(txt_target, 1, 'target', 80),
        'safety': _saved_number(txt_safety, 1, 'safety', 5),
        'action_delay_ms': _saved_number(txt_action_delay, 0, 'action_delay_ms', 2000),
        'sync_check_interval': _saved_number(
            txt_sync_check_interval, 2, 'sync_check_interval', 10),
        'grind_with_job': bool(QtBind.isChecked(gui, chk_grind_with_job)),
        'job_model': int(job.get('model', 0) or 0),
        'job_servername': str(job.get('servername') or ''),
        'script': _selected_script_name() or str(saved.get('script') or ''),
        'sync_enabled': bool(QtBind.isChecked(gui, chk_sync_enabled)),
        'sync_coordinator': bool(QtBind.isChecked(gui, chk_sync_coordinator)),
        'error_recovery': bool(QtBind.isChecked(gui, chk_error_recovery)),
        'skip_training_check': bool(QtBind.isChecked(gui, chk_skip_training)),
        'coordinator_name': str(QtBind.text(gui, txt_sync_coordinator) or '').strip(),
        'required_members': str(QtBind.text(gui, txt_sync_members) or '').strip(),
        'farm_profile': _saved_profile(cmb_farm_profile, 'farm_profile'),
        'trade_profile': _saved_profile(cmb_trade_profile, 'trade_profile'),
        'language': current_language,
        'telegram_bot_token': QtBind.text(gui, txt_telegram_token).strip(),
        'telegram_chat_id': QtBind.text(gui, txt_telegram_chat).strip(),
        'telegram_notifications': dict(
            (telegram_key, bool(QtBind.isChecked(
                gui, telegram_checkboxes[telegram_key])))
            for telegram_key in TELEGRAM_EVENT_KEYS)
    }


def _fill_combobox(widget, values):
    QtBind.clear(gui, widget)
    for value in values:
        QtBind.append(gui, widget, value.get('label', '') if isinstance(value, dict) else value)


def _inventory_items():
    try:
        inventory = get_inventory()
    except Exception:
        return []
    if not inventory:
        return []
    result = []
    for slot, item in enumerate(inventory.get('items') or []):
        if item:
            copy = dict(item)
            copy['slot'] = slot
            result.append(copy)
    return result


def _is_job_item(item):
    text = ('%s %s' % (item.get('name', ''), item.get('servername', ''))).upper()
    if 'OUTFIT' in text:
        return True
    try:
        data = get_item(int(item.get('model', 0)))
        return bool(data and int(data.get('tid2', -1)) == 7)
    except Exception:
        return False


def _refresh_jobs(wanted_servername='', wanted_model=0):
    global job_candidates
    candidates = []
    seen = set()
    for item in _inventory_items():
        if not _is_job_item(item):
            continue
        identity = (int(item.get('model', 0) or 0), str(item.get('servername') or ''))
        if identity in seen:
            continue
        seen.add(identity)
        entry = dict(item)
        entry['label'] = '%s [%s]' % (
            item.get('name') or item.get('servername') or 'Job item', item.get('model', '?'))
        candidates.append(entry)
    wanted = wanted_servername
    if not wanted and wanted_model:
        for item in candidates:
            if int(item.get('model', 0) or 0) == int(wanted_model):
                wanted = item.get('servername', '')
                break
    # QtBind combobox icin secim ayarlama API'si yoktur. Kayitli secimi
    # listenin basina tasimak reload sonrasi ayni itemi secili tutar.
    if wanted:
        candidates.sort(key=lambda item: 0 if str(item.get('servername') or '') == str(wanted) else 1)
    job_candidates = candidates
    _fill_combobox(cmb_job_item, job_candidates)
    if wanted and candidates and str(candidates[0].get('servername') or '') == str(wanted):
        QtBind.setIndex(gui, cmb_job_item, 0)
    return bool(job_candidates)


def _refresh_scripts(wanted=''):
    global script_candidates
    _ensure_directories()
    try:
        names = [name for name in os.listdir(_scripts_directory())
                 if os.path.isfile(os.path.join(_scripts_directory(), name)) and
                 not name.startswith('.')]
        names.sort(key=lambda value: value.lower())
    except Exception:
        names = []
    selected_name = ''
    if wanted:
        for name in names:
            if name.lower() == str(wanted).lower():
                selected_name = name
                break
    if selected_name:
        names.remove(selected_name)
        names.insert(0, selected_name)
    script_candidates = names
    _fill_combobox(cmb_script, script_candidates)
    if selected_name:
        QtBind.setText(gui, cmb_script, selected_name)
    return bool(script_candidates)


def _load_profile(data):
    global profile_name, settings_loading, current_language
    settings_loading = True
    profile_name = _character_name()
    current_language = 'en'
    QtBind.setText(gui, txt_target, str(data.get('target', 80)))
    QtBind.setText(gui, txt_safety, str(data.get('safety', 5)))
    QtBind.setText(gui, txt_action_delay, str(data.get('action_delay_ms', 2000)))
    QtBind.setText(gui, txt_sync_check_interval,
                   str(data.get('sync_check_interval', 10)))
    QtBind.setChecked(gui, chk_grind_with_job, bool(data.get('grind_with_job', False)))
    _refresh_jobs(data.get('job_servername', ''), data.get('job_model', 0))
    _refresh_scripts(data.get('script', ''))
    _refresh_profiles(data.get('farm_profile', ''), data.get('trade_profile', ''))
    QtBind.setChecked(gui, chk_sync_enabled, bool(data.get('sync_enabled', False)))
    QtBind.setChecked(gui, chk_sync_coordinator,
                      bool(data.get('sync_coordinator', False)))
    QtBind.setChecked(gui, chk_error_recovery,
                      bool(data.get('error_recovery', False)))
    QtBind.setChecked(gui, chk_skip_training,
                      bool(data.get('skip_training_check', False)))
    QtBind.setText(gui, txt_sync_coordinator,
                   str(data.get('coordinator_name', '')))
    QtBind.setText(gui, txt_sync_members,
                   str(data.get('required_members', '')))
    QtBind.setText(gui, txt_telegram_token,
                   str(data.get('telegram_bot_token', '')))
    QtBind.setText(gui, txt_telegram_chat,
                   str(data.get('telegram_chat_id', '')))
    telegram_enabled = data.get('telegram_notifications', {})
    if not isinstance(telegram_enabled, dict):
        telegram_enabled = {}
    for telegram_key in TELEGRAM_EVENT_KEYS:
        QtBind.setChecked(
            gui, telegram_checkboxes[telegram_key],
            bool(telegram_enabled.get(telegram_key, False)))
    QtBind.setChecked(gui, chk_enabled, bool(data.get('enabled', False)))
    _apply_language()
    settings_loading = False
    _set_message('Profil yuklendi: %s' % profile_name, True)


def _job_identity():
    selected = _selected_job()
    if not selected:
        return None
    return (int(selected.get('model', 0) or 0), str(selected.get('servername') or ''))


def _same_job(item, identity):
    if not item or not identity:
        return False
    model, servername = identity
    if model and int(item.get('model', 0) or 0) == model:
        return True
    return bool(servername and str(item.get('servername') or '') == servername)


def _find_job(identity):
    for item in _inventory_items():
        if _same_job(item, identity):
            return item
    return None


def _empty_inventory_slot():
    try:
        items = get_inventory()['items']
        for slot, item in enumerate(items):
            if slot >= 13 and not item:
                return slot
    except Exception:
        pass
    return -1


def _move_item(source, destination):
    packet = struct.pack('<BBBH', 0, int(source), int(destination), 0)
    inject_joymax(0x7034, packet, False)


def _own_name():
    return _character_name()


def _coordinator_name():
    if QtBind.isChecked(gui, chk_sync_coordinator):
        return _own_name()
    return str(QtBind.text(gui, txt_sync_coordinator) or '').strip()


def _party_names():
    names = set()
    try:
        for member in (get_party() or {}).values():
            name = str(member.get('name') or '').strip().lower()
            if name:
                names.add(name)
    except Exception:
        pass
    return names


def _send_sync(command, argument=''):
    if not sync_run_id:
        return False
    message = '%s|%s|%s|%s' % (
        SYNC_PROTOCOL, sync_run_id, command, _own_name())
    if argument:
        message += '|' + str(argument)
    try:
        result = phBotChat.Party(message)
    except Exception as ex:
        log('[%s] Party sync mesaji hatasi: %s' % (pName, ex))
        return False
    if not result:
        log('[%s] Party sync mesaji gonderilemedi: %s' % (pName, message))
    return bool(result)


def _apply_phbot_profile(profile, label):
    if profile is None:
        _set_message('%s profili secilmedi.' % label, True)
        return False
    try:
        set_profile(profile)
        active = get_profile()
    except Exception as ex:
        _set_message('%s profili yuklenemedi: %s' % (label, ex), True)
        return False
    if active == profile:
        return True
    _set_message('%s profili dogrulanamadi: %s' % (
        label, 'Default' if profile == '' else profile), True)
    return False


def _validate_sync_setup():
    coordinator = _coordinator_name()
    farm = _selected_phbot_profile(cmb_farm_profile)
    trade = _selected_phbot_profile(cmb_trade_profile)
    if not coordinator:
        return False, 'Coordinator name is empty'
    if farm is None or trade is None:
        return False, 'Farm or trade profile is not selected'
    if farm == trade:
        return False, 'Farm and trade profiles must be different'
    members = _required_member_names()
    if not members:
        return False, 'Required members list is empty'
    if coordinator.lower() not in members:
        return False, 'Required members must include coordinator'
    return True, ''


def _local_sync_readiness():
    if not QtBind.isChecked(gui, chk_enabled):
        return False, 'PLUGIN_DISABLED', 0
    if cycle_active or state != STATE_IDLE:
        return False, 'BUSY_%s' % state, 0
    if not cycle_armed:
        return False, 'CYCLE_NOT_ARMED', 0
    if (not QtBind.isChecked(gui, chk_skip_training) and
            training_inside_streak < 3):
        return False, 'TRAINING_%d_3' % training_inside_streak, 0
    local_target = _number(txt_target, 1, 'Kervan hedefi')
    if local_target is None:
        return False, 'TARGET_INVALID', 0
    count = _read_box_count(False)
    if count is None:
        return False, 'POUCH_UNAVAILABLE', 0
    if count < local_target:
        return False, 'BOX_%d_%d' % (count, local_target), count
    if not _selected_job() or not _find_job(_job_identity()):
        return False, 'JOB_ITEM_MISSING', count
    script_name = _selected_script_name()
    script_path = os.path.join(_scripts_directory(), script_name)
    if not script_name or not os.path.isfile(script_path):
        return False, 'SCRIPT_MISSING', count
    try:
        script_text = _read_script_text(script_path)
    except Exception:
        return False, 'SCRIPT_UNREADABLE', count
    if ('FSroRAutoTrade_settled' not in script_text or
            'FSroRAutoTrade_complete' not in script_text):
        return False, 'SCRIPT_COMMANDS_MISSING', count
    valid, reason = _validate_sync_setup()
    if not valid:
        return False, 'SETUP_%s' % reason.replace(' ', '_').upper(), count
    return True, 'READY', count


def _sync_all_recent(now):
    for member in sync_expected_members:
        if now - sync_ready_members.get(member, 0.0) > SYNC_RESPONSE_TIMEOUT:
            return False
    return True


def _sync_reset(message='Sync idle.'):
    global sync_run_id, sync_phase, sync_expected_members
    global sync_last_check, sync_phase_since
    previous_phase = sync_phase
    sync_run_id = ''
    sync_phase = 'IDLE'
    sync_expected_members = set()
    sync_ready_members.clear()
    sync_ack_members.clear()
    sync_member_aliases.clear()
    sync_wait_details.clear()
    sync_last_check = 0.0
    sync_phase_since = 0.0
    _set_sync_text(message)
    if previous_phase != 'IDLE' and not message.startswith('Trade completed'):
        _send_telegram_notification('sync_cancelled', message, state)


def _sync_begin_coordinator(now):
    global sync_run_id, sync_phase, sync_expected_members
    global sync_last_check, sync_phase_since
    valid, reason = _validate_sync_setup()
    if not valid:
        _set_sync_text(reason, '#e74c3c')
        return
    required = _required_member_names()
    own = _own_name().lower()
    sync_run_id = '%s-%d' % (own, int(now * 1000))
    sync_expected_members = required.difference(set([own]))
    sync_ready_members.clear()
    sync_ack_members.clear()
    sync_member_aliases.clear()
    sync_wait_details.clear()
    sync_phase = 'WAIT_READY'
    sync_phase_since = now
    sync_last_check = now
    _send_sync('CHECK')
    _set_sync_text('Waiting READY: 0/%d' % len(sync_expected_members), '#c98a1a')


def _sync_start_local():
    global sync_phase, cycle_active
    if cycle_active or sync_phase == 'STARTED':
        return
    ready, reason, count = _local_sync_readiness()
    if not ready:
        _set_sync_text('START rejected locally: %s' % reason, '#e74c3c')
        _send_sync('FAILED', '%s:%s' % (_own_name(), reason))
        return
    trade_profile = _selected_phbot_profile(cmb_trade_profile)
    try:
        requested = set_profile(trade_profile)
    except Exception as ex:
        log('[%s] Trade profile request error: %s' % (pName, ex))
        requested = False
    if requested is False:
        _send_sync('FAILED', '%s:TRADE_PROFILE' % _own_name())
        _set_sync_text('Trade profile could not be activated', '#e74c3c')
        return
    cycle_active = True
    _schedule_action(
        _verify_trade_profile,
        'Trade profili istendi; etkin profil dogrulanacak.',
        PROFILE_VERIFY_DELAY)


def _verify_trade_profile():
    global sync_phase, trade_profile_active, cycle_active
    trade_profile = _selected_phbot_profile(cmb_trade_profile)
    try:
        active = get_profile()
    except Exception as ex:
        log('[%s] Trade profile verification error: %s' % (pName, ex))
        active = None
    if active != trade_profile:
        cycle_active = False
        _send_sync('FAILED', '%s:TRADE_PROFILE' % _own_name())
        _set_sync_text('Trade profile could not be verified after 5 seconds', '#e74c3c')
        _set_state(STATE_ERROR, 'Trade profili 5 saniye sonra dogrulanamadi.')
        return
    trade_profile_active = True
    sync_phase = 'STARTED'
    _set_sync_text('START received; trade profile active', '#1f9d63')
    _send_telegram_notification(
        'sync_started', 'START received; trade profile active.', state)
    cycle_active = False
    if not _begin_cycle(False):
        trade_profile_active = False
        _apply_phbot_profile(_selected_phbot_profile(cmb_farm_profile), 'Farm')
        _send_sync('FAILED', '%s:BEGIN_CYCLE' % _own_name())


def _poll_sync(now, target, training_ready):
    global sync_phase, sync_last_check, sync_phase_since
    if not QtBind.isChecked(gui, chk_sync_enabled) or cycle_active:
        return
    if not QtBind.isChecked(gui, chk_sync_coordinator):
        if sync_phase == 'WAIT_START' and now - sync_phase_since > SYNC_RESPONSE_TIMEOUT * 2:
            _sync_reset('Coordinator timeout; waiting for a new CHECK.')
        return
    if sync_phase == 'IDLE':
        if training_ready and cycle_armed and last_box_count is not None and last_box_count >= target:
            _sync_begin_coordinator(now)
        return
    if sync_phase == 'WAIT_READY':
        if now - sync_last_check >= _sync_check_interval():
            sync_last_check = now
            _send_sync('CHECK')
        if _sync_all_recent(now):
            own_ready, own_reason, own_count = _local_sync_readiness()
            if not own_ready:
                _set_sync_text('Coordinator no longer ready: %s' % own_reason, '#c98a1a')
                return
            sync_phase = 'WAIT_ACK'
            sync_phase_since = now
            sync_ack_members.clear()
            _send_sync('PREPARE')
            _set_sync_text('All READY; waiting final ACK', '#c98a1a')
    elif sync_phase == 'WAIT_ACK':
        if sync_expected_members.issubset(sync_ack_members):
            own_ready, own_reason, own_count = _local_sync_readiness()
            party_names = _party_names()
            party_missing = set(
                member for member in sync_expected_members
                if sync_member_aliases.get(member, '') not in party_names)
            if not own_ready or party_missing:
                reason = own_reason if not own_ready else (
                    'PARTY_MISSING_%s' % ','.join(sorted(party_missing)))
                _send_sync('ABORT', reason)
                _sync_reset('Sync aborted before START: %s' % reason)
                return
            _send_sync('START')
            _sync_start_local()
        elif now - sync_phase_since > SYNC_PREPARE_TIMEOUT:
            _send_sync('ABORT', 'ACK_TIMEOUT')
            _sync_reset('Sync aborted: ACK timeout')


def _begin_cycle(manual=False):
    global cycle_active, cycle_armed
    global trade_command_received, trade_settled_received
    global trade_complete_time, pending_transport_death_time
    global recovery_in_progress
    if cycle_active:
        _set_message('Zaten aktif bir kervan islemi var.', True)
        return False
    if not QtBind.isChecked(gui, chk_enabled):
        _set_message('Kervan baslatmak icin once Plugin aktif secenegini acin.', True)
        return False
    if (not manual and not QtBind.isChecked(gui, chk_skip_training) and
            training_inside_streak < 3):
        _set_message('Otomatik kervan icin karakter training area icinde olmali.', True)
        return False
    target = _number(txt_target, 1, 'Kervan hedefi')
    safety = _number(txt_safety, 1, 'Guvenlik siniri')
    if target is None or safety is None:
        return False
    if not _selected_job():
        _set_message('Once kullanilacak job itemini secin.', True)
        return False
    script_name = _selected_script_name()
    if not script_name:
        _set_message('Once kervan scriptini secin.', True)
        return False
    script_path = os.path.join(_scripts_directory(), script_name)
    if not os.path.isfile(script_path):
        _set_message('Secilen kervan scripti bulunamadi.', True)
        return False
    count = _read_box_count(True)
    if count is None:
        return False
    if not manual and count < target:
        return False
    cycle_active = True
    cycle_armed = False
    trade_command_received = False
    trade_settled_received = False
    trade_complete_time = 0.0
    recovery_in_progress = False
    pending_transport_death_time = 0.0
    try:
        stop_script()
    except Exception:
        pass
    try:
        stop_bot()
    except Exception:
        pass
    _schedule_action(_use_initial_return_scroll,
                     'Bot ve walking durduruldu; return scroll hazirlaniyor.')
    return True


def _use_initial_return_scroll():
    _set_state(STATE_RETURNING, 'Return scroll kullaniliyor.')
    try:
        if not use_return_scroll():
            _fail('Return scroll kullanilamadi veya bulunamadi.')
            return False
    except Exception as ex:
        _fail('Return scroll hatasi: %s' % ex)
        return False
    return True


def _begin_party_leave_or_equip():
    try:
        party = get_party()
    except Exception as ex:
        _fail('Party bilgisi okunamadi: %s' % ex)
        return
    if party:
        inject_joymax(0x7061, b'', False)
        _set_state(STATE_LEAVING_PARTY, 'Sehre varildi; partyden cikiliyor.')
    else:
        _begin_equip()


def _begin_equip():
    identity = _job_identity()
    item = _find_job(identity)
    if not item:
        _fail('Secilen job itemi envanterde bulunamadi.')
        return
    if int(item.get('slot', -1)) == 8:
        _schedule_action(_start_trade_script,
                         'Job itemi zaten giyili; kervan scripti hazirlaniyor.')
        return
    _move_item(item.get('slot'), 8)
    _set_state(STATE_EQUIPPING, 'Job itemi giyiliyor: %s' % item.get('name', '?'))


def _start_trade_script():
    global trade_command_received, trade_settled_received, trade_complete_time
    name = _selected_script_name()
    path = os.path.join(_scripts_directory(), name)
    try:
        script_text = _read_script_text(path)
    except Exception as ex:
        _fail('Kervan scripti okunamadi: %s' % ex)
        return
    if not script_text.strip():
        _fail('Kervan scripti bos.')
        return
    if 'FSroRAutoTrade_complete' not in script_text:
        _fail('Script sonunda FSroRAutoTrade_complete komutu bulunmuyor.')
        return
    if 'FSroRAutoTrade_settled' not in script_text:
        _fail('Trade komutundan sonra FSroRAutoTrade_settled komutu bulunmuyor.')
        return
    trade_command_received = False
    trade_settled_received = False
    trade_complete_time = 0.0
    try:
        result = start_script(script_text)
    except Exception as ex:
        _fail('Kervan scripti baslatilamadi: %s' % ex)
        return
    if result is False:
        _fail('phBot kervan scriptini baslatmayi reddetti.')
        return
    _set_state(STATE_RUNNING_TRADE, 'Kervan scripti calisiyor: %s' % name)
    _send_telegram_notification(
        'trade_started', 'Kervan scripti: %s' % name, STATE_RUNNING_TRADE)


def _try_finish_trade():
    if state != STATE_RUNNING_TRADE:
        return
    if not trade_command_received:
        return
    if not _is_in_town():
        _set_message('Tamamlama komutu alindi; karakterin sehirde oldugu dogrulaniyor.')
        if trade_complete_time and time.time() - trade_complete_time > CITY_CONFIRM_TIMEOUT:
            _fail('Karakterin sehirde oldugu %d saniyede dogrulanamadi.' % CITY_CONFIRM_TIMEOUT)
        return
    _begin_pouch_settle()


def _begin_pouch_settle():
    global pouch_settle_started, pouch_last_poll
    global pouch_last_count, pouch_stable_reads
    pouch_settle_started = time.time()
    pouch_last_poll = 0.0
    pouch_last_count = None
    pouch_stable_reads = 0
    _set_state(STATE_SETTLING_POUCH,
               'Sehir dogrulandi; teslim sonrasi job pouch guncellenmesi bekleniyor.')


def _poll_pouch_settle(now):
    global pouch_last_poll, pouch_last_count, pouch_stable_reads
    if now - pouch_last_poll < POUCH_SETTLE_INTERVAL:
        return
    pouch_last_poll = now

    count = _read_box_count(False)
    safety = _number(txt_safety, 1, 'Guvenlik siniri')
    if safety is None:
        _fail('Kutu guvenlik siniri gecersiz.', False)
        return

    if count is not None:
        if count == pouch_last_count:
            pouch_stable_reads += 1
        else:
            pouch_last_count = count
            pouch_stable_reads = 1
        _set_message('Pouch sabitleniyor: %d kutu (%d/%d), gerekli: <%d' % (
            count, pouch_stable_reads, POUCH_STABLE_READS, safety))

        # Yalnizca guvenli dusuk deger kararlı hale gelirse devam et. Yuksek
        # deger stale olabilir; timeout dolana kadar guncellenmesini bekle.
        if count < safety and pouch_stable_reads >= POUCH_STABLE_READS:
            _set_message('Pouch dogrulandi: %d kutu kaldi.' % count, True)
            if QtBind.isChecked(gui, chk_grind_with_job):
                _schedule_action(_start_grinding, 'Botun baslatilmasi hazirlaniyor.')
            else:
                _schedule_action(_begin_unequip,
                                 'Job iteminin cikarilmasi hazirlaniyor.')
            return

    if now - pouch_settle_started >= POUCH_SETTLE_TIMEOUT:
        if pouch_last_count is None:
            _fail('Teslim sonrasi job pouch %d saniyede okunamadi.' %
                  POUCH_SETTLE_TIMEOUT, False)
        else:
            _fail('Teslim sonrasi %d kutu kaldi; guvenli kosul <%d saglanmadi.' % (
                pouch_last_count, safety), False)


def _begin_unequip():
    global last_action, unequip_request_sent, unequip_destination
    identity = _job_identity()
    item = _find_job(identity)
    if not item or int(item.get('slot', -1)) != 8:
        _start_grinding()
        return
    _set_state(STATE_UNEQUIPPING,
               'Job itemi icin bos envanter slotu kontrol ediliyor.')
    unequip_request_sent = False
    unequip_destination = -1
    destination = _empty_inventory_slot()
    if destination < 0:
        last_action = time.time()
        _set_message('Bos envanter slotunun API\'de gorunmesi bekleniyor.')
        return
    _move_item(8, destination)
    unequip_request_sent = True
    unequip_destination = destination
    last_action = time.time()
    _set_message('Job itemi envanter slotu %d konumuna cikariliyor.' %
                 destination)


def _start_grinding():
    global cycle_active
    if trade_profile_active:
        farm_profile = _selected_phbot_profile(cmb_farm_profile)
        try:
            requested = set_profile(farm_profile)
        except Exception as ex:
            log('[%s] Farm profile request error: %s' % (pName, ex))
            requested = False
        if requested is False:
            _fail('Farm profiline donulemedi; bot guvenlik icin baslatilmadi.', False)
            return
        _schedule_action(
            _verify_farm_profile_and_start_bot,
            'Farm profili istendi; etkin profil dogrulanacak.',
            PROFILE_VERIFY_DELAY)
        return
    _start_bot_after_profile_restore()


def _verify_farm_profile_and_start_bot():
    global trade_profile_active
    farm_profile = _selected_phbot_profile(cmb_farm_profile)
    try:
        active = get_profile()
    except Exception as ex:
        log('[%s] Farm profile verification error: %s' % (pName, ex))
        active = None
    if active != farm_profile:
        _fail('Farm profili 5 saniye sonra dogrulanamadi; bot guvenlik icin baslatilmadi.', False)
        return
    trade_profile_active = False
    _start_bot_after_profile_restore()


def _start_bot_after_profile_restore():
    global cycle_active, recovery_in_progress
    was_recovery = recovery_in_progress
    try:
        result = start_bot()
    except Exception as ex:
        _fail('Bot baslatilamadi: %s' % ex, False)
        return
    if result is False:
        _fail('phBot botu baslatmayi reddetti.', False)
        return
    cycle_active = False
    recovery_in_progress = False
    _set_state(STATE_IDLE, 'Kervan tamamlandi; bot bir kez baslatildi.')
    if was_recovery:
        _send_telegram_notification(
            'recovery_succeeded',
            'Karakter sehirde dogrulandi ve bot baslatildi.', STATE_IDLE)
    else:
        _send_telegram_notification(
            'trade_completed', 'Bot yeniden baslatildi.', STATE_IDLE)
    _sync_reset('Trade completed; farm profile active.')


def _send_respawn_request(now=None):
    """Olum ekranindaki sehirde yeniden dogma secenegini sunucuya gonderir."""
    global respawn_attempts, last_respawn_request
    if now is None:
        now = time.time()
    if respawn_attempts >= RESPAWN_MAX_ATTEMPTS:
        return False
    try:
        inject_joymax(0x3053, b'\x01', False)
    except Exception as ex:
        _fail('Sehirde yeniden dogma istegi gonderilemedi: %s' % ex, False)
        return False
    respawn_attempts += 1
    last_respawn_request = now
    _set_message('Sehirde yeniden dogma istegi gonderildi (%d/%d).' % (
        respawn_attempts, RESPAWN_MAX_ATTEMPTS), True)
    return True


def FSroRAutoTrade_settled(arguments):
    global trade_settled_received, pending_transport_death_time
    if not cycle_active or state != STATE_RUNNING_TRADE:
        log('[%s] Teslimat komutu aktif kervan disinda yok sayildi.' % pName)
        return 0
    first_delivery_signal = not trade_settled_received
    trade_settled_received = True
    if pending_transport_death_time > 0:
        pending_transport_death_time = 0.0
        _set_message('Trade teslim edildi; bekleyen pet termination eventi yok sayildi.', True)
    else:
        _set_message('Trade teslimat komutu alindi.', True)
    if first_delivery_signal:
        _send_telegram_notification(
            'delivery', 'Trade teslimat komutu alindi.', state)
    return 0


def FSroRAutoTrade_complete(arguments):
    global trade_command_received, trade_complete_time
    if not cycle_active or state != STATE_RUNNING_TRADE:
        log('[%s] Tamamlama komutu aktif kervan disinda yok sayildi.' % pName)
        return 0
    trade_command_received = True
    trade_complete_time = time.time()
    _set_message('Kervan tamamlama komutu alindi; sehir kontrol ediliyor.', True)
    _try_finish_trade()
    return 0


def teleported():
    global death_teleport_received, last_teleport_time
    last_teleport_time = time.time()
    if not cycle_active:
        return
    if state == STATE_RETURNING:
        _schedule_action(_begin_party_leave_or_equip,
                         'Sehre varildi; sonraki islem hazirlaniyor.')
    elif state == STATE_DEATH_RECOVERY:
        death_teleport_received = True
        _set_message('Olum sonrasi teleport algilandi; sehir dogrulaniyor.', True)


def joined_game():
    autosave.enter()


def handle_chat(t, player, msg):
    global sync_run_id, sync_phase, sync_phase_since
    if (t != CHAT_PARTY or not player or not msg or
            not msg.startswith(SYNC_PROTOCOL + '|')):
        return False
    parts = msg.split('|', 4)
    if len(parts) < 4:
        return True
    run_id = parts[1]
    command = parts[2].upper()
    identity = parts[3].strip().lower()
    argument = parts[4] if len(parts) > 4 else ''
    sender = str(player).lower()
    coordinator = _coordinator_name().lower()

    if not QtBind.isChecked(gui, chk_sync_enabled):
        return True

    if command == 'CHECK':
        if (identity != coordinator or cycle_active or
                QtBind.isChecked(gui, chk_sync_coordinator)):
            return True
        if run_id != sync_run_id:
            sync_run_id = run_id
            sync_phase = 'WAIT_START'
        sync_phase_since = time.time()
        ready, reason, count = _local_sync_readiness()
        if ready:
            _send_sync('READY', str(count))
            _set_sync_text('READY %d; coordinator command pending' % count, '#1f9d63')
        else:
            _send_sync('WAIT', '%s:%d' % (reason, count))
            _set_sync_text('WAIT: %s' % reason, '#c98a1a')
        return True

    if not sync_run_id or run_id != sync_run_id:
        return True

    if QtBind.isChecked(gui, chk_sync_coordinator):
        if identity not in sync_expected_members:
            return True
        sync_member_aliases[identity] = sender
        if command == 'READY' and sync_phase == 'WAIT_READY':
            sync_ready_members[identity] = time.time()
            sync_wait_details.pop(identity, None)
            _set_sync_text('Waiting READY: %d/%d' % (
                len(sync_ready_members), len(sync_expected_members)), '#c98a1a')
        elif command == 'WAIT' and sync_phase == 'WAIT_READY':
            sync_ready_members.pop(identity, None)
            sync_wait_details[identity] = argument
            _set_sync_text('%s waiting: %s' % (player, argument), '#c98a1a')
        elif command == 'ACK' and sync_phase == 'WAIT_ACK':
            sync_ack_members.add(identity)
            _set_sync_text('Waiting ACK: %d/%d' % (
                len(sync_ack_members), len(sync_expected_members)), '#c98a1a')
        elif command == 'FAILED':
            _send_sync('ABORT', argument or player)
            _sync_reset('Sync failed: %s' % (argument or player))
        return True

    if identity != coordinator:
        return True
    if command == 'PREPARE' and sync_phase == 'WAIT_START':
        ready, reason, count = _local_sync_readiness()
        if ready:
            _send_sync('ACK', str(count))
            _set_sync_text('Final ACK sent; START pending', '#c98a1a')
        else:
            _send_sync('FAILED', '%s:%s' % (_own_name(), reason))
            _set_sync_text('PREPARE rejected: %s' % reason, '#e74c3c')
    elif command == 'START' and sync_phase == 'WAIT_START':
        _sync_start_local()
    elif command == 'ABORT':
        _sync_reset('Sync aborted by coordinator: %s' % argument)
    return True


def handle_event(event_type, data):
    global pending_action, cycle_armed, death_teleport_received
    global pending_transport_death_time, pending_transport_death_region
    global respawn_attempts, last_respawn_request, recovery_in_progress
    if not cycle_active:
        return
    if event_type == EVENT_DIED:
        pending_action = None
        cycle_armed = True
        death_teleport_received = False
        respawn_attempts = 0
        last_respawn_request = 0.0
        pending_transport_death_time = 0.0
        pending_transport_death_region = 0
        _reset_transport_tracking()
        try:
            stop_script()
        except Exception:
            pass
        try:
            stop_bot()
        except Exception:
            pass
        _set_state(STATE_DEATH_RECOVERY,
                   'Karakter oldu; sehirde yeniden dogma hazirlaniyor.')
        recovery_in_progress = True
        _send_telegram_notification(
            'character_died', 'Sehirde yeniden dogma hazirlaniyor.',
            STATE_DEATH_RECOVERY)
        _send_telegram_notification(
            'recovery_started', 'Olum sonrasi sehirde yeniden dogma baslatildi.',
            STATE_DEATH_RECOVERY)
        try:
            character = get_character_data()
        except Exception:
            character = None
        if character and character.get('dead'):
            _send_respawn_request()
    elif event_type == EVENT_TRANSPORT_DIED:
        pending_transport_death_time = time.time()
        try:
            position = get_position()
            pending_transport_death_region = int(
                position.get('region', 0) or 0) if position else 0
        except Exception:
            pending_transport_death_region = 0
        _set_message('Transport eventi alindi (ID: %s); dogrulama bekleniyor.' % data,
                     True)


def disconnected():
    global trade_profile_active
    had_activity = cycle_active or sync_phase != 'IDLE'
    if had_activity:
        _send_telegram_notification(
            'disconnected', 'Aktif kervan veya sync sirasinda baglanti kesildi.',
            state)
    if cycle_active:
        _fail('Kervan dongusu sirasinda baglanti kesildi; otomatik devam iptal edildi.',
              False)
    trade_profile_active = False
    _sync_reset('Disconnected; sync reset.')


def finished():
    """Plugin reload/kapanisinda yarim kalan otomasyonu guvenli durdurur."""
    if not cycle_active:
        return
    try:
        stop_script()
    except Exception:
        pass
    try:
        stop_bot()
    except Exception:
        pass
    log('[%s] Plugin kapatildi/reload edildi; aktif kervan islemi durduruldu.' % pName)


def btn_check_clicked():
    count = _read_box_count(True)
    if count is not None:
        _set_message('Specialty Goods Box toplam: %d' % count, True)


def btn_status_tab_clicked():
    global status_panel_open, telegram_panel_open
    opening = not status_panel_open
    status_panel_open = opening
    telegram_panel_open = False
    for widget, x, y in main_panel_positions:
        QtBind.move(gui, widget, STATUS_OFFSCREEN_X if opening else x, y)
    for widget, x, y in telegram_panel_positions:
        QtBind.move(gui, widget, STATUS_OFFSCREEN_X, y)
    if status_panel_open:
        _read_box_count(False)
        for widget, x, y in sync_panel_positions:
            QtBind.move(gui, widget, x, y)
        _refresh_status_panel()
    else:
        for widget, x, y in sync_panel_positions:
            QtBind.move(gui, widget, STATUS_OFFSCREEN_X, y)
    _apply_language()


def btn_telegram_tab_clicked():
    global status_panel_open, telegram_panel_open
    opening = not telegram_panel_open
    telegram_panel_open = opening
    status_panel_open = False
    for widget, x, y in main_panel_positions:
        QtBind.move(gui, widget, STATUS_OFFSCREEN_X if opening else x, y)
    for widget, x, y in sync_panel_positions:
        QtBind.move(gui, widget, STATUS_OFFSCREEN_X, y)
    for widget, x, y in telegram_panel_positions:
        QtBind.move(gui, widget, x if opening else STATUS_OFFSCREEN_X, y)
    _apply_language()
    if opening:
        _set_telegram_status('Ready', '#1f9d63')


def discord_clicked():
    try:
        webbrowser.open(DISCORD_URL)
        _set_message('Opening Discord invite...', True)
    except Exception as error:
        log('[%s] Discord link error: %s' % (pName, error))
        _set_message('Could not open Discord invite', False)


def btn_refresh_profiles_clicked():
    farm = _selected_phbot_profile(cmb_farm_profile)
    trade = _selected_phbot_profile(cmb_trade_profile)
    if _refresh_profiles(farm, trade):
        _set_sync_text('%d phBot profiles found.' % len(profile_candidates), '#1f9d63')
    else:
        _set_sync_text('No phBot profiles found for this character.', '#e74c3c')


def btn_refresh_jobs_clicked():
    current = _selected_job() or {}
    if _refresh_jobs(current.get('servername', ''), current.get('model', 0)):
        _set_message('%d job itemi bulundu.' % len(job_candidates), True)
    else:
        _set_message('OUTFIT/job itemi bulunamadi.', True)


def btn_refresh_scripts_clicked():
    current = _selected_script_name()
    if _refresh_scripts(current):
        _set_message('%d script bulundu.' % len(script_candidates), True)
    else:
        _set_message('Script bulunamadi: %s' % _scripts_directory(), True)


def telegram_checkbox_changed(checked=False):
    return


def btn_telegram_test_clicked():
    token = QtBind.text(gui, txt_telegram_token).strip()
    chat_id = QtBind.text(gui, txt_telegram_chat).strip()
    if not _telegram_credentials_are_valid(token, chat_id):
        _set_telegram_status(
            'Enter a valid Bot Token and Chat ID', '#e74c3c')
        return
    event_key = _selected_telegram_event()
    detail = QtBind.text(gui, txt_telegram_test_detail).strip()
    state_value = QtBind.text(gui, txt_telegram_test_state).strip() or state
    if _send_telegram_notification(
            event_key, detail, state_value, force=True):
        _set_telegram_status('Sending selected Telegram test...', '#c98a1a')


def btn_manual_clicked():
    _begin_cycle(True)


def btn_abort_clicked():
    global cycle_active, cycle_armed, pending_action, pending_transport_death_time
    global trade_profile_active, recovery_in_progress
    cycle_active = False
    cycle_armed = False
    pending_action = None
    pending_transport_death_time = 0.0
    recovery_in_progress = False
    try:
        stop_script()
    except Exception:
        pass
    try:
        stop_bot()
    except Exception:
        pass
    if trade_profile_active:
        if _apply_phbot_profile(_selected_phbot_profile(cmb_farm_profile), 'Farm'):
            trade_profile_active = False
        else:
            _sync_reset('Local operation aborted; Farm Profile restore failed.')
            _set_state(STATE_ERROR,
                       'Local operation stopped, but Farm Profile could not be restored.')
            return
    _sync_reset('Local operation aborted; this client is not armed.')
    _set_state(STATE_IDLE,
               'Local operation aborted; use Re-arm This Client after fixing the issue.')


def btn_rearm_clicked():
    global cycle_armed, pending_action, pending_transport_death_time
    if cycle_active or state != STATE_IDLE:
        _set_message('Cannot re-arm while a local operation is active or not IDLE.', True)
        return
    if trade_profile_active:
        _set_message('Cannot re-arm until the Farm Profile is restored.', True)
        return
    pending_action = None
    pending_transport_death_time = 0.0
    _sync_reset('Local client re-armed; waiting for synchronization.')
    cycle_armed = True
    _set_state(STATE_IDLE,
               'This client is re-armed and ready for normal synchronization checks.')


def chk_enabled_changed(checked):
    if settings_loading:
        return
    if not checked and cycle_active:
        btn_abort_clicked()
    _set_message('Plugin %s.' % ('aktif' if checked else 'pasif'), True)


def chk_grind_with_job_changed(checked):
    return


def chk_sync_enabled_changed(checked):
    if settings_loading:
        return
    if not checked:
        if sync_run_id and QtBind.isChecked(gui, chk_sync_coordinator):
            _send_sync('ABORT', 'SYNC_DISABLED')
        _sync_reset('Party synchronization disabled.')


def chk_sync_coordinator_changed(checked):
    if settings_loading:
        return
    if checked:
        QtBind.setText(gui, txt_sync_coordinator, _own_name())
    _sync_reset('Coordinator setting changed.')


def chk_error_recovery_changed(checked):
    return


def chk_skip_training_changed(checked):
    if settings_loading:
        return
    _set_message(
        'Training area check %s for automatic trade starts.' %
        ('skipped' if checked else 'required'), True)


def _poll_state(now):
    global last_action, pending_action, pending_action_delay
    global respawn_attempts, last_respawn_request
    global unequip_request_sent, unequip_destination
    elapsed = now - state_since
    identity = _job_identity()

    if state == STATE_WAITING_ACTION:
        delay = (_action_delay_seconds() if pending_action_delay is None
                 else pending_action_delay)
        if elapsed >= delay:
            action = pending_action
            pending_action = None
            pending_action_delay = None
            if action:
                action()
            else:
                _fail('Bekleyen komut bulunamadi.')
    elif state == STATE_RETURNING:
        if elapsed > RETURN_TIMEOUT:
            _fail('Sehre donus zaman asimina ugradi.')
    elif state == STATE_LEAVING_PARTY:
        try:
            party = get_party()
        except Exception:
            party = None
        if not party:
            _schedule_action(_begin_equip, 'Partyden cikildi; job itemi hazirlaniyor.')
        elif elapsed > PARTY_TIMEOUT:
            _fail('Partyden cikis zaman asimina ugradi.')
        elif now - last_action >= max(ACTION_RETRY_SECONDS, _action_delay_seconds()):
            last_action = now
            inject_joymax(0x7061, b'', False)
    elif state == STATE_EQUIPPING:
        item = _find_job(identity)
        if item and int(item.get('slot', -1)) == 8:
            _schedule_action(_start_trade_script,
                             'Job itemi giyildi; kervan scripti hazirlaniyor.')
        elif elapsed > EQUIP_TIMEOUT:
            _fail('Job itemi giyme zaman asimina ugradi.')
    elif state == STATE_RUNNING_TRADE:
        if trade_command_received:
            _try_finish_trade()
        elif elapsed > TRADE_TIMEOUT:
            _fail('Kervan scripti zaman asimina ugradi.')
    elif state == STATE_SETTLING_POUCH:
        _poll_pouch_settle(now)
    elif state == STATE_ERROR_RECOVERY:
        if elapsed > ERROR_RECOVERY_TIMEOUT:
            _fail('Hata kurtarma: karakter %d saniyede canli ve sehirde dogrulanamadi.' %
                  ERROR_RECOVERY_TIMEOUT, False)
            return
        try:
            character = get_character_data()
        except Exception:
            character = None
        if not character or character.get('dead') or not _is_in_town():
            return
        _set_message('Kurtarilabilir hata: karakter sehirde ve canli dogrulandi.', True)
        if QtBind.isChecked(gui, chk_grind_with_job):
            _schedule_action(
                _start_grinding,
                'Hata kurtarma tamamlandi; farm profili ve bot hazirlaniyor.')
        else:
            _schedule_action(
                _begin_unequip,
                'Hata kurtarma tamamlandi; job itemi kontrol ediliyor.')
    elif state == STATE_DEATH_RECOVERY:
        if elapsed > DEATH_RECOVERY_TIMEOUT:
            _fail('Olum sonrasi sehre donus %d saniyede tamamlanmadi.' %
                  DEATH_RECOVERY_TIMEOUT, False)
            return
        try:
            character = get_character_data()
        except Exception:
            character = None
        if not character:
            return
        if character.get('dead'):
            if (respawn_attempts < RESPAWN_MAX_ATTEMPTS and
                    now - last_respawn_request >= RESPAWN_RETRY_SECONDS):
                _send_respawn_request(now)
                return
            if (respawn_attempts >= RESPAWN_MAX_ATTEMPTS and
                    now - last_respawn_request >= RESPAWN_FINAL_WAIT_SECONDS):
                _fail('Sehirde yeniden dogma basarisiz: %d deneme cevapsiz kaldi.' %
                      RESPAWN_MAX_ATTEMPTS, False)
            return
        if not death_teleport_received or not _is_in_town():
            return
        _set_message('Karakter sehirde ve canli; kasilma duzeni hazirlaniyor.', True)
        if QtBind.isChecked(gui, chk_grind_with_job):
            _schedule_action(_start_grinding,
                             'Olum sonrasi sehir dogrulandi; bot hazirlaniyor.')
        else:
            _schedule_action(_begin_unequip,
                             'Olum sonrasi sehir dogrulandi; job itemi kontrol ediliyor.')
    elif state == STATE_UNEQUIPPING:
        item = _find_job(identity)
        if not item or int(item.get('slot', -1)) != 8:
            _schedule_action(_start_grinding,
                             'Job itemi cikarildi; bot hazirlaniyor.')
        elif elapsed > EQUIP_TIMEOUT:
            if unequip_request_sent:
                _fail('Job itemi %d saniyede cikarilamadi; slot %d icin gonderilen '
                      'tek tasima istegi tamamlanmadi.' %
                      (EQUIP_TIMEOUT, unequip_destination), False)
            else:
                _fail('Job itemi %d saniyede cikarilamadi; API bos envanter '
                      'slotu gostermedi.' % EQUIP_TIMEOUT, False)
        elif (not unequip_request_sent and
              now - last_action >= max(ACTION_RETRY_SECONDS,
                                       _action_delay_seconds())):
            last_action = now
            destination = _empty_inventory_slot()
            if destination < 0:
                _set_message('Bos envanter slotunun API\'de gorunmesi bekleniyor.')
            else:
                _move_item(8, destination)
                unequip_request_sent = True
                unequip_destination = destination
                _set_message('Job itemi envanter slotu %d konumuna cikariliyor.' %
                             destination)


def event_loop():
    global last_poll, cycle_armed, training_inside_streak
    autosave.tick()
    while telegram_results:
        success, event_key, result_message = telegram_results.pop(0)
        _set_telegram_status(
            result_message, '#1f9d63' if success else '#e74c3c')
        log('[%s] Telegram %s result: %s' %
            (pName, event_key, result_message))
    now = time.time()
    if now - last_poll < POLL_SECONDS:
        return
    last_poll = now

    if autosave.file is None:
        return

    _refresh_status_panel()
    if cycle_active and state == STATE_RUNNING_TRADE:
        _poll_transport_load(now)
    _confirm_pending_transport_death(now)

    if cycle_active:
        _poll_state(now)
        return

    if not QtBind.isChecked(gui, chk_enabled):
        training_inside_streak = 0
        _set_training_text('Plugin pasif.')
        return

    training_ready = _update_training_status()
    trigger_training_ready = (
        training_ready or QtBind.isChecked(gui, chk_skip_training))

    if state == STATE_ERROR:
        if not training_ready:
            return
        _recover_error_at_training()

    count = _read_box_count(False)
    if count is None:
        return
    target = _number(txt_target, 1, 'Kervan hedefi')
    if target is None:
        return
    if count < target:
        cycle_armed = True
    if QtBind.isChecked(gui, chk_sync_enabled):
        _poll_sync(now, target, trigger_training_ready)
        return
    if trigger_training_ready and cycle_armed and count >= target:
        _begin_cycle(False)


_ensure_directories()
_refresh_jobs()
_refresh_scripts()
_apply_language()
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


autosave = SilkbotAutosave(pName, _profile_values, _load_profile, old=_old_settings)


# ---- Silkbot: entry points for this phBot plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 G6_Zl1WpEDGw0FuCmN4t4qyGtGbNUDuthdLbY7IrsQx40HAui7cXQufxvsuQeaNUmIOJrfMcD8q8UCDP6_M69w
