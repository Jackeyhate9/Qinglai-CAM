#!/usr/bin/env python3
"""Forward the single camera stream to the auto session's stdin feeder pipe."""
import os
import socket
import sys

def guard():
    import subprocess
    owner = int(sys.argv[2])
    os.kill(owner,0)
    with subprocess.Popen(sys.argv[3:]) as child:
        try:
            while child.poll() is None:
                os.kill(owner,0)
                try:
                    child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
        except (ProcessLookupError, KeyboardInterrupt):
            child.send_signal(2)
            try:
                child.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                child.kill()
        return child.wait()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--guard"]:
        sys.exit(guard())
    with socket.socket(socket.AF_UNIX) as sock:
        sock.connect("\0"+os.environ["QL_RELAY"])
        sock.settimeout(6)
        while True:
            chunk = sock.recv(131072)
            if not chunk:
                break
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
