import base64
import concurrent.futures
import hashlib
import hmac
import json
import os
import random
import re
import string
import sys
import threading
import time
import uuid
import warnings
from datetime import datetime

import requests
import urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

warnings.filterwarnings("ignore")
urllib3.disable_warnings()

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
ACCOUNTS_TXT_FILE = os.path.join(CURRENT_DIR, "accounts.txt")
PROXIES_FILE = os.path.join(CURRENT_DIR, "proxies.txt")

GEN_UVER = "2018.4.12f1"
GEN_UA_UNITY = f"UnityPlayer/{GEN_UVER} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
GEN_API_BASE = "https://100067.connect.garena.com"
GEN_HKEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
GEN_AKEY = GEN_HKEY.encode()

_AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
_AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
_JWT_RE = re.compile(rb"eyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+")

_XOR_KS = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30,
    0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31,
    0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

_GGRE_BLOB = bytes.fromhex(
    "47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436b"
    "cf52e142db3249d905eded757764991ca31a8373cdd26eab91b80f3f1f6f262f"
    "4f10b895d7b6937ddba30a27197453890e9da49373f736c679b8254e2f8e1623"
    "e91084a5fdd5374fe478ff99e010834553fddeb0bec4018d142e49df9bb23667"
    "5b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3"
    "877420a12459738c4c619cbd815fa878bbd104776bb3e1ac7818d5397b04a666"
    "ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4b01f9698e9166f98c84f"
    "92640abe3f6317834a42e5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f"
    "983dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1"
    "a8469012aa70a67b55fe71b72478201d0b3ac7269c064c960361e92ee7ba8a42"
    "cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a6bcd106b691ffdf4c7"
    "cf71e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef99"
    "04c4cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8afd66dfd"
    "e56c872bb87516a8f7313c797e4d80e5ad4a5f7afad95c1e0449254adae052e7"
    "1a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303dfb846a8fd713a003"
    "2a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a"
    "5093ea557693c0a8d491395b8a23ca844b3887dd5dfc29ac06f4b9be87883a79"
    "3211b973465e2644c4f5de02b8ab01571401203fc2740423826858cc6da0194c"
    "195d27aac4ec4b9d23d506c1501d06440aca3fc180926d75d4a004d3dff21eb4"
    "ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad4"
    "2d719f28e8f994e12ebf4c79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4"
)

REGION_CONFIG = {
    "BD": {
        "name": "Bangladesh",
        "lang": "bn",
        "app_ver": "1.132.21",
        "rel_ver": "OB55",
        "major_host": "loginbp.ppmainecoonghj.com",
        "client_host": "clientbp.ppmainecoonghj.com",
        "ips": [(42, 0), (59, 152), (103, 108), (103, 230), (118, 179), (27, 147)],
    },
    "IND": {
        "name": "India",
        "lang": "hi",
        "app_ver": "1.134.21",
        "rel_ver": "OB55",
        "major_host": "loginbp.ggmainpugachev.com",
        "client_host": "client.ind.freefiremobile.com",
        "ips": [(27, 56), (27, 61), (49, 36), (106, 200), (157, 48), (223, 178)],
    },
}

_DEVICES = [
    "SM-S918B", "SM-S908B", "SM-S928B", "OnePlus CPH2449",
    "Xiaomi 2210132G", "Redmi Note 12 Pro", "Vivo V2149", "Realme RMX3630",
]

_ANDROID_OS = [
    "Android OS 11 / API-30 (RP1A.200720.012)",
    "Android OS 12 / API-31 (SP1A.210812.016)",
    "Android OS 13 / API-33 (TP1A.220624.014)",
    "Android OS 14 / API-34 (UP1A.231005.007)",
]

