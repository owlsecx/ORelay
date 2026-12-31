

from .constants import HALF_CLOSED_WAIT
from .deps import Dict, List, Optional, Tuple, queue, re, select, socket, threading, time
from .constants import DEFAULT_BUF, DEFAULT_TIMEOUT, HEX_MAX_BYTES
from .session import Session, _fmt_bytes

# ══════════════════════════════════════════════════════════════════════════════
#  TOKEN-BUCKET THROTTLE
# ══════════════════════════════════════════════════════════════════════════════

class TokenBucket:
    """Thread-safe token-bucket rate limiter."""
    def __init__(self, rate_bps: int):
        self._rate  = rate_bps          # bytes/sec; 0 = unlimited
        self._tokens= float(rate_bps)
        self._last  = time.monotonic()
        self._lock  = threading.Lock()

    def consume(self, nbytes: int):
        if self._rate <= 0:
            return
        with self._lock:
            now    = time.monotonic()
            added  = (now - self._last) * self._rate
            self._tokens = min(self._rate, self._tokens + added)
            self._last   = now
            if self._tokens < nbytes:
                sleep_t = (nbytes - self._tokens) / self._rate
                time.sleep(sleep_t)
                self._tokens = 0
                self._last   = time.monotonic()   # the pause is already paid for
            else:
                self._tokens -= nbytes


