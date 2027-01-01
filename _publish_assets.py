import ctypes as c, ctypes.wintypes as w, importlib.util as iu, sys, time, zlib, struct, shutil, json
from pathlib import Path
from datetime import datetime, timedelta
root=Path('D:/StudyClock'); tmp=root/'_tmp_shots'; docs=root/'docs'; docs.mkdir(exist_ok=True)
if tmp.exists(): shutil.rmtree(tmp)
tmp.mkdir(); [shutil.copy(root/n,tmp/n) for n in ('clock.pyw','plan.py')]
now=datetime.now(); st=(now-timedelta(minutes=10)).strftime('%H:%M'); en=(now+timedelta(minutes=30)).strftime('%H:%M'); e2=(now+timedelta(minutes=45)).strftime('%H:%M')
(tmp/'plan.json').write_text(json.dumps({now.strftime('%Y-%m-%d'):[[st,en,'学习','英语精读'],[en,e2,'休息','喝水走动']]},ensure_ascii=False),encoding='utf8')
sys.path.insert(0,str(tmp))
spec=iu.spec_from_file_location('clock',tmp/'clock.pyw'); m=iu.module_from_spec(spec); spec.loader.exec_module(m)
u,g,k=m.u,m.g,m.k; H=m.H; I=m.I; R=m.R
class BIH(c.Structure):
    _fields_=[('size',w.DWORD),('width',c.c_long),('height',c.c_long),('planes',w.WORD),('bits',w.WORD),('comp',w.DWORD),('imagesize',w.DWORD),('xp',c.c_long),('yp',c.c_long),('colors',w.DWORD),('important',w.DWORD)]
def chunk(tag,data): return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
def shoot(hwnd,path):
    r=R(); u.GetWindowRect(hwnd,c.byref(r)); W,Hh=r.right-r.left,r.bottom-r.top
    scr=u.GetDC(0); dc=g.CreateCompatibleDC(scr); bm=g.CreateCompatibleBitmap(scr,W,Hh); old=g.SelectObject(dc,bm)
    g.BitBlt(dc,0,0,W,Hh,scr,r.left,r.top,0xCC0020)
    bih=BIH(c.sizeof(BIH),W,Hh,1,32,0,W*Hh*4,0,0,0,0); buf=(c.c_ubyte*(W*Hh*4))()
    g.GetDIBits.argtypes=[H,H,w.UINT,w.UINT,c.c_void_p,H,w.UINT]; g.GetDIBits.restype=I
    assert g.GetDIBits(dc,bm,0,Hh,buf,c.byref(bih),0)
    scans=[]
    for y in range(Hh):
        row=bytes(buf[((Hh-1-y)*W*4):((Hh-1-y+1)*W*4)]); px=bytearray(W*4)
        for i in range(0,W*4,4): px[i]=row[i+2]; px[i+1]=row[i+1]; px[i+2]=row[i]; px[i+3]=255
        scans.append(b'\0'+bytes(px))
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,Hh,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(scans),6))+chunk(b'IEND',b'')
    path.write_bytes(png)
    g.SelectObject(dc,old); g.DeleteObject(bm); g.DeleteDC(dc); u.ReleaseDC(0,scr)
inst=m.api(k,'GetModuleHandleW',H,m.S)(None)
for name,fn in ((m.cls,m.proc),(m.edit_cls,m.edit_proc)):
    wc=m.WC(0,fn,0,0,inst,None,u.LoadCursorW(None,32512),None,None,name); assert u.RegisterClassW(c.byref(wc))
h=u.CreateWindowExW(0x88,m.cls,'学习钟',0x80000000,300,90,m.W,m.height,None,None,inst,None)
m.shape(h); u.ShowWindow(h,4); u.SetForegroundWindow(h); m.draw(h); u.UpdateWindow(h)
time.sleep(0.2); shoot(h,docs/'screenshot-main.png')
m.open_editor(h); u.SetForegroundWindow(m.editor); m.draw_editor(m.editor); u.UpdateWindow(m.editor)
time.sleep(0.2); shoot(m.editor,docs/'screenshot-manual.png')
u.DestroyWindow(m.editor); m.toggle_full(h); m.draw(h); u.UpdateWindow(h)
time.sleep(0.2); shoot(h,docs/'screenshot-fullscreen.png')
u.DestroyWindow(h); shutil.rmtree(tmp)
print('screenshots',[(p.name,p.stat().st_size) for p in docs.glob('*.png')])
