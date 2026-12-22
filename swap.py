"""Replace only a recognized upper-slot fruit. No cooking actions here."""
import tea as t
from PIL import Image

def load(name):
    return Image.open(t.root/(name+'.png')).convert('RGB')

minus=load('minusmark')
tab=load('tabflower')
alltab=load('alltab')
fruit=load('fruit')
empty=load('emptytop')
columns=(272,408,544,680)

def fruit_slot(im):
    if not t.gray(im,2412,725,54) or t.flower_id(im,2412,725,44) is not None:
        return False
    icon=im.crop((2368,681,2456,769)).convert('RGB').resize((80,80))
    return any(t.error(icon,fruit.crop((x,0,x+80,80)))<22 for x in range(0,480,80))

def active(im):
    r,g,b=im.getpixel((2295,725))[:3]
    return r>200 and 110<g<185 and b<105

def in_flowers(im):
    return t.error(im.crop((85,565,174,675)).convert('RGB'),tab)<12

def in_all(im):
    return t.error(im.crop((84,310,174,408)).convert('RGB'),alltab)<12

def vacant(im):
    return t.error(im.crop((2360,688,2464,760)).convert('RGB'),empty)<10

def marked(im,x,y):
    return t.error(im.crop((x+8,y-60,x+44,y-32)).convert('RGB'),minus)<22

def selected_fruit(im):
    icon=im.crop((2375,695,2449,764)).resize((66,62)).convert('RGB')
    for y in (344,483,622,761,900):
        for x in columns:
            if marked(im,x,y) and t.error(im.crop((x-33,y-27,x+33,y+35)).convert('RGB'),icon)<32:
                return x,y

