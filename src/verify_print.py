from datetime import date
from io import BytesIO
from unittest.mock import patch
from time import monotonic
from PIL import Image
import photo,ui,qlprint

def main():
    frame=Image.new("RGB",(640,480),"#a89878")
    start=monotonic()
    for caption in qlprint.COPY:
        with patch.object(qlprint,"choice",return_value=caption):
            card=photo.postcard(frame)
        assert card.info["ql_caption"]==caption
        assert card.info["ql_date"]==qlprint.today().strftime("%Y.%m.%d")
        assert card.size==(1200,1600) and card.getpixel((0,0))==(247,243,236)
        assert card.getpixel((60,60))!=card.getpixel((59,60))
        assert card.getpixel((1139,1339))!=card.getpixel((1140,1339))
        assert ui.preview(card,False).size==(640,480)
    with BytesIO() as buf:
        card.save(buf,"PNG")
        buf.seek(0)
        with Image.open(buf) as check:
            check.load()
            assert check.format=="PNG" and check.size==(1200,1600)
    print("PASS A x6, PNG, border, date, preview. Seconds",round(monotonic()-start,2))

if __name__=="__main__":
    main()
