# 学习钟内网网页服务：仅标准库，服务 plan.json / goals.json，供本机与局域网浏览器访问。
# 可独立运行（python web.py），也会被 clock.pyw 以线程方式内嵌启动。
import json, os, re, sys, threading, uuid, webbrowser
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan  # noqa: E402  复用校验/读写/时段匹配，保证网页与桌面端完全同一套规则

HERE = Path(__file__).resolve().parent
INDEX_FILE = HERE / 'web' / 'index.html'
WEB_PORT = int(os.environ.get('STUDYCLOCK_WEB_PORT', '8765'))
GOALS_FILE = plan.ROOT / 'goals.json'
_lock = threading.RLock()

# ---------------- 目标日（倒计时） ----------------

def goals_read():
    with _lock:
        try:
            data = json.loads(GOALS_FILE.read_text(encoding='utf-8-sig'))
            if isinstance(data, dict) and isinstance(data.get('goals'), list):
                return data['goals']
        except Exception:
            pass
        return []

def goals_write(items):
    with _lock:
        tmp = GOALS_FILE.with_suffix('.tmp')
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'goals': items}, f, ensure_ascii=False, indent=1)
        os.replace(tmp, GOALS_FILE)

DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')

def goals_add(name, date):
    name = (name or '').strip()[:40] or '目标日'
    if not DATE_RE.match(date or ''):
        raise ValueError('日期格式应为 YYYY-MM-DD')
    try: datetime.strptime(date, '%Y-%m-%d')
    except ValueError: raise ValueError('日期不存在：' + date)
    items = goals_read()
    item = {'id': uuid.uuid4().hex[:10], 'name': name, 'date': date,
            'created': datetime.now().date().isoformat()}
    items.append(item); goals_write(items); return item

def goals_delete(gid):
    items = [g for g in goals_read() if g.get('id') != gid]
    if len(items) == len(goals_read()): raise ValueError('没有找到这个目标日')
    goals_write(items)

# ---------------- 一句话排课（离线规则解析，不依赖 AI） ----------------

CN = {'零': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5,
      '六': 6, '七': 7, '八': 8, '九': 9}
def cn2int(s):
    if not s: return None
    if '十' in s:
        a, _, b = s.partition('十')
        hi = CN.get(a, 1) if a else 1
        lo = CN.get(b, 0) if b else 0
        return hi * 10 + lo
    if all(ch in CN for ch in s) and s:
        return int(''.join(str(CN[ch]) for ch in s))
    return None

def norm(text):
    table = str.maketrans('０１２３４５６７８９：', '0123456789:')
    return (text or '').translate(table).strip()

TIME_RE = re.compile(
    r'(今天|今晚|今日|明晚|明天|明日|后天)?\s*'
    r'(凌晨|清晨|早上|上午|中午|下午|傍晚|晚上)?\s*'
    r'(\d{1,2})(?:[点时]\s*(?:(\d{1,2})\s*分?|(半))?|:(\d{2}))')

def _abs_time(m):
    h = int(m.group(3)); mi = 0
    if m.group(6) is not None: mi = int(m.group(6))
    elif m.group(5) == '半': mi = 30
    elif m.group(4) is not None: mi = int(m.group(4))
    word = m.group(2) or ''
    if (word in ('下午', '傍晚', '晚上') or '晚' in (m.group(1) or '')) and h < 12: h += 12
    if not (0 <= h <= 23 and 0 <= mi <= 59): return None
    return h * 60 + mi

def _rel_date(m, today):
    w = m.group(1) or ''
    return today + timedelta(days={'明天': 1, '明日': 1, '明晚': 1, '后天': 2}.get(w, 0))

