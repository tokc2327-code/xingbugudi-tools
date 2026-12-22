import tea as t
from unittest.mock import Mock,patch
from PIL import Image
im=Image.new('RGB',(2547,1588),'white')
for box,ref in zip(t.boxes,t.refs):
    l,y,r,b=box
    im.paste(ref.resize((r-l,b-y)),box)
assert t.ready(im)
for box in t.boxes:
    wrong=im.copy()
    wrong.paste('white',box)
    assert not t.ready(wrong)
blank=Image.new('RGB',im.size)
frames=iter([im,im,im,blank,im,im,blank,im])
real=t.Image.open(t.root/'pair.png')
screen=t.Image.new('RGB',(2560,1600))
screen.paste(real.resize((210,360)),(2310,630))
for i,y in enumerate((755,941)):
    screen.paste(t.counts.crop((0,i*24,50,i*24+24)),(2440,y))
assert t.allowed(screen)
for y in (690,876):
    wrong=screen.copy()
    wrong.paste('blue',(2370,y,2430,y+60))
    assert not t.allowed(wrong)

screen2=screen.copy()
for box,ref in zip(t.boxes,t.refs):
    l,y,r,b=[round(v*s) for v,s in zip(box,(2560/2547,1600/1588)*2)]
    screen2.paste(ref.resize((r-l,b-y)),(l,y))
done=blank.resize(screen.size)
done.paste(t.result.resize((357,70)),(83,1103))
assert t.finished(done) and not t.finished(screen2)
def run(frames,expected):
    t.u=Mock()
    t.u.GetForegroundWindow.return_value=t.u.FindWindowW.return_value=7
    t.click=Mock(return_value=True)
    t.time=Mock()
    t.time.monotonic.side_effect=iter(range(1000))
    keys=iter([119]+[0]*(len(frames)-1)+[121])
    def key(i):
        nonlocal current
        if i==114: current=next(keys)
        return current==i
    current=0
    t.down=key
    seq=iter(frames)
    t.frame=lambda h:(0,0,next(seq))
    with patch('builtins.input',return_value='2'):
        t.main()
    assert t.click.call_count==expected
run([screen2,screen2,done,screen2,screen2,done,screen2],2)
run([screen2,screen2,screen2],1)
wrong=screen2.copy()
wrong.paste('purple',(2370,690,2430,750))
run([screen2,done,wrong],1)
run([wrong],0)
print('PASS')
animation=blank.resize(screen.size)
animation.paste(t.skip_ref.resize((260,57)),(2250,53))
run([screen2,animation,animation,done,screen2,screen2,animation,done,screen2],2)
assert t.u.keybd_event.call_count==4
assert not t.skippable(screen2)
def menu(i,show=False):
    page=t.Image.new('RGB',screen.size)
    page.paste(t.tabs.crop((0,i*16,164,i*16+16)).resize((820,64)),(122,76))
    if show: page.paste(t.cup.resize((120,112)),(132,260))
    return page
def nav(frames,ok,n):
    t.u=Mock()
    t.u.GetForegroundWindow.return_value=t.u.GetAncestor.return_value=7
    t.down=lambda k:False
    t.click=Mock(return_value=True)
    seq=iter(frames[1:])
    t.frame=lambda h:(0,0,next(seq))
    assert t.select_tea(7,0,0,frames[0])==ok
    assert t.click.call_count==n
for i in range(1,4):
    nav([menu(i),menu(0,True),screen2],True,2)
    assert t.click.call_args_list[0].args==(7,162,108)
nav([menu(0),menu(0,True),screen2],True,1)
assert t.u.mouse_event.call_count==1
nav([menu(0,True),menu(0)],False,1)
nav([screen],False,0)
nav([menu(0)]*9,False,0)
print('Navigation PASS')

partial=screen2.copy()
partial.paste('white',(2440,941,2490,965))
run([partial],0)
for idx in (8,12,26,31,48,60):
    sample=screen2.copy()
    sample.paste(t.flowers[idx].resize((88,88)),(2368,681))
    sample.paste(t.counts.crop((0,0,50,24)),(2440,755))
    assert t.allowed(sample)
for color in ('blue','purple','gold'):
    sample=screen2.copy()
    sample.paste(color,(2348,661,2476,789))
    assert not t.allowed(sample)
print('Flower checks PASS')


import swap
fruit_page=screen2.copy()
fruit_page.paste(swap.fruit.crop((240,0,320,80)).resize((88,88)),(2368,681))
assert swap.fruit_slot(fruit_page)
assert not t.allowed(fruit_page)
with patch.object(swap,'replace',return_value=screen2) as replace:
    assert not t.check_materials(7,fruit_page,False)
    replace.assert_not_called()
    assert t.check_materials(7,fruit_page,True)
    replace.assert_called_once()
    replace.return_value=partial
    assert not t.check_materials(7,fruit_page,True)
assert not swap.candidates(fruit_page)
assert not swap.fruit_slot(screen2)
print('Swap PASS')
# Pinned recipes may exchange columns.
for x in (192,456,720):
    page=menu(0)
    page.paste(t.bowl.resize((120,112)),(x-60,260))
    center=t.find_card(page,t.bowl)
    assert center and abs(center[0]-x)<=4 and not t.find_cup(page)
soup=screen2.copy()
soup.paste(t.soup_title,(1049,366))
soup.paste(t.Image.open(t.root/'soup-slots.png'),(2324,645))
assert t.soup_ready(soup) and t.soup_allowed(soup) and not t.ready(soup)
assert not t.soup_ready(screen2)
for color in ('#a181ac','#daac3b'):
    for y in (725,911):
        bad=soup.copy()
        bad.paste(color,(2350,y-60,2470,y+60))
        assert not t.soup_allowed(bad)
