import re

kod = open("main.py").read()

# 1. devalue_coz fonksiyonunu tamamen recursive olmaktan cikar (iteratif yap)
eski_devalue = re.search(r"def devalue_coz\(data_list\):.*?(?=\nclass )", kod, flags=re.S)
assert eski_devalue, "devalue_coz bulunamadi"

yeni_devalue = '''def devalue_coz(data_list):
    if not isinstance(data_list, list) or not data_list:
        return {}
    n = len(data_list)
    sonuclar = [None] * n
    durum = [0] * n  # 0: yeni, 1: isleniyor, 2: bitti
    yigin = [0]
    while yigin:
        idx = yigin[-1]
        if not isinstance(idx, int) or idx < 0 or idx >= n:
            yigin.pop()
            continue
        if durum[idx] == 2:
            yigin.pop()
            continue
        val = data_list[idx]
        if durum[idx] == 0:
            durum[idx] = 1
            if isinstance(val, dict):
                sonuclar[idx] = {}
                for v in val.values():
                    if isinstance(v, int) and 0 <= v < n and durum[v] == 0:
                        yigin.append(v)
            elif isinstance(val, list):
                sonuclar[idx] = []
                for v in val:
                    if isinstance(v, int) and 0 <= v < n and durum[v] == 0:
                        yigin.append(v)
            else:
                sonuclar[idx] = val
                durum[idx] = 2
                yigin.pop()
        else:
            if isinstance(val, dict):
                d = sonuclar[idx]
                for k, v in val.items():
                    d[k] = sonuclar[v] if (isinstance(v, int) and 0 <= v < n) else v
            elif isinstance(val, list):
                lst = sonuclar[idx]
                for v in val:
                    lst.append(sonuclar[v] if (isinstance(v, int) and 0 <= v < n) else v)
            durum[idx] = 2
            yigin.pop()
    return sonuclar[0]
'''

kod = kod[:eski_devalue.start()] + yeni_devalue + kod[eski_devalue.end():]

# 2. Android'de requests C-SSL cokmesini onlemek icin dahili urllib + ssl kullan
guvenli_get = '''
import urllib.request
import ssl as _ssl

def _android_http_get(url, headers=None, timeout=12):
    ctx = _ssl._create_unverified_context()
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.status, resp.read().decode("utf-8", errors="ignore")
'''

if "_android_http_get" not in kod:
    kod = guvenli_get + "\n" + kod

# requests.get cagrilarini _android_http_get ile degistir
kod = re.sub(
    r'r\s*=\s*requests\.get\(f"\{mevcut\}/tr/sportsbook/__data\.json",\s*headers=HEADERS,\s*timeout=6\)\s*if\s*r\.status_code\s*==\s*200:',
    'st, _ = _android_http_get(f"{mevcut}/tr/sportsbook/__data.json", headers=HEADERS, timeout=6)\n            if st == 200:',
    kod
)
kod = re.sub(
    r'r\s*=\s*requests\.get\(f"\{aday\}/tr/sportsbook/__data\.json",\s*headers=HEADERS,\s*timeout=6\)\s*if\s*r\.status_code\s*==\s*200:',
    'st, _ = _android_http_get(f"{aday}/tr/sportsbook/__data.json", headers=HEADERS, timeout=6)\n                if st == 200:',
    kod
)
kod = re.sub(
    r'r\s*=\s*requests\.get\(f"\{domain\}\{yol\}/__data\.json",\s*headers=HEADERS,\s*timeout=12\)\s*if\s*r\.status_code\s*!=\s*200:\s*return None\s*ham\s*=\s*r\.json\(\)',
    'st, metin = _android_http_get(f"{domain}{yol}/__data.json", headers=HEADERS, timeout=12)\n            if st != 200:\n                return None\n            ham = json.loads(metin)',
    kod
)

# 3. Ekrana adim adim canli durum yazdir (nerede ne oldugunu gor)
kod = kod.replace(
    'aktif = self._otomatik_domain_bul(kayitli)',
    'Clock.schedule_once(lambda dt: setattr(self.durum_lbl, "text", "1/4 Site adresi kontrol ediliyor..."))\n        aktif = self._otomatik_domain_bul(kayitli)'
)
kod = kod.replace(
    'veriler = []',
    'Clock.schedule_once(lambda dt: setattr(self.durum_lbl, "text", "2/4 Bulten verisi indiriliyor..."))\n        veriler = []'
)
kod = kod.replace(
    'ham_maclar = []',
    'Clock.schedule_once(lambda dt: setattr(self.durum_lbl, "text", "3/4 Maclar ve oranlar ayiklanıyor..."))\n        ham_maclar = []'
)

open("main.py", "w").write(kod)
print("TUM RECURSION VE C-SSL COKME SEBEPLERI TEMIZLENDI!")
