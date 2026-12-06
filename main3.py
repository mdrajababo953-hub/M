# -*- coding: utf-8 -*-
"""
ARIYAN BD ACCOUNT CREATOR
Bangladesh Only — Free Fire Guest Account Generator
Saves to accounts.txt (uid:password format)
"""

import base64
import hashlib
import hmac
import json
import random
import re
import socket
import string
import time
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import requests
import urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# IPv4 only — Garena BD server IPv6 reject করে
try:
    import urllib3.util.connection as _u3_conn
    _u3_conn.allowed_gai_family = lambda: socket.AF_INET
except Exception:
    pass

# ═══════════════════════════════════════════════════════════════
#  CONFIG (BANGLADESH ONLY)
# ═══════════════════════════════════════════════════════════════
FALLBACK_APP_VERSION     = "1.132.21"
FALLBACK_RELEASE_VERSION = "OB55"
FALLBACK_API_BASE        = "https://100067.connect.garena.com"
FALLBACK_MAJOR_BASE      = "https://loginbp.ppmainecoonghj.com"
API_HEX_KEY              = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

NAME_PREFIX  = "Aʀɪʏᴀɴ"
SUPERSCRIPTS = "¹²³⁴⁵⁶⁷⁸⁹⁰"

AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV  = bytes([54, 111, 121, 90, 68, 114, 50,  50, 69,  51, 121, 99, 104, 106, 77, 37])

ACCOUNTS_FILE = "accounts.txt"

_FILE_LOCK = threading.Lock()

_XOR_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30,
    0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31,
    0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af84a41edcd3558556ec10f24f4"
    "6c93ac64ca41a16732c46a2cb071246a79b8929032f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e"
    "1a0d80819fef8aabf03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb8ffc0517"
    "ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdbd66534d5a061359cdfd1fb680cd37918"
    "df9fdb3cf7d80067b0a3506c90063cf62b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821"
    "be800883abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe2ec41ceb880cd862"
    "49eb71693f79f0bccf9e590c3fae12519fe08c7a1905d0927690109e0df28574bb14847225db1a59230e6662"
    "ed7730e15ff9a6c815cb41b420edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e"
    "3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f74862f82c21d6694bac53f8ce"
    "80312a30068a6276a641c19b11d0305c6fe2f531ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d"
    "4171e38f9ac0b173f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86c976591a"
    "9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc675936391312f688f89627845df222a91156"
    "555225be36f9714a0ba50246d0f003bda3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c143965"
    "44a930b98ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4629612287d4ee3ec"
    "5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe5d4872b2e98e651510c971667f3aca8b59f3e9d5"
    "0e43"
)

COOKIE = (
    "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7Jix"
    "Xpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv"
)

# ═══════════════════════════════════════════════════════════════
#  BD-specific IP pool — Garena server কে authentic মনে করাবে
# ═══════════════════════════════════════════════════════════════
BD_IP_POOL = [
    "103.145.210.140", "103.191.178.178", "103.191.179.228",
    "103.205.180.12",  "103.108.144.50",  "103.230.14.10",
    "27.147.151.100",  "27.147.173.50",   "59.152.98.44",
    "118.179.212.100", "42.0.5.230",
]

BD_CITIES = [
    ("Dhaka", "A"),      ("Chittagong", "B"), ("Rajshahi", "C"),
    ("Sylhet", "E"),     ("Khulna", "D"),     ("Mymensingh", "H"),
    ("Comilla", "F"),    ("Narayanganj", "A"),
]