_ZX_ROOTS = (
    "ZX", "VEX", "NYX", "KAI", "REX", "ZYN", "AERO", "NOVA",
    "LYNX", "APEX", "KRON", "ZEPH", "VORT", "DRIF", "PYRO", "CYBR",
    "SOLA", "AXEL", "RYU", "KAZE", "SORA", "ZERO", "BLAZ", "ECHO",
)
_ZX_SEPS = ("", "_", "·", "x", "z")
_ZX_SUPERS = "¹²³⁴⁵⁶⁷⁸⁹⁰"

_NICK_LOCK = threading.Lock()
_SAVE_LOCK = threading.Lock()
_PRINT_LOCK = threading.Lock()
_STAT_LOCK = threading.Lock()
_RATE_LOCK = threading.Lock()
_PACE_LOCK = threading.Lock()
_THREAD_LOCAL = threading.local()

_USED_NICKS = set()
_RATE_STATE = {"until": 0.0, "hits": 0, "last_log": 0.0}
_LAST_REG_AT = {"t": 0.0}
_PROXIES = []
_PROXY_IDX = {"i": 0}


class RateLimitError(Exception):
    pass


class ProxyConnectionError(Exception):
    pass


def _log(tag, msg, color="\033[97m"):
    t_str = datetime.now().strftime("%H:%M:%S")
    with _PRINT_LOCK:
        print(f"\033[90m[{t_str}] \033[1;96m[ZX{tag}] {color}{msg}\033[0m", flush=True)


def _load_proxies():
    if not os.path.exists(PROXIES_FILE):
        return []
    out = []
    try:
        with open(PROXIES_FILE, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                if "://" not in s:
                    parts = s.split(":")
                    if len(parts) == 4:
                        s = f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
                    else:
                        s = "http://" + s
                out.append({"http": s, "https": s})
    except Exception:
        pass
    return out


def _next_proxy():
    if not _PROXIES:
        return None
    with _PACE_LOCK:
        p = _PROXIES[_PROXY_IDX["i"] % len(_PROXIES)]
        _PROXY_IDX["i"] += 1
        return p


def _get_session(reset=False):
    sess = getattr(_THREAD_LOCAL, "session", None)
    if reset and sess is not None:
        try:
            sess.close()
        except Exception:
            pass
        sess = None
    if sess is None:
        sess = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=8, pool_maxsize=8)
        sess.mount("https://", adapter)
        sess.mount("http://", adapter)
        _THREAD_LOCAL.session = sess
    return sess


def _post_req(url, **kwargs):
    use_proxy = bool(kwargs.get("proxies"))
    try:
        return _get_session().post(url, **kwargs)
    except (
        requests.exceptions.ProxyError,
        requests.exceptions.SSLError,
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
    ) as e:
        _get_session(reset=True)
        if use_proxy:
            raise ProxyConnectionError(str(e)[:45])
        raise


def _is_proxy_window():
    if not _PROXIES:
        return False
    with _RATE_LOCK:
        return time.time() < _RATE_STATE["until"]


def _trigger_rate_cooldown(reason, from_proxy=False):
    if from_proxy:
        time.sleep(0.05)
        return
    now = time.time()
    should_log = False
    wait_s = 15
    with _RATE_LOCK:
        if now < _RATE_STATE["until"]:
            return
        _RATE_STATE["hits"] += 1
        wait_s = min(60, 15 * _RATE_STATE["hits"])
        _RATE_STATE["until"] = now + wait_s
        if now - _RATE_STATE["last_log"] >= 5.0:
            _RATE_STATE["last_log"] = now
            should_log = True
    if should_log:
        if _PROXIES:
            _log(" LIMIT", f"{reason} -> Switching to proxy for {wait_s}s...", "\033[93m")
        else:
            _log(" LIMIT", f"{reason} -> Cooling down {wait_s}s...", "\033[93m")


def _reset_rate_hits():
    with _RATE_LOCK:
        _RATE_STATE["hits"] = 0


def _wait_if_cooled_down(stop_event):
    if _PROXIES:
        return
    while not stop_event.is_set():
        with _RATE_LOCK:
            rem = _RATE_STATE["until"] - time.time()
        if rem <= 0:
            return
        time.sleep(min(1.0, rem))


