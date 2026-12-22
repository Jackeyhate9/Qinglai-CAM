"""Consent is collected by the local screen. No web endpoint can take a photo."""
import qlprint
from pathlib import Path
from PIL import Image

from voice import exclusive
import time
import secrets

def capture():
    from maix import camera, image
    with exclusive():
        cam=camera.Camera(640,480)
        try:
            time.sleep(0.5)
            for _ in range(3):
                frame=cam.read()
            rgb=image.image2cv(frame,ensure_bgr=True,copy=True)[:,:,::-1].copy()
        finally:
            cam.close()
    return Image.fromarray(rgb)

def postcard(photo):
    return qlprint.render(photo, "A")

def save_approved(card, enabled, approved):
    if not (enabled is True and approved is True):
        raise PermissionError("Saving is off")
    folder=Path("/root/qinglai-postcards")
    folder.mkdir(mode=0o700,exist_ok=True)
    if folder.is_symlink() or folder.stat().st_mode & 0o077:
        raise PermissionError("Unsafe destination")
    path=folder/(secrets.token_hex(12)+".png")
    with path.open("xb") as f:
        card.save(f,"PNG")
    return path