DUR_RES = [
    (re.compile(r'(\d+(?:\.\d+)?)\s*个?\s*小时(?:\s*(\d{1,2})\s*分钟?)?'),
     lambda m: int(float(m.group(1)) * 60) + (int(m.group(2)) if m.group(2) else 0)),
    (re.compile(r'([一二两三四五六七八九十]+)\s*个?\s*小时'),
     lambda m: cn2int(m.group(1)) * 60),
    (re.compile(r'(\d{1,3})\s*分钟?'), lambda m: int(m.group(1))),
    (re.compile(r'半\s*个?\s*小时'), lambda m: 30),
]
REST_RE = re.compile(r'休息|歇一?会|歇息|放松|玩|散步|运动|锻炼|跳绳|打游戏')
LEAD_RE = re.compile(r'^(先|再|然后|接着|最后|之后|首先|另外|继续|接着来|进行|安排|开始|来)+')
TRAIL_RE = re.compile(r'(一下|完毕|就行|即可|好了|吧|哦|啦|了)+$')
# 清理名称时，连同紧挨时长的动词一起去掉（如「学45分钟」），但保留「写作业」这类动宾名
CLEAN_DUR = [re.compile(r'(?:学习|复习|预习|练习|上课|来|花)?\s*(?:\d+(?:\.\d+)?\s*个?\s*小时(?:\s*\d{1,2}\s*分钟?)?)'),
             re.compile(r'(?:学习|复习|预习|练习|上课|来|花)?\s*(?:[一二两三四五六七八九十]+\s*个?\s*小时)'),
             re.compile(r'(?:学习|复习|预习|练习|上课|来|花)?\s*(?:\d{1,3}\s*分钟?)'),
             re.compile(r'(?:学习|复习|预习|练习|上课|来|花)?\s*(?:半\s*个?\s*小时)')]
DATE_WORDS_RE = re.compile(r'今天|今晚|今日|明晚|明天|明日|后天|凌晨|清晨|早上|上午|中午|下午|傍晚|晚上')

def _dur(seg):
    for rx, fn in DUR_RES:
        m = rx.search(seg)
        if m:
            v = fn(m)
            if v and 1 <= v <= 600: return v, m
    return None, None

def _clean(seg):
    s = seg
    for rx in CLEAN_DUR: s = rx.sub(' ', s)
    s = TIME_RE.sub(' ', s); s = DATE_WORDS_RE.sub(' ', s)
    s = re.sub(r'到|至|一直|为止|之间|从|起|每|开始|进行|安排', ' ', s)
    s = LEAD_RE.sub('', s.strip()); s = TRAIL_RE.sub('', s.strip())
    s = re.sub(r'\s+', '', s)
    s = re.sub(r'^[的与和跟再看先又又再]+\s*', '', s)
    if len(s) > 1 and s[0] == '学': s = s[1:]  # 「学数学」→「数学」
    return s.strip(' 　')

def parse_text(raw, now=None):
    """把一句中文排课解析为时段行。返回 {'date','rows','warnings','start'}，失败抛 ValueError。"""
    now = now or datetime.now()
    text = norm(raw)
    if not text: raise ValueError('请输入一句话描述你的安排')
    times = [(m.start(), _abs_time(m), m) for m in TIME_RE.finditer(text)]
    times = [(p, v, m) for p, v, m in times if v is not None]
    today = now.date()
    date = _rel_date(times[0][2], today) if times else today
    durations = [(_dur(seg)[0], seg) for seg in re.split(r'[，,。；;！！？?\n]+', text)]
    durations = [(v, s) for v, s in durations if v]
    warnings = []
    if len(times) >= 2 and not durations:
        s, e = times[0][1], times[1][1]
        if e <= s: raise ValueError('结束时间需要晚于开始时间')
        name = _clean(text) or '学习'
        return {'date': date.isoformat(), 'rows': [[plan.fmt_min(s), plan.fmt_min(e), '学习', name]],
                'warnings': warnings, 'start': plan.fmt_min(s)}
    start = times[0][1] if times else (now + timedelta(minutes=1)).replace(second=0, microsecond=0).hour * 60 \
        + (now + timedelta(minutes=1)).minute
    rows = []; t = start
    for seg in re.split(r'[，,。；;！！？?\n]+', text):
        seg = seg.strip()
        if not seg: continue
        v, _m = _dur(seg)
        if not v:
            if REST_RE.search(seg) or re.search(r'学|复习|作业|课|题|背|读|写|练', seg):
                warnings.append('「' + seg[:18] + '」没有识别到时长，已忽略')
            continue
        typ = '休息' if REST_RE.search(seg) else '学习'
        name = _clean(seg) or ('休息' if typ == '休息' else '学习')
        rows.append([plan.fmt_min(t), plan.fmt_min(t + v), typ, name[:20]])
        t += v
    if not rows:
        raise ValueError('没有识别到带时长的安排，试试「晚上8点开始，学45分钟数学，休息10分钟」')
    if t > 1440: raise ValueError('这些安排会超出 24:00，请缩短时长或提前开始时间')
    return {'date': date.isoformat(), 'rows': rows, 'warnings': warnings, 'start': plan.fmt_min(start)}

