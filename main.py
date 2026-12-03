import os, threading, socket
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.clock import Clock

APP_DIR = os.path.dirname(os.path.abspath(__file__))

class CashierProApp(App):
    def build(self):
        return Widget()

    def on_start(self):
        from android.runnable import run_on_ui_thread
        from jnius import autoclass
        from werkzeug.serving import make_server
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        files_dir = activity.getFilesDir().getAbsolutePath()

        import app as cashier_module
        cashier_module.app.template_folder = os.path.join(APP_DIR, 'templates')
        if os.path.exists(os.path.join(APP_DIR, 'static')):
            cashier_module.app.static_folder = os.path.join(APP_DIR, 'static')
        os.chdir(files_dir)
        cashier_module.init_db()
        client = cashier_module.app.test_client()

        sock = socket.socket()
        sock.bind(('127.0.0.1', 0))
        free_port = sock.getsockname()[1]
        sock.close()

        def serve():
            srv = make_server('127.0.0.1', free_port, cashier_module.app, threaded=True)
            srv.serve_forever()

        threading.Thread(target=serve, daemon=True).start()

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
            activity.setContentView(webview)

            res = client.get('/')
            initial_html = res.get_data(as_text=True)
            base_tag = f'<base href="http://127.0.0.1:{free_port}/">'
            initial_html = initial_html.replace('<head>', '<head>' + base_tag) if '<head>' in initial_html else base_tag + initial_html
            webview.loadDataWithBaseURL(f"http://127.0.0.1:{free_port}/", initial_html, "text/html", "UTF-8", None)

        Clock.schedule_once(lambda dt: launch_ui(), 0.1)

if __name__ == '__main__':
    CashierProApp().run()
