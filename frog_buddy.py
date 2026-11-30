#!/usr/bin/env python3
"""
Pickle - a little pixel frog who lives on your Mac or Windows screen.

How to use:
  * Pickle sits quietly and blinks. If your desktop is in front for
    a long time (DESKTOP_MINUTES), Pickle starts hopping to nudge you.
  * Pickle says a quick hi when you start (and after your laptop wakes up)
  * Tap Pickle              -> 4 buttons: Help with work (ask Claude, job
                               applications, focus timer), My tasks (see / add),
                               Music (play a song, pause, next), More (
                               emails, tech news, favourite links)
  * Step away from your Mac -> after a few minutes Pickle hops all over your screen
                               (tap again to close it)
  * Tap the speech bubble -> open the full article in your browser
  * Drag Pickle             -> move it anywhere
  * Swipe your mouse fast across Pickle's feet -> Pickle trips!
  * Play music in Spotify or Apple Music     -> Pickle dances to match the genre
    (afrobeats, latin, reggae, k-pop, hip-hop, electronic, rock, disco,
    country, classical, R&B and pop each get their own dance)
  * On Windows, the email catch-up isn't available (it uses the Mac Mail app)
  * Move your mouse to the bottom-left corner of the screen and press
    "bye bye Pickle" -> Pickle hops on a lily pad and floats away
  * Right-click Pickle      -> menu (next, refresh, hide bubble, bye bye)

Optional: for news rewritten in very simple words, put a Claude API key
in a file called .frog_key in your home folder (see instructions).
"""

import html
import json
import math
import os
import queue
import random
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
import struct
import zlib
IS_WIN = sys.platform.startswith("win")
try:
    import tkinter as tk          # only needed if the Apple drawing helper is missing
except ImportError:
    tk = None

# ---------------------------------------------------------------
# Things you can change
# ---------------------------------------------------------------
BUDDY_NAME = "Pickle"
YOUR_NAME = "friend"

FROG_GREEN = "#7BC86C"
BELLY_COLOR = "#D4F0A8"
MOUTH_COLOR = "#2E5530"
CHEEK_COLOR = "#F08AA8"
OUTLINE_COLOR = "#111111"   # black pixel outline

# The frog, drawn as 14 x 15 squares.
# K outline, S green skin, L belly, W eye white, E pupil, P cheek, M mouth, R tongue
FROG_SIT = [
    "..............",
    "..............",
    "..............",
    "..KKKK..KKKK..",
    ".KWWWWKKWWWWK.",
    ".KWEEWSSWEEWK.",
    "KSWEEWSSWEEWSK",
    "KSSWWSSSSWWSSK",
    "KSPSSSSSSSSPSK",
    "KSSMSSSSSSMSSK",
    "KSSSMMMMMMSSSK",
    "KSSLLLLLLLLSSK",
    "KSSKLLLLLLKSSK",
    "KSSSKLLLLKSSSK",
    ".KKKKKKKKKKKK.",
]
FROG_JUMP = [
    "..KKKK..KKKK..",
    ".KWWWWKKWWWWK.",
    ".KWEEWSSWEEWK.",
    "KSWEEWSSWEEWSK",
    "KSSWWSSSSWWSSK",
    "KSPSSSSSSSSPSK",
    "KSSMSSSSSSMSSK",
    "KSSSMMMMMMSSSK",
    "KSSLLLLLLLLSSK",
    ".KSSLLLLLLSSK.",
    "..KSKKKKKKSK..",
    "..KSK....KSK..",
    ".KSSK....KSSK.",
    ".KSSK....KSSK.",
    ".KKKK....KKKK.",
]
# Rows that change when blinking / talking (counted from the top of the eyes)
FROG_BLINK = {1: ".KSSSSKKSSSSK.", 2: ".KSSSSSSSSSSK.", 3: "KSKKKKSSKKKKSK", 4: "KSSSSSSSSSSSSK"}
FROG_TALK = {6: "KSSMKKKKKKMSSK", 7: "KSSSKRRRRKSSSK"}

FROG_HAPPY = {1: ".KSSSSKKSSSSK.", 2: ".KSKKSSSSKKSK.", 3: "KSKSSKSSKSSKSK", 4: "KSSSSSSSSSSSSK"}  # ^ ^ eyes
FROG_SHADES = {1: ".KSSSSKKSSSSK.", 2: ".KKWKKKKKWKKK.", 3: "KSKKKKSSKKKKSK", 4: "KSSSSSSSSSSSSK"}  # sunglasses
# Legs for a kick to the right (the left kick is the mirror image)
FROG_KICK_LEGS = [
    ".KSSLLLLLLSSK.",
    "..KSKKKKKKSKKK",
    "..KSK....KSSSK",
    ".KSSK....KKKKK",
    ".KSSK.........",
    ".KKKK.........",
]
DANCE_BEAT = 0.42           # seconds per move in the happy dance


def frog_rows(frame="sit", eyes="open", mouth="closed", lean=0):
    """Build the frog picture as rows of letters.
    frame: sit / jump / squat / kickL / kickR. eyes: open / closed / happy / shades."""
    if frame == "squat":                              # head sinks one square: low groove
        rows = ["." * 14] + FROG_SIT[:11] + FROG_SIT[12:]
        off = 4
    elif frame in ("kickL", "kickR"):
        rows = FROG_JUMP[:9] + FROG_KICK_LEGS
        off = 0
    else:
        rows = list(FROG_SIT if frame == "sit" else FROG_JUMP)
        off = 3 if frame == "sit" else 0
    changes = []
    if eyes in ("closed", "happy", "shades"):
        changes.append({"closed": FROG_BLINK, "happy": FROG_HAPPY, "shades": FROG_SHADES}[eyes])
    if mouth == "open":
        changes.append(FROG_TALK)
    for change in changes:
        for k, row in change.items():
            rows[k + off] = row
    if frame == "kickL":
        rows = rows[:9] + [row[::-1] for row in rows[9:]]
    rows = ["." + row + "." for row in rows]          # a little room on each side
    if lean:
        for i in range(off + 8):
            rows[i] = rows[i][1:] + "." if lean < 0 else "." + rows[i][:-1]
    return rows


def rotate(rows, quarter_turns):
    """Turn a picture clockwise by 90 degrees, quarter_turns times."""
    for _ in range(quarter_turns % 4):
        rows = ["".join(row[c] for row in reversed(rows)) for c in range(len(rows[0]))]
    return rows


PIXEL = 3                   # size of one square: 3 = small (about a fingernail), 4 = bigger
HOP_LENGTH = 6 * PIXEL      # how far each hop goes
HOP_HEIGHT = 5 * PIXEL      # how high each hop goes
HOP_TIME = 0.38             # seconds in the air

DESKTOP_MINUTES = 10        # start hopping if your desktop is in front this long
FOCUS_MINUTES = 25          # how long Pickle stays away when you start a focus session
AWAY_MINUTES = 3            # after this long with no mouse or keyboard, Pickle hops around your screen
                            # (set to 0 to turn it off)

# Things you open a lot. Pickle shows them when you tap "Open my favourites".
# Web links or folders on your Mac (like "~/Documents/MMA") both work. Up to 5.
FAVOURITES = [
    ("Todoist", "https://app.todoist.com/app/today"),
    ("My Documents", "~/Documents"),
    ("Pickle on GitHub", "https://github.com/mariabssadh/pickle-desk-buddy"),
]
MY_EMAIL = ""               # Pickle catches you up on unread emails in the Mail app, from the account
                            # whose address contains this (leave it "" for all your accounts)
DANCE_TO_MUSIC = True       # set to False if you don't want any dancing
# Louder music = bigger dance moves. It reads your Spotify/Music volume and your Mac's volume.
# Moves land on the beat: Pickle looks up each song's speed (BPM) on Deezer's free catalogue.

# Pickle picks a dance from the song's genre. Dances: slow, happy, hype, afro, latin,
# reggae, kpop, rave, rock, disco, country, float (see GENRE_DANCES further down).
# To choose yourself for an artist, add them here, e.g. {"Maxwell": "slow", "Drake": "hype"}
ARTIST_DANCES = {}

FEEDS = [
    ("BBC", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("The Verge", "https://www.theverge.com/rss/index.xml"),
    ("TechCrunch", "https://techcrunch.com/feed/"),
]

REFRESH_EVERY_MIN = 60    # how often to get fresh news
BUBBLE_SECONDS = 20       # how long a news bubble stays
GREETING_SECONDS = 6      # how long the hello stays when you open your laptop

CLAUDE_MODEL = "claude-haiku-5-5"        # used to make news simpler
CLAUDE_CHAT_MODEL = "claude-sonnet-5-5"  # used when you ask Pickle for help
# ---------------------------------------------------------------

UI_FONT = "Segoe UI" if IS_WIN else "Helvetica Neue"
FONT = (UI_FONT, 12)
CHOICE_FONT = (UI_FONT, 11, "bold")
SMALL_FONT = (UI_FONT, 10)
ATOM = "{http://www.w3.org/2005/Atom}"


# ---------- news helpers ----------

def clean(text):
    """Remove HTML tags and extra spaces."""
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def first_sentence(text, limit=150):
    text = clean(text)
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    if m:
        text = m.group(1)
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + "..."
    return text


def parse_feed(data, source):
    root = ET.fromstring(data)
    items = []
    for it in root.iter("item"):                       # RSS feeds
        items.append({
            "title": clean(it.findtext("title")),
            "link": (it.findtext("link") or "").strip(),
            "summary": first_sentence(it.findtext("description")),
            "source": source,
        })
    for e in root.iter(ATOM + "entry"):                # Atom feeds
        link = ""
        for l in e.findall(ATOM + "link"):
            if l.get("rel", "alternate") == "alternate":
                link = l.get("href", "")
                break
        summary = e.findtext(ATOM + "summary") or e.findtext(ATOM + "content")
        items.append({
            "title": clean(e.findtext(ATOM + "title")),
            "link": link,
            "summary": first_sentence(summary),
            "source": source,
        })
    return [i for i in items if i["title"]]


def fetch_feed(url, source):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Pickle desktop buddy)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return parse_feed(r.read(), source)


def fetch_all():
    """Get news from every feed and mix them together."""
    per_feed = []
    for source, url in FEEDS:
        try:
            per_feed.append(fetch_feed(url, source)[:12])
        except Exception as ex:
            print(f"[{BUDDY_NAME}] couldn't read {source}: {ex}")
    mixed = []
    for i in range(max((len(f) for f in per_feed), default=0)):
        for f in per_feed:
            if i < len(f):
                mixed.append(f[i])
    return mixed


def simplify(item, key):
    """Ask Claude to explain the story in very simple words."""
    prompt = (
        "Explain this tech news in 1 or 2 short sentences using very simple, "
        "everyday English. No jargon. Friendly tone. Maximum 35 words. "
        "Only give the explanation.\n\n"
        f"Headline: {item['title']}\nDetails: {item['summary']}"
    )
    body = json.dumps({
        "model": CLAUDE_MODEL,
        "max_tokens": 150,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        out = json.load(r)
    return "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text").strip()


def plain_text(item):
    text = item["title"].rstrip(".") + "."
    if item["summary"] and item["summary"].lower() != item["title"].lower():
        text += " " + item["summary"]
    if len(text) > 170:
        text = text[:170].rsplit(" ", 1)[0] + "..."
    return text


# ---------- keys you paste in once (kept in small hidden files in your Home folder) ----------

TODOIST_KEY_FILE = os.path.expanduser("~/.pickle_todoist_key")
CLAUDE_KEY_FILE = os.path.expanduser("~/.pickle_claude_key")
STATE_FILE = os.path.expanduser("~/.pickle_state.json")


def read_key(path, env_name=""):
    key = os.environ.get(env_name, "").strip() if env_name else ""
    if key:
        return key
    if os.path.exists(path):
        with open(path) as f:
            return f.read().strip()
    return ""


def save_key(path, key):
    with open(path, "w") as f:
        f.write(key.strip())
    os.chmod(path, 0o600)                          # only you can read it


def load_api_key():
    """Pickle is 100% free: it never uses a paid Claude API key."""
    return ""


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f)
    except Exception:
        pass


# ---------- greetings ----------

def greeting(name, last_seen, now=None):
    """Pick a hello based on the time of day and how long it's been."""
    now = now or time.time()
    hour = time.localtime(now).tm_hour
    away = (now - last_seen) if last_seen else None
    if away is None:
        return f"Hi {name}! I'm {BUDDY_NAME}, your new desk buddy. Nice to meet you!"
    new_day = time.localtime(last_seen).tm_yday != time.localtime(now).tm_yday
    if away > 6 * 3600 or new_day:                  # been a while (or overnight)
        if 5 <= hour < 12:
            return random.choice([f"Good morning, {name}! I missed you!",
                                  f"Good morning, sunshine! I missed you, {name}!",
                                  f"Morning, {name}! I missed you. Did you sleep well?"])
        if 12 <= hour < 17:
            return random.choice([f"Good afternoon, {name}! I missed you!",
                                  f"Hey {name}! I missed you! Hope your day's going great."])
        if 17 <= hour < 22:
            return random.choice([f"Good evening, {name}! I missed you!",
                                  f"Evening, {name}! I missed you. How was your day?"])
        return random.choice([f"Hey night owl! I missed you, {name}. Don't stay up too late!",
                              f"Late night, {name}? I missed you! Remember to rest."])
    if hour >= 22 or hour < 5:
        return random.choice([f"Still up, {name}? You're doing great. Don't forget to sleep!",
                              f"Hey night owl! Proud of you for working hard, {name}."])
    return random.choice(["Hello gorgeous! Hope you're having a good day!",
                          f"Hey superstar! Ready to crush it, {name}?",
                          f"Welcome back, {name}! You've got this.",
                          f"Hi {name}! You look like you're about to do great things.",
                          "Hello gorgeous! I'm so happy to see you!"])


# ---------- Todoist ----------

def todoist_request(token, path, method="GET", params=None):
    url = "https://api.todoist.com/api/v1" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, method=method, data=b"" if method == "POST" else None,
                                 headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=15) as r:
        body = r.read()
    return json.loads(body) if body.strip() else {}


