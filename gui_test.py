from desktop import Manager, tk
from tkinter import messagebox
errors=[]
messagebox.showerror=lambda *a:errors.append(a)
messagebox.showinfo=lambda *a:None
root=tk.Tk()
root.withdraw()
manager=Manager(root)
root.update()
assert not errors,errors
manager.query.set('demo/1.0')
root.update()
assert manager.tree.focus()=='demo/1.0'
manager.toggle.invoke()
root.update()
assert manager.env.get('DEMO')=='yes',errors
assert manager.toggle.cget('text')=='Unload'
manager.toggle.invoke()
root.update()
assert 'DEMO' not in manager.env,errors
root.destroy()
print('GUI load/unload passed')
