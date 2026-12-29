"""Virtual Scanner: mengetik barcode ke jendela yang sedang aktif."""
import threading
import time

from flask import Blueprint, jsonify, request
from pynput.keyboard import Controller, Key

DESC = "Kirim barcode sebagai ketikan"
TITLE, ORDER = "Virtual Scanner", 2
bp = Blueprint("scanner", __name__, url_prefix="/scanner")
keyboard = Controller()
lock = threading.Lock()   # agar dua scan tidak tercampur


@bp.post("/scan")
def scan():
    code = str((request.get_json() or {}).get("barcode", ""))
    if not code:
        return jsonify(status="error"), 400
    with lock:
        time.sleep(1.5)   # waktu untuk klik web target
        for char in code:
            keyboard.press(char)
            keyboard.release(char)
            time.sleep(0.001)
        time.sleep(0.005)
        keyboard.press(Key.enter)
        keyboard.release(Key.enter)
    return jsonify(status="success")


HTML = """
<form id="sc-form">
<label>Barcode<input id="sc-code" autocomplete="off"></label>
<p><button>Scan</button></p>
</form>
<p id="sc-status" role="status">Siap. Setelah Scan, klik web target dalam 1,5 detik.</p>
<script>
(()=>{
const form=document.getElementById('sc-form'), input=document.getElementById('sc-code'), out=document.getElementById('sc-status');
form.onsubmit=async e=>{
  e.preventDefault();
  const barcode=input.value.trim(); if(!barcode) return;
  out.textContent='Klik web target...';
  try{
    const r=await fetch('/scanner/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({barcode})});
    if(!r.ok) throw 0;
    out.textContent='Terkirim: '+barcode; input.value='';
  }catch(err){out.textContent='Gagal mengirim. Periksa terminal Utilities.';}
  setTimeout(()=>input.focus(),100);
};
})();
</script>
"""
