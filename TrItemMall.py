# Name: TrItemMall
# Description: Mua đồ trong Item Mall (F10) bằng silk mà không cần mở game: xem hàng theo tab, silk hiện có, mua và tự nhận vào túi.
# Author: Silkbot
# Version: 1.4
#
# S69 (2027-01-01, user: "Để người chơi có thể mua một số vật phẩm NPC F10 mà không cần mở client"). F10 of SROVN is a web
# page; this does what the game did in the user's own purchase (recording + pages of 2027-01-01 14:05):
#   ticket  C 0x755D               S 0xB55D 01 <u32 jid> <u16 n><key>     the key opens the shop: never shown, logged or saved
#   shop    GET gameMallGate.asp?jid=&key=&shard_id=&role_name=           then the pages with the session's cookie
#   buy     GET itemBuyGame.asp?package_id=, POST itemBuyGame_confirm.asp (spends nothing), POST itemBuyGame_pcs.asp (spends the silk)
#   box     C 0x7557 01            S 0xB557 01 <u8 items> <u8 page> <u8 pages> <item>...      refused: 02 <code>
#           item = <u64 id> <u32> <u16 n><name, UTF-16> <u32> <u32 time> <u32>
#   take    C 0x7558 <u64 id>      S 0xB558 01 <u32 items> <item>...      refused: 02 <code>
#   close   C 0x355C
#   reset   POST resetUserPlayTime_Ajax.asp (the button "Reset giờ chơi" of the page; 10 silk) -> [{"result": "0"}]
# Silk is real money: one purchase = two clicks of the player; the purchase is sent once and never again by itself. When
# the shop's answer is not clear, the silk before and after decides what is written.
# Packets, log lines and changes of the page are made in event_loop; the web runs on a thread of its own, one job at a time.

__silkbot_name__ = 'TrItemMall'

from phBot import *
import QtBind
import html
import http.cookiejar
import re
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

name = 'TrItemMall'
version = '1.4'
UPDATE_URL = 'https://raw.githubusercontent.com/NguyenTruong2011/Silkbot_Plugin/main/TrItemMall.py'

HOST = 'sromall.vtcgame.vn'
# https although the game's own file says http: the shop sends http on to https, and a form loses its fields on that way (error 500)
GATE = 'https://' + HOST + '/itemmall/ItemBuyGame/gameMallGate.asp'
SHOP = 'https://' + HOST + '/itemmall/itemBuyGame/'
AGENT = 'Mozilla/5.0 (Windows NT 10.0; WOW64; Trident/7.0; rv:11.0) like Gecko'  # the game shows the shop in this browser
SERVERS = {'Thien_Kim': 373, 'Kim_Long': 376, 'Bach_Duong': 400}  # shard ids of the login list, 2027-01-01
TABS = ['Mới và tốt nhất', 'Vật Phẩm', 'Avatar', 'Thú Cưng', 'Thú Nuôi', 'Đặc Biệt', 'Đá Hỗ Trợ', 'VIP']

WEB_TIMEOUT = 20     # seconds for one page
ANSWER = 8.0         # seconds to wait for a game packet
GAP = 1.0            # seconds between an answer and the next request
CONFIRM = 60.0       # seconds the second click counts
MAX_QTY = 99         # the shop's own limit
RESET_SILK = 10      # price of "Reset giờ chơi" (user, 2027-01-01); the page itself names none
MAX_TAKE = 30        # items taken out of the box by one click
FIRST_CELL = 17      # the server itself puts nothing into the cells 13-16

_lock = threading.RLock()  # never held while something is logged or sent
_turn = threading.Lock()   # Silkbot may call event_loop again while the last call still runs
_lines = []
_answers = {}        # opcode -> bytes, only while that answer is waited for
_flags = {'orders': [], 'newest': None, 'logins': b'', 'who': ''}
_run = {}            # the job on its way, {} = none
_shop = {}           # the open shop: 'browser', 'silk', 'menu', 'tab', 'sub', 'rows' (all of the page), 'goods' (those shown)
_ready = {}          # the purchase (or 'reset') that waits for the second click
_secrets = []        # the key of the session, cut out of every text
_shown = {}


def _say(text):
    for secret in _secrets:
        text = text.replace(secret, '***')
    text = re.sub(r'\b[0-9A-Fa-f]{24,}\b|(?<=jid=)\d+', '***', text)
    with _lock:
        _lines.append(time.strftime('%H:%M:%S ') + text)


# --------------------------------------------------------------------------------------------------------------------
# The shop's pages

def _plain(text):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', text))).strip()


def _number(text):
    return int(re.sub(r'\D', '', text))


