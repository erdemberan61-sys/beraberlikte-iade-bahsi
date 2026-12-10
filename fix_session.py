import re

kod = open("main.py").read()

# 1. Eski _android_http_get fonksiyonunu sil
kod = re.sub(r'import urllib\.request\s*\nimport ssl as _ssl\s*\ndef _android_http_get\(.*?\):.*?return resp\.status, resp\.read\(\)\.decode\("utf-8", errors="ignore"\)\s*', '', kod, flags=re.S)

# 2. Tam Chrome basliklari ve oturum (Session) yonetimi ekle
yeni_http = '''import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
import requests

CHROME_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Sec-Ch-Ua": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
    "Sec-Ch-Ua-Mobile": "?1",
    "Sec-Ch-Ua-Platform": '"Android"',
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin"
}

_SESSION = None
_SON_DOMAIN = None

def _oturum_al(domain):
    global _SESSION, _SON_DOMAIN
    if _SESSION is None or _SON_DOMAIN != domain:
        _SESSION = requests.Session()
        _SESSION.verify = False
        _SESSION.headers.update(CHROME_HEADERS)
        _SESSION.headers["Referer"] = f"{domain}/tr/sportsbook/football"
        try:
            _SESSION.get(f"{domain}/tr/sportsbook/football", timeout=10)
        except Exception:
            pass
        _SON_DOMAIN = domain
    return _SESSION

def _android_http_get(url, headers=None, timeout=12):
    m = re.match(r"(https?://[^/]+)", url)
    domain = m.group(1) if m else "https://www.hepsibahis0694.com"
    s = _oturum_al(domain)
    r = s.get(url, timeout=timeout)
    return r.status_code, r.text
'''

if "def _oturum_al(" not in kod:
    kod = yeni_http + "\n" + kod

open("main.py", "w").write(kod)
print("Session + Chrome basliklari eklendi!")
