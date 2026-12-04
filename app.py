"""iCare - Sistem Pakar Diagnosis Kerusakan iPhone (Forward Chaining + Certainty Factor).

Antarmuka Streamlit. Seluruh logika AI ada di engine.py, basis pengetahuan di
knowledge_base.json, dan skenario uji di scenarios.json.
"""
from datetime import datetime

import streamlit as st

import engine

st.set_page_config(page_title="iCare | Diagnostik iPhone", page_icon="📱", layout="wide")

st.markdown("""
<style>
.hero { background:linear-gradient(120deg,#e9f0f1,#f3f5f5); border:1px solid #e1e9ea;
        padding:26px 28px; border-radius:18px; margin-bottom:16px; }
.hero h1 { font-size:28px; margin:0 0 6px 0; }
.hero p { margin:0; opacity:.75; }
.resulthead { border:1px solid rgba(120,140,150,.35); border-radius:14px; padding:16px; margin-bottom:6px; }
.eyebrow { text-transform:uppercase; letter-spacing:1.4px; font-size:11px; opacity:.65; font-weight:700; }
.big { font-size:28px; font-weight:750; }
</style>
""", unsafe_allow_html=True)

KB = engine.load_kb()
SYMPTOMS = KB["symptoms"]
LEVELS = KB["cf_levels"]
DEFAULT_LEVEL = "Yakin"


def hero(eyebrow, title, subtitle):
    st.markdown(
        f'<div class="hero"><div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def name_of(code):
    """Nama yang mudah dibaca untuk gejala, fakta perantara, atau diagnosis."""
    if code in SYMPTOMS:
        return SYMPTOMS[code]["teks"]
    if code in KB["facts"]:
        return KB["facts"][code]
    return KB["diagnoses"][code]["nama"]


# ---------- state & callback ----------
for _sid in SYMPTOMS:
    st.session_state.setdefault(f"sym_{_sid}", False)
    st.session_state.setdefault(f"cf_{_sid}", DEFAULT_LEVEL)
if "history" not in st.session_state:
    st.session_state.history = []
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "errors" not in st.session_state:
    st.session_state.errors = []


def reset_consultation():
    """Kosongkan semua pilihan gejala dan hasil (fasilitas konsultasi ulang)."""
    for sid in SYMPTOMS:
        st.session_state[f"sym_{sid}"] = False
        st.session_state[f"cf_{sid}"] = DEFAULT_LEVEL
    st.session_state.last_result = None
    st.session_state.errors = []


def run_consultation():
    """Ambil masukan dari widget, validasi, lalu jalankan inferensi."""
    selected = {sid: LEVELS[st.session_state.get(f"cf_{sid}", DEFAULT_LEVEL)]
                for sid in SYMPTOMS if st.session_state.get(f"sym_{sid}")}
    errors = engine.validate_input(selected, KB)
    st.session_state.errors = errors
    if errors:
        st.session_state.last_result = None
        return
    result = engine.infer(selected, KB)
    result.update({"selected": selected, "date": datetime.now().strftime("%d-%m-%Y %H:%M")})
    st.session_state.last_result = result
    st.session_state.history.insert(0, result)


# ---------- halaman ----------
def page_home():
    hero("iPhone care center", "Kenali masalah iPhone Anda.",
         "Sistem pakar berbasis aturan untuk menduga kerusakan dari gejala yang Anda alami.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Gejala", len(SYMPTOMS))
    c2.metric("Aturan", len(KB["rules"]))
    c3.metric("Kemungkinan kerusakan", len(KB["diagnoses"]))
    st.markdown("### Cara menggunakan")
    st.markdown(
        "1. Buka menu **Konsultasi**.\n"
        "2. Centang gejala yang Anda alami, lalu pilih seberapa yakin Anda pada tiap gejala.\n"
        "3. Tekan **Lihat hasil**. Sistem menampilkan peringkat kerusakan, langkah inferensi, "
        "dan rincian perhitungan CF.\n"
        "4. Tekan **Konsultasi ulang** untuk mencoba skenario lain."
    )
    st.markdown("### Cara kerja singkat")
    st.write(
        "Gejala yang dipilih menjadi fakta awal. **Forward chaining** mencocokkan fakta dengan "
        "aturan secara berulang; kesimpulan sebuah aturan (misalnya *Baterai terdegradasi*) dapat "
        "menjadi premis aturan lain sampai tidak ada kesimpulan baru. **Certainty Factor** "
        "menghitung seberapa yakin sistem pada tiap kesimpulan."
    )
    st.caption("Prototipe akademik. Hasil bukan pengganti pemeriksaan teknisi.")


def page_consult():
    hero("Konsultasi", "Pilih gejala yang dialami",
         "Centang gejala, lalu atur tingkat keyakinan Anda pada masing-masing gejala.")
    categories = list(dict.fromkeys(s["kategori"] for s in SYMPTOMS.values()))
    cols = st.columns(2)
    for idx, category in enumerate(categories):
        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"**{category}**")
                for sid, info in SYMPTOMS.items():
                    if info["kategori"] != category:
                        continue
                    left, right = st.columns([3, 2])
                    left.checkbox(info["teks"], key=f"sym_{sid}")
                    right.selectbox("Keyakinan", list(LEVELS), key=f"cf_{sid}", label_visibility="collapsed",
                                    disabled=not st.session_state.get(f"sym_{sid}", False))
    b1, b2 = st.columns([3, 1])
    b1.button("Lihat hasil", type="primary", use_container_width=True, on_click=run_consultation)
    b2.button("Konsultasi ulang", use_container_width=True, on_click=reset_consultation)

    for message in st.session_state.errors:
        st.warning(message)

    result = st.session_state.last_result
    if result:
        show_result(result)


