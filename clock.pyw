import ctypes as c, ctypes.wintypes as w, math, os, sys, traceback, time
from plan import *
u=c.windll.user32; g=c.windll.gdi32; k=c.windll.kernel32
H=c.c_void_p; I=c.c_int; L=c.c_ssize_t; S=c.c_wchar_p; R=w.RECT
Proc=c.WINFUNCTYPE(L,H,I,L,L)
class WC(c.Structure): _fields_=[('style',I),('proc',Proc),('extra',I),('more',I),('inst',H),('icon',H),('cursor',H),('bg',H),('menu',S),('name',S)]
def api(d,name,r,*args):
    fn=getattr(d,name); fn.restype=r; fn.argtypes=args; return fn
for name,r,args in [('DefWindowProcW',L,[H,I,L,L]),('CreateWindowExW',H,[I,S,S,I,I,I,I,I,H,H,H,H]),('GetDC',H,[H]),('ReleaseDC',I,[H,H]),('FillRect',I,[H,H,H]),('DrawTextW',I,[H,S,I,H,I]),('LoadCursorW',H,[H,H]),('FindWindowW',H,[S,S]),('SendMessageW',L,[H,I,L,L]),('SetWindowPos',I,[H,H,I,I,I,I,I]),('InvalidateRect',I,[H,H,I]),('ValidateRect',I,[H,H]),('DestroyWindow',I,[H]),('SetTimer',H,[H,H,I,H]),('ShowWindow',I,[H,I]),('MessageBoxW',I,[H,S,S,I])]: api(u,name,r,*args)
for name,r,args in [('CreateSolidBrush',H,[I]),('DeleteObject',I,[H]),('CreateCompatibleDC',H,[H]),('CreateCompatibleBitmap',H,[H,I,I]),('SelectObject',H,[H,H]),('CreateFontW',H,[I]*13+[S]),('SetTextColor',I,[H,I]),('SetBkMode',I,[H,I]),('BitBlt',I,[H,I,I,I,I,H,I,I,I]),('DeleteDC',I,[H]),('CreateRoundRectRgn',H,[I]*6),('GetTextExtentPoint32W',I,[H,S,I,H])]: api(g,name,r,*args)
for name,r,args in [('SetFocus',H,[H]),('SetForegroundWindow',I,[H]),('EnableWindow',I,[H,I]),('IsWindow',I,[H]),('GetKeyState',c.c_short,[I]),('KillTimer',I,[H,H]),('OpenClipboard',I,[H]),('GetClipboardData',H,[w.UINT]),('CloseClipboard',I,[])]: api(u,name,r,*args)
api(k,'GlobalLock',H,H); api(k,'GlobalUnlock',I,H)
u.SetProcessDPIAware(); scale=u.GetDpiForSystem()/96 if hasattr(u,'GetDpiForSystem') else 1
def p(n): return round(n*scale)
W=p(286); height=p(142); compact=False; data={}; stamp=None; error=''; cls='StudyClockLocalV1'; test='--test' in sys.argv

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
    hint='下一段  '+('今天 ' if nxt[0].date()==now.date() else nxt[0].strftime('%m/%d '))+nxt[0].strftime('%H:%M')+'  '+nxt[3] if nxt else '之后暂无安排' if cur else '点击右上角「＋计划」可手动添加'
    if error: hint=error
    screen=u.GetDC(h); dc=g.CreateCompatibleDC(screen); bm=g.CreateCompatibleBitmap(screen,W,height); old=g.SelectObject(dc,bm); g.SetBkMode(dc,1)
    def box(x,y,a,b,color):
        brush=g.CreateSolidBrush(color); u.FillRect(dc,c.byref(R(p(x),p(y),p(a),p(b))),brush); g.DeleteObject(brush)
    def text(x,y,a,b,s,size=13,col=0xFAF8F4,bold=400,align=0,face='Microsoft YaHei UI'):
        f=g.CreateFontW(-p(size),0,0,0,bold,0,0,0,1,0,0,5,0,face); prev=g.SelectObject(dc,f); g.SetTextColor(dc,col)
        u.DrawTextW(dc,s,-1,c.byref(R(p(x),p(y),p(a),p(b))),0x8824|align); g.SelectObject(dc,prev); g.DeleteObject(f)
    box(0,0,286,142,0x30241C); box(0,0,4,142,accent); muted=0xC9B4A1
    if full:
        a,b=W/scale,height/scale; unit=min(a/1000,b/650)
        box(0,0,a,b,0x30241C)
        text(28,14,a-168,62,now.strftime('%Y.%m.%d     %H:%M:%S'),17,muted,500,0,'Consolas')
        box(a-162,16,a-20,60,0x514337)
        box(a-272,16,a-174,60,0x514337); text(a-272,16,a-174,60,'＋计划',15,accent,500,1)
        box(a-166,16,a-20,60,0x514337); text(a-166,16,a-20,60,'退出全屏   Esc',15,0xFFFFFF,500,1)
        title=t if not cur or label==t else t+'   ·   '+label
        text(a*.08,b*.18,a*.92,b*.30,title,34*unit,accent,600,1)
        text(0,b*.30,a,b*.61,timer,min(183*unit,a*1.4/len(timer)),0xFFFFFF,700,1,'Consolas')
        caption=cur[0].strftime('%H:%M')+'   —   '+cur[1].strftime('%H:%M') if cur else label
        text(0,b*.61,a,b*.70,caption,23*unit,muted,400,1)
        if cur:
            box(a*.23,b*.74,a*.77,b*.74+5*unit,0x514337)
            box(a*.23,b*.74,a*(.23+.54*(now-cur[0])/(cur[1]-cur[0])),b*.74+5*unit,accent)
        text(a*.07,b*.80,a*.93,b*.92,hint,19*unit,muted,400,1)
    elif compact:
        text(14,0,53,44,t,15,accent,700); text(56,0,146,44,timer,18,0xFFFFFF,600,1,'Consolas'); text(150,0,179,44,label,12,muted)
    else:
        text(16,6,62,36,t,17,accent,700); text(64,6,128,36,now.strftime('%H:%M:%S' if end else '%m/%d'),13,muted,400,0,'Consolas'); text(132,6,177,36,'＋计划',13,accent,500,1)
        text(15,36,173,87,timer,31 if len(timer)>6 else 40,0xFFFFFF,700,0,'Consolas'); text(174,36,270,87,label,15,accent,600,2)
        box(16,93,270,97,0x514337)
        if cur: box(16,93,16+254*(now-cur[0])/(cur[1]-cur[0]),97,accent)
        text(16,102,271,134,hint,13,muted)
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
        rows.append([a,b,edit_kind,title]); rows.sort(); current[d.isoformat()]=rows; save(current); reload(); u.DestroyWindow(editor)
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

