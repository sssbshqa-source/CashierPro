import os, json, urllib.parse
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.clock import Clock

APP_DIR = os.path.dirname(os.path.abspath(__file__))

class CashierProApp(App):
    def build(self):
        return Widget()

    def on_start(self):
        from android.runnable import run_on_ui_thread
        from jnius import autoclass, PythonJavaClass, java_method
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        files_dir = activity.getFilesDir().getAbsolutePath()

        import app as cashier_module
        cashier_module.app.template_folder = os.path.join(APP_DIR, 'templates')
        if os.path.exists(os.path.join(APP_DIR, 'static')):
            cashier_module.app.static_folder = os.path.join(APP_DIR, 'static')
        os.chdir(files_dir)
        cashier_module.init_db()
        client = cashier_module.app.test_client()

        @run_on_ui_thread
        def launch_ui():
            WebView = autoclass('android.webkit.WebView')
            WebViewClient = autoclass('android.webkit.WebViewClient')
            Color = autoclass('android.graphics.Color')
            webview = WebView(activity)
            webview.setBackgroundColor(Color.parseColor("#0f172a"))
            s = webview.getSettings()
            s.setJavaScriptEnabled(True)
            s.setDomStorageEnabled(True)
            s.setAllowFileAccess(True)
            webview.setWebViewClient(WebViewClient())

            def render_html(raw_html):
                bridge = """
                <script>
                (function(){
                    document.addEventListener('submit', function(e){
                        e.preventDefault();
                        const f = e.target;
                        const fd = new FormData(f);
                        const obj = {};
                        for (const [k, v] of fd.entries()) obj[k] = v;
                        const act = f.getAttribute('action') || '/';
                        const newHtml = window.prompt('PYPOST:' + act, JSON.stringify(obj));
                        if(newHtml){ document.open(); document.write(newHtml); document.close(); }
                    }, true);
                    document.addEventListener('click', function(e){
                        const a = e.target.closest('a');
                        if(!a) return;
                        const h = a.getAttribute('href') || '';
                        if(h && !h.startsWith('#') && !h.startsWith('http') && !h.startsWith('javascript')){
                            e.preventDefault();
                            const newHtml = window.prompt('PYGET:' + h, '');
                            if(newHtml){ document.open(); document.write(newHtml); document.close(); }
                        }
                    }, true);
                })();
                </script>
                """
                full = raw_html.replace('</body>', bridge + '</body>') if '</body>' in raw_html else raw_html + bridge
                webview.loadDataWithBaseURL("https://cashierpro.app", full, "text/html", "UTF-8", None)

            class BridgeChromeClient(PythonJavaClass):
                __javainterfaces__ = ['android/webkit/WebChromeClient']
                __javacontext__ = 'app'

                @java_method('(Landroid/webkit/WebView;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroid/webkit/JsPromptResult;)Z')
                def onJsPrompt(self, view, url, message, defaultValue, result):
                    if message.startswith('PYPOST:'):
                        path = message[7:]
                        data = json.loads(defaultValue) if defaultValue else {}
                        res = client.post(path, data=data, follow_redirects=True)
                        result.confirm(res.get_data(as_text=True))
                        return True
                    if message.startswith('PYGET:'):
                        path = message[6:]
                        res = client.get(path, follow_redirects=True)
                        result.confirm(res.get_data(as_text=True))
                        return True
                    return False

            webview.setWebChromeClient(BridgeChromeClient())
            activity.setContentView(webview)
            res = client.get('/')
            render_html(res.get_data(as_text=True))

        Clock.schedule_once(lambda dt: launch_ui(), 0.1)

if __name__ == '__main__':
    CashierProApp().run()