def read_silk(page):
    found = re.search(r'class="pod silkowned".*?<dd>(.*?)</dd>', page, re.S)
    found = re.search(r'([\d.,]*\d)\s*Silk', _plain(found.group(1))) if found else None
    return _number(found.group(1)) if found else None


def read_menu(page):
    """[(tab, path, [(sub tab, path)])], the first tab without sub tabs."""
    begin = page.find('class="category"')
    if begin < 0:
        return []
    menu = []
    for part in re.split(r'<li[^>]*\bid="cate', page[begin:page.find('id="screen"', begin)])[1:]:
        links = [(_plain(text).strip('= '), html.unescape(path)) for path, text in re.findall(r'<a href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', part, re.S)]
        if links:
            menu.append((links[0][0], links[0][1], links[1:]))
    return menu


def read_goods(page):
    """[{'id', 'name', 'silk', 'rank', 'group'}] of one page, without the "best" column on the left."""
    begin = page.find('id="screen"', max(0, page.find('class="category"')))
    goods, group = [], ''
    for part in re.split(r'(?=<h3\b)|(?=<div class="intro")', page[begin:] if begin >= 0 else ''):
        title = re.match(r'<h3\b[^>]*>(.*?)</h3>', part, re.S)
        if title:
            group = _plain(title.group(1))
        package = re.search(r'itemBuyGame\.asp\?package_id=(\d+)', part)
        words = re.search(r'class="name"[^>]*>(.*?)</span>', part, re.S)
        if not package or not words:
            continue
        rest = part[part.find('class="price"'):]
        silk = re.findall(r'([\d.,]*\d)\s*Silk', _plain(rest[:rest.find('class="action"')]))
        rank = re.search(r'Yêu cầu Rank[\s|]*([^|]*)', re.sub(r'<[^>]*>', '|', rest))
        rank = _plain(rank.group(1)) if rank else ''
        goods.append({'id': package.group(1), 'name': _plain(words.group(1)), 'silk': _number(silk[-1]) if silk else None,
                      'rank': '' if rank == 'Thường' else rank, 'group': group})
    return goods


def read_more_pages(page):
    """(links of the other pages of this tab, True when there are links that are not understood)."""
    begin = page.find('class="pagex"')
    block = page[begin:page.find('</div>', begin)] if begin >= 0 else ''
    links = re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', block, re.S)
    good = [html.unescape(path) for path, text in links if _plain(text).isdigit() and 'itemBuyGame_list' in path]
    return good, '<a' in block and not good


def read_order_form(page):
    """The fields of an item's own page, None when it is not such a page."""
    begin = page.find('itemBuyGame_confirm.asp')
    if begin < 0:
        return None
    return _hidden(page[begin:page.find('</form>', begin)])


def _hidden(form):
    fields = {}
    for tag in re.findall(r'<input\b[^>]*>', form):
        key, value = re.search(r'\bname="([^"]*)"', tag), re.search(r'\bvalue="([^"]*)"', tag)
        if 'type="hidden"' in tag and key:
            fields[key.group(1)] = html.unescape(value.group(1)) if value else ''
    return fields


def read_confirm(page):
    """The page before the purchase -> {'fields', 'name', 'server', 'total', 'silk', 'waiting'} or None."""
    begin = page.find('itemBuyGame_pcs.asp')
    if begin < 0:
        return None
    form = page[begin:page.find('</form>', begin)]
    fields = _hidden(form)
    words = re.search(r'class="name"[^>]*>(.*?)</span>', form, re.S)
    server = re.search(r'<td class="server"[^>]*>(.*?)</td>', form, re.S)
    total = re.search(r'([\d.,]*\d)\s*Silk', _plain(form[form.find('<tr class="total"'):])) if '<tr class="total"' in form else None
    waiting = re.search(r"parseInt\('(\d+)'\)\s*>\s*100\b", page)
    if not words or not server or not total or 'package_id' not in fields or 'qty' not in fields:
        return None
    return {'fields': fields, 'name': _plain(words.group(1)), 'server': _plain(server.group(1)), 'total': _number(total.group(1)),
            'silk': read_silk(page), 'waiting': int(waiting.group(1)) if waiting else 0}


def is_done(page):
    return bool(re.search(r'class="msg msg-result"[^>]*>\s*<strong>[^<]*đã được mua', page))


def read_alert(page):
    """What a short answer without a page says."""
    if 'class="category"' in page or 'class="pod silkowned"' in page:
        return ''
    found = re.search(r'alert\(\s*["\'](.*?)["\']\s*\)', page, re.S)
    text = found.group(1).replace('\\n', ' ') if found else re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', page)
    return _plain(text)[:150]


class ShopError(Exception):
    """The shop answered with an error page."""


