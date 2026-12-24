local w=win
package.path=""
package.cpath=""
local function stream(fn)
   return {write=function(self,...) for i=1,select('#',...) do fn(tostring(select(i,...))) end return self end,flush=function() end}
end
io.stdout=stream(w.out)
io.stderr=stream(w.err)
io.write=function(...) return io.stdout:write(...) end
print=function(...) io.stdout:write(...,"\n") end
local open,loadf,remove,rename=io.open,loadfile,os.remove,os.rename
io.open=function(s,m) return open(w.path(s),m) end
loadfile=function(s,...) return loadf(w.path(s),...) end
os.remove=function(s) return remove(w.path(s)) end
os.rename=function(a,b) return rename(w.path(a),w.path(b)) end
os.getenv=function(k) return w.get(k) end
os.exit=function(...) w.stop(...) end
local function now()
 local t=w.now()
 return {tv_sec=math.floor(t),tv_usec=math.floor(t%1*1e6)}
end
local function uname() return {sysname="Windows",nodename=w.host,machine="x86_64",release="10",version="10"} end
local p={getenv=os.getenv,setenv=function(...) return w.put(...) end,getuid=function() return 1000 end,
 getcwd=w.cwd,access=function(s) if w.attr(s) then return 0 end end,
 gettimeofday=now,uname=uname,version="Windows",_VERSION="Windows",unlink=os.remove}
package.loaded.posix=p
package.loaded["posix.unistd"]={getppid=function() return 1 end,readlink=function() return nil end}
package.loaded["posix.sys.stat"]={stat=w.attr,lstat=w.attr,S_ISLNK=function() return 0 end,S_ISDIR=function(m) return m & 16384 ~=0 and 1 or 0 end}
package.loaded["posix.stdlib"]={realpath=w.real}
package.loaded["posix.sys.time"]={gettimeofday=now}
package.loaded["posix.sys.utsname"]={uname=uname}
package.loaded["posix.time"]={localtime=function(t) return os.date("*t",t) end,mktime=os.time}
package.loaded.lfs={attributes=w.attr,symlinkattributes=w.attr,currentdir=w.cwd,mkdir=w.mkdir,
 dir=function(s) local t=w.files(s) local i=0 return function() i=i+1 return t[i] end end}

package.loaded.lfs._VERSION="LuaFileSystem 1.8.0"
local methods={write=io.stdout.write}
for _,s in ipairs({io.stdout,io.stderr}) do
 s.send=s==io.stdout and w.out or w.err
 s.write=nil
 setmetatable(s,{__index=methods})
end
methods.write=function(self,...) for i=1,select("#",...) do self.send(tostring(select(i,...))) end return self end
