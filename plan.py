import json, re, sys, os, tempfile, shutil
from pathlib import Path
from datetime import datetime, date, timedelta
# 打包为独立 exe 后，计划文件放在 exe 同目录，而非 PyInstaller 临时解压目录
ROOT=(Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent)
FILE=ROOT/'plan.json'

def minute(s):
    if not isinstance(s,str) or not re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]|24:00',s): raise ValueError('时间应为 HH:MM')
    return int(s[:2])*60+int(s[3:])

def validate(data):
    if not isinstance(data,dict): raise ValueError('计划须为按日期分组的对象')
    for k,rows in data.items():
        if k not in ['daily']+list('1234567') and date.fromisoformat(k).isoformat()!=k: raise ValueError('无效日期 '+k)
        if not isinstance(rows,list): raise ValueError(k+' 应为列表')
        for row in rows:
            if not isinstance(row,list) or len(row)!=4 or not all(isinstance(i,str) for i in row): raise ValueError('每行须为四个字符串')
            a,b,t,name=row
            if minute(a)>=minute(b) or t not in ('学习','休息') or not 1<=len(name.strip())<=40 or not name.isprintable(): raise ValueError('错误时段 '+str(row))
        rows.sort(); last=0
        for row in rows:
            if minute(row[0])<last: raise ValueError(k+' 时间重叠 '+str(row))
            last=minute(row[1])
    return data

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError('重复日期 '+k)
        d[k]=v
    return d

def read(path=FILE):
    if not path.exists(): return {}
    return validate(json.loads(path.read_text(encoding='utf-8-sig'),object_pairs_hook=unique))
def save(data,path=FILE):
    validate(data)
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=path.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    if path.exists(): shutil.copyfile(path,path.with_suffix('.bak'))
    os.replace(f.name,path)

def day(data,d): return data.get(d.isoformat(),data.get(str(d.isoweekday()),data.get('daily',[])))
def state(data,now):
    base=datetime.combine(now.date(),datetime.min.time()); cur=None
    days=set(range(8+len(data))) | {(date.fromisoformat(k)-now.date()).days for k in data if '-' in k}
    for n in sorted(i for i in days if i>=0):
        start=base+timedelta(days=n)
        for a,b,t,label in day(data,start.date()):
            x=start+timedelta(minutes=minute(a)); y=start+timedelta(minutes=minute(b))
            if x<=now<y: cur=(x,y,t,label)
            if x>now: return cur,(x,y,t,label)
    return cur,None

