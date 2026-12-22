import tempfile
from pathlib import Path
from unittest.mock import patch,Mock
import panel as p

with tempfile.TemporaryDirectory() as tmp:
    p.LOG=Path(tmp)/'test.csv'
    root=p.tk.Tk()
    root.withdraw()
    ui=p.Panel(root)
    def press(k):
        x,y,r,b=ui.controls[k]
        event=Mock(x=(x+r)*ui.scale/2,y=(y+b)*ui.scale/2)
        assert ui.which(event)==k
        ui.action(k)
    press('minus')
    assert ui.state['n']==1
    ui.entry.delete(0,'end')
    ui.entry.insert(0,'37')
    assert ui.state['n']==37
    ui.entry.insert('end','a')
    assert ui.state['n']==37
    ui.entry.delete(0,'end')
    press('start')
    assert not ui.state['busy']
    press('20')
    press('plus')
    assert ui.state['n']==21
    ui.value.set('999')
    press('plus')
    assert ui.state['n']==999
    press('10')
    press('soup')
    assert ui.state['soup'] and not ui.which(Mock(x=410*ui.scale,y=415*ui.scale))
    press('tea')
    assert not ui.state['soup']
    press('skip')
    press('swap')
    with patch.object(p,'Thread') as thread:
        press('start')
        assert thread.call_args.kwargs['args']==(10,False,False,False)
        press('start')
        assert thread.call_count==1
        press('stop')
        assert p.cancel.is_set()
        p.report('识别到菜品结算',3,'/',10)
        p.events.put(None)
        ui.poll()
        assert ui.state['done']==3 and not ui.state['busy']
    assert any(row[1]=='花茶' and row[2]=='3' for row in p.history_rows())
    press('records')
    assert any(isinstance(c,p.tk.Toplevel) for c in root.winfo_children())
    root.destroy()
print('Panel PASS')



