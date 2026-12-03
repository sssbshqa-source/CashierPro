import threading, time, os
from app import app, init_db

def start_server():
    init_db()
    app.run(host='127.0.0.1', port=5000, ssl_context='adhoc', use_reloader=False)

if __name__ == '__main__':
    threading.Thread(target=start_server, daemon=True).start()
    time.sleep(2.5)
    from kivy.app import App
    from kivy.uix.widget import Widget
    from android.runnable import run_on_ui_thread
    from jnius import autoclass, PythonJavaClass, java_method
    WebView = autoclass('android.webkit.WebView')
    activity = autoclass('org.kivy.android.PythonActivity').mActivity

    class CustomWebViewClient(PythonJavaClass):
        __javainterfaces__ = ['android/webkit/WebViewClient']
        __javacontext__ = 'app'
        @java_method('(Landroid/webkit/WebView;Landroid/webkit/SslErrorHandler;Landroid/net/http/SslError;)V')
        def onReceivedSslError(self, view, handler, error):
            handler.proceed()

    class CashierProApp(App):
        def build(self):
            self.create_webview()
            return Widget()
        @run_on_ui_thread
        def create_webview(self):
            webview = WebView(activity)
            s = webview.getSettings()
            s.setJavaScriptEnabled(True)
            s.setDomStorageEnabled(True)
            s.setAllowFileAccess(True)
            webview.setWebViewClient(autoclass('android.webkit.WebViewClient')())
            activity.setContentView(webview)
            webview.loadUrl('https://127.0.0.1:5000')
    CashierProApp().run()
