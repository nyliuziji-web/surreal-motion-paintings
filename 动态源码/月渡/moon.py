"""水脈. Python 3.11+, NumPy, SciPy, Pillow. python moon.py --width 4200"""
import argparse
from functools import lru_cache
import math
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image, ImageDraw, ImageFilter, ImageCms
from bird_source import bird_plate, curve

W,H=1000,790
def ramp(x):
    return .5+.5*np.tanh(np.clip(x,-20,20))
def bell(x):
    return np.exp(-np.minimum(100,x*x))
@lru_cache(maxsize=4)
def paper(seed,h,w,zoom):
    gen=np.random.default_rng(seed)
    a=gen.normal(128,32,(max(2,int(h/zoom)),max(2,int(w/zoom)))).clip(0,255).astype('uint8')
    return np.asarray(Image.fromarray(a).resize((w,h), Image.Resampling.BICUBIC),dtype='f')-128

@lru_cache(maxsize=1)
def branch():
    # A pendulous bough on a separate ink block, reflected with the moon.
    rng=np.random.default_rng(402)
    s=2; im=Image.new('L',(W*s,H*s));d=ImageDraw.Draw(im)
    def poly(p,c):d.polygon([tuple(v*s) for v in p],fill=c)
    def stem(anchors,r,ink):
        p=curve(anchors);t=np.linspace(0,1,len(p));tangent=np.gradient(p,axis=0);n=tangent[:,::-1]*[-1,1]
        n/=np.linalg.norm(n,axis=1)[:,None];offset=n*(r*(1-t)**.72+.08)[:,None]
        poly(np.vstack([p+offset,(p-offset)[::-1]]),ink);return p
    limbs=[([(-90,49),(32,88),(131,107),(206,143),(276,191),(336,209)],12),
           ([(72,99),(118,130),(141,173),(159,208),(181,232)],5),
           ([(170,127),(234,129),(272,115),(319,111),(366,122)],4.1)]
    for line,r in limbs:
        p=stem(line,r,235)
        for i in sorted(rng.choice(np.arange(22,len(p)-3),13,False)):
            a=p[i];length=rng.uniform(23,83);dx=rng.uniform(6,45)
            twig=stem([a,a+[dx*.28,length*.19],a+[dx*.53,length*.57],a+[dx,length]],rng.uniform(.65,1.8),225)
            for j in rng.choice(np.arange(5,len(twig)),rng.integers(5,10),False):
                x,y=twig[j];dd=rng.uniform(-14,22);l=rng.uniform(12,32)
                stem([(x,y),(x+dd*.7,y+l*.4),(x+dd,y+l)],rng.uniform(1.5,3.6),int(rng.integers(155,243)))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.52)))

STROKES=((.118,.214),(.237,.327),(.345,.436))

def smoothstep(a,b,t):
    q=min(1,max(0,(t-a)/(b-a)))
    return q*q*(3-2*q)

def bird_drift(phase):
    t=(phase/math.tau)%1
    advance=sum(weight*smoothstep(a,b,t) for weight,(a,b) in zip((.39,.36,.25),STROKES))
    back=smoothstep(.47,.99,t)
    u=advance-back
    return 75*u, -13*u+10*math.sin(phase)*u

def bird_pose(phase):
    t=(phase/math.tau)%1
    head=0.0;chick=0.0
    for a,b in STROKES:
        head+=smoothstep(a-.024,a+.019,t)-smoothstep(b-.018,b+.038,t)
        chick+=smoothstep(a+.020,a+.074,t)-smoothstep(b+.025,b+.070,t)
    look=smoothstep(.46,.54,t)-smoothstep(.62,.72,t)
    return head,chick,look

