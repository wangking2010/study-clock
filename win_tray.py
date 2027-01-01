# 托盘图标、提示音与开机自启：仅使用 Python 标准库 + Win32 API。
import ctypes as c, ctypes.wintypes as w, io, math, struct, sys, threading, wave, array, os
from pathlib import Path

u = c.windll.user32
g = c.windll.gdi32
shell = c.windll.shell32
H = c.c_void_p
I = c.c_int
U = w.UINT

CALLBACK_MSG = 0x8001  # WM_APP + 1
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
NIIF_INFO, NIIF_NOSOUND = 0x1, 0x10
ACCENTS = {'学习': (0x66, 0xE9, 0xB2), '休息': (0xFF, 0xCF, 0x65), '空档': (0x98, 0xBF, 0xFF)}


class NOTIFYICONDATAW(c.Structure):
    _fields_ = [('cbSize', w.DWORD), ('hWnd', H), ('uID', U), ('uFlags', U), ('uCallbackMessage', U),
                ('hIcon', H), ('szTip', w.WCHAR * 128), ('dwState', w.DWORD), ('dwStateMask', w.DWORD),
                ('szInfo', w.WCHAR * 256), ('uTimeoutOrVersion', U), ('szInfoTitle', w.WCHAR * 64),
                ('dwInfoFlags', w.DWORD), ('guidItem', c.c_byte * 16), ('hBalloonIcon', H)]


class BITMAPINFOHEADER(c.Structure):
    _fields_ = [('biSize', w.DWORD), ('biWidth', w.LONG), ('biHeight', w.LONG), ('biPlanes', w.WORD),
                ('biBitCount', w.WORD), ('biCompression', w.DWORD), ('biSizeImage', w.DWORD),
                ('biXPelsPerMeter', w.LONG), ('biYPelsPerMeter', w.LONG), ('biClrUsed', w.DWORD), ('biClrImportant', w.DWORD)]


class BITMAPINFO(c.Structure):
    _fields_ = [('bmiHeader', BITMAPINFOHEADER), ('bmiColors', w.DWORD * 3)]


class ICONINFO(c.Structure):
    _fields_ = [('fIcon', w.BOOL), ('xHotspot', w.DWORD), ('yHotspot', w.DWORD), ('hbmMask', H), ('hbmColor', H)]


def _api(d, name, res, *args):
    fn = getattr(d, name); fn.restype = res; fn.argtypes = args; return fn

sn = _api(shell, 'Shell_NotifyIconW', w.BOOL, w.DWORD, c.POINTER(NOTIFYICONDATAW))
_create_dib = _api(g, 'CreateDIBSection', H, H, c.POINTER(BITMAPINFO), U, c.POINTER(c.c_void_p), H, w.DWORD)
_create_bitmap = _api(g, 'CreateBitmap', H, I, I, U, U, c.c_void_p)
_delete_object = _api(g, 'DeleteObject', I, H)
_create_icon = _api(u, 'CreateIconIndirect', H, c.POINTER(ICONINFO))
_destroy_icon = _api(u, 'DestroyIcon', w.BOOL, H)
_get_dc = _api(u, 'GetDC', H, H)
_release_dc = _api(u, 'ReleaseDC', I, H, H)
_get_metrics = _api(u, 'GetSystemMetrics', I, I)


def make_tray_icon(kind='空档', frac=None, size=None):
    """绘制抗锯齿托盘图标：外圈为进度环，中心圆点表示当前状态。frac=None 表示空档。"""
    s = int(size or max(16, _get_metrics(49)))
    accent = ACCENTS.get(kind, ACCENTS['空档'])
    if frac is not None:
        frac = max(0.0, min(1.0, frac))
    ss = 4
    r_ring, thick, r_dot = 0.80, 0.27, 0.21
    n = ss * ss
    buf = bytearray()
    two_pi = 2 * math.pi
    for py in range(s):
        for px in range(s):
            sa = sr = sg = sb = 0.0
            for oy in range(ss):
                y = (py + (oy + 0.5) / ss) / s * 2 - 1
                for ox in range(ss):
                    x = (px + (ox + 0.5) / ss) / s * 2 - 1
                    d = math.hypot(x, y)
                    if d <= r_dot:
                        cr, cg, cb, ca = accent[0], accent[1], accent[2], 150 if frac is None else 255
                    elif abs(d - r_ring) <= thick / 2:
                        if frac is None:
                            cr, cg, cb, ca = accent[0], accent[1], accent[2], 135
                        else:
                            ang = math.atan2(-y, x)
                            rel = (math.pi / 2 - ang) % two_pi
                            if rel <= frac * two_pi:
                                cr, cg, cb, ca = accent[0], accent[1], accent[2], 255
                            else:
                                cr, cg, cb, ca = 255, 255, 255, 54
                    else:
                        continue
                    k = ca / 255.0
                    sa += ca; sr += cr * k; sg += cg * k; sb += cb * k
            buf += bytes((int(round(sb / n)), int(round(sg / n)), int(round(sr / n)), int(round(sa / n))))
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = c.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = s; bmi.bmiHeader.biHeight = -s
    bmi.bmiHeader.biPlanes = 1; bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0; bmi.bmiHeader.biSizeImage = s * s * 4
    bits = c.c_void_p()
    hdc = _get_dc(None)
    hbmp = _create_dib(hdc, c.byref(bmi), 0, c.byref(bits), None, 0)
    _release_dc(None, hdc)
    if not hbmp: raise c.WinError()
    c.memmove(bits, bytes(buf), len(buf))
    mask = _create_bitmap(s, s, 1, 1, None)
    ii = ICONINFO(); ii.fIcon = 1; ii.xHotspot = 0; ii.yHotspot = 0; ii.hbmMask = mask; ii.hbmColor = hbmp
    hicon = _create_icon(c.byref(ii))
    _delete_object(hbmp); _delete_object(mask)
    if not hicon: raise c.WinError()
    return hicon


