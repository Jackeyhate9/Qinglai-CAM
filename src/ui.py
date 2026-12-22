"""640 x 480 MaixCAM2 guest display. Touch targets are shared with desk.py."""
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
GREEN, PAPER, INK, GOLD = "#164942", "#fff9ec", "#173c38", "#9b4327"
MUTED, HAIR = "#556259", "#dcccaf"
FONT = "/maixapp/share/font/SourceHanSansCN-Regular.otf"
if not Path(FONT).is_file():
    FONT = "C:/Windows/Fonts/msyh.ttc"

BACK = (0, 0, 124, 70)
WATCH = (450, 9, 622, 67)
TALK = (24, 250, 404, 326)
SOUND, PHOTO, REPORT = [(i*213,400,i*213+212,479) for i in range(3)]
SWITCH = (484, 4, 636, 72)
CANCEL, AGREE = (34, 371, 208, 451), (230, 371, 606, 451)
DONE, SAVE = (17,399,238,464), (268,399,620,464)

def hit(box,x,y):
    return box[0]<=x<=box[2] and box[1]<=y<=box[3]

@lru_cache(maxsize=16)
def font(size):
    return ImageFont.truetype(FONT,size)

def label(im,x,y,text,size=22,color=INK,anchor="mm"):
    ImageDraw.Draw(im).text((x,y),text,font=font(size),fill=color,anchor=anchor)

@lru_cache(maxsize=1)
def scene():
    with Image.open(ROOT/"beijing.png") as art:
        return art.convert("RGB")

@lru_cache(maxsize=20)
def symbol(kind,color):
    im=Image.new("RGBA",(144,144))
    d=ImageDraw.Draw(im)
    def path(*points):
        d.line([(x*4,y*4) for x,y in points],fill=color,width=9,joint="curve")
    def ring(x,y,r):
        d.ellipse(((x-r)*4,(y-r)*4,(x+r)*4,(y+r)*4),outline=color,width=9)
    if kind=="sound":
        path((3,13),(10,13),(17,7),(17,29),(10,23),(3,23),(3,13))
        for r in (9,15):
            d.arc(((18-r)*4,(18-r)*4,(18+r)*4,(18+r)*4),-48,48,color,9)
    elif kind=="photo":
        d.rounded_rectangle((9,37,135,121),13,outline=color,width=9)
        path((11,10),(14,5),(22,5),(25,10))
        ring(18,20,6.7)
    elif kind=="report":
        d.rounded_rectangle((16,14,128,130),14,outline=color,width=9)
        for x,h in ((11,8),(18,17),(25,12)):
            path((x,26),(x,26-h))
    elif kind=="mic":
        d.rounded_rectangle((50,9,94,85),22,outline=color,width=9)
        d.arc((27,18,117,108),0,180,color,9)
        path((18,26),(18,33))
        path((11,33),(25,33))
    elif kind=="stop":
        d.rounded_rectangle((30,30,114,114),13,fill=color)
    elif kind=="back":
        path((23,7),(12,18),(23,29))
    return im.resize((36,36),Image.Resampling.LANCZOS)

def icon(im,x,y,kind,color=INK):
    art=symbol(kind,color)
    im.paste(art,(x-18,y-18),art)

