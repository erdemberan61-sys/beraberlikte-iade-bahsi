import re

kod = open("main.py").read()

# _otomatik_domain_bul fonksiyonunu sadece mevcut/girilen adresi kontrol edecek sekilde sadeleştir (otomatik numara artirmayi kaldir)
eski_fn = re.search(r"    def _otomatik_domain_bul\(self, mevcut\):.*?(?=\n    def _veri_cek)", kod, flags=re.S)
assert eski_fn, "_otomatik_domain_bul bulunamadi"

yeni_fn = '''    def _otomatik_domain_bul(self, mevcut):
        try:
            st, _ = _android_http_get(f"{mevcut}/tr/sportsbook/__data.json", headers=HEADERS, timeout=8)
            if st == 200:
                return mevcut
        except Exception:
            pass
        return None
'''

kod = kod[:eski_fn.start()] + yeni_fn + kod[eski_fn.end():]
kod = kod.replace("hepsibahis2524.com", "hepsibahis0694.com")

open("main.py", "w").write(kod)
print("Otomatik domain tarama kaldirildi, sadece manuel adres aktif!")