DEVICES = [
    ("samsung SM-S918B",    "Android OS 14 / API-34 (UP1A.231005.007)",   "Adreno (TM) 740",   "OpenGL ES 3.2"),
    ("samsung SM-S908B",    "Android OS 13 / API-33 (TP1A.220624.014)",   "Adreno (TM) 730",   "OpenGL ES 3.2"),
    ("OnePlus CPH2449",     "Android OS 13 / API-33 (TP1A.220624.014)",   "Adreno (TM) 730",   "OpenGL ES 3.2"),
    ("Xiaomi 2210132G",     "Android OS 12 / API-31 (SP1A.210812.016)",   "Adreno (TM) 650",   "OpenGL ES 3.2"),
    ("Google Pixel 7 Pro",  "Android OS 14 / API-34 (UP1A.231005.007)",   "Mali-G710 MC10",    "OpenGL ES 3.2"),
    ("Nothing A065",        "Android OS 13 / API-33 (TP1A.220624.014)",   "Adreno (TM) 695",   "OpenGL ES 3.2"),
    ("Redmi Note 12 Pro",   "Android OS 13 / API-33 (TP1A.220624.014)",   "Adreno (TM) 618",   "OpenGL ES 3.2"),
    ("Samsung SM-M135F",    "Android OS 13 / API-33 (TP1A.220624.014)",   "Mali-G68",          "OpenGL ES 3.2"),
    ("Realme RMX3630",      "Android OS 12 / API-31 (SP1A.210812.016)",   "Adreno (TM) 610",   "OpenGL ES 3.2"),
    ("Vivo V2149",          "Android OS 13 / API-33 (TP1A.220624.014)",   "Adreno (TM) 642L",  "OpenGL ES 3.2"),
    ("Poco M4 Pro 5G",      "Android OS 12 / API-31 (SP1A.210812.016)",   "Mali-G57 MC2",      "OpenGL ES 3.2"),
]

USER_AGENTS = [
    "GarenaMSDK/4.0.44(samsung SM-S918B;Android 14;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Redmi Note 12 Pro;Android 13;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Samsung SM-M135F;Android 13;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Realme RMX3630;Android 12;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(OnePlus CPH2449;Android 13;en;BD;app 1.132.21 2019121229;)",
]

UNITY_VERSION = "2018.4.12f1"

# ═══════════════════════════════════════════════════════════════
#  UTILITY FUNCTIONS
# ═══════════════════════════════════════════════════════════════
def _make_name() -> str:
    need = max(1, 12 - len(NAME_PREFIX))
    return NAME_PREFIX + "".join(random.choice(SUPERSCRIPTS) for _ in range(need))


def _make_password() -> str:
    return "".join(random.choice(string.ascii_letters + string.digits) for _ in range(14))


def _gen_signature(payload: str) -> str:
    return hmac.new(API_HEX_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def _encrypt_bytes(raw_bytes: bytes) -> bytes:
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw_bytes, AES.block_size))


def _random_bd_ip() -> str:
    return random.choice(BD_IP_POOL)


def _random_city() -> Tuple[str, str]:
    return random.choice(BD_CITIES)


# ═══════════════════════════════════════════════════════════════
#  PROTOBUF HELPERS
# ═══════════════════════════════════════════════════════════════
def _encode_varint(n: int) -> bytes:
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


def _create_field(fn: int, v: Any) -> bytes:
    fn = int(fn)
    if isinstance(v, bool):
        return _encode_varint((fn << 3) | 0) + _encode_varint(1 if v else 0)
    if isinstance(v, int):
        return _encode_varint((fn << 3) | 0) + _encode_varint(v)
    if isinstance(v, (str, bytes, bytearray)):
        ev = v.encode() if isinstance(v, str) else bytes(v)
        return _encode_varint((fn << 3) | 2) + _encode_varint(len(ev)) + ev
    if isinstance(v, dict):
        nested = _build_proto(v)
        return _encode_varint((fn << 3) | 2) + _encode_varint(len(nested)) + nested
    return b""


def _build_proto(d: dict) -> bytes:
    return b"".join(_create_field(k, v) for k, v in d.items())


def _dec_varint(data: bytes, off: int) -> Tuple[Optional[int], int]:
    r, s = 0, 0
    while off < len(data):
        b = data[off]
        r |= (b & 0x7F) << s
        off += 1
        if not (b & 0x80):
            return r, off
        s += 7
    return None, off


