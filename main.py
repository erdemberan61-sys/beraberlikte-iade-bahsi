import os
import json
import threading
from datetime import datetime, timezone, timedelta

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
TR_TZ = timezone(timedelta(hours=3))

_JAVA_SINIFLAR = {}

def _java_siniflari_hazirla():
    if not _JAVA_SINIFLAR:
        try:
            from jnius import autoclass
            _JAVA_SINIFLAR["URL"] = autoclass("java.net.URL")
            _JAVA_SINIFLAR["BufferedReader"] = autoclass("java.io.BufferedReader")
            _JAVA_SINIFLAR["InputStreamReader"] = autoclass("java.io.InputStreamReader")
            _JAVA_SINIFLAR["StringBuilder"] = autoclass("java.lang.StringBuilder")
        except Exception as e:
            _JAVA_SINIFLAR["HATA"] = f"{type(e).__name__}: {e}"

def android_http_get(url, referer="", cookie=""):
    try:
        _java_siniflari_hazirla()
        if "HATA" in _JAVA_SINIFLAR:
            return -1, _JAVA_SINIFLAR["HATA"], ""
        from jnius import autoclass, cast
        URL = _JAVA_SINIFLAR["URL"]
        BufferedReader = _JAVA_SINIFLAR["BufferedReader"]
        InputStreamReader = _JAVA_SINIFLAR["InputStreamReader"]
        StringBuilder = _JAVA_SINIFLAR["StringBuilder"]

        # Android sistem CookieHandler (otomatik cerez saklama ve gonderme)
        CookieHandler = autoclass("java.net.CookieHandler")
        if CookieHandler.getDefault() is None:
            CookieManager = autoclass("java.net.CookieManager")
            CookiePolicy = autoclass("java.net.CookiePolicy")
            cm = CookieManager()
            cm.setCookiePolicy(CookiePolicy.ACCEPT_ALL)
            CookieHandler.setDefault(cm)

        conn = cast("java.net.HttpURLConnection", URL(url).openConnection())
        conn.setRequestMethod("GET")
        conn.setConnectTimeout(10000)
        conn.setReadTimeout(12000)
        conn.setInstanceFollowRedirects(True)
        conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36")
        conn.setRequestProperty("Accept", "application/json, text/plain, */*")
        conn.setRequestProperty("Accept-Language", "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7")
        conn.setRequestProperty("Sec-Ch-Ua", '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"')
        conn.setRequestProperty("Sec-Ch-Ua-Mobile", "?1")
        conn.setRequestProperty("Sec-Ch-Ua-Platform", '"Android"')
        conn.setRequestProperty("Sec-Fetch-Dest", "empty")
        conn.setRequestProperty("Sec-Fetch-Mode", "cors")
        conn.setRequestProperty("Sec-Fetch-Site", "same-origin")
        if referer:
            conn.setRequestProperty("Referer", referer)

        code = conn.getResponseCode()
        stream = conn.getInputStream() if code < 400 else conn.getErrorStream()
        if stream is None:
            return code, "", ""
        reader = BufferedReader(InputStreamReader(stream, "UTF-8"))
        sb = StringBuilder()
        line = reader.readLine()
        while line is not None:
            sb.append(line)
            line = reader.readLine()
        reader.close()
        return code, str(sb.toString()), ""
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}", ""

