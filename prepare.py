from pathlib import Path
import shutil
for folder in ('src','tools','messageDir','shells'):
    shutil.copytree('upstream/'+folder,'vendor/'+folder,dirs_exist_ok=True,
        ignore=lambda d,n:[f for f in n if Path(d,f).is_file() and not f.endswith(('.lua','.tcl'))])
shutil.copy('upstream/License','vendor/License')
def patch(name,old,new):
    p=Path('vendor/src',name)
    s=p.read_text(encoding='utf8')
    assert old in s
    p.write_text(s.replace(old,new),encoding='utf8')
patch('lmod.in.lua','   initialize_lmod()','''   initialize_lmod()
   runTCLprog = function(prog, args) return win.tcl(prog,args) end
   require("MT").setHashSum = function(self)
      for _,v in pairs(self.mT) do
         if v.status == "active" then v.hash = win.digest(v.fn) end
      end
   end''')
patch('loadModuleFile.lua','concatTbl(A," "))','A)')
patch('tcl2lua.tcl','eval main $argv','main {*}$argv')
patch('tcl2lua.tcl','puts stdout "$my_output"','set ::translated $my_output')


# The Unix diagnostic helper spawns Lua via bash. Report unresolved names directly.
control=Path('vendor/src/MainControl.lua').read_text(encoding='utf8')
start=control.index('      local luaprog = findLuaProg()')
end=control.index('      dbg.printT("uA",uA)',start)
patch('MainControl.lua',control[start:end],'''      local uA, iA, kA, kB = aa, {}, {}, {}
''')
patch('sandbox.lua','local sandbox_env = {','''local function windows_path_action(fn)
   return function(key,value,...)
      if type(key) == "table" then
         if type(key[2]) == "string" then key[2] = win.normalize(key[2]) end
      elseif type(value) == "string" then
         value = win.normalize(value)
      end
      return fn(key,value,...)
   end
end
local sandbox_env = {''')
for name in ('append_path','prepend_path','remove_path'):
    patch('sandbox.lua','= '+name+',','= windows_path_action('+name+'),')
