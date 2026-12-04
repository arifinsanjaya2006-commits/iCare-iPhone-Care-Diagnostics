| ID | Skenario | Input (gejala: CF) | Hasil diharapkan | Hasil aktual | Status |
|---|---|---|---|---|---|
| S01 | Baterai boros + Battery Health rendah | G01: 0.8, G03: 1.0 | K01 = 82.4% | K01 = 82.4% | Sesuai |
| S02 | Layar retak + sentuhan tidak berfungsi | G10: 1.0, G08: 1.0 | K04 = 96.8% | K04 = 96.8% | Sesuai |
| S03 | Tidak mengisi daya + port kotor | G05: 0.8, G07: 0.8 | K02 = 61.2% | K02 = 61.2% | Sesuai |
| S04 | Kamera buram saja, keyakinan sedang | G12: 0.6 | K05 = 42.0% | K05 = 42.0% | Sesuai |
| S05 | Kasus ambigu: tidak mengisi, panas, tidak menyala, baterai boros | G01: 0.6, G04: 0.6, G05: 0.8, G16: 0.6 | K03 = 62.9%, K01 = 18.0% | K03 = 62.9%, K01 = 18.0% | Sesuai |
| S06 | Tanpa gejala dipilih | (kosong) | Ditolak (minimal satu gejala) | Ditolak: Pilih minimal satu gejala untuk memulai konsultasi. | Sesuai |
| S07 | Gejala bertentangan: sering restart dan tidak menyala | G15: 0.8, G16: 0.8 | Ditolak (bertentangan) | Ditolak: Gejala bertentangan: 'iPhone sering restart sendiri' dan 'iPhone tidak menyala sama sekali'. iPhone yang tidak menyala sama sekali tidak mungkin sering restart sendiri. | Sesuai |
| S08 | Gejala tunggal tanpa aturan yang cocok (mati mendadak saja) | G02: 0.8 | Tidak ada diagnosis | Tidak ada diagnosis | Sesuai |
| S09 | Battery Health rendah + sering restart (dua kesimpulan bersaing) | G03: 1.0, G15: 0.8 | K01 = 87.6%, K03 = 40.0% | K01 = 87.6%, K03 = 40.0% | Sesuai |
| S10 | Pengaruh keyakinan: kamera buram dengan keyakinan sangat yakin | G12: 1.0 | K05 = 70.0% | K05 = 70.0% | Sesuai |
