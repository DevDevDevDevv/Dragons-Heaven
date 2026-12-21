"""setstrokes.py <short>: measure every cylinder's working range over all clips and write it into <short>_common.py"""
import sys, subprocess, re
short = sys.argv[1]
out = subprocess.run([sys.executable, short + '_fit.py', 'strokes'], capture_output=True, text=True).stdout
a = out.index('STROKE = {')
blk = out[a:out.index('}', a) + 1]
s = open(short + '_common.py').read()
s2 = re.sub(r'STROKE = \{.*?\}', lambda m: blk, s, count=1, flags=re.S)
open(short + '_common.py', 'w').write(s2)
print(blk)
print('written' if s2 != s else 'unchanged')
