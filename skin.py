"""Render the desktop panel at logical resolution with supersampled controls."""
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parent
W,H=1000,650
S=2
brown='#59412d'
cream='#fffae3'
muted='#806e53'
yellow='#ffce58'
green='#578246'
def xy(*v):return tuple(round(q*S) for q in v)
@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',size*S)

@lru_cache(None)
def backdrop():
    im=Image.new('RGB',xy(W,H),'#85b8b2')
    d=ImageDraw.Draw(im)
    for y in range(0,660,32):
        for x in range(0,520,32):
            if (x+y)%64==0:d.rectangle(xy(x,y,x+32,y+32),'#8ebeb6')
    kitchen=Image.open(ROOT/'yunguo.png').resize(xy(554,H),Image.Resampling.LANCZOS)
    mask=Image.new('L',kitchen.size,255)
    for x in range(34*S):
        ImageDraw.Draw(mask).line((x,0,x,H*S),int(255*x/(34*S)))
    im.paste(kitchen,xy(446,0),mask)
    return im

def draw(state,scale=1):
    im=backdrop().copy()
    d=ImageDraw.Draw(im,'RGBA')
    hot=state.get('hot','')
    def box(x,y,r,b,c,rad=16):
        d.rounded_rectangle(xy(x,y,r,b),rad*S,fill=c)
    def circle(x,y,r,c):
        d.ellipse(xy(x-r,y-r,x+r,y+r),fill=c)
    def line(points,c,w=3):
        d.line([xy(*p) for p in points],fill=c,width=w*S,joint='curve')
    def text(x,y,s,n=16,c=brown,bold=True,anchor='lm'):
        d.text(xy(x,y),str(s),font=font(n,bold),fill=c,anchor=anchor)
    def star(x,y,r,c):
        d.polygon([xy(x+a*r,y+b*r) for a,b in [(0,-1),(.25,-.23),(.85,0),(.25,.23),(0,1),(-.25,.23),(-.85,0),(-.25,-.23)]],fill=c)
    def flower(x,y,r,color):
        for a,b in [(0,-1),(.95,-.31),(.59,.81),(-.59,.81),(-.95,-.31)]:
            circle(x+a*r*.55,y+b*r*.55,r*.48,color)
        circle(x,y,r*.32,'#e6a841')
    def switch(y,on,key):
        box(371,y-14,425,y+14,'#80a94e' if on else '#b8ab91',14)
        circle(411 if on else 385,y,11,'white' if hot==key else cream)
        if on:line([(380,y),(384,y+4),(390,y-4)],cream,2)
    # The ochre ribbon and recipe sheet share the game's palette.
    d.polygon([xy(*p) for p in [(0,26),(445,26),(430,55),(445,85),(0,85)]],fill='#b67833')
    box(22,19,276,86,'#95602a',30)
    box(22,15,276,82,yellow,30)
    circle(60,45,20,brown)
    for i in (-9,0,9):circle(60+i,43,6,cream)
    box(50,44,70,56,cream,3)
    line([(51,52),(69,52)],brown,1)
    text(89,47,'云果烹饪',28)
    star(245,42,11,'#fff2b2')
    text(345,55,'选择菜谱',17,cream,True,'mm')
    box(25,115,466,625,'#27544958',36)
    box(23,105,464,616,'#eadcb6',36)
    box(23,100,464,610,cream,36)
    soup=state.get('soup',False)
    for left,key,name,path in [(40,'tea','和煦花果茶','teacup.png'),(249,'soup','时鱼汤','soup.png')]:
        chosen=soup==(key=='soup')
        box(left,118,left+198,223,'#d69836' if chosen else '#eadfbf',23)
        box(left+4,122,left+194,219,'#ffdf86' if chosen else '#fff1bd' if hot==key else '#f4ecd3',19)
        icon=Image.open(ROOT/path).resize(xy(72,72),Image.Resampling.LANCZOS)
        mask=Image.new('L',icon.size)
        ImageDraw.Draw(mask).ellipse((0,0,143,143),255)
        im.paste(icon,xy(left+10,135),mask)
        text(left+88,157,name,18)
        text(left+88,186,'每次 5 份',14,muted)
        if chosen:
            circle(left+180,133,12,'#84a342')
            line([(left+174,133),(left+178,137),(left+185,129)],cream,3)

    box(51,233,133,276,'#dfa13d',12)
    box(53,235,131,274,'#fffefa',10)
    text(92,253,state['n'] or '',22,brown,True,'mm')
    text(144,253,'次（每次 5 份）',18)
    text(431,253,'共 '+str(state['n']*5)+' 份',18,'#966017',True,'rm')
    box(51,282,436,341,'#e9dfc0',29)
    for x,k in [(81,'minus'),(406,'plus')]:
        circle(x,312,23,'#ffda74' if hot==k else cream)
        line([(x-9,312),(x+9,312)],brown,4)
        if k=='plus':line([(x,303),(x,321)],brown,4)
    for j,n in enumerate((1,5,10,20)):
        x=116+j*64
        chosen=state['n']==n
        box(x,292,x+58,332,yellow if chosen else '#f8efd1' if hot==str(n) else '#e9dfc0',19)
        text(x+29,310,n,19,brown if chosen else muted,True,'mm')
    for x in range(57,433,10):line([(x,366),(x+5,366)],'#e1d5ae',2)
    if soup:
        circle(75,414,24,'#d7ecea')
        d.ellipse(xy(60,406,84,422),fill='#4d8b94')
        d.polygon([xy(79,414),xy(90,406),xy(90,422)],fill='#4d8b94')
        circle(66,412,2,cream)
        text(111,402,'仅使用灰底鱼',20)
        text(111,429,'星级不限，遇紫底或金底停止',15,muted,False)
    else:
        circle(75,414,24,'#e4ecbf')
        flower(75,414,16,'#fffef2')
        text(111,402,'自动替换水果',20)
        text(111,429,'只选够 5 份的灰底花',15,muted,False)
        switch(415,state['swap'],'swap')
    circle(75,493,24,'#f8e4af')
    for x in (64,75):d.polygon([xy(x,484),xy(x+10,493),xy(x,502)],fill='#ae7730')
    text(111,481,'跳过动画',20)
    text(111,508,'出现跳过提示时按 Esc',15,muted,False)
    switch(494,state['skip'],'skip')
    box(49,546,438,588,'#f1ebd4',20)
    text(67,566,state.get('check','等待游戏到前台'),13,'#aa4c25' if state.get('blocked') else muted)
    text(418,566,'重新检测',13,'#a0621e',True,'rm')
    # Compact history button and cooking controls
    box(773,15,974,72,'#3a3028' if hot!='records' else '#664c34',26)
    box(805,31,826,55,cream,4)
    for y in (37,43,49):line([(809,y),(821,y)],brown,2)
    text(841,42,'烹饪记录',19,cream)
    box(502,449,974,536,'#322b26e6',25)
    circle(531,476,7,'#b5df67' if not state.get('error') else '#ffa977')
    text(549,475,state['status'][:19],16,cream)
    text(951,475,str(state['done'])+' / '+str(state['n'])+' 次',15,yellow,True,'rm')
    box(526,502,950,513,'#766654',6)
    if state['done']:box(526,502,526+424*min(1,state['done']/state['n']),513,yellow,6)
    box(502,561,651,624,'#463429',31)
    box(502,555,651,618,'#fff5d5' if hot!='stop' else '#ffe19c',31)
    text(577,585,'停止  F9',20,brown,True,'mm')
    box(668,561,974,624,'#ae722e',31)
    box(668,555,974,618,'#ffdf80' if hot=='start' else yellow,31)
    circle(709,586,22,'#df9034')
    d.polygon([xy(704,576),xy(704,596),xy(719,586)],fill=cream)
    text(833,584,('等待游戏' if '切到游戏' in state['status'] else '烹饪中') if state['busy'] else '开始烹饪',26,brown,True,'mm')
    star(946,580,11,cream)
    return im.resize((int(W*scale),int(H*scale)),Image.Resampling.LANCZOS)
