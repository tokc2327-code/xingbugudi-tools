import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import time
from PIL import Image, ImageGrab, ImageChops, ImageStat

root = Path(__file__).resolve().parent
u = c.windll.user32
u.GetForegroundWindow.restype = w.HWND
u.WindowFromPoint.argtypes = [w.POINT]
u.WindowFromPoint.restype = w.HWND
u.GetAncestor.argtypes = [w.HWND, w.UINT]
u.GetAncestor.restype = w.HWND
u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
boxes = [(986,355,1265,419),(2205,1458,2390,1516)]
refs = [Image.open(root / (n+'.png')).convert('L') for n in ('tea','start')]

def crop(im, box, size):
    return im.crop(tuple(round(v*s) for v,s in zip(box,(im.width/2547,im.height/1588)*2))).resize(size).convert('L')

def matches(a,b):
    return ImageStat.Stat(a).stddev[0] > 25 and ImageStat.Stat(ImageChops.difference(a,b)).mean[0] < 23

def ready(im):
    return all(any(matches(crop(im,(b[0]+dx,b[1]+dy,b[2]+dx,b[3]+dy),r.size),r) for dx in (0,4,-2) for dy in (0,6,-2)) for b,r in zip(boxes,refs))


atlas=Image.open(root/'flowers.png').convert('RGB')
flowers=[atlas.crop((x,y,x+80,y+80)).resize((32,32)) for y in range(0,1360,80) for x in range(0,320,80)]

def gray(im,x,y,r):
    import math
    colors=[im.getpixel((x+round(r*math.cos(i*.15708)),y+round(r*math.sin(i*.15708))))[:3] for i in range(40) if i not in (3,4,5,6,34,35,36,37)]
    return sum(max(abs(a-b) for a,b in zip(rgb,(203,203,198)))<8 for rgb in colors)>=20

def flower_id(im,x,y,r):
    if not gray(im,x,y,r+10): return None
    a=im.crop((x-r,y-r,x+r,y+r)).convert('RGB').resize((32,32))
    score,index=min((error(a,f),i) for i,f in enumerate(flowers) if i>=3)
    return index if score<23 else None

counts=Image.open(root/'five.png').convert('RGB')
def allowed(im):
    if im.size!=(2560,1600): return False
    if any(error(im.crop((2440,y,2490,y+24)).convert("RGB"),counts.crop((0,i*24,50,i*24+24)))>5 for i,y in enumerate((755,941))): return False
    return all(flower_id(im,2412,y,44)!=None for y in (725,911))

def frame(h):
    r,p = w.RECT(),w.POINT()
    if not u.GetClientRect(h,c.byref(r)) or not u.ClientToScreen(h,c.byref(p)) or min(r.right,r.bottom)<400:
        raise ValueError('窗口不可用')
    return p.x,p.y,ImageGrab.grab((p.x,p.y,p.x+r.right,p.y+r.bottom),all_screens=True)

def down(k):
    return bool(u.GetAsyncKeyState(k)&32768)

def click(h,x,y):
    p = w.POINT(x,y)
    def safe():
        return not down(120) and u.GetForegroundWindow()==h and u.GetAncestor(u.WindowFromPoint(p),2)==h
    if not safe() or not u.SetCursorPos(x,y):
        return False
    time.sleep(.16)
    if not safe():
        return False
    u.mouse_event(2,0,0,0,0)
    try:
        time.sleep(.16)
    finally:
        u.mouse_event(4,0,0,0,0)
    return True


result=Image.open(root/'done.png').convert('L')

def finished(im):
    patch=im.crop((83,1103,440,1173)).resize(result.size).convert('L')
    return matches(patch,result)

skip_ref=Image.open(root/'skip.png').convert('L')

def skippable(im):
    patch=im.crop((2250,53,2510,110)).resize(skip_ref.size).convert('L')
    for box in [(4,4,20,12),(35,2,59,14)]:
        a=list(patch.crop(box).tobytes())
        b=list(skip_ref.crop(box).tobytes())
        fg=[x for x,y in zip(a,b) if y>195]
        bg=[x for x,y in zip(a,b) if y<110]
        bright=sum(fg)/len(fg)
        dark=sum(bg)/len(bg)
        if bright<150 or bright-dark<53: return False
    return True

tabs=Image.open(root/'tabs.png').convert('RGB')
cup=Image.open(root/'cup.png').convert('RGB')

def error(a,b):
    return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3

def category(im):
    bar=im.crop((122,76,942,140)).convert('RGB').resize((164,16))
    score,index=min((error(bar,tabs.crop((0,i*16,164,i*16+16))),i) for i in range(4))
    return index if score<17 else None

def find_cup(im):
    grid=im.crop((0,180,848,1460)).convert('RGB').resize((212,320))
    for x in (48,114,180):
        for y in range(14,306):
            if error(grid.crop((x-15,y-14,x+15,y+14)),cup)<17:
                return x*4,180+y*4
    return None

def select_tea(h,x,y,im):
    switched=selected=False
    scrolls=0
    for _ in range(12):
        if down(120) or u.GetForegroundWindow()!=h or im.size!=(2560,1600): return False
        if ready(im): return True
        tab=category(im)
        if tab is None or selected: return False
        if tab!=0:
            if switched: return False
            if not click(h,x+162,y+108): return False
            switched=True
        elif (pos:=find_cup(im)):
            if not click(h,x+pos[0],y+pos[1]): return False
            selected=True
        else:
            if scrolls>=8: return False
            p=w.POINT(x+430,y+720)
            if u.GetAncestor(u.WindowFromPoint(p),2)!=h or not u.SetCursorPos(p.x,p.y): return False
            if down(120) or u.GetForegroundWindow()!=h: return False
            u.mouse_event(2048,0,0,600,0)
            scrolls+=1
        for _ in range(10):
            time.sleep(.08)
            if down(120) or u.GetForegroundWindow()!=h: return False
        x,y,im=frame(h)
    return False