def current_wakes(x,y,phase,bx,by):
    """Each stroke leaves a spreading, fading train at its earlier position."""
    t=(phase/math.tau)%1
    wake=0.
    for a,b in STROKES:
        release=a+(b-a)*.67
        age=(t-release)%1
        if age >= .37:
            continue
        ox,oy=bird_drift(math.tau*release)
        reach=5+age*118
        along=(x-526-ox+age*94)*.43
        across=(y-482-oy-10*age)*1.68
        radius=np.sqrt(along*along+across*across+1)
        r=(radius-reach)/(6+16*age)
        pulse=smoothstep(0,.018,age)*(1-smoothstep(.17,.37,age))
        fan=.28+.72*ramp(-along/9)
        wake+=.51*pulse*fan*bell(r/1.54)*np.cos(3.45*r)
    # A close pressure wave follows the breast even when it drifts back.
    along=(x-606-bx)*.58
    across=(y-485-by)*2.2
    radius=np.sqrt(along*along+across*across+1)
    bow=bell((radius-12)/10)*np.cos((radius-12)*.31)*ramp((along+4)/16)
    head,_,_=bird_pose(phase)
    return wake+(.14+.29*head)*bow

def water(x,y,phase=0):
    # Long reflection folds and short cross-ripples drift in different directions.
    a=.011*x+.004*y;b=.006*x-.009*y
    slow=math.sin(phase);crossing=1-math.cos(phase)
    pack=.52+.34*np.sin(b+.74*np.sin(.006*y)+.31*slow)+.13*np.sin(.013*x-.21*crossing)
    p=.101*y+.000049*y*y+.007*x+1.84*np.sin(a)+.53*np.sin(.016*x-.014*y)
    q=.194*y-.011*x+1.09*np.sin(.009*x+.008*y)+1.7*np.sin(b)
    r=.35*y+.017*x+.8*np.sin(a*1.65)+1.8*np.sin(b)
    long=.64*slow+.52*(np.cos(.012*x-.007*y-phase)-np.cos(.012*x-.007*y))
    short=.34*(np.sin(.019*x+.011*y+phase)-np.sin(.019*x+.011*y))-.14*crossing
    p+=long
    q+=long*.36+short*.72
    r+=short*1.14+.13*np.sin(2*phase)
    broad=np.sin(p)+.48*np.sin(q)
    capillary=(.08+.2*pack)*np.sin(r)
    tide=broad+capillary
    drift=np.sin(.042*y+.010*x+1.6*np.sin(b)+.28*crossing)
    bx,by=bird_drift(phase)
    wake=current_wakes(x,y,phase,bx,by)
    return pack*tide+.34*drift+wake,capillary,wake

