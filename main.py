import os
import json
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

class BeraberlikteIadeApp(App):
    def build(self):
        self.title = "Gercek API Yakalayici"
        self.ayar_yolu = os.path.join(self.user_data_dir, "ayar_v3.json")
        self.webview = None

        ana = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        baslik = Label(text="Gerçek Bülten API Yakalayıcı", bold=True, font_size="16sp", color=(0.22, 0.74, 0.97, 1), halign="left", valign="middle")
        baslik.bind(size=baslik.setter("text_size"))
        btn = Button(text="Yakala", size_hint_x=None, width=dp(90), background_normal="", background_color=(0.15, 0.39, 0.92, 1), bold=True)
        btn.bind(on_release=lambda *_: self.test_baslat())
        ust.add_widget(baslik)
        ust.add_widget(btn)
        ana.add_widget(ust)

        scroll = ScrollView()
        self.cikti = TextInput(text="A-Ligi sayfası yükleniyor...", readonly=True, multiline=True, background_normal="", background_color=(0.10, 0.14, 0.22, 1), foreground_color=(1, 1, 1, 1), font_size="12sp", size_hint_y=None, height=dp(850))
        scroll.add_widget(self.cikti)
        ana.add_widget(scroll)

        Clock.schedule_once(lambda *_: self.test_baslat(), 0.5)
        return ana

    def domain_oku(self):
        if os.path.exists(self.ayar_yolu):
            try:
                with open(self.ayar_yolu, "r") as f:
                    return json.load(f).get("domain", "https://www.hepsibahis0694.com")
            except Exception:
                pass
        return "https://www.hepsibahis0694.com"

    def test_baslat(self):
        domain = self.domain_oku()
        self.cikti.text = "A-Ligi sayfası açılıyor, ağ istekleri dinleniyor..."
        from jnius import autoclass
        from android.runnable import run_on_ui_thread

        @run_on_ui_thread
        def _wv():
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            WebView = autoclass("android.webkit.WebView")
            WebViewClient = autoclass("android.webkit.WebViewClient")
            if self.webview is None:
                self.webview = WebView(PythonActivity.mActivity)
                s = self.webview.getSettings()
                s.setJavaScriptEnabled(True)
                s.setDomStorageEnabled(True)
                self.webview.setWebViewClient(WebViewClient())
            # Dogrudan A-Ligi turnuva URL'sini ac
            self.webview.loadUrl(f"{domain}/tr/sportsbook/football?tournament=sr%3Atournament%3A136")
            Clock.schedule_once(lambda *_: self._js_yakala(), 6.0)
        _wv()

    def _js_yakala(self):
        from android.runnable import run_on_ui_thread
        js = """
        (function() {
            const icerik = document.body ? document.body.innerText : '';
            const perthVar = icerik.includes('Perth');
            const kaynaklar = performance.getEntriesByType('resource')
                .filter(e => ['fetch', 'xmlhttprequest'].includes(e.initiatorType))
                .map(e => e.initiatorType + ' -> ' + e.name);
            return JSON.stringify({
                url: location.href,
                perthEkranda: perthVar,
                ekranOzeti: icerik.slice(0, 350).replace(/\\n+/g, ' | '),
                istekler: kaynaklar
            });
        })();
        """
        @run_on_ui_thread
        def _eval():
            self.webview.evaluateJavascript(js, self._cb())
        _eval()

    def _cb(self):
        from jnius import PythonJavaClass, java_method
        outer = self
        class CB(PythonJavaClass):
            __javainterfaces__ = ["android/webkit/ValueCallback"]
            __javacontext__ = "app"
            @java_method("(Ljava/lang/Object;)V")
            def onReceiveValue(self, val):
                s = str(val) if val else "{}"
                def _goster():
                    try:
                        obj = json.loads(json.loads(s))
                        satirlar = [
                            f"Perth Ekranda: {obj.get('perthEkranda')}",
                            f"URL: {obj.get('url')}",
                            "",
                            "--- FETCH / XHR API ISTEKLERI ---"
                        ]
                        for i in obj.get("istekler", []):
                            satirlar.append(i)
                        satirlar.append("")
                        satirlar.append("--- EKRAN OZETI ---")
                        satirlar.append(obj.get("ekranOzeti", ""))
                        outer.cikti.text = "\n".join(satirlar)
                    except Exception as e:
                        outer.cikti.text = f"Hata: {e}"
                Clock.schedule_once(lambda *_: _goster())
        self._son = CB()
        return self._son

if __name__ == "__main__":
    BeraberlikteIadeApp().run()