from PIL import ImageFilter
def lines(im):
    return im.convert('L').filter(ImageFilter.FIND_EDGES).point(lambda a:255 if a>85 else 0)
def verified_result(im):
    # Match the title and proficiency line together, allowing vertical movement.
    area=im.crop((80,1010,440,1310)).resize((180,150))
    edges=lines(area)
    for top in range(0,77,2):
        part=edges.crop((0,top,180,top+74))
        if all(ImageStat.Stat(ImageChops.difference(part.crop(box),target.crop(box))).mean[0]<40 for box in ((5,2,175,35),(5,46,165,70))):
            return True
    return False
target=Image.open(root/'receipt.png').convert('L')

reward_title=Image.open(root/'reward.png').convert('L')
continue_text=Image.open(root/'continue.png').convert('L')
drink=Image.open(root/'drink.png').convert('RGB')
def reward(im):
    a=im.resize((768,480)).convert('RGB')
    if not matches(a.crop((346,110,422,135)).convert('L'),reward_title):return False
    if not matches(a.crop((355,437,413,451)).convert('L'),continue_text):return False
    return sum(error(a.crop((361+d,205,406+d,244)),drink)<32 for d in (-162,-81,0,81,162))>=3
gold_ref=Image.open(root/'goldtext.png').convert('L')
def feast(im):
    patch=im.crop((65,40,840,320)).resize((388,140)).convert('L')
    return matches(patch.crop((10,3,255,49)),gold_ref.crop((10,3,255,49))) and matches(patch.crop((5,94,380,136)),gold_ref.crop((5,94,380,136)))

def check_materials(h,im,auto_replace):
    if allowed(im):return True
    if not auto_replace or not ready(im):return False
    import swap
    if not swap.fruit_slot(im):return False
    try:
        im=swap.replace(h,print)
    except ValueError as exc:
        print('换花停止',str(exc))
        return False
    return ready(im) and allowed(im)

def main(batch=None,auto_replace=False,skip_animation=True):
    print('和煦花果茶 | 2560×1600 | 仅已识别的灰底鲜花')
    print('打开菜谱后 F6 检查，F8 自动选茶并开始，F9 停止，F10 退出。F3/F4 打开上/下选材。')
    limit=batch or int(input('最多几锅？每锅沿用游戏数量，默认 1 > ') or 1)
    if limit<1: return
    active=None
    prev=set()
    first=True
    while True:
        time.sleep(.07)
        keys={k for k in (114,115,117,119,120,121) if down(k)}
        if batch:
            if not first and not active: return
            keys=keys.intersection({120,121})
            if first: keys.add(119)
            first=False
        pressed=keys-prev
        prev=keys
        if 121 in keys or (batch and 120 in keys):
            print('已停止')
            return
        h=u.GetForegroundWindow()
        now=time.monotonic()
        if active and (120 in keys or active!=h or now>deadline):
            print('手动停止、窗口切换或等待超时。已确认花茶结算',count,'锅')
            active=None
            continue
        if 120 in keys or not h or h!=u.FindWindowW(None,'星布谷地'): continue
        if not active and not pressed: continue
        x,y,im=frame(h)
        if im.size!=(2560,1600):
            print('请使用 2560×1600')
            active=None
            continue
        if not active:
            if 119 in pressed and not ready(im):
                if not select_tea(h,x,y,im):
                    print('未确认菜谱或花茶，已停止')
                    continue
                x,y,im=frame(h)
            if not ready(im):
                print('请先选中和煦花果茶')
                continue
            if pressed.intersection((114,115)):
                click(h,x+2456,y+(677 if 114 in pressed else 863))
                continue
            if not check_materials(h,im,auto_replace and 119 in pressed):
                print('请确认两个槽均为已识别灰底花且都是 5/5')
                continue
            if not allowed(im): x,y,im=frame(h)
            print('配方和两种灰底花匹配')
            if 119 not in pressed: continue
            active=h
            deadline=now+30
            count=0
            cooking=False
        if cooking:
            if feast(im):
                if not click(h,x+1340,y+1320): return
                gold=True
                print('已识别奇迹盛宴畅饮桶')
                time.sleep(2)
                continue
            if reward(im):
                if not click(h,x+1280,y+1475): return
                collected=True
                print('获得花茶，等待返回')
                time.sleep(2)
                continue
            if skip_animation and not skipped and skippable(im) and u.GetForegroundWindow()==h and not down(120):
                skipped=True
                u.keybd_event(27,1,0,0)
                try:
                    time.sleep(.1)
                finally:
                    u.keybd_event(27,1,2,0)
                print('已发送 Esc')
                continue
            if finished(im) or verified_result(im): confirmed=True
            if ready(im) and (confirmed or collected or gold):
                count+=1
                print('识别到花茶结算',count,'/',limit)
                cooking=False
                deadline=now+90
                if count>=limit:
                    active=None
                    print('已确认结算',count,'锅，任务完成')
            continue
        if not ready(im): continue
        if not allowed(im) and check_materials(h,im,auto_replace):
            x,y,im=frame(h)
        if not ready(im) or not allowed(im):
            print('花材变化，停止')
            active=None
            continue
        if not click(h,x+2300,y+1495):
            print('未能点击，停止')
            active=None
            continue
        print('已点击第',count+1,'锅，等待结算')
        cooking=True
        skipped=gold=collected=confirmed=False
        deadline=now+120

if __name__=='__main__':
    main()













