import os
from pathlib import Path
import uuid
from engine import run, MODULES

def test_engine():
    tmp=str(Path('build',uuid.uuid4().hex).resolve())
    e=dict(os.environ,USERPROFILE=tmp,MODULEPATH=str(MODULES))
    # Runner tool directories can recur with different separator spellings.
    tools = str(Path(tmp, 'runner tools'))
    e['PATH'] = tools + ';' + e['PATH'] + ';' + tools + '\\;' + tools + r'\\bin'
    extra=Path(tmp,'custom modules')
    extra.mkdir(parents=True)
    (extra/'analysis.lua').write_text('depends_on("demo")\nsetenv("ANALYSIS","1")')
    (extra/'other.lua').write_text('conflict("demo")\nsetenv("OTHER","true")')
    e,msg=run(['use',str(extra)],e)
    assert 'analysis' in run(['-t','avail'],e)[1]
    f,msg=run(['load','analysis','legacy'],e)
    assert f['DEMO']=='yes' and f['LEGACY']=='enabled' and f['ANALYSIS']=='1'
    assert 'demo/1.0' in run(['list'],f)[1]
    assert 'Example tools' in run(['spider','demo'],f)[1]
    for name in ['missing','other']:
        try: run(['load',name],f)
        except RuntimeError as exc: assert name in str(exc),str(exc)
        else: raise AssertionError(name)
    run(['save','check'],f)
    h,msg=run(['purge'],f)
    assert not any(x in h for x in ['DEMO','LEGACY','ANALYSIS','LOADEDMODULES'])
    assert h['PATH']==e['PATH']
    r,msg=run(['restore','check'],h)
    assert r['DEMO']=='yes' and r['LEGACY']=='enabled'
    u,msg=run(['unload','analysis'],r)
    assert 'ANALYSIS' not in u and 'DEMO' not in u
    print('Engine integration tests passed')


if __name__=='__main__': test_engine()
