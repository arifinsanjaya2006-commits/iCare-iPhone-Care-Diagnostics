"""Pengujian skenario sistem pakar iCare.

Menjalankan:
    python -m unittest tests.test_scenarios -v     # uji otomatis
    python tests/test_scenarios.py --md            # tulis docs/hasil_pengujian.md (tabel untuk laporan)
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import engine  # noqa: E402

KB = engine.load_kb()
SCENARIOS = engine.load_json(engine.SCENARIO_PATH)


class TestScenarios(unittest.TestCase):
    def test_skenario_sesuai_harapan(self):
        for sc in SCENARIOS:
            with self.subTest(skenario=sc["id"], nama=sc["nama"]):
                outcome = engine.run_scenario(sc, KB)
                self.assertTrue(outcome["passed"], outcome["actual"])

    def test_syarat_minimum_modul(self):
        self.assertGreaterEqual(len(KB["symptoms"]), 10)
        self.assertGreaterEqual(len(KB["rules"]), 10)
        self.assertGreaterEqual(len(KB["diagnoses"]), 5)
        self.assertGreaterEqual(len(SCENARIOS), 5)

    def test_aturan_valid(self):
        known = set(KB["symptoms"]) | set(KB["facts"]) | set(KB["diagnoses"])
        for rule in KB["rules"]:
            for premise in rule["if"]:
                self.assertIn(premise, known, rule["id"])
            self.assertIn(rule["then"], known, rule["id"])
            self.assertTrue(0 < rule["cf_pakar"] <= 1, rule["id"])

    def test_ada_rantai_inferensi_bertingkat(self):
        result = engine.infer({"G03": 1.0}, KB)
        depth = {t["id"]: t["iterasi"] for t in result["trace"]}
        self.assertEqual(depth["R02"], 1)  # gejala -> fakta perantara F01
        self.assertEqual(depth["R05"], 2)  # F01 -> diagnosis K01

    def test_cf_tidak_melebihi_satu(self):
        everything = {sid: 1.0 for sid in KB["symptoms"] if sid not in ("G16", "G12")}
        result = engine.infer(everything, KB)
        for _, cf in result["diagnoses"]:
            self.assertLessEqual(cf, 1.0)

    def test_min_untuk_premis_and(self):
        result = engine.infer({"G01": 0.4, "G03": 1.0}, KB)
        r01 = next(t for t in result["trace"] if t["id"] == "R01")
        self.assertAlmostEqual(r01["min_cf"], 0.4)
        self.assertAlmostEqual(r01["hasil"], 0.4 * 0.9)


    def test_penjelasan_akhir_lengkap(self):
        for did, info in KB["diagnoses"].items():
            self.assertTrue(info.get("penjelasan"), did)
            self.assertGreaterEqual(len(info.get("penyebab", [])), 3, did)

    def test_explain_menelusuri_rantai(self):
        result = engine.infer({"G03": 1.0}, KB)
        ids = [s["id"] for s in engine.explain(result, KB, "K01")]
        self.assertEqual(ids, ["R02", "R05"])


def write_markdown():
    lines = ["| ID | Skenario | Input (gejala: CF) | Hasil diharapkan | Hasil aktual | Status |",
             "|---|---|---|---|---|---|"]
    for sc in SCENARIOS:
        inp = ", ".join(f"{k}: {v}" for k, v in sc["symptoms"].items()) or "(kosong)"
        exp = sc["expected"]
        if "error" in exp:
            exp_txt = f"Ditolak ({exp['error']})"
        elif not exp["diagnoses"]:
            exp_txt = "Tidak ada diagnosis"
        else:
            exp_txt = ", ".join(f"{k} = {v * 100:.1f}%" for k, v in exp["diagnoses"].items())
        out = engine.run_scenario(sc, KB)
        lines.append(f"| {sc['id']} | {sc['nama']} | {inp} | {exp_txt} | {out['actual']} | "
                     f"{'Sesuai' if out['passed'] else 'TIDAK sesuai'} |")
    target = ROOT / "docs" / "hasil_pengujian.md"
    target.parent.mkdir(exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nDitulis ke {target}")


if __name__ == "__main__":
    if "--md" in sys.argv:
        write_markdown()
    else:
        unittest.main()
