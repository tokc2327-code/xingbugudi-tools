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
    with patch.object(p,'inspect_game',return_value=(True,'OK')), patch.object(p,'request_game'), patch.object(p,'Thread') as thread:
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
p.cancel.clear()
with patch.object(p.t,'u') as api, patch.object(p.t,'time') as clock, patch.object(p.t,'main') as run, patch.object(p,'report') as say:
    api.FindWindowW.return_value=7
    api.IsIconic.return_value=True
    p.request_game()
    api.ShowWindowAsync.assert_called_once_with(7,9)
    api.SetForegroundWindow.assert_called_once_with(7)
    api.IsIconic.return_value=False
    api.GetAsyncKeyState.return_value=0
    clock.monotonic.return_value=0
    api.GetForegroundWindow.side_effect=[3,3,7,7,7,7,7,7]
    with patch.object(p.t,'geometry'):
        p.worker(10,False,True,True)
    run.assert_called_once_with(10,auto_replace=False,skip_animation=True,soup=True)
    run.reset_mock()
    clock.monotonic.side_effect=[0,21]
    p.worker(10,False,True,True)
    say.assert_called_with('等待超时，未开始烹饪')
    clock.monotonic.side_effect=None
    p.cancel.set()
    p.worker(10,False,True,True)
    say.assert_called_with('已取消启动')
    run.assert_not_called()
print('Focus PASS')

with patch.object(p.ctypes.windll.shell32,'IsUserAnAdmin',return_value=False) as admin, patch.object(p.t,'u') as api:
    assert not p.inspect_game()[0]
    admin.return_value=True
    api.FindWindowW.return_value=0
    assert not p.inspect_game()[0]
    api.FindWindowW.return_value=8
    api.IsIconic.return_value=False
    with patch.object(p.t,'geometry',side_effect=ValueError('不支持')):
        assert not p.inspect_game()[0]
    with patch.object(p.t,'geometry',return_value=p.t.View(0,0,1920,1080)):
        assert '1920×1080' in p.inspect_game()[1]
print('Preflight PASS')
