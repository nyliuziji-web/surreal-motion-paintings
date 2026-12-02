"""Grebe plate. Extracted from the second Watari painting; no external assets."""
import math
import numpy as np
from math import sin,cos,pi
from scipy.interpolate import CubicSpline
from PIL import Image,ImageDraw,ImageFilter

BX,BY=355,526
BW,BH=278,136
def curve(anchors,closed=False):
    pts=np.array(anchors,dtype=float)
    if closed:pts=np.vstack((pts,pts[0]))
    t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1)**.5)]
    return CubicSpline(t,pts,bc_type='periodic' if closed else 'natural')(
        np.linspace(0,t[-1],max(36,len(anchors)*12)))

def sig(x):
    return (1+np.tanh(x))*.5

def bird_plate(scale):
    # Paint on a larger plate, including at preview resolution.
    k=max(6,scale*1.65);w,h=round(BW*k),round(BH*k)
    x=np.arange(w,dtype='f')[None,:]/k-11
    y=np.arange(h,dtype='f')[:,None]/k-13
    rr=np.random.default_rng(197)
    def xy(pts):return [((a+11)*k,(b+13)*k) for a,b in pts]
    def mask(pts,blur=.16):
        im=Image.new('L',(w,h));ImageDraw.Draw(im).polygon(xy(curve(pts,True)),fill=255)
        return im.filter(ImageFilter.GaussianBlur(blur*k)) if blur else im
    def wash(rgb,other,amount):
        return rgb+(np.array(other,dtype='f')-rgb)*np.clip(amount,0,1)[...,None]
    def bump(cx,cy,rx,ry):
        return np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
    def pigment(rgb):
        return Image.fromarray(np.clip(rgb,0,255).astype('uint8')).convert('RGB')
    def marks(im,area,vector,quantity,span,width,strength):
        # A curved belly taper disintegrates into a split tip on dry strokes.
        # Pigment is sampled from the local underpainting, so marks turn around
        # the form without drawing dark borders between neighbouring tracts.
        ink=ImageDraw.Draw(im);sample=im.copy().load()
        for _ in range(quantity):
            px=rr.uniform(area[0],area[2]);py=rr.uniform(area[1],area[3])
            vx,vy=vector(px,py);a=math.atan2(vy,vx)+rr.normal(0,.12)
            l=rr.uniform(*span);rad=rr.uniform(*width);bend=rr.uniform(-.14,.18)*l
            v=np.array([cos(a),sin(a)]);n=np.array([-v[1],v[0]])
            start=np.array([px,py])
            t=np.array([0,.21,.47,.74,1.])
            spine=start+t[:,None]*l*v+np.sin(t*pi)[:,None]*bend*n
            d=(np.sin(t*pi)**.78*rad)[:,None]*n
            ix=int(np.clip((px+11)*k,0,w-1));iy=int(np.clip((py+13)*k,0,h-1))
            tone=np.array(sample[ix,iy]);value=rr.uniform(*strength)
            c=tuple(np.clip(tone+value*np.array([1,.89,.72]),0,255).astype(int))
            ink.polygon(xy(np.vstack((spine+d,(spine-d)[::-1]))),fill=c)
            if rad>.5 and rr.random()<.36:
                strand=spine[2:]+n*rad*.56
                ink.line(xy(strand),fill=tuple(np.clip(tone+value*.46,0,255).astype(int)),width=max(1,round(k*.09)))
    body=[(3,83),(1,77),(4,64),(12,56),(27,51),(48,46),(75,43),(102,44),(127,47),(149,45),(162,34),(165,19),(171,8),(184,1),(198,-.5),(211,3),(221,10),(228,18),(230,25),(227,33),(221,41),(219,52),(223,62),(225,72),(224,79),(219,87),(208,93),(197,97),(173,102),(135,105),(97,105),(58,102),(27,98),(10,92)]
    matte=mask(body)
    # Rub the rear silhouette into individual tufts where the plumage leaves water.
    md=ImageDraw.Draw(matte)
    upper=np.argmax(np.asarray(matte)>140,axis=0)/k-13
    for _ in range(920):
        px=rr.uniform(1.8,60);py=upper[round((px+11)*k)]
        amp=.25+1.6*np.exp(-((px-16)/14)**2)
        dx=rr.uniform(-2.0,.2)*amp;dy=-rr.gamma(1.3,.65)*amp
        md.line(xy([(px+.7,py+1.5),(px+dx,py+dy)]),fill=int(rr.uniform(100,235)),width=max(1,round(k*rr.uniform(.11,.45))))
    col=np.zeros((h,w,3),np.float32)+[57,51,46]
    col=wash(col,[105,94,74],.74*bump(99,82,110,37))
    col=wash(col,[163,151,123],.91*bump(26,87,60,21)+.45*bump(105,95,76,17))
    col=wash(col,[159,148,126],.64*bump(18,60,28,20))
    col=wash(col,[32,36,37],.87*bump(186,15,49,36)+.68*bump(175,63,28,36))
    col=wash(col,[79,78,73],.46*bump(184,7,25,11))
    # Chestnut cheek rolls down the near side of the neck to the breast.
    crest=25+.19*(215-x)+6*np.sin((x-165)/19)
    cheek=sig((y-crest)/3.8)*sig((x-159-.26*(y-37))/6)
    col=wash(col,[129,73,51],cheek*.93)
    col=wash(col,[168,101,66],.76*bump(206,43,23,18)*cheek)
    col=wash(col,[95,64,49],.74*bump(209,79,25,21))
    col=wash(col,[58,55,47],.65*bump(124,103,111,5))
    col=wash(col,[37,35,33],.62*bump(107,54,38,7))
    col=wash(col,[44,46,41],.69*bump(220,86,27,16)+.39*bump(218,32,12,8))
    col=wash(col,[128,86,60],.31*bump(196,66,16,14))
    col=wash(col,[132,121,98],.65*bump(20,62,27,10))
    col=wash(col,[62,58,48],.47*bump(106,74,60,8))
    adult=pigment(col)
    # Stagger pointed coverts down the rounded near wing. Several filaments share
    # one quill; the soft rim of each feather is lit only along part of its length.
    feather_draw=ImageDraw.Draw(adult)
    for row in range(5):
        for i in range(12):
            px=39+i*9+rr.uniform(-4,4);py=59+row*4.3-4*sin((px-38)/101*pi)+rr.uniform(-2,2)
            length=rr.uniform(9,19)*(1-.06*row);dy=length*(.25+.37*sin((px-25)/123*pi))
            local=col[round((py+13)*k),round((px+11)*k)]
            for j in range(11):
                f=rr.uniform(-1,1);lw=rr.uniform(.11,.45)
                a=(px+rr.uniform(-1,1),py+f*2)
                b=(px-length*.46,py+dy*.27+f*1.6)
                c=(px-length*rr.uniform(.88,1.05),py+dy+f*.22)
                val=-11+8*f+rr.uniform(-5,6)
                colour=tuple(np.clip(local+val*np.array([1,.88,.73]),0,255).astype(int))
                feather_draw.line(xy(curve([a,b,c])),fill=colour,width=max(1,round(k*lw)))

    def flow(px,py):
        head=float(sig((px-160)/10));v=(py-22)/26
        return -1+.88*head*float(sig((py-48)/12)), (.30+.22*sin((px-28)/42))*(1-head)+head*(.28+1.38*float(sig(v)))
    marks(adult,(0,0,233,107),flow,15500,(.7,4.1),(.075,.30),(-10,12))
    marks(adult,(0,58,170,105),flow,3200,(2.4,8.6),(.15,.59),(-13,18))
    marks(adult,(159,-2,233,91),flow,5600,(.55,2.85),(.065,.19),(-13,15))
    # Larger contour feathers are grouped into overlapping tracts over the flank.
    marks(adult,(26,55,161,83),lambda a,b:(-1,.22+.31*sin((a-32)/78)),720,(3,9),(.17,.48),(-13,16))
    for px,py,rx,ry in [(213,19.8,6.3,4.8)]:
        ar=np.asarray(adult).copy()
        ar=wash(ar,[35,34,31],.70*bump(px,py,rx,ry))
        adult=pigment(ar)
    out=Image.new('RGBA',(w,h));out.paste(adult,(0,0),matte)
    def pooled(pts,top,bottom,axis,soft=.09):
        amt=np.clip((y-axis[0])/(axis[1]-axis[0]),0,1)+0*x
        im=pigment(wash(np.zeros((h,w,3),'f')+top,bottom,amt))
        out.paste(im,(0,0),mask(pts,soft))
    def line(pts,color,width):
        ImageDraw.Draw(out).line(xy(curve(pts)),fill=color,width=max(1,round(k*width)),joint='curve')
    # Both mandibles meet along a narrowing, slightly descending commissure.
    pooled([(221,20),(229,19.7),(238,22.2),(249,24),(256,23.8),(249,26.5),(240,30.1),(230,32.6),(223,29.4)], [99,95,79],[41,42,40],(19,32))
    line([(229,26.2),(236,26.9),(244,26.2),(253,24.6)],'#353735',.64)
    line([(232,21.2),(238,22.8),(246,24.1)],'#a09b7f',.42)
    pooled([(220.7,23.2),(223,21.9),(226.5,22.4),(229.6,24.3),(231.2,27.3),(229,30),(225.3,31.7),(222.3,32.6),(222.5,29.1),(220.4,27.2)], [202,190,128],[159,148,92],(22,32))
    line([(230.5,23.9),(232.2,23.7),(233.1,24)],'#383831',.6)
    def iris(cx,cy,rx,ry):
        radius=np.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2)
        ar=np.zeros((h,w,3),'f')+[52,44,39]
        ring=sig((.88-radius)/.048)
        ar=wash(ar,[191,175,117],ring)
        ar=wash(ar,[231,214,151],.68*bump(cx-.9,cy+1.3,1.6,1.1))
        ar=wash(ar,[28,28,27],sig((.47-radius)/.035))
        ar=wash(ar,[250,242,212],bump(cx+.57,cy-.71,.51,.48))
        alpha=Image.fromarray((255*sig((1-radius)/.035)).astype('uint8'))
        out.paste(pigment(ar),(0,0),alpha)
    iris(213.5,20.1,3.68,3.29)
    line([(209.4,19.7),(211,17.65),(213.7,16.7),(216.2,17.75)],'#474138',.57)
    line([(210.4,22.25),(212.7,23.6),(215.1,23.1)],'#ad9270',.36)
    # Chick: compact rump pressed into underwing; stripes painted in the grain
    # of the down. Dark umber ground shows through the light facial ribbons.
    chick=[(57,56),(61,48),(70,43),(81,41),(90,42),(97,39),(101,33),(108,28),(117,26.3),(126,27.6),(133,32),(137.3,38),(138.5,43.6),(137,48),(132,52),(124,55),(113,56.6),(102,56),(92,60),(72,62)]
    cm=mask(chick,.36)
    cc=np.zeros((h,w,3),'f')+[90,79,62]
    cc=wash(cc,[145,132,104],.86*bump(79,47,22,11))
    cc=wash(cc,[214,200,162],.93*bump(126,45,26,21))
    cc=wash(cc,[161,145,113],.76*bump(110,34,18,13))
    cc=wash(cc,[66,60,48],.79*bump(92,59,40,7))
    def band(points,width,tone,opacity):
        nonlocal cc
        im=Image.new('L',(w,h))
        ImageDraw.Draw(im).line(xy(curve(points)),255,width=round(width*k),joint='curve')
        v=np.asarray(im.filter(ImageFilter.GaussianBlur(.47*k)))/255
        cc=wash(cc,tone,v*opacity)
    for a in [0,1,2]:
        band([(64,44+4*a),(78,44+4*a),(85,47+3.1*a),(97,50.5+2*a)],2.3,[58,53,44],.94)
    band([(99,34),(110,31),(122,29),(134,34)],3.0,[59,54,46],.92)
    band([(98,42),(105,39),(111,35.5),(120,33.2),(127,32.7),(133,34.7)],2.25,[220,202,161],.96)
    band([(95,46),(103,44),(112,39.4),(122,36.3),(133,36),(138,37.5)],3.0,[61,54,44],.97)
    band([(97,51),(109,47.5),(117,44.9),(126,43.7),(135,44.2)],1.7,[76,65,51],.80)
    band([(109,53),(118,51),(125,48.6),(132,48.3)],1.35,[114,97,73],.74)
    band([(99,33),(103,31.5),(109,29.5),(116,28.8)],1.1,[222,204,164],.88)
    band([(134,38.6),(130,38.2),(126.4,39.6),(124,41.7)],1.3,[96,78,57],.84)
    cc=wash(cc,[76,61,48],.54*bump(138,48.5,12,4.5)+.32*bump(102,52,12,6))
    small=pigment(cc)
    marks(small,(56,25,141,62),lambda a,b:(-1,.18+.42*sin((a-93)/20)),5900,(.38,2.55),(.065,.22),(-20,24))
    out.paste(small,(0,0),cm)
    down_edge=np.argmax(np.asarray(cm)>145,axis=0)/k-13
    down=ImageDraw.Draw(out);samples=small.load()
    for _ in range(570):
        px=rr.uniform(59.5,136);py=down_edge[round((px+11)*k)]
        if py<24 or py>62:continue
        c=samples[round((px+11)*k),round((py+13.7)*k)]
        dst=(px-rr.uniform(.15,1.05),py-rr.uniform(.08,.75))
        down.line(xy([(px+.25,py+.55),dst]),fill=(*c,rr.integers(110,220)),width=max(1,round(k*.17)))
    pooled([(136,41.8),(139,42.4),(142.5,44.2),(147.3,46.9),(147.9,47.6),(143,47.8),(138.7,48.2),(135.8,47.6),(135,45.6)], [187,145,104],[144,104,77],(42,49))
    line([(138.4,46.2),(142,46.9),(147,47.4)],'#776050',.39)
    line([(137.1,42.7),(139,43),(141.1,44)],'#d8b38a',.4)
    line([(126.1,40.65),(128.3,41.55),(130.4,41.5),(132.75,40.65)],'#4b4035',.79)
    line([(127.0,42.0),(129.6,42.43),(132,41.7)],'#d4c3a3',.38)
    # Soft saddle of nearer scapulars occludes the bottom edge of the chick.
    lip=[(42,58),(58,55.1),(74,55.6),(88,57.4),(99,58),(108,56),(118,54.7),(128,54.8),(139,51.5),(153,45),(164,44),(156,58),(131,69),(93,73),(59,68)]
    lm=mask(lip,.85)
    lc=wash(col,[94,83,64],.35*bump(95,58,45,12))
    lc=wash(lc,[43,42,35],.76*bump(108,54.5,33,3.2))
    lc=wash(lc,[142,126,96],.38*bump(93,61,59,4.7))
    lipim=pigment(lc)
    marks(lipim,(37,43,166,76),lambda a,b:(-1,.27+.24*cos(a/22)),4100,(1.,8.),(.09,.43),(-17,20))
    # Feather the lower join into the existing flank.
    lm=Image.fromarray((np.asarray(lm)*np.clip((73-y)/8,0,1)).astype('uint8'))
    out.paste(lipim,(0,0),lm)
    return out.resize((round(BW*scale),round(BH*scale)),Image.Resampling.LANCZOS)