class Browser:
    """The cookies of one shop session. Runs on the web thread."""

    def __init__(self):
        self.last = ''
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def open(self, url, fields=None, follow=''):
        """-> page. Goes on to the page named by a script of a short answer, only inside the shop and only to `follow`."""
        for _ in range(4):
            if urllib.parse.urlsplit(url)[:2] != ('https', HOST):
                raise ValueError('cửa hàng chuyển sang trang lạ')
            data = urllib.parse.urlencode(fields).encode('ascii') if fields is not None else None
            request = urllib.request.Request(url, data, {'User-Agent': AGENT, 'Accept-Language': 'vi'})
            if self.last:
                request.add_header('Referer', self.last)
            try:
                with self.opener.open(request, timeout=WEB_TIMEOUT) as answer:
                    page, url = answer.read(3000000).decode('utf-8', 'replace'), answer.geturl()
            except urllib.error.HTTPError as ex:
                text = read_alert(ex.read(20000).decode('utf-8', 'replace'))
                if fields is not None:
                    text += ' (%s)' % ex.geturl().split('?')[0]
                raise ShopError('Trang %s của cửa hàng báo lỗi %d: %s' % (urllib.parse.urlsplit(url).path.rsplit('/', 1)[-1], ex.code, text))
            self.last = '' if 'key=' in url else url
            if 'class="pod silkowned"' in page:
                return page
            to = re.search(r'location(?:\.href)?\s*(?:=|\.replace\()\s*["\']([^"\']+)["\']', page)
            if not to or follow not in to.group(1):
                return page
            url, fields = urllib.parse.urljoin(url, html.unescape(to.group(1))), None
        return page


def _web_open(ticket):
    browser = Browser()
    page = browser.open(GATE + '?' + urllib.parse.urlencode(ticket))
    if not read_menu(page):  # the session stands, the first page was another one
        note = read_alert(page)
        page = browser.open(SHOP + 'itemBuyGame_default.asp?st0=0')
        if not read_menu(page):
            return {'error': 'Cửa hàng không cho vào. %s' % (note or read_alert(page) or 'Không đọc được trang.')}
    return {'browser': browser, 'silk': read_silk(page), 'menu': read_menu(page), 'rows': read_goods(page)}


def _web_page(browser, path):
    url = urllib.parse.urljoin(SHOP, path)
    page = browser.open(url)
    if not read_menu(page):
        return {'error': 'Phiên cửa hàng đã hết hạn: bấm Mở cửa hàng.', 'again': True}
    rows, seen, (more, strange) = read_goods(page), {path}, read_more_pages(page)
    while more and len(seen) < 10:
        link = more.pop(0)
        if link not in seen:
            seen.add(link)
            other = browser.open(urllib.parse.urljoin(url, link))
            known = {row['id'] for row in rows}
            rows += [row for row in read_goods(other) if row['id'] not in known]
            more += [path for path in read_more_pages(other)[0] if path not in seen]
    return {'silk': read_silk(page), 'rows': rows, 'strange': strange or bool(more)}


def _web_confirm(browser, package, qty):
    """The two pages before the purchase, in the game's order. Spends nothing."""
    page = browser.open(SHOP + 'itemBuyGame.asp?package_id=' + package)
    fields = read_order_form(page)
    if fields is None:
        return {'error': 'Cửa hàng không mở trang của món này. %s' % read_alert(page), 'again': True}
    fields.update(qty=qty)
    page = browser.open(SHOP + 'itemBuyGame_confirm.asp', fields)
    return read_confirm(page) or {'error': 'Cửa hàng không cho xem giá món này. %s' % read_alert(page), 'again': True}


def _web_buy(browser, deal):
    """The only place that spends silk; asked once, whatever comes back."""
    note, silk = '', None
    try:
        page = browser.open(SHOP + 'itemBuyGame_pcs.asp', deal['fields'], 'itemBuyGame_Done')
        if is_done(page):
            return {'bought': True, 'silk': read_silk(page)}
        note = read_alert(page)
    except Exception as ex:
        note = '%s' % ex
    time.sleep(2)
    try:
        silk = read_silk(browser.open(SHOP + 'itemBuyGame_default.asp?st0=0'))
    except Exception:
        pass
    bought = None
    if silk is not None and deal['silk'] is not None:
        bought = True if silk == deal['silk'] - deal['total'] else False if silk == deal['silk'] else None
    return {'bought': bought, 'silk': silk, 'note': note}


def _web_reset(browser, silk):
    """The page's own button, asked once; its codes are the ones written in the page."""
    page, after = browser.open(SHOP + 'resetUserPlayTime_Ajax.asp', {}), None
    found = re.search(r'"?result"?\s*:\s*"?(-?\d+)', page)
    code = found.group(1) if found else ''
    try:
        after = read_silk(browser.open(SHOP + 'itemBuyGame_default.asp?st0=0'))
    except Exception:
        pass
    return {'code': code, 'before': silk, 'silk': after, 'note': '' if found else read_alert(page)}


