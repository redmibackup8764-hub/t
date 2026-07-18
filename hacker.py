#!/usr/bin/env python3
"""
hacker.py — Hollywood-style "hacker terminal" simulation.

100% OFFLINE, 100% FAKE. This is pure eye-candy / entertainment.
There is NO real network access, NO scanning, NO exploitation, NO
password cracking — every "IP", "key", "packet count" and "server
location" you see is randomly generated on the spot with Python's
`random` module. Nothing here touches the internet or your system
in any meaningful way.

Run it with:
    python hacker.py

Controls:
    q / ESC   quit
    space     pause / resume animations
    m         toggle matrix rain
    b         trigger a random "boot sequence" overlay
    r         re-roll all fake data
    +/-       speed up / slow down
    F11       toggle fullscreen (terminal-emulator dependent)

Requires only the Python standard library (curses ships on
Linux/macOS; on Windows use `pip install windows-curses`).
"""

import curses
import random
import string
import time
import datetime
import math

# --------------------------------------------------------------------------- #
#  Fake-data generators
#  Every function here just returns random junk that *looks* technical.
#  None of it is real, none of it is derived from your actual machine.
# --------------------------------------------------------------------------- #

HEX = "0123456789ABCDEF"

# A pool of made-up city/country labels for the "server map".
FAKE_LOCATIONS = [
    "Reykjavik, IS", "Zurich, CH", "Singapore, SG", "Tokyo, JP",
    "Frankfurt, DE", "Ashburn, US", "Amsterdam, NL", "Sao Paulo, BR",
    "Mumbai, IN", "Dubai, AE", "Sydney, AU", "Toronto, CA",
    "Oslo, NO", "Seoul, KR", "Cape Town, ZA", "Warsaw, PL",
]

# Cosmetic log-line fragments — deliberately generic and harmless.
LOG_VERBS = [
    "handshake", "keepalive", "sync", "heartbeat", "flush", "rekey",
    "checkpoint", "snapshot", "reindex", "compact", "vacuum", "rotate",
]
LOG_SUBJECTS = [
    "node", "shard", "buffer", "cache", "session", "tunnel",
    "channel", "queue", "worker", "daemon", "socket", "stream",
]
LOG_LEVELS = ["INFO", "INFO", "INFO", "WARN", "DEBUG", "TRACE", "OK"]

# Fake ASCII banner shown in the header panel.
ASCII_ART = [
    "  ___  ____  _   _ _____ ____  __  __  ",
    " / _ \\|  _ \\| \\ | | ____|  _ \\|  \\/  | ",
    "| | | | |_) |  \\| |  _| | |_) | |\\/| | ",
    "| |_| |  __/| |\\  | |___|  _ <| |  | | ",
    " \\___/|_|   |_| \\_|_____|_| \\_\\_|  |_| ",
]

# Boot-sequence lines that scroll during the fake "initialize" overlay.
BOOT_STEPS = [
    "Initializing System...",
    "Connecting...",
    "Loading AI Core...",
    "Decrypting Database...",
    "Bypassing Firewall...",
    "Synchronizing Satellites...",
    "Access Granted",
    "Upload Complete",
]


def rand_hex(n):
    """Return a random uppercase hex string of length n (cosmetic only)."""
    return "".join(random.choice(HEX) for _ in range(n))


def rand_ip():
    """A random, made-up IPv4-looking string. Not connected to anything."""
    return ".".join(str(random.randint(1, 254)) for _ in range(4))


def rand_key():
    """A fake 'encryption key' — just grouped random hex, decorative only."""
    return "-".join(rand_hex(4) for _ in range(6))


def rand_binary(n):
    """A random binary stream of length n."""
    return "".join(random.choice("01") for _ in range(n))


def rand_log():
    """One decorative log line with a fake timestamp and level."""
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    lvl = random.choice(LOG_LEVELS)
    verb = random.choice(LOG_VERBS)
    subj = random.choice(LOG_SUBJECTS)
    ident = rand_hex(4)
    return f"[{ts}] {lvl:<5} {subj}#{ident} {verb} ok"


# --------------------------------------------------------------------------- #
#  Matrix digital-rain background
# --------------------------------------------------------------------------- #

