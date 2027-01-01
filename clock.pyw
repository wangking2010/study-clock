import ctypes as c, ctypes.wintypes as w, math, os, sys, traceback, time
from plan import *
from win_tray import Tray, play as play_chime, get_autostart, set_autostart, CALLBACK_MSG
u=c.windll.user32; g=c.windll.gdi32; k=c.windll.kernel32
H=c.c_void_p; I=c.c_int; L=c.c_ssize_t; S=c.c_wchar_p; R=w.RECT
Proc=c.WINFUNCTYPE(L,H,I,L,L)
class WC(c.Structure): _fields_=[('style',I),('proc',Proc),('extra',I),('more',I),('inst',H),('icon',H),('cursor',H),('bg',H),('menu',S),('name',S)]
class POINT(c.Structure): _fields_=[('x',c.c_long),('y',c.c_long)]
def api(d,name,r,*args):
    fn=getattr(d,name); fn.restype=r; fn.argtypes=args; return fn
for name,r,args in [('DefWindowProcW',L,[H,I,L,L]),('CreateWindowExW',H,[I,S,S,I,I,I,I,I,H,H,H,H]),('GetDC',H,[H]),('ReleaseDC',I,[H,H]),('FillRect',I,[H,H,H]),('DrawTextW',I,[H,S,I,H,I]),('LoadCursorW',H,[H,H]),('FindWindowW',H,[S,S]),('SendMessageW',L,[H,I,L,L]),('SetWindowPos',I,[H,H,I,I,I,I,I]),('InvalidateRect',I,[H,H,I]),('ValidateRect',I,[H,H]),('DestroyWindow',I,[H]),('SetTimer',H,[H,H,I,H]),('ShowWindow',I,[H,I]),('MessageBoxW',I,[H,S,S,I])]: api(u,name,r,*args)
for name,r,args in [('CreateSolidBrush',H,[I]),('DeleteObject',I,[H]),('CreateCompatibleDC',H,[H]),('CreateCompatibleBitmap',H,[H,I,I]),('SelectObject',H,[H,H]),('CreateFontW',H,[I]*13+[S]),('SetTextColor',I,[H,I]),('SetBkMode',I,[H,I]),('BitBlt',I,[H,I,I,I,I,H,I,I,I]),('DeleteDC',I,[H]),('CreateRoundRectRgn',H,[I]*6),('GetTextExtentPoint32W',I,[H,S,I,H])]: api(g,name,r,*args)
for name,r,args in [('SetFocus',H,[H]),('SetForegroundWindow',I,[H]),('EnableWindow',I,[H,I]),('IsWindow',I,[H]),('GetKeyState',c.c_short,[I]),('KillTimer',I,[H,H]),('OpenClipboard',I,[H]),('GetClipboardData',H,[w.UINT]),('CloseClipboard',I,[]),('RegisterHotKey',I,[H,I,w.UINT,w.UINT]),('UnregisterHotKey',I,[H,I]),('CreatePopupMenu',H,[]),('AppendMenuW',I,[H,w.UINT,c.c_size_t,S]),('TrackPopupMenu',I,[H,w.UINT,I,I,I,H,c.c_void_p]),('DestroyMenu',I,[H]),('GetCursorPos',I,[c.c_void_p]),('PostMessageW',I,[H,w.UINT,c.c_size_t,c.c_size_t]),('RegisterWindowMessageW',w.UINT,[S])]: api(u,name,r,*args)
api(k,'GlobalLock',H,H); api(k,'GlobalUnlock',I,H)
u.SetProcessDPIAware(); scale=u.GetDpiForSystem()/96 if hasattr(u,'GetDpiForSystem') else 1
def p(n): return round(n*scale)
W=p(286); BASE_H=p(176); MINI_H=p(44); height=BASE_H; compact=False; data={}; stamp=None; error=''
cls='StudyClockLocalV1'+os.environ.get('STUDYCLOCK_CLASS_SUFFIX','')  # 后缀仅供隔离测试使用
test='--test' in sys.argv
TASKBAR_MSG=u.RegisterWindowMessageW('TaskbarCreated')

# ---- 个人设置（保存在程序同目录 settings.json） ----
SETTINGS_FILE=ROOT/'settings.json'
DEFAULT_SETTINGS={'sound':True,'notify':True,'prealert':True,'close_to_tray':True,'web':True}
def load_settings():
    s=dict(DEFAULT_SETTINGS)
    try:
        raw=json.loads(SETTINGS_FILE.read_text(encoding='utf-8-sig'))
        if isinstance(raw,dict):
            for key in DEFAULT_SETTINGS:
                if isinstance(raw.get(key),bool): s[key]=raw[key]
    except Exception: pass
    return s
def save_settings():
    try:
        with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=ROOT,delete=False) as f: json.dump(settings,f,ensure_ascii=False,indent=2)
        os.replace(f.name,SETTINGS_FILE)
    except Exception: pass
settings=load_settings(); tray=Tray(test=test)
alerts_ready=False; last_key=None; prealert_key=None; first_hide_shown=False; last_error=''; registered_hotkeys=[]

