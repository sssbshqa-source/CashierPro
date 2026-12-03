import os, json, sqlite3
from datetime import datetime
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
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        files_dir = activity.getFilesDir().getAbsolutePath()
        os.chdir(files_dir)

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
            s.setDatabaseEnabled(True)
            s.setAllowFileAccess(True)
            webview.setWebViewClient(WebViewClient())
            activity.setContentView(webview)

            html_path = os.path.join(APP_DIR, 'templates', 'index.html')
            if os.path.exists(html_path):
                html = open(html_path, encoding='utf-8').read()
            else:
                html = "<h1 style='color:white;text-align:center;margin-top:40vh;'>Cashier Pro Ready</h1>"

            offline_bridge = """
            <script>
            (function(){
                const DB_KEY = 'cashier_pro_offline_db_v1';
                function getDB(){
                    return JSON.parse(localStorage.getItem(DB_KEY) || '{"products":[],"sales":[],"debts":[],"returns":[],"expenses":[],"settings":{"exchange_rate":15000,"store_name":"كاشير برو"}}');
                }
                function saveDB(db){ localStorage.setItem(DB_KEY, JSON.stringify(db)); }
                const origFetch = window.fetch;
                window.fetch = async function(url, opts={}){
                    const u = typeof url === 'string' ? url : url.url;
                    if(u.startsWith('http://') || u.startsWith('https://')) return origFetch(url, opts);
                    const db = getDB();
                    const method = (opts.method || 'GET').toUpperCase();
                    const body = opts.body ? JSON.parse(opts.body) : {};
                    const jsonRes = (data) => new Response(JSON.stringify(data), {status:200, headers:{'Content-Type':'application/json'}});

                    if(u.includes('/api/data') || u.includes('/api/products')){
                        if(method === 'POST'){
                            body.id = Date.now();
                            db.products.push(body);
                            saveDB(db);
                            return jsonRes({status:'ok', product:body});
                        }
                        if(method === 'DELETE'){
                            const id = parseInt(u.split('/').pop());
                            db.products = db.products.filter(p => p.id !== id);
                            saveDB(db);
                            return jsonRes({status:'ok'});
                        }
                        return jsonRes(db);
                    }
                    if(u.includes('/api/sale') || u.includes('/api/sales')){
                        if(method === 'POST'){
                            body.id = Date.now();
                            body.date = new Date().toLocaleString('ar-SY');
                            db.sales.unshift(body);
                            if(body.items){
                                body.items.forEach(it => {
                                    const p = db.products.find(x => x.id == it.id);
                                    if(p) p.qty = Math.max(0, (parseFloat(p.qty)||0) - (parseFloat(it.qty)||1));
                                });
                            }
                            if(body.is_debt){
                                db.debts.unshift({id:Date.now()+1, customer:body.customer||'زبون', amount:body.total, date:body.date, paid:false});
                            }
                            saveDB(db);
                            return jsonRes({status:'ok', sale:body});
                        }
                        return jsonRes(db.sales);
                    }
                    if(u.includes('/api/debts')){
                        if(method === 'POST'){
                            body.id = Date.now();
                            body.date = new Date().toLocaleString('ar-SY');
                            db.debts.unshift(body);
                            saveDB(db);
                            return jsonRes({status:'ok'});
                        }
                        if(method === 'DELETE' || u.includes('/pay')){
                            const id = parseInt(u.split('/').filter(Boolean).pop());
                            db.debts = db.debts.filter(d => d.id !== id);
                            saveDB(db);
                            return jsonRes({status:'ok'});
                        }
                        return jsonRes(db.debts);
                    }
                    if(u.includes('/api/settings')){
                        if(method === 'POST'){
                            db.settings = Object.assign(db.settings, body);
                            saveDB(db);
                            return jsonRes({status:'ok'});
                        }
                        return jsonRes(db.settings);
                    }
                    if(u.includes('/api/backup')){
                        return jsonRes(db);
                    }
                    if(u.includes('/api/restore') && method === 'POST'){
                        saveDB(body);
                        return jsonRes({status:'ok'});
                    }
                    return jsonRes({status:'ok', data:db});
                };
            })();
            </script>
            """
            full_html = html.replace('</head>', offline_bridge + '</head>') if '</head>' in html else offline_bridge + html
            webview.loadDataWithBaseURL("https://cashierpro.app", full_html, "text/html", "UTF-8", None)

        Clock.schedule_once(lambda dt: launch_ui(), 0.1)

if __name__ == '__main__':
    CashierProApp().run()
