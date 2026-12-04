"""Mesin inferensi sistem pakar iCare.

Metode:
  1. Forward Chaining  - fakta (gejala) dicocokkan dengan premis aturan secara
     berulang. Kesimpulan aturan (fakta perantara F.. atau diagnosis K..) masuk
     ke working memory dan dapat memicu aturan lain pada iterasi berikutnya,
     sampai tidak ada perubahan lagi (fixed point).
  2. Certainty Factor  - ketidakpastian dihitung dengan:
       CF(aturan)  = min(CF premis) x CF pakar
       CF gabungan = CF1 + CF2 x (1 - CF1)   (aturan berbeda, kesimpulan sama)
"""
import json
from collections import defaultdict
from pathlib import Path

KB_PATH = Path(__file__).parent / "knowledge_base.json"
SCENARIO_PATH = Path(__file__).parent / "scenarios.json"
MAX_ITERATIONS = 20
EPS = 1e-12


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_kb(path=KB_PATH):
    """Muat basis pengetahuan dari berkas JSON."""
    return load_json(path)


def combine_cf(cf_old, cf_new):
    """Gabungkan dua CF positif untuk kesimpulan yang sama."""
    return cf_old + cf_new * (1 - cf_old)


def interpret(cf, kb):
    """Ubah nilai CF menjadi label bahasa (mis. 'Sangat mungkin')."""
    for level in kb["interpretasi"]:
        if cf >= level["min"]:
            return level["label"]
    return kb["interpretasi"][-1]["label"]


def validate_input(selected, kb):
    """Periksa masukan pengguna. Mengembalikan daftar pesan kesalahan (kosong = valid)."""
    errors = []
    if not selected:
        errors.append("Pilih minimal satu gejala untuk memulai konsultasi.")
        return errors
    for sid, cf in selected.items():
        if sid not in kb["symptoms"]:
            errors.append(f"Kode gejala tidak dikenal: {sid}.")
        elif not isinstance(cf, (int, float)) or not 0 < cf <= 1:
            errors.append(f"Tingkat keyakinan gejala {sid} harus di antara 0 dan 1.")
    for conflict in kb["conflicts"]:
        a, b = conflict["pair"]
        if a in selected and b in selected:
            errors.append(
                f"Gejala bertentangan: '{kb['symptoms'][a]['teks']}' dan "
                f"'{kb['symptoms'][b]['teks']}'. {conflict['alasan']}"
            )
    return errors


def infer(selected, kb):
    """Jalankan forward chaining + CF.

    selected : dict {kode_gejala: CF_pengguna}
    return   : dict berisi
        facts      - semua fakta akhir {id: CF} (gejala + perantara + diagnosis)
        diagnoses  - [(id, CF)] diurutkan dari CF tertinggi
        trace      - langkah inferensi (urut iterasi) beserta perhitungannya
        combines   - rincian penggabungan CF per kesimpulan
        iterations - jumlah iterasi sampai stabil
    """
    rules = kb["rules"]
    facts = dict(selected)
    first_fired = {}  # id aturan -> iterasi pertama kali aktif
    final_pass = {"active": [], "combines": {}}
    iterations = 0

    for iteration in range(1, MAX_ITERATIONS + 1):
        iterations = iteration
        contributions = defaultdict(list)  # kesimpulan -> [(id aturan, nilai)]
        active = []
        for rule in rules:
            if all(p in facts for p in rule["if"]):
                premise_cfs = {p: facts[p] for p in rule["if"]}
                min_cf = min(premise_cfs.values())
                value = min_cf * rule["cf_pakar"]
                contributions[rule["then"]].append((rule["id"], value))
                active.append({
                    "rule": rule, "premise_cfs": premise_cfs,
                    "min_cf": min_cf, "value": value,
                })
                first_fired.setdefault(rule["id"], iteration)

        derived, combines = {}, {}
        for concl, items in contributions.items():
            cf = items[0][1]
            steps = []
            for rid, val in items[1:]:
                new_cf = combine_cf(cf, val)
                steps.append(f"{cf:.4f} + {val:.4f} x (1 - {cf:.4f}) = {new_cf:.4f}  (menambah {rid})")
                cf = new_cf
            derived[concl] = cf
            combines[concl] = {"contributors": items, "steps": steps, "final": cf}

        new_facts = {**selected, **derived}
        final_pass = {"active": active, "combines": combines}
        stable = (new_facts.keys() == facts.keys() and
                  all(abs(new_facts[k] - facts[k]) < EPS for k in facts))
        facts = new_facts
        if stable:
            break

    trace = []
    for item in final_pass["active"]:
        rule = item["rule"]
        trace.append({
            "iterasi": first_fired[rule["id"]],
            "id": rule["id"],
            "premis": rule["if"],
            "premise_cfs": item["premise_cfs"],
            "min_cf": item["min_cf"],
            "cf_pakar": rule["cf_pakar"],
            "hasil": item["value"],
            "kesimpulan": rule["then"],
            "alasan": rule["alasan"],
        })
    trace.sort(key=lambda t: (t["iterasi"], t["id"]))

    diagnoses = sorted(
        ((k, v) for k, v in facts.items() if k in kb["diagnoses"]),
        key=lambda x: x[1], reverse=True,
    )
    return {
        "facts": facts,
        "diagnoses": diagnoses,
        "trace": trace,
        "combines": final_pass["combines"],
        "iterations": iterations,
    }


def explain(result, kb, did):
    """Kumpulkan aturan aktif yang mengarah ke sebuah diagnosis, termasuk
    aturan perantara (mis. G03 -> F01 -> K01), diurutkan menurut iterasi.

    Dipakai untuk penjelasan akhir: mengapa gejala pengguna mengarah ke diagnosis.
    """
    by_target = {}
    for step in result["trace"]:
        by_target.setdefault(step["kesimpulan"], []).append(step)
    found, seen, queue = [], set(), [did]
    while queue:
        target = queue.pop()
        for step in by_target.get(target, []):
            if step["id"] in seen:
                continue
            seen.add(step["id"])
            found.append(step)
            queue.extend(p for p in step["premis"] if p in kb["facts"])
    return sorted(found, key=lambda s: (s["iterasi"], s["id"]))


def run_scenario(scenario, kb):
    """Jalankan satu skenario uji dan bandingkan dengan hasil yang diharapkan.

    Mengembalikan dict: actual (teks), passed (bool).
    """
    selected = scenario["symptoms"]
    errors = validate_input(selected, kb)
    expected = scenario["expected"]

    if "error" in expected:
        passed = bool(errors) and expected["error"].lower() in " ".join(errors).lower()
        return {"actual": "Ditolak: " + "; ".join(errors) if errors else "Tidak ada error", "passed": passed}
    if errors:
        return {"actual": "Ditolak: " + "; ".join(errors), "passed": False}

    result = infer(selected, kb)
    got = dict(result["diagnoses"])
    if not expected.get("diagnoses"):
        return {"actual": "Tidak ada diagnosis" if not got else str(got), "passed": not got}

    passed = set(got) == set(expected["diagnoses"])
    for did, cf in expected["diagnoses"].items():
        if did not in got or abs(got[did] - cf) > 0.001:
            passed = False
    top_ok = result["diagnoses"] and result["diagnoses"][0][0] == expected.get("top")
    actual = ", ".join(f"{d} = {v * 100:.1f}%" for d, v in result["diagnoses"])
    return {"actual": actual, "passed": bool(passed and top_ok)}