def _web(work, *args):
    """Starts a web job; its answer is in _run['web'] when it is done."""
    job = _run
    job['web'] = None
    who = job['id']

    def go():
        try:
            answer = work(*args)
        except ShopError as ex:
            answer = {'error': str(ex), 'again': True}
        except Exception as ex:
            answer = {'error': 'Không mở được trang cửa hàng (%s: %s).' % (type(ex).__name__, ex)}
        with _lock:
            if _run.get('id') == who:
                _run['web'] = answer

    threading.Thread(target=go, daemon=True).start()


# --------------------------------------------------------------------------------------------------------------------
# Packets

def handle_joymax(opcode, data):
    if opcode == 0xA101:
        _flags['logins'] = data
    elif opcode in (0xB55D, 0xB557, 0xB558):
        with _lock:
            if opcode in _answers:
                _answers[opcode] = data
    return True


def _ask(opcode, payload, answer):
    with _lock:
        _answers.clear()
        _answers[answer] = None
    _run.update(answer=answer, until=time.time() + ANSWER)
    inject_joymax(opcode, payload, False)


def _answered(now):
    """The bytes of the answer waited for, b'' = none came, None = not yet."""
    with _lock:
        data = _answers.get(_run['answer'])
    if data is None and now < _run['until']:
        return None
    with _lock:
        _answers.clear()
    return data or b''


def read_ticket(data):
    """0xB55D -> (jid, key) or None."""
    if len(data) < 8 or data[0] != 1:
        return None
    jid, size = struct.unpack_from('<IH', data, 1)
    key = data[7:7 + size].decode('ascii', 'replace')
    return (jid, key) if key and len(key) == size else None


def read_box(data):
    """0xB557 -> (pages, [(id, name)]) or None."""
    if len(data) < 4 or data[0] != 1:
        return None
    items, at = [], 4
    try:
        for _ in range(data[1]):
            item_id, _, size = struct.unpack_from('<QIH', data, at)
            at += 14 + size * 2 + 12
            if at > len(data):
                break
            items.append((item_id, data[at - 12 - size * 2:at - 12].decode('utf-16-le', 'replace')))
    except struct.error:
        pass
    return data[3], items


def server_id(server):
    """The shard id, from the login list when this Silkbot saw it."""
    data, words = _flags['logins'], server.encode('utf-16-le')
    at = data.find(words) if words else -1
    while at >= 0:
        for before in (0, 3):  # "#$C" can stand in front of the name
            begin = at - before * 2
            if begin >= 4 and struct.unpack_from('<H', data, begin - 2)[0] == len(server) + before:
                return struct.unpack_from('<H', data, begin - 4)[0]
        at = data.find(words, at + 2)
    return SERVERS.get(server)


def _free_cells():
    return sum(1 for item in get_inventory()['items'][FIRST_CELL:] if not item)


# --------------------------------------------------------------------------------------------------------------------
# The jobs: open, page, look (the price before the purchase), buy, take. Each step sets the next one.

def _begin(step, **more):
    _run.clear()
    _run.update(step=step, at=0.0, id=object(), **more)


def _end(text=''):
    _run.clear()
    with _lock:
        _answers.clear()
    if text:
        _say(text)


def _work(now):
    if now < _run['at']:
        return
    step = _run['step']
    if 'web' in _run:
        if _run['web'] is None:
            return
        answer = _run.pop('web')
        if answer.get('error'):
            if answer.get('again') and step in ('page', 'confirm') and 'back' not in _run:
                _say('%s Mở lại cửa hàng rồi thử lại một lần.' % answer['error'])  # the session may have ended; nothing is spent here
                _run.update(step='ticket', back=step, at=now + GAP)
                return
            _end(answer['error'])
            return
        {'gate': _opened, 'page': _paged, 'confirm': _looked, 'pay': _paid, 'reset': _reset_done}[step](answer)
        return
    if 'answer' in _run:
        data = _answered(now)
        if data is None:
            return
        del _run['answer']
        _run['at'] = now + GAP
        {'ticket': _ticket, 'before': _box_before, 'box': _box, 'take': _taken}[step](data)
        return
    if step == 'ticket':
        _ask(0x755D, b'', 0xB55D)
    elif step == 'before':
        _ask(0x7557, b'\x01', 0xB557)
    elif step == 'box':
        _ask(0x7557, bytes([_run['page']]), 0xB557)
    elif step == 'take':
        _take_next()
    elif step == 'page':
        _web(_web_page, _shop['browser'], _run['path'])
    elif step == 'confirm':
        _web(_web_confirm, _shop['browser'], _run['good']['id'], _run['qty'])
    elif step == 'pay':
        _web(_web_buy, _shop['browser'], _run['deal'])
    elif step == 'reset':
        _web(_web_reset, _shop['browser'], _shop['silk'])


