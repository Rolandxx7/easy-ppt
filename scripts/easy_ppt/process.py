"""Run skill-owned tools in the background without a console input prompt."""
import subprocess
import sys


def run_tool(command, **options):
    if sys.platform == "win32":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW
    return subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, **options)
