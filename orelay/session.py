

from .deps import re
from collections import deque
from .deps import Dict, List, Optional, datetime, threading, time
from .constants import DM, PORT_PROTO, PROTOCOL_SIGS

# ══════════════════════════════════════════════════════════════════════════════
#  SESSION MODEL
# ══════════════════════════════════════════════════════════════════════════════

class Session:
    def __init__(self, sid: int, local_addr: tuple, remote_addr: tuple,
                 remote_port: int = 0):
        self.sid           = sid
        self.local_addr    = local_addr
        self.remote_addr   = remote_addr
        self.remote_port   = remote_port
        self.start_time    = time.time()
        self.end_time: Optional[float] = None
        self.bytes_in      = 0
        self.bytes_out     = 0
        self.peak_in_bps   = 0.0
        self.peak_out_bps  = 0.0
        self._recent       = {"in": deque(), "out": deque()}   # (time, bytes)
        self._recent_sum   = {"in": 0, "out": 0}
        self.packets: List[Dict] = []
        self.protocol      = "UNKNOWN"
        self.proto_color   = DM
        self.active        = True
        self.paused        = False
        self._lock         = threading.Lock()
        self._speed_lock   = threading.Lock()
        # per-direction first-packet flag for protocol detection
        self._first_client = True
        self._first_server = True

    # ── speed ────────────────────────────────────────────────────────────────
    def update_speed(self, nbytes: int, direction: str):
        with self._speed_lock:
            self._recent[direction].append((time.monotonic(), nbytes))
            self._recent_sum[direction] += nbytes
        bps = self.speed(direction)
        if direction == "in":
            self.peak_in_bps  = max(self.peak_in_bps, bps)
        else:
            self.peak_out_bps = max(self.peak_out_bps, bps)

    def speed(self, direction: str) -> float:
        """Bytes relayed during the last second."""
        recent = self._recent[direction]
        with self._speed_lock:
            limit = time.monotonic() - 1.0
            while recent and recent[0][0] < limit:
                self._recent_sum[direction] -= recent.popleft()[1]
            return float(self._recent_sum[direction])

    @property
    def cur_in_bps(self) -> float:
        return self.speed("in")

    @property
    def cur_out_bps(self) -> float:
        return self.speed("out")

    # ── protocol detection ───────────────────────────────────────────────────
    def detect_protocol(self, data: bytes, is_client: bool) -> bool:
        """Returns True if protocol was identified."""
        if self.protocol != "UNKNOWN":
            return False
        # Signature-based
        for sig, name, color in PROTOCOL_SIGS:
            if data.startswith(sig):
                if name == "FTP" and (b"SMTP" in data[:200]
                                      or PORT_PROTO.get(self.remote_port, ("",))[0] == "SMTP"):
                    name, color = "SMTP", PORT_PROTO[25][1]   # both greet with 220
                self.protocol    = name
                self.proto_color = color
                return True
        # Port-based fallback
        port_key = self.remote_port
        if port_key in PORT_PROTO:
            self.protocol, self.proto_color = PORT_PROTO[port_key]
            return True
        return False

    # ── metadata ─────────────────────────────────────────────────────────────
    def duration(self) -> float:
        end = self.end_time or time.time()
        return end - self.start_time

    def summary(self) -> Dict:
        return {
            "session_id":    self.sid,
            "local":         f"{self.local_addr[0]}:{self.local_addr[1]}",
            "remote":        f"{self.remote_addr[0]}:{self.remote_addr[1]}",
            "protocol":      self.protocol,
            "start":         datetime.fromtimestamp(self.start_time).isoformat(),
            "end":           datetime.fromtimestamp(self.end_time).isoformat()
                             if self.end_time else None,
            "duration_s":    round(self.duration(), 2),
            "bytes_in":      self.bytes_in,
            "bytes_out":     self.bytes_out,
            "total_bytes":   self.bytes_in + self.bytes_out,
            "peak_in_bps":   round(self.peak_in_bps, 1),
            "peak_out_bps":  round(self.peak_out_bps, 1),
            "packets":       len(self.packets),
            "active":        self.active,
        }

    def detail_lines(self) -> List[str]:
        s = self.summary()
        lines = [
            f"  Session ID     : #{s['session_id']}",
            f"  Local Endpoint : {s['local']}",
            f"  Remote Target  : {s['remote']}",
            f"  Protocol       : {s['protocol']}",
            f"  Status         : {'ACTIVE' if s['active'] else 'CLOSED'}",
            "",
            f"  Start Time     : {s['start']}",
            f"  End Time       : {s['end'] or '(still active)'}",
            f"  Duration       : {s['duration_s']:.2f} s",
            "",
            f"  Bytes IN  (↓)  : {s['bytes_in']:,}  B",
            f"  Bytes OUT (↑)  : {s['bytes_out']:,}  B",
            f"  Total Bytes    : {s['total_bytes']:,}  B",
            f"  Packet Count   : {s['packets']}",
            "",
            f"  Peak Speed ↓   : {_fmt_bps(s['peak_in_bps'])}",
            f"  Peak Speed ↑   : {_fmt_bps(s['peak_out_bps'])}",
        ]
        return lines


# ─── helpers ──────────────────────────────────────────────────────────────────
_UNITS = {"B": 1, "KB": 1024, "MB": 1_048_576, "GB": 1_073_741_824}

def _sort_key(text: str) -> tuple:
    """Order of a table cell: numbers, sizes and speeds, then words."""
    num = re.fullmatch(r"([\d.]+)(?: (B|KB|MB|GB)(?:/s)?)?", text)
    if num:
        try:
            return (0, float(num[1]) * _UNITS.get(num[2], 1), "")
        except ValueError:
            pass
    return (1, 0.0, text)

def _fmt_bps(bps: float) -> str:
    if bps >= 1_048_576:
        return f"{bps/1_048_576:.2f} MB/s"
    if bps >= 1024:
        return f"{bps/1024:.2f} KB/s"
    return f"{bps:.0f} B/s"

def _fmt_bytes(n: int) -> str:
    if n >= 1_073_741_824:
        return f"{n/1_073_741_824:.2f} GB"
    if n >= 1_048_576:
        return f"{n/1_048_576:.2f} MB"
    if n >= 1024:
        return f"{n/1024:.1f} KB"
    return f"{n} B"
