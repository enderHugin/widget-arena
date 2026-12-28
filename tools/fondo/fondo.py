# fondo.py
"""El fondo de escritorio a juego con el arbol: SVG propio -> JPG 4K para descargar y WebP para la pagina."""
import random, asyncio, math
from PIL import Image
R=random.Random(12); W,H=3840,2160
def cresta(y,amp,n,sem,rug=.5):
    r=random.Random(sem); p=[(0,y+r.uniform(-amp,amp)),(W,y+r.uniform(-amp,amp))]; a=amp
    for _ in range(n):
        q=[]
        for (x1,y1),(x2,y2) in zip(p,p[1:]): q+=[(x1,y1),((x1+x2)/2+r.uniform(-.12,.12)*(x2-x1),(y1+y2)/2+r.uniform(-a,a))]
        p=q+[p[-1]]; a*=rug
    return p
def cam(p): return 'M'+' L'.join('%.0f %.0f'%q for q in p)
def monte(p,c): return '<path d="%s L%d %d L0 %d Z" fill="%s"/>'%(cam(p),W,H,H,c)
def loma(y0,y1,y2,y3,c): return '<path d="M0 %d C%d %d %d %d %d %d L%d %d L0 %d Z" fill="%s"/>'%(y0,W*.3,y1,W*.62,y2,W,y3,W,H,H,c)
def bez(t,y): return (1-t)**3*y[0]+3*(1-t)**2*t*y[1]+3*(1-t)*t*t*y[2]+t**3*y[3]
def xb(t): return 3*(1-t)**2*t*W*.3+3*(1-t)*t*t*W*.62+t**3*W
def pino(x,y,h,c,n='#dfeaf1'):
    s=''
    for k in range(4):
        a=y-h*(.12+.22*k); w=h*(.27-.05*k); s+='<path d="M%.0f %.0f L%.0f %.0f L%.0f %.0f Z" fill="%s"/>'%(x-w,a,x,a-h*.34,x+w,a,c)
        s+='<path d="M%.0f %.0f L%.0f %.0f L%.0f %.0f Q%.0f %.0f %.0f %.0f Z" fill="%s" opacity=".85"/>'%(x-w*.42,a-h*.20,x,a-h*.34,x+w*.42,a-h*.20,x,a-h*.15,x-w*.42,a-h*.20,n)
    return '<rect x="%.0f" y="%.0f" width="%.0f" height="%.0f" fill="#3b3a42"/>'%(x-h*.025,y-h*.14,h*.05,h*.16)+s
o=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d"><!-- fondo.svg --><defs>'%(W,H,W,H),
'<linearGradient id="c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16324f"/><stop offset=".34" stop-color="#3f6f8f"/><stop offset=".58" stop-color="#9dbdc9"/><stop offset=".72" stop-color="#f4d6b8"/></linearGradient>',
'<radialGradient id="l"><stop offset="0" stop-color="#fff3d6" stop-opacity=".55"/><stop offset="1" stop-color="#fff3d6" stop-opacity="0"/></radialGradient>',
'<linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef5f9"/><stop offset="1" stop-color="#cfdfe9"/></linearGradient></defs>',
'<rect width="%d" height="%d" fill="url(#c)"/>'%(W,H)]
for _ in range(230):
    y=R.random()**1.6*900; o.append('<circle cx="%.0f" cy="%.0f" r="%.1f" fill="#fff" opacity="%.2f"/>'%(R.uniform(0,W),y,R.choice((1.6,2,2.4,3.4)),max(.08,.85*(1-y/950))))
o+=['<circle cx="2860" cy="560" r="620" fill="url(#l)"/>','<circle cx="2860" cy="560" r="150" fill="#fdf4dd"/>','<circle cx="2815" cy="530" r="26" fill="#efe3c4"/><circle cx="2905" cy="610" r="17" fill="#efe3c4"/><circle cx="2895" cy="500" r="12" fill="#efe3c4"/>']
a=cresta(1090,170,7,5); o.append(monte(a,'#86a7b9'))
b=[(0,1420),(330,1190),(560,1300),(900,960),(1130,1130),(1290,1060),(1660,1390),(1980,1200),(2330,905),(2620,1160),(2790,1090),(3150,1400),(3480,1180),(W,1330)]
rr=random.Random(4); d=[]
for (x1,y1),(x2,y2) in zip(b,b[1:]):
    for k in range(9): t=k/9; d.append((x1+(x2-x1)*t,y1+(y2-y1)*t+(rr.uniform(-13,13) if k else 0)))
