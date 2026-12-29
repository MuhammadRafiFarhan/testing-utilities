# Utilities

Aplikasi web lokal (Python) berisi alat bantu, satu tab per fitur.

## Fitur
- **Virtual Timbangan**: mode `PORT` mengirim berat lewat serial; mode `API` juga menyajikan `GET /berat`.
- **Virtual Scanner**: mengetik barcode ke jendela yang aktif, lalu Enter.

## Menjalankan
Butuh Python 3 dan, untuk timbangan, pasangan port virtual [com0com](https://com0com.sourceforge.net/) (default COM3 dan COM4).

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Buka http://127.0.0.1:5000

## Catatan
- Mode `PORT`: buka COM3 di aplikasi tujuan. Jika belum dibuka, bisa muncul `Write timeout`.
- Mode `API` membuka `/berat` (default port 80) ke jaringan tanpa autentikasi.

## Menambah fitur
Buat file baru di `features/` yang berisi:

| Nama | Isi |
|---|---|
| `TITLE` | Nama tab |
| `DESC` | Keterangan singkat (opsional) |
| `ORDER` | Urutan di sidebar |
| `bp` | Flask `Blueprint` (nama unik) |
| `HTML` | Isi halaman fitur |

Jalankan ulang aplikasi; tab muncul otomatis.
