import os, threading, traceback
from flask import Flask

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.environ.get('ANDROID_PRIVATE', APP_DIR)

try:
    import app as cashier_module
    cashier_module.app.template_folder = os.path.join(APP_DIR, 'templates')
    if os.path.exists(os.path.join(APP_DIR, 'static')):
        cashier_module.app.static_folder = os.path.join(APP_DIR, 'static')
    os.chdir(DB_DIR)
    cashier_module.init_db()
    app = cashier_module.app
except Exception:
    err = traceback.format_exc()
    app = Flask(__name__)
    @app.route('/')
    def show_err():
        return f"<pre style='direction:ltr;padding:20px;font-size:14px;'>{err}</pre>"

def run_server():
    port = int(os.environ.get('PORT', os.environ.get('P4A_WEBVIEW_PORT', 5000)))
    app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False, threaded=True)

if __name__ == '__main__':
    run_server()
else:
    threading.Thread(target=run_server, daemon=True).start()
