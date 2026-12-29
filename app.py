"""Utilities: shell aplikasi. Setiap file di features/ otomatis menjadi satu tab."""
import importlib
import pkgutil

from flask import Flask, render_template_string
from waitress import serve

import features

HOST, PORT = "127.0.0.1", 5000

PAGE = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Utilities</title>
<style>
:root{color-scheme:dark;--bg:#1d1f1f;--side:#161717;--card:#242626;--line:#303232;--ink:#fafafa;--muted:#a0a3a3;--accent:#21c063;--soft:#103529;--bad:#ff8a80}
*{box-sizing:border-box}
body{margin:0;height:100vh;display:grid;grid-template-columns:340px 1fr;background:var(--bg);color:var(--ink);font:14px/1.5 Roboto,"Segoe UI",system-ui,sans-serif}
aside{background:var(--side);border-right:1px solid var(--line);padding:16px;overflow:auto;min-height:0}
h1{font-size:22px;margin:0 0 14px}
h2{font-size:20px;font-weight:500;margin:0 0 16px}
input,select,button{font:inherit;padding:9px 12px;border:1px solid var(--line);border-radius:8px;background:var(--side);color:var(--ink)}
input,select{width:100%}
#search{border-radius:24px;background:#2e2f2f;padding:11px 18px;margin-bottom:12px}
nav button{display:flex;gap:12px;align-items:center;width:100%;text-align:left;border:0;border-radius:12px;padding:12px;cursor:pointer;background:none}
nav button:hover,nav button.on{background:#2e2f2f}
nav button[hidden]{display:none}
nav i{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:var(--soft);color:var(--accent);font-style:normal;font-weight:700}
nav small{display:block;color:var(--muted)}
main{overflow:auto;padding:32px 16px;min-height:0}
section{display:none;max-width:680px;margin:auto;background:var(--side);border-radius:24px;padding:28px}
section.on{display:block}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px}
label{display:block;color:var(--muted)}
section button{cursor:pointer;background:var(--soft);border-color:var(--soft);border-radius:24px;padding:9px 22px;font-weight:600}
button:disabled{opacity:.4;cursor:default}
:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
pre{height:200px;overflow:auto;background:var(--bg);border-radius:8px;padding:10px;white-space:pre-wrap}
.err{color:var(--bad)}
@media(max-width:720px){body{display:block;height:auto}aside{border:0}.grid{grid-template-columns:1fr}}
</style></head><body>
<aside>
<h1>Utilities</h1>
<input id="search" type="search" placeholder="Cari fitur" aria-label="Cari fitur">
<nav>{% for f in items %}<button data-tab="{{f.id}}"><i>{{f.title[0]}}{{f.title.split()[-1][0]}}</i><span>{{f.title}}<small>{{f.desc}}</small></span></button>{% endfor %}</nav>
<p id="empty" hidden>Fitur tidak ditemukan.</p>
</aside>
<main>{% for f in items %}<section id="{{f.id}}"><h2>{{f.title}}</h2>{{f.html|safe}}</section>{% endfor %}</main>
<script>
const tabs=[...document.querySelectorAll('nav button')];
function show(id){
  if(!tabs.some(t=>t.dataset.tab===id)) id=tabs[0].dataset.tab;
  tabs.forEach(t=>t.classList.toggle('on',t.dataset.tab===id));
  document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id===id));
  history.replaceState(null,'','#'+id);
}
tabs.forEach(t=>t.onclick=()=>show(t.dataset.tab));
document.getElementById('search').oninput=e=>{
  const q=e.target.value.trim().toLowerCase();
  tabs.forEach(t=>t.hidden=!t.textContent.toLowerCase().includes(q));
  document.getElementById('empty').hidden=tabs.some(t=>!t.hidden);
};
show(location.hash.slice(1));
</script></body></html>"""


def create_app():
    app = Flask(__name__)
    modules = [importlib.import_module(f"features.{m.name}")
               for m in pkgutil.iter_modules(features.__path__)]
    modules.sort(key=lambda m: m.ORDER)
    for m in modules:
        app.register_blueprint(m.bp)
    items = [{"id": m.bp.name, "title": m.TITLE, "html": m.HTML,
              "desc": getattr(m, "DESC", "")} for m in modules]

    @app.route("/")
    def index():
        return render_template_string(PAGE, items=items)

    return app


if __name__ == "__main__":
    print(f"Utilities berjalan di http://{HOST}:{PORT}")
    serve(create_app(), host=HOST, port=PORT, threads=4)
