"""plan_quick.py <picture>: only the street-life half of plan.py, on the layout saved by its last full run"""
import ast, os, sys, pickle
_w = os.path.dirname(os.path.abspath(__file__))
_t = ast.parse(open(os.path.join(_w, 'plan.py')).read())
_keep = []
for _n in _t.body:
    if isinstance(_n, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
        _keep.append(_n)
    elif isinstance(_n, ast.Assign) and _n.lineno < 50:
        _keep.append(_n)
    elif isinstance(_n, ast.Assign) and isinstance(_n.targets[0], (ast.Name, ast.Tuple)) and ast.unparse(_n.targets[0]) in ('N', 'O', '(gx, gy)', 'gx, gy', 'TH', 'ang', 'RAW', 'PAVE', 'TINT', 'WALLS'):
        _keep.append(_n)
exec(compile(ast.Module(_keep, []), 'plan', 'exec'))
globals().update(pickle.load(open(os.path.join(os.environ['TEMP'], 'dh_city_plan.pkl'), 'rb')))
exec(open(os.path.join(_w, 'plan_tram.py')).read())
exec(open(os.path.join(_w, 'plan_grow.py')).read())
exec(open(os.path.join(_w, 'plan_life.py')).read())
