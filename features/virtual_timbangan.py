"""Virtual Timbangan: simulator serial (mode PORT) dan API /berat (mode API)."""
import random
import threading
import time
from collections import deque

import serial
from flask import Blueprint, Flask, jsonify, request
from werkzeug.serving import make_server

DESC = "Simulator serial dan API berat"
TITLE, ORDER = "Virtual Timbangan", 1
bp = Blueprint("timbangan", __name__, url_prefix="/timbangan")


class Timbangan:
    def __init__(self):
        self.lock = threading.Lock()      # melindungi start/stop
        self.stop_event = threading.Event()
        self.logs = deque(maxlen=100)
        self.running, self.auto_send = False, True
        self.threads, self.ports, self.server = [], [], None
        self.berat_terakhir = None

    def log(self, text):
        self.logs.append(f"{time.strftime('%H:%M:%S')} {text}")

    def start(self, cfg):
        with self.lock:
            if self.running:
                raise ValueError("Timbangan sudah berjalan.")
            self.cfg = cfg
            self.stop_event.clear()
            self.auto_send = True
            self.current, self.timestamp = None, cfg["timestamp"]
            self.berat_terakhir = None
            try:
                sim = serial.Serial(cfg["com_sim"], 9600, timeout=0.2, write_timeout=1)
                self.ports = [sim]
                jobs = [(self._kirim, sim), (self._perintah, sim)]
                if cfg["mode"] == "API":
                    reader = serial.Serial(cfg["com_read"], 9600, timeout=1)
                    self.ports.append(reader)
                    jobs.append((self._baca, reader))
                    self._start_api(cfg["api_port"])
            except Exception:
                self._cleanup()
                raise
            self.running = True
            self.threads = [threading.Thread(target=f, args=(p,), daemon=True) for f, p in jobs]
            for t in self.threads:
                t.start()
            self.log(f"Mulai, mode {cfg['mode']}")

    def stop(self):
        with self.lock:
            if not self.running:
                return
            self.stop_event.set()
            for t in self.threads:
                t.join(timeout=3)
            self._cleanup()
            self.running = False
            self.log("Berhenti")

    def _cleanup(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        for p in self.ports:
            p.close()
        self.ports, self.berat_terakhir = [], None

    def _berat(self):
        now = time.time()
        if self.current is None or now - self.timestamp >= self.cfg["tunggu"]:
            self.current = f"{random.uniform(self.cfg['min'], self.cfg['max']):.2f}"
            self.timestamp = now
        return self.current

    def _kirim(self, port):
        while not self.stop_event.is_set():
            if self.auto_send:
                line = f"S S       {self._berat()} kg\r\n"
                try:
                    port.write(line.encode("ascii"))
                    self.log(f"Dikirim: {line.strip()}")
                except serial.SerialException as e:   # termasuk write timeout
                    self.log(f"Gagal kirim: {e}")
            self.stop_event.wait(1)

    def _perintah(self, port):
        while not self.stop_event.is_set():
            try:
                cmd = port.readline().decode("ascii", errors="ignore").strip().upper()
            except serial.SerialException as e:
                self.log(f"Gagal membaca perintah: {e}")
                return
            if cmd in ("STOP", "SIR"):
                self.auto_send = cmd == "SIR"
                self.log(f"Perintah {cmd} diterima")
            self.stop_event.wait(0.1)

    def _baca(self, port):
        while not self.stop_event.is_set():
            try:
                line = port.readline().decode("ascii", errors="ignore").strip()
            except serial.SerialException as e:
                self.berat_terakhir = None            # jangan sajikan data basi
                self.log(f"Pembaca serial error: {e}")
                return
            if line:
                self.berat_terakhir = line

    def _start_api(self, port):
        api = Flask("berat_api")

        @api.route("/berat")
        def berat():
            if self.berat_terakhir is None:
                return jsonify({"error": "Data berat belum tersedia"}), 404
            return jsonify({"hasil": [{"berat": self.berat_terakhir}]})

        try:
            self.server = make_server("0.0.0.0", port, api, threaded=True)
        except (OSError, SystemExit):   # werkzeug memanggil sys.exit jika port terpakai
            raise ValueError(f"Port API {port} tidak bisa dipakai.")
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


alat = Timbangan()


@bp.post("/start")
def start():
    d = request.get_json()
    try:
        cfg = {
            "mode": d["mode"],
            "com_read": d["com_read"].strip(), "com_sim": d["com_sim"].strip(),
            "min": float(d["min"]), "max": float(d["max"]),
            "timestamp": float(d["timestamp"]), "tunggu": float(d["tunggu"]),
            "api_port": int(d["api_port"]),
        }
        if cfg["mode"] not in ("PORT", "API"):
            raise ValueError("Mode harus PORT atau API.")
        if cfg["min"] > cfg["max"]:
            raise ValueError("Berat minimum melebihi maksimum.")
        if not 1 <= cfg["api_port"] <= 65535:
            raise ValueError("Port API harus 1 sampai 65535.")
        alat.start(cfg)
    except (KeyError, ValueError, serial.SerialException) as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


@bp.post("/stop")
def stop():
    request.get_json()      # wajib JSON, menolak form dari situs lain
    alat.stop()
    return jsonify(ok=True)


@bp.get("/status")
def status():
    return jsonify(running=alat.running, auto=alat.auto_send, logs=list(alat.logs))


HTML = """
<form id="tb-form">
<div class="grid">
<label>Output<select name="mode"><option value="PORT">PORT (serial saja)</option><option value="API">API (serial + /berat)</option></select></label>
<label>Port HTTP API<input name="api_port" type="number" value="80"></label>
<label>COM pembaca (mode API)<input name="com_read" value="COM3"></label>
<label>COM simulator<input name="com_sim" value="COM4"></label>
<label>Berat minimum (kg)<input name="min" type="number" step="0.01" value="25"></label>
<label>Berat maksimum (kg)<input name="max" type="number" step="0.01" value="25"></label>
<label>Berat timestamp<input name="timestamp" type="number" step="any" value="0"></label>
<label>Waktu tunggu stabil (detik)<input name="tunggu" type="number" min="0" value="30"></label>
</div>
<button id="tb-start">Jalankan</button> <button type="button" id="tb-stop" disabled>Hentikan</button>
</form>
<p id="tb-state" role="status"></p><p id="tb-error" class="err" role="alert"></p>
<pre id="tb-log"></pre>
<script>
(()=>{
const $=id=>document.getElementById('tb-'+id);
const post=(path,body)=>fetch('/timbangan/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
async function refresh(){
  try{
    const s=await (await fetch('/timbangan/status')).json();
    $('start').disabled=s.running; $('stop').disabled=!s.running;
    $('state').textContent=!s.running?'Berhenti':s.auto?'Berjalan, mengirim berat':'Berjalan, kirim dijeda (STOP)';
    $('log').textContent=s.logs.slice().reverse().join('\\n');
  }catch(e){$('state').textContent='Server tidak terhubung';}
}
$('form').onsubmit=async e=>{
  e.preventDefault(); $('error').textContent='';
  const r=await post('start',Object.fromEntries(new FormData(e.target)));
  if(!r.ok) $('error').textContent=(await r.json()).error;
  refresh();
};
$('stop').onclick=async()=>{await post('stop',{});refresh();};
refresh(); setInterval(refresh,1000);
})();
</script>
"""
