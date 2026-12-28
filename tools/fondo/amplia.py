# amplia.py - pasa a 4K los fondos de dia y noche de Jaime con realesr-general-x4v3.pth (github.com/xinntao/Real-ESRGAN, v0.2.5.0) guardado como g.pth
import torch,sys,time,numpy as np
from torch import nn
from PIL import Image
class N(nn.Module):
    def __init__(s,nf=64,nc=32):
        super().__init__(); b=[nn.Conv2d(3,nf,3,1,1),nn.PReLU(nf)]
        for _ in range(nc): b+=[nn.Conv2d(nf,nf,3,1,1),nn.PReLU(nf)]
        b.append(nn.Conv2d(nf,48,3,1,1)); s.body=nn.ModuleList(b); s.u=nn.PixelShuffle(4)
    def forward(s,x):
        o=x
        for l in s.body: o=l(o)
        return s.u(o)+nn.functional.interpolate(x,scale_factor=4,mode='nearest')
n=N(); w=torch.load('g.pth',weights_only=True,map_location='cpu'); n.load_state_dict(w.get('params',w)); n.eval()
D='/home/claude/repos/widget-arena/tools/prestashop/valivanarbol/views/img/'
for f,q in (('987f32ce','dia'),('90971f70','noche')):
    t=time.time(); i=Image.open('/mnt/user-data/uploads/%s-image.png'%f).convert('RGB'); a=np.asarray(i).astype(np.float32)/255; H,W=a.shape[:2]; o=np.zeros((H*4,W*4,3),np.uint8); T=256;P=36
    a2=np.pad(a,((P,P+T),(P,P+T),(0,0)),'reflect')
    with torch.inference_mode():
        for y in range(0,H,T):
            for x in range(0,W,T):
                r=n(torch.from_numpy(a2[y:y+T+2*P,x:x+T+2*P].transpose(2,0,1).copy())[None])[0].clamp(0,1).numpy().transpose(1,2,0)[P*4:-P*4,P*4:-P*4]; h,k=min(T,H-y)*4,min(T,W-x)*4; o[y*4:y*4+h,x*4:x*4+k]=(r[:h,:k]*255+.5).astype(np.uint8)
    # 16:9 exacto
    b=Image.fromarray(o); w,h=b.size; k=(h-w*9/16)/2; c=(0,k,w,h-k) if k>=0 else ((w-h*16/9)/2,0,w-(w-h*16/9)/2,h)
    g=b.resize((3840,2160),Image.LANCZOS,box=c); l=i.resize((3840,2160),Image.LANCZOS,box=tuple(v/4 for v in c))
    m=Image.blend(g,l,.5)           # a medias con el original: nitido, sin que la roca parezca dibujada
    m.save(D+'fondo-valivan-%s.jpg'%q,quality=90,progressive=True); l.resize((1600,900),Image.LANCZOS).save(D+'fondo-%s.webp'%q,quality=82,method=6); m.save(q+'.png'); l.save(q+'_l.png'); print(q,time.time()-t,flush=True)
