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

if __name__=='__main__':
    if len(sys.argv)==1: print(json.dumps(read(),ensure_ascii=False)); sys.exit()
    patch=read(Path(sys.argv[1])); current=read(); current.update(patch); save(current)
    print('已导入并回读',json.dumps({k:v for k,v in read().items() if k in patch},ensure_ascii=False))
