"""bl_wrap.py -- <log> <script> [args...] : runs a kit script inside a Blender that has no console to print to.
The Blender from the Microsoft Store can only be started through its launcher, which shows nothing of what the script says;
this writes everything the script prints to <log> and ends it with a line "exit N" (see run.ps1)"""
import sys, os, runpy, traceback
a = sys.argv[sys.argv.index('--') + 1:]
log, script, rest = a[0], a[1], a[2:]
f = open(log, 'w', buffering=1, encoding='utf8', errors='replace')
sys.stdout = sys.stderr = f
sys.argv = [script, '--'] + rest
code = 0
try:
    runpy.run_path(script, run_name='__main__')
except SystemExit as e:
    code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
except BaseException:
    traceback.print_exc()
    code = 3
print('exit', code, flush=True)
f.close()
os._exit(code)