class MatrixRain:
    """Classic falling-characters effect drawn column by column."""

    GLYPHS = string.ascii_letters + string.digits + "アイウエオカキクケコ<>*/\\|#$%&"

    def __init__(self, height, width):
        self.resize(height, width)

    def resize(self, height, width):
        self.h = max(1, height)
        self.w = max(1, width)
        # Each column has an independent "head" position and fall speed.
        self.drops = [random.randint(-self.h, 0) for _ in range(self.w)]
        self.speed = [random.uniform(0.3, 1.0) for _ in range(self.w)]
        self._acc = [0.0] * self.w

    def step_and_draw(self, win, color_head, color_tail):
        for x in range(self.w):
            self._acc[x] += self.speed[x]
            if self._acc[x] < 1.0:
                continue
            self._acc[x] = 0.0
            self.drops[x] += 1
            head = self.drops[x]
            # Draw a short bright head with a dimmer trailing tail.
            for i in range(6):
                y = head - i
                if 0 <= y < self.h:
                    ch = random.choice(self.GLYPHS)
                    attr = color_head if i == 0 else color_tail
                    try:
                        win.addstr(y, x, ch, attr)
                    except curses.error:
                        pass  # bottom-right cell always raises; ignore.
            if head - 6 > self.h and random.random() < 0.1:
                self.drops[x] = random.randint(-self.h // 2, 0)


# --------------------------------------------------------------------------- #
#  Typing effect helper
# --------------------------------------------------------------------------- #

class Typer:
    """Reveals a target string one character at a time for a typed feel."""

    def __init__(self, text, cps=40):
        self.text = text
        self.cps = cps          # characters per second
        self.start = time.time()

    @property
    def done(self):
        return self.visible_count >= len(self.text)

    @property
    def visible_count(self):
        return int((time.time() - self.start) * self.cps)

    def render(self):
        n = min(len(self.text), self.visible_count)
        cursor = "_" if int(time.time() * 2) % 2 == 0 and not self.done else ""
        return self.text[:n] + cursor


# --------------------------------------------------------------------------- #
#  Live fake-metrics model
#  Values drift smoothly using sine waves + noise so the panels feel "alive".
# --------------------------------------------------------------------------- #

class Metrics:
    def __init__(self):
        self.reroll()

    def reroll(self):
        self.ip = rand_ip()
        self.gateway = rand_ip()
        self.location = random.choice(FAKE_LOCATIONS)
        self.key = rand_key()
        self.packets = random.randint(100_000, 900_000)
        self.phase = random.uniform(0, math.tau)

    def sample(self, t):
        """Return a dict of the current fake readings for time t (seconds)."""
        def wave(base, amp, speed, off):
            v = base + amp * math.sin(t * speed + off) + random.uniform(-2, 2)
            return max(0, min(100, v))

        self.packets += random.randint(50, 5000)
        return {
            "cpu": wave(55, 30, 0.9, self.phase),
            "ram": wave(62, 20, 0.4, self.phase + 1),
            "disk": wave(48, 10, 0.15, self.phase + 2),
            "battery": wave(80, 8, 0.05, self.phase + 3),
            "net_up": wave(40, 40, 1.7, self.phase + 4),
            "net_down": wave(50, 45, 1.3, self.phase + 5),
            "packets": self.packets,
            "ip": self.ip,
            "gateway": self.gateway,
            "location": self.location,
            "key": self.key,
        }


# --------------------------------------------------------------------------- #
#  Drawing helpers
# --------------------------------------------------------------------------- #

def draw_box(win, y, x, h, w, title, cp):
    """Draw a titled bordered panel; silently clips if it won't fit."""
    if h < 2 or w < 2:
        return
    try:
        for i in range(1, w - 1):
            win.addch(y, x + i, curses.ACS_HLINE, cp)
            win.addch(y + h - 1, x + i, curses.ACS_HLINE, cp)
        for i in range(1, h - 1):
            win.addch(y + i, x, curses.ACS_VLINE, cp)
            win.addch(y + i, x + w - 1, curses.ACS_VLINE, cp)
        win.addch(y, x, curses.ACS_ULCORNER, cp)
        win.addch(y, x + w - 1, curses.ACS_URCORNER, cp)
        win.addch(y + h - 1, x, curses.ACS_LLCORNER, cp)
        win.addch(y + h - 1, x + w - 1, curses.ACS_LRCORNER, cp)
        if title:
            label = f" {title} "[: max(0, w - 2)]
            win.addstr(y, x + 2, label, cp | curses.A_BOLD)
    except curses.error:
        pass


def safe_addstr(win, y, x, text, attr=0):
    """addstr that never crashes on edge cells or off-screen writes."""
    try:
        win.addstr(y, x, text, attr)
    except curses.error:
        pass


def bar(value, width):
    """Return an ASCII progress bar string for value in 0..100."""
    width = max(1, width)
    filled = int(width * value / 100)
    return "[" + "#" * filled + "-" * (width - filled) + "]"


# --------------------------------------------------------------------------- #
#  Panel renderers
# --------------------------------------------------------------------------- #

def panel_metrics(win, y, x, h, w, m, cp, cp_warn):
    draw_box(win, y, x, h, w, "SYSTEM MONITOR", cp)
    inner_w = w - 4
    rows = [
        ("CPU", m["cpu"]),
        ("RAM", m["ram"]),
        ("DISK", m["disk"]),
        ("BATT", m["battery"]),
    ]
    for i, (name, val) in enumerate(rows):
        line_y = y + 1 + i
        color = cp_warn if val > 85 else cp
        b = bar(val, max(4, inner_w - 12))
        safe_addstr(win, line_y, x + 2, f"{name:<5}{b} {val:5.1f}%", color)


def panel_network(win, y, x, h, w, m, cp):
    draw_box(win, y, x, h, w, "NETWORK LINK (SIMULATED)", cp)
    lines = [
        f"IP     : {m['ip']}",
        f"GATEWAY: {m['gateway']}",
        f"LOC    : {m['location']}",
        f"UP     : {m['net_up']:5.1f} Mb/s",
        f"DOWN   : {m['net_down']:5.1f} Mb/s",
        f"PACKETS: {m['packets']:,}",
    ]
    for i, ln in enumerate(lines[: h - 2]):
        safe_addstr(win, y + 1 + i, x + 2, ln[: w - 4], cp)


def panel_crypto(win, y, x, h, w, m, cp):
    draw_box(win, y, x, h, w, "CRYPTO / HEX FEED", cp)
    safe_addstr(win, y + 1, x + 2, f"KEY: {m['key']}"[: w - 4], cp | curses.A_BOLD)
    for i in range(2, h - 1):
        safe_addstr(win, y + i, x + 2, rand_hex(min(w - 4, 40)), cp)


def panel_binary(win, y, x, h, w, cp):
    draw_box(win, y, x, h, w, "BINARY STREAM", cp)
    for i in range(1, h - 1):
        safe_addstr(win, y + i, x + 2, rand_binary(w - 4), cp)


def panel_logs(win, y, x, h, w, logs, cp):
    draw_box(win, y, x, h, w, "EVENT LOG", cp)
    visible = logs[-(h - 2):]
    for i, ln in enumerate(visible):
        safe_addstr(win, y + 1 + i, x + 2, ln[: w - 4], cp)


def panel_status(win, y, x, h, w, tick, cp, cp_warn):
    draw_box(win, y, x, h, w, "STATUS", cp)
    indicators = [
        ("FIREWALL", "ACTIVE"),
        ("VPN TUNNEL", "UP"),
        ("AI CORE", "ONLINE"),
        ("SATLINK", "LOCKED"),
    ]
    for i, (name, state) in enumerate(indicators[: h - 2]):
        blink = curses.A_BOLD if (tick // 5 + i) % 2 == 0 else 0
        dot = "*" if blink else "o"
        safe_addstr(win, y + 1 + i, x + 2, f"{dot} {name:<11}{state}"[: w - 4],
                    cp | blink)


# --------------------------------------------------------------------------- #
#  Boot-sequence overlay
# --------------------------------------------------------------------------- #

class BootSequence:
    """A centered typing overlay that steps through the BOOT_STEPS list."""

    def __init__(self):
        self.idx = 0
        self.typer = Typer(BOOT_STEPS[0], cps=25)
        self.finished = False
        self.line_hold = 0.0

    def update_and_draw(self, win, h, w, cp, cp_ok):
        if self.finished:
            return
        cy = h // 2 - len(BOOT_STEPS) // 2
        for i in range(self.idx):
            done_line = BOOT_STEPS[i]
            attr = cp_ok if done_line in ("Access Granted", "Upload Complete") \
                else cp
            safe_addstr(win, cy + i, w // 2 - len(done_line) // 2,
                        done_line, attr | curses.A_BOLD)
        # Current typing line.
        txt = self.typer.render()
        safe_addstr(win, cy + self.idx, w // 2 - len(BOOT_STEPS[self.idx]) // 2,
                    txt, cp | curses.A_BOLD)
        if self.typer.done:
            self.line_hold += 1
            if self.line_hold > 12:
                self.line_hold = 0
                self.idx += 1
                if self.idx >= len(BOOT_STEPS):
                    self.finished = True
                else:
                    self.typer = Typer(BOOT_STEPS[self.idx], cps=25)


# --------------------------------------------------------------------------- #
#  Main application loop
# --------------------------------------------------------------------------- #

def main(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(0)

    # Color setup — green-on-black cyberpunk palette with a couple of accents.
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_GREEN, -1)     # primary green
    curses.init_pair(2, curses.COLOR_CYAN, -1)      # accent / matrix head
    curses.init_pair(3, curses.COLOR_YELLOW, -1)    # warnings
    curses.init_pair(4, curses.COLOR_WHITE, -1)     # bright "granted"
    CP_GREEN = curses.color_pair(1)
    CP_CYAN = curses.color_pair(2)
    CP_WARN = curses.color_pair(3)
    CP_OK = curses.color_pair(4)

    h, w = stdscr.getmaxyx()
    rain = MatrixRain(h, w)
    metrics = Metrics()
    logs = [rand_log() for _ in range(20)]
    boot = BootSequence()
    header_typer = Typer("SECURE SHELL // SIMULATION MODE — ALL DATA FAKE", cps=30)

    paused = False
    show_rain = True
    frame_delay = 1 / 60.0        # target ~60 FPS
    tick = 0
    start = time.time()
    last_log = time.time()

    while True:
        frame_start = time.time()
        t = frame_start - start

        # ---- input handling ------------------------------------------------ #
        try:
            key = stdscr.getch()
        except curses.error:
            key = -1

        if key in (ord("q"), ord("Q"), 27):        # q or ESC
            break
        elif key == ord(" "):
            paused = not paused
        elif key in (ord("m"), ord("M")):
            show_rain = not show_rain
        elif key in (ord("b"), ord("B")):
            boot = BootSequence()
        elif key in (ord("r"), ord("R")):
            metrics.reroll()
        elif key in (ord("+"), ord("=")):
            frame_delay = max(1 / 120.0, frame_delay * 0.8)
        elif key in (ord("-"), ord("_")):
            frame_delay = min(1 / 15.0, frame_delay * 1.25)
        elif key == curses.KEY_F11:
            # Real fullscreen is owned by the terminal emulator; we just
            # re-read the size so the layout adapts if it changed.
            pass
        elif key == curses.KEY_RESIZE:
            h, w = stdscr.getmaxyx()
            rain.resize(h, w)

        # Handle resize that arrives without an explicit KEY_RESIZE too.
        nh, nw = stdscr.getmaxyx()
        if (nh, nw) != (h, w):
            h, w = nh, nw
            rain.resize(h, w)

        stdscr.erase()

        # ---- background: matrix rain --------------------------------------- #
        if show_rain and not paused:
            rain.step_and_draw(stdscr, CP_CYAN | curses.A_BOLD, CP_GREEN)
        elif show_rain:
            rain.step_and_draw(stdscr, CP_CYAN, CP_GREEN)  # static-ish frame

        # ---- header -------------------------------------------------------- #
        for i, line in enumerate(ASCII_ART):
            safe_addstr(stdscr, i, 2, line[: max(0, w - 4)], CP_GREEN | curses.A_BOLD)
        clock = datetime.datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        safe_addstr(stdscr, 0, max(0, w - len(clock) - 2), clock, CP_CYAN)
        safe_addstr(stdscr, len(ASCII_ART), 2,
                    header_typer.render()[: max(0, w - 4)], CP_CYAN)

        # ---- sample live fake metrics -------------------------------------- #
        m = metrics.sample(t if not paused else 0)

        # ---- occasionally append a new log line ---------------------------- #
        if not paused and frame_start - last_log > 0.25:
            logs.append(rand_log())
            logs[:] = logs[-200:]
            last_log = frame_start

        # ---- responsive grid layout ---------------------------------------- #
        top = len(ASCII_ART) + 2
        avail_h = h - top
        if avail_h > 6 and w > 40:
            col_w = w // 3
            row_h = avail_h // 2

            panel_metrics(stdscr, top, 0, row_h, col_w, m, CP_GREEN, CP_WARN)
            panel_network(stdscr, top, col_w, row_h, col_w, m, CP_GREEN)
            panel_status(stdscr, top, 2 * col_w, row_h, w - 2 * col_w,
                         tick, CP_GREEN, CP_WARN)

            panel_crypto(stdscr, top + row_h, 0, avail_h - row_h, col_w,
                         m, CP_GREEN)
            panel_binary(stdscr, top + row_h, col_w, avail_h - row_h, col_w,
                         CP_GREEN)
            panel_logs(stdscr, top + row_h, 2 * col_w, avail_h - row_h,
                       w - 2 * col_w, logs, CP_GREEN)
        else:
            safe_addstr(stdscr, top, 2, "Terminal too small — enlarge window.",
                        CP_WARN)

        # ---- boot overlay -------------------------------------------------- #
        if not paused:
            boot.update_and_draw(stdscr, h, w, CP_GREEN, CP_OK)
        else:
            boot.update_and_draw(stdscr, h, w, CP_GREEN, CP_OK)

        # ---- footer / shortcuts hint --------------------------------------- #
        hint = ("q quit | space pause | m matrix | b boot | r reroll | "
                "+/- speed | PAUSED" if paused else
                "q quit | space pause | m matrix | b boot | r reroll | +/- speed")
        safe_addstr(stdscr, h - 1, 0, hint[: max(0, w - 1)],
                    CP_CYAN | curses.A_DIM)

        stdscr.refresh()
        tick += 1

        # ---- frame pacing for ~60 FPS -------------------------------------- #
        elapsed = time.time() - frame_start
        sleep_for = frame_delay - elapsed
        if sleep_for > 0:
            time.sleep(sleep_for)


if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    print("Session closed. (Reminder: everything shown was a fake simulation.)")