def todoist_add(token, text):
    """Add a task. Todoist's quick add understands things like "email prof tomorrow at 3pm"."""
    def post(path, payload):
        req = urllib.request.Request("https://api.todoist.com/api/v1" + path, method="POST",
                                     data=json.dumps(payload).encode(),
                                     headers={"Authorization": f"Bearer {token}",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read()
        return json.loads(body) if body.strip() else {}
    try:
        return post("/tasks/quick", {"text": text})
    except urllib.error.HTTPError as ex:
        if ex.code in (400, 404, 405, 410):            # quick add not available: add it plainly
            return post("/tasks", {"content": text})
        raise


def music_app():
    """Which music app to control: Spotify if it's open, else Apple Music if it's open, else Spotify."""
    for app in ("Spotify", "Music"):
        if subprocess.run(["pgrep", "-x", app], capture_output=True).returncode == 0:
            return app
    return "Spotify"


def music_control(command):
    """command: playpause, next track or previous track."""
    if IS_WIN:                                       # press the keyboard's media keys
        import ctypes
        key = {"playpause": 0xB3, "next track": 0xB0, "previous track": 0xB1}[command]
        ctypes.windll.user32.keybd_event(key, 0, 0, 0)
        ctypes.windll.user32.keybd_event(key, 0, 2, 0)
        return
    app = music_app()
    subprocess.run(["osascript", "-e", f'tell application "{app}" to {command}'],
                   capture_output=True, timeout=10)


def play_song(name):
    """Open Spotify right on the song you asked for (one click to play)."""
    query = urllib.parse.quote(name)
    if sys.platform == "darwin":
        subprocess.run(["open", f"spotify:search:{query}"])
    elif IS_WIN:
        try:
            os.startfile(f"spotify:search:{query}")
        except OSError:
            webbrowser.open(f"https://open.spotify.com/search/{query}")
    else:
        webbrowser.open(f"https://open.spotify.com/search/{query}")


def read_emails(domain=MY_EMAIL, limit=15):
    """Unread emails in your inbox, read from the Mac Mail app (nothing is sent anywhere)."""
    if sys.platform != "darwin":
        return None
    script = f'''
    set SEP to ASCII character 31
    set ENDM to ASCII character 30
    set out to ""
    tell application "Mail"
        repeat with acc in accounts
            set isMine to false
            repeat with a in (email addresses of acc)
                if (a as string) contains "{domain}" then set isMine to true
            end repeat
            if isMine then
                repeat with mb in (mailboxes of acc)
                    if (name of mb) is in {{"INBOX", "Inbox"}} then
                        set ms to (messages of mb whose read status is false)
                        set n to count of ms
                        if n > {limit} then set n to {limit}
                        repeat with i from 1 to n
                            set m to item i of ms
                            set c to content of m
                            if length of c > 800 then set c to text 1 thru 800 of c
                            set out to out & (sender of m) & SEP & (subject of m) & SEP & (message id of m) & SEP & c & ENDM
                        end repeat
                    end if
                end repeat
            end if
        end repeat
    end tell
    return out
    '''
    try:
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    if r.returncode != 0:
        print(f"[{BUDDY_NAME}] couldn't read Mail: {r.stderr.strip()}")
        return None
    emails = []
    for chunk in r.stdout.split("\x1e"):
        parts = chunk.strip("\n").split("\x1f")
        if len(parts) < 4:
            continue
        sender, subject, msg_id, body = parts[0], parts[1], parts[2], "\x1f".join(parts[3:])
        name = re.sub(r"\s*<.*?>", "", sender).strip().strip('"') or sender
        emails.append({"from": name, "subject": subject.strip() or "(no subject)", "body": body,
                       "link": "message://%3C" + urllib.parse.quote(msg_id.strip("<> ")) + "%3E"})
    return emails


def email_gist(body):
    """First real sentence of an email, skipping 'Hi all,' and similar."""
    lines = [l.strip() for l in (body or "").splitlines() if l.strip()]
    skip = re.compile(r"^(hi|hello|hey|dear|good (morning|afternoon|evening)|greetings|bonjour)\b.{0,40}[,!:]?$", re.I)
    lines = [l for l in lines if not skip.match(l) and not l.startswith(("[EXTERNAL]", ">"))]
    return first_sentence(" ".join(lines), limit=140)


def open_favourite(target):
    target = os.path.expanduser(target)
    if target.startswith(("http://", "https://")):
        webbrowser.open(target)
    elif sys.platform == "darwin":
        subprocess.run(["open", target])
    elif IS_WIN:
        os.startfile(target)
    else:
        webbrowser.open("file://" + target)


def todoist_today(token):
    """Today's and overdue tasks, late ones first, then by priority."""
    data = todoist_request(token, "/tasks/filter", params={"query": "today | overdue", "limit": 50})
    items = data.get("results", []) if isinstance(data, dict) else data
    today = time.strftime("%Y-%m-%d")
    tasks = []
    for t in items:
        due = ((t.get("due") or {}).get("date") or "")[:10]
        tasks.append({"id": t["id"], "content": clean(t.get("content", "")),
                      "late": bool(due) and due < today, "priority": t.get("priority", 1)})
    tasks.sort(key=lambda t: (not t["late"], -t["priority"]))
    return tasks


# ---------- Claude ----------

ON_COPIED = None             # set by the buddy, to tell you to paste


def open_in_claude(text):
    """Open the Claude app (or claude.ai) with the question already typed in."""
    q = urllib.parse.quote(text[:12000])
    if IS_WIN and len(q) > 1800:                     # too long for a link on Windows: copy it instead
        subprocess.run(["clip"], input=text.encode("utf-16"), creationflags=0x08000000)
        webbrowser.open("https://claude.ai/new")
        if ON_COPIED:
            ON_COPIED()
        return
    if sys.platform == "darwin" and os.path.exists("/Applications/Claude.app"):
        subprocess.run(["open", f"claude://claude.ai/new?q={q}"])
    else:
        webbrowser.open(f"https://claude.ai/new?q={q}")


def ask_claude(key, messages, system):
    body = json.dumps({"model": CLAUDE_CHAT_MODEL, "max_tokens": 900,
                       "system": system, "messages": messages}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    return "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text").strip()


# ---------- music check (Mac only) ----------

def _spotify_title_windows():
    """The Spotify window's title on Windows: "Artist - Song" while playing."""
    import ctypes
    from ctypes import wintypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def check(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        if n:
            title = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, title, n + 1)
            if " - " in title.value:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                h = kernel32.OpenProcess(0x1000, False, pid.value)
                if h:
                    exe, size = ctypes.create_unicode_buffer(400), wintypes.DWORD(400)
                    if kernel32.QueryFullProcessImageNameW(h, 0, exe, ctypes.byref(size)) \
                            and exe.value.lower().endswith("spotify.exe"):
                        found.append(title.value)
                    kernel32.CloseHandle(h)
        return True
    user32.EnumWindows(check, 0)
    return found[0] if found else None


def now_playing():
    """What's playing in Spotify or Apple Music:
    (song, artist, genre, app volume 0-100, seconds into the song) or None."""
    if IS_WIN:
        try:
            title = _spotify_title_windows()
        except Exception:
            title = None
        if not title:
            return None
        artist, song = title.split(" - ", 1)
        return song.strip(), artist.strip(), "", None, None
    if sys.platform != "darwin":
        return None
    asks = {
        "Spotify": ('name of current track & "|" & artist of current track & "||" & (sound volume as string)'
                    ' & "|" & (player position as string)'),
        "Music": ('name of current track & "|" & artist of current track & "|" & genre of current track'
                  ' & "|" & (sound volume as string) & "|" & (player position as string)'),
    }
    for app, ask in asks.items():
        try:
            running = subprocess.run(["pgrep", "-x", app], capture_output=True).returncode == 0
            if not running:
                continue
            out = subprocess.run(
                ["osascript", "-e", f'tell application "{app}"',
                 "-e", f"if player state is playing then return {ask}",
                 "-e", "end tell"],
                capture_output=True, text=True, timeout=5).stdout.strip()
            if out:
                song, artist, genre, vol, pos = (out.split("|") + ["", "", "", "", ""])[:5]
                try:
                    vol = max(0, min(100, int(float(vol))))
                except ValueError:
                    vol = 100
                try:
                    pos = float(pos.strip().replace(",", "."))   # some Macs write 12,5 instead of 12.5
                except ValueError:
                    pos = None
                return song.strip(), artist.strip(), genre.strip(), vol, pos
        except Exception:
            pass
    return None


def system_volume():
    """Your Mac's volume, 0-100 (0 when muted), or None if it can't be read."""
    if sys.platform != "darwin":
        return None
    try:
        out = subprocess.run(["osascript", "-e", "set v to get volume settings",
                              "-e", 'return (output volume of v as string) & "|" & (output muted of v as string)'],
                             capture_output=True, text=True, timeout=5).stdout.strip()
        vol, muted = (out.split("|") + ["", ""])[:2]
        return 0 if muted == "true" else max(0, min(100, int(float(vol))))
    except Exception:
        return None


def idle_seconds():
    """How long since you last touched the mouse or keyboard."""
    if IS_WIN:
        try:
            import ctypes

            class LastInput(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
            li = LastInput()
            li.cbSize = ctypes.sizeof(li)
            ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
            return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000
        except Exception:
            return 0
    if sys.platform != "darwin":
        return 0
    try:
        out = subprocess.run(["ioreg", "-c", "IOHIDSystem", "-d", "4", "-r", "-k", "HIDIdleTime"],
                             capture_output=True, text=True, timeout=5).stdout
        m = re.search(r'"HIDIdleTime" = (\d+)', out)
        return int(m.group(1)) / 1e9 if m else 0
    except Exception:
        return 0


def dance_energy(app_volume, mac_volume):
    """Turn the two volume knobs into how big Pickle dances: 0 = still, 1 = normal, up to 1.6 = wild."""
    loud = (app_volume if app_volume is not None else 100) / 100
    loud *= (mac_volume if mac_volume is not None else 60) / 100
    return 0.0 if loud <= 0 else 0.4 + 1.2 * math.sqrt(loud)


def look_up_genre(song, artist):
    """Ask Apple's free music catalogue for the song's genre (no account needed)."""
    term = urllib.parse.quote(f"{artist} {song}")
    url = f"https://itunes.apple.com/search?term={term}&entity=song&limit=1"
    with urllib.request.urlopen(url, timeout=10) as r:
        results = json.load(r).get("results", [])
    return results[0].get("primaryGenreName", "") if results else ""


# Which dance goes with which genre. The first match wins, so the order matters.
GENRE_DANCES = [
    ("afro",    ["afrobeat", "afro-beat", "afropop", "afro-pop", "afro", "amapiano", "highlife",
                 "african", "gqom", "kwaito", "bongo", "naija"]),
    ("latin",   ["reggaeton", "urbano", "salsa", "bachata", "cumbia", "merengue", "dembow",
                 "tropical", "samba", "funk carioca", "brazilian", "bossa nova", "tango", "latin"]),
    ("reggae",  ["reggae", "dancehall", "ska", "dub", "soca", "calypso", "zouk", "kompa"]),
    ("kpop",    ["k-pop", "kpop", "j-pop", "jpop", "c-pop", "t-pop", "anime"]),
    ("hype",    ["hip-hop", "hip hop", "rap", "trap", "drill", "grime", "crunk"]),
    ("rave",    ["electronic", "house", "techno", "trance", "edm", "drum", "dubstep",
                 "electro", "hardstyle", "garage", "jersey club", "phonk"]),
    ("rock",    ["metal", "punk", "rock", "grunge", "emo", "hardcore"]),
    ("disco",   ["disco", "funk", "motown", "boogie", "nu-disco", "bollywood", "bhangra", "indian",
                 "desi", "arabic", "turkish"]),
    ("country", ["country", "bluegrass", "folk", "americana", "celtic", "polka"]),
    ("float",   ["classical", "soundtrack", "score", "ambient", "new age", "instrumental",
                 "opera", "piano", "meditation", "orchestral"]),
    ("slow",    ["r&b", "soul", "jazz", "blues", "lo-fi", "lofi", "singer/songwriter",
                 "acoustic", "easy listening", "vocal", "bossa", "neo soul", "quiet storm"]),
    ("happy",   ["pop", "dance", "alternative", "indie", "christian", "gospel", "children",
                 "holiday", "world"]),
]

DANCE_LINES = {
    "slow": "Slow jam... let me groove.",
    "happy": "Dance time!",
    "hype": "Ooh this one goes HARD!",
    "afro": "Afrobeats?! Watch my moves!",
    "latin": "Ay! Time to salsa!",
    "reggae": "Irie vibes... nice and easy.",
    "kpop": "K-pop! I know the choreo!",
    "rave": "Wait for the drop...",
    "rock": "ROCK ON!",
    "disco": "Disco fever!",
    "country": "Yeehaw! Hoedown time!",
    "float": "So graceful... like a ballet frog.",
}


def look_up_bpm(song, artist):
    """Ask Deezer's free public catalogue how fast the song is (beats per minute). None if unknown."""
    def get(url):
        with urllib.request.urlopen(url, timeout=10) as r:
            return json.load(r)
    found = get("https://api.deezer.com/search?limit=1&q="
                + urllib.parse.quote(f'artist:"{artist}" track:"{song}"')).get("data") or \
        get("https://api.deezer.com/search?limit=1&q=" + urllib.parse.quote(f"{artist} {song}")).get("data")
    if not found:
        return None
    bpm = float(get(f"https://api.deezer.com/track/{found[0]['id']}").get("bpm") or 0)
    if bpm <= 0:
        return None
    while bpm > 170:                                   # keep it in a danceable range
        bpm /= 2
    while bpm < 70:
        bpm *= 2
    return bpm


# How long one move of each dance naturally takes (seconds). Pickle stretches or squeezes
# these a little so the moves land on the song's real beats.
STYLE_BEATS = {"happy": 0.42, "slow": 0.85, "hype": 0.3, "afro": 0.45, "latin": 0.38, "reggae": 0.6,
               "kpop": 0.35, "rave": 0.25, "rock": 0.3, "disco": 0.4, "country": 0.4}


def dance_for(genre):
    g = genre.lower()
    for style, words in GENRE_DANCES:
        if any(w in g for w in words):
            return style
    return "happy"


# ---------- which app is in front (Mac only) ----------

def front_app():
    if IS_WIN:                                       # the desktop itself is a window called Progman/WorkerW
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(64)
            ctypes.windll.user32.GetClassNameW(ctypes.windll.user32.GetForegroundWindow(), buf, 64)
            return "Finder" if buf.value in ("Progman", "WorkerW") else (buf.value or "other")
        except Exception:
            return None
    if sys.platform != "darwin":
        return None
    try:
        asn = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True, timeout=3).stdout.strip()
        out = subprocess.run(["lsappinfo", "info", "-only", "name", asn],
                             capture_output=True, text=True, timeout=3).stdout
        m = re.search(r'"(?:LSDisplayName|name)"="([^"]+)"', out)
        return m.group(1) if m else None
    except Exception:
        return None


# ---------- the pond and lily pad ----------

LILY_PAD = [
    "....KKKKKKKK.KKKKKK...",
    "..KKGGGGGGGGKGGGGGGKK.",
    ".KGGGLLGGGGGGGGGGGGGGK",
    "KGGGGGGGGGGGGGGGGGLGGK",
    ".KKGGGGGGGGGGGGGGGGKK.",
    "...KKKKKKKKKKKKKKKK...",
]
LILY_COLORS = {"K": OUTLINE_COLOR, "G": "#3E9E4F", "L": "#7FD67F"}
PAD_PIXEL = PIXEL
WATER_COLOR = "#7EC8E3"
WAVE_COLOR = "#BFE8F5"


# ---------- floating, see-through windows ----------

LOG_FILE = os.path.expanduser("~/pickle_log.txt")


def log(msg):
    try:
        with open(LOG_FILE, "a") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(msg) + "\n")
    except Exception:
        pass


CLEAR_KEY = "#020304"       # Windows paints this colour see-through (almost black, so edges look like outlines)


def make_floating(win):
    """Turn a window into a borderless, see-through window that sits on the desktop.
    On a Mac this has to happen while the window is still hidden."""
    win.withdraw()
    win.update_idletasks()
    win.overrideredirect(True)
    win.wm_attributes("-topmost", True)
    if IS_WIN:                                       # Windows: one colour becomes see-through
        win.wm_attributes("-transparentcolor", CLEAR_KEY)
        win.config(bg=CLEAR_KEY)
        win.update_idletasks()
        return CLEAR_KEY
    bg = "white"
    try:
        win.wm_attributes("-transparent", True)
        bg = "systemTransparent"
        win.config(bg=bg)
    except tk.TclError as ex:
        log(f"see-through background not available: {ex}")
    win.update_idletasks()
    return bg


NORMAL_WINDOWS = ("Ask Claude", "Connect Todoist", "Claude API key")


def mac_clear_windows(titles=None):
    """Backup plan for newer Macs: ask macOS itself to make our windows see-through
    (no black box, no shadow). Uses ctypes, which comes with Python."""
    if sys.platform != "darwin" or USING_COCOA:
        return
    try:
        import ctypes
        import ctypes.util
        objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]

        def send(obj, sel, *args, restype=ctypes.c_void_p, argtypes=()):
            objc.objc_msgSend.restype = restype
            objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + list(argtypes)
            return objc.objc_msgSend(obj, objc.sel_registerName(sel.encode()), *args)

        app = send(objc.objc_getClass(b"NSApplication"), "sharedApplication")
        clear = send(objc.objc_getClass(b"NSColor"), "clearColor")
        windows = send(app, "windows")
        count = send(windows, "count", restype=ctypes.c_ulong)
        fixed = 0
        for i in range(count):
            w = send(windows, "objectAtIndex:", i, argtypes=[ctypes.c_ulong])
            title_ns = send(w, "title")
            title = send(title_ns, "UTF8String", restype=ctypes.c_char_p) if title_ns else b""
            title = (title or b"").decode("utf-8", "ignore")
            if title.startswith(NORMAL_WINDOWS):
                continue
            if titles is None or title in titles or title == "":
                send(w, "setOpaque:", False, restype=None, argtypes=[ctypes.c_bool])
                send(w, "setBackgroundColor:", clear, restype=None, argtypes=[ctypes.c_void_p])
                send(w, "setHasShadow:", False, restype=None, argtypes=[ctypes.c_bool])
                fixed += 1
                opaque = send(w, "isOpaque", restype=ctypes.c_bool)
                log(f"window '{title}': opaque now = {opaque}")
        log(f"made {fixed} of {count} window(s) see-through")
    except Exception as ex:
        log(f"see-through backup failed: {ex}")