def _ticket(data):
    ticket = read_ticket(data)
    if not ticket:
        _end('Server không cho vé vào cửa hàng (%s).' % (data[:4].hex(' ').upper() or 'không trả lời'))
        return
    char = get_character_data()
    shard = server_id(char['server']) if char else None
    if not shard:
        _end('Không biết số của máy chủ %s: thoát ra đăng nhập lại khi Silkbot đang mở, rồi thử lại.' % (char or {}).get('server', ''))
        return
    _secrets[:] = [ticket[1]]
    _run['step'] = 'gate'
    _web(_web_open, [('jid', ticket[0]), ('key', ticket[1]), ('shard_id', shard), ('role_name', char['name'])])


def _opened(answer):
    if 'back' in _run:  # opened again on the way: the page stays as it is
        _shop.update(browser=answer['browser'], menu=answer['menu'], silk=answer['silk'])
        _run.update(step=_run['back'])
        return
    _shop.clear()
    _shop.update(answer, tab=0, sub=0)
    _ready.clear()
    _show_tabs()
    _show_subs()
    _show_goods()
    _end('Đã mở cửa hàng. Silk hiện có: %s.' % _silk_text())


def _paged(answer):
    _shop.update(silk=answer['silk'], rows=answer['rows'], tab=_run['tab'], sub=_run['sub'])
    _show_subs()
    _show_goods()
    _end('Mục này còn trang khác mà plugin chưa đọc được.' if answer['strange'] else '')


def _box_before(data):
    """What is in the box before the purchase: only what comes on top of it is taken afterwards."""
    box = read_box(data)
    inject_joymax(0x355C, b'', False)
    _run.update(step='confirm', before=None if box is None else {item_id for item_id, _ in box[1]})


def _looked(deal):
    good, qty, before = _run['good'], _run['qty'], _run['before']
    char = get_character_data() or {}
    if deal['silk'] is not None:
        _shop['silk'] = deal['silk']
    if deal['fields']['package_id'] != good['id'] or deal['fields']['qty'] != str(qty):
        _end('Trang mua không đúng món hoặc số lượng đã chọn: không mua.')
    elif deal['server'].lower() != str(char.get('server', '')).lower():
        _end('Trang mua ghi máy chủ %s, nhân vật ở %s: không mua.' % (deal['server'], char.get('server', '')))
    elif deal['waiting'] > 100:
        _end('Hộp nhận vật phẩm đầy: bấm Nhận đồ trong hộp rồi mua lại.')
    elif deal['silk'] is not None and deal['silk'] < deal['total']:
        _end('Không đủ silk: %s x%d cần %d silk, hiện có %d.' % (deal['name'], qty, deal['total'], deal['silk']))
    else:
        _end()
        _ready.clear()
        _ready.update(deal=deal, qty=qty, id=good['id'], before=before, until=time.time() + CONFIRM)


def _reset_done(answer):
    before, silk = answer['before'], answer['silk']
    if _shop and silk is not None:
        _shop['silk'] = silk
    left = 'không đọc được silk' if before is None or silk is None else 'silk %d -> %d' % (before, silk)
    if answer['code'] == '0':
        _end('Reset giờ chơi thành công (%s).' % left)
        return
    words = {'-65539': 'đang được xử lý', '-65540': 'không đủ silk', '-65543': 'phiên cửa hàng bị lỗi, bấm Mở cửa hàng rồi thử lại',
             '-2': 'sai tham số'}.get(answer['code'], answer['note'] or 'mã %s' % (answer['code'] or 'lạ'))
    _end('Reset giờ chơi chưa được: %s (%s).' % (words, left))


def _paid(answer):
    deal, qty = _run['deal'], _run['qty']
    what = '%s x%d' % (deal['name'], qty)
    silk = '?' if answer['silk'] is None else answer['silk']
    if _shop and answer['silk'] is not None:
        _shop['silk'] = answer['silk']
    note = ' Cửa hàng báo: %s.' % answer['note'].rstrip('. ') if answer.get('note') else ''
    if answer['bought'] is None:
        _end('CHƯA RÕ đã mua được chưa: %s, silk trước khi mua %s, bây giờ %s.%s Xem Lịch sử trong F10 trước khi mua lại.'
             % (what, '?' if deal['silk'] is None else deal['silk'], silk, note))
        return
    if not answer['bought']:
        _end('Mua KHÔNG thành công: %s, silk vẫn còn %s.%s' % (what, silk, note))
        return
    _say('Mua thành công: %s, %d silk, còn %s silk.' % (what, deal['total'], silk))
    if not get_character_data() or _flags['who'] != _run['who']:
        _end('Nhân vật không còn trong game: đồ nằm ở hộp nhận vật phẩm.')
    elif _run['before'] is None:
        _end('Không đọc được hộp trước khi mua: bấm Nhận đồ trong hộp để lấy món vừa mua.')
    else:
        _run.update(step='box', page=1, tries=1, found=[], at=time.time() + 2)


