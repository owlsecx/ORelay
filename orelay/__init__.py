#!/usr/bin/env python3
# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║                                                                              ║
# ║    ██████╗ ██████╗ ███████╗██╗      █████╗ ██╗   ██╗                        ║
# ║   ██╔═══██╗██╔══██╗██╔════╝██║     ██╔══██╗╚██╗ ██╔╝                        ║
# ║   ██║   ██║██████╔╝█████╗  ██║     ███████║ ╚████╔╝                         ║
# ║   ██║   ██║██╔══██╗██╔══╝  ██║     ██╔══██║  ╚██╔╝                          ║
# ║   ╚██████╔╝██║  ██║███████╗███████╗██║  ██║   ██║                           ║
# ║    ╚═════╝ ╚═╝  ╚═╝╚══════╝╚══════╝╚═╝  ╚═╝   ╚═╝                           ║
# ║                                                                              ║
# ║   Tool     : ORelay — TCP Socket Bridge & Relay Suite                       ║
# ║   Category : ONetwork / Traffic Relay                                       ║
# ║   Purpose  : Bidirectional TCP bridge, port forwarding,                     ║
# ║              traffic inspection, multi-client relay,                        ║
# ║              packet capture, protocol analysis                              ║
# ║   Developer: khaled.s.haddad                                                ║
# ║   Website  : owlsec.org                                                     ║
# ║   Version  : v1.0                                                           ║
# ║   Codename : NIGHTWATCH                                                     ║
# ║   Year     : 2026                                                           ║
# ║                                                                              ║
# ║   Features : Bidirectional TCP relay (socat-style)                          ║
# ║              Multi-client listener / single-shot mode                      ║
# ║              IPv4 & IPv6 dual-stack support                                ║
# ║              Configurable bind address + port                              ║
# ║              Live packet hex dump + ASCII inspector                        ║
# ║              Per-session byte counters + live BPS meter                   ║
# ║              Auto-save session logs on close                               ║
# ║              Session log export (TXT / JSON / PCAP-lite / CSV)            ║
# ║              Custom output directory picker with presets                   ║
# ║              Connection history timeline                                   ║
# ║              Regex traffic filter & keyword search                        ║
# ║              Bandwidth throttle limiter (token-bucket)                    ║
# ║              Configurable recv buffer & connection timeout                ║
# ║              Protocol detection (HTTP, SSH, TLS, FTP, MySQL, Redis…)     ║
# ║              Pause / Resume relay per session                             ║
# ║              Auto-reconnect on remote drop                                ║
# ║              Session detail popup on double-click                        ║
# ║              Ping / reachability test before bridging                    ║
# ║              Live BPS indicator in status bar                            ║
# ║              Copy log / hex to clipboard                                 ║
# ║              Stats reset per run                                         ║
# ║              Tabbed help window (Overview / Options / Keys / Export)     ║
# ║              Dark OWLSec terminal theme                                  ║
# ║                                                                              ║
# ║   Requires : tkinter (stdlib), socket, threading, select                    ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

from .entry_point import main_guard as main