def design(width,variant=0,phase=0):
    h=round(width*H/W);k=width/W;plate=branch(); arr=np.empty((h,width,3),np.uint8)
    xx=(np.arange(width,dtype='f')[None,:]+.5)/k
    mottle=paper(14,h,width,13*k);fine=paper(128,h,width,2.1*k)
    gen=np.random.default_rng(854)
    bx,by=bird_drift(phase)
    for j in range(0,h,72):
        y=(np.arange(j,min(h,j+72),dtype='f')[:,None]+.5)/k
        x=xx;w,capillary,wake=water(x,y,phase)
        depth=.40+.0013*y
        u=x+depth*(40*w+7*np.sin(.047*y+.004*x))
        v=y+depth*(78*w+9*np.sin(.091*y-.01*x))*(1-.73*bell((x-527-bx)/119)*bell((y-492-by)/22))
        # Light catches across the varnish in three distinct ink densities.
        if variant==2: dist=(u-350-.33*v-112*np.sin(v*.006))/117
        else:dist=np.sqrt(((u-376)/207)**2+((v-316)/187)**2)
        if variant==2:dist=abs(dist)
        halo=bell(dist*.87)
        trees=map_coordinates(plate,np.broadcast_arrays(v*2,u*2),order=1,mode='constant')/255.
        dist+=.00022*mottle[j:j+y.shape[0]]+.00014*fine[j:j+y.shape[0]]
        lit=ramp((1-dist)*88)
        slip=ramp((1.075-dist)*37)
        broad=.5+.5*np.sin(.006*x+.003*y)
        dark=np.stack(np.broadcast_arrays(30+11*halo+5*broad+1.9*w,49+15*halo+6*broad+2.1*w,57+16*halo+5*broad+1.8*w),axis=-1)
        edge=np.array([116,139,134]);silver=np.array([210,202,163])
        if variant==1: dark=211-(dark-[20,32,37])*1.35;silver=np.array([40,62,68]);edge=np.array([107,128,127])
        def over(under,ink,amount):return under+(ink-under)*amount[...,None]
        rgb=over(dark,edge,slip*.56);rgb=over(rgb,silver,lit*(.94+.034*np.sin(.012*v)))
        rgb=over(rgb,np.array([22,42,46]),trees*(.58+.34*lit))
        # A second, shallow sky reflection: broad vapour bands fold into
        # hairline flashes where the virtual viewing direction turns sharply.
        vapour=v+.12*u+19*np.sin(u*.013)+7*np.sin(u*.027)
        clouds=(bell((vapour-337)/11)*.40+bell((vapour-352)/4)*.33+
                bell((vapour-446)/7)*.63+bell((vapour-449)/25)*.23)
        clouds*=ramp((u-268)/80)
        rgb=over(rgb,np.array([83,104,107]),clouds*lit*(1-.64*trees))
        # The surrounding water retains a silvery bank of sky; its darkness
        # has a direction even where the lunar disk is absent.
        bank=bell((u-430+.48*v)/338)*bell((v-416)/430)
        ribbon=bell((vapour-467)/7)+.49*bell((vapour-486)/4)+.69*bell((vapour-614)/9)
        rgb=over(rgb,np.array([104,131,133]),(1-lit)*bank*(.12+.36*np.minimum(1,ribbon)))
        # Fragments of the moon on steeper facets make an interrupted path.
        distance=np.abs(u-374+.10*(v-400))
        glimmer=bell(distance/(128+.14*np.maximum(v-400,0)))*bell((y-513)/127)
        facets=ramp((w-(.95+.21*np.sin(x*.026+y*.013)))/.043)
        rgb=over(rgb,np.array([183,186,158]),(1-lit)*facets*glimmer*.68)
        # Short wind marks interrupt the silver ink only on the turned face.
        raked=bell((u-447+.09*(v-350))/267)*bell((y-466)/205)
        dry=bell((capillary-.16)/.075)*raked*(.44+.56*ribbon.clip(0,1))
        rgb=over(rgb,np.array([158,168,150]),(1-lit)*dry*.13)
        struck=ramp((wake-.081)/.065)*np.minimum(1,np.abs(wake)*2.35)
        rgb=over(rgb,np.array([154,171,155]),struck*(.41-.30*lit))
        fibre=mottle[j:j+y.shape[0]]*.039+fine[j:j+y.shape[0]]*.046+gen.normal(0,1.45,w.shape)
        arr[j:j+y.shape[0]]=np.clip(rgb+fibre[:,:,None],0,255)
    return Image.fromarray(arr)

def pigments(bird,w):
    k=w/W;l=.77
    br=bird.resize((round(278*k*l),round(136*k*l)),Image.Resampling.LANCZOS)
    ar=np.asarray(br);rgb=ar[:,:,:3].astype(float)
    lum=rgb@np.array([.27,.60,.13])
    stops=[0,40,61,82,111,147,183,218,255]
    palette=np.array([[18,32,36],[26,40,43],[41,52,49],[65,72,62],[103,102,80],[151,143,112],[200,188,148],[225,209,166],[235,218,179]])
    painted=np.stack([np.interp(lum,stops,palette[:,i]) for i in range(3)],axis=2)
    chest=ramp((rgb[:,:,0]-rgb[:,:,1]-25)/6)
    painted+=chest[:,:,None]*[30,5,-1]
    # A sliver of reflected sky picks out the far shoulder and the chick's crown.
    solid=ar[:,:,3]>145
    edge=np.argmax(solid,axis=0)[None,:]
    vy=(np.arange(ar.shape[0])[:,None]-edge)/(k*l)
    gx=np.arange(ar.shape[1])[None,:]/(k*l)
    highlight=bell((vy-.18)/.72)*(.17+.48*bell((gx-125)/20))*(.64+.36*np.sin(gx*.67))
    painted+=highlight[:,:,None]*[75,72,61]
    wet=1-np.argmax(solid[::-1],axis=0)[None,:]+ar.shape[0]-np.arange(ar.shape[0])[:,None]
    painted-=np.exp(-np.maximum(wet,0)/(6*k*l))[:,:,None]*[18,15,8]
    zedge=np.clip((wet/(k*l)-1.85-.62*np.sin(gx*.23))/1.9,0,1)
    return np.dstack([painted.clip(0,255).astype(np.uint8),ar[:,:,3]]),(ar[:,:,3]*zedge).astype('uint8')

