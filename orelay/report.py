from .deps import Dict, List, datetime
from .constants import DEV, SITE, TOOL_NAME, VERSION
from .htmlkit import html_bars, html_page, html_search, html_table, html_tiles
from .session import _fmt_bps, _fmt_bytes

# ══════════════════════════════════════════════════════════════════════════════
#  HTML REPORT
# ══════════════════════════════════════════════════════════════════════════════

def sessions_page(sessions: List[Dict]) -> str:
    """HTML report of all sessions of the bridge."""
    total_in  = sum(s["bytes_in"]  for s in sessions)
    total_out = sum(s["bytes_out"] for s in sessions)
    protocols: Dict[str, int] = {}
    for s in sessions:
        protocols[s["protocol"]] = protocols.get(s["protocol"], 0) + 1
    body = html_tiles([("Sessions", len(sessions), f"{sum(s['active'] for s in sessions)} active"),
                       ("Received", _fmt_bytes(total_in), "remote to client"),
                       ("Sent", _fmt_bytes(total_out), "client to remote")])
    body += html_bars("Protocols", sorted(protocols.items(), key=lambda x: -x[1]))
    body += "<h2>Sessions</h2>\n" + html_search("Filter sessions") + html_table(
        ("ID", "Client", "Remote", "Protocol", "Start", "Seconds", "Received", "Sent",
         "Packets", "Peak in", "Peak out", "Status"),
        [(s["session_id"], s["local"], s["remote"], s["protocol"], s["start"][:19].replace("T", " "),
          s["duration_s"], _fmt_bytes(s["bytes_in"]), _fmt_bytes(s["bytes_out"]), s["packets"],
          _fmt_bps(s["peak_in_bps"]), _fmt_bps(s["peak_out_bps"]),
          "active" if s["active"] else "closed") for s in sessions], find=True)
    return html_page(TOOL_NAME, VERSION, f"{DEV} · {SITE}", "Relay Report",
                     [("Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))], body)
