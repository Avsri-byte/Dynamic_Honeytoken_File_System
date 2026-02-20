
import os
import time
import json
import smtplib
import threading
import platform
import datetime
import requests
import psutil
import getpass
from flask import Flask, jsonify, send_file
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from collections import defaultdict
from flask import Flask, jsonify, request
from flask_cors import CORS

# ══════════════════════════════════════════════════
#   ⚙️  CONFIGURATION — CHANGE THESE!
# ══════════════════════════════════════════════════

WATCH_FOLDER = "./fake_files"        # Folder to monitor
LOG_FILE     = "./honeytoken_log.json"  # Where to save logs
CHECK_EVERY  = 2                     # Polling interval (seconds)
COOLDOWN     = 30                    # Seconds between same alerts

# ── Email (Gmail) ──────────────────────────────
EMAIL_ENABLED      = True            # Set True to enable
EMAIL_SENDER       = "project.firedetection.demo@gmail.com"
EMAIL_PASSWORD     = "zqzv gvcf kiky kjwy"
EMAIL_RECEIVER     = "avsrig7@gmail.com"

# ── Discord ────────────────────────────────────
DISCORD_ENABLED    = True            # Set True to enable
DISCORD_WEBHOOK    = "https://discord.com/api/webhooks/1473318263336472812/HupoBTJQuUGu678Qh7jmOWnllnFBA4BUYvmxb5EQbyzxKVKZbDUjwdU_SNe6vYW8oOfy"

# ── Telegram ───────────────────────────────────
TELEGRAM_ENABLED   = True            # Set True to enable
TELEGRAM_BOT_TOKEN = "8515863273:AAEhydcaAHikSstsqknmavdbbrrO340qQo4"
TELEGRAM_CHAT_ID   = "6727776868"

# ══════════════════════════════════════════════════
#   🎨  TERMINAL COLORS
# ══════════════════════════════════════════════════

class Color:
    RED      = "\033[91m"
    GREEN    = "\033[92m"
    YELLOW   = "\033[93m"
    BLUE     = "\033[94m"
    MAGENTA  = "\033[95m"
    CYAN     = "\033[96m"
    WHITE    = "\033[97m"
    GRAY     = "\033[90m"
    BOLD     = "\033[1m"
    RESET    = "\033[0m"

    @staticmethod
    def enable_windows():
        """Enable ANSI colors on Windows terminal"""
        if platform.system() == "Windows":
            try:
                import ctypes
                kernel32 = ctypes.windll.kernel32
                kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
            except:
                pass

# ══════════════════════════════════════════════════
#   📊  STATS TRACKER
# ══════════════════════════════════════════════════

