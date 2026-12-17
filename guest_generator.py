import hashlib
import hmac
import json
import os
import random
import string
import sys
import time
from datetime import datetime
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
GUEST_JSON_FILE = os.path.join(CURRENT_DIR, "guest_accounts.json")
GUEST_TXT_FILE = os.path.join(CURRENT_DIR, "guest_accounts.txt")

APP_ID = 100067
CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
REGISTER_ENDPOINT = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
TOKEN_ENDPOINT = "https://100067.connect.garena.com/oauth/guest/token/grant"

CLIENT_AGENTS = [
    "GarenaMSDK/4.0.42(KB2003 ;Android 13;en;HK;app 2.130.1 2019118332;)",
    "GarenaMSDK/4.0.42(SM-G998B ;Android 14;en;IN;app 2.131.0 2019118527;)",
    "GarenaMSDK/4.0.42(CPH2095 ;Android 12;en;ID;app 2.129.1 2019118142;)",
    "GarenaMSDK/4.0.42(Redmi 2404ARN45A ;Android 13;en;IN;app 2.132.0 2019118721;)",
]

RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
RED = "\033[91m"
WHITE = "\033[97m"
DIM = "\033[90m"

BOX_W = 44


def clear_term():
    os.system("cls" if os.name == "nt" else "clear")


def print_header():
    clear_term()
    print(f"  {BOLD}{CYAN}╭{'─' * BOX_W}╮{RESET}")
    title = "ZX jihad"
    left_p = (BOX_W - len(title)) // 2
    right_p = BOX_W - len(title) - left_p
    print(f"  {BOLD}{CYAN}│{' ' * left_p}{WHITE}{title}{CYAN}{' ' * right_p}│{RESET}")
    sub = "GUEST ACCOUNT GENERATOR"
    s_left = (BOX_W - len(sub)) // 2
    s_right = BOX_W - len(sub) - s_left
    print(f"  {CYAN}│{DIM}{' ' * s_left}{sub}{RESET}{CYAN}{' ' * s_right}│{RESET}")
    print(f"  {BOLD}{CYAN}╰{'─' * BOX_W}╯{RESET}\n")


def render_panel(section: str, rows: list, accent: str = CYAN):
    print(f"  {accent}┌─ {BOLD}{WHITE}{section}{RESET}{accent} {'─' * max(1, BOX_W - len(section) - 4)}┐{RESET}")
    for label, val, val_col in rows:
        line_plain = f" {label} : {val}" if label else f" {val}"
        pad = max(0, BOX_W - len(line_plain))
        if label:
            print(f"  {accent}│ {DIM}{label:<10}{RESET}{accent}: {val_col}{val}{RESET}{' ' * pad}│{RESET}")
        else:
            print(f"  {accent}│ {val_col}{val}{RESET}{' ' * pad}│{RESET}")
    print(f"  {accent}└{'─' * BOX_W}┘{RESET}")


def render_bar(region: str, current: int, total: int, uid: str = "", ok: bool = True):
    bar_w = 18
    done = int(bar_w * current / total) if total > 0 else 0
    meter = f"{GREEN}{'▰' * done}{DIM}{'▱' * (bar_w - done)}{RESET}"
    pct = int(100 * current / total) if total > 0 else 0
    now_s = datetime.now().strftime("%H:%M:%S")
    badge = f"{GREEN}OK{RESET}" if ok else f"{RED}ERR{RESET}"
    uid_s = f" {DIM}│{RESET} {WHITE}{uid}{RESET}" if uid else ""
    print(f"  {DIM}{now_s}{RESET} {BOLD}{CYAN}[{region}]{RESET} {meter} {YELLOW}{pct:>3}%{RESET} ({current}/{total}) {badge}{uid_s}", flush=True)


def build_password(region: str) -> str:
    pool = string.ascii_uppercase + string.digits
    p1 = "".join(random.choice(pool) for _ in range(5))
    p2 = "".join(random.choice(pool) for _ in range(5))
    return f"ZX_{region}_{p1}_{p2}"


