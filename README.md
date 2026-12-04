# iCare — Sistem Pakar Diagnosis Kerusakan iPhone

UAS Kecerdasan Buatan (Kategori A: Sistem Pakar Cerdas).
Metode: **Forward Chaining** (berulang, dengan fakta perantara) + **Certainty Factor**.

## Menjalankan
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Menjalankan pengujian
```bash
python -m unittest tests.test_scenarios -v   # uji otomatis (10 skenario + pemeriksaan basis pengetahuan)
python tests/test_scenarios.py --md          # tulis tabel pengujian ke docs/hasil_pengujian.md
```

## Struktur
| Berkas | Fungsi |
|---|---|
| `app.py` | Antarmuka Streamlit (beranda, konsultasi + penjelasan akhir, basis pengetahuan, pengujian, riwayat, tentang) |
| `engine.py` | Mesin inferensi: validasi, forward chaining, perhitungan CF |
| `knowledge_base.json` | 17 gejala, 4 fakta perantara, 7 kesimpulan, 24 aturan |
| `scenarios.json` | 10 skenario uji beserta hitungan manual |
| `tests/test_scenarios.py` | Pengujian otomatis |
| `docs/hasil_pengujian.md` | Tabel pengujian siap dimasukkan ke laporan |

## Cara kerja
1. Gejala yang dipilih (dengan CF pengguna per gejala) menjadi fakta awal.
2. Setiap iterasi, aturan yang seluruh premisnya ada di working memory diaktifkan.
   Kesimpulan aturan dapat berupa fakta perantara (F..) yang memicu aturan lain di iterasi berikutnya.
3. Iterasi berhenti saat tidak ada fakta/CF yang berubah.
4. CF aturan = min(CF premis) x CF pakar. Beberapa aturan ke kesimpulan sama digabung:
   CF1 + CF2 x (1 - CF1).

## Yang HARUS dilengkapi sebelum dikumpulkan
- **Sumber nilai `cf_pakar`**: hasil wawancara teknisi / rujukan resmi. Isi `meta.sumber` di `knowledge_base.json`
  dan jelaskan di laporan Bab III.
- **Pernyataan penggunaan AI generatif** di laporan (alat, tujuan, bagian yang dibantu).
- Nama, NIM, kelas, dan repository sesuai format `uas-ai-nim-nama`.

## Batasan
Prototipe akademik. Bobot CF adalah contoh dan belum dikalibrasi dengan data servis nyata.