def _box(data):
    box = read_box(data)
    if box is None:
        _end('Server không cho mở hộp nhận vật phẩm (%s): bấm Nhận đồ trong hộp để thử lại.' % (data[:4].hex(' ').upper() or 'không trả lời'))
        return
    pages, items = box
    known = {item_id for item_id, _ in _run['found']}
    _run['found'] += [item for item in items if item[0] not in (_run['before'] or ()) and item[0] not in known]
    if items and _run['page'] < min(pages, 10):
        _run['page'] += 1
    elif _run['found']:
        _run.update(step='take', taken=0)
    elif _run['before'] is not None and _run['tries'] < 3:  # the purchase needs a moment to reach the box
        _run.update(page=1, tries=_run['tries'] + 1, at=time.time() + 3)
    else:
        inject_joymax(0x355C, b'', False)
        _end('Hộp nhận vật phẩm trống.' if _run['before'] is None else 'Món vừa mua chưa tới hộp: lát nữa bấm Nhận đồ trong hộp.')


def _take_next():
    text = ''
    if not _run['found'] or _run['taken'] >= MAX_TAKE:
        text = 'Đã nhận %d món từ hộp vào túi.' % _run['taken'] if _run['taken'] > 1 else ' '
    elif _free_cells() < 1:
        text = 'Túi đầy: còn %d món trong hộp, dọn túi rồi bấm Nhận đồ trong hộp.' % len(_run['found'])
    if text:
        inject_joymax(0x355C, b'', False)
        _end(text.strip())
        return
    _run['item'] = _run['found'].pop(0)
    _ask(0x7558, struct.pack('<Q', _run['item'][0]), 0xB558)


def _taken(data):
    if data[:1] == b'\x01':
        _run['taken'] += 1
        _say('Đã nhận vào túi: %s' % _run['item'][1])
        return
    inject_joymax(0x355C, b'', False)
    _end('Server không cho nhận %s (%s): món vẫn ở trong hộp.' % (_run['item'][1], data[:4].hex(' ').upper() or 'không trả lời'))


# --------------------------------------------------------------------------------------------------------------------
# A new version on GitHub (read once, on a thread of its own; nothing is written)

def _numbers(text):
    return tuple(int(part) for part in text.split('.') if part.isdigit())


def _look_for_update():
    try:
        request = urllib.request.Request(UPDATE_URL, headers={'User-Agent': 'Silkbot-Plugins/1'})
        with urllib.request.urlopen(request, timeout=10) as answer:
            head = answer.read(2000).decode('utf-8', 'replace')
        found = re.search(r'^# Version: *([0-9.]+)', head, re.M)
        _flags['newest'] = found.group(1) if found else ''
    except Exception:
        _flags['newest'] = ''


def _version_text():
    newest = _flags['newest']
    if newest and _numbers(newest) > _numbers(version):
        return 'Có bản mới %s (đang dùng %s): bấm nút Cập nhật ở tab PyPlugins.' % (newest, version)
    return 'Phiên bản %s%s' % (version, ' (mới nhất)' if newest else '')


# --------------------------------------------------------------------------------------------------------------------
# Window: the page of Silkbot is 764 x 388; anything beyond it brings scroll bars, and the page jumps

def _wide(text, width=750):
    """A label is sized once: made this wide."""
    return '<table width="%d"><tr><td>%s</td></tr></table>' % (width, text)


gui = QtBind.init(__name__, name)

btnOpen = QtBind.createButton(gui, 'open_clicked', 'Mở cửa hàng', 10, 6)
lblState = QtBind.createLabel(gui, _wide('Chưa mở cửa hàng', 390), 115, 11)
btnReset = QtBind.createButton(gui, 'reset_clicked', 'Reset giờ chơi', 515, 6)
btnTake = QtBind.createButton(gui, 'take_clicked', 'Nhận đồ trong hộp', 630, 6)
btnTabs = []
for _i, _x in enumerate((10, 120, 201, 282, 363, 444, 525, 606)):
    btnTabs.append(QtBind.createButton(gui, 'tab%d_clicked' % _i, TABS[_i], _x, 34))