class Tray:
    def __init__(self, test=False):
        self.test = test; self.hwnd = None; self.added = False; self.hicon = None
        self.last = (None, None, None); self.uid = 1; self.tip = '学习钟'

    def _nid(self, flags):
        nid = NOTIFYICONDATAW(); nid.cbSize = c.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd; nid.uID = self.uid; nid.uFlags = flags
        return nid

    def add(self, hwnd, tip='学习钟'):
        if self.test: return False
        if self.added: return True
        self.hwnd = hwnd
        try:
            icon = make_tray_icon('空档', None)
        except Exception:
            return False
        nid = self._nid(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        nid.uCallbackMessage = CALLBACK_MSG; nid.hIcon = icon; nid.szTip = tip[:127]
        if not sn(NIM_ADD, c.byref(nid)):
            _destroy_icon(icon); return False
        self.added = True; self.hicon = icon; self.last = (tip, '空档', None)
        return True

    def update(self, tip, kind, frac):
        if self.test or not self.added: return
        pct = None if frac is None else int(round(max(0.0, min(1.0, frac)) * 100))
        tip = tip[:127]
        if (tip, kind, pct) == self.last: return
        need_icon = pct != self.last[2] or kind != self.last[1] or self.hicon is None
        icon = self.hicon
        if need_icon:
            try: icon = make_tray_icon(kind, frac)
            except Exception: return
        nid = self._nid(NIF_ICON | NIF_TIP)
        nid.hIcon = icon; nid.szTip = tip
        ok = bool(sn(NIM_MODIFY, c.byref(nid)))
        if need_icon:
            if ok:
                if self.hicon: _destroy_icon(self.hicon)
                self.hicon = icon
            else: _destroy_icon(icon)
        if ok: self.last = (tip, kind, pct)

    def notify(self, title, text, flags=NIIF_INFO | NIIF_NOSOUND):
        if self.test or not self.added: return False
        nid = self._nid(NIF_INFO)
        nid.szInfoTitle = title[:63]; nid.szInfo = text[:255]; nid.dwInfoFlags = flags
        try: return bool(sn(NIM_MODIFY, c.byref(nid)))
        except Exception: return False

    def remove(self):
        if self.added and self.hwnd:
            nid = self._nid(0)
            try: sn(NIM_DELETE, c.byref(nid))
            except Exception: pass
        self.added = False
        if self.hicon:
            try: _destroy_icon(self.hicon)
            except Exception: pass
            self.hicon = None
        self.last = (None, None, None)


# ---- 提示音：内存中合成柔和和弦，不附带任何音频文件 ----
_RATE = 22050
_SPECS = {
    'study': ([(659.25, 0.0, 0.34, 0.78), (880.0, 0.14, 0.34, 0.82), (1174.66, 0.28, 0.55, 0.86)], 0.95),
    'break': ([(783.99, 0.0, 0.40, 0.78), (587.33, 0.22, 0.42, 0.80), (440.0, 0.46, 0.58, 0.72)], 1.15),
    'pre': ([(987.77, 0.0, 0.22, 0.55), (987.77, 0.28, 0.26, 0.46)], 0.60),
}
_chimes = {}


def build_chime(kind):
    notes, total = _SPECS[kind]
    buf = [0.0] * int(_RATE * total)
    for freq, start, dur, amp in notes:
        s0 = int(start * _RATE); nn = min(int(dur * _RATE), len(buf) - s0)
        w = 2 * math.pi * freq
        for i in range(nn):
            t = i / _RATE
            env = min(1.0, t / 0.012) * math.exp(-3.6 * t / dur)
            buf[s0 + i] += amp * env * (math.sin(w * t) + 0.22 * math.sin(2 * w * t))
    peak = max(1e-6, max(abs(v) for v in buf)); k = 0.82 / peak
    pcm = array.array('h', (int(max(-1.0, min(1.0, v * k)) * 32767) for v in buf))
    out = io.BytesIO()
    with wave.open(out, 'wb') as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(_RATE); wv.writeframes(pcm.tobytes())
    return out.getvalue()


def chime_data(kind):
    if kind not in _chimes: _chimes[kind] = build_chime(kind)
    return _chimes[kind]


def _play(data):
    try:
        import winsound
        winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
    except Exception:
        try:
            import winsound
            winsound.MessageBeep()
        except Exception:
            pass


def play(kind='study', enabled=True, force=False):
    if not enabled and not force: return False
    try: data = chime_data(kind)
    except Exception: return False
    threading.Thread(target=_play, args=(data,), daemon=True).start()
    return True


# ---- 开机自启：写入当前用户 Run 注册表项 ----
RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
APP_NAME = 'StudyClock'


def autostart_command(script_path=None):
    if getattr(sys, 'frozen', False):
        return '"%s" --minimized' % sys.executable
    exe = sys.executable
    pyw = Path(exe).with_name('pythonw.exe')
    if pyw.exists(): exe = str(pyw)
    script = Path(script_path).resolve() if script_path else Path(__file__).resolve().with_name('clock.pyw')
    return '"%s" "%s" --minimized' % (exe, script)


def get_autostart():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_NAME)
        return True
    except OSError:
        return False


def set_autostart(enable, script_path=None):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enable:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, autostart_command(script_path))
        else:
            try: winreg.DeleteValue(k, APP_NAME)
            except FileNotFoundError: pass
    return enable
