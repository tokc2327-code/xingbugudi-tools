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
    return all(matches(crop(im,b,r.size),r) for b,r in zip(boxes,refs))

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
    time.sleep(.055)
    if not safe():
        return False
    u.mouse_event(2,0,0,0,0)
    try:
        time.sleep(.055)
    finally:
        u.mouse_event(4,0,0,0,0)
    return True

def main():
    print('和煦花果茶  |  保持游戏在前台，窗口比例与截图一致')
    print('F6 只检测   F7 学习鼠标指向的提示或收菜按钮   F8 开始   F9 停止   F10 退出')
    print('学习时请指向有明显图案的中心，位置固定才有效。F5 清空本次学习。')
    limit=int(input('最多启动几锅？回车默认 1，沿用游戏内份数 > ') or 1)
    if limit<1:
        return
    rules=[]
    prev=set()
    h=None
    while True:
        time.sleep(.08)
        keys={i for i in range(116,122) if down(i)}
        pressed=keys-prev
        prev=keys
        fg=u.GetForegroundWindow()
        if 121 in keys:
            return
        if 120 in keys or (h and fg!=h):
            if h:
                print('已停止')
            h=None
            continue
        if not h:
            if 116 in pressed:
                rules.clear()
                print('已清空')
            if not fg or not pressed.intersection((117,118,119)):
                continue
            x,y,im=frame(fg)
            if 118 in pressed:
                p=w.POINT()
                u.GetCursorPos(c.byref(p))
                a,b=round((p.x-x)*2547/im.width),round((p.y-y)*1588/im.height)
                box=(a-58,b-40,a+58,b+40)
                ref=crop(im,box,(58,40))
                if ready(im) or not (58<a<2489 and 40<b<1548) or not matches(ref,ref):
                    print('未记录，请选烹饪中的清晰图标')
                    continue
                rules.append((fg,box,ref,a,b))
                print('已学习',len(rules),a,b)
                continue
            if not ready(im):
                print('未识别菜名和开始按钮，请检查窗口比例、遮挡和菜谱')
                continue
            print('识别成功')
            if 119 not in pressed:
                continue
            h=fg
            count=0
            away=False
            last=None
            until=0
            deadline=time.monotonic()+120
        now=time.monotonic()
        if now>deadline:
            print('等待超时，已停止')
            h=None
            continue
        if now<until:
            continue
        x,y,im=frame(h)
        if ready(im):
            if count and not away:
                continue
            if count>=limit:
                print('已回到菜谱，停止')
                h=None
                continue
            a,b=2290,1488
            count+=1
            away=False
            last=None
            print('尝试启动第',count,'锅')
        else:
            if not count:
                h=None
                continue
            away=True
            found=next((i for i,(win,box,ref,_,_) in enumerate(rules)
                        if win==h and matches(crop(im,box,ref.size),ref)),None)
            if found is None or found==last:
                last=found
                continue
            last=found
            a,b=rules[found][-2:]
            print('匹配提示',found+1)
        if not click(h,x+round(a*im.width/2547),y+round(b*im.height/1588)):
            print('取消点击，已停止')
            h=None
        elif not rules and count>=limit:
            print('已发送开始点击，未学习后续操作，停止')
            h=None
        until=now+.65
        deadline=now+120

if __name__=='__main__':
    main()