def show_result(result):
    st.markdown("---")
    st.markdown("## Hasil konsultasi")
    st.caption(f"{result['date']} • {len(result['selected'])} gejala • {result['iterations']} iterasi inferensi")

    if not result["diagnoses"]:
        st.info("Belum ada aturan yang cocok dengan gejala yang dipilih, sehingga sistem belum dapat "
                "menyimpulkan kerusakan. Coba tambahkan gejala lain atau konsultasikan ke teknisi.")
    for rank, (did, cf) in enumerate(result["diagnoses"], 1):
        info = KB["diagnoses"][did]
        label = engine.interpret(cf, KB)
        st.markdown(
            f'<div class="resulthead"><div class="eyebrow">Peringkat {rank} • {label}</div>'
            f'<h3 style="margin:4px 0">{info["nama"]}</h3>'
            f'<div class="big">{cf * 100:.1f}% <span style="font-size:13px;opacity:.6">nilai CF</span></div></div>',
            unsafe_allow_html=True)
        st.progress(min(cf, 1.0))
        st.write(info["saran"])

    with st.expander("Langkah inferensi forward chaining", expanded=True):
        if not result["trace"]:
            st.write("Tidak ada aturan yang aktif.")
        facts = ", ".join(f"{k} ({name_of(k)})" for k in result["selected"])
        st.markdown(f"**Fakta awal (working memory):** {facts}")
        current = 0
        for step in result["trace"]:
            if step["iterasi"] != current:
                current = step["iterasi"]
                st.markdown(f"**Iterasi {current}**")
            premises = " DAN ".join(f"{p} ({name_of(p)})" for p in step["premis"])
            st.markdown(f"- **{step['id']}**: JIKA {premises} MAKA **{step['kesimpulan']}** "
                        f"({name_of(step['kesimpulan'])})")
            st.caption(f"{step['alasan']}")
        if result["trace"]:
            st.caption("Iterasi berhenti ketika tidak ada fakta atau nilai CF yang berubah.")

    with st.expander("Rincian perhitungan Certainty Factor"):
        rows = [{
            "Aturan": t["id"],
            "Premis (CF)": ", ".join(f"{p}={v:.2f}" for p, v in t["premise_cfs"].items()),
            "min CF premis": round(t["min_cf"], 4),
            "CF pakar": t["cf_pakar"],
            "CF aturan": round(t["hasil"], 4),
            "Kesimpulan": t["kesimpulan"],
        } for t in result["trace"]]
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
        st.markdown("**Penggabungan beberapa aturan ke kesimpulan yang sama**")
        shown = False
        for concl, info in result["combines"].items():
            if info["steps"]:
                shown = True
                st.markdown(f"- {concl} ({name_of(concl)})")
                for line in info["steps"]:
                    st.code(line, language=None)
        if not shown:
            st.write("Tidak ada kesimpulan yang dihasilkan lebih dari satu aturan.")
        st.write("Rumus: CF aturan = min(CF premis) x CF pakar; CF gabungan = CF1 + CF2 x (1 - CF1).")

    show_final_explanation(result)