def _extract_raw_fields(data: bytes) -> Dict[int, Any]:
    r, off, n = {}, 0, len(data)
    while off < n:
        h, off = _dec_varint(data, off)
        if h is None:
            break
        fn, wt = h >> 3, h & 7
        if wt == 0:
            v, off = _dec_varint(data, off)
            if v is not None:
                r[fn] = v
        elif wt == 2:
            ln, off = _dec_varint(data, off)
            if ln is None or off + ln > n:
                break
            r[fn] = bytes(data[off:off + ln])
            off += ln
        elif wt == 1:
            off += 8
        elif wt == 5:
            off += 4
        else:
            break
    return r


def _extract_major_login(ml_resp: bytes) -> Optional[Dict[str, Any]]:
    if not ml_resp or len(ml_resp) <= 32:
        return None
    cands = (
        [ml_resp[64:], ml_resp]
        if (len(ml_resp) > 64 and ml_resp[0] != 0x0A)
        else [ml_resp, ml_resp[64:]]
    )
    for cand in cands:
        if not cand:
            continue
        rf = _extract_raw_fields(cand)
        jb = rf.get(8)
        if isinstance(jb, bytes) and len(jb) > 50:
            ub = rf.get(10)
            return {
                "account_id": rf.get(1) if isinstance(rf.get(1), int) else None,
                "jwt": jb.decode("utf-8", "ignore"),
                "url": ub.decode("utf-8", "ignore") if isinstance(ub, bytes) else None,
            }
    return None


def _build_field_14(open_id: str) -> bytes:
    ob = open_id.encode("utf-8")
    return bytes([ob[i] ^ _XOR_KEYSTREAM[i % 32] for i in range(len(ob))])


# ═══════════════════════════════════════════════════════════════
#  VERSION CONFIG
# ═══════════════════════════════════════════════════════════════
_VERSION_CACHE: Dict[str, Any] = {}


def _check_version_bd() -> Tuple[str, str, str, str, str]:
    if _VERSION_CACHE:
        return tuple(_VERSION_CACHE.values())  # type: ignore

    url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={FALLBACK_APP_VERSION}&lang=bn"
        f"&device=android&channel=android&appstore=googleplay&region=BD"
        f"&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    try:
        r = requests.get(url, timeout=8, verify=False)
        if r.status_code == 200:
            j = r.json()
            su = (j.get("server_url") or "").strip().rstrip("/")
            if su:
                rel  = j.get("latest_release_version") or FALLBACK_RELEASE_VERSION
                rv   = j.get("remote_version") or FALLBACK_APP_VERSION
                gops = [u.strip().rstrip("/") for u in j.get("gop_url", "").split(";") if u.strip()]
                gop1 = gops[0] if gops else FALLBACK_API_BASE
                result = (rel, rv, su, gop1, FALLBACK_APP_VERSION)
                _VERSION_CACHE.update(dict(enumerate(result)))
                return result
    except Exception:
        pass

    result = (FALLBACK_RELEASE_VERSION, FALLBACK_APP_VERSION, FALLBACK_MAJOR_BASE, FALLBACK_API_BASE, FALLBACK_APP_VERSION)
    _VERSION_CACHE.update(dict(enumerate(result)))
    return result