print('Soup PASS')
# Simulate the generic reward screen after a soup cook, then reject changed quality.
receipt=t.Image.new('RGB',(768,480))
receipt.paste(t.reward_title,(346,110))
receipt.paste(t.continue_text,(355,437))
receipt=receipt.resize(screen.size)
assert t.reward(receipt,True) and not t.reward(receipt)
t.u=Mock()
t.u.GetForegroundWindow.return_value=t.u.FindWindowW.return_value=7
t.down=lambda k:False
t.click=Mock(return_value=True)
t.time.monotonic.side_effect=iter(range(100))
frames=iter([soup,receipt,soup,bad])
t.frame=lambda h:(0,0,next(frames))
with patch('swap.replace') as replace:
    t.main(2,auto_replace=True,soup=True)
    replace.assert_not_called()
assert [c.args for c in t.click.call_args_list]==[(7,2300,1495),(7,1280,1475)]
print('Soup cycle PASS')
special=t.Image.new('RGB',screen.size)
special.paste(t.fish_special.resize((450,247)),(77,60))
assert t.soup_special(special) and not t.soup_special(soup)
# Start at top, reverse the scroll and locate the soup in row two.
moved=menu(0)
moved.paste(t.bowl.resize((120,112)),(132,568))
t.u=Mock()
t.u.GetForegroundWindow.return_value=t.u.GetAncestor.return_value=7
t.click=Mock(return_value=True)
seq=iter([menu(0),moved,soup])
t.frame=lambda h:(0,0,next(seq))
assert t.select_tea(7,0,0,menu(0),soup=True)
assert [a.args[3] for a in t.u.mouse_event.call_args_list]==[360,-360]
assert t.click.call_count==1 and abs(t.click.call_args.args[2]-624)<=4
print('Bidirectional search PASS')

from layout import SIZES,View
for width,height in SIZES:
    view=View(-100,20,width,height)
    def simulate(source,center=False):
        w=round(height*1.6)
        image=Image.new('RGB',(width,height))
        content=source.resize((w,height))
        if center:image.paste(content,((width-w)//2,0))
        else:
            image.paste(content.crop((0,0,w//2,height)))
            image.paste(content.crop((w//2,0,w,height)),(width-w//2,0))
        return view.normalize(image)

    assert t.ready(simulate(screen2)) and t.allowed(simulate(screen2))
    assert t.soup_ready(simulate(soup)) and t.soup_allowed(simulate(soup))
    assert not t.allowed(simulate(partial)) and not t.soup_allowed(simulate(bad))
    assert not t.allowed(simulate(sample))
    assert t.skippable(simulate(animation)) and t.reward(simulate(receipt,True),True)
    assert t.find_card(simulate(moved),t.bowl)==(192,624)
    assert view.point(1180,1495)==(width//2-100,20+round(height*1475/1600))
    assert view.point(2200,1515)==(width-100-round(height*260/1600),20+round(height*1495/1600))
    assert view.point(330,740)==(round(height*430/1600)-100,20+round(height*720/1600))
    print('Layout PASS',width,height)
try:View(0,0,1366,768)
except ValueError:pass
else:raise AssertionError('Unexpected resolution')

# Captured 2 gold + 3 normal soup rewards, without a visible continue prompt.
mixed=Image.open(t.root/'test-gold-soup.png').convert('RGB')
assert t.reward(mixed,True) and not t.reward(mixed,False)
for box in ((346,110,422,135),(196,202,246,246),(520,202,570,246)):
    missing=mixed.copy()
    missing.paste('black',box)
    assert not t.reward(missing,True)
full=Image.new('RGB',(768,480))
full.paste(mixed)
for width,height in SIZES:
    view=View(0,0,width,height)
    assert t.reward(simulate(full,True),True)
for n in range(6):
    row=mixed.copy()
    for i,x in enumerate((221,302,383,464,545)):
        row.paste(t.soup_icons[int(i<n)],(x-25,202))
    assert t.reward(row,True)
t.u.GetForegroundWindow.return_value=t.u.FindWindowW.return_value=7
t.time.monotonic.side_effect=iter(range(100))
t.click=Mock(return_value=True)
frames=iter([soup,full.resize(soup.size),soup,soup,receipt,soup])
t.frame=lambda h:(0,0,next(frames))
t.main(2,soup=True)
assert [c.args for c in t.click.call_args_list]==[(7,2300,1495),(7,1280,1475)]*2
print('Mixed gold soup PASS')

pot_scene, mixed_row=[Image.open(t.root/f'test-pot{i}.png').convert('RGB').resize(soup.size) for i in (0,1)]
assert not t.golden_pot(soup) and not t.golden_pot(mixed_row)
for width,height in SIZES:
    view=View(0,0,width,height)
    assert t.golden_pot(simulate(pot_scene))
    assert t.reward(simulate(mixed_row,True),True)
assert t.soup_row(mixed_row.resize((768,480)))
t.time.monotonic.side_effect=iter(range(100))
t.click=Mock(return_value=True)
frames=iter([soup,pot_scene,mixed_row,soup,soup,receipt,soup])
t.frame=lambda h:(0,0,next(frames))
t.main(2,soup=True)
assert [c.args[1:] for c in t.click.call_args_list]==[(2300,1495),(1340,1320),(1280,1475),(2300,1495),(1280,1475)]
print('Live golden pot replay PASS')