# ---------- drawing with Apple's own window system (see-through on every Mac) ----------
# Newer versions of Tk (the drawing system that comes with Python) paint every window on
# a black background on Macs. So when the free "pyobjc" helper is installed, Pickle draws
# itself with Apple's own windows instead, using the same simple drawing commands.

def make_png(w, h, rgba):
    """Pack raw pixels into a tiny PNG picture (no extra libraries needed)."""
    raw = b"".join(b"\x00" + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def hex_rgb(c):
    c = {"white": "#FFFFFF", "black": "#000000"}.get(str(c).lower(), c)
    if not (isinstance(c, str) and c.startswith("#") and len(c) == 7):
        return None
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def make_cocoa_tk():
    """Build a small stand-in for tkinter that draws with Apple's windows (needs pyobjc)."""
    import types as _types
    import objc  # noqa: F401  (just checks the helper is installed)
    from AppKit import (NSApplication, NSWindow, NSView, NSColor, NSScreen, NSEvent, NSBezierPath,
                        NSFont, NSImage, NSMenu, NSMenuItem, NSAlert, NSTextField, NSSecureTextField,
                        NSGraphicsContext, NSFontAttributeName, NSForegroundColorAttributeName)
    from Foundation import NSObject, NSString, NSData, NSTimer, NSRunLoop, NSRunLoopCommonModes

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(1)                     # no Dock icon, no menu bar

    class TclError(Exception):
        pass

    def safe(fn, *args):
        """Never let a small error crash Pickle: write it in the log instead."""
        try:
            return fn(*args)
        except Exception as ex:
            import traceback
            log(f"error: {ex!r}\n{traceback.format_exc()}")

    def screen():
        return NSScreen.screens()[0].frame().size

    colors, fonts, widths = {}, {}, {}

    def color(c):
        if not c:
            return None
        if c not in colors:
            rgb = hex_rgb(c)
            colors[c] = NSColor.colorWithSRGBRed_green_blue_alpha_(*(v / 255 for v in rgb), 1.0) if rgb else None
        return colors[c]

    def font(spec):
        size = spec[1] if spec else 13
        bold = bool(spec and len(spec) > 2 and "bold" in spec[2])
        if (size, bold) not in fonts:
            f = NSFont.fontWithName_size_("HelveticaNeue-Bold" if bold else "HelveticaNeue", size)
            if f is None:
                f = NSFont.boldSystemFontOfSize_(size) if bold else NSFont.systemFontOfSize_(size)
            fonts[(size, bold)] = f
        return fonts[(size, bold)]

    def text_width(s, spec):
        key = (s, tuple(spec or ()))
        if key not in widths:
            widths[key] = NSString.stringWithString_(s).sizeWithAttributes_({NSFontAttributeName: font(spec)}).width
        return widths[key]

    def wrap(text, spec, width):
        lines = []
        for para in str(text).split("\n"):
            cur = ""
            for word in para.split(" "):
                trial = (cur + " " + word).strip()
                if not width or text_width(trial, spec) <= width or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
        return lines

    # --- timers (like tkinter's after) ---
    class PickleTimerTarget(NSObject):
        def fire_(self, timer):
            timers.pop(getattr(self, "tid", None), None)
            fn, self.fn = getattr(self, "fn", None), None
            if fn:
                safe(fn)

    timers, counter = {}, [0]

    def after(ms, fn, *args):
        counter[0] += 1
        tid = f"after#{counter[0]}"
        target = PickleTimerTarget.alloc().init()
        target.fn, target.tid = (lambda: fn(*args)), tid
        timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(ms / 1000.0, target, "fire:", None, False)
        NSRunLoop.currentRunLoop().addTimer_forMode_(timer, NSRunLoopCommonModes)
        timers[tid] = (timer, target)
        return tid

    def after_cancel(tid):
        pair = timers.pop(tid, None)
        if pair:
            pair[0].invalidate()
            pair[1].fn = None

    # --- windows ---
    class Window:
        def __init__(self, *_, **__):
            w = self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                ((0, 0), (100, 100)), 0, 2, False)           # borderless
            w.setReleasedWhenClosed_(False)
            w.setOpaque_(False)
            w.setBackgroundColor_(NSColor.clearColor())      # truly see-through
            w.setHasShadow_(False)
            w.setLevel_(3)                                   # floats above other windows
            w.setCollectionBehavior_(1 | 16 | 256)           # on every desktop space
            self.size, self.canvas, self.visible = (100, 100), None, False
            self.tk = _types.SimpleNamespace(call=lambda *a: "cocoa")

        def title(self, t=None):
            self._title = t

        def geometry(self, g):
            m = re.match(r"(?:(\d+)x(\d+))?(?:\+(-?\d+)\+(-?\d+))?$", g)
            w, h, x, y = m.groups()
            if w:
                self.size = (int(w), int(h))
            if x is None:
                x, y = self.winfo_x(), self.winfo_y()
            W, H = self.size
            self.window.setFrame_display_(((int(x), screen().height - int(y) - H), (W, H)), True)

        def winfo_x(self):
            return int(self.window.frame().origin.x)

        def winfo_y(self):
            f = self.window.frame()
            return int(screen().height - f.origin.y - f.size.height)

        winfo_rootx, winfo_rooty = winfo_x, winfo_y

        def winfo_screenwidth(self):
            return int(screen().width)

        def winfo_screenheight(self):
            return int(screen().height)

        def winfo_pointerxy(self):
            p = NSEvent.mouseLocation()
            return int(p.x), int(screen().height - p.y)

        def winfo_exists(self):
            return True

        def winfo_rgb(self, c):
            return (0, 0, 0)

        def withdraw(self):
            self.window.orderOut_(None)
            self.visible = False

        def deiconify(self):
            self.window.orderFrontRegardless()
            self.visible = True

        def lift(self):
            if self.visible:
                self.window.orderFrontRegardless()

        def overrideredirect(self, *a):
            pass

        def wm_attributes(self, *a):
            return 1 if len(a) == 1 else None

        attributes = wm_attributes

        def config(self, **k):
            pass

        configure = config

        def update_idletasks(self):
            pass

        update = update_idletasks

        def after(self, ms, fn, *args):
            return after(ms, fn, *args)

        def after_cancel(self, tid):
            after_cancel(tid)

        def destroy(self):
            self.window.orderOut_(None)

    class Tk(Window):
        def destroy(self):
            for tid in list(timers):
                after_cancel(tid)
            self.window.orderOut_(None)
            app.terminate_(None)

        def mainloop(self):
            app.run()

    class Toplevel(Window):
        pass

    # --- the drawing area ---
    class PickleView(NSView):
        def isFlipped(self):
            return True                                  # y goes down, like tkinter

        def acceptsFirstMouse_(self, event):
            return True

        def drawRect_(self, rect):
            owner = getattr(self, "owner", None)
            if owner:
                safe(owner.draw)

        def mouseDown_(self, event):
            safe(self.owner.mouse, "<ButtonPress-1>", event)

        def mouseDragged_(self, event):
            safe(self.owner.mouse, "<B1-Motion>", event)

        def mouseUp_(self, event):
            safe(self.owner.mouse, "<ButtonRelease-1>", event)

        def rightMouseDown_(self, event):
            safe(self.owner.mouse, "<Button-2>", event)

    class PhotoImage:
        def __init__(self, master=None, width=0, height=0, **_):
            self.w, self.h = int(width), int(height)
            self.px = bytearray(self.w * self.h * 4)
            self._ns = None

        def put(self, c, to=None):
            rgb = hex_rgb(c)
            if not rgb:
                return
            x0, y0, x1, y1 = (int(v) for v in to)
            pixel = bytes(rgb) + b"\xff"
            for y in range(max(0, y0), min(self.h, y1)):
                start = (y * self.w + max(0, x0)) * 4
                count = min(self.w, x1) - max(0, x0)
                self.px[start:start + count * 4] = pixel * count
            self._ns = None

        def width(self):
            return self.w

        def height(self):
            return self.h

        def nsimage(self):
            if self._ns is None:
                png = make_png(self.w, self.h, self.px)
                img = NSImage.alloc().initWithData_(NSData.dataWithBytes_length_(png, len(png)))
                img.setSize_((self.w, self.h))
                self._ns = img
            return self._ns

    class Canvas:
        def __init__(self, master, width=100, height=100, **_):
            self.items, self.n, self.current, self.binds = {}, 0, None, {}
            self.last_point = (0, 0)
            self.view = PickleView.alloc().initWithFrame_(((0, 0), (width, height)))
            self.view.owner = self
            master.window.setContentView_(self.view)
            master.canvas = self

        def pack(self, *a, **k):
            pass

        def config(self, **k):
            pass

        configure = config

        def cget(self, k):
            return "systemTransparent"

        def update_idletasks(self):
            pass

        def bind(self, event, fn):
            self.binds[event] = fn

        def _dirty(self):
            self.view.setNeedsDisplay_(True)

        def _new(self, kind, coords, opts):
            self.n += 1
            tags = opts.pop("tags", ())
            opts["tags"] = (tags,) if isinstance(tags, str) else tuple(tags)
            self.items[self.n] = dict(kind=kind, coords=[float(v) for v in coords], **opts)
            self._dirty()
            return self.n

        def create_rectangle(self, *c, **k):
            return self._new("rect", c, k)

        def create_polygon(self, *c, **k):
            return self._new("poly", c, k)

        def create_line(self, *c, **k):
            return self._new("line", c, k)

        def create_text(self, *c, **k):
            return self._new("text", c, k)

        def create_image(self, *c, **k):
            return self._new("image", c, k)

        def _ids(self, ref):
            if ref == "current":
                return [self.current] if self.current in self.items else []
            if ref in self.items:
                return [ref]
            return [k for k, v in self.items.items() if ref in v["tags"]]

        def coords(self, ref, *c):
            for k in self._ids(ref):
                self.items[k]["coords"] = [float(v) for v in c]
            self._dirty()

        def itemconfigure(self, ref, **kw):
            for k in self._ids(ref):
                self.items[k].update(kw)
            self._dirty()

        itemconfig = itemconfigure

        def move(self, ref, dx, dy):
            for k in self._ids(ref):
                c = self.items[k]["coords"]
                self.items[k]["coords"] = [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(c)]
            self._dirty()

        def delete(self, ref):
            for k in self._ids(ref):
                del self.items[k]
            self._dirty()

        def tag_raise(self, ref):
            for k in self._ids(ref):
                self.items[k] = self.items.pop(k)
            self._dirty()

        def find_withtag(self, ref):
            return tuple(self._ids(ref))

        def gettags(self, ref):
            ids = self._ids(ref)
            return self.items[ids[0]]["tags"] if ids else ()

        def text_box(self, it):
            spec = it.get("font")
            lines = wrap(it.get("text", ""), spec, it.get("width"))
            lh = (spec[1] if spec else 13) * 1.3
            w = max([text_width(l, spec) for l in lines] + [0])
            h = lh * len(lines)
            x, y = it["coords"][:2]
            a = it.get("anchor", "center")
            a = "" if a == "center" else a
            x0 = x if "w" in a else (x - w if "e" in a else x - w / 2)
            y0 = y - h if a.startswith("s") else (y if a.startswith("n") else y - h / 2)
            return lines, x0, y0, w, h, lh

        def _box(self, it):
            k, c = it["kind"], it["coords"]
            if k == "text":
                _, x0, y0, w, h, _ = self.text_box(it)
                return x0, y0, x0 + w, y0 + h
            if k == "image":
                img = it.get("image")
                if img is None or len(c) < 2:
                    return None
                x, y = c[:2]
                a = it.get("anchor", "center")
                if a == "s":
                    return x - img.w / 2, y - img.h, x + img.w / 2, y
                if a == "nw":
                    return x, y, x + img.w, y + img.h
                return x - img.w / 2, y - img.h / 2, x + img.w / 2, y + img.h / 2
            if len(c) < 4:
                return None
            xs, ys = c[0::2], c[1::2]
            return min(xs), min(ys), max(xs), max(ys)

        def bbox(self, ref):
            ids = self._ids(ref)
            return self._box(self.items[ids[0]]) if ids else None

        def hit(self, x, y):
            for k in reversed(list(self.items)):
                it = self.items[k]
                if it.get("state") == "hidden":
                    continue
                box = self._box(it)
                if box and box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                    return k
            return None

        def mouse(self, name, event):
            p = self.view.convertPoint_fromView_(event.locationInWindow(), None)
            x, y = p.x, p.y
            self.last_point = (x, y)
            if name == "<ButtonPress-1>" and event.modifierFlags() & (1 << 18):   # control-click
                name = "<Button-2>"
            if name in ("<ButtonPress-1>", "<ButtonRelease-1>", "<Button-2>"):
                self.current = self.hit(x, y)
            q = NSEvent.mouseLocation()
            e = _types.SimpleNamespace(x=x, y=y, x_root=int(q.x), y_root=int(screen().height - q.y))
            names = ["<Button-2>", "<Button-3>", "<Control-Button-1>"] if name == "<Button-2>" else [name]
            for n in names:
                if n in self.binds:
                    self.binds[n](e)
                    break

        def draw(self):
            ctx = NSGraphicsContext.currentContext()
            if ctx is not None:
                ctx.setImageInterpolation_(1)                # keep pixel art crisp
            for it in list(self.items.values()):
                if it.get("state") == "hidden":
                    continue
                kind, c = it["kind"], it["coords"]
                fill, outline = color(it.get("fill")), color(it.get("outline"))
                width = float(it.get("width", 1) or 0)
                if kind == "rect" and len(c) == 4:
                    x0, y0, x1, y1 = c
                    r = ((min(x0, x1), min(y0, y1)), (abs(x1 - x0), abs(y1 - y0)))
                    if fill:
                        fill.setFill()
                        NSBezierPath.fillRect_(r)
                    if outline and width:
                        outline.setStroke()
                        path = NSBezierPath.bezierPathWithRect_(r)
                        path.setLineWidth_(width)
                        path.stroke()
                elif kind in ("poly", "line") and len(c) >= 4:
                    path = NSBezierPath.bezierPath()
                    path.moveToPoint_((c[0], c[1]))
                    for i in range(2, len(c) - 1, 2):
                        path.lineToPoint_((c[i], c[i + 1]))
                    path.setLineWidth_(width)
                    if kind == "poly":
                        path.closePath()
                        if fill:
                            fill.setFill()
                            path.fill()
                        if outline and width:
                            outline.setStroke()
                            path.stroke()
                    elif fill:
                        fill.setStroke()
                        path.stroke()
                elif kind == "text" and it.get("text"):
                    lines, x0, y0, w, h, lh = self.text_box(it)
                    attrs = {NSFontAttributeName: font(it.get("font")),
                             NSForegroundColorAttributeName: fill or color("#000000")}
                    for i, line in enumerate(lines):
                        NSString.stringWithString_(line).drawAtPoint_withAttributes_((x0, y0 + i * lh), attrs)
                elif kind == "image" and it.get("image") is not None:
                    box = self._box(it)
                    if box:
                        it["image"].nsimage().drawInRect_fromRect_operation_fraction_respectFlipped_hints_(
                            ((box[0], box[1]), (box[2] - box[0], box[3] - box[1])), ((0, 0), (0, 0)), 2, 1.0, True, None)

    # --- right-click menu ---
    class PickleMenuTarget(NSObject):
        def fire_(self, sender):
            safe(self.fn)

    class Menu:
        def __init__(self, master, tearoff=0):
            self.master, self.targets = master, []
            self.menu = NSMenu.alloc().init()
            self.menu.setAutoenablesItems_(False)

        def add_command(self, label, command):
            target = PickleMenuTarget.alloc().init()
            target.fn = command
            self.targets.append(target)
            item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(label, "fire:", "")
            item.setTarget_(target)
            item.setEnabled_(True)
            self.menu.addItem_(item)

        def add_separator(self):
            self.menu.addItem_(NSMenuItem.separatorItem())

        def tk_popup(self, x, y):
            cv = self.master.canvas
            self.menu.popUpMenuPositioningItem_atLocation_inView_(None, cv.last_point, cv.view)

    # --- simple Mac pop-up asking you to type something ---
    def ask_text(title, info, ok="OK", secret=False, checkbox=None, tall=False):
        app.activateIgnoringOtherApps_(True)
        alert = NSAlert.alloc().init()
        alert.setMessageText_(title)
        alert.setInformativeText_(info)
        alert.addButtonWithTitle_(ok)
        alert.addButtonWithTitle_("Cancel")
        field = (NSSecureTextField if secret else NSTextField).alloc().initWithFrame_(
            ((0, 0), (320, 70 if tall else 24)))
        if tall:
            field.cell().setWraps_(True)
            field.cell().setScrollable_(False)
        alert.setAccessoryView_(field)
        if checkbox:
            alert.setShowsSuppressionButton_(True)
            alert.suppressionButton().setTitle_(checkbox)
        alert.window().setInitialFirstResponder_(field)
        answer = alert.runModal()
        if answer != 1000:                                # 1000 = the first button
            return None
        checked = bool(alert.suppressionButton().state()) if checkbox else False
        return str(field.stringValue()).strip(), checked

    return _types.SimpleNamespace(Tk=Tk, Toplevel=Toplevel, Canvas=Canvas, PhotoImage=PhotoImage,
                                  Menu=Menu, TclError=TclError, ask_text=ask_text)