# ═══════════════════════════════════════════════════════════════
#  PAYLOAD BUILDER
# ═══════════════════════════════════════════════════════════════
def _build_majorlogin_payload(open_id: str, access_token: str, client_ver: str,
                               device: Optional[Tuple] = None) -> bytes:
    ts_str = datetime.now(timezone(timedelta(hours=6))).strftime("%Y-%m-%d %H:%M:%S")

    if device:
        model, sys_sw, gpu_r, gpu_v = device
    else:
        model, sys_sw, gpu_r, gpu_v = random.choice(DEVICES)

    city, state = _random_city()

    payload = {
        3:   ts_str,
        4:   "free fire",
        5:   1,
        7:   str(client_ver or FALLBACK_APP_VERSION),
        8:   sys_sw,
        9:   "Handheld",
        10:  "WIFI",
        11:  "WIFI",
        12:  1610,
        13:  720,
        14:  "272",
        15:  "ARM64 FP ASIMD AES | 5606 | 8",
        16:  7659,
        17:  gpu_r,
        18:  f"OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
        19:  f"Google|{uuid.uuid4()}",
        20:  _random_bd_ip(),       # BD IP pool থেকে
        21:  "bn",                  # Bengali language
        22:  str(open_id),
        23:  "4",
        24:  "Handheld",
        25:  model,
        26:  "BD",                  # Bangladesh region — হার্ডকোড
        29:  str(access_token),
        30:  1,
        41:  "WIFI",
        42:  "WIFI",
        57:  "7428b253defc164018c604a1ebbfebdf",
        60:  105308,
        61:  71075,
        62:  2425,
        64:  71203,
        65:  105308,
        66:  71203,
        67:  105308,
        73:  2,
        74:  "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64",
        76:  1,
        77:  "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk",
        78:  3,
        79:  2,
        81:  "64",
        83:  "2019121229",
        85:  3,
        86:  "OpenGLES2",
        87:  4095,
        88:  4,
        90:  city,
        91:  state,
        92:  random.randint(8000, 12000),
        93:  "android",
        94:  "KqsHT/JBfwCTDMrgzKaDGNvGCbzfv1uZ2UygUeRU+Tgdrz78N42mIyaTLaKXIJ2Wx1WsVrUvLhxBcq2OO0dMoVwxYeruFFxb/8ByahXQZzVgE5Vq",
        95:  111207,
        96:  '{"cur_rate":[60,90,120],"support_etc2":false}',
        97:  1,
        99:  "4",
        100: "4",
        102: bytes.fromhex("43014246555d055663"),
        103: 1,
        104: 49863,
        105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
        107: "1.7808b26c4b1c200c",
    }
    return _encrypt_bytes(_build_proto(payload))


# ═══════════════════════════════════════════════════════════════
#  FILE SAVE
# ═══════════════════════════════════════════════════════════════
def _save_account(acc: Dict[str, Any]) -> bool:
    """accounts.txt ফাইলে uid:password ফরম্যাটে থ্রেড-সেফভাবে সেভ করে।"""
    try:
        line = f"{acc['uid']}:{acc['password']}\n"
        with _FILE_LOCK:
            with open(ACCOUNTS_FILE, "a", encoding="utf-8") as f:
                f.write(line)
        return True
    except Exception as e:
        print(f"  [!] accounts.txt সেভ করতে ব্যর্থ: {e}")
        return False