def articulated_birds(plate,waterline,k,phase):
    # Inverse deform the existing tapering pigment. Neck, chick and flank have
    # different timing and falloffs. The submerged belly remains at the waterline.
    head,chick,look=bird_pose(phase)
    py,px=np.mgrid[:plate.shape[0],:plate.shape[1]].astype('f')
    x=px/(.77*k)-11;y=py/(.77*k)-13
    shoulder=bell((x-205)/56)*ramp((62-y)/11)
    chick_head=bell((x-128)/27)*ramp((52-y)/5)
    wing=bell((x-95)/63)*bell((y-75)/32)
    dx=shoulder*(4.1*head-1.7*look)+chick_head*(2.7*chick-1.4*look)-wing*1.5*head
    dy=shoulder*(2.7*head-5.3*look+.066*(x-206)*head)-chick_head*(3.6*chick+.6*look)+wing*.92*head
    coords=[py-dy*.77*k,px-dx*.77*k]
    posed=np.stack([map_coordinates(plate[:,:,i],coords,order=1,mode='constant') for i in range(4)],axis=-1)
    return posed,map_coordinates(waterline,coords,order=1,mode='constant')

def place_birds(im,plates,phase=0):
    k=im.width/W;l=.77
    mirror,matte=articulated_birds(*plates,k,phase)
    out=Image.fromarray(mirror)
    bx,by=bird_drift(phase)
    L,T=round((436+bx)*k),round((399+by)*k)
    mw=mirror.shape[1]
    h=round(49*k)
    y,x=np.mgrid[:h,:mw];v=y/k
    axis=round(118*l*k); w,capillary,wake=water((L+x)/k,(T+axis+y)/k,phase)
    coords=[axis-2.25*y+(4+v*.69)*w*k,x+(2+v*.56)*(w+.81*wake)*k]
    refl=np.stack([map_coordinates(mirror[:,:,i],coords,order=1,mode='constant') for i in range(4)],axis=-1)
    refl[:,:,3]=(refl[:,:,3]*np.exp(-v/24)*(.26+.26*ramp(w*5))*(.83+.17*ramp(22*capillary))).astype('uint8')
    im.paste(Image.fromarray(refl),(L,T+axis),Image.fromarray(refl[:,:,3]))
    # At this angle the near waterline erases the bottom of the bird. Keep the
    # image behind that edge, including the displaced echo, available for mixing.
    im.paste(out,(L,T),Image.fromarray(matte))
    # Fine, overlapping creases around the breast share their local ink colour.
    d=ImageDraw.Draw(im)
    for cx,cy,rx,ry,a,b,alpha in [(550,483,76,9,-.43,.90,.26),
            (541,482,99,13,.01,1.08,.21),(525,484,109,14,.82,2.53,.27),
            (516,481,137,20,1.67,2.85,.20),(542,483,95,11,2.27,2.96,.24)]:
        angles=np.linspace(a,b,81)
        for t0,t1 in zip(angles[:-1],angles[1:]):
            pts=[(k*(bx+cx+rx*np.cos(t)),k*(by+cy+ry*np.sin(t)+.55*np.sin(4*t))) for t in (t0,t1)]
            px,py=map(round,pts[0]);old=np.array(im.getpixel((px,py)),float)
            ink=np.array([163,172,153]) if old[0]<110 else np.array([66,85,83])
            m=alpha*max(0,np.sin(np.pi*(t0-a)/(b-a)))
            d.line(pts,fill=tuple((old+(ink-old)*m).astype(int)),width=max(1,round(.49*k)))
    return im


