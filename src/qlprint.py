"""Standalone print layouts. No imports from the terminal or camera services."""
from datetime import datetime, timezone, timedelta
from functools import lru_cache
from pathlib import Path
from random import choice
from PIL import Image, ImageDraw, ImageOps, ImageFont, ImageEnhance


ROOT = Path(__file__).resolve().parent
W,H = 1200,1600
PAPER,INK,PINE = "#F7F3EC","#2B2622","#3E5C4B"
NAME = "青来民宿 · 百子湾"
COPY = (
    "在百子湾，住进一部电影里。",
    "投影亮起的晚上，城市在窗外。",
    "今晚的片单，由你决定。",
    "LOFT 的楼梯，通向慢一点的生活。",
    "国贸的灯火，百子湾的夜。",
    "把周末，浪费在好看的地方。",
)

def today():
    return datetime.now(timezone(timedelta(hours=8))).date()

@lru_cache(maxsize=24)
def face(size,serif=False):
    return ImageFont.truetype(str(ROOT/"fonts"/("QinglaiSerif.otf" if serif else "QinglaiSans.otf")),size)

def film(original,size):
    # All colour operations are global. No retouching, subject detection or local blur.
    photo=ImageOps.fit(ImageOps.exif_transpose(original).convert("RGB"),size,
                       method=Image.Resampling.LANCZOS,centering=(.5,.5))
    photo=ImageEnhance.Color(photo).enhance(.91)
    return photo.point([min(255,max(0,round(i*m+b))) for m,b in
                        [(1.016,2),(1.002,1),(.974,0)] for i in range(256)])

def lettering(text,size,serif=False,tracking=0):
    f=face(size,serif)
    width=sum(f.getlength(c) for c in text)+tracking*len(text)
    a=Image.new("L",(int(width)+size*2,size*3))
    d=ImageDraw.Draw(a)
    x=size
    for c in text:
        d.text((round(x),size),c,font=f,fill=255)
        x+=f.getlength(c)+tracking
    return a.crop(a.getbbox())

def stamp(date,solid=False):
    n=600
    patch=Image.new("RGBA",(n,n))
    draw=ImageDraw.Draw(patch)
    draw.ellipse((4,4,n-5,n-5),fill=PAPER if solid else None,outline=PINE,width=6)
    draw.ellipse((24,24,n-25,n-25),outline=PINE,width=3)
    for text,size,serif,y,gap in [("百子湾",106,True,225,16),(date,61,False,384,3)]:
        mask=lettering(text,size,serif,gap)
        x=(n-mask.width)//2
        if x<70: raise ValueError("Stamp overflow")
        patch.paste(PINE,(x,y-mask.height//2,x+mask.width,y-mask.height//2+mask.height),mask)
    draw.line((93,310,507,310),PINE,4)
    for x in [93,507]:
        draw.ellipse((x-7,303,x+7,317),fill=PINE)
    return patch

def render(original,layout,*,caption=None,day=None):
    if layout not in ("A","B","C"): raise ValueError("Choose A, B or C")
    caption=caption or choice(COPY)
    if caption not in COPY: raise ValueError("Unknown caption")
    date=(day or today()).strftime("%Y.%m.%d")
    meta="QINGLAI HOMESTAY · BAIZIWAN · "+date
    boxes=[]
    def check(x,y,w,h):
        if x<0 or y<0 or x+w>W or y+h>H: raise ValueError("Page overflow")
        for a,b,c,d in boxes:
            if x<c and y<d and x+w>a and y+h>b: raise ValueError("Text overlap")
        boxes.append((x,y,x+w,y+h))
    def label(x,center,text,size,serif=False,gap=0,color=INK):
        mask=lettering(text,size,serif,gap)
        y=center-mask.height//2
        check(x,y,*mask.size)
        im.paste(color,(x,y,x+mask.width,y+mask.height),mask)
    def mark(x,y,diam,solid=False):
        check(x,y,diam,diam)
        s=stamp(date,solid).resize((diam,diam),Image.Resampling.LANCZOS)
        im.paste(s,(x,y),s)
    if layout=="A":
        im=Image.new("RGB",(W,H),PAPER)
        im.paste(film(original,(1080,1280)),(60,60))
        label(61,1422,NAME,61,True,2)
        label(63,1495,caption,32,False,1)
        label(63,1553,meta,20,False,4,PINE)
        mark(977,1388,163)
    elif layout=="B":
        im=film(original,(W,H))
        y=1152
        im.paste(PAPER,(0,y,W,H),Image.new("L",(W,H-y),226))
        label(75,1270,NAME,78,True,3)
        label(78,1392,caption,37,False,1)
        label(78,1512,meta,22,False,4,PINE)
        mark(933,1338,191)
    else:
        im=film(original,(W,H))
        # Vertical book-title slip keeps the type legible over both bright and dark photos.
        d=ImageDraw.Draw(im)
        d.rectangle((68,0,184,755),fill=PAPER)
        cy=83
        for ch in NAME.replace(" ",""):
            label(126-lettering(ch,69,True).width//2,cy,ch,69,True,color=PINE if ch=="·" else INK)
            cy+=86
        # Two separate cut-paper lines leave the lower part of the image full bleed.
        for text,cy,size,gap,color in [(caption,1380,40,1,INK),(meta,1472,21,4,PINE)]:
            mask=lettering(text,size,False,gap)
            pad=22 if color==INK else 17
            d.rectangle((66,cy-mask.height//2-pad,108+mask.width,cy+mask.height//2+pad),fill=PAPER)
            label(87,cy,text,size,False,gap,color)
        mark(956,1343,176,True)
    im.info.update(ql_caption=caption,ql_date=date)
    return im
