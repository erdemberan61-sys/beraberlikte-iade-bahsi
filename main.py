import os
import json
import threading
from datetime import datetime, timezone, timedelta

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

Window.clearcolor = (0.06, 0.09, 0.16, 1)
TR_TZ = timezone(timedelta(hours=3))

class BeraberlikteIadeApp(App):
    def build(self):
        self.title = "Bulten API Teshis"
        self.ayar_yolu = os.path.join(self.user_data_dir, "ayar_v3.json")
        self.webview = None
        self.tarama_aktif = False

        ana = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        baslik = Label(text="Bülten API Doğrulama", bold=True, font_size="18sp", color=(0.22, 0.74, 0.97, 1), halign="left", valign="middle")
        baslik.bind(size=baslik.setter("text_size"))

        btn_yenile = Button(text="Tara", size_hint_x=None, width=dp(90), background_normal="", background_color=(0.15, 0.39, 0.92, 1), bold=True)
        btn_yenile.bind(on_release=lambda *_: self.taramayi_baslat())
        ust.add_widget(baslik)
        ust.add_widget(btn_yenile)
        ana.add_widget(ust)

        self.durum_lbl = Label(text="Hazır.", size_hint_y=None, height=dp(28), font_size="12sp", color=(0.58, 0.64, 0.72, 1), halign="left", valign="middle")
        self.durum_lbl.bind(size=self.durum_lbl.setter("text_size"))
        ana.add_widget(self.durum_lbl)

        scroll = ScrollView()
        self.sonuc_input = TextInput(
            text="Ağ trafiği ve API uç noktaları taranıyor...",
            readonly=True,
            multiline=True,
            background_normal="",
            background_color=(0.10, 0.14, 0.22, 1),
            foreground_color=(0.92, 0.96, 1.0, 1),
            font_size="12sp",
            size_hint_y=None,
            height=dp(900)
        )
        scroll.add_widget(self.sonuc_input)
        ana.add_widget(scroll)

        Clock.schedule_once(lambda *_: self.taramayi_baslat(), 0.6)
        return ana

    def domain_oku(self):
        if os.path.exists(self.ayar_yolu):
            try:
                with open(self.ayar_yolu, "r") as f:
                    return json.load(f).get("domain", "https://www.hepsibahis0694.com")
            except Exception:
                pass
        return "https://www.hepsibahis0694.com"

    def taramayi_baslat(self):
        if self.tarama_aktif:
            return
        self.tarama_aktif = True
        domain = self.domain_oku()
        self.durum_lbl.text = f"{domain} arka plan istekleri inceleniyor..."
        self.sonuc_input.text = "Sayfa yükleniyor, 6 saniye bekleniyor..."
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

                    self.webview.loadUrl(f"{domain}/tr/sportsbook/football")
                    Clock.schedule_once(lambda *_: self._ag_analizi_cek(domain), 6.5)
                except Exception as e:
                    self.tarama_aktif = False
                    self.sonuc_input.text = f"WebView Hatası: {e}"

            _wv_baslat()
        except Exception as e:
            self.tarama_aktif = False
            self.sonuc_input.text = f"Başlatma Hatası: {e}"

    def _ag_analizi_cek(self, domain):
        try:
            from android.runnable import run_on_ui_thread
            js = """
            (function() {
                const kaynaklar = performance.getEntriesByType('resource')
                    .map(e => ({name: e.name, type: e.initiatorType}))
                    .filter(e => !e.name.match(/\\.(png|jpg|jpeg|svg|gif|webp|woff2?|ttf|css|ico)(\\?|$)/i));
                const icerik = document.body ? document.body.innerText : '';
                const adelaideVar = icerik.toLowerCase().includes('adelaide');
                const sayfaLinkleri = Array.from(document.querySelectorAll('a'))
                    .map(a => a.getAttribute('href') || '')
                    .filter(h => h.includes('football') || h.includes('australia') || h.includes('sportsbook'));
                return JSON.stringify({
                    adelaideEkranda: adelaideVar,
                    apiIstekleri: kaynaklar.map(k => k.type + ' -> ' + k.name),
                    linkler: [...new Set(sayfaLinkleri)].slice(0, 40)
                });
            })();
            """
            @run_on_ui_thread
            def _eval():
                if self.webview is not None:
                    self.webview.evaluateJavascript(js, self._cb())
            _eval()
        except Exception as e:
            self.tarama_aktif = False
            self.sonuc_input.text = f"Eval Hatası: {e}"

    def _cb(self):
        from jnius import PythonJavaClass, java_method
        outer = self

        class ValueCallback(PythonJavaClass):
            __javainterfaces__ = ["android/webkit/ValueCallback"]
            __javacontext__ = "app"

            @java_method("(Ljava/lang/Object;)V")
            def onReceiveValue(self, value):
                outer.tarama_aktif = False
                raw = str(value) if value else "{}"
                def _goster():
                    try:
                        coz = json.loads(raw)
                        obj = json.loads(coz) if isinstance(coz, str) else coz
                        satirlar = [
                            f"Adelaide Ekranda Gorundu mu: {obj.get('adelaideEkranda')}",
                            "",
                            "--- ARKA PLAN AG / API ISTEKLERI ---"
                        ]
                        for x in obj.get("apiIstekleri", []):
                            satirlar.append(x)
                        satirlar.append("")
                        satirlar.append("--- SAYFADAKI LINKLER ---")
                        for l in obj.get("linkler", []):
                            satirlar.append(l)
                        outer.durum_lbl.text = f"Tamamlandı • {len(obj.get('apiIstekleri', []))} istek yakalandı"
                        outer.sonuc_input.text = "\n".join(satirlar)
                    except Exception as e:
                        outer.sonuc_input.text = f"Parse Hatası: {e}\nHam: {raw[:500]}"
                Clock.schedule_once(lambda *_: _goster())

        self._son_cb = ValueCallback()
        return self._son_cb

if __name__ == "__main__":
    BeraberlikteIadeApp().run()