def show_final_explanation(result):
    """Penjelasan akhir: apa kendalanya, mengapa gejala itu muncul, dan kemungkinan penyebab."""
    if not result["diagnoses"]:
        return
    st.markdown("---")
    st.markdown("## Penjelasan akhir")
    st.caption("Ringkasan untuk tiap kemungkinan kerusakan: apa kendalanya, mengapa gejala Anda muncul, "
               "dan kemungkinan penyebabnya.")
    for did, cf in result["diagnoses"]:
        info = KB["diagnoses"][did]
        with st.expander(f"{info['nama']} ({cf * 100:.1f}%)", expanded=(did == result["diagnoses"][0][0])):
            st.markdown("**Apa kendalanya**")
            st.write(info["penjelasan"])
            st.markdown("**Mengapa gejala ini muncul pada iPhone Anda**")
            for step in engine.explain(result, KB, did):
                premises = " + ".join(f"{name_of(p)}" for p in step["premis"])
                st.markdown(f"- {premises}: {step['alasan']}")
            st.markdown("**Kemungkinan penyebab**")
            for cause in info["penyebab"]:
                st.markdown(f"- {cause}")
    st.caption("Penjelasan ini bersifat umum dan merupakan dugaan awal; pemeriksaan teknisi diperlukan untuk memastikan.")


def page_knowledge():
    hero("Basis pengetahuan", "Gejala, aturan, dan kesimpulan",
         "Seluruh pengetahuan dimuat dari knowledge_base.json.")
    st.warning(KB["meta"]["status_sumber_cf"])
    t1, t2, t3, t4 = st.tabs(["Gejala", "Fakta perantara", "Kesimpulan", "Aturan"])
    with t1:
        st.dataframe([{"Kode": k, "Kategori": v["kategori"], "Gejala": v["teks"]}
                      for k, v in SYMPTOMS.items()], use_container_width=True, hide_index=True)
    with t2:
        st.dataframe([{"Kode": k, "Fakta perantara": v} for k, v in KB["facts"].items()],
                     use_container_width=True, hide_index=True)
    with t3:
        st.dataframe([{"Kode": k, "Kerusakan": v["nama"]} for k, v in KB["diagnoses"].items()],
                     use_container_width=True, hide_index=True)
    with t4:
        st.dataframe([{
            "Aturan": r["id"],
            "JIKA": " DAN ".join(r["if"]),
            "MAKA": r["then"],
            "CF pakar": r["cf_pakar"],
            "Alasan": r["alasan"],
        } for r in KB["rules"]], use_container_width=True, hide_index=True)
    st.markdown("**Sumber nilai CF pakar**")
    for item in KB["meta"]["sumber"]:
        st.write("•", item)


