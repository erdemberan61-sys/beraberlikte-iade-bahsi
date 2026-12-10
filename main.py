import urllib3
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


import sys
import threading
threading.stack_size(8 * 1024 * 1024)
import sys

import threading, traceback
from kivy.clock import Clock

def _excepthook(exc_type, exc_value, exc_tb):
    hata = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))[-400:]
    print("KRITIK HATA:", hata)

sys.excepthook = _excepthook
if hasattr(threading, "excepthook"):
    threading.excepthook = lambda args: _excepthook(args.exc_type, args.exc_value, args.exc_traceback)

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
import requests as _req
_orig_get = _req.Session.request
def _patched_request(self, method, url, **kwargs):
    kwargs.setdefault("verify", False)
    kwargs.setdefault("timeout", 15)
    headers = kwargs.setdefault("headers", {})
    headers.setdefault("User-Agent", "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36")
    return _orig_get(self, method, url, **kwargs)
_req.Session.request = _patched_request

import os
import re
import json
import threading
from datetime import datetime, timezone, timedelta
import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

Window.clearcolor = (0.06, 0.09, 0.16, 1)

MIN_ORAN = 1.50
HEDEF_MAC_SAYISI = 3
TR_TZ = timezone(timedelta(hours=3))

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "tr-TR,tr;q=0.9"
}


def devalue_coz(data_list):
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

