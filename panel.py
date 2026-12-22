import tkinter as tk
from threading import Thread,Event
from queue import Queue
import tea as t

win=tk.Tk()
win.title('花茶助手')
bg='#F7F4EB'
ink='#213B35'
green='#216752'
win.configure(bg=bg)
win.resizable(False,False)
def label(text,size,color=ink,bold=False):
    item=tk.Label(win,text=text,fg=color,bg=bg,font=('Microsoft YaHei UI',size,'bold' if bold else 'normal'),anchor='w')
    item.pack(fill='x',padx=30,pady=4)
    return item
label('星布谷地    /    烹饪助手',10,green).pack_configure(pady=(24,0))
label('和煦花果茶',22,ink,True)
label('仅使用已识别的灰底鲜花   ·   两槽均需 5/5',10)
row=tk.Frame(win,bg='white',padx=18,pady=16)
row.pack(fill='x',padx=30,pady=16)
tk.Label(row,text='计划锅数',bg='white',fg=ink,font=('Microsoft YaHei UI',12)).pack(side='left')
qty=tk.Spinbox(row,from_=1,to=99,width=5,font=('Segoe UI',15),justify='center')
qty.pack(side='right')
swap_enabled=tk.BooleanVar(value=True)
tk.Checkbutton(win,text='上槽出现水果时，自动换成灰底鲜花',variable=swap_enabled,
               bg=bg,activebackground=bg,fg=ink,font=('Microsoft YaHei UI',10)).pack(anchor='w',padx=26)
status=label('就绪   ·   请先打开游戏菜谱',12,green,True)
status.configure(wraplength=405,justify='left',height=2)
events=Queue()
cancel=Event()
held=t.down
t.down=lambda k: held(k) or (k==120 and cancel.is_set())
def report(*parts):
    events.put(' '.join(map(str,parts)))
t.print=report
running=False
def worker(n,auto):
    try:
        h=t.u.FindWindowW(None,'星布谷地')
        if not h:
            report('未找到星布谷地窗口')
            return
        t.u.SetForegroundWindow(h)
        t.time.sleep(1)
        if cancel.is_set():return
        if t.u.GetForegroundWindow()!=h:
            report('未能切换至游戏，请先打开菜谱')
            return
        t.main(n,auto_replace=auto)
    except Exception as exc:
        report('已停止',str(exc))
    finally:
        events.put(None)
def start():
    global running
    if running:return
    if not qty.get().isdigit() or not 1<=int(qty.get())<=99:
        status.config(text='请输入 1 到 99 之间的整数')
        return
    running=True
    cancel.clear()
    start_btn.config(state='disabled')
    status.config(text='正在切换到游戏…')
    win.iconify()
    Thread(target=worker,args=(int(qty.get()),swap_enabled.get()),daemon=True).start()
def poll():
    global running
    while not events.empty():
        msg=events.get()
        if msg is None:
            running=False
            start_btn.config(state='normal')
            win.deiconify()
            if cancel.is_set():status.config(text='已停止')
        elif not msg.startswith(('和煦花果茶','打开菜谱后')):
            status.config(text=msg)
    win.after(100,poll)
def button(text,color,fg,fn):
    b=tk.Button(win,text=text,bg=color,fg=fg,command=fn,relief='flat',cursor='hand2',font=('Microsoft YaHei UI',12,'bold'),pady=10)
    b.pack(fill='x',padx=30,pady=4)
    return b
start_btn=button('一键开始烹饪',green,'white',start)
button('停止   ·   F9','#E6EBE4',ink,cancel.set)
label('2560 × 1600    ·    切离游戏自动停止',10,'#586C63').pack_configure(pady=(12,24))
win.protocol('WM_DELETE_WINDOW',lambda:cancel.set() if running else win.destroy())
if __name__=='__main__':
    poll()
    win.mainloop()

