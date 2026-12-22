"""Assemble the original board layout without changing application sources."""
from io import BytesIO
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
SOURCES = """
app.yaml settings.json main.py configure.py daily.py desk.py photo.py qlprint.py
watch.py relay.py service.py ui.py voice.py check.py check_isolation.py check_watch.py check_ui.py verify.py verify_print.py
""".split()
ASSETS = """
welcome.wav beijing.png icon.png placeholder.png fonts/QinglaiSans.otf fonts/QinglaiSerif.otf
fonts/Sans-OFL.txt fonts/Serif-OFL.txt
""".split()


def payload():
    for folder, files in (("src", SOURCES), ("assets", ASSETS), ("knowledge", ["prompt.txt"])):
        for name in files:
            src = ROOT / folder / name
            if src.is_symlink() or not src.resolve().is_relative_to(ROOT):
                raise ValueError(name)
            yield name, src.read_bytes()
    src = ROOT / "knowledge/kb.jsonc"
    if src.is_symlink():
        raise ValueError("Symlinked KB")
    header, _, data = src.read_bytes().partition(b"\n")
    if not header.startswith(b"//"):
        raise ValueError("Keep the first-line demo notice")
    kb = json.loads(data.decode("utf-8"))
    if not isinstance(kb, dict) or not kb.get("human") or not all(
        isinstance(v, str) and 0 < len(v.strip()) <= 900 for v in kb.values()
    ):
        raise ValueError("Invalid knowledge base")
    yield "kb.json", data


def build(out):
    items = list(payload())
    out.parent.mkdir(exist_ok=True, parents=True)
    with tarfile.open(out, "w:gz") as archive:
        for name, data in items:
            item = tarfile.TarInfo("concierge/" + name)
            item.mode = 0o600
            item.size = len(data)
            archive.addfile(item, BytesIO(data))
    print(len(items), "files ->", out)


if __name__ == "__main__":
    build(ROOT / "dist/qinglai.tar.gz")