@Proc
def proc(h,msg,wp,lp):
    global height,compact
    try:
        if msg==15: draw(h); return 0
        if msg==20: return 1
        if msg==275: u.InvalidateRect(h,None,0); return 0
        if msg==256 and (wp==122 or (full and wp==27)):
            if not lp & (1<<30): toggle_full(h)
            return 0
        if msg==513:
            x=(lp&65535)/scale; y=(lp>>16&65535)/scale
            if full:
                if W/scale-272<=x<=W/scale-174 and 16<=y<=60: open_editor(h)
                elif W/scale-166<=x<=W/scale-20 and 16<=y<=60: toggle_full(h)
                return 0
            if y<40 and 132<=x<177: open_editor(h); return 0
            if y<40 and 181<=x<222: toggle_full(h); return 0
            if y<40 and x>=251: u.DestroyWindow(h)
            elif y<40 and x>=222:
                compact=not compact; height=p(44 if compact else 142); u.SetWindowPos(h,-1,0,0,W,height,18); shape(h); u.InvalidateRect(h,None,0)
            else: u.ReleaseCapture(); u.SendMessageW(h,161,2,0)
            return 0
        if msg==2:
            if editor and u.IsWindow(editor): u.DestroyWindow(editor)
            u.PostQuitMessage(0); return 0
    except Exception:
        traceback.print_exc(); u.ValidateRect(h,None)
        if test: u.PostQuitMessage(1)
        return 0
    return u.DefWindowProcW(h,msg,wp,lp)

def main():
    global edit_kind,edit_error
    name=cls+('Test' if test else '')
    if u.FindWindowW(name,None): return
    inst=api(k,'GetModuleHandleW',H,S)(None); wc=WC(0,proc,0,0,inst,None,u.LoadCursorW(None,32512),None,None,name)
    if not u.RegisterClassW(c.byref(wc)): raise c.WinError()
    ewc=WC(0,edit_proc,0,0,inst,None,u.LoadCursorW(None,32512),None,None,edit_cls+('Test' if test else ''))
    if not u.RegisterClassW(c.byref(ewc)): raise c.WinError()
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
        u.DestroyWindow(h); print('Window, fullscreen and manual editor OK'); return
    u.ShowWindow(h,4); u.SetTimer(h,1,500,None); m=w.MSG()
    while u.GetMessageW(c.byref(m),None,0,0)>0: u.TranslateMessage(c.byref(m)); u.DispatchMessageW(c.byref(m))
if __name__=='__main__': main()
