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

TR_TZ = timezone(timedelta(hours=3))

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
        self.spacing = dp(10)
        self.size_hint_y = None
        self.bind(minimum_height=self.setter("height"))
        with self.canvas.before:
            Color(0.12, 0.16, 0.23, 1)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
        self.bind(pos=self._guncelle, size=self._guncelle)

    def _guncelle(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

class OranSatiri(BoxLayout):
    def __init__(self, taraf, takim, oran, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.padding = [dp(14), dp(10)]
        self.spacing = dp(8)
        self.size_hint_y = None
        self.height = dp(56)

        with self.canvas.before:
            Color(0.07, 0.10, 0.17, 1)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(0.13, 0.77, 0.37, 1)
            self.sol_serit = RoundedRectangle(pos=self.pos, size=(dp(5), self.height), radius=[dp(2)])
        self.bind(pos=self._guncelle, size=self._guncelle)

        sol_kutu = BoxLayout(orientation="vertical", spacing=dp(2))
        lbl_ust = Label(
            text=f"Beraberlikte İade • {taraf}",
            halign="left", valign="middle",
            color=(0.58, 0.68, 0.82, 1),
            font_size="11sp", size_hint_y=None, height=dp(16)
        )
        lbl_ust.bind(size=lbl_ust.setter("text_size"))

        lbl_takim = Label(
            text=takim,
            halign="left", valign="middle",
            bold=True,
            color=(0.95, 0.97, 1.0, 1),
            font_size="14sp",
            shorten=True, shorten_from="right"
        )
        lbl_takim.bind(size=lbl_takim.setter("text_size"))

        sol_kutu.add_widget(lbl_ust)
        sol_kutu.add_widget(lbl_takim)

        lbl_oran = Label(
            text=f"{oran:.2f}",
            halign="right", valign="middle",
            bold=True,
            color=(0.29, 0.87, 0.50, 1),
            font_size="18sp",
            size_hint_x=None, width=dp(68)
        )
        lbl_oran.bind(size=lbl_oran.setter("text_size"))

        self.add_widget(sol_kutu)
        self.add_widget(lbl_oran)

    def _guncelle(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.sol_serit.pos = self.pos
        self.sol_serit.size = (dp(5), self.height)

class BeraberlikteIadeApp(App):
    def build(self):
        self.title = "Beraberlikte Iade Bahsi"
        self.ayar_yolu = os.path.join(self.user_data_dir, "ayar_v3.json")
        self.webview = None
        self.tarama_aktif = False

        ayarlar = self.ayarlari_oku()
        self.min_oran = ayarlar.get("min_oran", 1.50)
        aktif_no = self.domain_no_cikar(ayarlar.get("domain", "https://www.hepsibahis0694.com"))

        ana = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        self.baslik_lbl = Label(
            text=f"Beraberlikte İade (>={self.min_oran:.2f})",
            bold=True, font_size="17sp",
            color=(0.22, 0.74, 0.97, 1),
            halign="left", valign="middle"
        )
        self.baslik_lbl.bind(size=self.baslik_lbl.setter("text_size"))

        btn_yenile = Button(text="Yenile", size_hint_x=None, width=dp(90), background_normal="", background_color=(0.15, 0.39, 0.92, 1), bold=True)
        btn_yenile.bind(on_release=lambda *_: self.taramayi_baslat())
        ust.add_widget(self.baslik_lbl)
        ust.add_widget(btn_yenile)
        ana.add_widget(ust)

        ayar_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
        self.adres_input = TextInput(
            hint_text=f"No ({aktif_no})",
            multiline=False, input_filter="int",
            background_normal="", background_color=(0.12, 0.16, 0.23, 1),
            foreground_color=(1, 1, 1, 1), hint_text_color=(0.58, 0.64, 0.72, 1),
            padding=[dp(10), dp(10)]
        )
        self.oran_input = TextInput(
            hint_text=f"Oran ({self.min_oran:.2f})",
            multiline=False, input_filter="float",
            size_hint_x=None, width=dp(105),
            background_normal="", background_color=(0.12, 0.16, 0.23, 1),
            foreground_color=(0.29, 0.87, 0.50, 1), hint_text_color=(0.58, 0.64, 0.72, 1),
            padding=[dp(10), dp(10)]
        )
        btn_kaydet = Button(
            text="Uygula",
            size_hint_x=None, width=dp(85),
            background_normal="", background_color=(0.22, 0.65, 0.91, 1),
            color=(0.06, 0.09, 0.16, 1), bold=True
        )
        btn_kaydet.bind(on_release=self.ayarlar_guncelle_tiklandi)
        ayar_bar.add_widget(self.adres_input)
        ayar_bar.add_widget(self.oran_input)
        ayar_bar.add_widget(btn_kaydet)
        ana.add_widget(ayar_bar)

        self.durum_lbl = Label(
            text=f"{self.temiz_domain(self.domain_oku())} • Hazır.",
            size_hint_y=None, height=dp(24),
            font_size="12sp", bold=True,
            color=(0.75, 0.82, 0.92, 1),
            halign="left", valign="middle"
        )
        self.durum_lbl.bind(size=self.durum_lbl.setter("text_size"))
        ana.add_widget(self.durum_lbl)

        scroll = ScrollView()
        self.liste_alani = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
        self.liste_alani.bind(minimum_height=self.liste_alani.setter("height"))
        scroll.add_widget(self.liste_alani)
        ana.add_widget(scroll)

        Clock.schedule_once(lambda *_: self.taramayi_baslat(), 0.6)
        return ana

    def temiz_domain(self, domain_url):
        return domain_url.replace("https://www.", "").replace("http://www.", "").replace("https://", "").replace("http://", "").rstrip("/")

    def domain_no_cikar(self, domain_url):
        temiz = self.temiz_domain(domain_url)
        rakamlar = "".join(ch for ch in temiz.split(".")[0] if ch.isdigit())
        return rakamlar if rakamlar else "0694"

    def durum_guncelle(self, domain, mesaj):
        self.durum_lbl.text = f"{self.temiz_domain(domain)} • {mesaj}"

    def ayarlari_oku(self):
        if os.path.exists(self.ayar_yolu):
            try:
                with open(self.ayar_yolu, "r") as f:
                    veri = json.load(f)
                    if "domain" not in veri:
                        veri["domain"] = "https://www.hepsibahis0694.com"
                    if "min_oran" not in veri:
                        veri["min_oran"] = 1.50
                    return veri
            except Exception:
                pass
        return {"domain": "https://www.hepsibahis0694.com", "min_oran": 1.50}

    def domain_oku(self):
        return self.ayarlari_oku().get("domain", "https://www.hepsibahis0694.com")

    def ayarlari_kaydet(self, numara_veya_url=None, yeni_oran=None):
        mevcut = self.ayarlari_oku()
        if numara_veya_url:
            temiz = numara_veya_url.strip()
            if temiz.isdigit():
                yeni = f"https://www.hepsibahis{temiz}.com"
            elif not temiz.startswith("http"):
                yeni = "https://" + temiz
            else:
                yeni = temiz
            mevcut["domain"] = yeni.rstrip("/")
        if yeni_oran is not None and yeni_oran > 1.0:
            mevcut["min_oran"] = round(float(yeni_oran), 2)
            self.min_oran = mevcut["min_oran"]
        os.makedirs(os.path.dirname(self.ayar_yolu), exist_ok=True)
        with open(self.ayar_yolu, "w") as f:
            json.dump(mevcut, f)
        return mevcut

    def ayarlar_guncelle_tiklandi(self, *_):
        girilen_no = self.adres_input.text.strip()
        girilen_oran = self.oran_input.text.strip().replace(",", ".")
        yeni_oran_val = None
        if girilen_oran:
            try:
                val = float(girilen_oran)
                if val > 1.0:
                    yeni_oran_val = val
            except ValueError:
                pass

        if girilen_no or yeni_oran_val is not None:
            yeni_ayar = self.ayarlari_kaydet(numara_veya_url=girilen_no or None, yeni_oran=yeni_oran_val)
            guncel_domain = yeni_ayar["domain"]
            self.adres_input.text = ""
            self.adres_input.hint_text = f"No ({self.domain_no_cikar(guncel_domain)})"
            self.oran_input.text = ""
            self.oran_input.hint_text = f"Oran ({self.min_oran:.2f})"
            self.baslik_lbl.text = f"Beraberlikte İade (>={self.min_oran:.2f})"
            self.durum_guncelle(guncel_domain, "Alan adı güncellendi, taranıyor...")
            self.taramayi_baslat()

    def taramayi_baslat(self):
        if self.tarama_aktif:
            return
        self.tarama_aktif = True
        domain = self.domain_oku()
        self.durum_guncelle(domain, "Tüm ligler ve maçlar toplanıyor...")
        self.liste_alani.clear_widgets()
        try:
            from jnius import autoclass
            from android.runnable import run_on_ui_thread

            @run_on_ui_thread
            def _wv_baslat():
                try:
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    WebView = autoclass("android.webkit.WebView")
                    WebViewClient = autoclass("android.webkit.WebViewClient")
                    activity = PythonActivity.mActivity

                    if self.webview is None:
                        self.webview = WebView(activity)
                        settings = self.webview.getSettings()
                        settings.setJavaScriptEnabled(True)
                        settings.setDomStorageEnabled(True)
                        self.webview.setWebViewClient(WebViewClient())
                    else:
                        self.webview.evaluateJavascript(
                            "window.__dnb_bulten=null;window.__dnb_bulten_basladi=false;window.__dnb_ilerleme='';window.__dnb_paket=null;window.__dnb_paket_basladi=false;",
                            None
                        )

                    self.webview.loadUrl(f"{domain}/tr/sportsbook/football")
                    Clock.schedule_once(lambda *_: self._js_bulten_cek(domain, 1), 4.0)
                except Exception as e:
                    self.tarama_aktif = False
                    err = f"WebView Hatası: {e}"
                    Clock.schedule_once(lambda *_: self._sonuclari_goster([], domain, datetime.now(TR_TZ), hata=err))

            _wv_baslat()
        except Exception as e:
            self.tarama_aktif = False
            self._sonuclari_goster([], domain, datetime.now(TR_TZ), hata=f"Başlatma Hatası: {e}")

    def _js_bulten_cek(self, domain, deneme):
        try:
            from android.runnable import run_on_ui_thread

            js_kodu = """
            (function() {
                if (window.__dnb_bulten) return window.__dnb_bulten;
                if (!window.__dnb_bulten_basladi) {
                    window.__dnb_bulten_basladi = true;
                    window.__dnb_ilerleme = 'Lig listesi alınıyor...';
                    (async () => {
                        try {
                            const hdrs = {
                                'X-Betr-Brand': 'youwin',
                                'X-Betr-Language': 'tr',
                                'Accept': 'application/json'
                            };
                            const bekle = (ms) => new Promise(r => setTimeout(r, ms));
                            const apiGet = async (url) => {
                                try {
                                    const r = await fetch(url, {headers: hdrs});
                                    if (r.ok) return {ok: true, text: await r.text()};
                                    return {ok: false, status: r.status};
                                } catch (e) {
                                    return {ok: false, status: 0};
                                }
                            };

                            const toplaIdler = (metin, hedefTurnuva, hedefKategori) => {
                                const tEs = metin.match(/sr(?::|%3A)tournament(?::|%3A)(\\d+)/gi) || [];
                                tEs.forEach(m => hedefTurnuva.add('sr:tournament:' + m.match(/(\\d+)$/)[1]));
                                const kEs = metin.match(/sr(?::|%3A)category(?::|%3A)(\\d+)/gi) || [];
                                kEs.forEach(m => hedefKategori.add('sr:category:' + m.match(/(\\d+)$/)[1]));
                            };

                            const svelteYollar = [
                                '/tr/sportsbook/__data.json',
                                '/tr/sportsbook/football/__data.json',
                                '/tr/sportsbook/football/today/__data.json',
                                '/tr/sportsbook/football/tomorrow/__data.json'
                            ];
                            const apiKokYollar = [
                                '/api/client/v4/offer/sports/Football',
                                '/api/client/v4/offer/categories?sport=Football',
                                '/api/client/v4/offer/competitions?sport=Football&first=1000'
                            ];

                            const svelteSonuclar = await Promise.all(
                                svelteYollar.map(u => fetch(u).then(r => r.ok ? r.text() : '').catch(() => ''))
                            );

                            const apiKokSonuclar = [];
                            for (const u of apiKokYollar) {
                                for (let d = 0; d < 4; d++) {
                                    const res = await apiGet(u);
                                    if (res.ok) { apiKokSonuclar.push(res.text); break; }
                                    if (res.status === 404) break;
                                    await bekle(600);
                                }
                            }

                            const ozetMaclar = [];
                            const gorulen = new Set();

                            const hamObjelerdenMacAyikla = (obj) => {
                                const yigin = [obj];
                                const gezilen = new Set();
                                while (yigin.length) {
                                    const cur = yigin.pop();
                                    if (!cur || typeof cur !== 'object') continue;
                                    if (gezilen.has(cur)) continue;
                                    gezilen.add(cur);
                                    if (Array.isArray(cur)) {
                                        for (let i = 0; i < cur.length; i++) yigin.push(cur[i]);
                                    } else {
                                        if (cur.sport === 'Football' && Array.isArray(cur.competitors) && cur.competitors.length >= 2 && cur.startTime && cur.id) {
                                            const key = String(cur.id);
                                            if (!gorulen.has(key)) {
                                                gorulen.add(key);
                                                ozetMaclar.push({
                                                    id: key,
                                                    ev: cur.competitors[0].name || 'Ev',
                                                    dep: cur.competitors[1].name || 'Dep',
                                                    st: String(cur.startTime),
                                                    markets: cur.markets || []
                                                });
                                            }
                                        }
                                        const vals = Object.values(cur);
                                        for (let i = 0; i < vals.length; i++) yigin.push(vals[i]);
                                    }
                                }
                            };

                            const tumTurnuvalar = new Set();
                            const tamamlananTurnuvalar = new Set();
                            const tumKategoriler = new Set();
                            const tamamlananKategoriler = new Set();

                            const ilkBirlesik = svelteSonuclar.join(' ') + ' ' + apiKokSonuclar.join(' ') + ' ' + (document.documentElement ? document.documentElement.innerHTML : '');
                            toplaIdler(ilkBirlesik, tumTurnuvalar, tumKategoriler);
                            apiKokSonuclar.forEach(t => { try { hamObjelerdenMacAyikla(JSON.parse(t)); } catch(e){} });

                            for (let tur = 0; tur < 6; tur++) {
                                const bekleyenKat = Array.from(tumKategoriler).filter(k => !tamamlananKategoriler.has(k)).sort();
                                if (bekleyenKat.length === 0) break;
                                window.__dnb_ilerleme = 'Ülke kategorileri: ' + tamamlananKategoriler.size + '/' + tumKategoriler.size;
                                const grupBoyutu = tur === 0 ? 4 : 2;
                                for (let i = 0; i < bekleyenKat.length; i += grupBoyutu) {
                                    const grup = bekleyenKat.slice(i, i + grupBoyutu);
                                    const yanitlar = await Promise.all(grup.map(async (cid) => {
                                        const res = await apiGet('/api/client/v4/offer/categories/' + cid);
                                        return {cid, res};
                                    }));
                                    yanitlar.forEach(({cid, res}) => {
                                        if (res.ok) {
                                            tamamlananKategoriler.add(cid);
                                            toplaIdler(res.text, tumTurnuvalar, tumKategoriler);
                                            try { hamObjelerdenMacAyikla(JSON.parse(res.text)); } catch(e){}
                                        } else if (res.status === 404) {
                                            tamamlananKategoriler.add(cid);
                                        }
                                    });
                                    await bekle(200);
                                }
                                if (Array.from(tumKategoriler).some(k => !tamamlananKategoriler.has(k))) await bekle(1200);
                            }

                            for (let tur = 0; tur < 8; tur++) {
                                const bekleyenTur = Array.from(tumTurnuvalar).filter(t => !tamamlananTurnuvalar.has(t)).sort();
                                if (bekleyenTur.length === 0) break;
                                const grupBoyutu = tur === 0 ? 4 : (tur === 1 ? 2 : 1);
                                for (let i = 0; i < bekleyenTur.length; i += grupBoyutu) {
                                    const grup = bekleyenTur.slice(i, i + grupBoyutu);
                                    const yanitlar = await Promise.all(grup.map(async (tid) => {
                                        const res = await apiGet('/api/client/v4/offer/competitions/' + tid + '?first=500');
                                        return {tid, res};
                                    }));
                                    yanitlar.forEach(({tid, res}) => {
                                        if (res.ok) {
                                            tamamlananTurnuvalar.add(tid);
                                            toplaIdler(res.text, tumTurnuvalar, tumKategoriler);
                                            try { hamObjelerdenMacAyikla(JSON.parse(res.text)); } catch(e){}
                                        } else if (res.status === 404) {
                                            tamamlananTurnuvalar.add(tid);
                                        }
                                    });
                                    window.__dnb_ilerleme = 'Ligler taranıyor: ' + tamamlananTurnuvalar.size + '/' + tumTurnuvalar.size + ' (' + ozetMaclar.length + ' maç)';
                                    await bekle(200);
                                }
                                if (Array.from(tumTurnuvalar).some(t => !tamamlananTurnuvalar.has(t))) await bekle(1500);
                            }

                            window.__dnb_bulten = JSON.stringify({
                                ok: true,
                                svelte_list: svelteSonuclar.filter(Boolean),
                                ozet_maclar: ozetMaclar,
                                lig_sayisi: tamamlananTurnuvalar.size
                            });
                        } catch (err) {
                            window.__dnb_bulten = JSON.stringify({ok: false, err: String(err)});
                        }
                    })();
                }
                return "BEKLIYOR|" + (window.__dnb_ilerleme || "");
            })();
            """

            @run_on_ui_thread
            def _eval():
                if self.webview is not None:
                    self.webview.evaluateJavascript(js_kodu, None)
                    self.webview.evaluateJavascript(
                        "(function(){ return window.__dnb_bulten || ('BEKLIYOR|' + (window.__dnb_ilerleme || '')); })();",
                        self._bulten_cb(domain, deneme)
                    )

            _eval()
        except Exception as e:
            self.tarama_aktif = False
            self._sonuclari_goster([], domain, datetime.now(TR_TZ), hata=f"JS Hatası: {e}")

    def _bulten_cb(self, domain, deneme):
        from jnius import PythonJavaClass, java_method
        outer = self

        class ValueCallback(PythonJavaClass):
            __javainterfaces__ = ["android/webkit/ValueCallback"]
            __javacontext__ = "app"

            @java_method("(Ljava/lang/Object;)V")
            def onReceiveValue(self, value):
                val_str = str(value) if value is not None else ""
                if not val_str or val_str == "null" or "BEKLIYOR" in val_str:
                    if "BEKLIYOR|" in val_str:
                        try:
                            bilgi = json.loads(val_str).split("|", 1)[1]
                            if bilgi:
                                Clock.schedule_once(lambda *_: outer.durum_guncelle(domain, bilgi))
                        except Exception:
                            pass
                    if deneme < 120:
                        Clock.schedule_once(lambda *_: outer._js_bulten_cek(domain, deneme + 1), 1.2)
                    else:
                        outer.tarama_aktif = False
                        Clock.schedule_once(lambda *_: outer._sonuclari_goster([], domain, datetime.now(TR_TZ), hata="Zaman aşımı (Cloudflare/Ağ)"))
                    return

                threading.Thread(target=outer._mac_listesi_hazirla, args=(val_str, domain), daemon=True).start()

        self._son_cb = ValueCallback()
        return self._son_cb

    def _mac_listesi_hazirla(self, ham_js_str, domain):
        su_an = datetime.now(TR_TZ)
        try:
            cozulen_str = json.loads(ham_js_str)
            paket = json.loads(cozulen_str) if isinstance(cozulen_str, str) else cozulen_str

            if not paket.get("ok"):
                self.tarama_aktif = False
                Clock.schedule_once(lambda *_: self._sonuclari_goster([], domain, su_an, hata=f"Fetch Hatası: {paket.get('err')}"))
                return

            lig_sayisi = paket.get("lig_sayisi", 0)
            mac_adaylari = []
            gorulen_anahtar = set()

            for m in paket.get("ozet_maclar", []):
                mid = str(m.get("id") or "")
                ev = m.get("ev", "Ev")
                dep = m.get("dep", "Deplasman")
                st_str = str(m.get("st", ""))
                try:
                    dt_mac = datetime.fromisoformat(st_str.replace("Z", "+00:00")).astimezone(TR_TZ)
                    if dt_mac < su_an:
                        continue
                    ts = dt_mac.timestamp()
                    tarih_str = dt_mac.strftime("%d.%m.%Y")
                    saat_str = dt_mac.strftime("%H:%M")
                except Exception:
                    continue

                benzersiz = f"{ev.lower()}|{dep.lower()}|{int(ts)}"
                if benzersiz in gorulen_anahtar:
                    continue
                gorulen_anahtar.add(benzersiz)

                inline_secimler = self._dnb_kontrol(m.get("markets") or [], ev, dep)
                mac_adaylari.append({
                    "id": mid,
                    "ev": ev,
                    "dep": dep,
                    "tarih": tarih_str,
                    "saat": saat_str,
                    "ts": ts,
                    "inline_secimler": inline_secimler
                })

            veriler = []
            for metin in paket.get("svelte_list", []):
                if metin:
                    try:
                        ham = json.loads(metin)
                        for node in ham.get("nodes", []):
                            if node and node.get("type") == "data":
                                veriler.append(devalue_coz(node["data"]))
                    except Exception:
                        continue

            ham_maclar = self._iteratif_topla(veriler, lambda d: d.get("sport") == "Football" and "competitors" in d and "startTime" in d)
            for mac in ham_maclar:
                mid = str(mac.get("id") or "")
                comps = mac.get("competitors") or []
                if not mid or len(comps) < 2:
                    continue
                ev = comps[0].get("name", "Ev")
                dep = comps[1].get("name", "Deplasman")
                st_str = str(mac.get("startTime", ""))
                try:
                    dt_mac = datetime.fromisoformat(st_str.replace("Z", "+00:00")).astimezone(TR_TZ)
                    if dt_mac < su_an:
                        continue
                    ts = dt_mac.timestamp()
                    tarih_str = dt_mac.strftime("%d.%m.%Y")
                    saat_str = dt_mac.strftime("%H:%M")
                except Exception:
                    continue

                benzersiz = f"{ev.lower()}|{dep.lower()}|{int(ts)}"
                if benzersiz in gorulen_anahtar:
                    continue
                gorulen_anahtar.add(benzersiz)
                mac_adaylari.append({
                    "id": mid,
                    "ev": ev,
                    "dep": dep,
                    "tarih": tarih_str,
                    "saat": saat_str,
                    "ts": ts,
                    "inline_secimler": []
                })

            mac_adaylari.sort(key=lambda x: (x["ts"], x["ev"].lower(), x["dep"].lower()))

            if not mac_adaylari:
                self.tarama_aktif = False
                Clock.schedule_once(lambda *_: self._sonuclari_goster([], domain, su_an, toplam_mac=0, lig_sayisi=lig_sayisi))
                return

            Clock.schedule_once(lambda *_: self._paket_detay_tara(domain, mac_adaylari, 0, [], lig_sayisi, 1))
        except Exception as e:
            self.tarama_aktif = False
            err = f"Liste İşleme Hatası: {type(e).__name__}"
            Clock.schedule_once(lambda *_: self._sonuclari_goster([], domain, su_an, hata=err))

    def _paket_detay_tara(self, domain, tum_maclar, baslangic_idx, bulunanlar, lig_sayisi, deneme):
        if len(bulunanlar) >= 20 or baslangic_idx >= len(tum_maclar):
            self.tarama_aktif = False
            Clock.schedule_once(lambda *_: self._sonuclari_goster(bulunanlar[:20], domain, datetime.now(TR_TZ), toplam_mac=len(tum_maclar), lig_sayisi=lig_sayisi))
            return

        paket = tum_maclar[baslangic_idx:baslangic_idx + 20]
        sorgulanacak_idler = [m["id"] for m in paket if not m.get("inline_secimler")]

        if not sorgulanacak_idler:
            for m in paket:
                if m.get("inline_secimler"):
                    bulunanlar.append({
                        "mac": f"{m['ev']} - {m['dep']}",
                        "tarih": m["tarih"],
                        "saat": m["saat"],
                        "ts": m["ts"],
                        "secimler": m["inline_secimler"]
                    })
                    if len(bulunanlar) >= 20:
                        break
            Clock.schedule_once(lambda *_: self._paket_detay_tara(domain, tum_maclar, baslangic_idx + 20, bulunanlar, lig_sayisi, 1))
            return

        try:
            from android.runnable import run_on_ui_thread
            ids_json = json.dumps(sorgulanacak_idler)
            bitis = min(baslangic_idx + 20, len(tum_maclar))
            self.durum_guncelle(domain, f"{lig_sayisi} lig / {len(tum_maclar)} maç ({baslangic_idx + 1}-{bitis} kontrol ediliyor...)")

            js_paket = f"""
            (function() {{
                if (window.__dnb_paket) return window.__dnb_paket;
                if (!window.__dnb_paket_basladi) {{
                    window.__dnb_paket_basladi = true;
                    const ids = {ids_json};
                    const hdrs = {{
                        'X-Betr-Brand': 'youwin',
                        'X-Betr-Language': 'tr',
                        'Accept': 'application/json'
                    }};
                    (async () => {{
                        const out = {{}};
                        for (let i = 0; i < ids.length; i += 4) {{
                            const grup = ids.slice(i, i + 4);
                            await Promise.all(grup.map(async (id) => {{
                                for (let d = 0; d < 3; d++) {{
                                    try {{
                                        let r = await fetch('/api/client/v4/offer/events/' + id, {{headers: hdrs}});
                                        if (!r.ok && r.status !== 429) r = await fetch('/tr/sportsbook/fixture/' + id + '/__data.json');
                                        if (r.ok) {{ out[id] = await r.text(); break; }}
                                    }} catch (e) {{}}
                                    await new Promise(r => setTimeout(r, 400));
                                }}
                            }}));
                            await new Promise(r => setTimeout(r, 150));
                        }}
                        window.__dnb_paket = JSON.stringify(out);
                    }})();
                }}
                return "BEKLIYOR";
            }})();
            """

            @run_on_ui_thread
            def _eval():
                if self.webview is not None:
                    self.webview.evaluateJavascript(js_paket, None)
                    self.webview.evaluateJavascript(
                        "(function(){ return window.__dnb_paket || 'BEKLIYOR'; })();",
                        self._paket_cb(domain, tum_maclar, baslangic_idx, paket, bulunanlar, lig_sayisi, deneme)
                    )

            _eval()
        except Exception as e:
            self.tarama_aktif = False
            self._sonuclari_goster([], domain, datetime.now(TR_TZ), hata=f"Paket JS Hatası: {e}")

    def _paket_cb(self, domain, tum_maclar, baslangic_idx, paket, bulunanlar, lig_sayisi, deneme):
        from jnius import PythonJavaClass, java_method
        outer = self

        class ValueCallback(PythonJavaClass):
            __javainterfaces__ = ["android/webkit/ValueCallback"]
            __javacontext__ = "app"

            @java_method("(Ljava/lang/Object;)V")
            def onReceiveValue(self, value):
                val_str = str(value) if value is not None else ""
                if not val_str or val_str == "null" or "BEKLIYOR" in val_str:
                    if deneme < 40:
                        Clock.schedule_once(lambda *_: outer._paket_detay_tara(domain, tum_maclar, baslangic_idx, bulunanlar, lig_sayisi, deneme + 1), 0.8)
                    else:
                        from android.runnable import run_on_ui_thread
                        @run_on_ui_thread
                        def _sifirla():
                            if outer.webview is not None:
                                outer.webview.evaluateJavascript("window.__dnb_paket=null;window.__dnb_paket_basladi=false;", None)
                        _sifirla()
                        Clock.schedule_once(lambda *_: outer._paket_detay_tara(domain, tum_maclar, baslangic_idx + 20, bulunanlar, lig_sayisi, 1))
                    return

                from android.runnable import run_on_ui_thread
                @run_on_ui_thread
                def _temizle():
                    if outer.webview is not None:
                        outer.webview.evaluateJavascript("window.__dnb_paket=null;window.__dnb_paket_basladi=false;", None)
                _temizle()

                threading.Thread(
                    target=outer._paket_coz_arka_plan,
                    args=(val_str, domain, tum_maclar, baslangic_idx, paket, bulunanlar, lig_sayisi),
                    daemon=True
                ).start()

        self._son_paket_cb = ValueCallback()
        return self._son_paket_cb

    def _paket_coz_arka_plan(self, ham_js_str, domain, tum_maclar, baslangic_idx, paket, bulunanlar, lig_sayisi):
        try:
            cozulen_str = json.loads(ham_js_str)
            detay_haritasi = json.loads(cozulen_str) if isinstance(cozulen_str, str) else cozulen_str

            for m in paket:
                secimler = m.get("inline_secimler") or []
                if not secimler:
                    ham_metin = detay_haritasi.get(m["id"])
                    if ham_metin:
                        ham = json.loads(ham_metin)
                        if isinstance(ham, dict) and "nodes" in ham:
                            veriler = [devalue_coz(n["data"]) for n in ham.get("nodes", []) if n and n.get("type") == "data"]
                        else:
                            veriler = [ham]
                        marketler = self._iteratif_topla(veriler, lambda d: "outcomes" in d and ("market" in d or "type" in d or "name" in d))
                        secimler = self._dnb_kontrol(marketler, m["ev"], m["dep"])

                if secimler:
                    bulunanlar.append({
                        "mac": f"{m['ev']} - {m['dep']}",
                        "tarih": m["tarih"],
                        "saat": m["saat"],
                        "ts": m["ts"],
                        "secimler": secimler
                    })
                if len(bulunanlar) >= 20:
                    break

            Clock.schedule_once(lambda *_: self._paket_detay_tara(domain, tum_maclar, baslangic_idx + 20, bulunanlar, lig_sayisi, 1))
        except Exception:
            Clock.schedule_once(lambda *_: self._paket_detay_tara(domain, tum_maclar, baslangic_idx + 20, bulunanlar, lig_sayisi, 1))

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
        tum_taraflar = {}
        for m in market_listesi or []:
            if not isinstance(m, dict):
                continue
            m_tip = str(m.get("type", "")).lower()
            m_adi = str(m.get("market", "") or m.get("name", "")).lower()
            sec = str(m.get("section", "")).lower()
            if "half" in m_tip or "half" in m_adi or "yarı" in m_adi or (sec and sec != "match"):
                continue
            birlesik = m_tip + " " + m_adi
            if any(k in birlesik for k in ["drawnobet", "draw_no_bet", "draw no bet", "beraberlikte"]):
                for out in m.get("outcomes") or []:
                    st = str(out.get("status") or "").lower()
                    if st and st != "active":
                        continue
                    try:
                        oran = float(out.get("odds") or 0)
                    except (ValueError, TypeError):
                        oran = 0
                    if oran <= 1.0:
                        continue
                    val = str(out.get("value") or out.get("name") or "")
                    if val in ["1", "HOME", "home"] or ev.lower() in val.lower():
                        anahtar = ("Ev Sahibi", ev)
                    elif val in ["2", "AWAY", "away"] or dep.lower() in val.lower():
                        anahtar = ("Deplasman", dep)
                    else:
                        anahtar = ("Seçim", val)
                    tum_taraflar[anahtar] = oran

        if len(tum_taraflar) < 2 or not all(oran >= self.min_oran for oran in tum_taraflar.values()):
            return []

        sirali = sorted(tum_taraflar.items(), key=lambda x: 0 if x[0][0] == "Ev Sahibi" else 1)
        return [(k[0], k[1], v) for k, v in sirali]

    def _sonuclari_goster(self, bulunanlar, domain, su_an, hata=None, toplam_mac=0, lig_sayisi=0):
        self.liste_alani.clear_widgets()
        saat = su_an.strftime("%H:%M")

        if hata:
            self.durum_guncelle(domain, hata)
            self.liste_alani.add_widget(Label(text=f"{hata}\nAdresi kontrol edip Yenile'ye basın.", color=(0.97, 0.44, 0.44, 1), halign="center", size_hint_y=None, height=dp(80)))
            return

        self.durum_guncelle(domain, f"{lig_sayisi} lig / {toplam_mac} maçtan {len(bulunanlar)} sonuç • {saat}")

        if not bulunanlar:
            self.liste_alani.add_widget(Label(text=f"İki tarafı da >= {self.min_oran:.2f} olan yaklaşan maç bulunamadı.", color=(0.58, 0.64, 0.72, 1), halign="center", size_hint_y=None, height=dp(80)))
            return

        for i, b in enumerate(bulunanlar, 1):
            kart = KartKutusu()

            ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24))
            lbl_no = Label(
                text=f"YAKLAŞAN MAÇ #{i}",
                font_size="12sp", bold=True,
                color=(0.58, 0.64, 0.72, 1),
                halign="left", valign="middle"
            )
            lbl_no.bind(size=lbl_no.setter("text_size"))

            lbl_saat = Label(
                text=f"{b['tarih']}  |  Saat {b['saat']}",
                font_size="13sp", bold=True,
                color=(0.22, 0.74, 0.97, 1),
                halign="right", valign="middle"
            )
            lbl_saat.bind(size=lbl_saat.setter("text_size"))
            ust.add_widget(lbl_no)
            ust.add_widget(lbl_saat)

            lbl_mac = Label(
                text=b["mac"],
                bold=True, font_size="16sp",
                color=(1, 1, 1, 1),
                halign="left", valign="middle",
                size_hint_y=None, height=dp(30),
                shorten=True, shorten_from="right"
            )
            lbl_mac.bind(size=lbl_mac.setter("text_size"))

            kart.add_widget(ust)
            kart.add_widget(lbl_mac)
            for taraf, takim, oran in b["secimler"]:
                kart.add_widget(OranSatiri(taraf, takim, oran))
            self.liste_alani.add_widget(kart)

if __name__ == "__main__":
    BeraberlikteIadeApp().run()