def create_signature(body: str) -> str:
    return hmac.new(CLIENT_SECRET.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()


def request_guest_uid(sess: requests.Session, password: str, agent: str) -> str:
    payload = {"app_id": APP_ID, "client_type": 2, "password": password, "source": 2}
    body = json.dumps(payload, separators=(",", ":"))
    sig = create_signature(body)
    headers = {
        "User-Agent": agent,
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "Authorization": f"Signature {sig}",
    }
    res = sess.post(REGISTER_ENDPOINT, data=body, headers=headers, timeout=15)
    res.raise_for_status()
    data = res.json()
    if data.get("code") != 0 or not isinstance(data.get("data"), dict) or "uid" not in data["data"]:
        raise RuntimeError(f"Register failed: {data}")
    return str(data["data"]["uid"])


def request_guest_auth(sess: requests.Session, uid: str, password: str, agent: str) -> dict:
    form = {
        "uid": str(uid),
        "password": password,
        "response_type": "token",
        "client_type": "2",
        "client_secret": CLIENT_SECRET,
        "client_id": str(APP_ID),
    }
    headers = {
        "User-Agent": agent,
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Connection": "Keep-Alive",
    }
    res = sess.post(TOKEN_ENDPOINT, data=form, headers=headers, timeout=20)
    res.raise_for_status()
    data = res.json()
    return {
        "open_id": str(data.get("open_id") or ""),
        "access_token": str(data.get("access_token") or ""),
    }


def persist_account(entry: dict):
    records = []
    if os.path.exists(GUEST_JSON_FILE):
        try:
            with open(GUEST_JSON_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    records = loaded
        except Exception:
            records = []

    if not any(str(item.get("uid")) == str(entry["uid"]) for item in records):
        records.append(entry)
        with open(GUEST_JSON_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)

    with open(GUEST_TXT_FILE, "a", encoding="utf-8") as tf:
        tf.write(f"{entry['uid']}:{entry['password']}\n")


def run_generator(region: str, count: int) -> list:
    sess = requests.Session()
    sess.verify = False
    created = []
    print()
    try:
        for idx in range(1, count + 1):
            agent = random.choice(CLIENT_AGENTS)
            password = build_password(region)
            try:
                uid = request_guest_uid(sess, password, agent)
                auth = request_guest_auth(sess, uid, password, agent)
                entry = {
                    "uid": uid,
                    "password": password,
                    "region": region,
                    "open_id": auth["open_id"],
                    "access_token": auth["access_token"],
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
                persist_account(entry)
                created.append(entry)
                render_bar(region, idx, count, uid=uid, ok=True)
                print(f"    {DIM}PASS {RESET}{WHITE}{password}{RESET}")
            except Exception as err:
                render_bar(region, idx, count, uid=str(err)[:22], ok=False)
            if idx < count:
                time.sleep(random.uniform(1.0, 1.6))
    finally:
        sess.close()
    return created


def main():
    print_header()
    render_panel("REGION", [
        ("", "[1] Bangladesh  (BD)", GREEN),
        ("", "[2] India       (IND)", MAGENTA),
    ], accent=CYAN)
    while True:
        opt = input(f"\n  {BOLD}{CYAN}▸ Select (1/2): {RESET}").strip()
        if opt == "1":
            region = "BD"
            break
        if opt == "2":
            region = "IND"
            break
        print(f"  {RED}▸ Invalid option. Choose 1 or 2.{RESET}")

    print()
    render_panel(f"SETUP · {region}", [
        ("", "Enter how many accounts to generate", WHITE),
    ], accent=BLUE)
    while True:
        raw_count = input(f"\n  {BOLD}{YELLOW}▸ How many accounts: {RESET}").strip()
        if raw_count.isdigit() and int(raw_count) > 0:
            count = int(raw_count)
            break
        print(f"  {RED}▸ Enter a number greater than 0.{RESET}")

    t0 = time.time()
    done_list = run_generator(region=region, count=count)
    elapsed = time.time() - t0
    print()
    render_panel("ZX jihad", [
        ("Region", region, CYAN),
        ("Created", f"{len(done_list)} / {count}", GREEN),
        ("Elapsed", f"{elapsed:.1f}s", YELLOW),
        ("Saved", "guest_accounts.json & .txt", WHITE),
    ], accent=GREEN)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n  {YELLOW}▸ Stopped.{RESET}")
        sys.exit(0)