def button(im,box,text,color=GREEN,size=23,outline=False):
    a,b,c,d=box
    ImageDraw.Draw(im).rounded_rectangle(box,16,fill=PAPER if outline else color,
                                        outline=color,width=2)
    label(im,(a+c)//2,(b+d)//2,text,size,color if outline else PAPER)

def back(im):
    icon(im,32,32,"back")
    label(im,76,32,"返回",21)

def page(title):
    im=Image.new("RGB",(640,480),PAPER)
    back(im)
    label(im,320,34,title,26)
    ImageDraw.Draw(im).line((22,71,618,71),fill=HAIR)
    return im

def contact(im):
    real=False
    for name in ("wechat.png","placeholder.png"):
        try:
            with Image.open(ROOT/name) as qr:
                if max(qr.size)>4096:
                    continue
                code=ImageOps.pad(qr.convert("RGB"),(160,160),method=Image.Resampling.NEAREST,color="white")
                real=name=="wechat.png"
            break
        except (OSError,Image.DecompressionBombError):
            continue
    else:
        label(im,520,269,"请联系前台",21,GOLD)
        return
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((433,188,607,362),12,fill="white",outline=HAIR)
    im.paste(code,(440,195))
    label(im,520,380,"扫码加管家微信" if real else "演示码 · 请洽前台",18,GOLD)

def home(status,active,count,phase=3,watch=False):
    im=Image.new("RGB",(640,480),PAPER)
    im.paste(scene())
    back(im)
    d=ImageDraw.Draw(im)
    if not active:
        button(im,WATCH,"迎宾中" if watch else "迎宾挂机",GREEN,22,watch)
    active = active or watch
    label(im,25,214,"您好，欢迎入住" if not active else "青来管家",27,INK,"lm")
    state={"待机":"待机","有语音":"回复中","查资料":"查询中"}.get(status,status)
    state_color=GOLD if status in ("启动失败","试音失败","连接中断","服务异常","请查网络","请求受限") else GREEN
    label(im,401,215,state,19,state_color,"rm")
    color=GOLD if active else GREEN
    d.rounded_rectangle(TALK,18,fill=color)
    icon(im,139,288,"stop" if active else "mic",PAPER)
    label(im,237,287,"停止挂机" if watch else "停止对话" if active else "开始对话",29,PAPER)
    if active:
        detail=f"本次已查询 {count} 次" if count else "可以问我：几点退房？"
        label(im,24,347,"有人时连接 MAP · 请等已连接再提问" if watch else detail,20,INK,"lm")
    else:
        label(im,24,347,f"已查询 {count} 次" if count else "入住 · 投屏 · 美食",19,INK,"lm")
        label(im,401,347,"常见问题  ›",21,GOLD,"rm")
    label(im,24,378,"本地人体检测 · 对话实时传音视频，不留存" if watch else "对话限 2 分钟，音视频实时发送至 MAP",17,MUTED,"lm")
    contact(im)
    d.rectangle((0,400,639,479),fill="#f1e8d6")
    if watch:
        label(im,320,439,"请先停止挂机，再使用试音、拍照和日报",20,MUTED)
        return im
    d.line((0,400,639,400),fill=HAIR)
    for i,(kind,name,level) in enumerate([("sound","试音",1),("photo","拍明信片",3),("report","咨询日报",2)]):
        if phase<level:
            continue
        center=106+i*213
        if i:
            d.line((213*i,420,213*i,460),fill="#c5b699",width=2)
        x=center-(53 if i else 31)
        tone=MUTED if active else GREEN
        icon(im,x,440,kind,tone)
        label(im,center+25,440,name,22,tone)
    return im

def report(day,data,previous=False):
    from daily import TOPICS
    im=page("咨询日报")
    label(im,557,34,"看今天  ›" if previous else "上一期  ›",21,GOLD)
    d=ImageDraw.Draw(im)

    label(im,23,102,day,22,INK,"lm")
    label(im,613,102,f"共 {data['total']} 次咨询",23,GOLD,"rm")
    for i,(topic,num) in enumerate(data["top"]):
        x,y=24+310*(i//5),150+35*(i%5)
        label(im,x,y,f"{i+1:02}",17,GOLD,"lm")
        label(im,x+37,y,TOPICS[topic],21,INK,"lm")
        length=85*num/max(1,data["top"][0][1])
        d.rounded_rectangle((x+140,y-4,x+140+length,y+4),3,fill="#86a396")
        label(im,x+275,y,str(num),20,INK,"rm")
    if not data["total"]:
        label(im,320,199,"今天还很安静" if not previous else "暂无上一期记录",27)
        label(im,320,248,"管家查询入住信息后，这里会显示统计。",18,MUTED)
    d.line((24,319,615,319),fill=HAIR)
    peak="、".join(f"{h:02}时" for h in data["peak"][:3])
    label(im,24,346,"咨询高峰  "+(peak or "暂无"),20,INK,"lm")
    label(im,613,346,"北京时间",18,MUTED,"rm")
    for i,n in enumerate(data["hours"]):
        x=25+i*25
        d.rounded_rectangle((x,428-int(58*n/max(1,max(data["hours"]))),x+14,430),2,
                            fill=GOLD if i in data["peak"] else GREEN if n else HAIR)
        if i%3==0:
            label(im,x+8,452,str(i),17)
    return im

def consent(enabled):
    im=page("拍明信片")
    art=scene().crop((300,0,640,178)).resize((300,157),Image.Resampling.LANCZOS)
    mask=Image.new("L",art.size,255)
    fade=ImageDraw.Draw(mask)
    for x in range(60):
        fade.line((x,0,x,156),fill=int(255*x/60))
    im.paste(art,(340,80),mask)
    label(im,28,125,"把北京的这一刻",32,INK,"lm")
    label(im,28,181,"寄给自己",35,GOLD,"lm")
    label(im,31,266,"请先确认所有入镜的人都同意拍照。",23,INK,"lm")
    label(im,31,305,"请站在画面中央，3 秒后拍摄竖版照片。",21,MUTED,"lm")
    label(im,31,337,"保存前会再次征得你的同意。" if enabled else "照片不上传，不保存。",20,GOLD,"lm")
    button(im,CANCEL,"取消",outline=True)
    button(im,AGREE,"我同意，开始倒计时")
    return im

def preview(card,enabled):
    from qlprint import PINE,INK as TEXT,PAPER as STOCK,face
    im=Image.new("RGB",(640,480),STOCK)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,317,381),fill=PINE)
    im.paste(card.resize((267,356),Image.Resampling.LANCZOS),(25,13))
    d.text((343,55),"青来民宿 · 百子湾",font=face(30,True),fill=TEXT,anchor="lm")
    d.line((344,105,611,105),fill=PINE)
    caption=card.info.get("ql_caption","")
    lines=caption.replace("，","，|").split("|")
    for i,line in enumerate(lines):
        size=24
        while size>15 and face(size).getlength(line)>278:
            size-=1
        d.text((343,170+i*44),line,font=face(size),fill=TEXT,anchor="lm")
    d.text((343,319),card.info.get("ql_date",""),font=face(22),fill=PINE,anchor="lm")
    button(im,DONE,"结束预览",PINE)
    if enabled:
        button(im,SAVE,"同意保存到本机",PINE)
    else:
        label(im,435,432,"仅预览  ·  15 秒后关闭",21,TEXT)
    return im