lstSubs = QtBind.createList(gui, 10, 64, 150, 160)
lstGoods = QtBind.createList(gui, 170, 64, 585, 160)
lblQty = QtBind.createLabel(gui, 'Số lượng', 10, 235)
txtQty = QtBind.createLineEdit(gui, '1', 70, 232, 48, 22, True)
btnBuy = QtBind.createButton(gui, 'buy_clicked', 'Mua', 126, 230)
lblDeal = QtBind.createLabel(gui, _wide('Chọn món, nhập số lượng rồi bấm Mua', 460), 210, 235)
btnSure = QtBind.createButton(gui, 'sure_clicked', 'Xác nhận', 680, 230)
lstLog = QtBind.createList(gui, 10, 260, 745, 92)
lblVersion = QtBind.createLabel(gui, _wide('Phiên bản ' + version, 740), 10, 358)


def _order(what, number=0):
    with _lock:
        _flags['orders'].append((what, number))


def open_clicked():
    _order('open')


def buy_clicked():
    _order('buy')


def sure_clicked():
    _order('sure')


def take_clicked():
    _order('take')


def reset_clicked():
    _order('reset')


def _tab_click(number):
    return lambda: _order('tab', number)


for _i in range(len(TABS)):
    globals()['tab%d_clicked' % _i] = _tab_click(_i)


def _silk_text():
    return '?' if _shop.get('silk') is None else str(_shop['silk'])


def _show(widget, text):
    if _shown.get(widget) != text:
        _shown[widget] = text
        QtBind.setText(gui, widget, text)


def _show_tabs():
    for button, tab in zip(btnTabs, _shop['menu']):
        _show(button, tab[0])


def _subs():
    """Names in the list on the left: the sub tabs, on the first tab the groups of its page."""
    if _shop['tab'] == 0:
        return list(dict.fromkeys(row['group'] for row in _shop['rows']))
    return [sub for sub, _ in _shop['menu'][_shop['tab']][2]]


def _fill(widget, texts):
    QtBind.clear(gui, widget)
    for text in texts:
        QtBind.append(gui, widget, text)


def _show_subs():
    _fill(lstSubs, _subs())
    QtBind.setIndex(gui, lstSubs, _shop['sub'])


def _show_goods():
    goods = _shop['rows']
    if _shop['tab'] == 0:
        groups = _subs()
        goods = [row for row in goods if row['group'] == groups[_shop['sub']]] if _shop['sub'] < len(groups) else goods
    _shop['goods'] = goods
    _fill(lstGoods, ['%s  -  %s silk%s' % (row['name'], '?' if row['silk'] is None else row['silk'], '  (Rank %s)' % row['rank'] if row['rank'] else '')
                     for row in goods])


def _chosen():
    index = QtBind.currentIndex(gui, lstGoods)
    return _shop['goods'][index] if _shop and 0 <= index < len(_shop['goods']) else None


def _quantity():
    text = QtBind.text(gui, txtQty).strip()
    return int(text) if text.isdigit() and 1 <= int(text) <= MAX_QTY else 0


def _check_ready(now):
    """Another item or quantity, or too late: the price has to be looked at again."""
    if 'reset' in _ready:
        if now >= _ready['until']:
            _ready.clear()
    elif _ready:
        good = _chosen()
        if now >= _ready['until'] or not good or good['id'] != _ready['id'] or _quantity() != _ready['qty']:
            _ready.clear()


def _do(order, number):
    if _run:
        _say('Đang làm việc khác, chờ chút.')
        return
    if not _flags['who']:
        _say('Nhân vật chưa vào game.')
        return
    if order == 'open':
        _begin('ticket')
    elif order == 'take':
        _begin('box', page=1, tries=3, found=[], before=None)
    elif not _shop:
        _say('Bấm Mở cửa hàng trước.')
    elif order == 'tab':
        if number < len(_shop['menu']):
            _ready.clear()
            _begin('page', tab=number, sub=0, path=_shop['menu'][number][1])
    elif order == 'buy':
        good, qty = _chosen(), _quantity()
        if not good:
            _say('Chọn một món trong danh sách trước.')
        elif not qty:
            _say('Số lượng phải từ 1 tới %d.' % MAX_QTY)
        else:
            _ready.clear()
            _begin('before', good=good, qty=qty)
    elif order == 'reset':
        _ready.clear()
        _ready.update(reset=True, until=time.time() + CONFIRM)
    elif order == 'sure':
        _check_ready(time.time())
        if not _ready:
            _say('Chọn món rồi bấm Mua trước.')
            return
        if 'reset' in _ready:
            _ready.clear()
            _begin('reset')
            return
        deal, qty, before = _ready['deal'], _ready['qty'], _ready['before']
        _ready.clear()  # one click, one purchase
        _begin('pay', deal=deal, qty=qty, before=before, who=_flags['who'])


