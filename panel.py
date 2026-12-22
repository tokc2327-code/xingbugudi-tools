"""Desktop interface. All Tk calls run on the main thread."""
import csv
import datetime as dt
from queue import Queue
from threading import Event, Thread
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import ImageTk
import tea as t
import skin

import os,sys,ctypes
from pathlib import Path
FROZEN=getattr(sys,'frozen',False)
DATA=Path(os.environ['LOCALAPPDATA'])/'YunguoCooking' if FROZEN else t.root
LOG=DATA/'面板记录.csv'

def inspect_game():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        return False,'请以管理员身份重新运行'
    h=t.u.FindWindowW(None,'星布谷地')
    if not h:return False,'请先打开中文版星布谷地'
    if t.u.IsIconic(h):return True,'游戏已最小化，开始时恢复'
    try:
        v=t.geometry(h)
    except ValueError as exc:
        return False,str(exc)
    return True,f'{v.width}×{v.height} · 游戏和权限正常'

events=Queue()
cancel=Event()
held=t.down
t.down=lambda k: held(k) or (k==120 and cancel.is_set())
def report(*parts):
    events.put(' '.join(map(str,parts)))
t.print=report

def await_game(h,timeout=20):
    end=t.time.monotonic()+timeout
    stable=0
    remaining=None
    while t.time.monotonic()<end:
        if t.down(120):
            report('已取消启动')
            return False
        if t.u.FindWindowW(None,'星布谷地')!=h:
            report('游戏窗口已关闭')
            return False
        if t.u.GetForegroundWindow()==h and not t.u.IsIconic(h):
            stable+=1
            if stable>=5:return True
        else:
            stable=0
            seconds=int(end-t.time.monotonic())+1
            if remaining!=seconds:
                remaining=seconds
                report(f'请切到游戏菜谱，剩余 {seconds} 秒')
        t.time.sleep(.1)
    report('等待超时，未开始烹饪')
    return False

def worker(n,swap,skip,soup):
    try:
        h=t.u.FindWindowW(None,'星布谷地')
        if not h:
            report('未找到星布谷地窗口')
            return
        if not await_game(h):return
        capture_view=t.geometry(h)
        t.capture.locked=capture_view
        report('游戏已就绪，正在检查菜谱')
        if t.down(120) or t.u.GetForegroundWindow()!=h:
            report('已切离游戏，未开始烹饪')
            return
        t.main(n,auto_replace=swap,skip_animation=skip,soup=soup)
    except Exception as exc:
        report('已停止',str(exc))
    finally:
        t.capture.locked=None
        events.put(None)

def request_game():
    h=t.u.FindWindowW(None,'星布谷地')
    if h:
        if t.u.IsIconic(h):t.u.ShowWindowAsync(h,9)
        t.u.SetForegroundWindow(h)


def history_rows():
    rows=[]
    for folder in sorted((t.root/'实测资料').glob('20*-*')):
        f=folder/'log.txt'
        if not f.is_file():continue
        lines=f.read_text(encoding='utf8',errors='replace').splitlines()
        try:stamp=dt.datetime.strptime(folder.name,'%Y%m%d-%H%M%S').strftime('%Y-%m-%d %H:%M')
        except ValueError:continue
        done={s.split()[2] for s in lines if len(s.split())>=3 and s.split()[1] in ('GOLD','DONE','REWARD')}
        rows.append((stamp,'实测',str(len(done)),'按日志确认结算'))
    if LOG.exists():
        with LOG.open(encoding='utf-8-sig',newline='') as f:
            rows.extend(r for r in csv.reader(f) if len(r)==4)
    return sorted(rows,key=lambda r:r[0],reverse=True)