d.append(b[-1]); o.append(monte(d,'#54758c'))
for px,py,wl,wr in ((900,960,250,190),(2330,905,270,260),(330,1190,150,120),(3480,1180,170,190),(1290,1060,70,130),(2790,1090,70,130)):
    def alt(x): 
        for (x1,y1),(x2,y2) in zip(d,d[1:]):
            if x1<=x<=x2: return y1+(y2-y1)*(x-x1)/(x2-x1+1e-9)
        return py
    top=[(x,alt(x)-1) for x in [px-wl+(wl+wr)*k/24 for k in range(25)]]; bot=[(x,y+(26 if k%2 else 74)*(1-abs(x-px)/max(wl,wr)*.7)) for k,(x,y) in enumerate(reversed(top))]
    o.append('<path d="%s L%s Z" fill="#edf4f8" opacity=".95"/>'%(cam(top),' L'.join('%.0f %.0f'%q for q in bot)))
L1=(1560,1390,1690,1470); o.append(loma(*L1,'#b9cedb'))
for k in range(46):
    t=rr.random(); 
    if .40<t<.52: continue
    o.append(pino(xb(t),bez(t,L1)+rr.uniform(6,40),rr.uniform(80,150),'#3e6372','#d3e2ea'))
L2=(1700,1600,1880,1660); o.append(loma(*L2,'url(#n)'))
# la casita, con la luz encendida
o.append('<g transform="translate(1690 1640)"><circle cx="95" cy="60" r="230" fill="url(#l)"/><rect x="0" y="0" width="190" height="125" fill="#7a5140"/><path d="M-32 8 L95 -98 L222 8 Z" fill="#f4f9fc"/><path d="M-32 8 L222 8 L206 22 L-16 22 Z" fill="#cbdbe5"/><rect x="138" y="-104" width="28" height="66" fill="#6a4538"/><rect x="132" y="-112" width="40" height="14" rx="6" fill="#f4f9fc"/><rect x="28" y="42" width="44" height="42" fill="#ffd772"/><path d="M50 42v42M28 63h44" stroke="#7a5140" stroke-width="5"/><rect x="108" y="46" width="46" height="79" rx="4" fill="#4d3228"/><circle cx="144" cy="88" r="4" fill="#ffd772"/></g>')
o.append('<path d="M1838 1500 q-26 -46 8 -86 q30 -36 2 -84 q-24 -44 10 -82" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round" opacity=".28"/>')
ps=sorted([(rr.uniform(0,.33),rr.uniform(190,330)) for _ in range(15)]+[(rr.uniform(.56,.99),rr.uniform(170,300)) for _ in range(13)],key=lambda q:q[1])
for t,h in ps: o.append(pino(xb(t),bez(t,L2)+h*.28,h,'#24505a'))
L3=(1960,1790,1990,1880); o.append(loma(*L3,'#f8fbfd'))
o.append('<path d="M1770 1775 C1740 1840 1880 1880 1800 1960 C1740 2030 1560 2060 1500 2160" fill="none" stroke="#d5e3ec" stroke-width="42" stroke-linecap="round"/>')
for _ in range(190): o.append('<circle cx="%.0f" cy="%.0f" r="%.1f" fill="#fff" opacity="%.2f"/>'%(R.uniform(0,W),R.uniform(0,H),R.uniform(2,7),R.uniform(.25,.8)))
o.append('</svg>'); open('fondo.svg','w').write('\n'.join(o))
from playwright.async_api import async_playwright
async def m():
    async with async_playwright() as p:
        b=await p.chromium.launch(); g=await b.new_page(viewport={'width':W,'height':H}); await g.goto('file:///home/claude/fondo/fondo.svg'); await g.screenshot(path='f.png'); await b.close()
asyncio.run(m()); i=Image.open('f.png').convert('RGB'); print(i.size)
i.save('fondo-navidad-valivan.jpg',quality=90,subsampling=0); i.resize((1600,900),Image.LANCZOS).save('fondo.webp',quality=82,method=6); i.resize((1600,900),Image.LANCZOS).save('ver.png')