def page_tests():
    hero("Pengujian", "Skenario uji otomatis",
         "Setiap skenario dijalankan langsung oleh mesin inferensi dan dibandingkan dengan hitungan manual.")
    scenarios = engine.load_json(engine.SCENARIO_PATH)
    rows, passed = [], 0
    for sc in scenarios:
        outcome = engine.run_scenario(sc, KB)
        passed += outcome["passed"]
        exp = sc["expected"]
        if "error" in exp:
            exp_txt = f"Ditolak ({exp['error']})"
        elif not exp["diagnoses"]:
            exp_txt = "Tidak ada diagnosis"
        else:
            exp_txt = ", ".join(f"{k} = {v * 100:.1f}%" for k, v in exp["diagnoses"].items())
        rows.append({
            "ID": sc["id"], "Skenario": sc["nama"],
            "Input": ", ".join(f"{k}:{v}" for k, v in sc["symptoms"].items()) or "(kosong)",
            "Diharapkan": exp_txt, "Aktual": outcome["actual"],
            "Status": "Sesuai" if outcome["passed"] else "Tidak sesuai",
        })
    st.metric("Skenario sesuai", f"{passed} / {len(scenarios)}")
    st.dataframe(rows, use_container_width=True, hide_index=True)
    with st.expander("Hitungan manual tiap skenario"):
        for sc in scenarios:
            st.markdown(f"**{sc['id']}** — {sc['hitung']}")


def page_history():
    hero("Catatan konsultasi", "Riwayat diagnosis", "Daftar konsultasi selama sesi aplikasi ini berjalan.")
    if not st.session_state.history:
        st.info("Belum ada konsultasi tersimpan. Mulai dari menu Konsultasi.")
        return
    for i, item in enumerate(st.session_state.history, 1):
        with st.expander(f"{i}. {item['date']} • {len(item['selected'])} gejala"):
            st.write("**Gejala:**")
            for sid, cf in item["selected"].items():
                st.write(f"• {name_of(sid)} (CF {cf})")
            st.write("**Hasil:**")
            if item["diagnoses"]:
                for did, cf in item["diagnoses"]:
                    st.write(f"- {name_of(did)} — {cf * 100:.1f}%")
            else:
                st.write("Tidak ada diagnosis.")
    if st.button("Hapus riwayat"):
        st.session_state.history = []
        st.rerun()


def page_about():
    hero("Tentang iCare", "Diagnosis awal dengan alur yang transparan",
         "Aplikasi demonstrasi sistem pakar untuk dugaan kerusakan iPhone.")
    st.markdown("### Metode")
    st.markdown("**Forward chaining** menelusuri aturan dari fakta ke kesimpulan secara berulang, "
                "termasuk fakta perantara. **Certainty Factor** menangani ketidakpastian jawaban pengguna "
                "dan bobot keyakinan pakar.")
    st.markdown("### Batasan")
    st.write("Nilai CF pakar adalah contoh akademik dan perlu divalidasi dengan teknisi. "
             "Aplikasi tidak mendiagnosis kerusakan perangkat keras secara pasti dan tidak menggantikan "
             "pemeriksaan teknisi.")
    st.markdown("### Struktur proyek")
    st.code("app.py              antarmuka Streamlit\n"
            "engine.py           mesin inferensi (forward chaining + CF)\n"
            "knowledge_base.json gejala, aturan, kesimpulan\n"
            "scenarios.json      skenario uji + hitungan manual\n"
            "tests/              pengujian otomatis", language=None)
    st.markdown("### Teknologi")
    st.write("Python • Streamlit")


with st.sidebar:
    st.markdown("## iCare")
    st.caption("iPhone Care & Diagnostics")
    PAGES = {
        "Beranda": page_home,
        "Konsultasi": page_consult,
        "Basis Pengetahuan": page_knowledge,
        "Pengujian": page_tests,
        "Riwayat": page_history,
        "Tentang": page_about,
    }
    choice = st.radio("Menu", list(PAGES), label_visibility="collapsed")
    st.markdown("---")
    st.caption("Sistem Pakar • Forward Chaining + CF")
    st.caption("Prototipe akademik")

PAGES[choice]()
