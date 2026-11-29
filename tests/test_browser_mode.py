"""On macOS and Linux the editor has no desktop window (that needs Windows): it serves itself and opens the
default browser. BROWSER=true makes Python's webbrowser run the harmless `true` command instead of a real browser."""
import os
import re
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

import pytest

SERVER = Path(__file__).resolve().parents[1] / "toolkit" / "carbin_editor" / "server.py"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows opens the desktop window")
def test_non_windows_start_serves_the_editor_and_opens_the_browser(tmp_path):
    env = dict(os.environ, BROWSER="true", APPDATA=str(tmp_path), HOME=str(tmp_path), FH1_EDITOR_TOKEN="testtoken")
    proc = subprocess.Popen([sys.executable, str(SERVER)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    watchdog = threading.Timer(60, proc.kill)         # never hang a test run
    watchdog.start()
    try:
        first = proc.stdout.readline().strip()
        assert re.fullmatch(r"http://127\.0\.0\.1:\d+/\?token=testtoken", first), first
        base = first.split("?")[0]
        page = urllib.request.urlopen(urllib.request.Request(base, headers={"Cookie": "fh1ed=testtoken"}), timeout=10)
        assert page.status == 200 and b"ForzaPartTool" in page.read()
        with pytest.raises(urllib.error.HTTPError) as refused:        # no secret, no access
            urllib.request.urlopen(base + "api/summary", timeout=10)
        assert refused.value.code == 401
    finally:
        watchdog.cancel()
        proc.terminate()
        proc.wait(timeout=10)