USING_COCOA = False
if sys.platform == "darwin":
    try:
        tk = make_cocoa_tk()
        USING_COCOA = True
    except ImportError as _ex:
        log(f"Apple drawing helper not installed ({_ex}); using Tk instead")


# ---------- only one Pickle at a time ----------

PID_FILE = os.path.expanduser("~/.pickle_pid")


def close_older_pickle():
    """If an older Pickle is still running, close it so you never get two frogs."""
    try:
        with open(PID_FILE) as f:
            old = int(f.read().strip() or 0)
        if old and old != os.getpid():
            if IS_WIN:
                info = subprocess.run(["tasklist", "/FI", f"PID eq {old}", "/V", "/FO", "CSV", "/NH"],
                                      capture_output=True, text=True, creationflags=0x08000000).stdout
                if BUDDY_NAME not in info:             # that number now belongs to another app
                    raise ProcessLookupError
                subprocess.run(["taskkill", "/PID", str(old), "/F"], capture_output=True,
                               creationflags=0x08000000)
            else:
                cmd = subprocess.run(["ps", "-p", str(old), "-o", "command="],
                                     capture_output=True, text=True).stdout
                if "frog_buddy" not in cmd:            # that number now belongs to another app
                    raise ProcessLookupError
                os.kill(old, signal.SIGTERM)
            log(f"closed older Pickle (process {old})")
            time.sleep(0.5)
    except (FileNotFoundError, ValueError, ProcessLookupError, PermissionError):
        pass
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))


# ---------- the buddy ----------

