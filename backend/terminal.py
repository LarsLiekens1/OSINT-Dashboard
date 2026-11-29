# Clean terminal output: ASCII banner on startup and one compact line per request.
import os
import sys
import time

# Enable ANSI colours in older Windows consoles and force UTF-8 output
os.system("")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Colours off when NO_COLOR is set (standard convention)
_USE_COLOR = "NO_COLOR" not in os.environ


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _USE_COLOR else text


def green(t): return _c("32", t)
def cyan(t): return _c("36", t)
def yellow(t): return _c("33", t)
def red(t): return _c("31", t)
def dim(t): return _c("2", t)
def bold(t): return _c("1", t)


BANNER = r"""
    ____  _____ _____ _   _   _______
   / __ \/ ____|_   _| \ | | |__  __|
  | |  | | (___   | | |  \| |  | |
  | |  | |\___ \  | | | . ` |  | |
  | |__| |____) |_| |_| |\  |  | |
   \____/|_____/|_____|_| \_|  |_|
"""


def _box(rows: list[tuple[str, str]]) -> str:
    # Draws a frame around label/value pairs; width adapts to the content
    width = max(len(f"{k:<8} {v}") for k, v in rows) + 4
    lines = ["  +" + "-" * width + "+"]
    for k, v in rows:
        text = f"{k:<8} {v}"
        lines.append("  |  " + dim(f"{k:<8}") + " " + cyan(v) + " " * (width - len(text) - 2) + "|")
    lines.append("  +" + "-" * width + "+")
    return "\n".join(lines)


def print_banner(host: str, port: int, tools: list[str]) -> None:
    print(green(BANNER))
    print("   " + bold("D A S H B O A R D") + dim("   ::  backend  ::  FastAPI"))
    print()
    url = f"http://{host}:{port}"
    print(_box([
        ("API", f"{url}/api"),
        ("Docs", f"{url}/docs"),
        ("Tools", f"{len(tools)} loaded"),
    ]))
    print()
    print("  " + dim("tools: ") + dim(", ".join(tools)))
    print("  " + yellow("[!]") + dim(" Only for your own research, with consent, or for educational use."))
    print("  " + dim("Ctrl+C to stop") + "\n")
    print("  " + dim(f"{'TIME':<9} {'METHOD':<7} {'STATUS':<6} {'TOOK':>7}  PATH"))
    print("  " + dim("-" * 60))


def log_request(method: str, path: str, status: int, ms: float) -> None:
    # Status colour: green = ok, yellow = client error, red = server error
    color = green if status < 400 else yellow if status < 500 else red
    stamp = time.strftime("%H:%M:%S")
    print(f"  {dim(stamp)}  {bold(f'{method:<7}')} {color(f'{status:<6}')} {dim(f'{ms:>5.0f}ms')}  {path}", flush=True)
