

from .deps import Callable, Path, datetime, filedialog, messagebox, scrolledtext, tk, ttk
from .constants import BG, BORDER, BORDER2, CODENAME, CY, DEV, DM, FONT_BOLD, FONT_LABEL, FONT_LARGE, FONT_MONO, FONT_MONO_S, FONT_SMALL, GR, MG, OR, PURPLE, RD, SB, SB2, SITE, TOOL_NAME, VERSION, WH, YEAR, YL
from .session import Session

# ══════════════════════════════════════════════════════════════════════════════
#  SESSION DETAIL DIALOG
# ══════════════════════════════════════════════════════════════════════════════

class SessionDetailDialog(tk.Toplevel):
    def __init__(self, parent, sess: Session):
        super().__init__(parent)
        self.title(f"ORelay — Session #{sess.sid} Detail")
        self.geometry("620x480")
        self.resizable(True, True)
        self.configure(bg=BG)
        self.transient(parent)

        # Header
        hdr = tk.Frame(self, bg=SB, height=48)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text=f"◈  Session #{sess.sid}  —  {sess.protocol}",
                 font=FONT_LARGE, fg=CY, bg=SB).pack(side="left", padx=16, pady=10)
        status_col = GR if sess.active else DM
        tk.Label(hdr, text="● ACTIVE" if sess.active else "● CLOSED",
                 font=FONT_BOLD, fg=status_col, bg=SB).pack(side="right", padx=16)
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # Detail text
        txt = scrolledtext.ScrolledText(
            self, font=FONT_MONO_S, bg=BG, fg=WH,
            relief="flat", padx=16, pady=10, state="normal")
        txt.pack(fill="both", expand=True)

        txt.tag_config("key",   foreground=YL,  font=FONT_BOLD)
        txt.tag_config("val",   foreground=WH)
        txt.tag_config("sep",   foreground=BORDER)
        txt.tag_config("head",  foreground=CY,  font=FONT_LARGE)
        txt.tag_config("proto", foreground=sess.proto_color, font=FONT_BOLD)

        txt.insert("end", f"\n  ◉  ORelay {VERSION}  —  Session Detail\n\n", "head")
        txt.insert("end", "  " + "─"*54 + "\n", "sep")
        for line in sess.detail_lines():
            if ":" in line:
                k, _, v = line.partition(":")
                txt.insert("end", k + " :", "key")
                if "Protocol" in k:
                    txt.insert("end", v + "\n", "proto")
                else:
                    txt.insert("end", v + "\n", "val")
            else:
                txt.insert("end", line + "\n", "val")
        txt.insert("end", "  " + "─"*54 + "\n\n", "sep")

        # packet preview
        txt.insert("end", f"  Recent Packets ({min(10,len(sess.packets))} of {len(sess.packets)})\n", "head")
        txt.insert("end", "  " + "─"*54 + "\n", "sep")
        for pkt in sess.packets[-10:]:
            ts  = datetime.fromtimestamp(pkt["ts"]).strftime("%H:%M:%S.%f")[:-3]
            txt.insert("end",
                f"  [{ts}]  {pkt['direction']:12s}  {pkt['length']:>7,} B"
                + ("  [filtered]" if pkt.get("filtered") else "") + "\n",
                "val")

        txt.config(state="disabled")

        # footer
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        bar = tk.Frame(self, bg=SB, height=40)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        def _copy():
            self.clipboard_clear()
            content = "\n".join(sess.detail_lines())
            self.clipboard_append(content)
        tk.Button(bar, text="📋  Copy",
                  font=FONT_BOLD, fg=CY, bg=BG,
                  activeforeground=WH, activebackground=CY,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=CY,
                  command=_copy).pack(side="left", padx=12, pady=7, ipadx=8)
        tk.Button(bar, text="✕  Close",
                  font=FONT_BOLD, fg=DM, bg=BG,
                  activeforeground=WH, activebackground=RD,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BORDER,
                  command=self.destroy).pack(side="right", padx=12, pady=7, ipadx=8)


# ══════════════════════════════════════════════════════════════════════════════
#  HELP WINDOW  (tabbed, styled)
# ══════════════════════════════════════════════════════════════════════════════

class HelpWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title(f"ORelay {VERSION} — Help & Reference")
        self.geometry("860x700")
        self.minsize(740, 560)
        self.resizable(True, True)
        self.configure(bg=BG)
        self.transient(parent)

        # ── Header ───────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=SB, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr, text="🦉", font=("Consolas",22), fg=CY, bg=SB
                 ).pack(side="left", padx=16, pady=6)
        tk.Label(hdr, text=f"ORelay {VERSION}  —  Help & Reference",
                 font=("Consolas",14,"bold"), fg=CY, bg=SB
                 ).pack(side="left", pady=6)
        tk.Label(hdr, text=f"{DEV}  ·  {SITE}",
                 font=FONT_SMALL, fg=DM, bg=SB
                 ).pack(side="right", padx=16)
        tk.Frame(self, bg=CY, height=1).pack(fill="x")

        # ── Notebook ─────────────────────────────────────────────────────────
        style = ttk.Style()
        style.configure("Help.TNotebook",
                         background=SB, borderwidth=0)
        style.configure("Help.TNotebook.Tab",
                         background=SB2, foreground=DM,
                         font=FONT_BOLD, padding=[14,6], borderwidth=0)
        style.map("Help.TNotebook.Tab",
                  background=[("selected", BG)],
                  foreground=[("selected", CY)])

        nb = ttk.Notebook(self, style="Help.TNotebook")
        nb.pack(fill="both", expand=True)

        tabs = [
            ("  OVERVIEW  ",   self._tab_overview),
            ("  QUICK START ", self._tab_quickstart),
            ("  OPTIONS  ",    self._tab_options),
            ("  EXPORT  ",     self._tab_export),
            ("  SHORTCUTS  ",  self._tab_shortcuts),
            ("  NOTES  ",      self._tab_notes),
        ]
        for label, builder in tabs:
            frame = tk.Frame(nb, bg=BG)
            nb.add(frame, text=label)
            builder(frame)

        # ── Footer ───────────────────────────────────────────────────────────
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        bar = tk.Frame(self, bg=SB, height=40)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text=f"{TOOL_NAME} {VERSION}  ·  Codename: {CODENAME}",
                 font=FONT_SMALL, fg=BORDER, bg=SB).pack(side="left", padx=12)
        tk.Button(bar, text="✕  Close",
                  font=FONT_BOLD, fg=RD, bg=BG,
                  activeforeground=WH, activebackground=RD,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BORDER,
                  command=self.destroy
                  ).pack(side="right", padx=12, pady=7, ipadx=10)

    # ── helper ───────────────────────────────────────────────────────────────
    def _make_txt(self, parent) -> scrolledtext.ScrolledText:
        txt = scrolledtext.ScrolledText(
            parent, font=FONT_MONO_S, bg=BG, fg=WH,
            relief="flat", padx=20, pady=12, state="normal",
            wrap="word")
        txt.pack(fill="both", expand=True)
        txt.tag_config("title",   foreground=CY,  font=("Consolas",11,"bold"))
        txt.tag_config("section", foreground=YL,  font=("Consolas",10,"bold"))
        txt.tag_config("key",     foreground=MG,  font=FONT_BOLD)
        txt.tag_config("val",     foreground=WH)
        txt.tag_config("dim",     foreground=DM)
        txt.tag_config("ok",      foreground=GR)
        txt.tag_config("err",     foreground=RD)
        txt.tag_config("warn",    foreground=YL)
        txt.tag_config("border",  foreground=BORDER)
        txt.tag_config("code",    foreground=CY,  font=("Consolas",9),
                       background=SB2)
        txt.tag_config("bullet",  foreground=PURPLE)
        txt.tag_config("star",    foreground=YL)
        return txt

    def _fin(self, txt):
        txt.config(state="disabled")

    # ── OVERVIEW ─────────────────────────────────────────────────────────────
    def _tab_overview(self, f):
        txt = self._make_txt(f)
        W = [
        ("\n  ╔══════════════════════════════════════════════════════════════╗\n","border"),
        (f"  ║   ORelay {VERSION}  —  TCP Socket Bridge & Relay Suite         ║\n","title"),
        (f"  ║   {DEV}  ·  {SITE}  ·  {YEAR}              ║\n","dim"),
        (f"  ║   Codename: {CODENAME}                                      ║\n","dim"),
        ("  ╚══════════════════════════════════════════════════════════════╝\n\n","border"),
        ("  WHAT IS ORelay?\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("  ORelay is a professional bidirectional TCP relay tool built for\n","val"),
        ("  network engineers, security researchers, and system integrators.\n","val"),
        ("  It acts as a transparent man-in-the-middle proxy that forwards\n","val"),
        ("  raw TCP streams between a local port and a remote target while\n","val"),
        ("  providing deep visibility: live hex dumps, session statistics,\n","val"),
        ("  protocol detection, bandwidth throttling, and log export.\n\n","val"),
        ("  ARCHITECTURE\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("  Client ──► ORelay (local listener) ──► Remote Host:Port\n","code"),
        ("\n  • ORelay listens on a local port (any bind address)\n","val"),
        ("  • Accepts inbound TCP connections (single or multi-client)\n","val"),
        ("  • Creates a matching outbound socket to the remote target\n","val"),
        ("  • Relays data bidirectionally using non-blocking select()\n","val"),
        ("  • Applies throttle, filter, and inspection in real time\n\n","val"),
        ("  DESIGN GOALS\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("  ◈  ","bullet"),("Zero external dependencies — pure Python stdlib\n","val"),
        ("  ◈  ","bullet"),("No data modification — raw byte forwarding\n","val"),
        ("  ◈  ","bullet"),("Thread-per-session — true concurrent relay\n","val"),
        ("  ◈  ","bullet"),("Token-bucket throttle — accurate rate control\n","val"),
        ("  ◈  ","bullet"),("OS integration — Debian/Linux native paths\n\n","val"),
        ]
        for text, tag in W:
            txt.insert("end", text, tag)
        self._fin(txt)

    # ── QUICK START ──────────────────────────────────────────────────────────
    def _tab_quickstart(self, f):
        txt = self._make_txt(f)
        W = [
        ("\n  QUICK START GUIDE\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  Step 1  ","key"),("Set  Local Port   — the port ORelay listens on (e.g. 8080)\n","val"),
        ("  Step 2  ","key"),("Set  Remote Host  — target hostname or IP address\n","val"),
        ("  Step 3  ","key"),("Set  Remote Port  — port on the remote host\n","val"),
        ("  Step 4  ","key"),("Choose Output Dir — where logs & exports are saved  ★\n","val"),
        ("  Step 5  ","key"),("Click  ","val"),("▶ START BRIDGE","ok"),("\n\n","val"),
        ("  ADVANCED SETUP\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  Bind Address  ","key"),("Leave blank for 127.0.0.1 (loopback, safe default); type 0.0.0.0 for all interfaces\n","val"),
        ("               ","dim"),("Or set a specific IP, e.g. 127.0.0.1 for loopback only\n","dim"),
        ("  IPv6          ","key"),("Enable to use AF_INET6 (dual-stack :: binding)\n","val"),
        ("  Multi-Client  ","key"),("Allow many simultaneous clients on one listener\n","val"),
        ("  Hex Dump      ","key"),("Show live hex + ASCII view for every packet\n","val"),
        ("  Proto Detect  ","key"),("Auto-identify protocol from first packet bytes\n","val"),
        ("  Throttle B/s  ","key"),("Token-bucket rate limit, 0 = unlimited\n","val"),
        ("  Filter Regex  ","key"),("Only log packets that match a regex pattern\n","val"),
        ("  Buf Size      ","key"),("Socket recv buffer size (default 65536 bytes)\n","val"),
        ("  Timeout       ","key"),("Remote connect timeout in seconds (default 10)\n","val"),
        ("  Auto-Save     ","key"),("Auto-export JSON log when each session closes\n\n","val"),
        ("  PING TEST\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  Click  ","val"),("🔍 PING TEST","key"),
        ("  to verify the remote host is reachable\n","val"),
        ("  before starting the bridge.  Results show latency in ms.\n\n","val"),
        ("  PAUSE / RESUME\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  The  ","val"),("⏸ PAUSE","key"),
        ("  button temporarily halts all relay without\n","val"),
        ("  closing connections.  Click  ","val"),("▶ RESUME","ok"),
        ("  to continue.\n\n","val"),
        ]
        for text, tag in W:
            txt.insert("end", text, tag)
        self._fin(txt)

    # ── OPTIONS ──────────────────────────────────────────────────────────────
    def _tab_options(self, f):
        txt = self._make_txt(f)
        opts = [
        ("Local Port",    "Port ORelay binds and listens on.  Use 0 for OS-assigned."),
        ("Remote Host",   "Hostname or IP of the forwarding target."),
        ("Remote Port",   "TCP port on the remote host."),
        ("Bind Address",  "Interface to bind (blank = 127.0.0.1 loopback; 0.0.0.0 = all)."),
        ("IPv6",          "Use AF_INET6 socket family with dual-stack :: bind."),
        ("Multi-Client",  "Accept unlimited simultaneous client connections."),
        ("Hex Dump",      "Emit hex+ASCII view for every packet in HEX INSPECTOR."),
        ("Proto Detect",  "Signature + port-based protocol identification."),
        ("Throttle B/s",  "Token-bucket bandwidth cap (bytes/sec). 0 = unlimited."),
        ("Filter Regex",  "PCRE-style regex. Only matching packets reach the log."),
        ("Buf Size",      "Socket recv() buffer size in bytes (512 – 4 MB)."),
        ("Conn Timeout",  "Seconds to wait for remote TCP handshake to complete."),
        ("Auto-Reconnect","(Planned) Auto-retry remote on connection drop."),
        ("Auto-Save",     "Automatically write a JSON export when a session closes."),
        ("Show filtered", "Display regex-filtered packets dimmed in Traffic Log."),
        ("Auto-scroll",   "Keep Traffic Log scrolled to the latest entry."),
        ]
        txt.insert("end", "\n  OPTION REFERENCE\n", "section")
        txt.insert("end", "  " + "─"*62 + "\n\n", "border")
        for opt, desc in opts:
            txt.insert("end", f"  {opt:<18}", "key")
            txt.insert("end", desc + "\n", "val")
        txt.insert("end", "\n  PROTOCOL DETECTION\n", "section")
        txt.insert("end", "  " + "─"*62 + "\n\n", "border")
        protos = ["SSH","HTTP/S","TLS 1.0–1.3","FTP","SMTP","IMAP","POP3",
                  "MySQL","Redis","MQTT","VNC","Telnet","SMB/SMB2","RDP",
                  "MongoDB","SOCKS5","DNS","LDAP","OpenVPN","PostgreSQL"]
        for i in range(0, len(protos), 4):
            chunk = protos[i:i+4]
            txt.insert("end", "  " + "   ".join(f"◈ {p}" for p in chunk) + "\n", "val")
        txt.insert("end", "\n  Port-based fallback covers 25+ well-known ports.\n\n", "dim")
        self._fin(txt)

    # ── EXPORT ───────────────────────────────────────────────────────────────
    def _tab_export(self, f):
        txt = self._make_txt(f)
        W = [
        ("\n  OUTPUT DIRECTORY  ★\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  Click  ","val"),("📁 CHOOSE OUTPUT DIR","star"),
        ("  to select where all exported files land.\n","val"),
        ("  • Type a path directly, browse with the file picker, or\n","val"),
        ("    choose a preset (~/orelay_sessions, Desktop, /tmp, cwd).\n","val"),
        ("  • The directory is created automatically if it does not exist.\n","val"),
        ("  • Default:  ~/orelay_sessions/\n\n","dim"),
        ("  EXPORT FORMATS\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  TXT  ","key"),("  Plain-text event log with timestamps and metadata.\n","val"),
        ("  JSON ","key"),("  Full structured session data + packet metadata.\n","val"),
        ("           ","dim"),('  Includes "meta" block: tool, version, platform, ts.\n',"dim"),
        ("  CSV  ","key"),("  Spreadsheet-friendly session summary table.\n","val"),
        ("  HEX  ","key"),("  Raw hex dump of all captured payloads (addr│hex│ASCII).\n\n","val"),
        ("  AUTO-SAVE\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  When  Auto-Save  is enabled, ORelay automatically writes a\n","val"),
        ("  JSON file to the output directory each time a session closes.\n","val"),
        ("  Filename format:  ","val"),("orelay_<timestamp>_sess<id>.json\n\n","code"),
        ("  KEYBOARD EXPORT\n","section"),
        ("  "+"─"*62+"\n","border"),
        ("\n","val"),
        ("  Ctrl+S  ","key"),("  Quick-save Traffic Log as TXT\n","val"),
        ("  Ctrl+E  ","key"),("  Export full session data as JSON\n\n","val"),
        ]
        for text, tag in W:
            txt.insert("end", text, tag)
        self._fin(txt)

    # ── SHORTCUTS ────────────────────────────────────────────────────────────
    def _tab_shortcuts(self, f):
        txt = self._make_txt(f)
        keys = [
            ("Ctrl + S",   "Quick export Traffic Log as TXT"),
            ("Ctrl + E",   "Export sessions as JSON"),
            ("Ctrl + L",   "Clear Traffic Log and Hex Inspector"),
            ("Ctrl + F",   "Focus the search field (SEARCH tab)"),
            ("Ctrl + Q",   "Stop the bridge"),
            ("Ctrl + P",   "Pause / Resume relay"),
            ("Ctrl + R",   "Reset session statistics"),
            ("F1",         "Open this Help window"),
            ("F5",         "Refresh Sessions table"),
            ("Enter",      "Execute search (in SEARCH tab)"),
            ("Double-click","Open session detail dialog (SESSIONS tab)"),
        ]
        txt.insert("end", "\n  KEYBOARD SHORTCUTS\n", "section")
        txt.insert("end", "  " + "─"*62 + "\n\n", "border")
        for k, desc in keys:
            txt.insert("end", f"  {k:<18}", "key")
            txt.insert("end", desc + "\n", "val")
        txt.insert("end", "\n  TABS\n", "section")
        txt.insert("end", "  " + "─"*62 + "\n\n", "border")
        tabs = [
            ("TRAFFIC LOG",   "Real-time relay event stream with colour tagging"),
            ("HEX INSPECTOR", "Hex + ASCII dump of every captured packet payload"),
            ("SESSIONS",      "Live table of all sessions with stats (dbl-click detail)"),
            ("SEARCH",        "Keyword / regex grep across entire log buffer"),
            ("ABOUT",         "Tool info, feature list, and credits"),
        ]
        for t, desc in tabs:
            txt.insert("end", f"  {t:<18}", "key")
            txt.insert("end", desc + "\n", "val")
        self._fin(txt)

    # ── NOTES ────────────────────────────────────────────────────────────────
    def _tab_notes(self, f):
        txt = self._make_txt(f)
        notes = [
            ("Performance",   "Packets >64 KB are truncated in Hex Inspector."),
            ("TLS traffic",   "ORelay does NOT decrypt TLS. Raw ciphertext is forwarded."),
            ("Port 0",        "Use Local Port 0 to let the OS assign a free port."),
            ("IPv6",          "Enable IPv6 for targets that don't resolve over IPv4."),
            ("Throttle",      "Token-bucket algorithm — accurate down to 1 KB/s."),
            ("Filter regex",  "Applied to decoded UTF-8. Non-text bytes use '.' replacement."),
            ("Session persist","History survives multiple Stop/Start cycles per run."),
            ("Auto-save path","~/orelay_sessions/ unless you change the output dir."),
            ("Multi-client",  "Each client spawns its own thread. No shared state."),
            ("Pause effect",  "Pause halts accept() and data forwarding. Sockets stay open."),
            ("Security",      "ORelay is for authorised testing only. Respect the law."),
        ]
        txt.insert("end", "\n  NOTES & CAVEATS\n", "section")
        txt.insert("end", "  " + "─"*62 + "\n\n", "border")
        for topic, note in notes:
            txt.insert("end", f"  ◈  {topic:<16}", "key")
            txt.insert("end", note + "\n", "val")
        txt.insert("end", "\n\n  "+"─"*62+"\n", "border")
        txt.insert("end", f"  {TOOL_NAME} {VERSION}  ·  {DEV}  ·  {SITE}  ·  {YEAR}\n", "dim")
        txt.insert("end", f"  Codename: {CODENAME}\n\n", "dim")
        self._fin(txt)


# ══════════════════════════════════════════════════════════════════════════════
#  OUTPUT DIRECTORY CHOOSER
# ══════════════════════════════════════════════════════════════════════════════

class OutputDirDialog(tk.Toplevel):
    def __init__(self, parent, current_dir: str, callback: Callable):
        super().__init__(parent)
        self.title("ORelay — Choose Output Directory")
        self.geometry("680x400")
        self.resizable(True, False)
        self.configure(bg=BG)
        self.transient(parent)
        self.grab_set()
        self._callback = callback
        self._chosen   = current_dir

        # Header
        hdr = tk.Frame(self, bg=SB, height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="📁  Output Directory  ★",
                 font=("Consolas",13,"bold"), fg=YL, bg=SB).pack(side="left", padx=16, pady=14)
        tk.Label(hdr, text="All export files land here",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(side="right", padx=16)
        tk.Frame(self, bg=CY, height=1).pack(fill="x")

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=14)

        tk.Label(body, text="Path:", font=FONT_LABEL, fg=DM, bg=BG).pack(anchor="w")

        path_row = tk.Frame(body, bg=BG)
        path_row.pack(fill="x", pady=(4,0))
        self._path_var = tk.StringVar(value=current_dir)
        tk.Entry(path_row, textvariable=self._path_var,
                 font=FONT_MONO, fg=CY, bg=SB2,
                 insertbackground=CY, relief="flat",
                 highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=CY,
                 ).pack(side="left", fill="x", expand=True, ipady=6)
        tk.Button(path_row, text=" Browse ",
                  font=FONT_BOLD, fg=YL, bg=SB,
                  activeforeground=WH, activebackground=YL,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BORDER,
                  command=self._browse,
                  ).pack(side="left", padx=(8,0), ipady=4)

        # Presets
        tk.Label(body, text="\nPresets:", font=FONT_BOLD, fg=DM, bg=BG).pack(anchor="w")
        pf = tk.Frame(body, bg=BG)
        pf.pack(fill="x", pady=4)
        presets = [
            ("~/orelay_sessions",  str(Path.home() / "orelay_sessions")),
            ("~/Desktop/ORelay",   str(Path.home() / "Desktop" / "ORelay")),
            ("/tmp/orelay",        "/tmp/orelay"),
            ("/var/log/orelay",    "/var/log/orelay"),
            ("Current dir",        str(Path.cwd())),
        ]
        for label, path in presets:
            tk.Button(pf, text=label,
                      font=FONT_SMALL, fg=DM, bg=SB2,
                      activeforeground=CY, activebackground=SB,
                      relief="flat", cursor="hand2", bd=0,
                      highlightthickness=1, highlightbackground=BORDER2,
                      command=lambda p=path: self._path_var.set(p),
                      ).pack(side="left", padx=(0,6), ipady=3, ipadx=6)

        tk.Label(body,
                 text="\n⚠  Directory is created automatically if it does not exist.",
                 font=FONT_SMALL, fg=OR, bg=BG).pack(anchor="w")

        # Footer
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        bar = tk.Frame(self, bg=SB, height=44)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Button(bar, text="✕  Cancel",
                  font=FONT_BOLD, fg=DM, bg=BG,
                  activeforeground=WH, activebackground=BORDER,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BORDER,
                  command=self.destroy,
                  ).pack(side="right", padx=8, pady=7, ipadx=10)
        tk.Button(bar, text="✔  Confirm",
                  font=FONT_BOLD, fg=GR, bg=BG,
                  activeforeground=WH, activebackground=GR,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=GR,
                  command=self._confirm,
                  ).pack(side="right", padx=4, pady=7, ipadx=10)

    def _browse(self):
        d = filedialog.askdirectory(initialdir=self._path_var.get() or str(Path.home()))
        if d:
            self._path_var.set(d)

    def _confirm(self):
        path = self._path_var.get().strip()
        if not path:
            messagebox.showerror("ORelay", "Please enter or select a directory.")
            return
        self._callback(path)
        self.destroy()
