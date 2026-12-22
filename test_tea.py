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
t.frame=lambda h:(0,0,next(frames))
t.u=Mock()
t.u.GetForegroundWindow.return_value=7
t.click=Mock(return_value=True)
t.time=Mock()
t.time.monotonic.side_effect=iter(range(100))
tick=iter([119]+[0]*6+[121])
def key(i):
    global current
    if i==116:
        current=next(tick)
    return i==current
t.down=key
with patch('builtins.input',return_value='2'):
    t.main()
assert t.click.call_count==2
print('PASS')