def ink(patch):
    return {(n%patch.width,n//patch.width) for n,(r,g,b) in enumerate(zip(*[iter(patch.convert('RGB').tobytes())]*3))
            if abs(r-88)<21 and abs(g-66)<21 and abs(b-38)<23}

numbers=load('quantities')
glyphs={i+2:ink(numbers.crop((i*18,0,i*18+18,26))) for i in range(8)}

def stock(im,x,y):
    # Two digits occupy both ends of the label. A single copy has no numeral.
    pixels=ink(im.crop((x+20,y+18,x+54,y+49)))
    if not pixels:return 1
    if sum(px>=25 for px,py in pixels)>=12 and sum(px<=12 for px,py in pixels)>=28:
        return 10  # lower bound
    if sum(px>=18 for px,py in pixels)<20:return 1
    best=(0,0)
    for dx in range(8,13):
        for dy in range(-2,7):
            local={(a-dx,b-dy) for a,b in pixels if dx<=a<dx+18 and dy<=b<dy+26}
            for digit,template in glyphs.items():
                score=2*len(local & template)/(len(local)+len(template))
                best=max(best,(score,digit))
    return best[1] if best[0]>=.69 else 0

def candidates(im):
    if not in_flowers(im):return []
    found=[]
    for x in columns:
        last=0
        for y in range(337,1406,2):
            if y-last<100:continue
            r,g,b=im.getpixel((x-49,y))[:3]
            if abs(r-203)+abs(g-203)+abs(b-198)>12:continue
            if not t.gray(im,x,y,50):continue
            idx=t.flower_id(im,x,y,40)
            if idx is None:continue
            last=y
            options=[]
            for cy in range(y,y+11):
                if not t.gray(im,x,cy,50):continue
                patch=im.crop((x-40,cy-40,x+40,cy+40)).convert('RGB').resize((32,32))
                options.append((t.error(patch,t.flowers[idx]),cy))
            cy=min(options)[1]
            if not marked(im,x,cy):found.append((x,cy,idx))
    found.sort(key=lambda p:p[1])
    ordered=[]
    while found:
        row=[p for p in found if p[1]-found[0][1]<35]
        ordered.extend(sorted(row))
        found=found[len(row):]
    return ordered

def partial_mark(im):
    icon=im.crop((2375,700,2449,754)).resize((66,48)).convert('RGB')
    for x in columns:
        for y in range(322,1408,2):
            r,g,b=im.getpixel((x+12,y-46))[:3]
            if r<190 or g>175 or b>135:continue
            if not marked(im,x,y):continue
            if t.error(im.crop((x-33,y-22,x+33,y+26)).convert('RGB'),icon)<30:
                return x,y
    return None

def partial(im):
    return active(im) and (in_all(im) or in_flowers(im)) and t.flower_id(im,2412,725,44) is not None and not t.allowed(im)

def replace(h,log=print):
    def check():
        if t.down(120) or t.u.GetForegroundWindow()!=h:raise ValueError('已停止或离开游戏')
    def read(delay=0):
        for _ in range(round(delay*20)):
            check()
            t.time.sleep(.05)
        check()
        x,y,im=t.frame(h)
        if im.size!=(2560,1600) or (x,y)!=origin:raise ValueError('窗口变化')
        return im
    def tap(a,b,delay=.45):
        check()
        if not t.click(h,ox+a,oy+b):raise ValueError('点击未通过前台检查')
        return read(delay)
    def wheel(delta):
        check()
        p=t.w.POINT(*t.mapped(h,ox+480,oy+1010))
        if t.u.GetAncestor(t.u.WindowFromPoint(p),2)!=h or not t.u.SetCursorPos(p.x,p.y):raise ValueError('列表被遮挡')
        t.time.sleep(.15)
        check()
        if not t.same_window(h):raise ValueError("窗口变化")
        t.u.mouse_event(2048,0,0,delta,0)
        return read(.6)
    ox,oy,im=t.frame(h)
    origin=(ox,oy)

    if im.size!=(2560,1600) or t.flower_id(im,2412,911,44) is None:
        raise ValueError('下槽未确认')
    lower=im.crop((2370,875,2450,945))
    if fruit_slot(im):
        if t.ready(im):im=tap(2456,677,.9)
        if not active(im):raise ValueError('上槽未高亮')
        if in_flowers(im):im=tap(128,357,.8)
        if not in_all(im) or not active(im):raise ValueError('未确认全部分类')
        pos=selected_fruit(im)
        if not pos:raise ValueError('未找到对应水果的减号')
        a,b=pos
        log('撤下水果',a,b)
        for _ in range(5):
            if vacant(im) or partial(im):break
            if not active(im) or not in_all(im) or not marked(im,a,b):raise ValueError('选中状态变化')
            im=tap(a+26,b-46)
    if not active(im) or not (vacant(im) or partial(im)):raise ValueError('未确认上槽状态')
    if in_all(im):im=tap(128,620,.8)
    if not in_flowers(im):raise ValueError('未进入鲜花栏')
    def move(im,delta):
        old=im.crop((210,330,744,1420))
        new=wheel(delta)
        diff=t.error(old,new.crop((210,330,744,1420)))
        log('下滚一格' if delta<0 else '上滚一格',round(diff,2))
        return new,diff>=1
    if partial(im):
        for step in range(26):
            if not active(im) or not in_flowers(im):raise ValueError('上槽未选中')
            pos=partial_mark(im)
            if pos:
                a,b=pos
                log('撤回上槽余花',a,b)
                for _ in range(5):
                    if vacant(im):break
                    if not active(im) or not marked(im,a,b):break
                    im=tap(a+26,b-46)
                if vacant(im):break
                if not partial(im):raise ValueError('未确认剩余花')
                continue
            im,moved=move(im,-120)
            if not moved:break
        if not vacant(im):raise ValueError('未找到上槽余花')
    for _ in range(26):
        im,moved=move(im,120)
        if not moved:break

    tried=[]
    for step in range(25):
        if not active(im) or not in_flowers(im) or not vacant(im):raise ValueError('未确认鲜花栏或空槽')
        log('扫描鲜花',step)
        for x,y,i in candidates(im):
            if any(t.error(t.flowers[i],t.flowers[j])<12 for j in tried):continue
            if not t.gray(im,x,y,50) or marked(im,x,y):continue
            if stock(im,x,y)<5:continue
            log('尝试灰底花',i,x,y)
            for k in range(5):
                if not active(im) or not in_flowers(im):raise ValueError('槽位变化')
                if k and (not marked(im,x,y) or t.flower_id(im,2412,725,44) is None):break
                im=tap(x,y)
                if t.allowed(im):break
            if t.allowed(im):
                if t.error(lower,im.crop((2370,875,2450,945)))>8:raise ValueError('下槽变化')
                im=tap(2440,80,1.2)
                if not t.ready(im) or not t.allowed(im):raise ValueError('返回后复核失败')
                log('双槽已核对')
                return im
            tried.append(i)
            for _ in range(5):
                if vacant(im):break
                if not active(im) or not in_flowers(im) or not marked(im,x,y):raise ValueError('无法撤回不足五份的花')
                im=tap(x+26,y-46)
            if not vacant(im):raise ValueError('未清空')
        im,moved=move(im,-120)
        if not moved:break
    raise ValueError('没有找到够五份的已识别灰底花')




