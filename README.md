<h1 align="center">🦉 ORelay</h1>

<p align="center"><b>TCP Socket Bridge & Relay Suite</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Category-ONet-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/OwlSec-Toolkit-0a0a0a?style=flat-square&labelColor=b30000" alt="OwlSec Toolkit"/>
  <img src="https://img.shields.io/badge/Version-2.0.0-0a0a0a?style=flat-square&labelColor=b30000"/>
</p>

<p align="center">
  <a href="https://github.com/owlsecx/ORelay/releases/tag/v2.0.0"><b>⬇️ Download v2.0.0</b></a> ·
  <a href="https://owlsec.org"><b>owlsec.org</b></a>
</p>

---

> ⚠️ **AUTHORISED USE ONLY** — Use only on systems you own or have explicit written permission to test. Unauthorised use is illegal.

## 📌 Overview

ORelay is a TCP socket bridge and relay suite. It provides a bidirectional TCP relay with port forwarding, multi-client and single-shot modes, and IPv4/IPv6 dual-stack support. It includes live traffic inspection, session logging and protocol detection.

---

## ✨ Features

- Bidirectional TCP relay (socat-style) with a configurable bind address and port
- Multi-client listener and single-shot modes with IPv4/IPv6 dual-stack support
- Live packet hex/ASCII inspection with regex and keyword filtering
- Per-session byte counters and a live bandwidth (BPS) meter with throttling
- Session log export in TXT, JSON, CSV, HEX and HTML formats
- Protocol detection (HTTP, SSH, TLS, FTP, MySQL, Redis and more)

---

## ⚙️ Requirements

- **Linux** with a desktop session (GUI); `--version` and `--self-test` need no display
- **Python 3.8+** with `tkinter` (on some distributions install the `python3-tk` package); no pip dependencies

## 📥 Install

```bash
git clone https://github.com/owlsecx/ORelay.git
cd ORelay
pip install .          # installs the `ORelay` command
# or run it without installing:
python3 -m orelay
```

## 🚀 Usage

```bash
ORelay                       # launch the GUI
ORelay --self-test           # headless offline self-test
ORelay --version

# without installing:
python3 -m orelay --help
```

## 🗂️ Project layout

A Python package (`orelay/`): `constants`, `deps`, `dialogs`, `engine`, `entry_point`, `gui`, `htmlkit`, `report`, `session`.

---

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/ORelay/issues). Pull requests are welcome.

---

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

🔗 [owlsec.org](https://owlsec.org)

---

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC

Released under the [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