class Frog:
    W, H = 320, 340

    def __init__(self):
        self.q = queue.Queue()
        self.items, self.seen = [], set()
        self.link = None
        self.hide_job = None
        self.talk_until = 0
        self.blink_until, self.next_blink = 0, time.time() + 3
        self.api_key = load_api_key()
        self.music = None
        self.dance_style = "happy"
        self.mode = "normal"            # normal / trip / leaving
        self.trip_cooldown = 0
        self.prev_ptr = None
        self.dragging = False
        self.particles = []

        close_older_pickle()
        r = self.root = tk.Tk()
        r.title(BUDDY_NAME)
        try:
            log(f"starting: python {sys.version.split()[0]}, tk {r.tk.call('info', 'patchlevel')}")
        except Exception:
            pass
        bg = make_floating(r)
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        r.geometry(f"{self.W}x{self.H}+{sw - self.W - 10}+{sh - self.H - (60 if IS_WIN else 80)}")

        c = self.c = tk.Canvas(r, width=self.W, height=self.H, bg=bg,
                               highlightthickness=0, bd=0)
        c.pack()

        self.cols = len(FROG_SIT[0]) + 2
        self.rows = len(FROG_SIT)
        self.pw, self.ph = PIXEL * self.cols, PIXEL * self.rows
        self.base = self.H - 10                       # the "floor" Pickle hops on
        self.left_spot = 10
        self.right_spot = self.W - self.pw - 10
        self.x = float(self.right_spot)
        self.target = None
        self.hop = None
        self.hop_len = HOP_LENGTH
        self._placed = None
        self.desktop_since = None
        self.restless = False
        self.last_t = time.time()
        self.look = None
        self.hidden = False
        self.center_x = self.x + self.pw / 2
        self.tail = self.seam = None
        self.bubble_bottom = self.base - self.ph - HOP_HEIGHT - 24

        self._make_pond()
        self._make_pip()
        self._make_button()

        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        for ev in ("<Button-2>", "<Button-3>", "<Control-Button-1>"):
            c.bind(ev, self.on_menu)

        self.menu = tk.Menu(r, tearoff=0)
        self.menu.add_command(label="What can you do?", command=self.ask_menu)
        self.menu.add_command(label="Today's tasks", command=self.show_tasks)
        self.menu.add_command(label="Ask Claude for help", command=self.open_chat)
        self.menu.add_command(label="Next news", command=self.next_news)
        self.menu.add_command(label="Get fresh news", command=self.refresh)
        self.menu.add_command(label="Hide bubble", command=self.hide_bubble)
        self.menu.add_separator()
        self.menu.add_command(label=f"Bye bye {BUDDY_NAME}", command=self.leave)

        global ON_COPIED
        ON_COPIED = lambda: self.root.after(1500, lambda: self.say(
            "It was too long for a link, so I copied it. Click in Claude and press Ctrl+V!", seconds=10))
        self.state = load_state()
        self.tasks = []
        self.last_done = None
        self.chat_win = None
        self.chat_history = []
        self.frame_t = time.time()
        r.after(800, self.greet)
        r.after(60_000, self._remember_time)
        self.refresh()
        threading.Thread(target=self._refresh_loop, daemon=True).start()
        threading.Thread(target=self._music_loop, daemon=True).start()
        threading.Thread(target=self._front_loop, daemon=True).start()
        threading.Thread(target=self._idle_loop, daemon=True).start()
        r.after(100, self.check_queue)
        r.after(30, self.animate)
        r.deiconify()                                  # show it only now that it's see-through
        r.overrideredirect(True)
        r.lift()
        r.after(150, self._make_see_through)

    def _make_see_through(self):
        """Switch see-through mode on again now that the windows really exist (needed on newer Macs)."""
        if USING_COCOA or IS_WIN:
            log("see-through windows ready")
            return
        for win, canvas in ((self.root, self.c), (self.btn_win, getattr(self, "btn_canvas", None))):
            try:
                win.wm_attributes("-transparent", True)
                win.config(bg="systemTransparent")
                if canvas is not None:
                    canvas.config(bg="systemTransparent")
            except tk.TclError as ex:
                log(f"see-through mode not available: {ex}")
        mac_clear_windows()
        self.c.update_idletasks()
        try:
            log(f"tk {self.root.tk.call('info', 'patchlevel')}, "
                f"transparent attr = {self.root.wm_attributes('-transparent')}, "
                f"canvas bg = {self.c.cget('bg')}, clear colour rgb = {self.root.winfo_rgb('systemTransparent')}")
        except Exception as ex:
            log(f"diagnostics failed: {ex}")

    # ---------- building the pieces ----------
    def _make_pond(self):
        c = self.c
        self.water_h = 0
        self.water = c.create_rectangle(0, 0, 0, 0, fill=WATER_COLOR, outline=OUTLINE_COLOR,
                                        width=3, state="hidden", tags=("pond",))
        self.waves = [c.create_rectangle(0, 0, 0, 0, fill=WAVE_COLOR, outline="",
                                         state="hidden", tags=("pond",)) for _ in range(7)]
        self.pad_pic = self.make_image(LILY_PAD, LILY_COLORS, PAD_PIXEL)
        self.pad_img = c.create_image(0, 0, image=self.pad_pic, anchor="nw", state="hidden", tags=("pond",))
        self.pad_w = PAD_PIXEL * len(LILY_PAD[0])
        self.pad_h = PAD_PIXEL * len(LILY_PAD)

    def draw_pond(self, t, water_h, pad_x=None, pad_rise=1.0, lift=0.0):
        """Draw the lily pad resting on the ground (no water). water_h 0 = hide it.
        pad_rise: 0 = just popping up, 1 = ready. lift: how high it has floated up."""
        c = self.c
        c.itemconfigure(self.water, state="hidden")
        for w in self.waves:
            c.itemconfigure(w, state="hidden")
        if water_h <= 0 or pad_x is None:
            c.itemconfigure(self.pad_img, state="hidden")
            return None
        bob = 0.4 * PIXEL * math.sin(t * 3.5) if lift > 0 else 0   # only bobs once it floats
        pad_top = self.base - self.pad_h * 0.75 + (1 - pad_rise) * 4 * PIXEL - lift + bob
        c.coords(self.pad_img, pad_x, pad_top)
        c.itemconfigure(self.pad_img, state="normal")
        return pad_top                               # where the frog sits

    def _make_button(self):
        """A small "bye bye" button that only shows up in the bottom-left corner of the screen."""
        bw, bh = 120, 28
        top = self.btn_win = tk.Toplevel(self.root)
        top.title(BUDDY_NAME + " button")
        bg = make_floating(top)
        sh = self.root.winfo_screenheight()
        top.geometry(f"{bw}x{bh}+8+{sh - bh - (60 if IS_WIN else 8)}")
        c = self.btn_canvas = tk.Canvas(top, width=bw, height=bh, bg=bg, highlightthickness=0, bd=0)
        c.pack()
        c.create_rectangle(2, 2, bw - 2, bh - 2, fill="#FFE08A", outline=OUTLINE_COLOR, width=2)
        self.btn_label = c.create_text(bw / 2, bh / 2, text=f"bye bye {BUDDY_NAME}",
                                       font=(UI_FONT, 11, "bold"), fill=OUTLINE_COLOR)
        c.bind("<ButtonRelease-1>", lambda e: self.come_back() if self.mode == "away" else self.leave())
        self.btn_shown = True
        self.set_button(False)

    def set_button_label(self, text):
        try:
            if self.btn_label is not None:
                self.btn_canvas.itemconfigure(self.btn_label, text=text)
        except Exception:
            pass

    def set_button(self, show):
        if show == self.btn_shown:
            return
        self.btn_shown = show
        if show:
            self.btn_win.deiconify()
            self.btn_win.lift()
            self.root.after(50, mac_clear_windows)
        else:
            self.btn_win.withdraw()

    def _make_pip(self):
        c = self.c
        self.palette = {"K": OUTLINE_COLOR, "S": FROG_GREEN, "L": BELLY_COLOR, "W": "#FFFFFF",
                        "E": OUTLINE_COLOR, "P": CHEEK_COLOR, "M": MOUTH_COLOR, "R": "#F08AA8"}
        self.sprites = {}
        self.shadow = c.create_rectangle(0, 0, 0, 0, fill="#CFCFDA", outline="", tags=("blob",))
        self.frog_img = c.create_image(0, 0, anchor="s", tags=("blob",))
        self.shown = None
        self.look = ("sit", False, False)

    def make_image(self, rows, palette, pixel):
        """Turn rows of letters into one picture (empty squares stay see-through)."""
        img = tk.PhotoImage(master=self.root, width=len(rows[0]) * pixel, height=len(rows) * pixel)
        for r, row in enumerate(rows):
            for col, ch in enumerate(row):
                if ch != ".":
                    img.put(palette[ch], to=(col * pixel, r * pixel, (col + 1) * pixel, (r + 1) * pixel))
        return img

    def sprite(self, frame, eyes, mouth, lean, turn):
        key = (frame, eyes, mouth, lean, turn)
        if key not in self.sprites:
            rows = rotate(frog_rows(frame, eyes, mouth, lean), turn)
            self.sprites[key] = self.make_image(rows, self.palette, PIXEL)
        return self.sprites[key]

    # ---------- what the frog looks like right now ----------
    def set_look(self, look):
        """look = (frame, eyes, mouth[, lean]). eyes: True/False (closed/open) or "happy"."""
        self.look = look

    def hide_pip(self):
        self.hidden = True
        self.c.itemconfigure(self.frog_img, state="hidden")
        self.c.itemconfigure(self.shadow, state="hidden")

    def place(self, bob=0, angle=0, dx=0, **_):
        """Show the right picture of the frog at the right spot. Cheap: one picture moves."""
        if self.hidden:
            return
        frame, eyes, mouth, *rest = self.look
        eyes = eyes if isinstance(eyes, str) else ("closed" if eyes else "open")
        mouth = "open" if mouth else "closed"
        turn = int(round(angle / 90)) % 4
        img = self.sprite(frame, eyes, mouth, rest[0] if rest else 0, turn)
        cx = self.x + self.pw / 2 + dx
        state = (id(img), round(cx, 1), round(bob, 1))
        if state == self.shown:
            return
        self.shown = state
        self.c.itemconfigure(self.frog_img, image=img)
        self.c.coords(self.frog_img, cx, self.base - bob)
        self.center_x = cx
        s = (self.pw / 2 - 2 * PIXEL) * max(0.5, 1 - bob / 60)
        self.c.coords(self.shadow, cx - s, self.base, cx + s, self.base + PIXEL)
        self._move_tail()

    def _hop(self, t):
        """Hop toward self.target. Returns (height, frame, squash) or None if not hopping."""
        if self.hop is None:
            if self.target is None:
                return None
            dist = self.target - self.x
            if abs(dist) < 1:
                self.x, self.target = float(self.target), None
                return None
            step = max(-self.hop_len, min(self.hop_len, dist))
            self.hop = (t, self.x, self.x + step)
        t0, x0, x1 = self.hop
        e, crouch, land = t - t0, 0.09, 0.16
        if e < crouch:                                 # get ready...
            return 0, "sit", 1 - 0.18 * e / crouch
        if e < crouch + HOP_TIME:                      # boing!
            p = (e - crouch) / HOP_TIME
            self.x = x0 + (x1 - x0) * p
            return HOP_HEIGHT * 4 * p * (1 - p), "jump" if 0.08 < p < 0.92 else "sit", 1.06
        self.x = x1
        if e < crouch + HOP_TIME + land:               # squish on landing
            q = (e - crouch - HOP_TIME) / land
            return 0, "sit", 0.82 + 0.18 * q
        self.hop = None
        return 0, "sit", 1.0

    # ---------- the main loop: runs 30 times a second ----------
    # ---------- while you're away: hop all over the screen ----------
    def _idle_loop(self):
        while True:
            self.q.put(("idle", idle_seconds()))
            time.sleep(2)

    def _idle_check(self, secs):
        if AWAY_MINUTES <= 0:
            return
        if self.mode == "normal" and secs > AWAY_MINUTES * 60:
            self.start_roam()
        elif self.mode == "roam" and secs < 3:
            self.stop_roam()

    def start_roam(self):
        self.mode = "roam"
        self.hide_bubble()
        self.set_button(False)
        self.target, self.hop = None, None
        self.home = (self.root.winfo_x(), self.root.winfo_y())
        self.roam = None

    def stop_roam(self):
        self.mode = "normal"
        self.root.geometry(f"+{self.home[0]}+{self.home[1]}")     # back to your corner
        self._placed, self.shown = None, None
        self.say(random.choice(["Welcome back!", "Oh hi! I was exploring.", "You're back! I missed you."]),
                 seconds=4)

    def _roam_step(self, t):
        """One hop at a time: the whole window jumps to a random spot on the screen."""
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        if self.roam is None or t >= self.roam["end"] + self.roam["rest"]:
            x0, y0 = self.root.winfo_x(), self.root.winfo_y()
            fx, fy = self.x, self.base - self.ph           # where Pickle sits inside its window
            lo_x, hi_x = 10 - fx, sw - fx - self.pw - 10    # keep Pickle itself fully on screen
            lo_y, hi_y = 60 - fy, sh - self.base - 70       # below the menu bar, above the Dock
            x1 = min(max(x0 + random.choice((-1, 1)) * random.randint(80, 240), lo_x), hi_x)
            y1 = min(max(y0 + random.randint(-140, 140), lo_y), hi_y)
            self.roam = {"x0": x0, "y0": y0, "x1": x1, "y1": y1, "start": t, "end": t + 0.6,
                         "rest": random.uniform(0.2, 1.2), "flip": random.random() < 0.25,
                         "spin": random.choice((-1, 1))}
        r = self.roam
        p = min(max((t - r["start"]) / (r["end"] - r["start"]), 0), 1)
        arc = 90 * 4 * p * (1 - p)                       # up and down through the air
        x = r["x0"] + (r["x1"] - r["x0"]) * p
        y = r["y0"] + (r["y1"] - r["y0"]) * p - arc
        self.root.geometry(f"+{int(x)}+{int(y)}")
        flying = 0.05 < p < 0.95
        self.set_look(("jump" if flying else "sit", "happy" if r["flip"] else False, flying))
        self.place(angle=360 * p * r["spin"] if r["flip"] and flying else 0)

    def come_back(self):
        """Focus session over (or ended early): Pickle hops back in."""
        mins = max(1, round((time.time() - (self.away_until - FOCUS_MINUTES * 60)) / 60))
        self.mode, self.hidden, self.shown = "normal", False, None
        self.focusing = False
        self.set_button_label(f"bye bye {BUDDY_NAME}")
        self.c.itemconfigure(self.frog_img, state="normal")
        self.c.itemconfigure(self.shadow, state="normal")
        self.x, self.hop, self.hop_len = float(self.W + 4), None, HOP_LENGTH
        self.target = self.right_spot                    # hops back in from the edge
        self.say(f"I'm back! You focused for {mins} minute{'s' if mins != 1 else ''}. "
                 "Time for a little break!", seconds=10)

    def animate(self):
        t = time.time()
        if self.mode == "roam":                          # you're away: hop all over the screen
            self._roam_step(t)
            self.root.after(33, self.animate)
            return
        if self.mode == "away":                          # floating somewhere during your focus time
            self._check_mouse(t, 0)
            if t >= self.away_until:
                self.come_back()
            self.root.after(250, self.animate)
            return
        if t - self.frame_t > 300 and self.mode == "normal":   # laptop was asleep for a while
            self.root.after(500, self.greet)
        self.frame_t = t
        dt, self.last_t = min(t - self.last_t, 0.1), t
        if self.mode == "leaving" and self._leaving_step(t):
            return                                     # gone home

        if t > self.next_blink:
            self.blink_until = t + 0.15
            self.next_blink = t + random.uniform(2.5, 6)
        blinking = t < self.blink_until
        talking = t < self.talk_until and int(t * 8) % 2 == 0

        if self.restless and self.mode == "normal" and self.target is None and self.hop is None:
            self.start_walk(force=True)                # been on the desktop too long: hop about

        if self.mode == "trip":
            self._placed = None
            self._trip_step(t)
        else:
            hop = self._hop(t)
            if hop:
                height, frame, squash = hop
                self.set_look((frame, blinking, talking))
                self.place(bob=height, squash=squash)
                self._placed = None
            elif self.music and DANCE_TO_MUSIC and self.mode == "normal":
                self._dance(t)
            elif t < getattr(self, "party_until", 0) and self.mode == "normal":   # happy flip!
                p = 1 - (self.party_until - t) / 1.6
                q = min(p / 0.6, 1)
                self.set_look(("jump" if 0.05 < q < 0.95 else "sit", "happy", True))
                self.place(bob=self._arc(q, 7 * PIXEL), angle=360 * q if 0.05 < q < 0.95 else 0)
            else:                                      # just sitting and blinking
                self.set_look(("sit", blinking, talking))
                self.place()

        self._check_mouse(t, dt)
        self._move_particles(t, dt)
        self.root.after(33, self.animate)

    # ---------- tripping ----------
    def _check_mouse(self, t, dt):
        r = self.root
        try:
            px, py = r.winfo_pointerxy()
            lx, ly = px - r.winfo_rootx(), py - r.winfo_rooty()
        except tk.TclError:
            return
        if self.mode in ("normal", "trip", "away"):     # mouse in the bottom-left corner?
            self.set_button(px < 170 and py > r.winfo_screenheight() - (120 if IS_WIN else 70))
        prev, self.prev_ptr = self.prev_ptr, (lx, ly)
        if not prev or self.dragging or self.mode != "normal" or t < self.trip_cooldown or dt <= 0:
            return
        dx, dy = lx - prev[0], ly - prev[1]
        if math.hypot(dx, dy) / dt < 500:              # mouse has to be moving fast
            return
        x0, x1 = self.x, self.x + self.pw
        y0, y1 = self.base - 5 * PIXEL, self.base + 4  # around Pickle's feet
        for i in range(11):
            sx, sy = prev[0] + dx * i / 10, prev[1] + dy * i / 10
            if x0 <= sx <= x1 and y0 <= sy <= y1:
                if self.target is not None:
                    d = 1 if self.target > self.x else -1   # tumbles forward
                else:
                    d = -1 if dx > 0 else 1                 # legs swept away, falls back
                self.trip(d)
                return

    def trip(self, direction):
        self.mode = "trip"
        self.target, self.hop = None, None
        self.trip_dir = direction
        self.trip_t0 = time.time()
        self.ouch = self.c.create_text(0, 0, text=random.choice(["CROAK!", "HEY!", "ribbit?!", "rude!!"]),
                                       font=(UI_FONT, 11, "bold"), fill="#D33A5A",
                                       state="hidden", tags=("fx",))
        self.stars = [self.c.create_rectangle(0, 0, 0, 0, fill="#F2C94C", outline=OUTLINE_COLOR,
                                              state="hidden", tags=("fx",)) for _ in range(3)]

    def _trip_step(self, t):
        d, e = self.trip_dir, t - self.trip_t0
        middle = (self.pw / 2, self.ph / 2)
        if e < 0.35:                                   # flips over onto its back
            p = e / 0.35
            angle, height = 180 * d * p, 6 * PIXEL * 4 * p * (1 - p)
            frame = "jump"
        elif e < 1.9:                                  # legs wiggling in the air
            angle, height = 180 * d, 0
            frame = "jump" if int(t * 7) % 2 else "sit"
        elif e < 2.3:                                  # flips back over
            p = (e - 1.9) / 0.4
            angle, height = 180 * d + 180 * d * p, 6 * PIXEL * 4 * p * (1 - p)
            frame = "jump"
        else:
            self.mode = "normal"
            self.trip_cooldown = t + 2
            self.c.delete("fx")
            return
        lying = 0.35 <= e < 1.9
        self.set_look((frame, lying, e < 1.2))
        self.place(angle=angle, pivot=middle, bob=height)
        hx, hy = self.x + self.pw / 2, self.base - self.ph - 6
        self.c.coords(self.ouch, hx, hy - 16)
        self.c.itemconfigure(self.ouch, state="normal" if e < 1.0 else "hidden")
        for i, s in enumerate(self.stars):
            a = t * 6 + i * 2.1
            sx, sy = hx + 5 * PIXEL * math.cos(a), hy + PIXEL * math.sin(a)
            self.c.coords(s, sx - 2, sy - 2, sx + 2, sy + 2)
            self.c.itemconfigure(s, state="normal" if lying else "hidden")
        self.c.tag_raise("fx")

    # ---------- dancing ----------
    def _music_loop(self):
        while True:
            self.q.put(("music", now_playing(), system_volume()))
            time.sleep(3)

    # ---------- dances ----------
    # Each dance returns: (pose, eyes, mouth, height, spin angle, side step, seconds between music notes)
    def song_time(self, t):
        """Seconds into the current song right now (guessed between checks)."""
        seen = getattr(self, "song_seen", None)
        return None if seen is None else self.song_pos + (t - seen)

    def beat_time(self, t, style):
        """A clock for the dance that ticks in step with the song's beats (when we know them)."""
        bpm, base = getattr(self, "bpm", None), STYLE_BEATS.get(style)
        song_t = self.song_time(t)
        if not bpm or not base or song_t is None:
            return t                                   # don't know the beat: freestyle
        beat = 60.0 / bpm
        steps = min((0.5, 1, 2), key=lambda m: abs(m * beat - base))   # half, single or double time
        return song_t / (steps * beat) * base

    def _dance(self, t):
        move = getattr(self, "_dance_" + self.dance_style, self._dance_happy)
        frame, eyes, mouth, height, angle, dx, gap = move(self.beat_time(t, self.dance_style))
        # how loud the music is changes how big the moves are (eases in, no sudden jumps)
        target = getattr(self, "energy_target", 1.0)
        self.energy = getattr(self, "energy", 1.0) + (target - getattr(self, "energy", 1.0)) * 0.05
        k = self.energy
        if k < 0.05:                                   # muted: just a tiny happy bop
            frame, angle, dx, height = "sit", 0, 0, 0.5 * PIXEL * abs(math.sin(t * 3))
            gap = 99
        elif k < 0.65 and angle:                       # quiet: no big flips, just the groove
            angle, frame = 0, "sit"
        height *= k
        dx *= min(k, 1.3)
        self.set_look((frame, eyes, mouth))
        self.place(bob=height, angle=angle, dx=dx)
        if t > getattr(self, "next_note", 0):
            self.next_note = t + gap / max(k, 0.3)    # louder = more music notes
            self._add_note()

    @staticmethod
    def _arc(p, h):                                    # a nice up-and-down curve for a hop
        return h * 4 * p * (1 - p)

    def _dance_slow(self, t):                          # R&B / soul: slow side-to-side groove
        beat = t / 0.85
        dx = 2 * PIXEL * math.sin(beat * math.pi / 2)
        return "sit", "happy", False, 0.6 * PIXEL * math.sin((beat % 1) * math.pi), 0, dx, 2.2

    def _dance_happy(self, t):                         # pop: three hops, then a big flip
        beat = t / DANCE_BEAT
        cycle, pos = divmod(beat, 5)
        if pos < 3:
            p = pos % 1
            return ("jump" if 0.25 < p < 0.75 else "sit"), "happy", True, self._arc(p, 2 * PIXEL), 0, 0, 1.2
        p = (pos - 3) / 2
        spin = 1 if int(cycle) % 2 == 0 else -1
        flying = 0.08 < p < 0.92
        return ("jump" if flying else "sit"), "happy", True, self._arc(p, 7 * PIXEL), \
            (360 * p * spin if flying else 0), 0, 1.2

    def _dance_hype(self, t):                          # hip-hop: fast bounce in shades, quick spin
        beat = t / 0.3
        cycle, pos = divmod(beat, 6)
        p = pos % 1
        if pos < 5:
            return ("jump" if 0.2 < p < 0.8 else "squat"), "shades", True, self._arc(p, 3 * PIXEL), 0, 0, 0.8
        return "jump", "shades", True, self._arc(p, 5 * PIXEL), (360 * p if 0.1 < p < 0.9 else 0), 0, 0.8

    def _dance_afro(self, t):                          # afrobeats: low bouncy groove, side steps, leg kicks
        beat = t / 0.45
        n, p = int(beat), beat % 1
        step = n % 8
        if step == 7:                                  # little kick hop to finish the 8-count
            return ("kickR" if (n // 8) % 2 == 0 else "kickL"), "shades", True, self._arc(p, 3 * PIXEL), 0, 0, 1.0
        dx = 2 * PIXEL * (-1, -1, 0, 1, 1, 0, 0)[step]
        frame = "squat" if p < 0.45 else "sit"         # dip down on every beat
        return frame, "shades", True, self._arc(p, 0.8 * PIXEL), 0, dx, 1.0

    def _dance_latin(self, t):                         # salsa / reggaeton: quick side steps and a spin
        beat = t / 0.38
        n, p = int(beat), beat % 1
        step = n % 8
        if step in (6, 7):                             # twirl over two beats
            q = ((n % 2) + p) / 2
            return "jump", "happy", True, self._arc(q, 2 * PIXEL), 360 * q, 0, 1.0
        dx = 2 * PIXEL * (-1, 0, 1, 0, -1, 1)[step]
        return ("squat" if p < 0.3 else "sit"), "happy", True, self._arc(p, PIXEL), 0, dx, 1.0

    def _dance_reggae(self, t):                        # reggae / dancehall: laid-back off-beat bob
        beat = t / 0.6
        p = beat % 1
        off = max(0.0, math.sin((p - 0.5) * 2 * math.pi)) if p > 0.5 else 0
        dx = 1.5 * PIXEL * math.sin(beat * math.pi / 4)
        return ("squat" if off > 0.5 else "sit"), "closed", False, off * PIXEL, 0, dx, 1.8

    def _dance_kpop(self, t):                          # k-pop: sharp 8-count choreography
        beat = t / 0.35
        n, p = int(beat), beat % 1
        step = n % 8
        if step == 0:
            return "sit", "open", True, 0, 0, -3 * PIXEL, 1.0       # snap left
        if step == 1:
            return "sit", "open", True, 0, 0, 3 * PIXEL, 1.0        # snap right
        if step in (2, 3):
            return "jump", "happy", True, self._arc(p, 3 * PIXEL), 0, 0, 1.0
        if step == 4:
            return "squat", "open", True, 0, 0, 0, 1.0
        if step in (5, 6):
            q = ((step - 5) + p) / 2
            return "jump", "open", True, self._arc(q, 4 * PIXEL), -360 * q, 0, 1.0
        return "kickR", "happy", True, PIXEL, 0, 0, 1.0             # final pose!

    def _dance_rave(self, t):                          # electronic: fast pumping, double flip on the drop
        beat = t / 0.25
        cycle, pos = divmod(beat, 16)
        if pos < 14:
            p = pos % 1
            return ("squat" if p < 0.5 else "jump"), "shades", True, self._arc(p, 2 * PIXEL), 0, 0, 0.6
        q = (pos - 14) / 2                             # the drop!
        flying = 0.05 < q < 0.95
        return ("jump" if flying else "squat"), "shades", True, self._arc(q, 9 * PIXEL), \
            (720 * q if flying else 0), 0, 0.6

    def _dance_rock(self, t):                          # rock / metal: big jumps with leg kicks
        beat = t / 0.3
        n, p = int(beat), beat % 1
        if n % 8 == 7:
            return "jump", "open", True, self._arc(p, 6 * PIXEL), 360 * p if 0.1 < p < 0.9 else 0, 0, 0.7
        flying = 0.2 < p < 0.8
        frame = ("kickL" if n % 2 else "kickR") if flying else "squat"
        return frame, "open", True, self._arc(p, 4 * PIXEL), 0, 0, 0.7

    def _dance_disco(self, t):                         # disco / funk: kick, dip, kick, spin
        beat = t / 0.4
        n, p = int(beat), beat % 1
        step = n % 8
        if step == 7:
            return "jump", "happy", True, self._arc(p, 3 * PIXEL), -360 * p, 0, 1.0
        frame = ("kickR", "squat", "kickL", "squat")[step % 4]
        dx = 2 * PIXEL * (1, 0, -1, 0)[step % 4]
        return frame, "happy", True, self._arc(p, 1.5 * PIXEL) if "kick" in frame else 0, 0, dx, 1.0

    def _dance_country(self, t):                       # country / folk: hoedown kicks
        beat = t / 0.4
        n, p = int(beat), beat % 1
        if n % 8 == 7:
            return "jump", "happy", True, self._arc(p, 4 * PIXEL), 360 * p if 0.1 < p < 0.9 else 0, 0, 1.2
        flying = 0.15 < p < 0.85
        frame = ("kickL" if n % 2 else "kickR") if flying else "sit"
        return frame, "happy", True, self._arc(p, 2 * PIXEL), 0, 0, 1.2

    def _dance_float(self, t):                         # classical: floats up like a ballerina, slow twirl
        height = 3 * PIXEL + 1.5 * PIXEL * math.sin(t * 1.4)
        cycle = t % 9
        angle = 360 * (cycle - 7) / 2 if cycle > 7 else 0
        return "jump", "closed", False, height, angle, 0, 2.5

    def _pick_dance(self, info):
        song, artist, genre = info[:3]
        style = ARTIST_DANCES.get(artist)
        if not style:
            try:
                genre = genre or look_up_genre(song, artist)
            except Exception as ex:
                log(f"genre look-up failed: {ex}")
            style = dance_for(genre) if genre else "happy"
            log(f"{song} by {artist}: genre '{genre}' -> {style} dance")
        bpm = None
        try:
            bpm = look_up_bpm(song, artist)
            log(f"{song}: {bpm} beats per minute" if bpm else f"{song}: speed unknown, dancing freestyle")
        except Exception as ex:
            log(f"bpm look-up failed: {ex}")
        self.q.put(("dance", song, style, bpm))

    def _add_note(self):
        side = random.choice((-1, 1))
        item = self.c.create_text(self.center_x + side * 4 * PIXEL, self.base - self.ph,
                                  text=random.choice("♪♫"), font=(UI_FONT, 13, "bold"),
                                  fill=random.choice((FROG_GREEN, "#F08AA8", "#5BB8E8")), tags=("fx2",))
        self.particles.append({"item": item, "vx": side * 12, "vy": -20, "end": time.time() + 1.4})

    def _move_particles(self, t, dt):
        keep = []
        for p in self.particles:
            if t > p["end"]:
                self.c.delete(p["item"])
                continue
            self.c.move(p["item"], p["vx"] * dt, p["vy"] * dt)
            keep.append(p)
        self.particles = keep

    # ---------- going home ----------
    def leave(self, focus=False):
        if self.mode in ("leaving", "away"):
            return
        self.mode = "leaving"
        self.focusing = focus
        self.set_button(False)
        self.c.delete("fx")
        self.target, self.hop = None, None
        if focus:
            self.say(f"Focus time! See you in {FOCUS_MINUTES} minutes. You've got this!")
        else:
            self.say(f"Bye bye! Good luck studying, {YOUR_NAME}!")
        self.drift_dir = 1                               # always floats off to the right
        self.pad_x = self.x + self.pw + 8
        room_needed = self.W - self.pad_w - 4 - self.pw - 8
        make_room = self.x > room_needed                 # too close to the edge: hop left first
        if self.drift_dir > 0:                       # just a small puddle, open to the side it floats off
            self.pond_x0, self.pond_x1 = min(self.x, self.pad_x) - 10, self.W + 4
        else:
            self.pond_x0, self.pond_x1 = -4, max(self.x + self.pw, self.pad_x + self.pad_w) + 10
        self.hop_from = self.x
        self.leave_stage, self.stage_t0 = "water", time.time()
        if make_room:
            self.target, self.hop_len = float(room_needed), HOP_LENGTH
            self.leave_stage = "makeroom"

    def _leaving_step(self, t):
        """Lily pad pops up, frog hops on and floats away. Returns True."""
        st, e = self.leave_stage, t - self.stage_t0
        dt = min(t - getattr(self, "_lt", t), 0.1)
        self._lt = t
        deep = 6 * PIXEL
        on_pad_x = self.pad_x + (self.pad_w - self.pw) / 2
        blinking = t < self.blink_until or (t > self.next_blink and self._blink_now(t))
        talking = t < self.talk_until and int(t * 8) % 2 == 0

        self.c.itemconfigure(self.shadow, state="hidden")
        if st == "makeroom":                         # a couple of hops left, to make room for the pad
            hop = self._hop(t)
            if hop:
                height, frame, squash = hop
                self.set_look((frame, blinking, talking))
                self.place(bob=height)
            else:
                self.pad_x, self.hop_from = self.x + self.pw + 8, self.x
                self.leave_stage, self.stage_t0 = "pad", t
        elif st == "water":                          # (no water any more) straight to the lily pad
            self.leave_stage, self.stage_t0 = "pad", t
        elif st == "pad":                            # lily pad pops up
            p = min(e / 0.35, 1)
            self.draw_pond(t, deep, self.pad_x, pad_rise=p)
            self.set_look(("sit", blinking, talking))
            self.place()
            if p >= 1:
                self.leave_stage, self.stage_t0 = "hop", t
        elif st == "hop":                            # boing, onto the pad
            p = min(e / 0.5, 1)
            pad_top = self.draw_pond(t, deep, self.pad_x)
            land = self.base - (pad_top + 2.5 * PIXEL)
            start = 0
            self.x = self.hop_from + (on_pad_x - self.hop_from) * p
            height = start + (land - start) * p + 7 * PIXEL * 4 * p * (1 - p)
            self.set_look(("jump" if 0.1 < p < 0.9 else "sit", False, False))
            self.place(bob=height, squash=1.06 if p < 1 else 0.85)
            self.c.itemconfigure(self.shadow, state="hidden")
            if p >= 1:
                self.leave_stage, self.stage_t0 = "wave", t
                self.say(random.choice(["Bye bye!", "See you later!", "Ribbit, bye!"]))
        elif st in ("wave", "drift"):                # floating away
            lift = 0.0
            if st == "drift":
                speed = 25 + 160 * e
                self.pad_x += self.drift_dir * speed * dt
                lift = min(e * 30, 5 * PIXEL)           # the pad floats up a little as it flies off
            elif e > 0.9:
                self.leave_stage, self.stage_t0 = "drift", t
                self.hide_bubble()
            pad_top = self.draw_pond(t, deep, self.pad_x, lift=lift)
            self.x = self.pad_x + (self.pad_w - self.pw) / 2
            self.set_look(("sit", blinking, talking))
            self.place(bob=self.base - (pad_top + 2.5 * PIXEL), squash=1 + 0.03 * math.sin(t * 7))
            self.c.itemconfigure(self.shadow, state="hidden")
            if self.pad_x > self.W + 10 or self.pad_x + self.pad_w < -10:
                self.hide_pip()
                self.leave_stage, self.stage_t0 = "drain", t
        elif st == "drain":                          # all gone
            self.draw_pond(t, 0)
            if e > 0.3:
                if getattr(self, "focusing", False):   # focus session: come back later
                    self.mode = "away"
                    self.away_until = t + FOCUS_MINUTES * 60
                    self.set_button_label("end focus")
                    self.root.after(33, self.animate)
                    return True
                self.root.destroy()
                return True

        self._move_particles(t, dt)
        self.root.after(33, self.animate)
        return True

    def _blink_now(self, t):
        self.blink_until = t + 0.15
        self.next_blink = t + random.uniform(2.5, 6)
        return True

    # ---------- speech bubble ----------
    def say(self, text, link=None, choices=None, seconds=BUBBLE_SECONDS):
        """Show a speech bubble. choices = [(button label, action), ...] shown as buttons."""
        c = self.c
        c.delete("bubble")
        c.update_idletasks()                           # wipe the old bubble before drawing the new one
        self.link = link
        x, w = 28, self.W - 64
        y = self.bubble_bottom - 10
        for label, action in reversed(choices or []):     # buttons, from the bottom up
            if len(label) > 40:
                label = label[:38] + "..."
            tags = ("bubble", "choice", "choice:" + action)
            c.create_rectangle(x, y - 22, x + w, y, fill="#F1ECFF", outline=OUTLINE_COLOR, width=2, tags=tags)
            c.create_text(x + 9, y - 11, anchor="w", text=label, font=CHOICE_FONT, fill="#2B2B3A", tags=tags)
            y -= 27
        hint = "tap here to read  ·  tap me for more" if link else ""
        h = c.create_text(x, y, anchor="sw", text=hint, width=w, font=SMALL_FONT, fill="#8A8A99", tags=("bubble",))
        top = c.bbox(h)[1] - 4 if hint else y - (2 if choices else 0)
        m = c.create_text(x, top, anchor="sw", text=text, width=w, font=FONT, fill="#2B2B3A", tags=("bubble",))
        x1, y1, x2, y2 = 14, max(4, c.bbox(m)[1] - 12), self.W - 14, self.bubble_bottom
        self.tail = c.create_polygon(0, 0, 0, 0, 0, 0, fill="white", outline=OUTLINE_COLOR,
                                     width=3, joinstyle="miter", tags=("bubble",))
        c.create_rectangle(x1, y1, x2, y2, fill="white", outline=OUTLINE_COLOR, width=3, tags=("bubble",))
        self.seam = c.create_line(0, 0, 0, 0, fill="white", width=4, tags=("bubble",))
        self._move_tail()
        c.tag_raise("choice")
        c.tag_raise(h)
        c.tag_raise(m)
        c.tag_raise("blob")

        self.talk_until = time.time() + 2.0
        if self.hide_job:
            self.root.after_cancel(self.hide_job)
        self.hide_job = self.root.after(seconds * 1000, self.hide_bubble)

    # ---------- asking what you need ----------
    MENU = [("Help with work", "workmenu"), ("My tasks", "taskmenu"),
            ("Music", "musicmenu"), ("More...", "moremenu")]           # tap me again to close

    def greet(self):
        if self.mode != "normal":
            return
        first_time = not self.state.get("last_seen")
        hello = greeting(YOUR_NAME, self.state.get("last_seen"))
        self._remember_time(repeat=False)
        if first_time:
            hello += " Tap me whenever you need something!"
        self.say(hello, seconds=GREETING_SECONDS + (4 if first_time else 0))   # just a quick hello

    def ask_menu(self):
        if self.c.find_withtag(f"choice:{self.MENU[0][1]}"):   # menu already open: tapping again closes it
            self.hide_bubble()
            return
        self.say(random.choice(["What can I do for you?", "Need anything?", "How can I help?"]),
                 choices=self.MENU, seconds=15)

    def _remember_time(self, repeat=True):
        self.state["last_seen"] = time.time()
        save_state(self.state)
        if repeat:
            self.root.after(60_000, self._remember_time)

    def ask(self, title, info, ok="OK", tall=False):
        """Pop up a small box to type something. Returns the text, or None."""
        if USING_COCOA:
            answer = tk.ask_text(title, info, ok=ok, tall=tall)
            return answer[0] if answer and answer[0] else None
        from tkinter import simpledialog
        return simpledialog.askstring(title, info, parent=self.root) or None

    def choose(self, action):
        if action == "workmenu":
            self.say("Help with...", choices=[("Ask Claude a question", "work"), ("A job application", "job"),
                                              (f"Focus for {FOCUS_MINUTES} minutes", "focus"),
                                              ("Back", "menu")], seconds=15)
        elif action == "moremenu":
            more = [] if IS_WIN else [("Catch me up on emails", "emails")]   # email needs the Mac Mail app
            self.say("More stuff:", choices=more + [("Tech news", "news"), ("Open my favourites", "favs"),
                                                    ("Back", "menu")], seconds=15)
        elif action == "catchup":
            self.say("Catch you up on...", choices=[("My emails", "emails"), ("Tech news", "news"),
                                                    ("Back", "menu")], seconds=15)
        elif action == "emailnext":
            self.next_email(fresh=False)
        elif action == "emails":
            self.next_email()
        elif action == "emailclaude":
            self.emails_to_claude()
        elif action == "musicmenu":
            self.say("Music!", choices=[("Play a song...", "playsong"), ("Pause / play", "playpause"),
                                        ("Next song", "nextsong"), ("Back", "menu")], seconds=15)
        elif action == "playsong":
            name = self.ask("Play a song", "What do you want to hear? (song, artist, or both)", ok="Play")
            if name:
                play_song(name)
                self.say(f"Opening \"{name}\" in Spotify. Hit play and I'll dance!", seconds=6)
        elif action == "playpause":
            threading.Thread(target=music_control, args=("playpause",), daemon=True).start()
            self.say("Done!", seconds=2)
        elif action == "nextsong":
            threading.Thread(target=music_control, args=("next track",), daemon=True).start()
            self.say("Ooh, what's next?", seconds=3)
        elif action == "taskmenu":
            self.say("Your tasks:", choices=[("See today's tasks", "tasks"), ("Add a task", "addtask"),
                                             ("Back", "menu")], seconds=15)
        elif action == "menu":
            self.ask_menu()
        elif action == "addtask":
            self.add_task()
        elif action == "focus":
            self.leave(focus=True)
        elif action == "job":
            self.job_help()
        elif action == "favs":
            self.say("Where to?", choices=[(name, f"fav:{i}") for i, (name, _) in enumerate(FAVOURITES[:5])]
                     + [("Back", "menu")], seconds=15)
        elif action.startswith("fav:"):
            i = int(action[4:])
            if 0 <= i < len(FAVOURITES):
                open_favourite(FAVOURITES[i][1])
                self.say(f"Opening {FAVOURITES[i][0]}!", seconds=3)
        elif action == "later":
            self.say(random.choice(["Okay! I'll be right here.", "No problem! Tap me if you need me."]), seconds=4)
        elif action == "news":
            self.next_news()
        elif action == "work":
            self.hide_bubble()
            self.open_chat()
        elif action == "tasks":
            self.show_tasks()
        elif action == "plan":
            self.plan_day()
        elif action == "todoist":
            webbrowser.open("https://app.todoist.com/app/today")
        elif action == "todoist_key":
            self.ask_for_key("Connect Todoist",
                             "1. Click the button to open Todoist's settings.\n"
                             "2. Under 'API token', click Copy.\n3. Paste it below and click Save.",
                             "https://app.todoist.com/app/settings/integrations/developer",
                             TODOIST_KEY_FILE, self.show_tasks)
        elif action.startswith("done:"):
            task = next((t for t in self.tasks if t["id"] == action[5:]), None)
            if task:
                threading.Thread(target=self._tick, args=(task,), daemon=True).start()
        elif action == "undo" and self.last_done:
            threading.Thread(target=self._tick, args=(self.last_done, True), daemon=True).start()

    def add_task(self):
        token = read_key(TODOIST_KEY_FILE, "TODOIST_API_TOKEN")
        if not token:
            self.say("Connect Todoist first and I can add tasks for you!",
                     choices=[("Connect Todoist", "todoist_key"), ("Not now", "later")], seconds=30)
            return
        text = self.ask("Add a task", "What do you need to do? You can add when, like "
                        "\"email prof tomorrow at 3pm\".", ok="Add")
        if not text:
            return
        self.say("Adding it...", seconds=5)
        def work():
            try:
                todoist_add(token, text)
                self.q.put(("added", text, True))
            except Exception as ex:
                log(f"todoist add failed: {ex}")
                self.q.put(("added", text, False))
        threading.Thread(target=work, daemon=True).start()

    def job_help(self):
        posting = self.ask("Job application help",
                           "Paste the job posting (or its link). I'll open Claude ready to help you "
                           "tailor your resume and cover letter.", ok="Open in Claude", tall=True)
        if not posting:
            return
        open_in_claude("Hi Claude! Can you help me with a job application? Please help me tailor my "
                       "resume and write a short, natural cover letter for this role. Ask me for my "
                       "resume or anything else you need first. Use simple, clear English.\n\n"
                       f"Job posting:\n{posting}")
        self.say("Claude's ready with your job post. Good luck!", seconds=6)

    # ---------- Todoist tasks ----------
    def show_tasks(self):
        token = read_key(TODOIST_KEY_FILE, "TODOIST_API_TOKEN")
        if not token:
            self.say("I can show your Todoist tasks once you connect it. It takes 30 seconds!",
                     choices=[("Connect Todoist", "todoist_key"), ("Not now", "later")], seconds=60)
            return
        self.say("Let me check your Todoist...")
        def work():
            try:
                self.q.put(("tasks", todoist_today(token)))
            except Exception as ex:
                log(f"todoist failed: {ex}")
                self.q.put(("tasks", None))
        threading.Thread(target=work, daemon=True).start()

    def _show_task_list(self, tasks):
        if tasks is None:
            self.say("Hmm, I couldn't reach Todoist. Check your Wi-Fi, or reconnect it?",
                     choices=[("Reconnect Todoist", "todoist_key"), ("Not now", "later")], seconds=60)
            return
        self.tasks = tasks
        if not tasks:
            self.say(f"Nothing due today, {YOUR_NAME}! Enjoy it!", choices=[("Open Todoist", "todoist")])
            return
        shown = tasks[:4]
        more = len(tasks) - len(shown)
        text = f"You have {len(tasks)} thing{'s' if len(tasks) != 1 else ''} today. Tap one when it's done!"
        if more:
            text += f" (+{more} more in Todoist)"
        choices = [(("[ ] " + ("LATE: " if t["late"] else "") + t["content"]), "done:" + t["id"]) for t in shown]
        choices += [("Plan my day with Claude", "plan")]
        self.say(text, choices=choices, seconds=30)

    def _tick(self, task, undo=False):
        token = read_key(TODOIST_KEY_FILE, "TODOIST_API_TOKEN")
        try:
            todoist_request(token, f"/tasks/{task['id']}/{'reopen' if undo else 'close'}", method="POST")
            self.q.put(("ticked", task, undo))
        except Exception as ex:
            log(f"todoist tick failed: {ex}")
            self.q.put(("ticked", None, undo))

    def _after_tick(self, task, undo):
        if task is None:
            self.say("Oops, Todoist didn't let me change that. Try again in a bit?", seconds=6)
        elif undo:
            self.last_done = None
            self.tasks.append(task)
            self.say(f"No worries, \"{task['content']}\" is back on your list.", seconds=6)
        else:
            self.last_done = task
            self.tasks = [t for t in self.tasks if t["id"] != task["id"]]
            left = len(self.tasks)
            cheer = random.choice(["Yay!", "Amazing!", "Look at you go!", "Nice work!"])
            more = f" {left} left." if left else " That's everything. You're a star!"
            self.say(f"{cheer} Ticked off \"{task['content']}\".{more}",
                     choices=[("Show my list", "tasks"), ("Oops, undo", "undo")], seconds=8)
            self.celebrate()

    def celebrate(self):
        """A happy little flip when you finish something."""
        self.party_until = time.time() + 1.6

    def plan_day(self):
        names = "\n".join(f"- {t['content']}" + (" (overdue)" if t["late"] else "") for t in self.tasks)
        open_in_claude("Hi Claude! Can you help me plan my day? Here are my tasks for today:\n"
                       f"{names}\n\nPlease suggest an order and rough time blocks, in simple English.")
        self.say("I opened Claude with your list. Good luck today!", seconds=6)

    # ---------- asking Claude ----------
    def open_chat(self):
        if USING_COCOA:
            answer = tk.ask_text("Ask Claude",
                                 "What do you need help with? I'll open the Claude app with your question "
                                 "typed in, ready to send.", ok="Open in Claude",
                                 checkbox="Include my tasks for today" if self.tasks else None, tall=True)
            if answer and answer[0]:
                text, with_tasks = answer
                if with_tasks and self.tasks:
                    text += "\n\nMy tasks today:\n" + "\n".join("- " + t["content"] for t in self.tasks)
                open_in_claude(text)
                self.say("I opened Claude with your question. Just press Enter there!", seconds=6)
            return
        if self.chat_win is not None and self.chat_win.winfo_exists():
            self.chat_win.deiconify()
            self.chat_win.lift()
            return
        key = load_api_key()
        win = self.chat_win = tk.Toplevel(self.root)
        win.title(f"Ask Claude (via {BUDDY_NAME})")
        win.attributes("-topmost", True)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        win.geometry(f"380x430+{sw - 400}+{max(40, sh - 430 - self.H - 60)}")
        tk.Label(win, text="What do you need help with?", font=(UI_FONT, 14, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        log_box = tk.Text(win, height=12, wrap="word", font=(UI_FONT, 12), relief="flat",
                          bg="#F6F4FB", padx=8, pady=6)
        log_box.pack(fill="both", expand=True, padx=12)
        log_box.insert("end", "Type your question below." + (
            "\nClaude will answer right here." if key else
            "\nI'll open the Claude app with it, ready to send.") + "\n")
        log_box.configure(state="disabled")
        entry = tk.Text(win, height=3, wrap="word", font=(UI_FONT, 12), relief="solid", bd=1)
        entry.pack(fill="x", padx=12, pady=(8, 4))
        entry.focus_set()
        with_tasks = tk.BooleanVar(value=False)
        tk.Checkbutton(win, text="Include my tasks for today", variable=with_tasks).pack(anchor="w", padx=12)
        row = tk.Frame(win)
        row.pack(fill="x", padx=12, pady=(4, 12))

        def question():
            text = entry.get("1.0", "end").strip()
            if text and with_tasks.get() and self.tasks:
                text += "\n\nMy tasks today:\n" + "\n".join("- " + t["content"] for t in self.tasks)
            return text

        def add(who, text):
            log_box.configure(state="normal")
            log_box.insert("end", f"\n{who}: {text}\n")
            log_box.see("end")
            log_box.configure(state="disabled")

        def send_to_app():
            text = question()
            if text:
                open_in_claude(text)
                entry.delete("1.0", "end")
                add(BUDDY_NAME, "Opened Claude with your question. Just press Enter there!")

        def ask_here():
            text = question()
            if not text:
                return
            entry.delete("1.0", "end")
            add("You", text)
            self.chat_history.append({"role": "user", "content": text})
            add(BUDDY_NAME, "Thinking...")
            def work():
                system = (f"You are {BUDDY_NAME}, a cheerful little frog desk buddy helping {YOUR_NAME}, "
                          "a master's student in analytics. Answer in simple, everyday English with no jargon. "
                          "Be warm, clear and practical. Keep answers short unless asked for more.")
                try:
                    answer = ask_claude(load_api_key(), self.chat_history[-12:], system)
                except Exception as ex:
                    log(f"claude chat failed: {ex}")
                    answer = None
                self.q.put(("chat", answer, add))
            threading.Thread(target=work, daemon=True).start()

        if key:
            tk.Button(row, text="Ask", command=ask_here, width=8).pack(side="left")
            entry.bind("<Return>", lambda e: (ask_here(), "break")[1])
        else:
            entry.bind("<Return>", lambda e: (send_to_app(), "break")[1])
        tk.Button(row, text="Open in Claude app", command=send_to_app).pack(side="left", padx=6)

    def ask_for_key(self, title, help_text, url, path, on_saved):
        if USING_COCOA:
            webbrowser.open(url)
            answer = tk.ask_text(title, help_text.replace("Click the button to open", "I opened")
                                 .replace("1. ", "").replace("2. ", "").replace("3. ", ""),
                                 ok="Save", secret=True)
            if answer and answer[0]:
                save_key(path, answer[0])
                on_saved()
            return
        win = tk.Toplevel(self.root)
        win.title(title)
        win.attributes("-topmost", True)
        tk.Label(win, text=help_text, justify="left", wraplength=340).pack(anchor="w", padx=14, pady=(14, 8))
        tk.Button(win, text="Open the page", command=lambda: webbrowser.open(url)).pack(anchor="w", padx=14)
        box = tk.Entry(win, width=40, show="•")
        box.pack(padx=14, pady=10)
        def save():
            if box.get().strip():
                save_key(path, box.get())
                win.destroy()
                on_saved()
        tk.Button(win, text="Save", command=save).pack(pady=(0, 14))
        box.focus_set()

    def _move_tail(self):
        if self.tail is None:
            return
        y2 = self.bubble_bottom
        bx = min(max(self.center_x, 60), self.W - 60)
        tip = min(max(self.center_x, 40), self.W - 40)
        self.c.coords(self.tail, bx - 13, y2 - 2, bx + 13, y2 - 2, tip, y2 + 16)
        self.c.coords(self.seam, bx - 11, y2, bx + 11, y2)

    def hide_bubble(self):
        self.c.delete("bubble")
        self.c.update_idletasks()
        self.link = None
        self.tail = self.seam = None

    # ---------- news ----------
    def refresh(self):
        threading.Thread(target=lambda: self.q.put(("news", fetch_all())), daemon=True).start()

    def _refresh_loop(self):
        while True:
            time.sleep(REFRESH_EVERY_MIN * 60)
            self.q.put(("news", fetch_all()))

    def next_news(self):
        if self.mode in ("leaving", "away"):
            return
        if not self.items:
            self.say("I don't have news yet... I'm still looking! Try again in a moment.")
            self.refresh()
            return
        unseen = [i for i in self.items if i["link"] not in self.seen]
        if not unseen:
            self.say("You're all caught up! I'll find more news soon.")
            self.refresh()
            return
        item = unseen[0]
        self.seen.add(item["link"])
        self.say("Hmm, let me read this one...")
        threading.Thread(target=self._prepare, args=(item,), daemon=True).start()

    # ---------- emails ----------
    def next_email(self, fresh=True):
        if self.mode in ("leaving", "away"):
            return
        if fresh or getattr(self, "emails", None) is None:
            self.say("Checking your inbox...", seconds=30)
            threading.Thread(target=lambda: self.q.put(("emails", read_emails())), daemon=True).start()
            return
        seen = getattr(self, "seen_emails", set())
        left = [e for e in self.emails if e["link"] not in seen]
        if not left:
            self.say("That's everything! You're all caught up on emails.", seconds=6)
            return
        e = left[0]
        seen.add(e["link"]); self.seen_emails = seen
        gist = email_gist(e["body"])
        text = f"From {e['from']}: {e['subject']}." + (f" {gist}" if gist else "")
        if len(text) > 200:
            text = text[:200].rsplit(" ", 1)[0] + "..."
        more = len(left) - 1
        choices = [("Next email" + (f" ({more} more)" if more else ""), "emailnext")] if more else []
        self.say(text, e["link"],
                 choices=choices + [("Summarise all in Claude", "emailclaude"), ("Thanks, that's all", "later")],
                 seconds=25)

    def _got_emails(self, emails):
        if emails is None:
            self.say("I can't see your emails. Add your email account to the Mail app, "
                     "then let me use Mail when your computer asks.", seconds=12)
            return
        self.emails, self.seen_emails = emails, set()
        if not emails:
            self.say(random.choice(["No unread emails. Inbox zero, look at you!",
                                    "Nothing new in your inbox. You're all caught up!"]), seconds=6)
            return
        n = len(emails)
        self.say(f"You have {n}{'+' if n >= 15 else ''} unread email{'s' if n != 1 else ''}. Here's the first one...",
                 seconds=2)
        self.root.after(1800, lambda: self.next_email(fresh=False))

    def emails_to_claude(self):
        emails = getattr(self, "emails", None) or []
        if not emails:
            return
        parts = [f"From: {e['from']}\nSubject: {e['subject']}\n{e['body'][:600]}" for e in emails]
        prompt = ("Catch me up on these unread emails in simple, everyday words. "
                  "Start with anything that needs me to do something or has a deadline, then the rest "
                  "in one short line each.\n\n" + "\n\n---\n\n".join(parts))
        open_in_claude(prompt[:7000])
        self.say("Opening Claude with your emails!", seconds=4)

    def _prepare(self, item):
        text = None
        if self.api_key:
            try:
                text = simplify(item, self.api_key)
            except Exception as ex:
                print(f"[{BUDDY_NAME}] Claude simplify failed: {ex}")
        text = (text or plain_text(item)) + f"  ({item['source']})"
        self.q.put(("say", text, item["link"]))

    def start_walk(self, force=False):
        if not force or self.target is not None or self.mode != "normal" or self.music:
            return
        mid = (self.left_spot + self.right_spot) / 2
        self.hop_len = HOP_LENGTH
        self.target = self.left_spot if self.x > mid else self.right_spot

    def check_queue(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if self.mode in ("leaving", "away"):
                    continue
                if msg[0] == "news":
                    if msg[1]:
                        self.items = msg[1]
                    elif not self.items:
                        self.say("I can't reach the internet right now. Check your Wi-Fi?")
                elif msg[0] == "emails":
                    self._got_emails(msg[1])
                elif msg[0] == "say":
                    self.say(msg[1], msg[2], choices=[("Another story", "news"), ("Thanks, that's all", "later")])
                elif msg[0] == "tasks":
                    self._show_task_list(msg[1])
                elif msg[0] == "added":
                    if msg[2]:
                        self.say(random.choice(["Added!", "Got it!", "On your list!"]) + f" \"{msg[1]}\"", seconds=6)
                        self.celebrate()
                    else:
                        self.say("Hmm, Todoist didn't take that. Try again in a bit?", seconds=6)
                elif msg[0] == "ticked":
                    self._after_tick(msg[1], msg[2])
                elif msg[0] == "chat":
                    answer, add = msg[1], msg[2]
                    if answer:
                        self.chat_history.append({"role": "assistant", "content": answer})
                        add("Claude", answer)
                    else:
                        self.chat_history.pop()
                        add(BUDDY_NAME, "Hmm, I couldn't reach Claude. Try 'Open in Claude app' instead?")
                elif msg[0] == "idle":
                    self._idle_check(msg[1])
                elif msg[0] == "front":
                    self._desktop_check(msg[1])
                elif msg[0] == "music":
                    info = msg[1]
                    song = info[0] if info else None
                    if info:                                   # louder music = bigger dance
                        self.energy_target = dance_energy(info[3], msg[2] if len(msg) > 2 else None)
                    pos = info[4] if info and len(info) > 4 else None
                    now = time.time()
                    if song and pos is not None:               # where we are in the song, for beat sync
                        guess = self.song_time(now) if song == self.music else None
                        if guess is None or abs(guess - pos) > 0.25:
                            self.song_pos, self.song_seen = pos, now
                    if song and song != self.music:
                        self.bpm = None
                        self.dance_style = "happy"            # until we know better
                        threading.Thread(target=self._pick_dance, args=(info,), daemon=True).start()
                    self.music = song
                elif msg[0] == "dance":
                    song, style = msg[1], msg[2]
                    if song == self.music:
                        self.dance_style = style
                        self.bpm = msg[3] if len(msg) > 3 else None
                        if self.link is None:
                            line = DANCE_LINES.get(style, "Dance time!")
                            self.say(f"\"{song}\"! {line}")
        except queue.Empty:
            pass
        self.root.after(100, self.check_queue)

    # ---------- desktop nudge ----------
    def _front_loop(self):
        while True:
            self.q.put(("front", front_app()))
            time.sleep(5)

    def _desktop_check(self, app):
        now = time.time()
        if app == "Finder":                            # the desktop / Finder is in front
            if self.desktop_since is None:
                self.desktop_since = now
            if not self.restless and now - self.desktop_since > DESKTOP_MINUTES * 60:
                self.restless = True
                self.say(f"Psst, {YOUR_NAME}... you've been on the desktop a while. Back to studying?")
        elif app:                                      # you switched to another app
            self.desktop_since = None
            if self.restless:
                self.restless = False
                self.target = None                     # finish this hop, then sit

    # ---------- mouse ----------
    def on_press(self, e):
        self.press = (e.x_root, e.y_root, self.root.winfo_x(), self.root.winfo_y())
        self.moved = False
        self.dragging = True

    def on_drag(self, e):
        x0, y0, wx, wy = self.press
        dx, dy = e.x_root - x0, e.y_root - y0
        if abs(dx) + abs(dy) > 4:
            self.moved = True
        if self.moved:
            self.root.geometry(f"+{wx + dx}+{wy + dy}")

    def on_release(self, e):
        self.dragging = False
        self.prev_ptr = None
        if self.moved:
            return
        tags = self.c.gettags("current")
        choice = next((tg[7:] for tg in tags if tg.startswith("choice:")), None)
        if choice:
            self.choose(choice)
        elif "bubble" in tags and self.link:
            if self.link.startswith("message:"):
                subprocess.run(["open", self.link])          # opens the email in the Mail app
            else:
                webbrowser.open(self.link)
        elif "blob" in tags:
            self.ask_menu()

    def on_menu(self, e):
        self.menu.tk_popup(e.x_root, e.y_root)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Frog().run()