def devalue_coz(data_list):
    if not isinstance(data_list, list) or not data_list:
        return {}
    n = len(data_list)
    sonuclar = [None] * n
    durum = [0] * n
    yigin = [0]
    while yigin:
        idx = yigin[-1]
        if not isinstance(idx, int) or idx < 0 or idx >= n or durum[idx] == 2:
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

        lbl_takim = Label(text=etiket, halign="left", valign="middle", color=(0.9, 0.93, 0.96, 1), font_size="14sp")
        lbl_takim.bind(size=lbl_takim.setter("text_size"))

        lbl_oran = Label(text=f"{oran:.2f}", halign="right", valign="middle", bold=True, color=(0.29, 0.87, 0.50, 1), font_size="16sp", size_hint_x=0.3)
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
        self.title = "Beraberlikte Iade Bahsi"
        self.ayar_yolu = os.path.join(self.user_data_dir, "ayar_v3.json")

        ana = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        baslik = Label(text="Beraberlikte İade (>1.50)", bold=True, font_size="18sp", color=(0.22, 0.74, 0.97, 1), halign="left", valign="middle")
        baslik.bind(size=baslik.setter("text_size"))

        btn_yenile = Button(text="Yenile", size_hint_x=None, width=dp(90), background_normal="", background_color=(0.15, 0.39, 0.92, 1), bold=True)
        btn_yenile.bind(on_release=lambda *_: self.taramayi_baslat())
        ust.add_widget(baslik)
        ust.add_widget(btn_yenile)
        ana.add_widget(ust)

        adres_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
        self.adres_input = TextInput(hint_text="Yeni numara (örn: 0694)", multiline=False, input_filter="int", background_normal="", background_color=(0.12, 0.16, 0.23, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.58, 0.64, 0.72, 1), padding=[dp(10), dp(10)])
        btn_adres = Button(text="Güncelle", size_hint_x=None, width=dp(95), background_normal="", background_color=(0.22, 0.65, 0.91, 1), color=(0.06, 0.09, 0.16, 1), bold=True)
        btn_adres.bind(on_release=self.adres_guncelle_tiklandi)
        adres_bar.add_widget(self.adres_input)
        adres_bar.add_widget(btn_adres)
        ana.add_widget(adres_bar)

        self.durum_lbl = Label(text="Hazır.", size_hint_y=None, height=dp(26), font_size="12sp", color=(0.58, 0.64, 0.72, 1))
        ana.add_widget(self.durum_lbl)

        scroll = ScrollView()
        self.liste_alani = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
        self.liste_alani.bind(minimum_height=self.liste_alani.setter("height"))
        scroll.add_widget(self.liste_alani)
        ana.add_widget(scroll)

        _java_siniflari_hazirla()
        Clock.schedule_once(lambda *_: self.taramayi_baslat(), 0.5)
        return ana

    def domain_oku(self):
        if os.path.exists(self.ayar_yolu):
            try:
                with open(self.ayar_yolu, "r") as f:
                    return json.load(f).get("domain", "https://www.hepsibahis0694.com")
            except Exception:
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
        self.durum_lbl.text = "Android ağ katmanı ile bağlanıyor..."
        self.liste_alani.clear_widgets()
        threading.Thread(target=self._arka_plan_tara, daemon=True).start()

    def _iteratif_topla(self, kok, kosul_fn):
        sonuc = []
        yigin = [kok]
        gorulen = set()
        while yigin:
            cur = yigin.pop()
            if isinstance(cur, dict):
                oid = id(cur)
                if oid in gorulen:
                    continue
                gorulen.add(oid)
                if kosul_fn(cur):
                    sonuc.append(cur)
                yigin.extend(cur.values())
            elif isinstance(cur, list):
                oid = id(cur)
                if oid in gorulen:
                    continue
                gorulen.add(oid)
                yigin.extend(cur)
        return sonuc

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
        domain = self.domain_oku()
        su_an = datetime.now(TR_TZ)
        ref = f"{domain}/tr/sportsbook/football"
        try:
            _, _, cerez = android_http_get(ref, referer=domain)
            veriler = []
            son_kod = 0
            for yol in ["/tr/sportsbook/football/today", "/tr/sportsbook/football/tomorrow"]:
                kod, metin, _ = android_http_get(f"{domain}{yol}/__data.json", referer=ref, cookie=cerez)
                son_kod = f"{kod} ({metin[:70]})" if kod == -1 else kod
                if kod == 200 and metin:
                    ham = json.loads(metin)
                    for node in ham.get("nodes", []):
                        if node and node.get("type") == "data":
                            veriler.append(devalue_coz(node["data"]))

            if not veriler:
                Clock.schedule_once(lambda *_: self._sonuclari_goster([], domain, su_an, hata=f"Veri alınamadı (HTTP {son_kod})"))
                return

            ham_maclar = self._iteratif_topla(veriler, lambda d: d.get("sport") == "Football" and "competitors" in d and "startTime" in d)
            bulunanlar = []
            gorulen_id = set()

            for mac in ham_maclar:
                mid = mac.get("id")
                if mid in gorulen_id:
                    continue
                gorulen_id.add(mid)

                comps = mac.get("competitors") or []
                if len(comps) < 2:
                    continue
                ev = comps[0].get("name", "Ev")
                dep = comps[1].get("name", "Deplasman")

                st_str = str(mac.get("startTime", ""))
                try:
                    dt_mac = datetime.fromisoformat(st_str.replace("Z", "+00:00")).astimezone(TR_TZ)
                    if dt_mac < su_an:
                        continue
                    saat_str = dt_mac.strftime("%d.%m %H:%M")
                except Exception:
                    saat_str = st_str[:16]

                marketler = self._iteratif_topla(mac, lambda d: "outcomes" in d and ("market" in d or "type" in d))
                secimler = self._dnb_kontrol(marketler, ev, dep)
                if secimler:
                    bulunanlar.append({"mac": f"{ev} - {dep}", "saat": saat_str, "secimler": secimler})

            Clock.schedule_once(lambda *_: self._sonuclari_goster(bulunanlar, domain, su_an, toplam_mac=len(gorulen_id)))
        except Exception as e:
            err = f"Hata: {type(e).__name__} - {str(e)[:60]}"
            Clock.schedule_once(lambda *_: self._sonuclari_goster([], domain, su_an, hata=err))

    def _sonuclari_goster(self, bulunanlar, domain, su_an, hata=None, toplam_mac=0):
        self.liste_alani.clear_widgets()
        temiz_domain = domain.replace("https://www.", "").replace("https://", "")
        saat = su_an.strftime("%H:%M")

        if hata:
            self.durum_lbl.text = f"Kaynak: {temiz_domain} • {hata}"
            self.liste_alani.add_widget(Label(text=f"{hata}\nAdresi kontrol edip Yenile'ye basın.", color=(0.97, 0.44, 0.44, 1), halign="center", size_hint_y=None, height=dp(80)))
            return

        self.durum_lbl.text = f"Kaynak: {temiz_domain} • Taranan: {toplam_mac} maç • Saat: {saat}"

        if not bulunanlar:
            self.liste_alani.add_widget(Label(text=f"{toplam_mac} maç tarandı.\nŞu an > 1.50 Beraberlikte İade maçı yok.", color=(0.58, 0.64, 0.72, 1), halign="center", size_hint_y=None, height=dp(80)))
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

            lbl_mac = Label(text=b["mac"], bold=True, font_size="16sp", color=(1, 1, 1, 1), halign="left", size_hint_y=None, height=dp(28))
            lbl_mac.bind(size=lbl_mac.setter("text_size"))

            kart.add_widget(ust)
            kart.add_widget(lbl_mac)
            for etiket, oran in b["secimler"]:
                kart.add_widget(OranSatiri(etiket, oran))
            self.liste_alani.add_widget(kart)

if __name__ == "__main__":
    BeraberlikteIadeApp().run()