# ═══════════════════════════════════════════════════════════════
#  CORE: একটি BD অ্যাকাউন্ট তৈরি
# ═══════════════════════════════════════════════════════════════
def create_one_bd_account(idx: int, vc: Tuple) -> Optional[Dict[str, Any]]:
    rel_ver, remote_v, major_base, api_base, appv = vc
    client_ver = remote_v or appv

    # Device fingerprint — প্রতিটা account-এ ভিন্ন
    device = random.choice(DEVICES)
    model  = device[0]

    ua       = random.choice(USER_AGENTS)
    dev_id   = f"02-{uuid.uuid4()}"
    password = _make_password()
    api_host = api_base.replace("https://", "").replace("http://", "").split("/")[0]

    session = requests.Session()
    session.verify = False

    try:
        # ── 1) guest:register ──────────────────────────────────
        reg_payload = json.dumps({
            "app_id": 100067,
            "client_type": 2,
            "password": password,
            "source": 2,
        }, separators=(",", ":"))

        rh = {
            "Connection": "Keep-Alive",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json; charset=utf-8",
            "Host": api_host,
            "User-Agent": ua,
            "Cookie": COOKIE,
            "Authorization": f"Signature {_gen_signature(reg_payload)}",
        }
        for _retry in range(3):
            try:
                r = session.post(f"{api_base}/api/v2/oauth/guest:register",
                                 headers=rh, data=reg_payload, timeout=15)
                if r.status_code == 200 and r.json().get("code") == 0:
                    break
                time.sleep(0.3)
            except Exception:
                time.sleep(0.5)
        else:
            print(f"  [{idx}] 1) guest:register -> ব্যর্থ")
            return None

        uid = str(r.json()["data"]["uid"])
        print(f"  [{idx}] 1) guest:register -> OK | UID: {uid}")

        # ── 2) token:grant ─────────────────────────────────────
        tok_payload = json.dumps({
            "client_id": 100067,
            "client_secret": API_HEX_KEY,
            "client_type": 2,
            "device_id": dev_id,
            "password": password,
            "response_type": "token",
            "uid": int(uid),
        }, separators=(",", ":"))

        th = dict(rh)
        th["Authorization"] = f"Signature {_gen_signature(tok_payload)}"

        for _retry in range(3):
            try:
                r = session.post(f"{api_base}/api/v2/oauth/guest/token:grant",
                                 headers=th, data=tok_payload, timeout=15)
                if r.status_code == 200 and r.json().get("code") == 0:
                    break
                time.sleep(0.3)
            except Exception:
                time.sleep(0.5)
        else:
            print(f"  [{idx}] 2) token:grant -> ব্যর্থ")
            return None

        access_token = r.json()["data"]["access_token"]
        open_id      = r.json()["data"]["open_id"]
        print(f"  [{idx}] 2) token:grant -> OK | OpenID: {open_id}")

        # ── 3) MajorRegister ───────────────────────────────────
        mh = {
            "User-Agent": f"UnityPlayer/{UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "Authorization": f"Bearer {access_token}",
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "ReleaseVersion": str(rel_ver),
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": UNITY_VERSION,
        }

        chosen_name = None
        for _attempt in range(5):
            cand_name = _make_name()
            proto = _build_proto({
                1:  cand_name,
                2:  access_token,
                3:  open_id,
                5:  102000007,
                6:  4,
                7:  1,
                13: 1,
                14: _build_field_14(open_id),
                15: "bn",
                16: 1,
                22: FIELD_22,
            })
            mh["X-GA-SV"] = str(int(time.time()))
            r = session.post(f"{major_base}/MajorRegister",
                             headers=mh, data=_encrypt_bytes(proto), timeout=15)
            rf = _extract_raw_fields(r.content) if r.status_code == 200 else {}
            if r.status_code == 200 and 3 in rf:
                chosen_name = cand_name
                print(f"  [{idx}] 3) MajorRegister -> OK | Name: {cand_name}")
                break
            time.sleep(0.4)

        if not chosen_name:
            print(f"  [{idx}] 3) MajorRegister -> ব্যর্থ (নাম reject হয়েছে)")
            return None

        # ── 4) MajorLogin ──────────────────────────────────────
        enc_login = _build_majorlogin_payload(open_id, access_token, client_ver, device)
        mh["X-GA-SV"] = str(int(time.time()))

        token  = None
        surl   = None
        acc_id = None

        for _login_try in range(3):
            mh["X-GA-SV"] = str(int(time.time()))
            r = session.post(f"{major_base}/MajorLogin",
                             headers=mh, data=enc_login, timeout=15)
            print(f"  [{idx}] 4) MajorLogin -> HTTP {r.status_code}")
            if r.status_code != 200:
                time.sleep(0.5)
                continue

            parsed = _extract_major_login(r.content)
            if parsed and parsed.get("jwt"):
                token  = parsed["jwt"]
                surl   = parsed.get("url")
                acc_id = parsed.get("account_id")
                break

            # Fallback: regex JWT extract
            m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", r.content)
            if m:
                token = m.group(0).decode("utf-8", errors="ignore")
                break
            time.sleep(0.5)

        if not token:
            print(f"  [{idx}] 4) MajorLogin -> JWT পাওয়া যায়নি")
            return None

        # ── 4b) ChooseRegion (BD) — surl না পেলে ──────────────
        if not surl:
            ch_hdr = dict(mh)
            ch_hdr["Authorization"] = f"Bearer {token}"
            ch_hdr["X-GA-SV"]       = str(int(time.time()))
            cr = session.post(
                f"{major_base}/ChooseRegion",
                headers=ch_hdr,
                data=_encrypt_bytes(_build_proto({1: "BD"})),
                timeout=15,
            )
            print(f"  [{idx}]    ChooseRegion(BD) -> HTTP {cr.status_code}")
            if cr.status_code != 200:
                return None

            time.sleep(0.5)

            # Re-login after region choice
            for _login_try2 in range(3):
                mh["X-GA-SV"] = str(int(time.time()))
                enc_login = _build_majorlogin_payload(open_id, access_token, client_ver, device)
                r2 = session.post(f"{major_base}/MajorLogin",
                                  headers=mh, data=enc_login, timeout=15)
                p2 = _extract_major_login(r2.content) if r2.status_code == 200 else None
                if p2 and p2.get("url"):
                    token  = p2.get("jwt") or token
                    surl   = p2["url"]
                    acc_id = p2.get("account_id") or acc_id
                    break
                time.sleep(0.5)

            if not surl:
                print(f"  [{idx}]    Server URL পাওয়া যায়নি")
                return None

        if not surl.startswith(("http://", "https://")):
            surl = "https://" + surl
        surl = surl.rstrip("/")

        # ── 5) GetLoginData (verify & activate) ───────────────
        gld_hdr = dict(mh)
        gld_hdr["Authorization"] = f"Bearer {token}"
        gld_hdr["X-GA-SV"]       = str(int(time.time()))
        gld_hdr["Host"]           = surl.replace("https://", "").replace("http://", "").split("/")[0]

        for _gld_try in range(2):
            gld_hdr["X-GA-SV"] = str(int(time.time()))
            gr = session.post(f"{surl}/GetLoginData",
                              headers=gld_hdr, data=enc_login, timeout=15)
            print(f"  [{idx}] 5) GetLoginData -> HTTP {gr.status_code}")
            if gr.status_code == 200 and gr.content:
                break
            time.sleep(0.5)
        else:
            print(f"  [{idx}] 5) GetLoginData -> ব্যর্থ")
            return None

        # ── 6) ChooseNewbieChoice (in-game activation) ─────────
        try:
            nb_proto = _build_proto({1: 1, 2: 1, 3: 1})
            nb_hdr   = dict(gld_hdr)
            nb_hdr["X-GA-SV"] = str(int(time.time()))
            session.post(f"{major_base}/ChooseNewbieChoice",
                         headers=nb_hdr, data=_encrypt_bytes(nb_proto), timeout=10)
            print(f"  [{idx}] 6) NewbieChoice  -> OK")
        except Exception:
            pass  # Optional step — ব্যর্থ হলেও চলবে

        # ── JWT decode করে region confirm ─────────────────────
        try:
            pb = token.split(".")[1]
            pb += "=" * ((4 - len(pb) % 4) % 4)
            jwt_info  = json.loads(base64.urlsafe_b64decode(pb))
            lock_reg  = jwt_info.get("lock_region") or jwt_info.get("noti_region") or "BD"
            jwt_acc   = str(jwt_info.get("account_id") or "")
        except Exception:
            lock_reg = "BD"
            jwt_acc  = ""

        return {
            "uid":        uid,
            "password":   password,
            "name":       chosen_name,
            "region":     lock_reg,
            "account_id": str(acc_id or jwt_acc),
        }

    except Exception as e:
        print(f"  [{idx}] Exception: {e}")
        return None
    finally:
        session.close()


