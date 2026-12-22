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
run([screen2,screen2,done,screen2,done],2)
run([screen2,screen2,screen2],1)
wrong=screen2.copy()
wrong.paste('purple',(2370,690,2430,750))
run([screen2,done,wrong],1)
run([wrong],0)
print('PASS')
animation=blank.resize(screen.size)
animation.paste(t.skip_ref.resize((260,57)),(2250,53))
run([screen2,animation,animation,done,screen2,animation,done],2)
assert t.u.keybd_event.call_count==4
assert not t.skippable(screen2)
