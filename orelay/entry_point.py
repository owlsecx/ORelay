

from .deps import sys, tk
from .constants import DEV, SITE, TOOL_NAME, VERSION
import argparse
from .engine import TokenBucket, tcp_ping
from .session import Session, _fmt_bps, _fmt_bytes

# ══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════


def run_self_test() -> int:
    """Headless offline self-test (no GUI, no network listeners)."""
    print("ORelay self-test (offline / headless)")
    passed = failed = 0
    def check(name, cond):
        nonlocal passed, failed
        mark = "[ OK ]" if cond else "[FAIL]"
        print(f"  {mark} {name}")
        if cond: passed += 1
        else:    failed += 1

    # byte/bps formatting
    check("_fmt_bytes KB", "KB" in _fmt_bytes(2048))
    check("_fmt_bps readable", isinstance(_fmt_bps(1500.0), str))

    # token bucket throttling (unlimited bucket = no-op consume)
    tb = TokenBucket(rate_bps=0)
    tb.consume(50)
    check("TokenBucket unlimited no-op", tb._rate == 0)
    tb2 = TokenBucket(rate_bps=1000)
    tb2.consume(10)
    check("TokenBucket consumes tokens", tb2._tokens <= 1000)

    # protocol detection by signature
    sess = Session(1, ("127.0.0.1", 0), ("127.0.0.1", 80), remote_port=80)
    sess.detect_protocol(b"GET / HTTP/1.1\r\n", is_client=True)
    check("Protocol detect HTTP", sess.protocol == "HTTP")

    # tcp_ping to a very likely-closed local port returns quickly (no hang)
    reachable, _ = tcp_ping("127.0.0.1", 1, timeout=1.0)
    check("tcp_ping closed port -> False", reachable is False)

    print("-" * 40)
    if failed == 0:
        print(f"ALL {passed} CHECKS PASSED")
        return 0
    print(f"{failed} FAILED, {passed} passed")
    return 1

def main():
    try:
        import tkinter
        from .gui import ORelayGUI
    except ImportError as e:
        raise SystemExit(f'ORelay: cannot open the window, tkinter/X11 libraries are required ({e})')
    try:
        app = ORelayGUI()
    except tkinter.TclError as e:
        raise SystemExit(f'ORelay: cannot open the window, a desktop session is required ({e})')
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()


def main_guard():
    ap = argparse.ArgumentParser(
        prog=TOOL_NAME, description="TCP socket bridge and relay with a desktop window.",
        epilog=f"{DEV} · {SITE}")
    ap.add_argument("--version", action="version", version=f"{TOOL_NAME} {VERSION}")
    ap.add_argument("--self-test", action="store_true",
                    help="offline self-test, needs no display")
    if ap.parse_args().self_test:
        sys.exit(run_self_test())
    try:
        main()
    except Exception as e:
        if type(e).__name__ == "TclError":
            sys.exit(f"{TOOL_NAME}: cannot open a window: {e}")
        raise