def message(text):
    im=page("青来民宿")
    im.paste(scene(),(0,302))
    if text.startswith("准备拍照"):
        label(im,320,128,"准备拍照",24)
        label(im,320,212,text[-1],86,GOLD)
        label(im,320,278,"点返回取消拍摄",20)
    else:
        label(im,320,181,text,28)
        label(im,320,240,"稍后自动返回",19,MUTED)
    return im


FAQ=(245,328,411,368)
TOPIC_BOXES={
    key:(17+153*(i%4),86+64*(i//4),162+153*(i%4),142+64*(i//4))
    for i,key in enumerate(("hours","arrival","wifi","rooms","projector","parking",
                            "facilities","extras","location","nearby","food","human"))
}

def questions(topic,answer):
    from daily import TOPICS
    im=page("常见问题")
    label(im,608,34,"本地查询",18,MUTED,"rm")
    for key,box in TOPIC_BOXES.items():
        button(im,box,TOPICS[key],size=21,outline=key!=topic)
    if not topic:
        label(im,320,343,"点选主题，查看民宿指南",26)
        label(im,320,395,"无需联网，不开启摄像头或麦克风",19,MUTED)
        return im
    lines=[]
    line=""
    for char in answer:
        if char=="\n" or font(22).getlength(line+char)>580:
            lines.append(line)
            line=""
        if char!="\n":
            line+=char
    lines.append(line)
    if len(lines)>5:
        lines[4]=lines[4][:16]+"… 请洽前台"
    for i,line in enumerate(lines[:5]):
        label(im,26,302+i*35,line,22,INK,"lm")
    return im
