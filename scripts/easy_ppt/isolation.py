"""OS process boundary using Seatbelt or bubblewrap; no permissive fallback."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def sandbox_command(command,writable,hidden=(),backend=None,readable=()):
    writable=[Path(p).resolve() for p in writable];hidden=[Path(p).resolve() for p in hidden]
    if any(h==w or w in h.parents or h in w.parents for h in hidden for w in writable):
        raise ValueError('受保护目录与可写目录不能互相包含')
    backend=backend or ('seatbelt' if sys.platform=='darwin' else 'bubblewrap')
    if backend=='seatbelt':
        executable=shutil.which('sandbox-exec')
        if not executable:raise ValueError('隔离需要 macOS sandbox-exec；不会退化为无隔离执行')
        profile=['(version 1)','(deny default)','(allow file-read*)','(allow process-exec process-fork)','(allow sysctl-read)','(allow file-write-data (literal "/dev/null"))']
        profile+=['(allow file-write* (subpath '+json.dumps(str(p))+'))' for p in writable]
        profile+=['(deny file-read* (subpath '+json.dumps(str(p))+'))' for p in hidden]
        return [executable,'-p','\n'.join(profile),*map(str,command)]
    if backend=='bubblewrap':
        executable=shutil.which('bwrap')
        if not executable:raise ValueError('隔离需要 Linux bubblewrap；不会退化为无隔离执行')
        cmd=[executable,'--die-with-parent','--new-session','--unshare-all','--proc','/proc','--dev','/dev','--tmpfs','/tmp']
        # Start with bubblewrap's empty root. Do not expose host /run, home,
        # sockets or the complete root via a read-only / bind.
        resources=[Path(p) for p in ('/usr','/bin','/sbin','/lib','/lib64','/etc','/opt')]
        resources += [Path(sys.prefix),Path(sys.base_prefix),Path(__file__).resolve().parents[2]]
        resources += [Path(p).resolve() for p in readable]
        mounted=[]
        for path in sorted(set(p.resolve() for p in resources if p.exists()),key=lambda p:len(p.parts)):
            if any(parent==path or parent in path.parents for parent in mounted):continue
            cmd+=['--ro-bind',str(path),str(path)];mounted.append(path)
        for path in writable:cmd+=['--bind',str(path),str(path)]
        for path in hidden:cmd+=['--tmpfs',str(path),'--remount-ro',str(path)]
        return cmd+['--',*map(str,command)]
    raise ValueError('仅支持 seatbelt/bubblewrap 隔离后端')


def run_isolated(command,writable,hidden=(),*,cwd=None,timeout=600,backend=None,readable=()):
    env=os.environ.copy()
    for name in ('PYTHONPATH','PYTHONSTARTUP','PYTHONHOME','EASY_PPT_HOST_RENDERER','EASY_PPT_RENDER_ENV','EASY_PPT_REVIEW_STORE'):
        env.pop(name,None)
    for name in ('DISPLAY','WAYLAND_DISPLAY','DBUS_SESSION_BUS_ADDRESS','SSH_AUTH_SOCK'):env.pop(name,None)
    env['PYTHONDONTWRITEBYTECODE']='1'
    if writable:
        temp=Path(writable[-1]).resolve();env.update(TMPDIR=str(temp),TMP=str(temp),TEMP=str(temp))
    return subprocess.run(sandbox_command(command,writable,hidden,backend,readable),cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                          capture_output=True,text=True,timeout=timeout)