def apply_rows(date_iso, rows, mode='append'):
    """把时段行写入某个具体日期。append=追加并查重，replace=整体替换当天。"""
    if not DATE_RE.match(date_iso or ''): raise ValueError('日期格式应为 YYYY-MM-DD')
    d = datetime.strptime(date_iso, '%Y-%m-%d').date()
    new_rows = []
    for r in (rows or []):
        if not (isinstance(r, list) and len(r) == 4): raise ValueError('时段行格式应为 [开始, 结束, 类型, 名称]')
        s, e, t, n = r
        if not re.match(r'^\d{1,2}:\d{2}$', str(s)) or not re.match(r'^\d{1,2}:\d{2}$', str(e)):
            raise ValueError('时间格式应为 HH:MM')
        new_rows.append([str(s).zfill(5), str(e).zfill(5), t, str(n)[:20]])
    with _lock:
        data = plan.read(plan.FILE)
        current = [list(x) for x in plan.day(data, d)]
        if mode == 'replace':
            merged = sorted(new_rows)
        else:
            for nr in new_rows:
                for old in current:
                    if plan.minute(nr[0]) < plan.minute(old[1]) and plan.minute(old[0]) < plan.minute(nr[1]):
                        raise ValueError('与 ' + old[0] + '–' + old[1] + ' ' + old[3] + ' 重叠')
            merged = sorted(current + new_rows)
        data[d.isoformat()] = merged
        plan.validate(data)
        plan.save(data, plan.FILE)
    return {'date': date_iso, 'rows': merged}

# ---------------- HTTP 服务 ----------------

def jresp(h, code, obj):
    body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
    h.send_response(code)
    h.send_header('Content-Type', 'application/json; charset=utf-8')
    h.send_header('Content-Length', str(len(body)))
    h.send_header('Cache-Control', 'no-store')
    h.end_headers(); h.wfile.write(body)

def jbody(h):
    n = int(h.headers.get('Content-Length') or 0)
    if n <= 0 or n > 1 << 20: return {}
    try: return json.loads(h.rfile.read(n).decode('utf-8'))
    except Exception: return {}

def state_payload(now=None):
    now = now or datetime.now()
    data = plan.read(plan.FILE)
    cur, nxt = plan.state(data, now)
    rows = plan.day(data, now.date())
    left = int((cur[1] - now).total_seconds()) if cur else None

    def seg(s):
        return None if s is None else {'start': s[0].strftime('%H:%M'), 'end': s[1].strftime('%H:%M'),
                                       'type': s[2], 'name': s[3]}
    return {'now': now.strftime('%H:%M:%S'), 'date': now.date().isoformat(),
            'cur': seg(cur), 'nxt': seg(nxt), 'left': left, 'rows': [list(r) for r in rows]}

class Handler(BaseHTTPRequestHandler):
    server_version = 'StudyClockWeb/1.0'
    def log_message(self, *a): pass

    def do_GET(self):
        path = self.path.split('?')[0]
        try:
            if path in ('/', '/index.html'):
                try: body = INDEX_FILE.read_bytes()
                except Exception:
                    body = '<h1>缺少 web/index.html</h1>'.encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers(); self.wfile.write(body)
            elif path == '/api/state':
                jresp(self, 200, state_payload())
            elif path == '/api/day':
                from urllib.parse import urlparse, parse_qs
                q = parse_qs(urlparse(self.path).query)
                d = (q.get('date') or [''])[0]
                if not DATE_RE.match(d): raise ValueError('日期格式应为 YYYY-MM-DD')
                dd = datetime.strptime(d, '%Y-%m-%d').date()
                jresp(self, 200, {'date': d, 'rows': [list(r) for r in plan.day(plan.read(plan.FILE), dd)]})
            elif path == '/api/goals':
                jresp(self, 200, {'goals': goals_read()})
            else:
                jresp(self, 404, {'error': 'not found'})
        except Exception as e:
            jresp(self, 500, {'error': str(e) or '服务器错误'})

    def do_POST(self):
        path = self.path.split('?')[0]
        try:
            if path == '/api/parse':
                jresp(self, 200, parse_text(jbody(self).get('text', '')))
            elif path == '/api/apply':
                b = jbody(self)
                jresp(self, 200, apply_rows(b.get('date'), b.get('rows'),
                                            'replace' if b.get('mode') == 'replace' else 'append'))
            elif path == '/api/day':
                b = jbody(self)
                jresp(self, 200, apply_rows(b.get('date'), b.get('rows'), 'replace'))
            elif path == '/api/goals':
                b = jbody(self)
                jresp(self, 201, goals_add(b.get('name'), b.get('date')))
            else:
                jresp(self, 404, {'error': 'not found'})
        except (ValueError, Exception) as e:
            jresp(self, 400, {'error': str(e) or '请求无效'})

    def do_DELETE(self):
        path = self.path.split('?')[0]
        try:
            if path == '/api/goals':
                from urllib.parse import urlparse, parse_qs
                q = parse_qs(urlparse(self.path).query)
                goals_delete((q.get('id') or [''])[0])
                jresp(self, 200, {'ok': True})
            else:
                jresp(self, 404, {'error': 'not found'})
        except Exception as e:
            jresp(self, 400, {'error': str(e) or '请求无效'})

