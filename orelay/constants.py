

from .deps import Dict, List, Tuple, platform

# ─── DPI AWARENESS (Windows) ─────────────────────────────────────────────────
if platform.system() == "Windows":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

# ─── PALETTE ──────────────────────────────────────────────────────────────────
BG      = "#0d1117"
SB      = "#161b22"
SB2     = "#1c2128"
SB3     = "#21262d"
BORDER  = "#30363d"
BORDER2 = "#21262d"
CY      = "#39c5cf"
MG      = "#c678dd"
GR      = "#3fb950"
RD      = "#f85149"
YL      = "#e3b341"
OR      = "#d29922"
DM      = "#8b949e"
WH      = "#e6edf3"
BL      = "#388bfd"
PK      = "#f78166"
TEAL    = "#56d364"
PURPLE  = "#bc8cff"
LIME    = "#7ee787"
ROSE    = "#ff7b72"
SKY     = "#79c0ff"
GOLD    = "#ffa657"

# ─── TYPOGRAPHY ───────────────────────────────────────────────────────────────
_MONO   = "Consolas"
FONT_MONO    = (_MONO, 10)
FONT_MONO_S  = (_MONO, 9)
FONT_MONO_XS = (_MONO, 8)
FONT_TITLE   = (_MONO, 18, "bold")
FONT_LABEL   = (_MONO, 10)
FONT_BOLD    = (_MONO, 10, "bold")
FONT_SMALL   = (_MONO, 8)
FONT_LARGE   = (_MONO, 13, "bold")
FONT_HERO    = (_MONO, 22, "bold")

# ─── METADATA ─────────────────────────────────────────────────────────────────
TOOL_NAME = "ORelay"
VERSION   = "v1.0"
DEV       = "khaled.s.haddad"
SITE      = "owlsec.org"
YEAR      = "2026"
CODENAME  = "NIGHTWATCH"

ASCII_OWL = """\
   /\\___/\\
  ( ◉   ◉ )
  (  =^=  )
   )     (
  (_______)"""

BANNER = f"""
╔══════════════════════════════════════════════════╗
║  ORelay {VERSION} — TCP Socket Bridge & Relay     ║
║  {DEV} · {SITE} · {YEAR}            ║
║  Codename: {CODENAME}                             ║
╚══════════════════════════════════════════════════╝
"""

# ─── PROTOCOL SIGNATURES ──────────────────────────────────────────────────────
PROTOCOL_SIGS: List[Tuple[bytes, str, str]] = [
    # SSH
    (b"SSH-",           "SSH",     PURPLE),
    # HTTP
    (b"HTTP/",          "HTTP",    CY),
    (b"GET ",           "HTTP",    CY),
    (b"POST ",          "HTTP",    CY),
    (b"HEAD ",          "HTTP",    CY),
    (b"PUT ",           "HTTP",    CY),
    (b"DELETE ",        "HTTP",    CY),
    (b"OPTIONS ",       "HTTP",    CY),
    (b"PATCH ",         "HTTP",    CY),
    (b"CONNECT ",       "HTTP",    CY),
    # TLS / SSL
    (b"\x16\x03\x00",  "TLS 1.0", YL),
    (b"\x16\x03\x01",  "TLS 1.0", YL),
    (b"\x16\x03\x02",  "TLS 1.1", YL),
    (b"\x16\x03\x03",  "TLS 1.2", YL),
    (b"\x16\x03\x04",  "TLS 1.3", YL),
    (b"\x15\x03",      "TLS",     YL),
    (b"\x14\x03",      "TLS",     YL),
    # FTP
    (b"220 ",           "FTP",     PK),
    (b"220-",           "FTP",     PK),
    (b"230 ",           "FTP",     PK),
    # SMTP / ESMTP
    (b"EHLO",           "SMTP",    OR),
    (b"HELO",           "SMTP",    OR),
    (b"MAIL ",          "SMTP",    OR),
    (b"220 ",           "SMTP",    OR),
    # IMAP
    (b"* OK ",          "IMAP",    GOLD),
    # POP3
    (b"+OK",            "POP3",    GOLD),
    # MySQL
    (b"\x4a\x00\x00",  "MySQL",   LIME),
    (b"\x00\x00\x00\x0a","MySQL", LIME),
    # Redis
    (b"+PONG",          "Redis",   ROSE),
    (b"-ERR",           "Redis",   ROSE),
    (b"*",              "Redis",   ROSE),  # RESP protocol
    # MQTT
    (b"\x10",           "MQTT",    TEAL),
    (b"\x20",           "MQTT",    TEAL),
    # VNC / RFB
    (b"RFB ",           "VNC",     MG),
    # Telnet
    (b"\xff\xfb",       "TELNET",  DM),
    (b"\xff\xfd",       "TELNET",  DM),
    (b"\xff\xfe",       "TELNET",  DM),
    (b"\xff\xfc",       "TELNET",  DM),
    # SMB
    (b"\xff\x53\x4d\x42","SMB",   SKY),
    (b"\xfeSMB",        "SMB2",   SKY),
    # RDP
    (b"\x03\x00",       "RDP",    BL),
    # MongoDB
    (b"\x3a\x00\x00\x00","MongoDB",GR),
    # Socks5
    (b"\x05\x01",       "SOCKS5", PURPLE),
    (b"\x05\x02",       "SOCKS5", PURPLE),
    # DNS (over TCP)
    (b"\x00\x1d",       "DNS",    BL),
    # LDAP
    (b"0\x84",          "LDAP",   SKY),
    # Custom / raw
    (b"\x00\x00\x00\x00","RAW",   BORDER),
]

# ─── PORT → PROTOCOL fallback ─────────────────────────────────────────────────
PORT_PROTO: Dict[int, Tuple[str, str]] = {
    21:   ("FTP",    PK),    22:   ("SSH",    PURPLE),
    23:   ("TELNET", DM),    25:   ("SMTP",   OR),
    53:   ("DNS",    BL),    80:   ("HTTP",   CY),
    110:  ("POP3",   GOLD),  143:  ("IMAP",   GOLD),
    389:  ("LDAP",   SKY),   443:  ("HTTPS",  YL),
    445:  ("SMB",    SKY),   587:  ("SMTP",   OR),
    993:  ("IMAPS",  GOLD),  995:  ("POP3S",  GOLD),
    1080: ("SOCKS",  PURPLE),1194: ("OpenVPN",GR),
    1433: ("MSSQL", SKY),   1521: ("Oracle", OR),
    3306: ("MySQL",  LIME),  3389: ("RDP",    BL),
    4444: ("Shell",  RD),    5432: ("PgSQL",  BL),
    5900: ("VNC",    MG),    6379: ("Redis",  ROSE),
    6443: ("K8s",   TEAL),  8080: ("HTTP",   CY),
    8443: ("HTTPS",  YL),   8888: ("Proxy",  DM),
    9200: ("ES",    GOLD),  27017:("MongoDB",GR),
}

MAX_LOG_LINES   = 20_000
MAX_LOG_TRIM    = 10_000
HEX_MAX_BYTES   = 65536
DEFAULT_BUF     = 65536
DEFAULT_TIMEOUT = 10