class Stats:
    def __init__(self):
        self.total_alerts    = 0
        self.by_event_type   = defaultdict(int)
        self.by_file         = defaultdict(int)
        self.by_severity     = defaultdict(int)
        self.start_time      = datetime.datetime.now()
        self.last_alert_time = None
        self.lock            = threading.Lock()

    def record(self, event_type, filepath, severity):
        with self.lock:
            self.total_alerts += 1
            self.by_event_type[event_type] += 1
            self.by_file[os.path.basename(filepath)] += 1
            self.by_severity[severity] += 1
            self.last_alert_time = datetime.datetime.now()

    def uptime(self):
        delta = datetime.datetime.now() - self.start_time
        hours, remainder = divmod(int(delta.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

STATS = Stats()

# ══════════════════════════════════════════════════
#   🔍  WHO DID IT? — Process & User Detection
# ══════════════════════════════════════════════════

def get_accessor_info(filepath):
    """
    Try to find which process and user is accessing the file.
    Returns a dict with process name, PID, and username.
    """
    info = {
        "username": getpass.getuser(),   # Current logged-in user (fallback)
        "process":  "unknown",
        "pid":      "unknown",
        "hostname": platform.node()
    }

    try:
        abs_path = os.path.abspath(filepath)

        # Loop through all running processes
        for proc in psutil.process_iter(['pid', 'name', 'username', 'open_files']):
            try:
                open_files = proc.info.get('open_files') or []
                for f in open_files:
                    # Check if this process has our honeytoken open
                    if f.path == abs_path or abs_path in f.path:
                        info["process"]  = proc.info['name']
                        info["pid"]      = str(proc.info['pid'])
                        info["username"] = proc.info['username'] or info["username"]
                        return info
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except Exception:
        pass

    return info

# ══════════════════════════════════════════════════
#   📝  LOGGER
# ══════════════════════════════════════════════════

class Logger:
    def __init__(self, log_file):
        self.log_file = log_file
        self.lock     = threading.Lock()

        # Create log file with header if it doesn't exist
        if not os.path.exists(log_file):
            with open(log_file, "w", encoding="utf-8") as f:
                json.dump({"honeytoken_log": [], "created": str(datetime.datetime.now())}, f, indent=2)

    def write(self, event_data):
        """Append event to JSON log file"""
        with self.lock:
            try:
                with open(self.log_file, "r", encoding="utf-8") as f:
                    log = json.load(f)

                log["honeytoken_log"].append(event_data)
                log["total_events"] = len(log["honeytoken_log"])
                log["last_updated"] = str(datetime.datetime.now())

                with open(self.log_file, "w", encoding="utf-8") as f:
                    json.dump(log, f, indent=2)
            except Exception as e:
                print(f"{Color.RED}Log write error: {e}{Color.RESET}")

    def get_recent(self, count=5):
        """Get most recent log entries"""
        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                log = json.load(f)
            return log["honeytoken_log"][-count:]
        except:
            return []

LOG = Logger(LOG_FILE)

# ══════════════════════════════════════════════════
#   📣  ALERT SENDERS
# ══════════════════════════════════════════════════

def send_email(event):
    """Send email alert"""
    if not EMAIL_ENABLED:
        return
    try:
        severity_colors = {
            "CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"
        }
        icon = severity_colors.get(event["severity"], "🚨")

        msg             = MIMEMultipart("alternative")
        msg["From"]     = EMAIL_SENDER
        msg["To"]       = EMAIL_RECEIVER
        msg["Subject"]  = f"{icon} HONEYTOKEN ALERT [{event['severity']}] — {event['event_type']}"

        # Plain text version
        plain = f"""
HONEYTOKEN SECURITY ALERT
=========================
Severity  : {event['severity']}
Event     : {event['event_type']}
File      : {event['filepath']}
Time      : {event['timestamp']}

WHO:
  User    : {event['accessor']['username']}
  Process : {event['accessor']['process']} (PID: {event['accessor']['pid']})
  Host    : {event['accessor']['hostname']}

-- Honeytoken Monitor
        """

        # HTML version
        html = f"""
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
  <div style="background:#1F4E79;padding:20px;border-radius:8px 8px 0 0;">
    <h2 style="color:white;margin:0;">{icon} Honeytoken Security Alert</h2>
  </div>
  <div style="background:#f9f9f9;padding:20px;border:1px solid #ddd;border-radius:0 0 8px 8px;">
    <table style="width:100%;border-collapse:collapse;">
      <tr style="background:#EBF3FB;">
        <td style="padding:8px;font-weight:bold;width:130px;">Severity</td>
        <td style="padding:8px;color:{'red' if event['severity']=='CRITICAL' else 'orange' if event['severity']=='HIGH' else 'goldenrod'};">
          <b>{event['severity']}</b></td>
      </tr>
      <tr>
        <td style="padding:8px;font-weight:bold;">Event</td>
        <td style="padding:8px;">{event['event_type']}</td>
      </tr>
      <tr style="background:#EBF3FB;">
        <td style="padding:8px;font-weight:bold;">File</td>
        <td style="padding:8px;font-family:monospace;">{event['filepath']}</td>
      </tr>
      <tr>
        <td style="padding:8px;font-weight:bold;">Time</td>
        <td style="padding:8px;">{event['timestamp']}</td>
      </tr>
      <tr style="background:#EBF3FB;">
        <td style="padding:8px;font-weight:bold;">User</td>
        <td style="padding:8px;">{event['accessor']['username']}</td>
      </tr>
      <tr>
        <td style="padding:8px;font-weight:bold;">Process</td>
        <td style="padding:8px;">{event['accessor']['process']} (PID {event['accessor']['pid']})</td>
      </tr>
      <tr style="background:#EBF3FB;">
        <td style="padding:8px;font-weight:bold;">Host</td>
        <td style="padding:8px;">{event['accessor']['hostname']}</td>
      </tr>
    </table>
    <p style="color:#666;font-size:12px;margin-top:20px;">
      Investigate immediately if this access was not authorized.<br>
      — Honeytoken Monitor System
    </p>
  </div>
</body></html>
        """

        msg.attach(MIMEText(plain, "plain"))
        msg.attach(MIMEText(html,  "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.send_message(msg)

        print(f"   {Color.GREEN}📧 Email sent!{Color.RESET}")

    except Exception as e:
        print(f"   {Color.RED}📧 Email failed: {e}{Color.RESET}")


def send_discord(event):
    """Send Discord webhook alert"""
    if not DISCORD_ENABLED:
        return
    try:
        severity_colors = {"CRITICAL": 0xFF0000, "HIGH": 0xFF8800, "MEDIUM": 0xFFCC00, "LOW": 0x00CC00}
        color = severity_colors.get(event["severity"], 0xFF0000)

        payload = {
            "username": "Honeytoken Monitor",
            "avatar_url": "https://cdn.discordapp.com/emojis/warning.png",
            "embeds": [{
                "title": f"🚨 HONEYTOKEN ALERT — {event['event_type']}",
                "color": color,
                "fields": [
                    {"name": "📁 File",     "value": f"`{event['filepath']}`",              "inline": False},
                    {"name": "⚡ Severity", "value": event["severity"],                      "inline": True},
                    {"name": "🕐 Time",     "value": event["timestamp"],                     "inline": True},
                    {"name": "👤 User",     "value": event["accessor"]["username"],           "inline": True},
                    {"name": "⚙️ Process", "value": f"{event['accessor']['process']} (PID {event['accessor']['pid']})", "inline": True},
                    {"name": "💻 Host",     "value": event["accessor"]["hostname"],           "inline": True},
                ],
                "footer": {"text": "Honeytoken Security System"},
                "timestamp": datetime.datetime.utcnow().isoformat()
            }]
        }

        response = requests.post(DISCORD_WEBHOOK, json=payload, timeout=5)
        if response.status_code in [200, 204]:
            print(f"   {Color.MAGENTA}💬 Discord alert sent!{Color.RESET}")
        else:
            print(f"   {Color.RED}💬 Discord failed: {response.status_code}{Color.RESET}")

    except Exception as e:
        print(f"   {Color.RED}💬 Discord error: {e}{Color.RESET}")


def send_telegram(event):
    """Send Telegram bot alert"""
    if not TELEGRAM_ENABLED:
        return
    try:
        severity_icons = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}
        icon = severity_icons.get(event["severity"], "🚨")

        message = (
            f"{icon} *HONEYTOKEN ALERT*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"*Event:* `{event['event_type']}`\n"
            f"*File:* `{os.path.basename(event['filepath'])}`\n"
            f"*Severity:* `{event['severity']}`\n"
            f"*Time:* `{event['timestamp']}`\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"*Who:*\n"
            f"  User: `{event['accessor']['username']}`\n"
            f"  Process: `{event['accessor']['process']}`\n"
            f"  PID: `{event['accessor']['pid']}`\n"
            f"  Host: `{event['accessor']['hostname']}`"
        )

        url      = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload  = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"}
        response = requests.post(url, json=payload, timeout=5)

        if response.ok:
            print(f"   {Color.CYAN}✈️  Telegram alert sent!{Color.RESET}")
        else:
            print(f"   {Color.RED}✈️  Telegram failed: {response.text}{Color.RESET}")

    except Exception as e:
        print(f"   {Color.RED}✈️  Telegram error: {e}{Color.RESET}")


def dispatch_alerts(event):
    """Send all enabled alerts in parallel (so they don't slow each other down)"""
    threads = [
        threading.Thread(target=send_email,    args=(event,), daemon=True),
        threading.Thread(target=send_discord,  args=(event,), daemon=True),
        threading.Thread(target=send_telegram, args=(event,), daemon=True),
    ]
    for t in threads:
        t.start()

# ══════════════════════════════════════════════════
#   🖥️  LIVE DASHBOARD
# ══════════════════════════════════════════════════

def print_dashboard_header():
    """Print the static dashboard header"""
    os.system("cls" if platform.system() == "Windows" else "clear")
    print(f"{Color.BOLD}{Color.BLUE}")
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║             🍯  HONEYTOKEN MONITOR — LIVE DASHBOARD             ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print(f"{Color.RESET}")


def print_status_bar():
    """Print live stats bar"""
    uptime  = STATS.uptime()
    total   = STATS.total_alerts
    last    = STATS.last_alert_time.strftime("%H:%M:%S") if STATS.last_alert_time else "None"
    crit    = STATS.by_severity.get("CRITICAL", 0)
    high    = STATS.by_severity.get("HIGH", 0)
    med     = STATS.by_severity.get("MEDIUM", 0)
    low     = STATS.by_severity.get("LOW", 0)

    alerts_enabled = []
    if EMAIL_ENABLED:    alerts_enabled.append("Email")
    if DISCORD_ENABLED:  alerts_enabled.append("Discord")
    if TELEGRAM_ENABLED: alerts_enabled.append("Telegram")
    if not alerts_enabled: alerts_enabled.append("Console only")

    print(f"{Color.GRAY}{'─' * 68}{Color.RESET}")
    print(f"  {Color.BOLD}Watching:{Color.RESET} {Color.CYAN}{WATCH_FOLDER}{Color.RESET}   "
          f"{Color.BOLD}Uptime:{Color.RESET} {Color.GREEN}{uptime}{Color.RESET}   "
          f"{Color.BOLD}Alerts:{Color.RESET} {', '.join(alerts_enabled)}")
    print(f"  {Color.BOLD}Total Alerts:{Color.RESET} {Color.YELLOW}{total}{Color.RESET}   "
          f"{Color.RED}CRITICAL: {crit}{Color.RESET}  "
          f"{Color.YELLOW}HIGH: {high}{Color.RESET}  "
          f"{Color.CYAN}MEDIUM: {med}{Color.RESET}  "
          f"{Color.GREEN}LOW: {low}{Color.RESET}   "
          f"{Color.GRAY}Last: {last}{Color.RESET}")
    print(f"{Color.GRAY}{'─' * 68}{Color.RESET}")
    print(f"  {Color.GRAY}Press Ctrl+C to stop | Log: {LOG_FILE}{Color.RESET}")
    print(f"{Color.GRAY}{'─' * 68}{Color.RESET}\n")


def format_alert_line(event):
    """Format a single alert for terminal display"""
    severity_color = {
        "CRITICAL": Color.RED,
        "HIGH":     Color.YELLOW,
        "MEDIUM":   Color.CYAN,
        "LOW":      Color.GREEN,
    }.get(event["severity"], Color.WHITE)

    event_icons = {
        "OPENED":   "👀",
        "MODIFIED": "✏️ ",
        "DELETED":  "🗑️ ",
        "MOVED":    "📦",
        "CREATED":  "✨",
    }

    icon     = event_icons.get(event["event_type"], "🚨")
    time_str = datetime.datetime.fromisoformat(event["timestamp"]).strftime("%H:%M:%S")
    filename = os.path.basename(event["filepath"])
    user     = event["accessor"]["username"]
    process  = event["accessor"]["process"]
    pid      = event["accessor"]["pid"]

    print(f"  {icon}  {Color.BOLD}{severity_color}[{event['severity']:8s}]{Color.RESET}  "
          f"{Color.WHITE}{event['event_type']:10s}{Color.RESET}  "
          f"{Color.CYAN}{filename:35s}{Color.RESET}  "
          f"{Color.GRAY}{time_str}{Color.RESET}")
    print(f"       {Color.GRAY}└─ User: {Color.YELLOW}{user}{Color.GRAY}  |  "
          f"Process: {Color.YELLOW}{process}{Color.GRAY} (PID {pid}){Color.RESET}")
    print()

# ══════════════════════════════════════════════════
#   🧠  SMART FILTERING
# ══════════════════════════════════════════════════

# Files that systems legitimately touch — ignore these
IGNORED_PATTERNS = [
    ".tmp", "~$", ".DS_Store", "Thumbs.db", ".lnk",
    "desktop.ini", ".swp", ".swo", "__pycache__"
]

# Processes that are system-level and should reduce severity
SYSTEM_PROCESSES = [
    "searchindexer", "antivirus", "defender", "backup", "system",
    "explorer.exe", "finder", "spotlight", "indexer"
]

def should_ignore(filepath):
    """Return True if this file event should be completely ignored"""
    filename = os.path.basename(filepath).lower()
    return any(pattern in filename for pattern in IGNORED_PATTERNS)


def get_severity(event_type, process_name="unknown"):
    """Determine alert severity based on event type and who's doing it"""
    proc = process_name.lower()

    # System processes lower the severity
    is_system = any(sp in proc for sp in SYSTEM_PROCESSES)

    base_severity = {
        "DELETED":  "CRITICAL",
        "MOVED":    "HIGH",
        "MODIFIED": "HIGH",
        "OPENED":   "MEDIUM",
        "CREATED":  "LOW",
    }.get(event_type, "MEDIUM")

    # Downgrade if it looks like a system process
    if is_system:
        downgrade = {"CRITICAL": "HIGH", "HIGH": "MEDIUM", "MEDIUM": "LOW", "LOW": "LOW"}
        return downgrade.get(base_severity, base_severity)

    return base_severity

# ══════════════════════════════════════════════════
#   🔔  MAIN ALERT HANDLER
# ══════════════════════════════════════════════════

class HoneytokenMonitor:
    def __init__(self, watch_path):
        self.watch_path      = watch_path
        self.file_states     = {}      # filepath → {access_time, modify_time, exists}
        self.last_alert      = {}      # alert_key → timestamp
        self.lock            = threading.Lock()

        self._scan_initial_state()

    def _scan_initial_state(self):
        """Record baseline state of all files before monitoring starts"""
        for root, dirs, files in os.walk(self.watch_path):
            for filename in files:
                fp = os.path.join(root, filename)
                try:
                    self.file_states[fp] = {
                        "access_time": os.path.getatime(fp),
                        "modify_time": os.path.getmtime(fp),
                        "exists":      True
                    }
                except:
                    pass

    def _is_cooling_down(self, alert_key):
        """Return True if this alert is still in cooldown"""
        if alert_key not in self.last_alert:
            return False
        return (time.time() - self.last_alert[alert_key]) < COOLDOWN

    def trigger_alert(self, filepath, event_type, details=""):
        """Build and dispatch a full alert"""
        if should_ignore(filepath):
            return

        alert_key = f"{filepath}_{event_type}"

        with self.lock:
            if self._is_cooling_down(alert_key):
                return
            self.last_alert[alert_key] = time.time()

        # Get who did it
        accessor = get_accessor_info(filepath)
        severity = get_severity(event_type, accessor["process"])

        # Build event object
        event = {
            "id":         f"EVT-{int(time.time()*1000)}",
            "timestamp":  datetime.datetime.now().isoformat(timespec="seconds"),
            "event_type": event_type,
            "filepath":   os.path.abspath(filepath),
            "severity":   severity,
            "details":    details,
            "accessor":   accessor,
            "system":     platform.system()
        }

        # Update stats
        STATS.record(event_type, filepath, severity)

        # Print to dashboard
        format_alert_line(event)

        # Save to log file
        LOG.write(event)

        # Send all alerts (email, discord, telegram) in background
        dispatch_alerts(event)

    # ── POLLING: detect OPENS ───────────────────
    def polling_loop(self):
        """Background thread: checks access times to catch file opens"""
        while True:
            try:
                seen = set()

                for root, dirs, files in os.walk(self.watch_path):
                    for filename in files:
                        fp = os.path.join(root, filename)
                        seen.add(fp)

                        try:
                            atime = os.path.getatime(fp)
                            mtime = os.path.getmtime(fp)

                            if fp in self.file_states:
                                old = self.file_states[fp]

                                if mtime != old["modify_time"]:
                                    # Modify time changed → file was edited
                                    self.trigger_alert(fp, "MODIFIED")
                                elif atime != old["access_time"]:
                                    # Only access time changed → file was opened/read
                                    self.trigger_alert(fp, "OPENED")

                                self.file_states[fp] = {
                                    "access_time": atime,
                                    "modify_time": mtime,
                                    "exists":      True
                                }
                            else:
                                # New file appeared
                                self.file_states[fp] = {
                                    "access_time": atime,
                                    "modify_time": mtime,
                                    "exists":      True
                                }
                                self.trigger_alert(fp, "CREATED")

                        except Exception:
                            pass

                # Check for deleted files
                for fp in list(self.file_states.keys()):
                    if fp not in seen and self.file_states[fp]["exists"]:
                        self.trigger_alert(fp, "DELETED")
                        self.file_states[fp]["exists"] = False

                time.sleep(CHECK_EVERY)

            except Exception as e:
                print(f"{Color.RED}Polling error: {e}{Color.RESET}")
                time.sleep(CHECK_EVERY)


# Event handler for instant MOVE detection via watchdog
class EventHandler(FileSystemEventHandler):
    def __init__(self, monitor):
        self.monitor = monitor

    def on_moved(self, event):
        if not event.is_directory:
            dest = getattr(event, "dest_path", "unknown destination")
            self.monitor.trigger_alert(event.src_path, "MOVED", f"→ {dest}")


# ══════════════════════════════════════════════════
#   🚀  STARTUP
# ══════════════════════════════════════════════════

def check_dependencies():
    """Warn if optional packages are missing"""
    missing = []
    try:
        import psutil
    except ImportError:
        missing.append("psutil  (pip install psutil)  — needed for process detection")
    try:
        import requests
    except ImportError:
        missing.append("requests  (pip install requests)  — needed for Discord/Telegram")
    if missing:
        print(f"{Color.YELLOW}⚠️  Optional packages not installed:{Color.RESET}")
        for m in missing:
            print(f"   - {m}")
        print()


def print_startup_banner():
    Color.enable_windows()
    print_dashboard_header()
    print_status_bar()

    count = sum(1 for _ in (
        f for root, _, files in os.walk(WATCH_FOLDER) for f in files
    )) if os.path.exists(WATCH_FOLDER) else 0

    print(f"  {Color.GREEN}✓ Monitoring {count} files in '{WATCH_FOLDER}'{Color.RESET}")
    print(f"  {Color.GREEN}✓ Logs saving to '{LOG_FILE}'{Color.RESET}")
    print(f"  {Color.GREEN}✓ Polling every {CHECK_EVERY}s | Cooldown: {COOLDOWN}s{Color.RESET}")
    print(f"  {Color.GREEN}✓ Email: {'ON' if EMAIL_ENABLED else 'OFF'}  "
          f"Discord: {'ON' if DISCORD_ENABLED else 'OFF'}  "
          f"Telegram: {'ON' if TELEGRAM_ENABLED else 'OFF'}{Color.RESET}")
    print()
    print(f"{Color.GRAY}{'─' * 68}{Color.RESET}")
    print(f"  {'SEVERITY':10}  {'EVENT':12}  {'FILE':35}  {'TIME'}")
    print(f"{Color.GRAY}{'─' * 68}{Color.RESET}\n")


# ══════════════════════════════════════════════════
#   🌐  WEB API  (serves data to the frontend)
# ══════════════════════════════════════════════════

app = Flask(__name__)
CORS(app)  # Allow the HTML dashboard to call localhost:5050

@app.route("/")
def dashboard():
    return send_file("dashboard.html")
@app.route("/api/events")
def get_events():
    """Return all log events, newest first, with full stats."""
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            log = json.load(f)

        events = log.get("honeytoken_log", [])

        # Count only breach-type events for the alert counter
        breach_types  = {"OPENED", "MODIFIED", "DELETED", "MOVED"}
        breach_events = [e for e in events if e.get("event_type") in breach_types]

        # Count deployed tokens (unique watched files currently on disk)
        deployed_count = sum(
            len(files) for _, _, files in os.walk(WATCH_FOLDER)
        ) if os.path.exists(WATCH_FOLDER) else 0

        return jsonify({
            "events":         list(reversed(events)),    # newest first
            "total_events":   len(events),
            "total_breaches": len(breach_events),
            "deployed":       deployed_count,
            "stats": {
                "total_alerts":  STATS.total_alerts,
                "by_severity":   dict(STATS.by_severity),
                "by_event_type": dict(STATS.by_event_type),
                "uptime":        STATS.uptime(),
            }
        })
    except FileNotFoundError:
        # Log file doesn't exist yet — return empty state
        return jsonify({
            "events": [], "total_events": 0,
            "total_breaches": 0, "deployed": 0,
            "stats": {"total_alerts": 0, "by_severity": {}, "by_event_type": {}, "uptime": STATS.uptime()}
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/status")
def get_status():
    """Health check endpoint."""
    return jsonify({
        "active":       True,
        "watch_folder": WATCH_FOLDER,
        "uptime":       STATS.uptime(),
        "log_file":     LOG_FILE,
    })


def run_api():
    """Run Flask in a background thread — never call directly."""
    app.run(host="0.0.0.0", port=5050, debug=False, use_reloader=False)


if __name__ == "__main__":
    # Check for missing packages
    check_dependencies()

    # Make sure watch folder exists
    if not os.path.exists(WATCH_FOLDER):
        print(f"{Color.RED}❌ Watch folder not found: {WATCH_FOLDER}{Color.RESET}")
        print(f"   Run create_realistic_decoys.py first!")
        exit(1)

    # Print startup UI
    print_startup_banner()

    # Create monitor
    monitor = HoneytokenMonitor(WATCH_FOLDER)

    # Start polling thread (detects opens + modifications + deletes)
    poll_thread = threading.Thread(target=monitor.polling_loop, daemon=True)
    poll_thread.start()

    # Start Flask API (serves live data to the browser dashboard)
    api_thread = threading.Thread(target=run_api, daemon=True)
    api_thread.start()
    print(f"  {Color.GREEN}✓ Web API running at http://localhost:5050{Color.RESET}\n")

    # Start watchdog (detects instant moves/renames)
    handler  = EventHandler(monitor)
    observer = Observer()
    observer.schedule(handler, path=WATCH_FOLDER, recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print(f"\n{Color.GRAY}{'─' * 68}{Color.RESET}")
        print(f"{Color.BOLD}  📊 SESSION SUMMARY{Color.RESET}")
        print(f"{Color.GRAY}{'─' * 68}{Color.RESET}")
        print(f"  Total alerts  : {Color.YELLOW}{STATS.total_alerts}{Color.RESET}")
        print(f"  By severity   : CRITICAL={STATS.by_severity.get('CRITICAL',0)}  "
              f"HIGH={STATS.by_severity.get('HIGH',0)}  "
              f"MEDIUM={STATS.by_severity.get('MEDIUM',0)}  "
              f"LOW={STATS.by_severity.get('LOW',0)}")
        if STATS.by_event_type:
            types = "  ".join(f"{k}={v}" for k, v in STATS.by_event_type.items())
            print(f"  By event type : {types}")
        if STATS.by_file:
            top = sorted(STATS.by_file.items(), key=lambda x: x[1], reverse=True)[:3]
            print(f"  Most accessed : {', '.join(f'{k}({v})' for k, v in top)}")
        print(f"  Uptime        : {STATS.uptime()}")
        print(f"  Full log      : {LOG_FILE}")
        print(f"{Color.GRAY}{'─' * 68}{Color.RESET}")
        print(f"\n{Color.GREEN}👋 Monitor stopped. Stay secure!{Color.RESET}\n")

    observer.join()