class Panel:
    def __init__(self,win):
        self.win=win
        win.title('云果烹饪助手  ·  和煦花果茶 / 时鱼汤')
        win.resizable(False,False)
        win.iconbitmap(default=str(t.root/'teacup.ico'))

        self.scale=min(1.5,win.winfo_screenwidth()/1060,(win.winfo_screenheight()-95)/650,
                       max(1,win.winfo_fpixels('1i')/96))
        w,h=int(1000*self.scale),int(650*self.scale)
        self.view=tk.Canvas(win,width=w,height=h,highlightthickness=0)
        self.view.pack()
        self.item=self.view.create_image(0,0,anchor='nw')
        self.state=dict(n=1,soup=False,swap=True,skip=True,busy=False,done=0,hot='',status='打开游戏菜谱后，点开始自动切回')
        self.controls={'tea':(40,118,238,223),'soup':(249,118,447,223),'quantity':(51,233,133,276),'minus':(55,287,108,338),'plus':(379,287,432,338),
                       'swap':(46,376,440,451),'skip':(46,456,440,532),
                       'check':(33,543,452,593),'records':(773,15,974,72),'stop':(502,555,651,624),'start':(668,555,974,624)}
        for j,n in enumerate((1,5,10,20)):self.controls[str(n)]=(116+64*j,291,174+64*j,333)
        self.value=tk.StringVar(value='1')
        self.entry=tk.Entry(self.view,textvariable=self.value,justify='center',relief='flat',bd=0,
            bg='#fffefa',fg=skin.brown,font=('Microsoft YaHei UI',-round(22*self.scale),'bold'),
            validate='key',validatecommand=(win.register(lambda v:v=='' or (v.isascii() and v.isdigit() and len(v)<=3)),'%P'))
        self.entry.place(x=round(57*self.scale),y=round(238*self.scale),width=round(70*self.scale),height=round(33*self.scale))
        self.value.trace_add('write',self.edited)
        self.entry.bind('<Return>',lambda e:self.view.focus_set())
        self.entry.bind('<FocusIn>',lambda e:self.entry.after_idle(lambda:self.entry.selection_range(0,'end')))
        self.view.bind('<Motion>',self.hover)
        self.view.bind('<Leave>',lambda e:self.hot(''))
        self.view.bind('<Button-1>',lambda e:self.action(self.which(e)))
        win.bind('<F9>',lambda e:self.action('stop'))
        win.bind('<Left>',lambda e:None if e.widget==self.entry else self.action('minus'))
        win.bind('<Right>',lambda e:None if e.widget==self.entry else self.action('plus'))
        win.protocol('WM_DELETE_WINDOW',self.close)
        self.check()
        self.paint()
        win.after(120,self.poll)
    def check(self):
        ok,msg=inspect_game()
        self.state.update(check=msg,blocked=not ok)
        return ok
    def edited(self,*_):
        if self.state['busy']:return
        val=int(self.value.get() or 0)
        self.state.update(n=val,done=0,error=not val,status='请输入 1～999 次' if not val else '已设置 '+str(val)+' 次，共 '+str(val*5)+' 份')
        self.view.after_idle(self.paint)
    def paint(self):
        self.photo=ImageTk.PhotoImage(skin.draw(self.state,self.scale))
        self.view.itemconfig(self.item,image=self.photo)
    def which(self,e):
        x,y=e.x/self.scale,e.y/self.scale
        return next((k for k,(a,b,c,d) in self.controls.items() if a<=x<=c and b<=y<=d and not (k=='swap' and self.state['soup'])),'')
    def hot(self,key):
        if key!=self.state['hot']:
            self.state['hot']=key
            self.view.config(cursor='hand2' if key else '')
            self.paint()
    def hover(self,e):self.hot(self.which(e))
    def action(self,key):
        s=self.state
        if not key:return
        if key=='stop':
            if s['busy']:cancel.set()
            else:s['status']='当前没有烹饪任务'
        elif s['busy']:return
        elif key in ('tea','soup'):
            s.update(soup=key=='soup',done=0,status='已选时鱼汤' if key=='soup' else '已选和煦花果茶',error=False)
        elif key=='check':
            ok=self.check()
            s.update(status='环境正常，打开菜谱即可开始' if ok else '支持 1080p、1440p、1600p' if '不支持' in s['check'] else s['check'],error=not ok)
        elif key=='quantity':self.entry.focus_set()
        elif key=='records':
            self.history()
            return
        elif key in ('swap','skip'):s[key]=not s[key]
        elif key=='start':
            if not 1<=s['n']<=999:return
            if not self.check():
                self.action('check')
                return
            cancel.clear()
            self.entry.config(state='readonly')
            s.update(busy=True,done=0,status='正在切换至游戏',error=False,hot='')
            request_game()
            Thread(target=worker,args=(s['n'],s['swap'] and not s['soup'],s['skip'],s['soup']),daemon=True).start()
        elif key in ('minus','plus') or key.isdecimal():
            val=int(key) if key.isdecimal() else s['n']+(1 if key=='plus' else -1)
            self.value.set(str(max(1,min(999,val))))
        self.paint()
    def history(self):
        dlg=tk.Toplevel(self.win)
        dlg.title('烹饪记录')
        dlg.configure(bg=skin.cream)
        dlg.transient(self.win)
        dlg.grab_set()
        tk.Label(dlg,text='烹饪记录',font=('Microsoft YaHei UI',17,'bold'),fg=skin.brown,bg=skin.cream).pack(anchor='w',padx=20,pady=14)
        rows=history_rows()
        table=ttk.Treeview(dlg,columns=('时间','来源','已结算次数','说明'),show='headings',height=15)
        for col,width in zip(table['columns'],(160,80,110,360)):
            table.heading(col,text=col)
            table.column(col,width=width,anchor='center')
        for row in rows:table.insert('','end',values=row)
        if not rows:table.insert('','end',values=('','','','暂无记录'))
        table.pack(padx=20,pady=(0,20))
    def poll(self):
        s=self.state
        changed=False
        while not events.empty():
            msg=events.get()
            if msg is None:
                s['busy']=False
                self.entry.config(state='normal')
                if cancel.is_set():s['status']='已手动停止'
                s['error']=s['done']<s['n']
                self.check()
                self.win.deiconify()
                try:
                    LOG.parent.mkdir(parents=True,exist_ok=True)
                    with LOG.open('a',encoding='utf-8-sig',newline='') as f:
                        csv.writer(f).writerow([dt.datetime.now().strftime('%Y-%m-%d %H:%M'),'时鱼汤' if s['soup'] else '花茶',s['done'],s['status']])
                except OSError:messagebox.showwarning('烹饪记录','无法保存本次记录，请检查文件权限。')
            elif not msg.startswith(('和煦花果茶','时鱼汤 |','打开菜谱后')):
                if msg.startswith('游戏已就绪'):self.win.iconify()
                if msg.startswith('识别到菜品结算'):s['done']=int(msg.split()[1])
                s['status']=msg
            changed=True
        if changed and (not s['busy'] or self.win.state()=='normal'):self.paint()
        self.win.after(120,self.poll)
    def close(self):
        if self.state['busy']:cancel.set()
        else:self.win.destroy()

if __name__=='__main__':
    smoke='--self-test' in sys.argv
    if FROZEN and not smoke and not ctypes.windll.shell32.IsUserAnAdmin():
        # The elevated copy must unpack into its own directory.
        os.environ['PYINSTALLER_RESET_ENVIRONMENT']='1'
        ctypes.windll.shell32.ShellExecuteW.restype=ctypes.c_void_p
        result=ctypes.windll.shell32.ShellExecuteW(None,'runas',sys.executable,None,None,1)
        if not result or result<=32:ctypes.windll.user32.MessageBoxW(None,'请右键选择以管理员身份运行','云果烹饪助手',48)
        sys.exit(0)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Xingbugudi.Yunguo.Cooking')
    try:
        skin.font(14,True)
        skin.font(14,False)
    except OSError:
        ctypes.windll.user32.MessageBoxW(None,'请安装简体中文补充字体（微软雅黑），然后重新打开助手。','云果烹饪助手',48)
        sys.exit(1)
    root=tk.Tk()
    if smoke:root.withdraw()
    app=Panel(root)
    if smoke:
        import swap
        app.action('soup')
        root.update_idletasks()
        root.destroy()
    else:root.mainloop()