def reeds(im,phase=0):
    """The wind has bowed the fruiting stems at different heights."""
    k=im.width/W
    g=np.random.default_rng(61);d=ImageDraw.Draw(im)
    def mark(p,thick,colour):
        rest=curve(p);pts=rest.copy();t=np.linspace(0,1,len(pts))
        sway=np.clip((790-pts[:,1])/304,0.,1.1)**2
        wind=math.sin(phase-.51)+.51*math.sin(2*phase-.83)
        pts[:,0]+=sway*wind*(4.8+2.1*np.sin(pts[:,0]*.012))
        pts[:,1]+=sway*wind*1.47
        tangent=np.gradient(pts,axis=0);n=tangent[:,::-1]*[-1,1]
        n/=np.maximum(.00001,np.linalg.norm(n,axis=1)[:,None])
        off=n*(thick*(1-t)**.67+.08)[:,None]
        d.polygon([tuple(z*k) for z in np.vstack((pts+off,(pts-off)[::-1]))],fill=colour)
        return rest
    for root,shoulder,neck,tip,scale in [

        ((1025,855),(964,672),(902,534),(833,494),1.12),
        ((1060,775),(1025,634),(1002,571),(973,540),.64)]:
        st=mark([root,shoulder,neck,tip],1.5*scale,(20,39,44))
        hi=st[21:34:2]+[-.55,-.35];mark(hi,.34,(93,106,98))
        for i in np.linspace(len(st)*.67,len(st)-2,12).astype(int):
            a=st[i];u=(i/len(st)-.65)/.35
            for side in (-1,1):
                lng=(1.12-u)*g.uniform(19,41)*scale
                offset=np.array([-lng,side*lng*.55+3])
                mid=a+offset*.58+[0,-3];end=a+offset
                mark([a,mid,end],.40*scale,(67,81,78))
                for t in (.54,.77,1):
                    base=a+offset*t
                    for _ in range(2):
                        e=base+[-g.uniform(3,9)*scale,g.uniform(-2,5)*scale]
                        shade=int(g.uniform(48,83))
                        mark([base,(base+e)*.5+[0,-.5],e],.79*scale,(shade+5,shade+10,shade+1))
    for p,th,c in [
        ([(998,862),(980,774),(921,697),(854,652)],3.4,(22,40,45)),
        ([(1037,854),(985,712),(980,621),(991,562)],2.9,(25,44,48)),
        ([(1020,833),(954,758),(879,727),(831,722)],2.15,(24,43,48))]:
        mark(p,th,c)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--width',type=int,default=4200);parser.add_argument('--variant',type=int,choices=[0,1,2],default=0);parser.add_argument('--output',default='minamo.png')
    parser.add_argument('--time',type=float,default=0,help='Seconds into the ten-second cycle')
    parser.add_argument('--frames',type=Path,help='Output directory for a PNG sequence')
    parser.add_argument('--fps',type=int,default=24)
    parser.add_argument('--start',type=int,default=0)
    parser.add_argument('--end',type=int)
    args=parser.parse_args()
    bird=pigments(bird_plate(max(2,.77*args.width/W)),args.width)
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    def render(time,output):
        phase=math.tau*(time%10)/10
        im=design(args.width,args.variant,phase)
        place_birds(im,bird,phase)
        reeds(im,phase)
        im.save(output,icc_profile=profile,dpi=(300,300),compress_level=2)
    if args.frames:
        args.frames.mkdir(parents=True,exist_ok=True)
        end=args.end if args.end is not None else args.fps*10
        for frame in range(args.start,end):
            render(frame/args.fps,args.frames/f'{frame:04d}.png')
    else:
        render(args.time,args.output)
if __name__=='__main__':main()