# ═══════════════════════════════════════════════════════════════
#  BATCH GENERATOR (Concurrent)
# ═══════════════════════════════════════════════════════════════
def generate_batch(count: int) -> List[Dict[str, Any]]:
    """count সংখ্যক BD অ্যাকাউন্ট concurrent-ভাবে তৈরি করে।"""
    print(f"\n[*] Version config লোড হচ্ছে...")
    vc = _check_version_bd()
    print(f"[✓] Version: {vc[0]} | Client: {vc[1]} | Server: {vc[2]}\n")

    results: List[Dict[str, Any]] = []
    lock = threading.Lock()

    def _worker(idx: int) -> Optional[Dict[str, Any]]:
        for _try in range(3):
            acc = create_one_bd_account(idx, vc)
            if acc:
                return acc
            print(f"  [{idx}] Retry {_try + 1}/3...")
            time.sleep(1.0)
        return None

    max_workers = min(count, 5)  # সর্বোচ্চ ৫টি concurrent — Garena rate limit এড়াতে
    print(f"[*] {count}টি অ্যাকাউন্ট তৈরি হচ্ছে ({max_workers} concurrent)...\n")

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_worker, i): i for i in range(1, count + 1)}
        for fut in as_completed(futures):
            try:
                acc = fut.result()
                if acc:
                    with lock:
                        results.append(acc)
                    saved = _save_account(acc)
                    status = "✓ সেভ হয়েছে" if saved else "✗ সেভ ব্যর্থ"
                    print(f"\n  ══ সফল [{futures[fut]}] ══")
                    print(f"  UID:      {acc['uid']}")
                    print(f"  Password: {acc['password']}")
                    print(f"  Name:     {acc['name']}")
                    print(f"  Region:   {acc['region']}")
                    print(f"  GameID:   {acc['account_id']}")
                    print(f"  File:     {status}\n")
                else:
                    print(f"\n  [✗] অ্যাকাউন্ট [{futures[fut]}] তৈরি হয়নি\n")
            except Exception as e:
                print(f"\n  [!] Worker error: {e}\n")

    return results