def _pace_reg(use_proxy=False):
    if use_proxy:
        return
    with _PACE_LOCK:
        now = time.time()
        gap = random.uniform(0.45, 0.85)
        wait = (_LAST_REG_AT["t"] + gap) - now
        if wait > 0:
            time.sleep(wait)
        _LAST_REG_AT["t"] = time.time()


def _safe_json(resp):
    if resp.status_code in (429, 403, 503):
        raise RateLimitError(f"HTTP {resp.status_code}")
    txt = (resp.text or "").strip()
    if not txt:
        raise RateLimitError(f"Empty response (HTTP {resp.status_code})")
    try:
        return resp.json()
    except Exception:
        raise RateLimitError(f"Non-JSON response (HTTP {resp.status_code})")


def _gen_nick():
    alnum = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    with _NICK_LOCK:
        for _ in range(40):
            root = random.choice(_ZX_ROOTS)
            sep = random.choice(_ZX_SEPS)
            base = f"ZX{sep}{root}" if root != "ZX" else f"ZX{sep}{random.choice(_ZX_ROOTS[1:])}"
            rem = max(1, 12 - len(base))
            tail = "".join(random.choices(_ZX_SUPERS, k=min(rem, random.randint(2, 4))))
            cand = (base + tail)[:12]
            if len(cand) >= 6 and cand not in _USED_NICKS:
                _USED_NICKS.add(cand)
                return cand
        fb = f"ZX{''.join(random.choices(alnum, k=6))}{random.randint(10, 99)}"[:12]
        _USED_NICKS.add(fb)
        return fb


def _gen_password():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=64))


def _gen_sig(payload):
    return hmac.new(GEN_AKEY, payload.encode(), hashlib.sha256).hexdigest()


def _build_ua(app_ver, region):
    cfg = REGION_CONFIG[region]
    dev = random.choice(_DEVICES)
    ver_code = "2019121269" if region == "IND" else "2019121229"
    return f"GarenaMSDK/4.0.44({dev};Android 13;{cfg['lang']};{region};app {app_ver} {ver_code};)"


def _random_ip(region):
    a, b = random.choice(REGION_CONFIG[region]["ips"])
    return f"{a}.{b}.{random.randint(1, 254)}.{random.randint(2, 253)}"


def _varint(n):
    if n < 0:
        return b""
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def _pb_field(fn, v):
    if isinstance(v, int):
        return _varint((fn << 3) | 0) + _varint(v)
    if isinstance(v, (str, bytes)):
        ev = v.encode("utf-8") if isinstance(v, str) else v
        return _varint((fn << 3) | 2) + _varint(len(ev)) + ev
    return b""


def _build_proto(d):
    return b"".join(_pb_field(k, v) for k, v in d.items())


def _encrypt_aes(raw_bytes):
    return AES.new(_AES_KEY, AES.MODE_CBC, _AES_IV).encrypt(pad(raw_bytes, AES.block_size))


def _encode_open_id(open_id):
    ob = open_id.encode("utf-8")
    return bytes([ob[i] ^ _XOR_KS[i % 32] for i in range(len(ob))])


def _decode_varint(data, offset):
    result = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, offset
        shift += 7
        if shift > 64:
            return None, offset
    return None, offset


def _decode_pb(data):
    result = {}
    offset = 0
    while offset < len(data):
        tag, offset = _decode_varint(data, offset)
        if tag is None:
            break
        wt = tag & 7
        fn = tag >> 3
        if wt == 0:
            v, offset = _decode_varint(data, offset)
            result[fn] = v
        elif wt == 2:
            ln, offset = _decode_varint(data, offset)
            if ln is None or offset + ln > len(data):
                break
            vb = data[offset:offset + ln]
            offset += ln
            result[fn] = vb
        elif wt == 1:
            offset += 8
        elif wt == 5:
            offset += 4
        else:
            break
    return result


