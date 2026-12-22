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


def allowed(im):
    if im.size!=(2560,1600): return False
    with Image.open(root/'pair.png') as ref:
        current=im.crop((2310,630,2520,990)).resize(ref.size).convert('RGB')
        diff=ImageChops.difference(current,ref.convert('RGB'))
        return all(max(ImageStat.Stat(diff.crop(box)).mean)<6 for box in
                   [(24,20,66,65),(24,113,66,158),(64,61,93,76),(64,154,93,169)])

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
    return matches(patch,skip_ref)

def main():
    print('和煦花果茶 | 2560×1600 | 仅当前白、黄两种灰底花')
    print('选好花茶后 F6 检查，F8 开始，F9 停止，F10 退出。F3/F4 打开上/下选材。')
    limit=int(input('最多几锅？每锅沿用游戏数量，默认 1 > ') or 1)
    if limit<1: return
    active=None
    prev=set()
    while True:
        time.sleep(.07)
        keys={k for k in (114,115,117,119,120,121) if down(k)}
        pressed=keys-prev
        prev=keys
        if 121 in keys: return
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
            if not ready(im):
                print('请先选中和煦花果茶')
                continue
            if pressed.intersection((114,115)):
                click(h,x+2456,y+(677 if 114 in pressed else 863))
                continue
            if not allowed(im):
                print('花材与核验过的灰底花不一致，停止')
                continue
            print('配方和两种灰底花匹配')
            if 119 not in pressed: continue
            active=h
            deadline=now+30
            count=0
            cooking=False
        if cooking:
            if not skipped and skippable(im) and u.GetForegroundWindow()==h and not down(120):
                skipped=True
                u.keybd_event(27,1,0,0)
                try:
                    time.sleep(.1)
                finally:
                    u.keybd_event(27,1,2,0)
                print('已发送 Esc')
                continue
            if finished(im):
                count+=1
                print('识别到花茶结算',count,'/',limit)
                cooking=False
                deadline=now+90
                if count>=limit:
                    active=None
                    print('已达到上限')
            continue
        if not ready(im): continue
        if not allowed(im):
            print('花材变化，停止')
            active=None
            continue
        if not click(h,x+2300,y+1495):
            print('未能点击，停止')
            active=None
            continue
        print('已点击第',count+1,'锅，等待结算')
        cooking=True
        skipped=False
        deadline=now+120

if __name__=='__main__':
    main()



