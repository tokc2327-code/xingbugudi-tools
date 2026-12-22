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
flowers=[atlas.crop((x,y,x+80,y+80)).resize((32,32)) for y in range(0,atlas.height,80) for x in range(0,320,80) if y<1360 or x<160]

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
fish_counts=Image.open(root/'soup-slots.png').convert('RGB')
def full_slot(im,i,soup=False):
    top=755+186*i
    label=im.crop((2440,top,2490,top+24)).convert('RGB')
    ref=counts.crop((0,i*24,50,i*24+24))
    if 'reward_frame' not in im.info:
        return error(label,ref)<=(6 if soup else 5)
    if soup:ref=fish_counts.crop((116,top-645,166,top-621))
    a,b=label.resize((25,12)),ref.resize((25,12))
    return error(a,b)<=5 and all(error(a.crop(box),b.crop(box))<8 for box in ((2,1,10,12),(15,1,24,12)))

def allowed(im):
    if im.size!=(2560,1600): return False
    if not all(full_slot(im,i) for i in (0,1)): return False
    return all(flower_id(im,2412,y,44)!=None for y in (725,911))

from layout import View
from threading import local
capture=local()
u.FindWindowW.restype=w.HWND
u.GetClientRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
u.ClientToScreen.argtypes=[w.HWND,c.POINTER(w.POINT)]

def geometry(h):
    r,p = w.RECT(),w.POINT()
    if not u.GetClientRect(h,c.byref(r)) or not u.ClientToScreen(h,c.byref(p)) or min(r.right,r.bottom)<400:
        raise ValueError('窗口不可用')
    return View(p.x,p.y,r.right,r.bottom)

def frame(h):
    view=geometry(h)
    if getattr(capture,'locked',None) not in (None,view):
        raise ValueError('游戏窗口变化，请重新开始')
    x,y=view.left,view.top
    raw=ImageGrab.grab((x,y,x+view.width,y+view.height),all_screens=True)
    capture.last=(h,view)
    return x,y,view.normalize(raw)

def same_window(h):
    last=getattr(capture,'last',None)
    return last is None or last==(h,geometry(h))

def mapped(h,x,y):
    last=getattr(capture,'last',None)
    if last is None:return x,y
    if not same_window(h):raise ValueError('游戏窗口变化，已停止')
    return last[1].point(x,y)

def down(k):
    return bool(u.GetAsyncKeyState(k)&32768)

def click(h,x,y):
    x,y=mapped(h,x,y)
    p = w.POINT(x,y)
    def safe():
        return same_window(h) and not down(120) and u.GetForegroundWindow()==h and u.GetAncestor(u.WindowFromPoint(p),2)==h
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

bowl=Image.open(root/'bowl.png').convert('RGB')
soup_title=Image.open(root/'soupname.png').convert('L')
def soup_ready(im):
    if im.size!=(2560,1600):return False
    title=any(matches(im.crop((1049+dx,366+dy,1219+dx,430+dy)).convert('L'),soup_title)
              for dx in (0,2,-2) for dy in (0,-2,2))
    b=boxes[1]
    return title and any(matches(crop(im,(b[0]+dx,b[1]+dy,b[2]+dx,b[3]+dy),refs[1].size),refs[1])
                         for dx in (0,-2,2) for dy in (0,-2,2))

def find_card(im,icon):
    grid=im.crop((0,180,848,1460)).convert('RGB').resize((212,320))
    best=(17,None)
    for rows in (range(14,65),range(65,306)):
        for center in (48,114,180):
            for x in (center,center-1,center+1):
                for y in rows:
                    sample=grid.crop((x-15,y-14,x+15,y+14))
                    score=sum(ImageChops.difference(sample,icon).tobytes())/(30*28*3)
                    if score<best[0]:best=score,(x*4,180+y*4)
        if best[1]:return best[1]
    return None
def find_cup(im):
    return find_card(im,cup)

def select_tea(h,x,y,im,soup=False):
    selected_screen=soup_ready if soup else ready
    icon=bowl if soup else cup

    switched=selected=False
    direction=1
    previous=None
    for _ in range(48):
        if down(120) or u.GetForegroundWindow()!=h or im.size!=(2560,1600): return False
        if selected_screen(im): return True
        tab=category(im)
        if tab is None or selected: return False
        if tab!=0:
            if switched: return False
            if not click(h,x+162,y+108): return False
            switched=True
        elif (pos:=find_card(im,icon)):
            if not click(h,x+pos[0],y+pos[1]): return False
            selected=True
        else:
            grid=im.crop((89,208,821,1380)).convert('RGB').resize((90,144))
            if previous is not None and error(grid,previous)<2:
                if direction<0:return False
                direction=-1
            previous=grid
            p=w.POINT(*mapped(h,x+430,y+720))
            if u.GetAncestor(u.WindowFromPoint(p),2)!=h or not u.SetCursorPos(p.x,p.y): return False
            if down(120) or u.GetForegroundWindow()!=h: return False
            time.sleep(.12)
            if down(120) or u.GetForegroundWindow()!=h:return False
            if not same_window(h):return False
            u.mouse_event(2048,0,0,360*direction,0)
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
soup_icons=[Image.open(root/name).convert('RGB') for name in ('soup-normal.png','soup-gold.png','soup-purple.png')]