def _look_at_lists(now):
    """Another sub tab chosen: its goods."""
    if _shop and not _run:
        index = QtBind.currentIndex(gui, lstSubs)
        if index >= 0 and index != _shop['sub']:
            _ready.clear()
            if _shop['tab'] == 0:
                _shop['sub'] = index
                _show_goods()
            elif index < len(_subs()):
                _begin('page', tab=_shop['tab'], sub=index, path=_shop['menu'][_shop['tab']][2][index][1])
    _check_ready(now)


def _state_text():
    steps = {'ticket': 'Đang mở cửa hàng...', 'gate': 'Đang mở cửa hàng...', 'page': 'Đang đọc hàng...', 'before': 'Đang hỏi giá...',
             'confirm': 'Đang hỏi giá...', 'pay': 'Đang mua...', 'box': 'Đang mở hộp nhận vật phẩm...', 'take': 'Đang nhận đồ vào túi...',
             'reset': 'Đang reset giờ chơi...'}
    silk = 'Silk hiện có: %s' % _silk_text() if _shop else 'Chưa mở cửa hàng'
    if _run:
        return '%s   |   %s' % (silk, steps[_run['step']])
    if not _shop:
        return silk
    tab, subs = _shop['menu'][_shop['tab']][0], _subs()
    where = '%s > %s' % (tab, subs[_shop['sub']]) if _shop['sub'] < len(subs) else tab
    return '%s   |   %s: %d món' % (silk, where, len(_shop['goods']))


def _deal_text():
    if not _ready:
        return 'Chọn món, nhập số lượng rồi bấm Mua'
    if 'reset' in _ready:
        return 'Reset giờ chơi? Tốn %d silk, bạn đang có %s.' % (RESET_SILK, _silk_text())
    deal = _ready['deal']
    left = '' if deal['silk'] is None else ', còn %d' % (deal['silk'] - deal['total'])
    return 'Mua %s x%d = %d silk%s?' % (deal['name'], _ready['qty'], deal['total'], left)


def _show_lines():
    with _lock:
        lines = _lines[:]
        del _lines[:]
    for line in lines:
        QtBind.append(gui, lstLog, line)
        if len(QtBind.getItems(gui, lstLog)) > 200:
            QtBind.removeAt(gui, lstLog, 0)
        log('[%s] %s' % (name, line))
    if lines:
        QtBind.setIndex(gui, lstLog, len(QtBind.getItems(gui, lstLog)) - 1)  # the newest line in sight


# --------------------------------------------------------------------------------------------------------------------
# What Silkbot calls

def joined_game():
    _order('joined')


def disconnected():
    _order('lost')


def _close_shop():
    """The session belongs to one character that is in the game."""
    _ready.clear()
    _shop.clear()
    _fill(lstSubs, [])
    _fill(lstGoods, [])


def _who():
    char = get_character_data()
    return '%s/%s' % (char.get('server', ''), char['name']) if char and char.get('name') else ''


def event_loop():
    if not _turn.acquire(False):
        return
    try:
        _loop()
    finally:
        _turn.release()


def _loop():
    now = time.time()
    with _lock:
        orders = _flags['orders'][:]
        del _flags['orders'][:]
    for order, number in orders:
        if order in ('joined', 'lost'):
            _flags['who'] = ''
            if _run and _run['step'] not in ('pay', 'reset'):  # a purchase on its way is always followed to its answer
                _end(('Mất kết nối: đồ còn trong hộp nhận vật phẩm.' if _run['step'] in ('box', 'take') else 'Mất kết nối: dừng.') if order == 'lost' else '')
            if _shop:
                _close_shop()
        else:
            if not _flags['who']:
                _flags['who'] = _who()
            _do(order, number)
    if _run:
        _work(now)
    _look_at_lists(now)
    _show(lblState, _state_text())
    _show(lblDeal, _deal_text())
    if _shown.get('sure') != bool(_ready):
        _shown['sure'] = bool(_ready)
        QtBind.setEnabled(gui, btnSure, bool(_ready))
    _show(lblVersion, _version_text())
    _show_lines()


threading.Thread(target=_look_for_update, daemon=True).start()
log('[%s] v%s' % (name, version))

# ---- Silkbot: entry points for this plugin (phBot compatibility layer) ----
import phBot as _silkbot
_silkbot._silkbot_bridge(globals())
# silkbot-seal: k2 E5VwQuhAh4O2GrJU0lN7cmE9eAq4TERa1bLBJCYK1TMObXyY9zm1Uc8yaAFYxBAOaAh-bbR_E24VSqMhljL1KQ