# ══════════════════════════════════════════════════════════════════════════════
#  BRIDGE ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class BridgeEngine:
    def __init__(self, event_queue: queue.Queue):
        self.eq              = event_queue
        self.running         = False
        self._paused         = False
        self._server_sock: Optional[socket.socket] = None
        self._sessions: List[Session] = []
        self._sid_counter    = 0
        self._lock           = threading.Lock()
        self.throttle_bps    = 0
        self.filter_regex    = ""
        self._regex_obj: Optional[re.Pattern] = None
        self.buf_size        = DEFAULT_BUF
        self.conn_timeout    = DEFAULT_TIMEOUT
        self._run            = None      # changes with every start

    # ── events ───────────────────────────────────────────────────────────────
    def _emit(self, etype: str, **kw):
        self.eq.put({"type": etype, "ts": time.time(), **kw})

    # ── configuration ────────────────────────────────────────────────────────
    def set_throttle(self, bps: int):
        self.throttle_bps = max(0, bps)

    def set_filter(self, pattern: str):
        self.filter_regex = pattern
        if pattern:
            try:
                self._regex_obj = re.compile(pattern, re.IGNORECASE)
            except re.error:
                self._regex_obj = None
        else:
            self._regex_obj = None

    def set_buf_size(self, size: int):
        self.buf_size = max(512, min(size, 4_194_304))

    def set_conn_timeout(self, sec: int):
        self.conn_timeout = max(1, sec)

    # ── start / stop / pause ─────────────────────────────────────────────────
    def start(self, local_port: int, remote_host: str, remote_port: int,
              bind_addr: str, multi_client: bool, hex_dump: bool,
              proto_detect: bool, use_ipv6: bool):
        if self.running:
            self._emit("log", msg="Bridge already running.", tag="warn")
            return
        self.running  = True
        self._paused  = False
        self._run     = run = object()
        t = threading.Thread(
            target=self._serve,
            args=(run, local_port, remote_host, remote_port, bind_addr,
                  multi_client, hex_dump, proto_detect, use_ipv6),
            daemon=True, name="ORelay-Serve")
        t.start()

    def _is_on(self, run) -> bool:
        return self.running and self._run is run

    def _finished(self, run):
        """A single-client bridge ends with its client."""
        if self._is_on(run):
            self.running = False
            self._emit("status", state="stopped")

    def stop(self):
        self.running = False
        if self._server_sock:
            try:
                self._server_sock.close()
            except Exception:
                pass
            self._server_sock = None
        self._emit("log",  msg="Bridge halted by operator.", tag="warn")
        self._emit("status", state="stopped")

    def pause_toggle(self):
        self._paused = not self._paused
        state = "paused" if self._paused else "resumed"
        self._emit("log", msg=f"Relay {state}.", tag="warn")
        self._emit("status",
                   state="paused" if self._paused else "listening",
                   port=getattr(self, "_bound_port", 0))

    # ── server loop ──────────────────────────────────────────────────────────
    def _serve(self, run, local_port, remote_host, remote_port, bind_addr,
               multi_client, hex_dump, proto_detect, use_ipv6):
        family = socket.AF_INET6 if use_ipv6 else socket.AF_INET
        try:
            srv = socket.socket(family, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if use_ipv6 and hasattr(socket, "IPV6_V6ONLY"):
                srv.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
            # Hardened default: bind to loopback unless the user explicitly asks
            # for another address. Prevents accidentally exposing the relay on
            # every interface. Type 0.0.0.0 in the Bind field to listen on all.
            listen_host = bind_addr if bind_addr else ("::1" if use_ipv6 else "127.0.0.1")
            srv.bind((listen_host, local_port))
            srv.listen(64 if multi_client else 1)
            srv.settimeout(1.0)
            self._server_sock = srv
            actual_port = srv.getsockname()[1]
            self._bound_port  = actual_port
            proto_str = "IPv6" if use_ipv6 else "IPv4"
            self._emit("log",
                       msg=(f"Listener active [{proto_str}]  ▶  "
                            f"{listen_host}:{actual_port}  ↔  "
                            f"{remote_host}:{remote_port}"),
                       tag="ok")
            self._emit("status", state="listening", port=actual_port)
        except OSError as e:
            self._emit("log", msg=f"Bind error: {e}", tag="err")
            self._emit("status", state="error")
            self.running = False
            return

        while self._is_on(run):
            # pause gate
            if self._paused:
                time.sleep(0.1)
                continue
            try:
                client_sock, client_addr = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            self._emit("log",
                       msg=f"Client connected  ◀  {client_addr[0]}:{client_addr[1]}",
                       tag="ok")

            # connect to remote
            remote_sock = self._connect_remote(remote_host, remote_port)
            if remote_sock is None:
                client_sock.close()
                if not multi_client:
                    srv.close()
                    self._finished(run)
                    break
                continue

            self._emit("log",
                       msg=f"Tunnel established  ▶  {remote_host}:{remote_port}",
                       tag="ok")

            with self._lock:
                self._sid_counter += 1
                sid = self._sid_counter
            sess = Session(sid, client_addr, (remote_host, remote_port),
                           remote_port)
            with self._lock:
                self._sessions.append(sess)

            self._emit("session_open", session=sess.summary())

            t = threading.Thread(
                target=self._relay,
                args=(run, client_sock, remote_sock, sess,
                      hex_dump, proto_detect, multi_client),
                daemon=True, name=f"ORelay-Sess-{sid}")
            t.start()

            if not multi_client:
                break

        try:
            srv.close()
        except Exception:
            pass

    # ── connect remote ───────────────────────────────────────────────────────
    def _connect_remote(self, host, port) -> Optional[socket.socket]:
        try:                        # IPv4 or IPv6, whatever the target has
            rmt = socket.create_connection((host, port), self.conn_timeout)
            rmt.settimeout(None)
            return rmt
        except Exception as e:
            self._emit("log", msg=f"Remote connect failed: {e}", tag="err")
            return None

    # ── relay loop ───────────────────────────────────────────────────────────
    def _relay(self, run, client_sock: socket.socket, remote_sock: socket.socket,
               sess: Session, hex_dump: bool, proto_detect: bool,
               multi_client: bool):
        bucket = TokenBucket(self.throttle_bps)
        socks  = [client_sock, remote_sock]
        # with a limit, take at most half a second of data at once
        last   = time.monotonic()
        chunk  = (max(1, min(self.buf_size, self.throttle_bps // 2))
                  if self.throttle_bps else self.buf_size)

        try:
            while self._is_on(run) and sess.active:
                # pause gate
                if self._paused:
                    time.sleep(0.05)
                    continue

                try:
                    readable, _, exceptional = select.select(socks, [], socks, 1.0)
                except Exception:
                    break

                # one side is done and the other has gone silent
                if readable:
                    last = time.monotonic()
                elif len(socks) == 1 and time.monotonic() - last > HALF_CLOSED_WAIT:
                    break

                # exception on a socket
                for s in exceptional:
                    sess.active = False
                    break

                for s in readable:
                    if not sess.active:
                        break
                    try:
                        data = s.recv(chunk)
                    except Exception:
                        sess.active = False
                        break

                    is_client = (s is client_sock)
                    if not data:
                        # this side has finished sending: pass that on and
                        # keep relaying until the other side is done too
                        socks.remove(s)
                        if not socks:
                            sess.active = False
                            break
                        try:
                            (remote_sock if is_client else client_sock).shutdown(socket.SHUT_WR)
                        except OSError:
                            sess.active = False
                            break
                        continue

                    direction  = "→ remote" if is_client else "← client"
                    tag_dir    = "out"      if is_client else "in"
                    dest       = remote_sock if is_client else client_sock

                    # Protocol detection (first packet per direction)
                    if proto_detect:
                        if is_client and sess._first_client:
                            sess._first_client = False
                            if sess.detect_protocol(data, True):
                                self._emit("log",
                                           msg=f"Protocol detected: {sess.protocol}",
                                           tag="proto",
                                           proto=sess.protocol,
                                           proto_color=sess.proto_color)
                                self._emit("proto_update",
                                           sid=sess.sid,
                                           proto=sess.protocol)
                        elif not is_client and sess._first_server:
                            sess._first_server = False
                            if sess.protocol == "UNKNOWN":
                                if sess.detect_protocol(data, False):
                                    self._emit("log",
                                               msg=f"Protocol detected (srv→): {sess.protocol}",
                                               tag="proto",
                                               proto=sess.protocol,
                                               proto_color=sess.proto_color)
                                    self._emit("proto_update",
                                               sid=sess.sid,
                                               proto=sess.protocol)

                    # Throttle (token-bucket)
                    bucket.consume(len(data))

                    # Forward
                    try:
                        dest.sendall(data)
                    except Exception:
                        sess.active = False
                        break

                    # Accounting
                    if is_client:
                        sess.bytes_out += len(data)
                        sess.update_speed(len(data), "out")
                    else:
                        sess.bytes_in  += len(data)
                        sess.update_speed(len(data), "in")

                    # Filter
                    passes_filter = True
                    if self._regex_obj:
                        try:
                            passes_filter = bool(
                                self._regex_obj.search(
                                    data.decode("utf-8", errors="replace")))
                        except Exception:
                            passes_filter = False

                    pkt = {
                        "ts":        time.time(),
                        "direction": direction,
                        "length":    len(data),
                        "data":      (data[:HEX_MAX_BYTES].hex()
                                      if len(data) <= HEX_MAX_BYTES
                                      else data[:HEX_MAX_BYTES].hex()),
                        "filtered":  not passes_filter,
                    }
                    with sess._lock:
                        sess.packets.append(pkt)

                    self._emit("packet",
                               direction=direction,
                               tag=tag_dir,
                               length=len(data),
                               data=data[:HEX_MAX_BYTES],
                               hex_dump=hex_dump and passes_filter,
                               bytes_in=sess.bytes_in,
                               bytes_out=sess.bytes_out,
                               session_id=sess.sid,
                               cur_in_bps=sess.cur_in_bps,
                               cur_out_bps=sess.cur_out_bps,
                               filtered=not passes_filter)

        finally:
            sess.active   = False
            sess.end_time = time.time()
            for s in (client_sock, remote_sock):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    s.close()
                except Exception:
                    pass

            summary = sess.summary()
            self._emit("session_close", session=summary)
            self._emit("log",
                       msg=(f"Session #{sess.sid} closed  "
                            f"[{_fmt_bytes(sess.bytes_in)} ↓  "
                            f"{_fmt_bytes(sess.bytes_out)} ↑  "
                            f"{sess.duration():.1f}s  {sess.protocol}]"),
                       tag="dim")
            if not multi_client:
                self._finished(run)

    # ── data access ──────────────────────────────────────────────────────────
    def get_sessions(self) -> List[Dict]:
        with self._lock:
            return [s.summary() for s in self._sessions]

    def get_session_by_id(self, sid: int) -> Optional[Session]:
        with self._lock:
            for s in self._sessions:
                if s.sid == sid:
                    return s
        return None

    def get_session_packets(self, sid: int) -> List[Dict]:
        with self._lock:
            for s in self._sessions:
                if s.sid == sid:
                    with s._lock:
                        return list(s.packets)
        return []

    def get_all_packets(self) -> List[Dict]:
        with self._lock:
            result = []
            for s in self._sessions:
                with s._lock:
                    result.extend(s.packets)
        return result

    def get_live_bps(self) -> Tuple[float, float]:
        """Returns (total_in_bps, total_out_bps) across active sessions."""
        t_in = t_out = 0.0
        with self._lock:
            for s in self._sessions:
                if s.active:
                    t_in  += s.cur_in_bps
                    t_out += s.cur_out_bps
        return t_in, t_out

    def active_count(self) -> int:
        with self._lock:
            return sum(1 for s in self._sessions if s.active)


# ══════════════════════════════════════════════════════════════════════════════
#  PING / REACHABILITY TEST
# ══════════════════════════════════════════════════════════════════════════════

def tcp_ping(host: str, port: int, timeout: float = 3.0) -> Tuple[bool, float]:
    """Returns (reachable, latency_ms)."""
    t0 = time.monotonic()
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s.close()
        return True, (time.monotonic() - t0) * 1000
    except Exception:
        return False, 0.0