def soup_row(a):
    # Accept only a complete five-item row; its order can vary.
    for x in (221,302,383,464,545):
        icon=a.crop((x-25,202,x+25,246))
        if min(error(icon,ref) for ref in soup_icons)>22:
            return False
    return True

def reward(im,soup=False):
    src=im.info.get('reward_frame',im)
    a=src.resize((768,round(src.height*768/src.width))).convert('RGB')
    if not matches(a.crop((346,110,422,135)).convert('L'),reward_title):return False
    if soup and soup_row(a):return True
    if not matches(a.crop((355,437,413,451)).convert('L'),continue_text):return False
    if soup:return True  # generic reward dialog during a confirmed soup cook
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

fish_special=Image.open(root/'fish-special.png').convert('L')
pot=Image.open(root/'gold-pot.png').convert('L')
def golden_pot(im):
    a=im.crop((80,50,833,320)).resize(pot.size).convert('L')
    return all(matches(a.crop(box),pot.crop(box)) for box in ((0,0,154,26),(0,54,222,80)))

def soup_special(im):
    a=im.crop((77,60,527,307)).resize(fish_special.size).convert('L')
    return all(matches(a.crop(box),fish_special.crop(box)) for box in ((0,0,100,22),(0,54,135,74)))

def soup_allowed(im):
    if im.size!=(2560,1600):return False
    for i,y in enumerate((725,911)):
        if not gray(im,2412,y,54):return False
        # Empty flat disks must not pass as fish.
        center=im.crop((2364,y-24,2456,y+24)).convert('L')
        if ImageStat.Stat(center).stddev[0]<14:return False
        if not full_slot(im,i,True):return False
    return True

def main(batch=None,auto_replace=False,skip_animation=True,soup=False):
    dish='时鱼汤' if soup else '和煦花果茶'
    selected=soup_ready if soup else ready
    eligible=soup_allowed if soup else allowed
    def materials(h,im,replace):
        if soup:return soup_allowed(im)
        return check_materials(h,im,replace)

    print(dish+' | 自动识别分辨率')
    print('打开菜谱后 F6 检查，F8 自动选菜并开始，F9 停止，F10 退出。F3/F4 打开上/下选材。')
    limit=batch or int(input('最多几次？每次沿用游戏数量，默认 1 > ') or 1)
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
            reason='手动停止' if 120 in keys else '已切离游戏' if active!=h else '等待菜谱返回超时' if collected else '等待烹饪结算超时' if cooking else '等待下次烹饪超时'
            print(reason,'已完成',count,'次')
            active=None
            continue
        if 120 in keys or not h or h!=u.FindWindowW(None,'星布谷地'): continue
        if not active and not pressed: continue
        x,y,im=frame(h)
        if im.size!=(2560,1600):
            print('游戏画面尺寸异常')
            active=None
            continue
        if not active:
            if 119 in pressed and not selected(im):
                if not select_tea(h,x,y,im,soup):
                    print('未确认目标菜谱，已停止')
                    continue
                x,y,im=frame(h)
            if not selected(im):
                print('请先选中'+dish)
                continue
            if pressed.intersection((114,115)):
                click(h,x+2456,y+(677 if 114 in pressed else 863))
                continue
            if not materials(h,im,auto_replace and 119 in pressed):
                print('请确认两槽均为灰底鱼且为 5/5' if soup else '请确认两槽均为灰底花且为 5/5')
                continue
            if not eligible(im): x,y,im=frame(h)
            print('配方和两槽材料已确认')
            if 119 not in pressed: continue
            active=h
            deadline=now+30
            count=0
            cooking=False
        if cooking:
            if soup and (golden_pot(im) or soup_special(im)):
                if not click(h,x+1340,y+1320):return
                print('时鱼汤特殊结算，等待奖励')
                time.sleep(2)
                continue
            if not soup and feast(im):
                if not click(h,x+1340,y+1320): return
                gold=True
                print('已识别奇迹盛宴畅饮桶')
                time.sleep(2)
                continue
            if reward(im,soup):
                if reward_clicks>=3:
                    print('奖励页未关闭，请手动确认')
                    return
                if not click(h,x+1280,y+1475): return
                reward_clicks+=1
                if not collected:deadline=now+30
                collected=True
                print('获得菜品，等待返回')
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
            if not soup and (finished(im) or verified_result(im)): confirmed=True
            if selected(im) and (confirmed or collected or gold):
                count+=1
                print('识别到菜品结算',count,'/',limit)
                cooking=False
                deadline=now+90
                if count>=limit:
                    active=None
                    print('已确认结算',count,'次，任务完成')
            continue
        if not selected(im): continue
        if not eligible(im) and materials(h,im,auto_replace):
            x,y,im=frame(h)
        if not selected(im) or not eligible(im):
            print('材料变化，停止')
            active=None
            continue
        if not click(h,x+2300,y+1495):
            print('未能点击，停止')
            active=None
            continue
        print('已点击第',count+1,'次，等待结算')
        cooking=True
        reward_clicks=0
        skipped=gold=collected=confirmed=False
        deadline=now+120

if __name__=='__main__':
    main()