def _decode_jwt_claims(jwt_tok):
    try:
        parts = jwt_tok.split(".")
        if len(parts) < 2:
            return {}
        p = parts[1]
        p += "=" * (-len(p) % 4)
        return json.loads(base64.urlsafe_b64decode(p.encode("utf-8")).decode("utf-8", errors="ignore"))
    except Exception:
        return {}


def _fetch_server_config(region):
    cfg = REGION_CONFIG[region]
    try:
        r = requests.get(
            "https://version.ggwhitehawk.com/live/ver.php",
            params={
                "version": cfg["app_ver"],
                "lang": cfg["lang"],
                "device": "android",
                "channel": "android",
                "appstore": "googleplay",
                "region": region,
                "whitelist_version": "1.3.0",
                "whitelist_sp_version": "1.0.0",
            },
            timeout=10,
            verify=False,
        )
        d = r.json()
        ver = d.get("remote_version") or cfg["app_ver"]
        ob = d.get("latest_release_version") or cfg["rel_ver"]
        su = d.get("server_url", "")
        host = su.replace("https://", "").replace("http://", "").rstrip("/") if su else cfg["major_host"]
        return ver, ob, host
    except Exception:
        return cfg["app_ver"], cfg["rel_ver"], cfg["major_host"]


def _choose_region(reg, host, access_tok, ob, proxy=None):
    try:
        reg_bytes = reg.encode()
        proto = bytes([0x0A, len(reg_bytes)]) + reg_bytes
        payload = _encrypt_aes(proto)
        hdrs = {
            "Authorization": f"Bearer {access_tok}",
            "Content-Type": "application/x-www-form-urlencoded",
            "ReleaseVersion": ob,
            "User-Agent": GEN_UA_UNITY,
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "X-Unity-Version": GEN_UVER,
            "Host": host,
        }
        r = _post_req(f"https://{host}/ChooseRegion", data=payload, headers=hdrs, proxies=proxy, verify=False, timeout=10)
        return r.status_code == 200
    except Exception:
        return False


def _guest_register(app_ver, region, proxy=None):
    _pace_reg(use_proxy=bool(proxy))
    pwd = _gen_password()
    payload = json.dumps({"app_id": 100067, "client_type": 2, "password": pwd, "source": 2}, separators=(",", ":"))
    sig = _gen_sig(payload)
    hdrs = {
        "User-Agent": _build_ua(app_ver, region),
        "Authorization": f"Signature {sig}",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
    }
    r = _post_req(f"{GEN_API_BASE}/api/v2/oauth/guest:register", headers=hdrs, data=payload, proxies=proxy, verify=False, timeout=15)
    j = _safe_json(r)
    if "data" in j and "uid" in j["data"]:
        return int(j["data"]["uid"]), pwd
    err_s = str(j).lower()
    if j.get("code") == 1006 or "too_many" in err_s or "rate" in err_s:
        raise RateLimitError("Garena 1006 (too_many_requests)")
    raise Exception(f"Reg failed: {j}")


def _grant_token(uid, pwd, app_ver, region, proxy=None):
    hx = "0123456789abcdef"
    device_id = (
        "02-" + "".join(random.choice(hx) for _ in range(8)) + "-" +
        "".join(random.choice(hx) for _ in range(4)) + "-" +
        "".join(random.choice(hx) for _ in range(4)) + "-" +
        "".join(random.choice(hx) for _ in range(4)) + "-" +
        "".join(random.choice(hx) for _ in range(12))
    )
    prm = {
        "client_id": 100067,
        "client_secret": GEN_HKEY,
        "client_type": 2,
        "device_id": device_id,
        "password": pwd,
        "response_type": "token",
        "uid": uid,
    }
    payload = json.dumps(prm, separators=(",", ":"))
    hdrs = {
        "User-Agent": _build_ua(app_ver, region),
        "Authorization": f"Signature {_gen_sig(payload)}",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
    }
    for attempt in range(3):
        cur_proxy = _next_proxy() if (proxy and attempt > 0) else proxy
        try:
            r = _post_req(f"{GEN_API_BASE}/api/v2/oauth/guest/token:grant", headers=hdrs, data=payload, proxies=cur_proxy, verify=False, timeout=15)
            j = _safe_json(r)
            if "data" in j and "access_token" in j["data"]:
                return j["data"]["access_token"], j["data"]["open_id"], cur_proxy
            err_s = str(j).lower()
            if j.get("code") == 1006 or "too_many" in err_s:
                raise RateLimitError("Token grant rate limit (1006)")
            raise Exception(f"Token grant failed: {j}")
        except ProxyConnectionError:
            if not cur_proxy or attempt == 2:
                raise


