"""walks every route and loop of the plan through the solid boxes (chest height) and tells which wall stands in the way. python -I routes_check.py"""
import json, math
D='Content/DragonsHeaven/Data/'
S=json.load(open(D+'airship_solid.json')); K=S['kinds']; P=json.load(open(D+'airship.json',encoding='utf-8'))
B=[(g,b) for g,l in S['groups'].items() for b in l if g!='Station' and not(len(b)>9 and b[9]) and K[int(b[8])] in('wall','rail','glass','thing','machine','shaft') and abs(b[6])<1]
def hit(x,y,z):
    for g,b in B:
        if b[2]+b[5]/2<z+.75 or b[2]-b[5]/2>z+1.5: continue
        dx,dy=x-b[0],y-b[1]
        if abs(dx)>30 and abs(dy)>30: continue
        a=math.radians(b[7]); u=dx*math.cos(a)+dy*math.sin(a); v=-dx*math.sin(a)+dy*math.cos(a)
        if abs(u)<b[3]/2 and abs(v)<b[4]/2: return g,K[int(b[8])],b[:6]
def go(name,pts):
    seen=set()
    for a,b in zip(pts,pts[1:]):
        if len(a)<3 or len(b)<3: continue
        d=math.dist(a[:2],b[:2])
        if d<.3: continue
        for i in range(int(d/.1)+1):
            t=min(1,i*.1/d); q=[a[k]+(b[k]-a[k])*t for k in range(3)]; h=hit(*q)
            if h and str(h) not in seen: seen.add(str(h)); print(name,'at %.1f %.1f %.1f'%tuple(q),*h)
for r in P['routes']: go('route '+r['id'],r['points'])
def door(name,d):
    a,b=d['from'],d['to']; i=0 if d['along']=='x' else 1; lo,hi=sorted((a[i],b[i])); p,q=list(a),list(a); p[i]=lo-1.; q[i]=hi+1.
    go(name,[p,q])
for d in P['doors']: door('door '+d['id'],d)
for s in P['stairs']:
    for d in s['doors']: door('stair door '+d['id'],d)