_server = None; _lock_start = threading.Lock()

def start(port=None):
    global _server
    with _lock_start:
        if _server: return True
        try:
            srv = ThreadingHTTPServer(('0.0.0.0', port or WEB_PORT), Handler)
        except OSError:
            return False
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': 0.5}, daemon=True).start()
        _server = srv; return True

def stop():
    global _server
    with _lock_start:
        if _server:
            try: _server.shutdown()
            except Exception: pass
            _server = None; return True
        return False

def running(): return _server is not None

def open_page(port=None):
    webbrowser.open('http://127.0.0.1:%d' % (port or WEB_PORT))

# ---------------- 自检 ----------------

def _selftest():
    global GOALS_FILE
    import shutil, tempfile
    tmp = Path(tempfile.mkdtemp(prefix='scweb_'))
    old_file, old_root = plan.FILE, plan.ROOT
    plan.FILE = tmp / 'plan.json'; plan.ROOT = tmp
    GOALS_FILE = tmp / 'goals.json'
    try:
        now = datetime(2027, 1, 1, 15, 0)
        r = parse_text('今晚8点开始，先学45分钟数学，休息10分钟，再学40分钟英语，最后学一小时物理', now)
        assert r['date'] == '2027-01-01', r
        assert r['rows'] == [['20:00', '20:45', '学习', '数学'], ['20:45', '20:55', '休息', '休息'],
                             ['20:55', '21:35', '学习', '英语'], ['21:35', '22:35', '学习', '物理']], r['rows']
        r = parse_text('明天上午9点到11点复习生物', now)
        assert r['date'] == '2027-01-02' and r['rows'] == [['09:00', '11:00', '学习', '复习生物']], r
        r = parse_text('下午3点半写作业半小时，然后休息15分钟', now)
        assert r['rows'] == [['15:30', '16:00', '学习', '写作业'], ['16:00', '16:15', '休息', '休息']], r
        r = parse_text('19:00 背英语单词20分钟，接着玩20分钟', now)
        assert r['rows'] == [['19:00', '19:20', '学习', '背英语单词'], ['19:20', '19:40', '休息', '玩']], r
        r = parse_text('两小时阅读', now)
        assert r['rows'][0][2] == '学习' and r['rows'][0][3] == '阅读' and \
            int((plan.minute(r['rows'][0][1]) - plan.minute(r['rows'][0][0]))) == 120, r
        try: parse_text('随便说点什么', now); assert False
        except ValueError: pass
        apply_rows('2027-01-01', [['10:00', '10:45', '学习', '数学']])
        out = apply_rows('2027-01-01', [['10:45', '11:00', '休息', '休息']])
        assert len(out['rows']) == 2
        try: apply_rows('2027-01-01', [['10:30', '11:30', '学习', '冲突']]); assert False
        except ValueError: pass
        g = goals_add('期末考试', '2027-06-24')
        assert goals_read() and g['date'] == '2027-06-24'
        goals_delete(g['id']); assert goals_read() == []
        print('web selftest OK')
    finally:
        plan.FILE, plan.ROOT = old_file, old_root
        GOALS_FILE = old_root / 'goals.json'
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    if '--selftest' in sys.argv: _selftest(); sys.exit(0)
    if start():
        print('学习钟网页已启动: http://127.0.0.1:%d （局域网可用本机 IP 访问）' % WEB_PORT)
        try: input('按回车停止服务...')
        except KeyboardInterrupt: pass
        stop()
    else:
        print('端口 %d 被占用，可能服务已在运行' % WEB_PORT); sys.exit(1)
