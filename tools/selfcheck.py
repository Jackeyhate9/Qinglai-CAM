"""Check the deployable layout in a disposable directory, without a CAM or MAP."""
from pathlib import Path
import subprocess
import sys
import tempfile
from pack import payload


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    with tempfile.TemporaryDirectory(prefix="qinglai-test-") as tmp:
        app = Path(tmp)/"concierge"
        for name, data in payload():
            dest = app/name
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(data)
        args = [sys.executable, "-B", "-X", "utf8"]
        for script in ["verify.py", "check_watch.py", "check_ui.py", "verify_print.py"]:
            subprocess.run(args+[script],cwd=app,check=True)
        fixture = Path(__file__).with_name("_fixture.py").resolve()
        subprocess.run(args+["-c",
            "import sys,runpy;sys.path.insert(0,sys.argv[1]);runpy.run_path(sys.argv[2])",
            str(app), str(fixture)],cwd=tmp,check=True)


if __name__=="__main__":
    main()
