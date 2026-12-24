import os
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from engine import ROOT, run

class Manager:
    def __init__(self, root):
        self.root = root
        root.title('Lmod for Windows')
        root.geometry('980x640')
        root.minsize(840,520)
        root.configure(bg='#f2f5fa')
        self.env = dict(os.environ)
        self.names = []
        self.query = tk.StringVar()
        self.count = tk.StringVar()
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10),background='#f2f5fa',foreground='#172943')
        style.configure('TButton',padding=(12,7),background='#ffffff')
        style.configure('Primary.TButton',background='#096956',foreground='white')
        style.map('Primary.TButton',background=[('active','#0c8068')])
        style.configure('Treeview',rowheight=31,background='white',fieldbackground='white')
        style.map('Treeview',background=[('selected','#d5e8fc')],foreground=[('selected','#132845')])
        header = tk.Frame(root,bg='#132845',padx=23,pady=16)
        header.pack(fill='x')
        tk.Label(header,text='Lmod   /   Environment modules',font=('Segoe UI Semibold',16),
                 bg='#132845',fg='white').pack(side='left')
        ttk.Button(header,text='Open PowerShell',command=self.shell,style='Primary.TButton').pack(side='right')
        body=ttk.Frame(root,padding=20)
        body.pack(fill='both',expand=True)
        tools=ttk.Frame(body)
        tools.pack(fill='x',pady=(0,15))
        ttk.Label(tools,text='Search').pack(side='left')
        search=ttk.Entry(tools,textvariable=self.query)
        search.pack(side='left',fill='x',expand=True,padx=10,ipady=4)
        search.focus()
        self.query.trace_add('write',lambda *_:self.filter())
        for label,action in [('Add folder',self.add),('Refresh',self.refresh),
                             ('Save collection',lambda:self.collection('save')),
                             ('Restore',lambda:self.collection('restore'))]:
            ttk.Button(tools,text=label,command=action).pack(side='left',padx=3)
        panels=ttk.Panedwindow(body,orient='horizontal')
        panels.pack(fill='both',expand=True)
        left,right=ttk.Frame(panels),ttk.Frame(panels,padding=(14,0,0,0))
        panels.add(left,weight=1)
        panels.add(right,weight=1)
        ttk.Label(left,textvariable=self.count).pack(anchor='w',pady=(0,8))
        bar=ttk.Frame(left)
        bar.pack(side='bottom',fill='x',pady=10)
        self.toggle=ttk.Button(bar,text='Load',style='Primary.TButton',command=self.change)
        self.toggle.pack(side='left')
        ttk.Button(bar,text='Purge',command=lambda:self.apply(['purge'])).pack(side='right')
        self.tree=ttk.Treeview(left,columns=('name','state'),show='headings',selectmode='browse')
        for col,title,width in [('name','Module',250),('state','Status',100)]:
            self.tree.heading(col,text=title,anchor='w')
            self.tree.column(col,width=width)
        scroll=ttk.Scrollbar(left,command=self.tree.yview)
        scroll.pack(side='right',fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill='both',expand=True)
        self.tree.tag_configure('loaded',foreground='#08705a',font=('Segoe UI Semibold',10))
        self.tree.bind('<<TreeviewSelect>>',self.select)
        self.tree.bind('<Return>',self.change)
        ttk.Label(right,text='Module details',font=('Segoe UI Semibold',12)).pack(anchor='w',pady=(0,8))
        self.info=tk.Text(right,width=42,wrap='word',font=('Consolas',10),padx=14,pady=12,
                          relief='flat',fg='#20334b',state='disabled')
        self.info.pack(fill='both',expand=True)
        ttk.Label(right,text='Changes apply to new PowerShell sessions opened here.',
                  wraplength=380).pack(anchor='w',pady=12)
        self.refresh()

    def display(self,text):
        self.info.configure(state='normal')
        self.info.delete('1.0','end')
        self.info.insert('end',text.strip())
        self.info.configure(state='disabled')

    def refresh(self):
        try:
            _,text=run(['-t','avail'],self.env)
            self.loaded=set(filter(None,self.env.get('LOADEDMODULES','').split(':')))
            self.names=sorted(self.loaded | {s.strip() for s in text.splitlines()
                             if s.strip() and not s.endswith(('/',':')) and not s.startswith(' ')})
            self.filter()
        except Exception as exc:
            messagebox.showerror('Discovery failed',str(exc))

    def filter(self):
        current=self.tree.focus()
        self.tree.delete(*self.tree.get_children())
        for name in self.names:
            if self.query.get().lower() in name.lower():
                active=name in self.loaded
                self.tree.insert('','end',iid=name,values=(name,'Loaded' if active else 'Available'),
                                 tags=('loaded',) if active else ())
        rows=self.tree.get_children()
        self.count.set(f'{len(rows)} shown     /     {len(self.loaded)} loaded')
        if rows:
            key=current if current in rows else rows[0]
            self.tree.focus(key)
            self.tree.selection_set(key)
            self.tree.see(key)
        else:
            self.display('No matching modules. Add a folder containing modulefiles.')
            self.toggle.configure(state='disabled')

    def select(self,*_):
        name=self.tree.focus()
        if not name: return
        self.toggle.configure(state='normal',text='Unload' if name in self.loaded else 'Load')
        try:
            self.display(run(['show',name],self.env)[1])
        except Exception as exc:
            self.display(str(exc))

    def change(self,*_):
        name=self.tree.focus()
        if name: self.apply(['unload' if name in self.loaded else 'load',name])

    def apply(self,args):
        try:
            self.env,msg=run(args,self.env)
            self.refresh()
            if msg.strip(): messagebox.showinfo('Lmod',msg.strip())
        except Exception as exc:
            messagebox.showerror('Lmod',str(exc))

    def add(self):
        folder=filedialog.askdirectory(title='Choose a trusted modulefile folder')
        if folder: self.apply(['use',folder])

    def collection(self,action):
        name=simpledialog.askstring(action.title()+' collection','Collection name',initialvalue='default')
        if name: self.apply([action,name])

    def shell(self):
        exe=os.path.join(os.environ['SystemRoot'],'System32','WindowsPowerShell','v1.0','powershell.exe')
        subprocess.Popen([exe,'-NoExit','-NoProfile','-File',str(ROOT/'shell.ps1')],
                         env=self.env,creationflags=subprocess.CREATE_NEW_CONSOLE)

if __name__=='__main__':
    window=tk.Tk()
    Manager(window)
    window.mainloop()

