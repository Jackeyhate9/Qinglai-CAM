import ui,verify,photo
from PIL import Image
from unittest.mock import patch
from daily import Daily
from desk import Desk
def run():
    desk=Desk(Daily(),3,False)
    with patch('desk.chime') as chime,patch.object(desk.voice,'start') as start:
        for xy in [(495,280),(410,300),(124,201),(220,340),(320,398)]:
            desk.tap(*xy)
        start.assert_not_called()
        assert desk.view=='home'
        desk.tap(90,440)
        chime.assert_called_once()
        desk.tap(212,288)
        start.assert_called_once()
    with patch.object(desk.voice,'active',return_value=True),patch.object(desk.voice,'request_stop') as stop:
        for xy in [(80,439),(320,440),(580,460)]:
            desk.tap(*xy)
            assert desk.view=='home'
        desk.tap(38,260)
        stop.assert_called_once()
    desk.tap(355,346)
    assert desk.view=="faq"
    for key,(x,y,_,_) in ui.TOPIC_BOXES.items():
        desk.tap(x+3,y+3)
        assert desk.topic==key and desk.answer and desk.draw().size==(640,480)
        if key=="hours":
            assert "12:00" in desk.answer
    desk.tap(40,35)
    assert desk.view=="home"
    for frame in [desk.draw(),ui.report(*verify.test_stats()),ui.report(*Daily().report()),ui.message('准备拍照  3'),ui.consent(False),ui.consent(True),ui.preview(photo.postcard(Image.new('RGB',(640,480))),False)]:
        assert frame.size==(640,480)
    print("PASS guest controls, QR area, voice safety and page sizes")
if __name__=='__main__':
    run()