def fmt_left(left):
    left=max(0,int(left))
    return '%02d:%02d'%(left//60,left%60) if left<3600 else '%d:%02d:%02d'%(left//3600,left//60%60,left%60)
def seg_key(cur):
    return None if cur is None else (cur[0].isoformat(),cur[1].isoformat(),cur[2],cur[3])
def sound(kind,force=False):
    return play_chime(kind,enabled=settings.get('sound',True) and not test,force=force and not test)
def show_balloon(title,text):
    if test or not tray.added or not settings.get('notify',True): return False
    return tray.notify(title,text)
def sync_alerts():
    global alerts_ready,last_key,prealert_key
    reload(); now=datetime.now(); cur,nxt=state(data,now)
    last_key=seg_key(cur); prealert_key=seg_key(cur) if cur and (cur[1]-now).total_seconds()<=60 else None; alerts_ready=True
def handle_alerts(cur,nxt,now):
    global alerts_ready,last_key,prealert_key
    key=seg_key(cur)
    if not alerts_ready:
        alerts_ready=True; last_key=key
        if cur and (cur[1]-now).total_seconds()<=60: prealert_key=key
        return
    if key!=last_key:
        last_key=key; prealert_key=None
        if key is not None:
            if cur[2]=='学习':
                sound('study'); show_balloon('开始学习 · '+cur[3],'本次学习至 '+cur[1].strftime('%H:%M')+'，共 %d 分钟'%max(1,int((cur[1]-cur[0]).total_seconds()//60)))
            else:
                sound('break'); show_balloon('该休息了 · '+cur[3],'休息至 '+cur[1].strftime('%H:%M')+'，共 %d 分钟'%max(1,int((cur[1]-cur[0]).total_seconds()//60)))
        else:
            sound('break')
            msg=('下一段 '+('今天 ' if nxt[0].date()==now.date() else nxt[0].strftime('%m/%d '))+nxt[0].strftime('%H:%M')+' '+nxt[3]) if nxt else '暂无后续安排，点击「＋计划」可继续添加。'
            show_balloon('本段结束 · 现在是空档',msg)
        return
    if cur is None: prealert_key=None; return
    if settings.get('prealert',True) and prealert_key!=key:
        total=(cur[1]-cur[0]).total_seconds(); left=(cur[1]-now).total_seconds()
        if total>=120 and 0<left<=60:
            prealert_key=key; sound('pre')
            show_balloon('还有 1 分钟','「'+cur[3]+'」即将结束，准备切换到'+('休息' if cur[2]=='学习' else '下一段')+'。')
def tick(h):
    reload(); now=datetime.now(); cur,nxt=state(data,now)
    handle_alerts(cur,nxt,now)
    if not test:
        if cur:
            total=(cur[1]-cur[0]).total_seconds(); left=max(0.0,(cur[1]-now).total_seconds())
            tip=cur[2]+' '+fmt_left(math.ceil(left))+' · '+cur[3]; kind=cur[2]; frac=1-left/total if total>0 else 0
        elif nxt:
            tip='空档 · 下一段 '+nxt[0].strftime('%H:%M')+' '+nxt[3]; kind='空档'; frac=None
        else: tip='学习钟 · 空档'; kind='空档'; frac=None
        tray.update(tip,kind,frac)

full=False
saved=R()
class Monitor(c.Structure):
    _fields_=[('size',w.DWORD),('bounds',R),('work',R),('flags',w.DWORD)]
api(u,'GetWindowRect',I,H,H); api(u,'MonitorFromWindow',H,H,I); api(u,'GetMonitorInfoW',I,H,H)
api(u,'SetWindowRgn',I,H,H,I)
def toggle_full(h):
    global full,W,height
    if not full:
        m=Monitor(); m.size=c.sizeof(m)
        if not u.GetWindowRect(h,c.byref(saved)) or not u.GetMonitorInfoW(u.MonitorFromWindow(h,2),c.byref(m)): return
        r=m.bounds
    else: r=saved
    full=not full
    W,height=r.right-r.left,r.bottom-r.top
    if full: u.SetWindowRgn(h,None,0)
    u.SetWindowPos(h,-1,r.left,r.top,W,height,16 if test else 0)
    if not full: shape(h)
    u.InvalidateRect(h,None,0)

def reload():
    global data,stamp,error
    if not FILE.exists():
        if data or error: data={}; stamp=None; error=''
        return
    try:
        sig=FILE.stat().st_mtime_ns
        if stamp!=sig: data=read(); stamp=sig; error=''
    except Exception: error='计划格式有误 · 点击计划查看'; stamp=None

def draw(h):
    reload(); now=datetime.now(); cur,nxt=state(data,now)
    t=cur[2] if cur else '空档'; accent={'学习':0xB2E966,'休息':0x65CFFF,'空档':0xFFBF98}[t]
    end=cur[1] if cur else nxt[0] if nxt else None
    left=math.ceil((end-now).total_seconds()) if end else None
    timer=('%02d:%02d'%(left//60,left%60) if left<3600 else '%d:%02d:%02d'%(left//3600,left//60%60,left%60)) if end else now.strftime('%H:%M:%S')
    label=cur[3] if cur else '距下次学习' if nxt and nxt[2]=='学习' else '距下次休息' if nxt else '等待安排'
    hint='下一段  '+('今天 ' if nxt[0].date()==now.date() else nxt[0].strftime('%m/%d '))+nxt[0].strftime('%H:%M')+'  '+nxt[3] if nxt else '之后暂无安排' if cur else '点击「＋计划」或「轮次」添加安排'
    if error: hint=error
    screen=u.GetDC(h); dc=g.CreateCompatibleDC(screen); bm=g.CreateCompatibleBitmap(screen,W,height); old=g.SelectObject(dc,bm); g.SetBkMode(dc,1)
    def box(x,y,a,b,color):
        brush=g.CreateSolidBrush(color); u.FillRect(dc,c.byref(R(p(x),p(y),p(a),p(b))),brush); g.DeleteObject(brush)
    def text(x,y,a,b,s,size=13,col=0xFAF8F4,bold=400,align=0,face='Microsoft YaHei UI'):
        f=g.CreateFontW(-p(size),0,0,0,bold,0,0,0,1,0,0,5,0,face); prev=g.SelectObject(dc,f); g.SetTextColor(dc,col)
        u.DrawTextW(dc,s,-1,c.byref(R(p(x),p(y),p(a),p(b))),0x8824|align); g.SelectObject(dc,prev); g.DeleteObject(f)
    box(0,0,286,176,0x30241C); box(0,0,4,176,accent); muted=0xC9B4A1
    if full:
        a,b=W/scale,height/scale; unit=min(a/1000,b/650)
        box(0,0,a,b,0x30241C)
        text(28,14,a-372,62,now.strftime('%Y.%m.%d     %H:%M:%S'),17,muted,500,0,'Consolas')
        box(a-364,16,a-280,60,0x514337); text(a-364,16,a-280,60,'轮次',15,accent,500,1)
        box(a-272,16,a-174,60,0x514337); text(a-272,16,a-174,60,'＋计划',15,accent,500,1)
        box(a-166,16,a-20,60,0x514337); text(a-166,16,a-20,60,'退出全屏   Esc',15,0xFFFFFF,500,1)
        title=t if not cur or label==t else t+'   ·   '+label
        text(a*.08,b*.18,a*.92,b*.30,title,34*unit,accent,600,1)
        text(0,b*.30,a,b*.61,timer,min(183*unit,a*1.4/len(timer)),0xFFFFFF,700,1,'Consolas')
        caption=cur[0].strftime('%H:%M')+'   —   '+cur[1].strftime('%H:%M') if cur else label
        text(0,b*.59,a,b*.68,caption,23*unit,muted,400,1)
        if cur:
            box(a*.23,b*.72,a*.77,b*.72+5*unit,0x514337)
            box(a*.23,b*.72,a*(.23+.54*(now-cur[0])/(cur[1]-cur[0])),b*.72+5*unit,accent)
        text(a*.07,b*.77,a*.93,b*.87,hint,19*unit,muted,400,1)
        x0=a/2-210; y0=b-56
        for label,dx,en in (('顺延 +5',0,bool(cur)),('跳过',144,bool(cur)),('提前休息',288,bool(cur and cur[2]=='学习'))):
            col=accent if en else 0x8A7564
            box(x0+dx,y0,x0+dx+132,y0+36,0x514337 if en else 0x3D3027)
            text(x0+dx,y0,x0+dx+132,y0+36,label,15,col,500 if en else 400,1)
    elif compact:
        text(14,0,53,44,t,15,accent,700); text(56,0,146,44,timer,18,0xFFFFFF,600,1,'Consolas'); text(150,0,179,44,label,12,muted)
    else:
        text(16,6,62,36,t,17,accent,700); text(64,6,128,36,now.strftime('%H:%M:%S' if end else '%m/%d'),13,muted,400,0,'Consolas'); text(132,6,177,36,'＋计划',13,accent,500,1)
        text(15,36,173,87,timer,31 if len(timer)>6 else 40,0xFFFFFF,700,0,'Consolas'); text(174,36,270,87,label,15,accent,600,2)
        box(16,93,270,97,0x514337)
        if cur: box(16,93,16+254*(now-cur[0])/(cur[1]-cur[0]),97,accent)
        text(16,103,271,132,hint,13,muted)
        box(16,134,270,135,0x3D3027)
        for label,x0,x1,en in (('轮次',16,72,True),('顺延 +5',78,146,bool(cur)),('跳过',152,208,bool(cur)),('提前休息',214,270,bool(cur and cur[2]=='学习'))):
            box(x0,141,x1,169,0x46372C if en else 0x392C24)
            text(x0,141,x1,169,label,12,accent if en else 0x8A7564,600 if en else 400,1)
    if not full:
        text(181,4,222,38,'全屏',13,accent,500,1)
        text(222,4,251,38,'＋' if compact else '−',18,muted,400,1); text(251,4,281,38,'×',19,muted,400,1)
    g.BitBlt(screen,0,0,W,height,dc,0,0,0xCC0020); g.SelectObject(dc,old); g.DeleteObject(bm); g.DeleteDC(dc); u.ReleaseDC(h,screen); u.ValidateRect(h,None)

def shape(h):
    api(u,'SetWindowRgn',I,H,H,I)(h,g.CreateRoundRectRgn(0,0,W+1,height+1,p(24),p(24)),1)

# 手动计划面板：使用与主窗口一致的绘制方式，不依赖 AI 或系统输入框。
editor=None; edit_owner=None; edit_values=[]; edit_focus=0; edit_kind='休息'; edit_error=''
edit_cls='StudyClockEditorV2'; EW=p(348); EH=p(390)
edit_fields=[(28,140,160,174),(28,204,162,238),(178,204,312,238),(28,268,320,302)]

def format_value(s,idx):
    if idx==0:
        d=''.join(ch for ch in s if ch.isdigit())[:8]
        return d[:4]+('-'+d[4:6] if len(d)>4 else '')+('-'+d[6:] if len(d)>6 else '')
    if idx in (1,2):
        d=''.join(ch for ch in s if ch.isdigit())[:4]
        return d[:2]+(':'+d[2:] if len(d)>2 else '')
    return ''.join(s.splitlines())[:40]

def draw_editor(h):
    screen=u.GetDC(h); dc=g.CreateCompatibleDC(screen); bm=g.CreateCompatibleBitmap(screen,EW,EH); old=g.SelectObject(dc,bm); g.SetBkMode(dc,1)
    accent={'学习':0xB2E966,'休息':0x65CFFF}[edit_kind]; muted=0xC9B4A1
    def box(x,y,a,b,color):
        brush=g.CreateSolidBrush(color); u.FillRect(dc,c.byref(R(p(x),p(y),p(a),p(b))),brush); g.DeleteObject(brush)
    def font(size,bold=400,face='Microsoft YaHei UI'):
        return g.CreateFontW(-p(size),0,0,0,bold,0,0,0,1,0,0,5,0,face)
    def text(x,y,a,b,s,size=13,col=0xFAF8F4,bold=400,align=0,face='Microsoft YaHei UI'):
        f=font(size,bold,face); prev=g.SelectObject(dc,f); g.SetTextColor(dc,col)
        u.DrawTextW(dc,s,-1,c.byref(R(p(x),p(y),p(a),p(b))),0x8824|align); g.SelectObject(dc,prev); g.DeleteObject(f)
    def measure(s,size=16,face='Microsoft YaHei UI'):
        f=font(size,400,face); prev=g.SelectObject(dc,f); z=w.SIZE(); g.GetTextExtentPoint32W(dc,s,len(s),c.byref(z)); g.SelectObject(dc,prev); g.DeleteObject(f); return z.cx/scale
    box(0,0,348,390,0x30241C); box(0,0,4,390,accent)
    text(24,14,292,48,'添加计划',20,0xFFFFFF,600)
    text(24,48,292,70,'手动设置学习或休息时间',12,muted)
    text(306,16,332,46,'×',19,muted,400,1)
    for x,label in ((28,'休息'),(178,'学习')):
        selected=edit_kind==label; box(x,78,x+134,112,accent if selected else 0x514337)
        text(x,78,x+134,112,label,15,0x30241C if selected else 0xFAF8F4,600,1)
    text(28,116,160,136,'日期',12,muted); text(28,180,162,200,'开始时间',12,muted); text(178,180,312,200,'结束时间',12,muted)
    text(28,244,320,264,'名称（可留空）',12,muted)
    labels=['YYYY-MM-DD','HH:MM','HH:MM','学习 / 休息']
    for i,(x,y,a,b) in enumerate(edit_fields):
        focused=edit_focus==i; box(x,y,a,b,0x46372C)
        brush=g.CreateSolidBrush(accent if focused else 0x66503F); u.FillRect(dc,c.byref(R(p(x),p(y),p(a),p(y+1))),brush); u.FillRect(dc,c.byref(R(p(x),p(b-1),p(a),p(b))),brush); g.DeleteObject(brush)
        val=edit_values[i] if i<len(edit_values) else ''
        face='Consolas' if i<3 else 'Microsoft YaHei UI'
        text(x+8,y+2,a-8,b-2,val,16,0xFAF8F4,400,0,face)
        if focused and int(time.monotonic()*2)%2==0:
            cx=min(a-10,x+10+measure(val,16,face)); box(cx,y+7,cx+1,b-7,accent)
    if edit_error: text(28,306,320,330,edit_error,12,0xFF9B8D)
    box(28,336,226,372,accent); text(28,336,226,372,'保存计划',15,0x30241C,600,1)
    box(238,336,320,372,0x514337); text(238,336,320,372,'取消',15,0xFAF8F4,500,1)
    g.BitBlt(screen,0,0,EW,EH,dc,0,0,0xCC0020); g.SelectObject(dc,old); g.DeleteObject(bm); g.DeleteDC(dc); u.ReleaseDC(h,screen); u.ValidateRect(h,None)

def open_editor(owner):
    global editor,edit_owner,edit_values,edit_focus,edit_kind,edit_error
    if editor:
        u.SetForegroundWindow(editor); u.SetFocus(editor); return
    if rounds_win and u.IsWindow(rounds_win):
        u.SetForegroundWindow(rounds_win); u.SetFocus(rounds_win); return
    now=datetime.now(); start=(now+timedelta(minutes=1)).replace(second=0,microsecond=0)
    edit_values=[now.strftime('%Y-%m-%d'),start.strftime('%H:%M'),(start+timedelta(minutes=15)).strftime('%H:%M'),'休息']
    edit_focus=1; edit_kind='休息'; edit_error=''; edit_owner=owner
    r=R(); u.GetWindowRect(owner,c.byref(r)); x=r.left+(r.right-r.left-EW)//2; y=r.top+(r.bottom-r.top-EH)//2
    editor=u.CreateWindowExW(0x88,edit_cls+('Test' if test else ''),'添加计划',0x80000000,max(0,x),max(0,y),EW,EH,None,None,api(k,'GetModuleHandleW',H,S)(None),None)
    if not editor: edit_owner=None; return
    u.SetWindowRgn(editor,g.CreateRoundRectRgn(0,0,EW+1,EH+1,p(24),p(24)),1)
    u.EnableWindow(owner,0); u.ShowWindow(editor,4); u.SetFocus(editor); u.SetTimer(editor,1,500,None); u.InvalidateRect(editor,None,0)

def editor_save():
    global edit_error
    if not editor: return
    try:
        try: d=date.fromisoformat(edit_values[0])
        except Exception: raise ValueError('日期格式应为 YYYY-MM-DD')
        try: a,b=edit_values[1],edit_values[2]; minute(a); minute(b)
        except Exception: raise ValueError('时间格式应为 HH:MM')
        if minute(a)>=minute(b): raise ValueError('结束时间须晚于开始时间')
        title=edit_values[3].strip() or edit_kind
        current=read(); rows=[list(r) for r in day(current,d)]
        for old in rows:
            if minute(a)<minute(old[1]) and minute(old[0])<minute(b): raise ValueError('与 '+old[0]+'–'+old[1]+' '+old[3]+' 重叠')
        rows.append([a,b,edit_kind,title]); rows.sort(); current[d.isoformat()]=rows; save(current); reload(); sync_alerts(); u.DestroyWindow(editor)
    except Exception as e:
        edit_error=str(e) if str(e) else '保存失败，请检查计划'; u.InvalidateRect(editor,None,0)

def editor_key(h,wp,lp):
    global edit_focus,edit_values,edit_error
    ctrl=bool(u.GetKeyState(0x11)&0x8000); shift=bool(u.GetKeyState(0x10)&0x8000)
    if wp==27: u.DestroyWindow(h); return
    if wp in (9,38,40):
        delta=-1 if shift else 1
        if wp==38: delta=-1
        if wp==40: delta=1
        edit_focus=(edit_focus+delta)%4; u.InvalidateRect(h,None,0); return
    if wp==13: editor_save(); return
    if wp==8:
        edit_values[edit_focus]=format_value(edit_values[edit_focus][:-1],edit_focus); edit_error=''; u.InvalidateRect(h,None,0); return
    if wp==46:
        edit_values[edit_focus]=''; edit_error=''; u.InvalidateRect(h,None,0); return
    if ctrl and wp==86 and u.OpenClipboard(h):
        try:
            handle=u.GetClipboardData(13)
            if handle:
                ptr=k.GlobalLock(handle)
                if ptr:
                    try: s=c.wstring_at(ptr).split('\x00')[0]
                    finally: k.GlobalUnlock(handle)
                    edit_values[edit_focus]=format_value(s,edit_focus); edit_error=''
        finally: u.CloseClipboard()
        u.InvalidateRect(h,None,0)

@Proc
def edit_proc(h,msg,wp,lp):
    global edit_focus,edit_kind,edit_values,editor,edit_owner
    try:
        if msg==15: draw_editor(h); return 0
        if msg==20: return 1
        if msg==275: u.InvalidateRect(h,None,0); return 0
        if msg==7 or msg==8: u.InvalidateRect(h,None,0)
        if msg==513:
            x=(lp&65535)/scale; y=(lp>>16&65535)/scale
            if 306<=x<=332 and 16<=y<=46: u.DestroyWindow(h); return 0
            if 28<=x<=162 and 78<=y<=112: edit_kind='休息'
            elif 178<=x<=312 and 78<=y<=112: edit_kind='学习'
            else: edit_kind=edit_kind
            if 78<=y<=112:
                if not edit_values[3] or edit_values[3] in ('学习','休息'): edit_values[3]=edit_kind
                u.InvalidateRect(h,None,0); return 0
            for i,(a,b,cc,dd) in enumerate(edit_fields):
                if a<=x<=cc and b<=y<=dd: edit_focus=i; u.SetFocus(h); u.InvalidateRect(h,None,0); return 0
            if 28<=x<=226 and 336<=y<=372: editor_save(); return 0
            if 238<=x<=320 and 336<=y<=372: u.DestroyWindow(h); return 0
            return 0
        if msg==256: editor_key(h,wp,lp); return 0
        if msg==258 and wp>=32:
            ch=chr(wp)
            if edit_focus==3 or ch.isdigit():
                edit_values[edit_focus]=format_value(edit_values[edit_focus]+ch,edit_focus); edit_error=''; u.InvalidateRect(h,None,0)
            return 0
        if msg==16: u.DestroyWindow(h); return 0
        if msg==2:
            u.KillTimer(h,1); editor=None
            if edit_owner and u.IsWindow(edit_owner):
                u.EnableWindow(edit_owner,1); u.SetForegroundWindow(edit_owner); u.SetFocus(edit_owner)
            edit_owner=None; return 0
    except Exception:
        traceback.print_exc(); u.ValidateRect(h,None)
        if test: u.PostQuitMessage(1)
        return 0
    return u.DefWindowProcW(h,msg,wp,lp)

# 生成学习轮次面板：学习 X 分钟 + 休息 Y 分钟 × N 轮，与主窗口同一套自绘风格。
rounds_win=None; rounds_owner=None; rounds_values=[]; rounds_focus=0; rounds_error=''
rounds_cls='StudyClockRoundsV1'; RW=p(348); RH=p(408)
round_fields=[(28,104,320,138),(28,172,162,206),(178,172,312,206),(28,240,162,274),(178,240,312,274)]

def format_round_value(s,idx):
    if idx==0: return ''.join(ch for ch in s if ch.isprintable() and ch not in '\r\n\t')[:40]
    if idx in (1,2): return ''.join(ch for ch in s if ch.isdigit())[:3]
    if idx==3: return ''.join(ch for ch in s if ch.isdigit())[:2]
    d=''.join(ch for ch in s if ch.isdigit())[:4]
    return d[:2]+(':'+d[2:] if len(d)>2 else '')

def round_preview():
    try:
        if ':' not in rounds_values[4]: return '填写时长与开始时间后显示结束时间'
        st=minute(rounds_values[4]); a=int(rounds_values[1]); b=int(rounds_values[2]); n=int(rounds_values[3])
        if not (1<=a<=600 and 1<=b<=600 and 1<=n<=12): return '学习/休息 1–600 分钟，轮数 1–12'
        end=st+a*n+b*(n-1)
        if end>1440: return '这些轮次会超出今天 24:00'
        return '今天 %s 开始，共 %d 轮，%s 结束'%(rounds_values[4],n,fmt_min(end))
    except Exception:
        return '填写时长与开始时间后显示结束时间'

def draw_rounds(h):
    screen=u.GetDC(h); dc=g.CreateCompatibleDC(screen); bm=g.CreateCompatibleBitmap(screen,RW,RH); old=g.SelectObject(dc,bm); g.SetBkMode(dc,1)
    accent=0xB2E966; muted=0xC9B4A1
    def box(x,y,a,b,color):
        brush=g.CreateSolidBrush(color); u.FillRect(dc,c.byref(R(p(x),p(y),p(a),p(b))),brush); g.DeleteObject(brush)
    def font(size,bold=400,face='Microsoft YaHei UI'):
        return g.CreateFontW(-p(size),0,0,0,bold,0,0,0,1,0,0,5,0,face)
    def text(x,y,a,b,s,size=13,col=0xFAF8F4,bold=400,align=0,face='Microsoft YaHei UI'):
        f=font(size,bold,face); prev=g.SelectObject(dc,f); g.SetTextColor(dc,col)
        u.DrawTextW(dc,s,-1,c.byref(R(p(x),p(y),p(a),p(b))),0x8824|align); g.SelectObject(dc,prev); g.DeleteObject(f)
    def measure(s,size=16,face='Microsoft YaHei UI'):
        f=font(size,400,face); prev=g.SelectObject(dc,f); z=w.SIZE(); g.GetTextExtentPoint32W(dc,s,len(s),c.byref(z)); g.SelectObject(dc,prev); g.DeleteObject(f); return z.cx/scale
    box(0,0,348,408,0x30241C); box(0,0,4,408,accent)
    text(24,14,292,48,'生成学习轮次',20,0xFFFFFF,600)
    text(24,48,300,70,'学习 + 休息自动交替，最后一轮后不加休息',12,muted)
    text(306,16,332,46,'×',19,muted,400,1)
    for x,y,a,b,label in ((28,82,320,102,'名称（可留空）'),(28,150,162,170,'学习时长（分钟）'),(178,150,312,170,'休息时长（分钟）'),(28,218,162,238,'轮数'),(178,218,312,238,'开始时间')):
        text(x,y,a,b,label,12,muted)
    for i,(x,y,a,b) in enumerate(round_fields):
        focused=rounds_focus==i; box(x,y,a,b,0x46372C)
        brush=g.CreateSolidBrush(accent if focused else 0x66503F); u.FillRect(dc,c.byref(R(p(x),p(y),p(a),p(y+1))),brush); u.FillRect(dc,c.byref(R(p(x),p(b-1),p(a),p(b))),brush); g.DeleteObject(brush)
        val=rounds_values[i] if i<len(rounds_values) else ''
        face='Microsoft YaHei UI' if i==0 else 'Consolas'
        text(x+8,y+2,a-8,b-2,val,16,0xFAF8F4,400,0,face)
        if focused and int(time.monotonic()*2)%2==0:
            cx=min(a-10,x+10+measure(val,16,face)); box(cx,y+7,cx+1,b-7,accent)
    pv=round_preview(); text(28,282,320,304,pv,12,accent if '结束' in pv else muted)
    if rounds_error: text(28,306,320,330,rounds_error,12,0xFF9B8D)
    box(28,340,226,376,accent); text(28,340,226,376,'生成并保存',15,0x30241C,600,1)
    box(238,340,320,376,0x514337); text(238,340,320,376,'取消',15,0xFAF8F4,500,1)
    g.BitBlt(screen,0,0,RW,RH,dc,0,0,0xCC0020); g.SelectObject(dc,old); g.DeleteObject(bm); g.DeleteDC(dc); u.ReleaseDC(h,screen); u.ValidateRect(h,None)

def open_rounds(owner):
    global rounds_win,rounds_owner,rounds_values,rounds_focus,rounds_error
    if rounds_win:
        u.SetForegroundWindow(rounds_win); u.SetFocus(rounds_win); return
    if editor and u.IsWindow(editor):
        u.SetForegroundWindow(editor); u.SetFocus(editor); return
    now=datetime.now(); start=(now+timedelta(minutes=1)).replace(second=0,microsecond=0)
    rounds_values=['学习','40','15','3',start.strftime('%H:%M')]
    rounds_focus=0; rounds_error=''; rounds_owner=owner
    r=R(); u.GetWindowRect(owner,c.byref(r)); x=r.left+(r.right-r.left-RW)//2; y=r.top+(r.bottom-r.top-RH)//2
    area=R(); u.SystemParametersInfoW(48,0,c.byref(area),0)
    x=max(area.left,min(x,area.right-RW)); y=max(area.top,min(y,area.bottom-RH))
    rounds_win=u.CreateWindowExW(0x88,rounds_cls+('Test' if test else ''),'生成学习轮次',0x80000000,x,y,RW,RH,None,None,api(k,'GetModuleHandleW',H,S)(None),None)
    if not rounds_win: rounds_owner=None; return
    u.SetWindowRgn(rounds_win,g.CreateRoundRectRgn(0,0,RW+1,RH+1,p(24),p(24)),1)
    u.EnableWindow(owner,0); u.ShowWindow(rounds_win,4); u.SetFocus(rounds_win); u.SetTimer(rounds_win,1,500,None); u.InvalidateRect(rounds_win,None,0)

def rounds_save():
    global rounds_error
    if not rounds_win: return
    try:
        name=rounds_values[0].strip() or '学习'
        def number(i,label,lo,hi):
            s=rounds_values[i].strip()
            if not s.isdigit(): raise ValueError(label+'请填写数字')
            v=int(s)
            if not lo<=v<=hi: raise ValueError('%s须为 %d–%d'%(label,lo,hi))
            return v
        study=number(1,'学习时长',1,600); rest=number(2,'休息时长',1,600); count=number(3,'轮数',1,12)
        try: start=minute(rounds_values[4])
        except Exception: raise ValueError('开始时间格式应为 HH:MM')
        if start>=1440: raise ValueError('开始时间应早于 24:00')
        new_rows=make_rounds(name,study,rest,count,start)
        current=read(); d=datetime.now().date(); rows=[list(r) for r in day(current,d)]
        for nr in new_rows:
            for old in rows:
                if minute(nr[0])<minute(old[1]) and minute(old[0])<minute(nr[1]): raise ValueError('与 '+old[0]+'–'+old[1]+' '+old[3]+' 重叠')
        rows.extend(new_rows); rows.sort(); current[d.isoformat()]=rows
        save(current); reload(); sync_alerts(); u.DestroyWindow(rounds_win)
    except Exception as e:
        rounds_error=str(e) if str(e) else '生成失败，请检查输入'; u.InvalidateRect(rounds_win,None,0)

def rounds_key(h,wp,lp):
    global rounds_focus,rounds_values,rounds_error
    ctrl=bool(u.GetKeyState(0x11)&0x8000); shift=bool(u.GetKeyState(0x10)&0x8000)
    if wp==27: u.DestroyWindow(h); return
    if wp in (9,38,40):
        delta=-1 if shift else 1
        if wp==38: delta=-1
        if wp==40: delta=1
        rounds_focus=(rounds_focus+delta)%5; u.InvalidateRect(h,None,0); return
    if wp==13: rounds_save(); return
    if wp==8:
        rounds_values[rounds_focus]=format_round_value(rounds_values[rounds_focus][:-1],rounds_focus); rounds_error=''; u.InvalidateRect(h,None,0); return
    if wp==46:
        rounds_values[rounds_focus]=''; rounds_error=''; u.InvalidateRect(h,None,0); return
    if ctrl and wp==86 and u.OpenClipboard(h):
        try:
            handle=u.GetClipboardData(13)
            if handle:
                ptr=k.GlobalLock(handle)
                if ptr:
                    try: s=c.wstring_at(ptr).split('\x00')[0]
                    finally: k.GlobalUnlock(handle)
                    rounds_values[rounds_focus]=format_round_value(s,rounds_focus); rounds_error=''
        finally: u.CloseClipboard()
        u.InvalidateRect(h,None,0)

@Proc
def rounds_proc(h,msg,wp,lp):
    global rounds_focus,rounds_values,rounds_win,rounds_owner,rounds_error
    try:
        if msg==15: draw_rounds(h); return 0
        if msg==20: return 1
        if msg==275: u.InvalidateRect(h,None,0); return 0
        if msg==7 or msg==8: u.InvalidateRect(h,None,0)
        if msg==513:
            x=(lp&65535)/scale; y=(lp>>16&65535)/scale
            if 306<=x<=332 and 16<=y<=46: u.DestroyWindow(h); return 0
            for i,(a,b,cc,dd) in enumerate(round_fields):
                if a<=x<=cc and b<=y<=dd: rounds_focus=i; u.SetFocus(h); u.InvalidateRect(h,None,0); return 0
            if 28<=x<=226 and 340<=y<=376: rounds_save(); return 0
            if 238<=x<=320 and 340<=y<=376: u.DestroyWindow(h); return 0
            return 0
        if msg==256: rounds_key(h,wp,lp); return 0
        if msg==258 and wp>=32:
            ch=chr(wp)
            if rounds_focus==0 or ch.isdigit():
                rounds_values[rounds_focus]=format_round_value(rounds_values[rounds_focus]+ch,rounds_focus); rounds_error=''; u.InvalidateRect(h,None,0)
            return 0
        if msg==16: u.DestroyWindow(h); return 0
        if msg==2:
            u.KillTimer(h,1); rounds_win=None
            if rounds_owner and u.IsWindow(rounds_owner):
                u.EnableWindow(rounds_owner,1); u.SetForegroundWindow(rounds_owner); u.SetFocus(rounds_owner)
            rounds_owner=None; return 0
    except Exception:
        traceback.print_exc(); u.ValidateRect(h,None)
        if test: u.PostQuitMessage(1)
        return 0
    return u.DefWindowProcW(h,msg,wp,lp)

# ---- 快调、显隐、托盘菜单与全局快捷键 ----
def report_error(h,msg):
    global last_error
    last_error=msg
    if not test: u.MessageBoxW(h,msg,'学习钟',0x40)

def after_change(h):
    reload(); sync_alerts(); tick(h)
    if u.IsWindowVisible(h): u.InvalidateRect(h,None,0)

def action_extend(h):
    try:
        current=read(); extend_current(current,datetime.now(),5); save(current)
    except Exception as e: report_error(h,str(e) or '顺延失败'); return False
    after_change(h); return True

def action_skip(h):
    try:
        current=read(); skip_current(current,datetime.now()); save(current)
    except Exception as e: report_error(h,str(e) or '跳过失败'); return False
    after_change(h); return True

def action_rest(h):
    try:
        current=read(); rest_early(current,datetime.now(),15); save(current)
    except Exception as e: report_error(h,str(e) or '提前休息失败'); return False
    after_change(h); return True

def show_window(h):
    u.ShowWindow(h,4); u.SetForegroundWindow(h); u.SetFocus(h); u.InvalidateRect(h,None,0)

def hide_window(h):
    if (editor and u.IsWindow(editor)) or (rounds_win and u.IsWindow(rounds_win)): return False
    u.ShowWindow(h,0); return True

def toggle_visible(h):
    if u.IsWindowVisible(h): hide_window(h)
    else: show_window(h)

def close_action(h):
    global first_hide_shown
    if settings.get('close_to_tray',True) and tray.added:
        if not hide_window(h): return
        if not first_hide_shown:
            first_hide_shown=True
            show_balloon('学习钟仍在运行','已收起到系统托盘。左键单击托盘图标恢复窗口，右键可退出。')
    else: u.DestroyWindow(h)

def menu_command(h,cmd):
    global settings
    if cmd==100: toggle_visible(h); return
    if cmd==101: action_extend(h); return
    if cmd==102: action_skip(h); return
    if cmd==103: action_rest(h); return
    if cmd==104: open_rounds(h); return
    if cmd==105: open_editor(h); return
    if cmd in (110,111,112,115,117):
        key={110:'sound',111:'notify',112:'prealert',115:'close_to_tray',117:'web'}[cmd]
        settings[key]=not settings.get(key,True); save_settings()
        if cmd==117:
            import web
            if settings['web']:
                if not web.start(): report_error(h,'端口被占用，网页服务可能已在运行')
            else: web.stop()
    elif cmd==116:
        import web
        if not web.running() and not web.start():
            report_error(h,'端口被占用，网页服务可能已在运行')
        web.open_page()
    elif cmd==113:
        try: set_autostart(not get_autostart())
        except Exception as e: report_error(h,'设置开机自启失败：'+str(e))
    elif cmd==114: sound('study',force=True)
    elif cmd==130: u.DestroyWindow(h); return
    if u.IsWindowVisible(h): u.InvalidateRect(h,None,0)

def popup_menu(h):
    reload(); now=datetime.now(); cur,nxt=state(data,now)
    menu=u.CreatePopupMenu()
    def add(id,label,enabled=True,check=False):
        flags=(0 if enabled else 1)|(8 if check else 0)
        u.AppendMenuW(menu,flags,id,label)
    def sep(): u.AppendMenuW(menu,0x800,0,None)
    vis=bool(u.IsWindowVisible(h))
    add(100,('隐藏学习钟' if vis else '显示学习钟')+'\tCtrl+Alt+S')
    add(101,'顺延当前段 +5 分钟\tCtrl+Alt+E',cur is not None)
    add(102,'跳过当前段\tCtrl+Alt+N',cur is not None)
    add(103,'提前休息',bool(cur and cur[2]=='学习'))
    sep()
    add(104,'生成学习轮次…'); add(105,'添加单个时段…')
    sep()
    add(110,'提示音',True,bool(settings.get('sound',True)))
    add(111,'桌面通知',True,bool(settings.get('notify',True)))
    add(112,'提前 1 分钟预告',True,bool(settings.get('prealert',True)))
    add(113,'开机自启',True,get_autostart())
    add(114,'试听提示音')
    add(115,'关闭窗口时最小化到托盘',True,bool(settings.get('close_to_tray',True)))
    add(116,'打开内网网页')
    add(117,'内网网页服务',True,bool(settings.get('web',True)))
    sep()
    add(130,'退出学习钟')
    pt=POINT(); u.GetCursorPos(c.byref(pt)); u.SetForegroundWindow(h)
    cmd=u.TrackPopupMenu(menu,0x0102,pt.x,pt.y,0,h,None)
    u.PostMessageW(h,0,0,0); u.DestroyMenu(menu)
    if cmd: menu_command(h,cmd)

@Proc
def proc(h,msg,wp,lp):
    global height,compact
    try:
        if msg==15: draw(h); return 0
        if msg==20: return 1
        if msg==275: tick(h); u.InvalidateRect(h,None,0); return 0
        if TASKBAR_MSG and msg==TASKBAR_MSG:
            tray.remove(); tray.add(h,'学习钟'); tick(h); return 0
        if msg==CALLBACK_MSG:
            mouse=lp&0xFFFF
            if mouse in (0x202,0x203): toggle_visible(h)
            elif mouse in (0x205,0x07B): popup_menu(h)
            return 0
        if msg==0x8002: show_window(h); return 0
        if msg==0x0312:
            if wp==1: toggle_visible(h)
            elif wp==2:
                cur,_=state(data,datetime.now())
                if cur: action_extend(h)
            elif wp==3:
                cur,_=state(data,datetime.now())
                if cur: action_skip(h)
            return 0
        if msg==517: popup_menu(h); return 0
        if msg==0x0111: menu_command(h,wp&0xFFFF); return 0  # WM_COMMAND：托盘菜单之外也可触发
        if msg==16: close_action(h); return 0
        if msg==256 and (wp==122 or (full and wp==27)):
            if not lp & (1<<30): toggle_full(h)
            return 0
        if msg==513:
            x=(lp&65535)/scale; y=(lp>>16&65535)/scale
            if full:
                a,b=W/scale,height/scale; cur,_=state(data,datetime.now()); x0=a/2-210; y0=b-56
                if a-364<=x<=a-280 and 16<=y<=60: open_rounds(h)
                elif a-272<=x<=a-174 and 16<=y<=60: open_editor(h)
                elif a-166<=x<=a-20 and 16<=y<=60: toggle_full(h)
                elif y0<=y<=y0+36 and x0<=x<=x0+132 and cur: action_extend(h)
                elif y0<=y<=y0+36 and x0+144<=x<=x0+276 and cur: action_skip(h)
                elif y0<=y<=y0+36 and x0+288<=x<=x0+420 and cur and cur[2]=='学习': action_rest(h)
                return 0
            if y<40 and 132<=x<177: open_editor(h); return 0
            if y<40 and 181<=x<222: toggle_full(h); return 0
            if y<40 and x>=251: close_action(h); return 0
            if y<40 and x>=222:
                compact=not compact; height=MINI_H if compact else BASE_H; u.SetWindowPos(h,-1,0,0,W,height,18); shape(h); u.InvalidateRect(h,None,0); return 0
            if not compact and 141<=y<=169:
                cur,_=state(data,datetime.now())
                if 16<=x<=72: open_rounds(h)
                elif 78<=x<=146 and cur: action_extend(h)
                elif 152<=x<=208 and cur: action_skip(h)
                elif 214<=x<=270 and cur and cur[2]=='学习': action_rest(h)
                return 0
            u.ReleaseCapture(); u.SendMessageW(h,161,2,0); return 0
        if msg==2:
            if editor and u.IsWindow(editor): u.DestroyWindow(editor)
            if rounds_win and u.IsWindow(rounds_win): u.DestroyWindow(rounds_win)
            for hid in list(registered_hotkeys):
                try: u.UnregisterHotKey(h,hid)
                except Exception: pass
            registered_hotkeys.clear(); tray.remove(); u.KillTimer(h,1); u.PostQuitMessage(0); return 0
    except Exception:
        traceback.print_exc(); u.ValidateRect(h,None)
        if test: u.PostQuitMessage(1)
        return 0
    return u.DefWindowProcW(h,msg,wp,lp)

HOTKEYS=[(1,0x53),(2,0x45),(3,0x4E)]  # Ctrl+Alt+S 显隐 / E 顺延 5 分钟 / N 跳过

def main():
    global edit_kind,edit_error
    name=cls+('Test' if test else '')
    prev=u.FindWindowW(name,None)
    if prev:
        if not test: u.PostMessageW(prev,0x8002,0,0)
        return
    inst=api(k,'GetModuleHandleW',H,S)(None)
    for cname,fn in ((name,proc),(edit_cls+('Test' if test else ''),edit_proc),(rounds_cls+('Test' if test else ''),rounds_proc)):
        wc=WC(0,fn,0,0,inst,None,u.LoadCursorW(None,32512),None,None,cname)
        if not u.RegisterClassW(c.byref(wc)): raise c.WinError()
    area=R(); u.SystemParametersInfoW(48,0,c.byref(area),0)
    h=u.CreateWindowExW(0x88,name,'学习钟',0x80000000,area.right-W-p(18),area.top+p(26),W,height,None,None,inst,None)
    if not h: raise c.WinError()
    shape(h)
    if test:
        def rect():
            r=R(); u.GetWindowRect(h,c.byref(r)); return r.left,r.top,r.right,r.bottom
        for mini in (False,True):
            if mini: u.SendMessageW(h,513,0,(p(20)<<16)+p(232))
            assert compact==mini
            before=rect(); draw(h); u.SendMessageW(h,513,0,(p(20)<<16)+p(200)); assert full
            draw(h); print('fullscreen',rect()); assert W>p(286) and height>p(142)
            u.SendMessageW(h,256,27,0); assert not full and before==rect()
            u.SendMessageW(h,256,122,0); assert full
            u.SendMessageW(h,513,0,(p(35)<<16)+W-p(80)); assert not full and before==rect(); draw(h)
        u.SendMessageW(h,513,0,(p(20)<<16)+p(232)); assert not compact
        u.SendMessageW(h,513,0,(p(20)<<16)+p(150)); assert editor
        draw_editor(editor)
        edit_values[:]=[date.today().isoformat(),'10:00','10:15','休息']; edit_kind='休息'; edit_error=''; editor_save()
        assert editor is None and read()[date.today().isoformat()]==[['10:00','10:15','休息','休息']]
        u.SendMessageW(h,513,0,(p(20)<<16)+p(150)); assert editor
        edit_values[:]=[date.today().isoformat(),'10:05','10:20','休息']; edit_kind='休息'; editor_save()
        assert editor and '重叠' in edit_error, (editor,edit_error,read())
        u.SendMessageW(editor,16,0,0); assert editor is None
        assert format_value('20261231',0)=='2026-12-31' and format_value('1020',1)=='10:20'
        # 轮次面板：生成、保存、重叠拦截
        u.SendMessageW(h,513,0,(p(155)<<16)+p(44)); assert rounds_win
        draw_rounds(rounds_win)
        rounds_values[:]=['数学','40','15','2','11:00']; rounds_save()
        rows=read()[date.today().isoformat()]
        assert rounds_win is None and len(rows)==4 and rows[1]==['11:00','11:40','学习','数学'] and rows[2]==['11:40','11:55','休息','休息'] and rows[-1]==['11:55','12:35','学习','数学'], rows
        u.SendMessageW(h,513,0,(p(155)<<16)+p(44)); assert rounds_win
        rounds_values[:]=['数学','40','15','2','11:00']; rounds_save()
        assert rounds_win and '重叠' in rounds_error, (rounds_win,rounds_error)
        u.SendMessageW(rounds_win,16,0,0); assert rounds_win is None
        assert format_round_value('1640',4)=='16:40' and format_round_value('x40y',1)=='40' and format_round_value('数学',0)=='数学'
        u.DestroyWindow(h); print('Window, fullscreen, editor and rounds OK'); return
    minimized='--minimized' in sys.argv
    if tray.add(h,'学习钟'):
        for hid,key in HOTKEYS:
            if u.RegisterHotKey(h,hid,0x0003|0x4000,key): registered_hotkeys.append(hid)
    else: minimized=False
    u.SetTimer(h,1,500,None)
    if settings.get('web',True):
        import web
        web.start()  # 内网网页服务（端口 8765），托盘菜单可开关
    if not minimized:
        u.ShowWindow(h,4); u.SetForegroundWindow(h)
    tick(h)
    m=w.MSG()
    while u.GetMessageW(c.byref(m),None,0,0)>0: u.TranslateMessage(c.byref(m)); u.DispatchMessageW(c.byref(m))
if __name__=='__main__': main()