def _major_register(nick, access_tok, open_id, host, ver, ob, lang, proxy=None):
    proto = _build_proto({
        1: nick,
        2: access_tok,
        3: open_id,
        5: 102000007,
        6: 4,
        7: 1,
        13: 1,
        14: _encode_open_id(open_id),
        15: lang,
        16: 2,
        20: ver,
        21: 1,
        22: _GGRE_BLOB,
    })
    payload = _encrypt_aes(proto)
    hdrs = {
        "User-Agent": GEN_UA_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {access_tok}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": ob,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": GEN_UVER,
        "Host": host,
        "Connection": "Keep-Alive",
    }
    return _post_req(f"https://{host}/MajorRegister", headers=hdrs, data=payload, proxies=proxy, verify=False, timeout=15)


def _build_login_payload(open_id, access_tok, ver, region):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    chosen_device = random.choice(_DEVICES)
    chosen_os = random.choice(_ANDROID_OS)
    rand_ad = f"Google|{uuid.uuid4()}"
    rand_ip = _random_ip(region)

    if region == "IND":
        fields = {
            3: now_str, 4: "free fire", 5: 1,
            7: ver, 8: chosen_os, 9: "Handheld",
            10: "WIFI", 11: "WIFI", 12: 1610, 13: 720, 14: "272",
            15: "ARM64 FP ASIMD AES | 5606 | 8", 16: 7659,
            17: "Adreno (TM) 610",
            18: "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
            19: rand_ad, 20: rand_ip, 21: "en",
            22: open_id, 23: "4", 24: "Handheld", 25: chosen_device,
            26: "IND", 29: access_tok, 30: 1,
            41: "WIFI", 42: "WIFI",
            57: "7428b253defc164018c604a1ebbfebdf",
            60: 105308, 61: 71063, 62: 2425, 64: 71191,
            65: 105308, 66: 71191, 67: 105308,
            73: 3, 74: "/data/app/~~TLO6Vcw_gTgruDm7-RlXBw==/com.garena.game.ffi-xLdrCd1_-yHt8gZWu5hoYw==/lib/arm64",
            76: 3, 77: "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~TLO6Vcw_gTgruDm7-RlXBw==/com.garena.game.ffi-xLdrCd1_-yHt8gZWu5hoYw==/base.apk",
            78: 3, 79: 2, 81: "64", 83: "2019121269", 85: 3,
            86: "OpenGLES2", 87: 4095, 88: 4, 92: 23280,
            93: "android",
            94: "KqsHT0cG8J6T3KEYS5LdBYzcF7/3nDqu2jkhBqo5qOU5dHm1PoLlrhou3p5Rei7YKosANKYYDfUDguXUGUyDaZPlgPtHI8h/8YUY6YVDwfkg1fQf",
            95: 111207, 96: '{"cur_rate":[60,90,120],"support_etc2":false}',
            97: 1, 99: "4", 100: "4", 104: 35985, 105: 1,
            106: "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
            107: "1.1686d744a88f55b9",
        }
    else:
        fields = {
            3: now_str, 4: "free fire", 5: 1,
            7: ver, 8: chosen_os, 9: "Handheld",
            10: "WIFI", 11: "WIFI", 12: 1610, 13: 720, 14: "272",
            15: "ARM64 FP AS