class KartKutusu(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = dp(14)
        self.spacing = dp(8)
        self.size_hint_y = None
        self.bind(minimum_height=self.setter("height"))
        with self.canvas.before:
            Color(0.12, 0.16, 0.23, 1)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
        self.bind(pos=self._guncelle, size=self._guncelle)

    def _guncelle(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size


class OranSatiri(BoxLayout):
    def __init__(self, etiket, oran, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.padding = [dp(12), dp(10)]
        self.size_hint_y = None
        self.height = dp(42)
        with self.canvas.before:
            Color(0.06, 0.09, 0.16, 1)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            Color(0.13, 0.77, 0.37, 1)
            self.sol_serit = RoundedRectangle(pos=self.pos, size=(dp(4), self.height), radius=[dp(2)])
        self.bind(pos=self._guncelle, size=self._guncelle)

        lbl_takim = Label(
            text=etiket,
            halign="left",
            valign="middle",
            color=(0.9, 0.93, 0.96, 1),
            font_size="14sp"
        )
        lbl_takim.bind(size=lbl_takim.setter("text_size"))

        lbl_oran = Label(
            text=f"{oran:.2f}",
            halign="right",
            valign="middle",
            bold=True,
            color=(0.29, 0.87, 0.50, 1),
            font_size="16sp",
            size_hint_x=0.3
        )
        lbl_oran.bind(size=lbl_oran.setter("text_size"))

        self.add_widget(lbl_takim)
        self.add_widget(lbl_oran)

    def _guncelle(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.sol_serit.pos = self.pos
        self.sol_serit.size = (dp(4), self.height)


class BeraberlikteIadeApp(App):
    def build(self):
        self.title = "Beraberlikte İade Bahsi"
        self.ayar_yolu = os.path.join(self.user_data_dir, "ayar.json")

        ana = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        baslik = Label(
            text="Beraberlikte İade (>1.50)",
            bold=True,
            font_size="18sp",
            color=(0.22, 0.74, 0.97, 1),
            halign="left",
            valign="middle"
        )
        baslik.bind(size=baslik.setter("text_size"))

        btn_yenile = Button(
            text="Yenile",
            size_hint_x=None,
            width=dp(90),
            background_normal="",
            background_color=(0.15, 0.39, 0.92, 1),
            bold=True
        )
        btn_yenile.bind(on_release=lambda *_: self.taramayi_baslat())
        ust.add_widget(baslik)
        ust.add_widget(btn_yenile)
        ana.add_widget(ust)

        adres_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
        self.adres_input = TextInput(
            hint_text="Yeni numara (örn: 2525)",
            multiline=False,
            input_filter="int",
            background_normal="",
            background_color=(0.12, 0.16, 0.23, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.58, 0.64, 0.72, 1),
            padding=[dp(10), dp(10)]
        )
        btn_adres = Button(
            text="Güncelle",
            size_hint_x=None,
            width=dp(95),
            background_normal="",
            background_color=(0.05, 0.65, 0.91, 1),
            color=(0.06, 0.09, 0.16, 1),
            bold=True
        )
        btn_adres.bind(on_release=self.adres_guncelle_tiklandi)
        adres_bar.add_widget(self.adres_input)
        adres_bar.add_widget(btn_adres)
        ana.add_widget(adres_bar)

        self.durum_lbl = Label(
            text="Başlatılıyor...",
            size_hint_y=None,
            height=dp(24),
            font_size="12sp",
            color=(0.58, 0.64, 0.72, 1)
        )
        ana.add_widget(self.durum_lbl)

        scroll = ScrollView()
        self.liste_alani = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
        self.liste_alani.bind(minimum_height=self.liste_alani.setter("height"))
        scroll.add_widget(self.liste_alani)
        ana.add_widget(scroll)

        Clock.schedule_once(lambda *_: self.taramayi_baslat(), 0.3)
        return ana

    def domain_oku(self):
        if os.path.exists(self.ayar_yolu):
            try:
                with open(self.ayar_yolu, "r") as f:
                    return json.load(f).get("domain", "https://www.hepsibahis0694.com")
            except Exception as e:
                pass
        return "https://www.hepsibahis0694.com"

    def domain_kaydet(self, numara_veya_url):
        temiz = numara_veya_url.strip()
        if temiz.isdigit():
            yeni = f"https://www.hepsibahis{temiz}.com"
        elif not temiz.startswith("http"):
            yeni = "https://" + temiz
        else:
            yeni = temiz
        yeni = yeni.rstrip("/")
        os.makedirs(os.path.dirname(self.ayar_yolu), exist_ok=True)
        with open(self.ayar_yolu, "w") as f:
            json.dump({"domain": yeni}, f)
        return yeni

    def adres_guncelle_tiklandi(self, *_):
        girilen = self.adres_input.text.strip()
        if girilen:
            self.domain_kaydet(girilen)
            self.adres_input.text = ""
            self.taramayi_baslat()

    def taramayi_baslat(self):
        self.durum_lbl.text = "Hepsibahis bülteni taranıyor, lütfen bekleyin..."
        self.liste_alani.clear_widgets()
        Clock.schedule_once(lambda dt: self._arka_plan_tara(), 0.2)

    def _otomatik_domain_bul(self, mevcut):
        try:
            st, _ = _android_http_get(f"{mevcut}/tr/sportsbook/__data.json", headers=HEADERS, timeout=8)
            if st == 200:
                return mevcut
        except Exception:
            pass
        return None

    def _veri_cek(self, domain, yol):
        try:
            st, metin = _android_http_get(f"{domain}{yol}/__data.json", headers=HEADERS, timeout=12)
            if st != 200:
                return None
            ham = json.loads(metin)
            sonuclar = []
            for node in ham.get("nodes", []):
                if node and node.get("type") == "data":
                    sonuclar.append(devalue_coz(node["data"]))
            return sonuclar
        except Exception as e:
            return None

    def _maclari_topla(self, obj, liste):
        yigin = [obj]
        gorulen = set()
        while yigin:
            cur = yigin.pop()
            if isinstance(cur, dict):
                oid = id(cur)
                if oid in gorulen:
                    continue
                gorulen.add(oid)
                if cur.get("sport") == "Football" and "competitors" in cur and "startTime" in cur:
                    liste.append(cur)
                yigin.extend(cur.values())
            elif isinstance(cur, list):
                oid = id(cur)
                if oid in gorulen:
                    continue
                gorulen.add(oid)
                yigin.extend(cur)

    def _marketleri_topla(self, obj, liste):
        yigin = [obj]
        gorulen = set()
        while yigin:
            cur = yigin.pop()
            if isinstance(cur, dict):
                oid = id(cur)
                if oid in gorulen:
                    continue
                gorulen.add(oid)
                if "outcomes" in cur and ("market" in cur or "type" in cur):
                    liste.append(cur)
                yigin.extend(cur.values())
            elif isinstance(cur, list):
                oid = id(cur)
                if oid in gorulen:
                    continue
                gorulen.add(oid)
                yigin.extend(cur)

    def _dnb_kontrol(self, market_listesi, ev, dep):
        uygun = {}
        for m in market_listesi or []:
            if not isinstance(m, dict):
                continue
            m_tip = str(m.get("type", "")).lower()
            m_adi = str(m.get("market", "")).lower()
            sec = str(m.get("section", "")).lower()

            if "half" in m_tip or "half" in m_adi or (sec and sec != "match"):
                continue

            if any(k in (m_tip + m_adi) for k in ["drawnobet", "draw_no_bet"]):
                for out in m.get("outcomes") or []:
                    if out.get("status") != "ACTIVE":
                        continue
                    try:
                        oran = float(out.get("odds") or 0)
                    except (ValueError, TypeError):
                        oran = 0
                    if oran > MIN_ORAN:
                        val = str(out.get("value") or out.get("name") or "")
                        if val in ["1", "HOME", "home"]:
                            etiket = f"Ev Sahibi ({ev})"
                        elif val in ["2", "AWAY", "away"]:
                            etiket = f"Deplasman ({dep})"
                        else:
                            etiket = val
                        uygun[etiket] = oran
        return list(uygun.items())

    def _arka_plan_tara(self):
        try:
            self._arka_plan_tara_ic()
        except Exception as e:
            err_msg = f"Hata ({type(e).__name__}): {str(e)[:90]}"
            Clock.schedule_once(lambda dt: setattr(self.durum_lbl, "text", err_msg))

    def _arka_plan_tara_ic(self):
        kayitli = self.domain_oku()
        Clock.schedule_once(lambda dt: setattr(self.durum_lbl, "text", "1/4 Site adresi kontrol ediliyor..."))
        aktif = self._otomatik_domain_bul(kayitli)
        su_an = datetime.now(TR_TZ)

        if not aktif:
            Clock.schedule_once(lambda *_: self._sonuclari_goster([], kayitli, su_an, hata=True))
            return

        Clock.schedule_once(lambda dt: setattr(self.durum_lbl, "text", "2/4 Bulten verisi indiriliyor..."))
        veriler = []
        for yol in ["/tr/sportsbook/football/today", "/tr/sportsbook/football/tomorrow", "/tr/sportsbook/football"]:
            v = self._veri_cek(aktif, yol)
            if v:
                veriler.extend(v)

        Clock.schedule_once(lambda dt: setattr(self.durum_lbl, "text", "3/4 Maclar ve oranlar ayiklanıyor..."))
        ham_maclar = []
        self._maclari_topla(veriler, ham_maclar)

        tekil = {}
        for m in ham_maclar:
            mid = m.get("id")
            if not mid or mid in tekil:
                continue
            try:
                dt = datetime.fromisoformat(m["startTime"].replace("Z", "+00:00")).astimezone(TR_TZ)
                if dt > su_an:
                    m["_dt"] = dt
                    tekil[mid] = m
            except Exception as e:
                pass

        bulunanlar = []
        for m in sorted(tekil.values(), key=lambda x: x["_dt"]):
            if len(bulunanlar) >= HEDEF_MAC_SAYISI:
                break
            comps = m.get("competitors") or []
            ev = comps[0].get("translation", {}).get("name") or comps[0].get("name", "") if len(comps) > 0 else ""
            dep = comps[1].get("translation", {}).get("name") or comps[1].get("name", "") if len(comps) > 1 else ""

            secimler = self._dnb_kontrol(m.get("markets"), ev, dep)
            if not secimler:
                detay = self._veri_cek(aktif, f"/tr/sportsbook/fixture/{m['id']}")
                if detay:
                    dm = []
                    self._marketleri_topla(detay, dm)
                    secimler = self._dnb_kontrol(dm, ev, dep)

            if secimler:
                bulunanlar.append({
                    "mac": f"{ev} - {dep}",
                    "saat": m["_dt"].strftime("%d.%m %H:%M"),
                    "secimler": secimler
                })

        Clock.schedule_once(lambda *_: self._sonuclari_goster(bulunanlar, aktif, su_an, hata=False))

    def _sonuclari_goster(self, bulunanlar, domain, su_an, hata=False):
        self.liste_alani.clear_widgets()
        kaynak = domain.replace("https://www.", "")
        self.durum_lbl.text = f"Kaynak: {kaynak}  •  Saat: {su_an.strftime('%H:%M')}"

        if hata:
            lbl = Label(
                text=f"Siteye ulaşılamadı ({type(e).__name__}: {str(e)[:80]}).\nYukarıdaki kutuya yeni numarayı (örn: 2525) yazıp Güncelle'ye basın.",
                color=(0.98, 0.5, 0.5, 1),
                halign="center",
                size_hint_y=None,
                height=dp(90)
            )
            lbl.bind(size=lbl.setter("text_size"))
            self.liste_alani.add_widget(lbl)
            return

        if not bulunanlar:
            lbl = Label(
                text="Şu an kriterlere uygun (> 1.50) maç bulunamadı.",
                color=(0.6, 0.65, 0.75, 1),
                size_hint_y=None,
                height=dp(60)
            )
            self.liste_alani.add_widget(lbl)
            return

        for i, b in enumerate(bulunanlar, 1):
            kart = KartKutusu()
            ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(20))
            lbl_no = Label(text=f"MAÇ #{i}", font_size="12sp", color=(0.58, 0.64, 0.72, 1), halign="left")
            lbl_no.bind(size=lbl_no.setter("text_size"))
            lbl_saat = Label(text=f"Saat: {b['saat']}", font_size="12sp", color=(0.22, 0.74, 0.97, 1), halign="right")
            lbl_saat.bind(size=lbl_saat.setter("text_size"))
            ust.add_widget(lbl_no)
            ust.add_widget(lbl_saat)

            lbl_mac = Label(
                text=b["mac"],
                bold=True,
                font_size="16sp",
                color=(1, 1, 1, 1),
                halign="left",
                size_hint_y=None,
                height=dp(28)
            )
            lbl_mac.bind(size=lbl_mac.setter("text_size"))

            kart.add_widget(ust)
            kart.add_widget(lbl_mac)

            for etiket, oran in b["secimler"]:
                kart.add_widget(OranSatiri(etiket, oran))

            self.liste_alani.add_widget(kart)


if __name__ == "__main__":
    BeraberlikteIadeApp().run()