# ═══════════════════════════════════════════════════════════════
#  USER INPUT
# ═══════════════════════════════════════════════════════════════
def _ask_target_count() -> int:
    while True:
        try:
            raw = input("কয়টা অ্যাকাউন্ট তৈরি করতে চান? (1-50): ").strip()
            if not raw:
                print("  [!] সংখ্যা দিন।")
                continue
            n = int(raw)
            if 1 <= n <= 50:
                return n
            print("  [!] ১ থেকে ৫০ এর মধ্যে একটি সংখ্যা দিন।")
        except ValueError:
            print("  [!] শুধু সংখ্যা লিখুন।")
        except (KeyboardInterrupt, EOFError):
            print("\n[!] বাতিল করা হয়েছে।")
            raise SystemExit(1)


# ═══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("   ARIYAN BD ACCOUNT CREATOR — Free Fire Bangladesh")
    print("=" * 55)

    target = _ask_target_count()
    print(f"\n[✓] {target}টি BD অ্যাকাউন্ট তৈরি করা হবে।")
    print(f"[✓] সেভ ফাইল: {ACCOUNTS_FILE}")

    results = generate_batch(target)

    print("=" * 55)
    print(f"সম্পন্ন! {len(results)}/{target} অ্যাকাউন্ট তৈরি হয়েছে।")
    if results:
        print(f"[✓] সব অ্যাকাউন্ট '{ACCOUNTS_FILE}' ফাইলে সেভ হয়েছে (uid:password ফরম্যাটে)।")
    else:
        print("[!] কোনো অ্যাকাউন্ট তৈরি হয়নি।")
    print("=" * 55)
