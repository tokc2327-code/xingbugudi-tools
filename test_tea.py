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
