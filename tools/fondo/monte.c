/* monte.c - paisaje nevado por trazado de rayos sobre un relieve de ruido: ./monte ANCHO ALTO noche salida.raw arboles.txt */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <omp.h>
typedef float F; typedef struct {F x,y,z;} V;
static inline V v(F a,F b,F c){V r={a,b,c};return r;} static inline V ad(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V mu(V a,F s){return v(a.x*s,a.y*s,a.z*s);} static inline V mm(V a,V b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline F dt(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V nm(V a){return mu(a,1.f/sqrtf(dt(a,a)));} static inline V mi(V a,V b,F t){return ad(mu(a,1-t),mu(b,t));}
static inline F cl(F x,F a,F b){return x<a?a:x>b?b:x;} static inline F ss(F a,F b,F x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
static inline F ha(int x,int y){unsigned n=(unsigned)x*374761393u+(unsigned)y*668265263u;n=(n^(n>>13))*1274126177u;return ((n^(n>>16))&0xffffff)/16777215.f;}
static inline F nd(F x,F y,F*dx,F*dy){F fx=floorf(x),fy=floorf(y);int i=fx,j=fy;x-=fx;y-=fy;F u=x*x*x*(x*(x*6-15)+10),w=y*y*y*(y*(y*6-15)+10),du=30*x*x*(x*(x-2)+1),dw=30*y*y*(y*(y-2)+1);F a=ha(i,j),b=ha(i+1,j),c=ha(i,j+1),d=ha(i+1,j+1);F k1=b-a,k2=c-a,k4=a-b-c+d;*dx=du*(k1+k4*w);*dy=dw*(k2+k4*u);return a+k1*u+k2*w+k4*u*w;}
static inline F ns(F x,F y){F a,b;return nd(x,y,&a,&b);}
static F fb(F x,F y,int o){F a=0,b=.5f;for(int i=0;i<o;i++){a+=b*ns(x,y);b*=.5f;F t=1.6f*x-1.2f*y;y=1.2f*x+1.6f*y;x=t+3.1f;}return a;}
static F er(F x,F y,int o){F a=0,b=1,d1=0,d2=0;for(int i=0;i<o;i++){F p,q,n=nd(x,y,&p,&q);d1+=p;d2+=q;a+=b*n/(1+d1*d1+d2*d2);b*=.5f;F t=1.6f*x-1.2f*y;y=1.2f*x+1.6f*y;x=t;}return a;}
static const F P[][4]={{-3110,9300,1500,.60},{-860,9000,2010,.66},{1830,9200,1230,.56},{4900,9400,1640,.56},{-5600,10500,1300,.5},{-2050,10400,1180,.5},{700,11200,1150,.45},{3300,11000,1080,.42},{7600,11000,1600,.5},{-1400,15500,2100,.36},{4100,16500,2000,.33},{-7500,16000,2300,.33},{9500,17000,2400,.32}};
static F alt(F x,F z,int o){
    F h=0; if(z>3300){
        F wx=x+520*(fb(x*.00062f+7,z*.00062f,3)-.44f)*2,wz=z+520*(fb(x*.00062f,z*.00062f+19,3)-.44f)*2,m=-900;
        for(int i=0;i<13;i++){F dx=wx-P[i][0],dz=wz-P[i][1],d=sqrtf(dx*dx+dz*dz+900),q=P[i][2]-d*P[i][3];F k=140;F e=cl(.5f+.5f*(q-m)/k,0,1);m=m*(1-e)+q*e+k*e*(1-e);}
        F s=ss(-500,900,m); F e=er(x*.00082f+3.3f,z*.00082f+1.7f,o); F rd=1-fabsf(2*fb(x*.0021f+5,z*.0021f,o>7?6:4)/.95f-1);
        m+=s*(560*(e-.62f)+120*(rd-.55f)); h=m>0?m:0; F b=ss(3300,5200,z); h*=b; }
    F r=(fb(x*.0011f+11,z*.0011f+4,4)-.45f)*150*ss(250,1500,z)*(1-ss(5200,7000,z)*.6f);
    F n=9*sinf(x*.0065f+.9f)*ss(20,160,z)+11*(fb(x*.008f+2,z*.0062f,4)-.45f)*ss(6,70,z)+ 2.6f*(fb(x*.035f+z*.012f,z*.075f,4)-.45f);
    F hill=26*ss(60,330,z)*ss(-90,320,x+z*.18f)+17*ss(90,420,z)*ss(120,-420,x);
    return h+r+(n+hill)*(1-ss(900,2600,z));}
static F near(F x,F z){return .16f*(fb(x*.45f+z*.16f,z*1.3f,4)-.45f)+.035f*(fb(x*2.6f,z*6.f,3)-.45f);}
static V luz; static int NO; static F HC;
static F som(V p,F t){F r=1,s=18+t*.004f;for(int i=0;i<70;i++){V q=ad(p,mu(luz,s));F h=q.y-alt(q.x,q.z,5);if(h<.02f*0-1)return 0;r=fminf(r,18*h/s);if(r<.01f)return 0;s+=cl(h*.55f,12+s*.02f,420);if(q.y>3300||s>14000)break;}return cl(r,0,1);}
static V MD; 
static V cielo(V d,F sx,F sy){F y=cl(d.y,0,1);V c;
    if(NO){c=mi(v(.060f,.098f,.165f),v(.012f,.024f,.055f),powf(cl(y*1.75f,0,1),.62f));c=ad(c,mu(v(.03f,.05f,.07f),expf(-y*15)));}
    else{c=mi(v(.52f,.47f,.55f),v(.065f,.165f,.385f),powf(cl(y*1.65f,0,1),.55f));c=ad(c,mu(v(.46f,.24f,.14f),expf(-powf((y-.035f)*13,2))));c=mi(c,v(.34f,.42f,.56f),.45f*expf(-y*34));}
    F md=acosf(cl(dt(d,MD),-1,1));F R=.0355f; F g=NO?1:.42f;
    c=ad(c,mu(v(.80f,.90f,1.f),g*(.15f*expf(-md*13)+.10f*expf(-powf(md/.075f,2)))));
    if(NO){ /* via lactea y estrellas */
        F u=(sx*.8f+sy*1.25f)-.02f,l=sx*1.25f-sy*.8f; F b=expf(-powf((u+.30f)/.13f,2)); F q=fb(sx*6+3,sy*6+8,6),q2=fb(sx*15+9,sy*15+2,5); c=ad(c,mu(v(.055f,.066f,.092f),b*cl(q*1.9f-.42f,0,1)*(1-.75f*ss(.44f,.62f,q2)))); (void)l;}
    return c;}
static V luna(V d,V c){ V up=v(0,1,0),r=nm(v(MD.z,0,-MD.x)),u=v(MD.y*r.z*-1+0,0,0);u=v(-MD.y*MD.x,1-MD.y*MD.y,-MD.y*MD.z);u=nm(u);(void)up;F x=dt(d,r)/.0355f,y=dt(d,u)/.0355f,q=x*x+y*y;if(q>1.03f)return c;F z=sqrtf(cl(1-q,0,1));
    F m=(.34f+.17f*(expf(-powf((x+.33f)*(x+.33f)+(y-.36f)*(y-.36f),1)/.075f)+expf(-((x-.25f)*(x-.25f)+(y-.42f)*(y-.42f))/.035f)+.9f*expf(-((x-.42f)*(x-.42f)+(y-.12f)*(y-.12f))/.045f)+expf(-((x+.52f)*(x+.52f)*.8f+(y+.08f)*(y+.08f)*.5f)/.06f)+.8f*expf(-((x+.22f)*(x+.22f)+(y+.38f)*(y+.38f))/.04f)+.6f*expf(-((x-.70f)*(x-.70f)+(y-.30f)*(y-.30f))/.015f))+.42f*(fb(x*2.3f+3,y*2.3f+1,6)-.46f)),n=fb(x*7+z*2,y*7+3,6);F a=1-.56f*ss(.36f,.52f,m)-.16f*(n-.45f)*2; F k=0;for(int i=0;i<26;i++){F cx=ha(i,71)*1.8f-.9f,cy=ha(i,72)*1.8f-.9f,cr=.022f+.075f*powf(ha(i,73),3),e=sqrtf((x-cx)*(x-cx)+(y-cy)*(y-cy))/cr;k+=.13f*expf(-powf((e-1)*4.2f,2))-.09f*expf(-e*e*1.8f);if(i<4&&cr>.03f)k+=.05f*expf(-e*.45f)*fabsf(ha((int)(atan2f(y-cy,x-cx)*9)+40,i)-.3f);}
    a=(a+k)*(.80f+.20f*z);V l=NO?mu(v(1.f,.985f,.94f),.74f*a*a):ad(mu(c,.50f),mu(v(1.f,.95f,.88f),.60f*a*a));return mi(l,c,ss(.965f,1.02f,sqrtf(q)));}
static V som_col(V p,F t,V rd){ int nr=t<320; F e=nr?.012f*t+.03f:.0011f*t; int o=11; 
    F hx=alt(p.x+e,p.z,o)-alt(p.x-e,p.z,o),hz=alt(p.x,p.z+e,o)-alt(p.x,p.z-e,o);
    if(t<900){F e2=fmaxf(.006f*t,.03f),k=1-ss(200,900,t);hx=hx*(1)+k*(near(p.x+e2,p.z)-near(p.x-e2,p.z))*e/e2;hz+=k*(near(p.x,p.z+e2)-near(p.x,p.z-e2))*e/e2;}
    V N=nm(v(-hx,2*e,-hz)); F b=alt(p.x,p.z,7);(void)b;
    F lejos=ss(2600,4200,p.z); F y=p.y;
    F rn=fb(p.x*.013f,p.z*.013f+y*.02f,5),rf=fb(p.x*.06f+y*.05f,p.z*.06f+y*.09f,4);
    F st=.47f+.16f*(rn-.45f)*2-.08f*ss(900,2000,y); F sn=ss(st-.10f,st+.10f,N.y+.16f*(rf-.45f)); sn=lejos>0?1-lejos*(1-sn):1;
    F estr=.5f+.5f*sinf(y*.055f+6*rn+p.x*.002f); V ro=mi(v(.062f,.060f,.064f),v(.150f,.132f,.120f),cl(.2f+.7f*rf+.35f*estr*rn,0,1)); V al=mi(ro,v(.90f,.92f,.95f),sn);
    /* bosque lejano al pie */
    F bo=ss(3000,3500,p.z)*ss(620,240,y+260*(rn-.45f))*ss(.55f,.80f,N.y); F bt=fb(p.x*.045f,p.z*.02f,4); al=mi(al,mi(v(.018f,.030f,.030f),v(.14f,.17f,.20f),.42f*bt),bo*.95f*ss(.30f,.46f,bt+.16f));
    F di=cl(dt(N,luz),0,1),sh=di>0?som(ad(p,mu(N,.3f+t*.0008f)),t):0; F ab=.55f+.45f*N.y; F oc=cl(.55f+.45f*ss(-.5f,.5f,(alt(p.x,p.z,11)-alt(p.x,p.z,4))/(20+.02f*t)+.25f),0,1);
    V LS,AM,BC; if(NO){LS=v(.60f,.74f,1.0f);AM=v(.050f,.080f,.135f);BC=v(.020f,.030f,.048f);LS=mu(LS,.62f);}else{LS=v(1.75f,1.04f,.60f);AM=v(.110f,.180f,.320f);BC=v(.12f,.09f,.10f);}
    V L=ad(ad(mu(LS,di*sh),mu(AM,ab*oc)),mu(BC,cl(.5f-.5f*N.z,0,1)*oc)); V c=mm(al,L);
    if(sn>.5f){V hv=nm(ad(luz,mu(rd,-1)));F sp=powf(cl(dt(N,hv),0,1),22)*.10f*sh;F fr=powf(1-cl(-dt(N,rd),0,1),4);c=ad(c,mu(LS,sp));c=ad(c,mu(AM,fr*.30f));
        if(NO){V hm=nm(ad(MD,mu(rd,-1)));c=ad(c,mu(v(.70f,.80f,1.f),powf(cl(dt(N,hm),0,1),26)*.16f));}
        if(t<260){int gx=(int)floorf(p.x*13),gz=(int)floorf(p.z*13);F g=ha(gx,gz);if(g>.9965f)c=ad(c,mu(LS,(g-.9965f)/.0035f*.55f*(sh*.8f+.2f)*(1-ss(90,260,t))));}}
    F f=1-expf(-powf(t/(NO?21000:17500),1.25f)); f=cl(f+ .42f*ss(2200,7000,t)*expf(-cl(y,0,4000)/210),0,.94f); V fc=NO?v(.060f,.098f,.160f):mi(v(.50f,.53f,.65f),v(.74f,.55f,.50f),cl(y/2300,0,1)*.7f); return mi(c,fc,f);}
int main(int n,char**a){int W=atoi(a[1]),H=atoi(a[2]);NO=atoi(a[3]);F*O=malloc(sizeof(F)*3*W*H);float*D=malloc(sizeof(float)*W*H);
    luz=NO?nm(v(.86f,.46f,-.10f)):nm(v(-.88f,.23f,-.24f)); const F f=.94f,HZ=.715f; HC=alt(0,0,8)+11.5f;
    F mx=(118.f/160-.5f)/f,my=(HZ*90-24)/160/f; MD=nm(v(mx,my,1)); int AA=W>2000?2:1;
    #pragma omp parallel for schedule(dynamic,8)
    for(int j=0;j<H;j++)for(int i=0;i<W;i++){V s=v(0,0,0);F dp=0;for(int k=0;k<AA;k++){F ox=AA>1?(k?.75f:.25f):.5f,oy=AA>1?(k?.3f:.7f):.5f;F sx=((i+ox)/W-.5f),sy=(HZ-(j+oy)/H)*H/W;V d=nm(v(sx/f,sy/f,1));V o=v(0,HC,0);F t=1,hit=0;V c;
            if(d.y<.32f){for(int q=0;q<420;q++){V p=ad(o,mu(d,t));F h=p.y-alt(p.x,p.z,t<700?8:t<4200?6:9);if(h<.00035f*t){hit=1;break;}F paso=h*(t>4000?.34f:.42f);t+=fmaxf(paso,.0006f*t+.02f);if(t>26000||(p.y>3400&&d.y>0))break;}}
            if(hit){c=som_col(ad(o,mu(d,t)),t,d);dp=t;}else{c=cielo(d,sx,sy);c=luna(d,c);dp=1e6;}s=ad(s,c);}
        s=mu(s,1.f/AA);F*q=O+3*(j*(long)W+i);q[0]=s.x;q[1]=s.y;q[2]=s.z;D[j*(long)W+i]=dp;}
    FILE*g=fopen(a[4],"wb");fwrite(O,sizeof(F),3L*W*H,g);fwrite(D,4,(long)W*H,g);fclose(g);
    /* abetos: sitio en pantalla, alto y distancia */
    g=fopen(a[5],"w");srand(5);for(int k=0;k<5200;k++){F z=180+powf(rand()/(F)RAND_MAX,1.7f)*3300,x=(rand()/(F)RAND_MAX-.5f)*z*1.25f;F m=fb(x*.0052f+40,z*.0052f+3,3);F sx=x/z*f;if(m<(z<620?.50f:.40f))continue;if(z<620&&sx>-.17f&&sx<.55f)continue;if(z<330&&sx>-.27f)continue;F y=alt(x,z,8);F al=10+13*rand()/(F)RAND_MAX;F px=(sx+.5f)*W,py=HZ*H-(y-HC)/z*f*W;fprintf(g,"%f %f %f %f\n",px,py,al/z*f*W,z);}{const F c[][3]={{-.478f,92,15},{-.415f,118,13},{-.452f,150,17},{-.372f,165,12},{-.40f,205,16},{-.335f,215,11},{-.352f,262,15},{-.305f,290,13},{-.275f,330,15},{-.49f,190,15},{-.43f,250,18},{.492f,240,15},{.462f,330,14},{.485f,420,17},{.44f,470,13}};for(int k=0;k<15;k++){F z=c[k][1],x=c[k][0]*z/f,y=alt(x,z,8);fprintf(g,"%f %f %f %f\n",(c[k][0]+.5f)*W,HZ*H-(y-HC)/z*f*W,c[k][2]/z*f*W,z);}}fclose(g);return 0;}
