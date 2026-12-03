import os, urllib.parse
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

            def load_rendered(html_text):
                bridge = """
                <script>
                (function(){
                    document.addEventListener('submit', function(e){
                        e.preventDefault();
                        const f = e.target;
                        const fd = new FormData(f);
                        const p = new URLSearchParams();
                        for (const [k, v] of fd.entries()) p.append(k, v);
                        const act = f.getAttribute('action') || '/';
                        window.location.href = 'https://pypost.local' + (act.startsWith('/') ? act : '/' + act) + '?' + p.toString();
                    }, true);
                    document.addEventListener('click', function(e){
                        const a = e.target.closest('a');
                        if(!a) return;
                        const h = a.getAttribute('href') || '';
                        if(h && !h.startsWith('#') && !h.startsWith('http') && !h.startsWith('javascript')){
                            e.preventDefault();
                            window.location.href = 'https://pyget.local' + (h.startsWith('/') ? h : '/' + h);
                        }
                    }, true);
                })();
                </script>
                """
                full = html_text.replace('</body>', bridge + '</body>') if '</body>' in html_text else html_text + bridge
                webview.loadDataWithBaseURL("https://cashierpro.app", full, "text/html", "UTF-8", None)

            class InterceptClient(PythonJavaClass):
                __javainterfaces__ = ['android/webkit/WebViewClient']
                __javacontext__ = 'app'

                @java_method('(Landroid/webkit/WebView;Landroid/webkit/WebResourceRequest;)Z')
                def shouldOverrideUrlLoading(self, view, request):
                    url = request.getUrl().toString()
                    if url.startswith('https://pypost.local'):
                        parsed = urllib.parse.urlparse(url)
                        data = dict(urllib.parse.parse_qsl(parsed.query))
                        res = client.post(parsed.path, data=data, follow_redirects=True)
                        load_rendered(res.get_data(as_text=True))
                        return True
                    if url.startswith('https://pyget.local'):
                        parsed = urllib.parse.urlparse(url)
                        res = client.get(parsed.path + ('?' + parsed.query if parsed.query else ''), follow_redirects=True)
                        load_rendered(res.get_data(as_text=True))
                        return True
                    return False

            webview.setWebViewClient(InterceptClient())
            activity.setContentView(webview)
            res = client.get('/')
            load_rendered(res.get_data(as_text=True))

        Clock.schedule_once(lambda dt: launch_ui(), 0.1)

if __name__ == '__main__':
    CashierProApp().run()
