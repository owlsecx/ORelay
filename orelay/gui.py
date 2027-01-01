from __future__ import annotations


from .report import sessions_page
from .session import _sort_key
from .deps import Dict, List, Path, csv, datetime, filedialog, json, messagebox, os, platform, queue, re, scrolledtext, sys, threading, time, tk, ttk
from .constants import ASCII_OWL, BANNER, BG, BL, BORDER, CODENAME, CY, DEFAULT_BUF, DEFAULT_TIMEOUT, DEV, DM, FONT_BOLD, FONT_LABEL, FONT_LARGE, FONT_MONO, FONT_MONO_S, FONT_MONO_XS, FONT_SMALL, GR, HEX_MAX_BYTES, LIME, MAX_LOG_LINES, MAX_LOG_TRIM, MG, OR, PK, PURPLE, RD, ROSE, SB, SB2, SITE, SKY, TEAL, TOOL_NAME, VERSION, WH, YEAR, YL
from .dialogs import HelpWindow, OutputDirDialog, SessionDetailDialog
from .engine import BridgeEngine, tcp_ping
from .session import _fmt_bps, _fmt_bytes

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN GUI
# ══════════════════════════════════════════════════════════════════════════════

class ORelayGUI(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title(f"{TOOL_NAME} {VERSION}  —  TCP Socket Bridge & Relay  ·  {SITE}")
        self.geometry("1420x900")
        self.minsize(1100, 720)
        self.configure(bg=BG)

        self._eq          = queue.Queue()
        self._engine      = BridgeEngine(self._eq)
        self._stats       = {"bytes_in": 0, "bytes_out": 0,
                              "packets": 0, "sessions": 0, "filtered": 0}
        self._log_buffer: List[str] = []
        self._output_dir  = str(Path.home() / "orelay_sessions")
        self._auto_save   = tk.BooleanVar(value=False)
        self._paused      = False

        self._build_ui()
        self._bind_shortcuts()
        self._poll_events()
        self._poll_live_bps()

        self._write_log(BANNER, "banner")
        self._write_log(
            f"Platform: {platform.system()} {platform.release()}"
            f"  |  Python {sys.version.split()[0]}", "dim")
        self._write_log(f"Output directory: {self._output_dir}", "dim")
        self._write_log(
            "Ready.  Configure bridge parameters and press  ▶ START BRIDGE  (or F1 for help).",
            "head")

    # ─────────────────────────────────────────────────────────────────────────
    #  KEYBOARD SHORTCUTS
    # ─────────────────────────────────────────────────────────────────────────
    def report_callback_exception(self, exc, val, tb):
        """An error of an action (a file that cannot be written) is shown."""
        self._write_log(f"Error: {val}", "err")

    def _bind_shortcuts(self):
        self.bind("<Control-s>", lambda e: self._export_txt())
        self.bind("<Control-e>", lambda e: self._export_json())
        self.bind("<Control-l>", lambda e: self._clear_log())
        self.bind("<Control-f>", lambda e: self._focus_search())
        self.bind("<Control-q>", lambda e: self._on_stop())
        self.bind("<Control-p>", lambda e: self._on_pause_toggle())
        self.bind("<Control-r>", lambda e: self._reset_stats())
        self.bind("<F1>",        lambda e: self._show_help())
        self.bind("<F5>",        lambda e: self._refresh_sessions())

    # ─────────────────────────────────────────────────────────────────────────
    #  BUILD UI
    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self._build_header()
        self._build_body()
        self._build_statusbar()

    # ── HEADER ───────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = tk.Frame(self, bg=SB, height=62)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        left = tk.Frame(hdr, bg=SB)
        left.pack(side="left", padx=18)
        tk.Label(left, text="🦉", font=("Consolas",22), fg=CY, bg=SB
                 ).pack(side="left", padx=(0,8))
        nf = tk.Frame(left, bg=SB)
        nf.pack(side="left")
        tk.Label(nf, text=TOOL_NAME,
                 font=("Consolas",22,"bold"), fg=CY, bg=SB).pack(side="left")
        tk.Label(nf, text=f"  TCP Socket Bridge & Relay  ·  {VERSION}",
                 font=("Consolas",11), fg=MG, bg=SB).pack(side="left", pady=4)

        right = tk.Frame(hdr, bg=SB)
        right.pack(side="right", padx=18)
        tk.Button(right, text=" F1 Help ",
                  font=FONT_BOLD, fg=BL, bg=BG,
                  activeforeground=WH, activebackground=BL,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BL,
                  command=self._show_help,
                  ).pack(side="right", padx=(8,0), ipady=2, ipadx=4)
        tk.Label(right, text=f"{DEV}  ·  {SITE}  ·  {YEAR}",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(anchor="e")
        tk.Label(right, text=f"Codename: {CODENAME}",
                 font=FONT_SMALL, fg=BORDER, bg=SB).pack(anchor="e")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        tk.Frame(self, bg=CY,     height=1).pack(fill="x")

    # ── BODY ─────────────────────────────────────────────────────────────────
    def _build_body(self):
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True)
        self._build_sidebar(body)
        tk.Frame(body, bg=BORDER, width=1).pack(side="left", fill="y")
        self._build_main(body)

    # ── SIDEBAR ──────────────────────────────────────────────────────────────
    def _build_sidebar(self, parent):
        sb = tk.Frame(parent, bg=SB, width=340)
        sb.pack(side="left", fill="y")
        sb.pack_propagate(False)

        # scrollable sidebar via canvas
        canvas  = tk.Canvas(sb, bg=SB, highlightthickness=0)
        scrollb = ttk.Scrollbar(sb, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollb.set)
        scrollb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=SB)
        win   = canvas.create_window((0,0), window=inner, anchor="nw")

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_canvas_resize(e):
            canvas.itemconfig(win, width=e.width)

        inner.bind("<Configure>", _on_configure)
        canvas.bind("<Configure>", _on_canvas_resize)

        # mouse-wheel
        def _on_wheel(e):
            canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_wheel)

        self._build_sidebar_content(inner)

    def _build_sidebar_content(self, sb):
        # ── BRIDGE CONFIGURATION ─────────────────────────────────────────────
        self._sec_label(sb, "BRIDGE CONFIGURATION")

        cfg = tk.Frame(sb, bg=SB)
        cfg.pack(fill="x", padx=14, pady=4)

        def _field(label, default, fg_=WH, width=14):
            row = tk.Frame(cfg, bg=SB)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, font=FONT_LABEL,
                     fg=YL, bg=SB, width=17, anchor="w").pack(side="left")
            v = tk.StringVar(value=str(default))
            e = tk.Entry(row, textvariable=v,
                         font=FONT_MONO, fg=fg_, bg=BG,
                         insertbackground=CY, relief="flat",
                         highlightthickness=1,
                         highlightbackground=BORDER, highlightcolor=CY,
                         width=width)
            e.pack(side="left", fill="x", expand=True)
            return v

        self._v_local_port   = _field("Local Port",    "8080",     CY)
        self._v_remote_host  = _field("Remote Host",   "127.0.0.1",WH)
        self._v_remote_port  = _field("Remote Port",   "4444",     MG)
        self._v_bind_addr    = _field("Bind Address",  "",         DM)
        self._v_throttle     = _field("Throttle B/s",  "0",        OR)
        self._v_buf_size     = _field("Buf Size",       str(DEFAULT_BUF), DM)
        self._v_conn_timeout = _field("Timeout (s)",    str(DEFAULT_TIMEOUT), DM)
        self._v_filter       = _field("Filter Regex",  "",         PURPLE)

        # Checkboxes
        opts = tk.Frame(cfg, bg=SB)
        opts.pack(fill="x", pady=5)
        self._v_multiclient  = tk.BooleanVar(value=False)
        self._v_hexdump      = tk.BooleanVar(value=True)
        self._v_proto_detect = tk.BooleanVar(value=True)
        self._v_ipv6         = tk.BooleanVar(value=False)

        def _toggle(var, label, row, col, accent=CY):
            cb = tk.Checkbutton(
                opts, text=label, variable=var,
                font=FONT_LABEL, fg=DM, bg=SB,
                activeforeground=accent, activebackground=SB,
                selectcolor=BG, onvalue=True, offvalue=False,
                command=lambda: cb.config(fg=accent if var.get() else DM))
            cb.grid(row=row, column=col, sticky="w", padx=4, pady=1)
            return cb
        _toggle(self._v_multiclient,  "Multi-Client",  0, 0)
        _toggle(self._v_hexdump,      "Hex Dump",       0, 1)
        _toggle(self._v_proto_detect, "Proto Detect",   1, 0)
        _toggle(self._v_ipv6,         "IPv6",           1, 1, accent=BL)
        _toggle(self._auto_save,      "Auto-Save JSON", 2, 0, accent=GR)

        # Action Buttons
        btn_frame = tk.Frame(cfg, bg=SB)
        btn_frame.pack(fill="x", pady=6)

        self._btn_start = self._make_btn(btn_frame, "▶  START BRIDGE", GR, self._on_start)
        self._btn_start.pack(side="left", expand=True, fill="x", padx=(0,2))
        self._btn_stop  = self._make_btn(btn_frame, "■  STOP", RD, self._on_stop)
        self._btn_stop.pack(side="left", expand=True, fill="x", padx=(0,2))
        self._btn_stop.config(state="disabled")
        self._btn_pause = self._make_btn(btn_frame, "⏸", YL, self._on_pause_toggle)
        self._btn_pause.pack(side="left", ipadx=6)
        self._btn_pause.config(state="disabled")

        # Ping test
        ping_frame = tk.Frame(cfg, bg=SB)
        ping_frame.pack(fill="x", pady=(0,4))
        self._make_btn(ping_frame, "🔍  PING TEST", DM, self._ping_test
                       ).pack(side="left", fill="x", expand=True)
        self._ping_result = tk.Label(ping_frame, text="",
                                      font=FONT_SMALL, fg=DM, bg=SB)
        self._ping_result.pack(side="left", padx=6)

        # ── OUTPUT DIRECTORY ★ ───────────────────────────────────────────────
        self._sec_label(sb, "OUTPUT DIRECTORY  ★")

        out_frame = tk.Frame(sb, bg=SB)
        out_frame.pack(fill="x", padx=14, pady=4)

        self._out_dir_var = tk.StringVar(value=self._output_dir)
        tk.Entry(out_frame, textvariable=self._out_dir_var,
                 font=("Consolas",8), fg=CY, bg=BG,
                 insertbackground=CY, relief="flat",
                 highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=CY,
                 state="readonly",
                 ).pack(fill="x", pady=(0,4))
        self._make_btn(out_frame, "📁  CHOOSE OUTPUT DIR", YL,
                       self._choose_output_dir).pack(fill="x", pady=2)

        # ── SESSION STATISTICS ───────────────────────────────────────────────
        self._sec_label(sb, "SESSION STATISTICS")

        stats_frame = tk.Frame(sb, bg=SB)
        stats_frame.pack(fill="x", padx=14, pady=4)

        self._stat_labels = {}
        stats_defs = [
            ("sessions", "Sessions",   WH),
            ("bytes_in", "Bytes IN",   GR),
            ("bytes_out","Bytes OUT",  CY),
            ("packets",  "Packets",    YL),
            ("filtered", "Filtered",   PURPLE),
        ]
        for key, label, col in stats_defs:
            row = tk.Frame(stats_frame, bg=SB)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{label}:", font=FONT_LABEL,
                     fg=DM, bg=SB, width=12, anchor="w").pack(side="left")
            lbl = tk.Label(row, text="0", font=FONT_BOLD,
                           fg=col, bg=SB, anchor="w")
            lbl.pack(side="left")
            self._stat_labels[key] = lbl

        # Live BPS
        bps_row = tk.Frame(stats_frame, bg=SB)
        bps_row.pack(fill="x", pady=1)
        tk.Label(bps_row, text="Live BPS:", font=FONT_LABEL,
                 fg=DM, bg=SB, width=12, anchor="w").pack(side="left")
        self._bps_lbl = tk.Label(bps_row, text="—",
                                  font=FONT_BOLD, fg=TEAL, bg=SB, anchor="w")
        self._bps_lbl.pack(side="left")

        self._make_btn(stats_frame, "↺  Reset Stats", DM, self._reset_stats
                       ).pack(fill="x", pady=(4,0))

        # ── SESSION HISTORY ──────────────────────────────────────────────────
        self._sec_label(sb, "SESSION HISTORY")

        self._history_list = tk.Listbox(
            sb, font=FONT_MONO_XS,
            bg=BG, fg=DM,
            selectbackground=BORDER, selectforeground=CY,
            relief="flat", activestyle="none",
            height=7, bd=0)
        self._history_list.pack(fill="x", padx=10, pady=4)

        # ── EXPORT ──────────────────────────────────────────────────────────
        self._sec_label(sb, "EXPORT")

        exp_frame = tk.Frame(sb, bg=SB)
        exp_frame.pack(fill="x", padx=10, pady=4)
        exp_btns = [
            ("💾  Export TXT",   DM,  self._export_txt),
            ("💾  Export JSON",  DM,  self._export_json),
            ("💾  Export CSV",   DM,  self._export_csv),
            ("💾  Export HEX",   DM,  self._export_hex),
            ("💾  Export HTML",  DM,  self._export_html),
            ("📋  Copy Log",     DM,  self._copy_log),
            ("🗑   Clear Log",   OR,  self._clear_log),
        ]
        for label, color, cmd in exp_btns:
            self._make_btn(exp_frame, label, color, cmd).pack(fill="x", pady=1)

    # ── MAIN AREA ─────────────────────────────────────────────────────────────
    def _build_main(self, parent):
        main = tk.Frame(parent, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        nb = ttk.Notebook(main)
        nb.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab",
                         background=SB, foreground=DM,
                         font=FONT_BOLD, padding=[14,6], borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", BG)],
                  foreground=[("selected", CY)])

        tabs = [
            ("  TRAFFIC LOG  ",    self._build_traffic_log),
            ("  HEX INSPECTOR  ",  self._build_hex_inspector),
            ("  SESSIONS  ",       self._build_sessions_tab),
            ("  SEARCH  ",         self._build_search_tab),
            ("  ABOUT  ",          self._build_about_tab),
        ]
        for label, builder in tabs:
            frame = tk.Frame(nb, bg=BG)
            nb.add(frame, text=label)
            builder(frame)

        self._nb = nb

    # ── Traffic Log ──────────────────────────────────────────────────────────
    def _build_traffic_log(self, parent):
        toolbar = tk.Frame(parent, bg=SB, height=34)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        tk.Label(toolbar, text="+── TRAFFIC LOG",
                 font=FONT_BOLD, fg=YL, bg=SB, padx=12).pack(side="left", pady=7)

        self._v_autoscroll = tk.BooleanVar(value=True)
        tk.Checkbutton(toolbar, text="Auto-scroll",
                       variable=self._v_autoscroll,
                       font=FONT_SMALL, fg=DM, bg=SB,
                       activeforeground=CY, activebackground=SB,
                       selectcolor=BG).pack(side="right", padx=10)

        self._v_show_filtered = tk.BooleanVar(value=False)
        tk.Checkbutton(toolbar, text="Show filtered",
                       variable=self._v_show_filtered,
                       font=FONT_SMALL, fg=DM, bg=SB,
                       activeforeground=PURPLE, activebackground=SB,
                       selectcolor=BG).pack(side="right", padx=4)

        self._log_area = scrolledtext.ScrolledText(
            parent, font=FONT_MONO_S,
            bg=BG, fg=WH,
            insertbackground=CY,
            relief="flat", padx=10, pady=6,
            state="disabled")
        self._log_area.pack(fill="both", expand=True)

        tags = {
            "ok":     GR,   "err":    RD,   "warn":   YL,
            "dim":    DM,   "in":     CY,   "out":    MG,
            "head":   YL,   "ts":     BORDER, "banner": CY,
            "proto":  PURPLE, "filter": PURPLE,
        }
        for tag, color in tags.items():
            self._log_area.tag_config(tag, foreground=color)
        self._log_area.tag_config("head",   foreground=YL,  font=FONT_BOLD)
        self._log_area.tag_config("banner", foreground=CY,  font=FONT_MONO_XS)

    # ── Hex Inspector ────────────────────────────────────────────────────────
    def _build_hex_inspector(self, parent):
        toolbar = tk.Frame(parent, bg=SB, height=34)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        tk.Label(toolbar, text="+── HEX INSPECTOR",
                 font=FONT_BOLD, fg=YL, bg=SB, padx=12).pack(side="left", pady=7)
        tk.Label(toolbar, text="addr  [hex data ×16]  ASCII",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(side="right", padx=12)

        btn_row = tk.Frame(toolbar, bg=SB)
        btn_row.pack(side="right")
        tk.Button(btn_row, text="📋  Copy Hex",
                  font=FONT_SMALL, fg=DM, bg=BG,
                  activeforeground=CY, activebackground=SB,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BORDER,
                  command=self._copy_hex,
                  ).pack(side="right", padx=6, pady=5, ipadx=4)

        self._hex_area = scrolledtext.ScrolledText(
            parent, font=("Courier New",9),
            bg="#06090e", fg=CY,
            insertbackground=CY,
            relief="flat", padx=10, pady=6,
            state="disabled")
        self._hex_area.pack(fill="both", expand=True)
        self._hex_area.tag_config("addr",    foreground="#3d444d")
        self._hex_area.tag_config("hex_in",  foreground=CY)
        self._hex_area.tag_config("hex_out", foreground=MG)
        self._hex_area.tag_config("ascii",   foreground=GR)
        self._hex_area.tag_config("sep",     foreground=BORDER)
        self._hex_area.tag_config("trunc",   foreground=OR)

    # ── Sessions ─────────────────────────────────────────────────────────────
    def _build_sessions_tab(self, parent):
        toolbar = tk.Frame(parent, bg=SB, height=34)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        tk.Label(toolbar, text="+── ACTIVE & PAST SESSIONS  (double-click for detail)",
                 font=FONT_BOLD, fg=YL, bg=SB, padx=12).pack(side="left", pady=7)
        tk.Button(toolbar, text="F5 Refresh",
                  font=FONT_SMALL, fg=DM, bg=BG,
                  activeforeground=CY, activebackground=SB,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BORDER,
                  command=self._refresh_sessions,
                  ).pack(side="right", padx=8, pady=5, ipadx=4)

        style = ttk.Style()
        style.configure("OWL.Treeview",
                         background=BG, foreground=WH,
                         fieldbackground=BG, rowheight=22,
                         font=FONT_MONO_XS)
        style.configure("OWL.Treeview.Heading",
                         background=SB, foreground=YL,
                         font=FONT_BOLD, relief="flat")
        style.map("OWL.Treeview",
                  background=[("selected", BORDER)],
                  foreground=[("selected", CY)])

        cols = ("sid","proto","local","remote",
                "dur","in","out","pkts","peak_in","peak_out","status")
        self._sess_tree = ttk.Treeview(parent, columns=cols,
                                        show="headings", style="OWL.Treeview")
        hdrs = [
            ("sid",      "ID",      36),
            ("proto",    "Proto",   68),
            ("local",    "Local",  120),
            ("remote",   "Remote", 150),
            ("dur",      "Dur(s)",  56),
            ("in",       "IN",      90),
            ("out",      "OUT",     90),
            ("pkts",     "Pkts",    56),
            ("peak_in",  "Peak↓",   90),
            ("peak_out", "Peak↑",   90),
            ("status",   "Status",  64),
        ]
        for col, hdr, w in hdrs:
            self._sess_tree.heading(col, text=hdr,
                                    command=lambda c=col: self._sort_sessions(c))
            self._sess_tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(parent, orient="vertical",
                             command=self._sess_tree.yview)
        hsb = ttk.Scrollbar(parent, orient="horizontal",
                             command=self._sess_tree.xview)
        self._sess_tree.configure(yscrollcommand=vsb.set,
                                   xscrollcommand=hsb.set)
        hsb.pack(side="bottom", fill="x")
        vsb.pack(side="right",  fill="y")
        self._sess_tree.pack(fill="both", expand=True)
        self._sess_tree.bind("<Double-1>", self._on_session_dbl_click)
        self._sess_sort_col = None
        self._sess_sort_rev = False

    # ── Search ───────────────────────────────────────────────────────────────
    def _build_search_tab(self, parent):
        toolbar = tk.Frame(parent, bg=SB, height=34)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        tk.Label(toolbar, text="+── LOG SEARCH",
                 font=FONT_BOLD, fg=YL, bg=SB, padx=12).pack(side="left", pady=7)

        search_bar = tk.Frame(parent, bg=BG)
        search_bar.pack(fill="x", padx=10, pady=8)

        tk.Label(search_bar, text="Keyword / Regex:",
                 font=FONT_LABEL, fg=DM, bg=BG).pack(side="left")
        self._search_var = tk.StringVar()
        self._search_entry = tk.Entry(
            search_bar, textvariable=self._search_var,
            font=FONT_MONO, fg=WH, bg=SB2,
            insertbackground=CY, relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=CY,
            width=42)
        self._search_entry.pack(side="left", padx=8, ipady=4)
        self._search_entry.bind("<Return>", lambda e: self._do_search())

        tk.Button(search_bar, text="🔍  Search",
                  font=FONT_BOLD, fg=CY, bg=BG,
                  activeforeground=WH, activebackground=CY,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=CY,
                  command=self._do_search,
                  ).pack(side="left", ipady=4, ipadx=8)

        tk.Button(search_bar, text="✕ Clear",
                  font=FONT_SMALL, fg=DM, bg=BG,
                  activeforeground=WH, activebackground=RD,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=1, highlightbackground=BORDER,
                  command=self._clear_search,
                  ).pack(side="left", padx=6, ipady=2, ipadx=4)

        self._v_case_sensitive = tk.BooleanVar(value=False)
        tk.Checkbutton(search_bar, text="Case-sensitive",
                       variable=self._v_case_sensitive,
                       font=FONT_SMALL, fg=DM, bg=BG,
                       activeforeground=CY, activebackground=BG,
                       selectcolor=SB).pack(side="left", padx=10)

        self._v_use_regex = tk.BooleanVar(value=False)
        tk.Checkbutton(search_bar, text="Regex mode",
                       variable=self._v_use_regex,
                       font=FONT_SMALL, fg=DM, bg=BG,
                       activeforeground=MG, activebackground=BG,
                       selectcolor=SB).pack(side="left", padx=4)

        self._search_results = scrolledtext.ScrolledText(
            parent, font=FONT_MONO_S,
            bg=BG, fg=WH,
            insertbackground=CY,
            relief="flat", padx=10, pady=6,
            state="disabled")
        self._search_results.pack(fill="both", expand=True)
        self._search_results.tag_config("match", foreground=YL, background="#2d2a00")
        self._search_results.tag_config("line",  foreground=WH)
        self._search_results.tag_config("info",  foreground=DM)

    # ── About ─────────────────────────────────────────────────────────────────
    def _build_about_tab(self, parent):
        canvas = tk.Canvas(parent, bg=BG, highlightthickness=0)
        vsb    = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        inner = tk.Frame(canvas, bg=BG)
        cwin  = canvas.create_window((0,0), window=inner, anchor="nw")

        def _cfg(e): canvas.configure(scrollregion=canvas.bbox("all"))
        def _rsz(e): canvas.itemconfig(cwin, width=e.width)
        inner.bind("<Configure>", _cfg)
        canvas.bind("<Configure>", _rsz)

        center = tk.Frame(inner, bg=BG)
        center.pack(expand=True, padx=80, pady=30)

        tk.Label(center, text=ASCII_OWL,
                 font=("Consolas",15), fg=CY, bg=BG,
                 justify="center").pack(pady=(10,4))
        tk.Label(center, text=TOOL_NAME,
                 font=("Consolas",32,"bold"), fg=CY, bg=BG).pack()
        tk.Label(center, text="TCP Socket Bridge & Relay Suite",
                 font=("Consolas",13), fg=MG, bg=BG).pack(pady=2)
        tk.Label(center, text=f"Codename: {CODENAME}",
                 font=FONT_SMALL, fg=BORDER, bg=BG).pack()

        tk.Frame(center, bg=BORDER, height=1).pack(fill="x", pady=14)

        info = [
            ("Version",    VERSION,  CY),
            ("Developer",  DEV,      WH),
            ("Website",    SITE,     BL),
            ("Year",       YEAR,     WH),
            ("Platform",   f"{platform.system()} {platform.release()}", DM),
            ("Python",     sys.version.split()[0], DM),
        ]
        for label, val, col in info:
            row = tk.Frame(center, bg=BG)
            row.pack(pady=2)
            tk.Label(row, text=f"{label}:",
                     font=FONT_BOLD, fg=DM, bg=BG,
                     width=12, anchor="e").pack(side="left")
            tk.Label(row, text=val,
                     font=FONT_LABEL, fg=col, bg=BG,
                     anchor="w").pack(side="left")

        tk.Frame(center, bg=BORDER, height=1).pack(fill="x", pady=14)
        tk.Label(center, text="Features",
                 font=FONT_LARGE, fg=YL, bg=BG).pack()
        features = [
            (GR,     "Bidirectional TCP relay  (socat-style)"),
            (GR,     "Multi-client listener mode"),
            (BL,     "IPv4 & IPv6 dual-stack support"),
            (CY,     "Configurable bind address + interface"),
            (CY,     "Live hex dump + ASCII inspector"),
            (CY,     "Per-session byte counters + live BPS"),
            (MG,     "Protocol auto-detection (20+ signatures)"),
            (YL,     "Session log export  (TXT / JSON / CSV / HEX / HTML)"),
            (YL,     "Custom output directory picker with presets"),
            (OR,     "Token-bucket bandwidth throttle limiter"),
            (PURPLE, "Regex traffic filter"),
            (BL,     "Keyword / regex search across log buffer"),
            (GR,     "Auto-save JSON on session close"),
            (TEAL,   "Pause / Resume relay without closing sockets"),
            (PK,     "Ping / reachability test before bridging"),
            (SKY,    "Session detail popup on double-click"),
            (ROSE,   "Copy log / hex to clipboard"),
            (WH,     "Connection history timeline"),
            (DM,     "Full keyboard shortcut set"),
            (LIME,   "Configurable recv buffer & connect timeout"),
        ]
        for col, feat in features:
            row = tk.Frame(center, bg=BG)
            row.pack(anchor="w")
            tk.Label(row, text="  ◈  ", font=FONT_LABEL, fg=col, bg=BG).pack(side="left")
            tk.Label(row, text=feat,    font=FONT_LABEL, fg=DM,  bg=BG).pack(side="left")

        tk.Frame(center, bg=BORDER, height=1).pack(fill="x", pady=14)
        tk.Label(center, text="Press  F1  for full help & usage guide",
                 font=FONT_SMALL, fg=DM, bg=BG).pack()

    # ── Status bar ───────────────────────────────────────────────────────────
    def _build_statusbar(self):
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        bar = tk.Frame(self, bg=SB, height=26)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        self._status_dot = tk.Label(bar, text="●",
                                     font=("Consolas",11), fg=DM, bg=SB)
        self._status_dot.pack(side="left", padx=(10,4))
        self._status_lbl = tk.Label(bar, text="Idle",
                                     font=FONT_SMALL, fg=DM, bg=SB)
        self._status_lbl.pack(side="left")

        self._outdir_lbl = tk.Label(bar,
                                     text=f"  ·  Output: {self._output_dir}",
                                     font=FONT_SMALL, fg=BORDER, bg=SB)
        self._outdir_lbl.pack(side="left")

        self._bps_status = tk.Label(bar, text="",
                                     font=FONT_SMALL, fg=TEAL, bg=SB)
        self._bps_status.pack(side="left", padx=10)

        self._active_lbl = tk.Label(bar, text="",
                                     font=FONT_SMALL, fg=DM, bg=SB)
        self._active_lbl.pack(side="left")

        tk.Label(bar,
                 text=f"{TOOL_NAME} {VERSION}  ·  {DEV}  ·  {SITE}",
                 font=FONT_SMALL, fg=BORDER, bg=SB).pack(side="right", padx=10)

    # ─────────────────────────────────────────────────────────────────────────
    #  HELPERS
    # ─────────────────────────────────────────────────────────────────────────
    def _sec_label(self, parent, text):
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", padx=10, pady=(10,0))
        tk.Label(parent, text=f"+── {text}",
                 font=FONT_BOLD, fg=YL, bg=SB, padx=10).pack(anchor="w", pady=(4,2))

    def _make_btn(self, parent, text, colour, cmd):
        btn = tk.Button(
            parent, text=text,
            font=FONT_BOLD, fg=colour, bg=BG,
            activeforeground=WH, activebackground=colour,
            relief="flat", cursor="hand2", bd=0,
            highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=colour,
            padx=8, pady=5, command=cmd)
        btn.bind("<Enter>", lambda e: btn.config(bg=colour, fg=BG))
        btn.bind("<Leave>", lambda e: btn.config(bg=BG,     fg=colour))
        return btn

    # ─────────────────────────────────────────────────────────────────────────
    #  WRITE LOG / HEX
    # ─────────────────────────────────────────────────────────────────────────
    def _write_log(self, msg: str, tag: str = ""):
        ts   = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        line = f"[{ts}] {msg}"
        self._log_buffer.append(line)
        if len(self._log_buffer) > MAX_LOG_LINES:
            self._log_buffer = self._log_buffer[-MAX_LOG_TRIM:]

        self._log_area.config(state="normal")
        # Trim widget if too long
        idx = self._log_area.index("end-1c linestart")
        lineno = int(idx.split(".")[0])
        if lineno > MAX_LOG_LINES:
            self._log_area.delete("1.0", f"{lineno - MAX_LOG_TRIM}.0")
        self._log_area.insert("end", f"[{ts}] ", "ts")
        self._log_area.insert("end", msg + "\n", tag or "")
        self._log_area.config(state="disabled")
        if self._v_autoscroll.get():
            self._log_area.see("end")

    def _write_hex(self, data: bytes, direction: str):
        tag  = "hex_in" if "←" in direction else "hex_out"
        ts   = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        trunc = len(data) > HEX_MAX_BYTES
        view  = data[:HEX_MAX_BYTES]

        self._hex_area.config(state="normal")
        self._hex_area.insert("end",
            f"\n── {direction}  [{len(data):,} bytes]  {ts}",
            "sep")
        if trunc:
            self._hex_area.insert("end", "  [TRUNCATED TO 64KB]", "trunc")
        self._hex_area.insert("end", " ──\n", "sep")

        for i in range(0, len(view), 16):
            chunk = view[i:i+16]
            addr  = f"{i:06x}  "
            hex_  = " ".join(f"{b:02x}" for b in chunk)
            hex_  = f"{hex_:<47}"
            asc   = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            self._hex_area.insert("end", addr, "addr")
            self._hex_area.insert("end", hex_ + "  ", tag)
            self._hex_area.insert("end", asc + "\n", "ascii")

        self._hex_area.config(state="disabled")
        self._hex_area.see("end")

    # ─────────────────────────────────────────────────────────────────────────
    #  EVENT POLL
    # ─────────────────────────────────────────────────────────────────────────
    def _poll_events(self):
        try:
            while True:
                ev = self._eq.get_nowait()
                et = ev["type"]

                if et == "log":
                    self._write_log(ev["msg"], ev.get("tag",""))

                elif et == "status":
                    state = ev["state"]
                    colours = {
                        "listening": GR, "stopped": DM,
                        "error": RD,     "paused":  YL
                    }
                    labels = {
                        "listening": f"Listening  :{ev.get('port','?')}",
                        "stopped":   "Idle",
                        "error":     "Error",
                        "paused":    f"Paused  :{ev.get('port','?')}",
                    }
                    col = colours.get(state, DM)
                    self._status_dot.config(fg=col)
                    self._status_lbl.config(text=labels.get(state, state), fg=col)

                    if state == "listening":
                        self._btn_start.config(state="disabled")
                        self._btn_stop.config(state="normal")
                        self._btn_pause.config(state="normal")
                    elif state in ("stopped", "error"):
                        self._btn_start.config(state="normal")
                        self._btn_stop.config(state="disabled")
                        self._btn_pause.config(state="disabled")
                        self._btn_pause.config(text="⏸")
                        self._paused = False

                elif et == "packet":
                    way = "bytes_out" if ev.get("tag") == "out" else "bytes_in"
                    self._stats["packets"]  += 1
                    self._stats[way]        += ev["length"]
                    self._stats["filtered"] += bool(ev.get("filtered"))
                    self._update_stats()
                    if ev.get("filtered") and not self._v_show_filtered.get():
                        continue

                    tag = ev.get("tag","")
                    arr = "↑" if tag == "out" else "↓"
                    self._write_log(
                        f"{arr}  #{ev.get('session_id','?')}  "
                        f"{ev['length']:>7,} B",
                        tag)

                    if ev.get("hex_dump"):
                        self._write_hex(ev["data"], ev["direction"])

                elif et == "session_open":
                    s = ev["session"]
                    self._stats["sessions"] += 1
                    self._update_stats()
                    try:
                        self._sess_tree.insert("", "end",
                            iid=str(s["session_id"]),
                            values=(s["session_id"],
                                    s.get("protocol","?"),
                                    s["local"], s["remote"],
                                    "…", "0", "0", "0", "0", "0", "ACTIVE"),
                            tags=("active",))
                        self._sess_tree.tag_configure("active", foreground=GR)
                    except Exception:
                        pass
                    self._history_list.insert(
                        "end",
                        f"#{s['session_id']}  {s['local']}  →  {s['remote']}")
                    self._history_list.see("end")

                elif et == "session_close":
                    s = ev["session"]
                    try:
                        self._sess_tree.item(str(s["session_id"]),
                            values=(s["session_id"],
                                    s.get("protocol","?"),
                                    s["local"], s["remote"],
                                    s["duration_s"],
                                    _fmt_bytes(s["bytes_in"]),
                                    _fmt_bytes(s["bytes_out"]),
                                    s["packets"],
                                    _fmt_bps(s.get("peak_in_bps",0)),
                                    _fmt_bps(s.get("peak_out_bps",0)),
                                    "CLOSED"),
                            tags=("closed",))
                        self._sess_tree.tag_configure("closed", foreground=DM)
                    except Exception:
                        pass
                    # Auto-save
                    if self._auto_save.get():
                        self._auto_save_session(s)

                elif et == "proto_update":
                    try:
                        self._sess_tree.set(str(ev["sid"]), "proto", ev["proto"])
                    except Exception:
                        pass

        except queue.Empty:
            pass

        self.after(80, self._poll_events)

    # ─────────────────────────────────────────────────────────────────────────
    #  LIVE BPS POLL
    # ─────────────────────────────────────────────────────────────────────────
    def _poll_live_bps(self):
        if self._engine.running:
            in_bps, out_bps = self._engine.get_live_bps()
            active = self._engine.active_count()
            bps_txt = (f"↓ {_fmt_bps(in_bps)}  ↑ {_fmt_bps(out_bps)}"
                       if (in_bps or out_bps) else "")
            self._bps_lbl.config(text=bps_txt)
            self._bps_status.config(text=bps_txt)
            self._active_lbl.config(
                text=f"  ·  {active} active" if active else "")
        self.after(1000, self._poll_live_bps)

    # ─────────────────────────────────────────────────────────────────────────
    #  STATS
    # ─────────────────────────────────────────────────────────────────────────
    def _update_stats(self):
        self._stat_labels["sessions"].config(text=str(self._stats["sessions"]))
        self._stat_labels["bytes_in"].config(
            text=_fmt_bytes(self._stats["bytes_in"]))
        self._stat_labels["bytes_out"].config(
            text=_fmt_bytes(self._stats["bytes_out"]))
        self._stat_labels["packets"].config(text=str(self._stats["packets"]))
        self._stat_labels["filtered"].config(text=str(self._stats["filtered"]))

    def _reset_stats(self):
        self._stats = {"bytes_in": 0, "bytes_out": 0,
                       "packets": 0, "sessions": 0, "filtered": 0}
        self._update_stats()
        self._write_log("Session statistics reset.", "dim")

    # ─────────────────────────────────────────────────────────────────────────
    #  ACTIONS
    # ─────────────────────────────────────────────────────────────────────────
    def _on_start(self):
        # Validate ports
        try:
            lp = int(self._v_local_port.get())
            rp = int(self._v_remote_port.get())
            if not (0 <= lp <= 65535 and 1 <= rp <= 65535):
                raise ValueError
        except ValueError:
            messagebox.showerror("ORelay",
                "Invalid port number.\nLocal: 0–65535  |  Remote: 1–65535")
            return

        rh = self._v_remote_host.get().strip()
        if not rh:
            messagebox.showerror("ORelay", "Remote host is required.")
            return

        bind_addr = self._v_bind_addr.get().strip()

        try:
            throttle = int(self._v_throttle.get())
        except ValueError:
            throttle = 0

        try:
            buf_size = int(self._v_buf_size.get())
        except ValueError:
            buf_size = DEFAULT_BUF

        try:
            timeout = int(self._v_conn_timeout.get())
        except ValueError:
            timeout = DEFAULT_TIMEOUT

        flt = self._v_filter.get().strip()
        if flt:
            try:
                re.compile(flt)
            except re.error as e:
                messagebox.showerror("ORelay", f"Invalid filter regex:\n{e}")
                return

        # Stop old engine cleanly
        if self._engine.running:
            self._engine.stop()
            time.sleep(0.1)

        self._engine.set_throttle(throttle)
        self._engine.set_filter(flt)
        self._engine.set_buf_size(buf_size)
        self._engine.set_conn_timeout(timeout)

        self._write_log(
            f"Starting bridge  ◀  {bind_addr or '127.0.0.1'}:{lp}"
            f"  ↔  {rh}:{rp}"
            + (f"  [throttle: {_fmt_bps(throttle)}]" if throttle else "")
            + (f"  [filter: /{flt}/]"                 if flt      else "")
            + ("  [IPv6]"                              if self._v_ipv6.get() else ""),
            "head")

        self._engine.start(
            lp, rh, rp,
            bind_addr,
            self._v_multiclient.get(),
            self._v_hexdump.get(),
            self._v_proto_detect.get(),
            self._v_ipv6.get())

    def _on_stop(self):
        self._engine.stop()
        self._btn_start.config(state="normal")
        self._btn_stop.config(state="disabled")
        self._btn_pause.config(state="disabled", text="⏸")
        self._paused = False

    def _on_pause_toggle(self):
        if not self._engine.running:
            return
        self._paused = not self._paused
        self._engine.pause_toggle()
        if self._paused:
            self._btn_pause.config(text="▶")
        else:
            self._btn_pause.config(text="⏸")

    def _ping_test(self):
        rh = self._v_remote_host.get().strip()
        try:
            rp = int(self._v_remote_port.get())
        except ValueError:
            rp = 80
        if not rh:
            messagebox.showwarning("ORelay", "Enter a remote host first.")
            return
        try:
            wait = max(0.5, float(self._v_conn_timeout.get() or 3))
        except ValueError:
            wait = float(DEFAULT_TIMEOUT)
        self._ping_result.config(text="pinging…", fg=DM)
        self.update_idletasks()

        def _do():
            ok, ms = tcp_ping(rh, rp,
                              timeout=wait)
            def _upd():
                if ok:
                    self._ping_result.config(
                        text=f"✔ {ms:.0f} ms", fg=GR)
                    self._write_log(
                        f"Ping  {rh}:{rp}  ✔  {ms:.1f} ms", "ok")
                else:
                    self._ping_result.config(text="✗ unreachable", fg=RD)
                    self._write_log(
                        f"Ping  {rh}:{rp}  ✗  unreachable", "err")
            self.after(0, _upd)

        threading.Thread(target=_do, daemon=True).start()

    # ─────────────────────────────────────────────────────────────────────────
    #  OUTPUT DIRECTORY
    # ─────────────────────────────────────────────────────────────────────────
    def _choose_output_dir(self):
        OutputDirDialog(self, self._output_dir, self._set_output_dir)

    def _set_output_dir(self, path: str):
        self._output_dir = path
        self._out_dir_var.set(path)
        self._outdir_lbl.config(text=f"  ·  Output: {path}")
        self._write_log(f"Output directory set → {path}", "ok")
        try:
            os.makedirs(path, exist_ok=True)
        except Exception as e:
            self._write_log(f"Warning: could not create directory: {e}", "warn")

    def _ensure_output_dir(self) -> str:
        try:
            os.makedirs(self._output_dir, exist_ok=True)
        except Exception:
            pass
        return self._output_dir

    def _make_filename(self, ext: str, suffix: str = "") -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        d  = self._ensure_output_dir()
        return os.path.join(d, f"orelay_{ts}{suffix}.{ext}")

    # ─────────────────────────────────────────────────────────────────────────
    #  AUTO-SAVE
    # ─────────────────────────────────────────────────────────────────────────
    def _auto_save_session(self, session_dict: Dict):
        try:
            fn = self._make_filename("json", f"_sess{session_dict['session_id']}")
            out = {
                "meta": {
                    "tool":    TOOL_NAME, "version": VERSION,
                    "dev":     DEV,       "site":    SITE,
                    "saved":   datetime.now().isoformat(),
                    "platform":f"{platform.system()} {platform.release()}",
                },
                "session": session_dict,
            }
            with open(fn, "w", encoding="utf-8") as f:
                json.dump(out, f, indent=2)
            self._write_log(f"Auto-saved session #{session_dict['session_id']} → {fn}", "ok")
        except Exception as e:
            self._write_log(f"Auto-save failed: {e}", "warn")

    # ─────────────────────────────────────────────────────────────────────────
    #  EXPORT
    # ─────────────────────────────────────────────────────────────────────────
    def _export_txt(self):
        default = self._make_filename("txt")
        fn = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files","*.txt"),("All files","*.*")],
            initialfile=os.path.basename(default),
            initialdir=self._output_dir)
        if not fn:
            return
        content = self._log_area.get("1.0","end")
        with open(fn, "w", encoding="utf-8") as f:
            f.write(f"# ORelay {VERSION} — Traffic Log\n")
            f.write(f"# Exported: {datetime.now().isoformat()}\n")
            f.write(f"# Developer: {DEV} | {SITE}\n")
            f.write("─"*72 + "\n")
            f.write(content)
        self._write_log(f"Log exported → {fn}", "ok")

    def _export_json(self):
        default = self._make_filename("json")
        fn = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files","*.json"),("All files","*.*")],
            initialfile=os.path.basename(default),
            initialdir=self._output_dir)
        if not fn:
            return
        sessions = self._engine.get_sessions()
        out = {
            "meta": {
                "tool":      TOOL_NAME,  "version":  VERSION,
                "developer": DEV,        "site":     SITE,
                "codename":  CODENAME,
                "exported":  datetime.now().isoformat(),
                "platform":  f"{platform.system()} {platform.release()}",
            },
            "stats":    self._stats,
            "sessions": sessions,
        }
        with open(fn, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
        self._write_log(f"Sessions exported (JSON) → {fn}", "ok")

    def _export_csv(self):
        default = self._make_filename("csv")
        fn = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files","*.csv"),("All files","*.*")],
            initialfile=os.path.basename(default),
            initialdir=self._output_dir)
        if not fn:
            return
        sessions = self._engine.get_sessions()
        if not sessions:
            self._write_log("No session data to export.", "warn")
            return
        fieldnames = list(sessions[0].keys())
        with open(fn, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sessions)
        self._write_log(f"Sessions exported (CSV) → {fn}", "ok")

    def _export_html(self):
        sessions = self._engine.get_sessions()
        if not sessions:
            self._write_log("No session data to export.", "warn")
            return
        fn = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("HTML report","*.html"),("All files","*.*")],
            initialfile=os.path.basename(self._make_filename("html")),
            initialdir=self._output_dir)
        if not fn:
            return
        with open(fn, "w", encoding="utf-8") as f:
            f.write(sessions_page(sessions))
        self._write_log(f"Report exported (HTML) → {fn}", "ok")

    def _export_hex(self):
        default = self._make_filename("hex")
        fn = filedialog.asksaveasfilename(
            defaultextension=".hex",
            filetypes=[("Hex dump","*.hex"),("All files","*.*")],
            initialfile=os.path.basename(default),
            initialdir=self._output_dir)
        if not fn:
            return
        packets = self._engine.get_all_packets()
        if not packets:
            self._write_log("No packet data to export.", "warn")
            return
        with open(fn, "w", encoding="utf-8") as f:
            f.write(f"# ORelay {VERSION} — Raw Hex Dump\n")
            f.write(f"# Exported: {datetime.now().isoformat()}\n\n")
            for pkt in packets:
                ts  = datetime.fromtimestamp(pkt["ts"]).strftime("%H:%M:%S.%f")[:-3]
                raw = bytes.fromhex(pkt["data"])
                f.write(f"\n── {pkt['direction']}  [{pkt['length']:,} bytes]  {ts} ──\n")
                for i in range(0, len(raw), 16):
                    chunk = raw[i:i+16]
                    addr  = f"{i:06x}  "
                    hex_  = " ".join(f"{b:02x}" for b in chunk)
                    asc   = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
                    f.write(f"{addr}{hex_:<47}  {asc}\n")
        self._write_log(f"Hex dump exported → {fn}", "ok")

    # ─────────────────────────────────────────────────────────────────────────
    #  CLIPBOARD
    # ─────────────────────────────────────────────────────────────────────────
    def _copy_log(self):
        content = self._log_area.get("1.0","end")
        self.clipboard_clear()
        self.clipboard_append(content)
        self._write_log("Traffic log copied to clipboard.", "ok")

    def _copy_hex(self):
        content = self._hex_area.get("1.0","end")
        self.clipboard_clear()
        self.clipboard_append(content)
        self._write_log("Hex inspector content copied to clipboard.", "ok")

    # ─────────────────────────────────────────────────────────────────────────
    #  CLEAR
    # ─────────────────────────────────────────────────────────────────────────
    def _clear_log(self):
        self._log_area.config(state="normal")
        self._log_area.delete("1.0","end")
        self._log_area.config(state="disabled")
        self._hex_area.config(state="normal")
        self._hex_area.delete("1.0","end")
        self._hex_area.config(state="disabled")
        self._log_buffer.clear()

    # ─────────────────────────────────────────────────────────────────────────
    #  SESSIONS TABLE
    # ─────────────────────────────────────────────────────────────────────────
    def _on_session_dbl_click(self, event):
        item = self._sess_tree.identify_row(event.y)
        if not item:
            return
        try:
            sid = int(item)
        except ValueError:
            return
        sess = self._engine.get_session_by_id(sid)
        if sess:
            SessionDetailDialog(self, sess)

    def _sort_sessions(self, col: str):
        items = [(_sort_key(self._sess_tree.set(k, col)), k)
                 for k in self._sess_tree.get_children("")]
        rev = (self._sess_sort_col == col and not self._sess_sort_rev)
        self._sess_sort_col = col
        self._sess_sort_rev = rev
        items.sort(key=lambda x: x[0], reverse=rev)
        for idx, (_, k) in enumerate(items):
            self._sess_tree.move(k, "", idx)

    def _refresh_sessions(self):
        sessions = self._engine.get_sessions()
        for s in sessions:
            sid_str = str(s["session_id"])
            status  = "ACTIVE" if s["active"] else "CLOSED"
            tag     = "active" if s["active"] else "closed"
            try:
                self._sess_tree.item(sid_str,
                    values=(s["session_id"],
                            s.get("protocol","?"),
                            s["local"], s["remote"],
                            s["duration_s"],
                            _fmt_bytes(s["bytes_in"]),
                            _fmt_bytes(s["bytes_out"]),
                            s["packets"],
                            _fmt_bps(s.get("peak_in_bps",0)),
                            _fmt_bps(s.get("peak_out_bps",0)),
                            status),
                    tags=(tag,))
            except Exception:
                pass

    # ─────────────────────────────────────────────────────────────────────────
    #  SEARCH
    # ─────────────────────────────────────────────────────────────────────────
    def _focus_search(self):
        self._nb.select(3)     # SEARCH tab index
        self._search_entry.focus_set()

    def _clear_search(self):
        self._search_var.set("")
        self._search_results.config(state="normal")
        self._search_results.delete("1.0","end")
        self._search_results.config(state="disabled")

    def _do_search(self):
        term = self._search_var.get().strip()
        self._search_results.config(state="normal")
        self._search_results.delete("1.0","end")

        if not term:
            self._search_results.insert("end",
                "Enter a keyword or regex and press Search.\n", "info")
            self._search_results.config(state="disabled")
            return

        flags = 0 if self._v_case_sensitive.get() else re.IGNORECASE
        try:
            if self._v_use_regex.get():
                pattern = re.compile(term, flags)
            else:
                pattern = re.compile(re.escape(term), flags)
        except re.error as e:
            self._search_results.insert("end", f"Invalid regex: {e}\n", "info")
            self._search_results.config(state="disabled")
            return

        matches = 0
        for line in self._log_buffer:
            if pattern.search(line):
                parts = pattern.split(line)
                found = pattern.findall(line)
                for i, part in enumerate(parts):
                    self._search_results.insert("end", part, "line")
                    if i < len(found):
                        self._search_results.insert("end", found[i], "match")
                self._search_results.insert("end", "\n")
                matches += 1

        if matches == 0:
            self._search_results.insert("end",
                f'No results for "{term}" in {len(self._log_buffer)} log lines.\n',
                "info")
        else:
            self._search_results.insert("end",
                f"\n── {matches} line(s) matched ──\n", "info")

        self._search_results.config(state="disabled")
        self._search_results.see("end")

    # ─────────────────────────────────────────────────────────────────────────
    #  HELP
    # ─────────────────────────────────────────────────────────────────────────
    def _show_help(self):
        HelpWindow(self)

    # ─────────────────────────────────────────────────────────────────────────
    #  CLOSE
    # ─────────────────────────────────────────────────────────────────────────
    def on_close(self):
        if self._engine.running:
            self._engine.stop()
        self.after(200, self.destroy)
