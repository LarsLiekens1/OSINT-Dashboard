# Nette terminal-output: ASCII-banner bij het opstarten en één compacte regel per request.
import os
import sys
import time

# Zet ANSI-kleuren aan in oudere Windows-consoles en forceer UTF-8 output
os.system("")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Kleuren uit als NO_COLOR gezet is (standaardconventie)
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
    ____  _____ _____ _   _ _______
   / __ \/ ____|_   _| \ | |__   __|
  | |  | | (___   | | |  \| |  | |
  | |  | |\___ \  | | | . ` |  | |
  | |__| |____) |_| |_| |\  |  | |
   \____/|_____/|_____|_| \_|  |_|
"""


def _box(rows: list[tuple[str, str]]) -> str:
    # Tekent een kader rond label/waarde-paren, breedte past zich aan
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
        ("Tools", f"{len(tools)} geladen"),
    ]))
    print()
    print("  " + dim("tools: ") + dim(", ".join(tools)))
    print("  " + yellow("[!]") + dim(" Alleen voor eigen onderzoek, met toestemming of educatief gebruik."))
    print("  " + dim("Ctrl+C om te stoppen") + "\n")
    print("  " + dim(f"{'TIJD':<9} {'METHODE':<7} {'STATUS':<6} {'DUUR':>7}  PAD"))
    print("  " + dim("-" * 60))


def log_request(method: str, path: str, status: int, ms: float) -> None:
    # Kleur van de statuscode: groen = ok, geel = clientfout, rood = serverfout
    color = green if status < 400 else yellow if status < 500 else red
    stamp = time.strftime("%H:%M:%S")
    print(f"  {dim(stamp)}  {bold(f'{method:<7}')} {color(f'{status:<6}')} {dim(f'{ms:>5.0f}ms')}  {path}", flush=True)
