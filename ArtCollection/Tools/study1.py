import sys; sys.path.insert(0,'.')
from tk_common import *
from tk_arms import SHO,ELB,WRI,UA,FA,FF,FX,X
from mkanim import rx
fr=unit(np.cross(UA,X))
L=float(np.linalg.norm(WRI-ELB)); LU=float(np.linalg.norm(ELB-SHO))
print('upper arm',round(LU,3),'forearm',round(L,3),'rest flex', round(np.degrees(np.arccos(np.dot(UA,FA))),1))
def line_dist(a,b,c):
    d=unit(b-a); t=np.clip(np.dot(c-a,d),0,np.linalg.norm(b-a)); return np.linalg.norm(a+d*t-c)
print('--- triceps: clearance of the rod line from the elbow centre, lever = R at angle al above "straight back"')
best=[]
for R_ in (.30,.34,.38,.42):
    for al in (0,15,30,45,60):
        lev=-FF*R_*np.cos(np.radians(al))-FA*R_*np.sin(np.radians(al))
        for bk in (.31,.36,.40):
            a=SHO+UA*.46-fr*bk
            row=[];Ls=[]
            for el in (-15,0,30,60,75,90):
                q=ELB+rx(-el)[...]@lev if False else ELB+np.asarray(rx(-el))@lev
                P=np.array(a); 
                row.append(line_dist(P*[0,1,1],q*[0,1,1],ELB*[0,1,1])); Ls.append(np.linalg.norm(q-P))
            best.append((min(row[:5]),R_,al,bk,[round(x,2) for x in row],round(min(Ls)/Ls[1],2),round(max(Ls)/Ls[1],2)))
best.sort(reverse=True)
for b in best[:10]: print(b)
print('--- biceps: where the line crosses the front wall of the vambrace, in the forearm frame')
for tp,ff in ((.46,.13),(.40,.16),(.34,.20)):
    for el in (0,30,60,80):
        Rm=np.asarray(rx(-el))
        b=ELB+Rm@(FA*tp+FF*ff+X*.20); a=SHO+UA*.36+fr*.02+X*.205
        fa,fq=Rm@FA,Rm@FF
        d=a-b
        # parameter where the FF coordinate reaches .40
        s=(.40-ff)/max(np.dot(d,fq),1e-6)
        along=tp+np.dot(d,fa)*s
        print(tp,ff,'el',el,'length',round(np.linalg.norm(d),2),'crosses wall at',round(along/L,2),'of forearm')
