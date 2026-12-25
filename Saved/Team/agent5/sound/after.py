import wave, numpy as np, glob
R=48000
def rd(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).mean(1)/32768
g=np.random.default_rng(3); x=np.zeros(R*8)
S=[rd(f) for n in ('FootRepeater','FootRepeater_2','FootPistol','ShotStone','ShotPast') for f in glob.glob('ArtCollection/FX/Sounds/SW_DH_%s.wav'%n)]
print(len(S),'sources')
for k in range(150):
    s=S[g.integers(len(S))]; i=g.integers(0,R*7); n=min(len(s),len(x)-i); x[i:i+n]+=s[:n]*g.uniform(.3,1)
def limit(x,th=10**(-3/20),att=.0003,rel=.06):
    e=0.; a=np.exp(-1/(att*R)); r=np.exp(-1/(rel*R)); env=np.empty(len(x))
    for i,v in enumerate(np.abs(x)):
        c=a if v>e else r; e=c*e+(1-c)*v; env[i]=e
    gain=np.where(env>th,(np.maximum(env,1e-9)/th)**(1/20-1),1.); d=int(.004*R)
    return np.concatenate([np.zeros(d),x])[:len(x)]*gain
def peq(x,f,bw,db):
    A=10**(db/40); w=2*np.pi*f/R; al=np.sin(w)*np.sinh(np.log(2)/2*bw*w/np.sin(w))
    b=np.array([1+al*A,-2*np.cos(w),1-al*A]); a=np.array([1+al/A,-2*np.cos(w),1-al/A])
    F=np.fft.rfft(x,len(x)*2); z=np.exp(-1j*np.linspace(0,np.pi,len(F)))
    return np.fft.irfft(F*(b[0]+b[1]*z+b[2]*z*z)/(a[0]+a[1]*z+a[2]*z*z))[:len(x)]
q=lambda y:peq(peq(y,4200,1.6,-5*.8),9500,1.6,-7*.8)
K=4.60517
for lv in (1.,2.):
    print('level %.0f in %.2f'%(lv,np.abs(x*lv).max()))
    for name,th,a,rl in (('now',-3,.0003,.06),('digital .3',-3,.0003/K,.06),('digital .1',-3,.0001/K,.06),('digital .05',-3,.00005/K,.06)):
        y=limit(x*lv,10**(th/20),a,rl); print('   %-14s peak %.3f  over 1: %d  loudness %.1f dB'%(name,np.abs(y).max(),(np.abs(y)>=1).sum(),20*np.log10(np.sqrt((y*y).mean()))))
