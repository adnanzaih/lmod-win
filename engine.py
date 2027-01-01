import hashlib, tkinter
import json, os, re, sys, time, platform
from pathlib import Path
from lupa.lua54 import LuaRuntime

ROOT = Path(__file__).resolve().parent
os.environ['TCL_LIBRARY'] = (Path(sys.base_prefix)/'tcl/tcl8.6').as_posix()
MODULES = ROOT / 'modules'

def unix(s):
    return re.sub(r'(^|;)([A-Za-z]):/', r'\1/\2/', str(s).replace('\\','/')).replace(';',':')

def path(s):
    return re.sub(r'^/+([A-Za-z])(?:/|$)',r'\1:/',s)

def restore_paths(value, before):
    # Preserve spelling and duplicates when Lmod prepends/appends to a Windows list.
    original = before.split(';') if before else []
    keys = [re.sub('/+', '/', unix(x)).replace('/./', '/').rstrip('/') for x in original]
    known = dict(zip(keys, original))
    items = value.split(':')
    present = set(items)
    unique = [x for x in known if x and x in present]
    restored = [known.get(x, path(x).replace('/', '\\')) for x in items]
    for i in range(len(items)):
        if unique and items[i:i+len(unique)] == unique:
            # Use each original spelling, even when multiple entries share a key.
            restored[i:i+len(unique)] = [x for x, key in zip(original, keys) if not x or key in present]
            break
    return ';'.join(restored)

class Exit(Exception): pass

def run(args, env):
    lua = LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    data = dict(env)
    data.setdefault('LMOD_VERSION','9.5.1')
    data.setdefault('MODULEPATH',str(MODULES))
    data['HOME'] = env.get('USERPROFILE',str(Path.home()))
    paths = {'PATH','MODULEPATH','_LMFILES_','PYTHONPATH','PSMODULEPATH','CMAKE_PREFIX_PATH','INCLUDE','LIB','LIBPATH','CLASSPATH'}
    for k in paths | {'HOME'}:
        if k in data: data[k] = unix(data[k])
    data.update(LMOD_COLORIZE='no', LMOD_PAGER='none', LMOD_TERM_WIDTH='100',LMOD_REDIRECT='no')
    def attr(s, key=None):
        p = Path(path(s))
        try: st=p.stat()
        except (OSError,ValueError): return None
        d=dict(mode='directory' if p.is_dir() else 'file', st_mode=st.st_mode,
               modification=int(st.st_mtime),access=int(st.st_atime),size=st.st_size,
               uid=1000,gid=1000,ino=st.st_ino % (2**53),dev=0,permissions='rwxrwxrwx')
        return d.get(key) if key else lua.table_from(d)
    def put(k,v=None,*_):
        if v is None: data.pop(k.upper(),None)
        else: data[k.upper()]=str(v)
        return 0
    def stop(code=0,*_): raise Exit(code)
    out,err=[],[]
    def tcl(prog, args):
        interp=tkinter.Tcl()
        interp.call('source',(Path(sys.base_prefix)/'tcl/tcl8.6/init.tcl').as_posix())
        interp.eval('unset env')
        for key,value in data.items(): interp.setvar('env('+key+')',value)
        if isinstance(args,str):
            params=[path(args.strip('"'))]
        else:
            params=[args[i].strip('"') for i in range(1,len(args)+1)]
            params[-1]=path(params[-1])
        interp.setvar('argv',tuple(params))
        interp.setvar('argc',len(params))
        interp.setvar('argv0',prog)
        interp.eval('set translated {}; rename puts original_puts; proc puts {args} {append ::translated [lindex $args end] "\\n"}')
        interp.call('source',path(prog))
        return interp.getvar('translated'), True
    def digest(s):
        return hashlib.sha256(Path(path(s)).read_bytes()).hexdigest()
    g.win=lua.table_from(dict(normalize=lambda s: unix(s) if re.match(r"^[A-Za-z]:[/\\\\]",s) else s,tcl=tcl,digest=digest,attr=attr,path=path,put=put,stop=stop,
        get=lambda k=None:data.get(k.upper()) if k else lua.table_from(data),
        now=time.time,host=platform.node(),cwd=lambda:unix(Path.cwd()),
        files=lambda s:lua.table_from(['.','..']+os.listdir(path(s))),
        mkdir=lambda s:os.makedirs(path(s),exist_ok=True) or True,
        real=lambda s:unix(Path(path(s)).resolve()),out=out.append,err=err.append))
    main=ROOT/'vendor/src/lmod.in.lua'
    args=[unix(a) if re.match(r"^[a-zA-Z]:[\\\\/]",a) else a for a in args]
    g.arg=lua.table_from(['json',*args])
    g.arg[0]=main.as_posix()
    lua.execute((ROOT/'windows.lua').read_text(encoding='utf-8-sig'))
    code=0
    try: lua.execute(main.read_text(encoding='utf8').split('\n',1)[1],name='@lmod')
    except Exit as e: code=e.args[0]
    except Exception:
        print(''.join(err),file=sys.stderr)
        raise
    raw=''.join(out)
    try: result=json.loads(raw)
    except ValueError: result={'_mlstatus':not code and not raw}
    if not result.get('_mlstatus') or code:
        raise RuntimeError(''.join(err) or raw or 'Lmod failed')
    updated=env.copy()
    for k in result.get('unset',[]): updated.pop(k.upper(),None)
    for k,v in (result.get('env') or {}).items():
        if k.upper() in paths and not re.match(r'^[A-Za-z]:',v):
            v=restore_paths(v, env.get(k.upper(),''))
        elif not k.startswith(('_','LMOD')) and isinstance(v,str) and re.match(r'^/[A-Za-z]/',v):
            v=restore_paths(v,'')
        updated[k.upper()]=str(v)
    return updated,''.join(err)

if __name__=='__main__':
    before=dict(os.environ)
    try:
        after,msg=run(sys.argv[1:],before)
        print(json.dumps(dict(message=msg,changes={k:after.get(k) for k in before.keys()|after.keys()
                                                   if before.get(k)!=after.get(k)})))
    except Exception as exc:
        print(json.dumps(dict(error=str(exc))))
        sys.exit(1)



