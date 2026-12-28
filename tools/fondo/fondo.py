# fondo.py - junta el paisaje (monte.c) con abetos, sombras, luna y estrellas.
# Uso: gcc -O3 -march=native -ffast-math -fopenmp monte.c -o monte -lm && python3 fondo.py 3840   (--solo: sin volver a trazar)
import numpy as np, sys, subprocess, math
from PIL import Image, ImageDraw, ImageFilter
W=int(sys.argv[1]); H=W*9//16

def abeto(sem, noche, alto=640):
    """Un abeto nevado, rama a rama, de atras adelante. Devuelve color lineal y opacidad."""
    r=np.random.default_rng(sem); S=2; A=alto*S; B=int(A*.62); cx=B/2
    im=Image.new('RGBA',(B,A),(0,0,0,0)); d=ImageDraw.Draw(im)
    lado=1 if noche else -1                      # de donde viene la luz
    d.polygon([(cx-A*.011,A*.995),(cx+A*.011,A*.995),(cx+1,A*.05),(cx-1,A*.05)],fill=(34,26,24,255))
    ancho=.20+.05*r.random(); L=[]
    n=int(300+60*r.random())
    for k in range(n):
        t=(k+r.random())/n; y=.035+t*.90; az=r.random()*2*math.pi
        lar=(.018+ancho*t**.86)*(.72+.42*r.random())
        L.append((y,az,lar,t))
    L.sort(key=lambda q:(-q[0]*1.0+0.055*math.cos(q[1])*0, ))   # de abajo arriba
    L.sort(key=lambda q:(math.cos(q[1])>-.2, -q[0]))            # primero las de atras
    for y,az,lar,t in L:
        c,s=math.cos(az),math.sin(az)            # s: a los lados, c: hacia nosotros
        x0,y0=cx,y*A; caida=.30+.35*t
        x1=cx+s*lar*A; y1=y0+lar*A*caida+c*lar*A*.24
        luz=.5+.5*(s*lado*.9+.1); luz=max(0,min(1,luz))*(.55+.45*(c+1)/2)
        m=int(9+lar*A/ (4.2*S))
        for i in range(m):
            f=(i+.6)/m; px=x0+(x1-x0)*f; py=y0+(y1-y0)*f+math.sin(f*3.1)*-lar*A*.05
            w=(1-f*.62)*lar*A*.27
            for sg in (-1,1):
                a=r.random(); q=w*(.55+.6*a)
                ex=px+(x1-x0)/max(1,lar*A)*q*.7+sg*q*.42*abs(c)+sg*q*.12; ey=py+q*(.45+.25*a)+sg*q*.12
                g=.35+.65*luz*(.5+.5*f)
                v=(int(24*g+6),int(44*g+9),int(40*g+10))
                d.line([(px,py),(ex,ey)],fill=v+(255,),width=max(1,int(S*1.5)))
            if f>.14 and r.random()<.62+.2*(1-t):         # nieve encima de la rama
                nl=w*(.17+.24*r.random()); b=.34+.66*luz; 
                col=(int((150+100*b) if not noche else 118+112*b),int((168+68*b) if not noche else 140+100*b),int((205+18*b) if not noche else 182+66*b))
                sombra=tuple(int(v*.66) for v in col)
                d.ellipse([px-nl,py-nl*.20,px+nl,py+nl*.52],fill=sombra+(255,))
                d.ellipse([px-nl*.92+lado*nl*.10,py-nl*.42,px+nl*.86+lado*nl*.10,py+nl*.26],fill=col+(255,))
    im=im.resize((B//S,alto),Image.LANCZOS)
    a=np.asarray(im.convert('RGBa')).astype(np.float32)/255
    al=a[...,3:]; c=np.where(al>0,a[...,:3]/np.maximum(al,1e-4),0)**2.2*(np.array([.36,.44,.56]) if noche else np.array([.92,.80,.72]))
    return np.dstack([c*al,al]).astype(np.float32)

def ruido(N,f,o,sem):
    r=np.random.default_rng(sem); q=np.zeros((N,N),np.float32); b=.5
    for i in range(o):
        k=f*2**i+3; q+=b*np.asarray(Image.fromarray(r.random((k,k)).astype(np.float32)).resize((N,N),Image.BICUBIC)); b*=.55
    return (q-q.mean())/q.std()

def luna(a,n):
    """Luna llena: mares, tierras altas, crateres pequenos y rayos."""
    R=W*.0378; cx,cy=W*118/160,H*24/90; N=int(R*2+8); x0,y0=int(cx-N/2),int(cy-N/2)
    yy,xx=np.mgrid[0:N,0:N]; x=(xx+x0+.5-cx)/R; y=-(yy+y0+.5-cy)/R; q=np.sqrt(x*x+y*y); z=np.sqrt(np.clip(1-q*q,0,1))
    dx,dy=x+.05*ruido(N,7,5,1),y+.05*ruido(N,7,5,2)
    M=np.zeros_like(x)
    for mx,my,ax,ay,f in [(-.30,.52,.27,.25,1),(-.62,.18,.22,.42,.85),(-.48,-.12,.25,.20,.75),(-.18,-.34,.21,.16,.8),(-.45,-.42,.11,.11,.9),(.20,.45,.17,.16,1),(.36,.17,.22,.17,1),(.56,-.05,.13,.19,.85),(.38,-.22,.11,.11,.8),(.74,.30,.085,.115,1),(.0,.80,.42,.05,.6),(-.02,.16,.13,.09,.55)]:
        M=np.maximum(M,f*np.clip(1.6-1.05*np.sqrt(((dx-mx)/ax)**2+((dy-my)/ay)**2),0,1))
    M=M*M*(3-2*M)*(1+.10*ruido(N,12,4,3)); al=.93-.40*M+.030*ruido(N,18,5,4)*(1-.5*M)
    r=np.random.default_rng(9)
    for i in range(420):                      # crateres: luz por un lado, sombra por el otro, muy suaves
        u,v=r.random(2)*2-1; c=.008+.030*r.random()**4
        if u*u+v*v>.94: continue
        k=math.sqrt(1-u*u-v*v)*.8+.2; X,Y=(x-u),(y-v); rr=(X*u+Y*v)/max(.05,math.hypot(u,v)); tt=(-X*v+Y*u)/max(.05,math.hypot(u,v)); e=np.sqrt((rr/k)**2+tt**2)/c
        al+=np.exp(-e**4)*(.045*(X-Y)/c-.025)+.035*np.exp(-((e-1.1)/.25)**2)
    for u,v,L,f in [(-.12,-.68,.75,.17),(-.34,.16,.26,.12),(-.62,.14,.18,.10)]:   # Tycho, Copernico y Kepler
        X,Y=x-u,y-v; e=np.hypot(X,Y); an=np.arctan2(Y,X); ra=.5+.5*np.sin(an*9+u*40)*np.sin(an*5+2)
        al+=f*np.exp(-e/L*3.2)*(.35+.65*ra**2)*(1+.25*ruido(N,20,3,6))+f*.8*np.exp(-(e/.028)**2)
    al=np.clip(al,.2,1.15)*(.86+.14*z)
    c=al[...,None]**1.7*(np.array([1,.982,.93])*.95 if n else np.array([1,.96,.90])*.70)+(0 if n else np.array([.04,.075,.15]))
    o=np.clip((1-q)*R+.5,0,1)[...,None]; s=a[y0:y0+N,x0:x0+N]; s[:]=s*(1-o)+c*o

def tono(a,n):
    a=a*(1.0 if n else .82); a=(a*(2.51*a+.03))/(a*(2.43*a+.59)+.14); a=np.clip(a,0,1)
    return a**(1/2.2)

for n in (0,1):
    if '--solo' not in sys.argv: subprocess.run(['./monte',str(W),str(H),str(n),'p%d.raw'%n,'t%d.txt'%n],check=True)
    b=np.fromfile('p%d.raw'%n,'<f4'); a=b[:W*H*3].reshape(H,W,3).copy(); z=b[W*H*3:].reshape(H,W)
    if n:   # estrellas
        r=np.random.default_rng(12); capa=np.zeros((H,W,3),np.float32); k=W/3840
        for i in range(3000):
            x,y=r.random()*W,r.random()**1.1*H*.66; m=r.random()**16; ix,iy=int(x),int(y); R=max(1,int(4*k)+1)
            if min(ix,iy)<R or ix+R>=W or iy+R>=H or z[iy,ix]<9e5: continue
            if math.hypot(x/W-118/160,(y/H-24/90)*9/16)<.045: continue
            yy,xx=np.mgrid[iy-R:iy+R+1,ix-R:ix+R+1]; g=np.exp(-((xx+.5-x)**2+(yy+.5-y)**2)/(2*(max(.55,.95*k)*(1+.6*m))**2))
            t=r.random(); c=np.array([1,.86,.70])*(1-t)+np.array([.72,.85,1])*t
            capa[iy-R:iy+R+1,ix-R:ix+R+1]+=(g*(.05+1.0*m)*min(1,(1.15-y/H)))[...,None]*c
        a+=np.where((z>9e5)[...,None],capa,0)
    luna(a,n)
    S=[abeto(40+i,n) for i in range(7)]; mips=[[s] for s in S]
    for m in mips:
        while m[-1].shape[0]>10:
            q=m[-1]; h,w=q.shape[0]//2*2,q.shape[1]//2*2; q=q[:h,:w]; m.append((q[::2,::2]+q[1::2,::2]+q[::2,1::2]+q[1::2,1::2])/4)
    T=np.loadtxt('t%d.txt'%n); T=T[np.argsort(-T[:,3])]; r=np.random.default_rng(3)
    niebla=np.array([.060,.098,.160]) if n else np.array([.50,.53,.65])
    M=np.zeros((H,W),np.float32)
    for x,y,al,dist in T:            # sombras alargadas sobre la nieve
        if al<9*W/1280: continue
        L,G=int(al*1.9),max(3,int(al*.13)); m=S[int(x*7)%7][...,3]
        q=np.rot90(m,-1) if not n else np.rot90(m,1)           # la copa, tumbada, hacia el lado contrario a la luz
        q=np.asarray(Image.fromarray((np.clip(q,0,1)*255).astype(np.uint8)).resize((L,G),Image.BILINEAR))
        p=np.zeros((G*3,L+2*G),np.uint8); p[G:2*G,G:G+L]=q
        p=np.asarray(Image.fromarray(p).filter(ImageFilter.GaussianBlur(float(max(1,al*.016))))).astype(np.float32)/255
        yy,xx=np.mgrid[0:p.shape[0],0:p.shape[1]]; bx=G if not n else G+L
        p=np.maximum(p,.95*np.exp(-(((xx-bx)/(al*.20))**2+((yy-1.5*G)/(al*.045))**2)))
        x0=int(x-bx); y0=int(y-1.62*G); X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(W,x0+p.shape[1]),min(H,y0+p.shape[0])
        if X1<=X0 or Y1<=Y0: continue
        o=p[Y0-y0:Y1-y0,X0-x0:X1-x0]*((z[Y0:Y1,X0:X1]<dist*1.6)&(z[Y0:Y1,X0:X1]>dist*.5))*math.exp(-dist/900)*np.clip(np.minimum(xx,p.shape[1]-1-xx)[Y0-y0:Y1-y0,X0-x0:X1-x0]/(.6*G),0,1)
        M[Y0:Y1,X0:X1]=np.maximum(M[Y0:Y1,X0:X1],o)
    M=np.asarray(Image.fromarray((M*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W/1500))).astype(np.float32)/255
    a*=1-M[...,None]*(np.array([.50,.46,.38]) if n else np.array([.66,.57,.42]))
    for x,y,al,dist in T:
        if al<2.5: continue
        m=mips[int(x*7)%7]; q=m[0]; 
        for c in m:
            if c.shape[0]>=al: q=c
        h=max(3,int(round(al))); w=max(2,int(round(h*q.shape[1]/q.shape[0])))
        e=np.dstack([np.asarray(Image.fromarray(q[...,i]).resize((w,h),Image.BICUBIC)) for i in range(4)]).clip(0)
        yy,xx=np.mgrid[0:h,0:w]; u=np.abs((xx+.5)/w-.5)*2; on=.012*np.sin(xx*31./w+x)+.008*np.sin(xx*73./w+y)
        e*=np.clip((.985-.075*u**1.5+on-(yy+.5)/h)*h/max(1.5,h*.012),0,1)[...,None]
        x0,y0=int(x-w/2),int(y-h*.97); X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(W,x0+w),min(H,y0+h)
        if X1<=X0 or Y1<=Y0: continue
        e=e[Y0-y0:Y1-y0,X0-x0:X1-x0]; op=np.clip(e[...,3:],0,1)*(z[Y0:Y1,X0:X1,None]>dist*.93)
        f=1-math.exp(-(dist/(9000 if n else 7000))**1.05); lu=.8+.4*r.random()
        a[Y0:Y1,X0:X1]=a[Y0:Y1,X0:X1]*(1-op)+(e[...,:3]*lu*(1-f)+niebla*f*e[...,3:])*(op>0)
    c=tono(a,n)
    g=np.asarray(Image.fromarray((c*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W/110))).astype(np.float32)/255
    c=1-(1-c)*(1-g*.07); r=np.random.default_rng(1); c=c+r.normal(0,.0045,(H,W,1))
    Image.fromarray((np.clip(c,0,1)*255+.5).astype(np.uint8)).save('fondo%d.png'%n)
