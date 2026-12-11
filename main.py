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
        self.title = "v4 API Yapisi Dogrulama"
        self.ayar_yolu = os.path.join(self.user_data_dir, "ayar_v3.json")
        self.webview = None

        ana = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        ust = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        baslik = Label(text="v4 Offer JSON Yapısı", bold=True, font_size="16sp", color=(0.22, 0.74, 0.97, 1), halign="left", valign="middle")
        baslik.bind(size=baslik.setter("text_size"))
        btn = Button(text="Oku", size_hint_x=None, width=dp(90), background_normal="", background_color=(0.15, 0.39, 0.92, 1), bold=True)
        btn.bind(on_release=lambda *_: self.test_baslat())
        ust.add_widget(baslik)
        ust.add_widget(btn)
        ana.add_widget(ust)

        scroll = ScrollView()
        self.cikti = TextInput(text="API yanıtı inceleniyor...", readonly=True, multiline=True, background_normal="", background_color=(0.10, 0.14, 0.22, 1), foreground_color=(1, 1, 1, 1), font_size="12sp", size_hint_y=None, height=dp(900))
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
        self.cikti.text = "A-Ligi v4 API ham yanıtı çekiliyor..."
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
            self.webview.loadUrl(f"{domain}/tr/sportsbook/football?tournament=sr%3Atournament%3A136")
            Clock.schedule_once(lambda *_: self._js_oku(), 5.0)
        _wv()

    def _js_oku(self):
        from android.runnable import run_on_ui_thread
        js = """
        (function() {
            if (window.__v4_done) return window.__v4_done;
            if (!window.__v4_run) {
                window.__v4_run = true;
                (async () => {
                    try {
                        const r = await fetch('/api/client/v4/offer/competitions/sr:tournament:136?first=100');
                        const txt = await r.text();
                        const idx = txt.indexOf('Perth');
                        const kesit = idx > -1 ? txt.slice(Math.max(0, idx - 350), idx + 450) : txt.slice(0, 700);
                        window.__v4_done = JSON.stringify({status: r.status, len: txt.length, kesit: kesit});
                    } catch (e) {
                        window.__v4_done = JSON.stringify({err: String(e)});
                    }
                })();
            }
            return "BEKLIYOR";
        })();
        """
        @run_on_ui_thread
        def _eval():
            self.webview.evaluateJavascript(js, None)
            self.webview.evaluateJavascript("(function(){return window.__v4_done||'BEKLIYOR';})();", self._cb())
        _eval()

    def _cb(self):
        from jnius import PythonJavaClass, java_method
        outer = self
        class CB(PythonJavaClass):
            __javainterfaces__ = ["android/webkit/ValueCallback"]
            __javacontext__ = "app"
            @java_method("(Ljava/lang/Object;)V")
            def onReceiveValue(self, val):
                s = str(val) if val else ""
                if "BEKLIYOR" in s or not s or s == "null":
                    Clock.schedule_once(lambda *_: outer._js_oku(), 1.0)
                    return
                def _goster():
                    obj = json.loads(json.loads(s))
                    outer.cikti.text = f"Status: {obj.get('status')} | Uzunluk: {obj.get('len')}\n\n{obj.get('kesit', obj.get('err', ''))}"
                Clock.schedule_once(lambda *_: _goster())
        self._son = CB()
        return self._son

if __name__ == "__main__":
    BeraberlikteIadeApp().run()