# 以下为手动快调与轮次生成，均只修改当天生效的显式日期键，不影响其它日期。
def fmt_min(m):
    if not 0<=m<=1440: raise ValueError('时间超出范围')
    return '24:00' if m==1440 else '%02d:%02d'%(m//60,m%60)

def _active_index(rows,m0):
    for i,r in enumerate(rows):
        if minute(r[0])<=m0<minute(r[1]): return i
    raise ValueError('当前没有进行中的时段')

def _commit(data,d,rows):
    data[d.isoformat()]=rows
    validate(data)
    return rows

def extend_current(data,now,minutes=5):
    """顺延当前时段；与后续时段重叠时依次后推，保持各段时长不变。"""
    if not isinstance(minutes,int) or minutes<1: raise ValueError('顺延分钟数须为正整数')
    rows=[list(r) for r in day(data,now.date())]; m0=now.hour*60+now.minute
    i=_active_index(rows,m0); r=rows[i]; end=minute(r[1])+minutes
    if end>1440: raise ValueError('顺延后会超出 24:00')
    r[1]=fmt_min(end); last=end
    for row in rows[i+1:]:
        s,e=minute(row[0]),minute(row[1])
        if s>=last: break
        ne=last+(e-s)
        if ne>1440: raise ValueError('顺延后后续时段会超出 24:00')
        row[0],row[1]=fmt_min(last),fmt_min(ne); last=ne
    return _commit(data,now.date(),rows)

def skip_current(data,now):
    """跳过当前时段，下一段立即开始，后续时段整体前移。"""
    rows=[list(r) for r in day(data,now.date())]; m0=now.hour*60+now.minute
    i=_active_index(rows,m0); r=rows[i]; s=minute(r[0]); following=rows[i+1:]
    if following:
        delta=minute(following[0][0])-m0
        if delta<0: raise ValueError('计划顺序异常')
        for row in following:
            ns,ne=minute(row[0])-delta,minute(row[1])-delta
            if ns<m0 or ne>1440: raise ValueError('前移后时间超出范围')
            row[0],row[1]=fmt_min(ns),fmt_min(ne)
    if m0>s: r[1]=fmt_min(m0)
    else: rows.pop(i)
    return _commit(data,now.date(),rows)

def rest_early(data,now,minutes=15):
    """提前休息：立刻结束当前学习。若紧接着有休息段则直接提前它，否则插入一段休息。"""
    if not isinstance(minutes,int) or not 1<=minutes<=600: raise ValueError('休息时长须为 1–600 分钟')
    rows=[list(r) for r in day(data,now.date())]; m0=now.hour*60+now.minute
    i=_active_index(rows,m0); r=rows[i]
    if r[2]!='学习': raise ValueError('当前不在学习时段')
    s=minute(r[0]); following=rows[i+1:]
    if following and following[0][2]=='休息':
        delta=minute(following[0][0])-m0
        if delta<0: raise ValueError('计划顺序异常')
        moved=[]
        for row in following:
            ns,ne=minute(row[0])-delta,minute(row[1])-delta
            if ns<m0 or ne>1440: raise ValueError('前移后时间超出范围')
            moved.append([fmt_min(ns),fmt_min(ne),row[2],row[3]])
        head=rows[:i]
        if m0>s: head.append([r[0],fmt_min(m0),r[2],r[3]])
        return _commit(data,now.date(),head+moved)
    end=m0+minutes
    if end>1440: raise ValueError('休息会超出 24:00')
    moved=[]
    if following:
        shift=minute(following[0][0])-end
        for row in following:
            ns,ne=minute(row[0])-shift,minute(row[1])-shift
            if ns<end or ne>1440: raise ValueError('调整后时段会超出 24:00')
            moved.append([fmt_min(ns),fmt_min(ne),row[2],row[3]])
    head=rows[:i]
    if m0>s: head.append([r[0],fmt_min(m0),r[2],r[3]])
    return _commit(data,now.date(),head+[[fmt_min(m0),fmt_min(end),'休息','休息']]+moved)

def make_rounds(name,study,rest,rounds,start):
    """生成 学习/休息 交替轮次（最后一轮学习后不追加休息）。"""
    if not isinstance(name,str) or not 1<=len(name.strip())<=40 or not name.isprintable(): raise ValueError('名称须为 1–40 个字符')
    for label,v,lo,hi in (('学习时长',study,1,600),('休息时长',rest,1,600),('轮数',rounds,1,12)):
        if not isinstance(v,int) or isinstance(v,bool) or not lo<=v<=hi: raise ValueError('%s须为 %d–%d 的整数'%(label,lo,hi))
    if not isinstance(start,int) or not 0<=start<1440: raise ValueError('开始时间无效')
    rows=[]; t=start
    for i in range(rounds):
        e=t+study
        if e>1440: raise ValueError('轮次安排会超出今天 24:00')
        rows.append([fmt_min(t),fmt_min(e),'学习',name.strip()]); t=e
        if i<rounds-1:
            t+=rest
            if t>1440: raise ValueError('轮次安排会超出今天 24:00')
            rows.append([fmt_min(e),fmt_min(t),'休息','休息'])
    validate({'daily':rows})
    return rows

if __name__=='__main__':
    if len(sys.argv)==1: print(json.dumps(read(),ensure_ascii=False)); sys.exit()
    patch=read(Path(sys.argv[1])); current=read(); current.update(patch); save(current)
    print('已导入并回读',json.dumps({k:v for k,v in read().items() if k in patch},ensure_ascii=False))
