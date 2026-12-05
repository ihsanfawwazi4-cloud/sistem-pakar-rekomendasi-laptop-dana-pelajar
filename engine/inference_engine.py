"""Mesin inferensi Forward Chaining + Certainty Factor (CF).

Modul ini memisahkan logika penalaran dari basis pengetahuan (knowledge_base/rules.json)
dan antarmuka pengguna (app/main.py). Seluruh jejak penalaran disimpan agar
Explanation Facility dapat memaparkan fakta terpenuhi, aturan yang aktif (fired rules),
serta perhitungan Certainty Factor secara transparan.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class KnowledgeBaseError(Exception):
    """Kesalahan saat memuat atau memvalidasi berkas basis pengetahuan."""


class InputValidationError(ValueError):
    """Kesalahan validasi masukan fakta atau nilai keyakinan pengguna."""


def combine_cf(cf1: float, cf2: float) -> float:
    """Menggabungkan dua nilai Certainty Factor sesuai teori Shortliffe & Buchanan.

    Aturan kombinasi:
    1. Kedua CF >= 0 : CF1 + CF2 * (1 - CF1)
    2. Kedua CF < 0  : CF1 + CF2 * (1 + CF1)
    3. Berbeda tanda : (CF1 + CF2) / (1 - min(|CF1|, |CF2|))
    """
    if cf1 >= 0.0 and cf2 >= 0.0:
        return cf1 + cf2 * (1.0 - cf1)
    if cf1 < 0.0 and cf2 < 0.0:
        return cf1 + cf2 * (1.0 + cf1)

    denominator = 1.0 - min(abs(cf1), abs(cf2))
    if denominator == 0.0:
        # Penjagaan pembagian nol jika terdapat kontradiksi mutlak (+1.0 dan -1.0).
        return 0.0
    return (cf1 + cf2) / denominator


def _classify_confidence(cf_value: float) -> str:
    """Mengonversi nilai CF positif menjadi label interpretasi tingkat keyakinan."""
    if cf_value >= 0.80:
        return "Sangat Direkomendasikan"
    if cf_value >= 0.60:
        return "Direkomendasikan"
    if cf_value >= 0.40:
        return "Cukup Sesuai"
    return "Alternatif Awal"


class ExpertSystemEngine:
    """Mesin inferensi berbasis Forward Chaining dengan Certainty Factor."""

    def __init__(self, knowledge_base_path: str | Path) -> None:
        self.kb_path = Path(knowledge_base_path)
        self.kb_data = self._load_and_validate_kb(self.kb_path)
        self.facts: dict[str, dict[str, Any]] = self.kb_data["facts"]
        self.intermediate_facts: dict[str, dict[str, Any]] = self.kb_data[
            "intermediate_facts"
        ]
        self.recommendations: dict[str, dict[str, Any]] = self.kb_data[
            "recommendations"
        ]
        self.rules: list[dict[str, Any]] = self.kb_data["rules"]

    @staticmethod
    def _load_and_validate_kb(path: Path) -> dict[str, Any]:
        """Memuat dan memvalidasi struktur knowledge_base/rules.json."""
        if not path.exists():
            raise KnowledgeBaseError(f"Berkas basis pengetahuan tidak ditemukan: {path}")

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as exc:
            raise KnowledgeBaseError(f"Format JSON basis pengetahuan tidak valid: {exc}") from exc

        required_keys = {"facts", "intermediate_facts", "recommendations", "rules"}
        missing = required_keys - set(data.keys())
        if missing:
            raise KnowledgeBaseError(
                f"Kunci wajib basis pengetahuan tidak lengkap: {sorted(missing)}"
            )

        known_symbols = (
            set(data["facts"].keys())
            | set(data["intermediate_facts"].keys())
            | set(data["recommendations"].keys())
        )

        for rule in data["rules"]:
            rule_id = rule.get("id", "<tanpa-id>")
            operator = rule.get("operator", "AND").upper()
            if operator not in {"AND", "OR"}:
                raise KnowledgeBaseError(
                    f"Operator aturan tidak valid pada {rule_id}: {operator}"
                )
            for cond in rule.get("conditions", []):
                if cond not in known_symbols:
                    raise KnowledgeBaseError(
                        f"Kondisi '{cond}' pada aturan {rule_id} tidak terdaftar."
                    )
            conclusion = rule.get("conclusion")
            if conclusion not in known_symbols:
                raise KnowledgeBaseError(
                    f"Kesimpulan '{conclusion}' pada aturan {rule_id} tidak terdaftar."
                )
            cf_expert = float(rule.get("cf_expert", 0.0))
            if not -1.0 <= cf_expert <= 1.0:
                raise KnowledgeBaseError(
                    f"Nilai cf_expert pada aturan {rule_id} harus di antara -1.0 dan 1.0."
                )

        return data

    def get_public_knowledge_base(self) -> dict[str, Any]:
        """Mengembalikan daftar fakta, tingkat keyakinan, dan ringkasan aturan untuk antarmuka."""
        return {
            "metadata": self.kb_data.get("metadata", {}),
            "certainty_levels": self.kb_data.get("certainty_levels", []),
            "facts": list(self.facts.values()),
            "intermediate_facts": list(self.intermediate_facts.values()),
            "recommendations": list(self.recommendations.values()),
            "rules_count": len(self.rules),
        }

    def _symbol_name(self, symbol_code: str) -> str:
        """Mengambil nama deskriptif untuk kode fakta input, profil antara, atau rekomendasi."""
        if symbol_code in self.facts:
            return self.facts[symbol_code]["name"]
        if symbol_code in self.intermediate_facts:
            return self.intermediate_facts[symbol_code]["name"]
        if symbol_code in self.recommendations:
            return self.recommendations[symbol_code]["title"]
        return symbol_code

    def validate_inputs(self, selected_facts: dict[str, float]) -> dict[str, float]:
        """Memvalidasi fakta dan nilai CF yang dimasukkan oleh pengguna."""
        if not isinstance(selected_facts, dict) or not selected_facts:
            raise InputValidationError(
                "Pilih minimal satu kriteria kebutuhan atau anggaran sebelum memulai konsultasi."
            )

        cleaned: dict[str, float] = {}
        unknown_codes: list[str] = []
        budget_codes: list[str] = []

        for raw_code, raw_cf in selected_facts.items():
            code = str(raw_code).strip().upper()
            if code not in self.facts:
                unknown_codes.append(code)
                continue

            try:
                cf_val = float(raw_cf)
            except (TypeError, ValueError) as exc:
                raise InputValidationError(
                    f"Nilai keyakinan untuk {code} harus berupa angka."
                ) from exc

            if not 0.0 < cf_val <= 1.0:
                raise InputValidationError(
                    f"Nilai keyakinan untuk {code} harus berada pada rentang (0.0, 1.0]."
                )

            cleaned[code] = round(cf_val, 4)
            if self.facts[code].get("category") == "budget":
                budget_codes.append(code)

        if unknown_codes:
            raise InputValidationError(
                f"Kode kriteria tidak dikenal: {', '.join(sorted(unknown_codes))}."
            )

        if len(budget_codes) > 1:
            raise InputValidationError(
                "Pilih maksimal satu kategori anggaran agar hasil rekomendasi tidak saling bertentangan."
            )

        return cleaned

    @staticmethod
    def _evaluate_rule(
        rule: dict[str, Any], working_memory: dict[str, float]
    ) -> tuple[bool, float, dict[str, float]]:
        """Mengevaluasi premis aturan terhadap working memory saat ini.

        Mengembalikan (terpenuhi, cf_premise, detail_kondisi_terpenuhi).
        Hanya fakta dengan CF > 0 yang dianggap aktif sebagai bukti pendukung premis.
        """
        operator = rule.get("operator", "AND").upper()
        conditions: list[str] = rule["conditions"]

        matched: dict[str, float] = {
            cond: working_memory[cond]
            for cond in conditions
            if cond in working_memory and working_memory[cond] > 0.0
        }

        if operator == "AND":
            if len(matched) != len(conditions):
                return False, 0.0, {}
            cf_premise = min(matched.values())
            return True, cf_premise, matched

        # Operator OR: cukup minimal satu kondisi terpenuhi dengan CF > 0
        if not matched:
            return False, 0.0, {}
        cf_premise = max(matched.values())
        return True, cf_premise, matched

    def infer(self, selected_facts: dict[str, float]) -> dict[str, Any]:
        """Menjalankan Forward Chaining hingga konvergen dan mengembalikan hasil + penjelasan."""
        user_facts = self.validate_inputs(selected_facts)

        # Working memory diinisialisasi dari fakta input pengguna.
        working_memory: dict[str, float] = dict(user_facts)
        # Menyimpan kontribusi tiap aturan per kesimpulan agar tidak terjadi penghitungan ganda.
        contributions: dict[str, dict[str, float]] = {}
        active_rule_records: dict[str, dict[str, Any]] = {}

        iteration = 0
        max_iterations = len(self.rules) + 5

        while iteration < max_iterations:
            iteration += 1
            changed = False

            for rule in self.rules:
                rule_id = rule["id"]
                matched, cf_premise, matched_conditions = self._evaluate_rule(
                    rule, working_memory
                )
                if not matched:
                    continue

                cf_expert = float(rule["cf_expert"])
                cf_rule_result = round(cf_premise * cf_expert, 6)
                conclusion = rule["conclusion"]

                prev_rule_cf = contributions.get(conclusion, {}).get(rule_id)
                if prev_rule_cf is None or abs(prev_rule_cf - cf_rule_result) > 1e-9:
                    contributions.setdefault(conclusion, {})[rule_id] = cf_rule_result
                    changed = True

                    active_rule_records[rule_id] = {
                        "rule_id": rule_id,
                        "iteration": iteration,
                        "stage": rule.get("stage", 1),
                        "operator": rule.get("operator", "AND").upper(),
                        "conditions": [
                            {
                                "code": cond,
                                "name": self._symbol_name(cond),
                                "cf": round(cf_val, 4),
                            }
                            for cond, cf_val in matched_conditions.items()
                        ],
                        "cf_premise": round(cf_premise, 4),
                        "mb": rule.get("mb", 0.0),
                        "md": rule.get("md", 0.0),
                        "cf_expert": round(cf_expert, 4),
                        "cf_rule_result": round(cf_rule_result, 4),
                        "conclusion": conclusion,
                        "conclusion_name": self._symbol_name(conclusion),
                        "explanation": rule.get("explanation", ""),
                    }

                    # Hitung ulang CF gabungan untuk kesimpulan dari semua aturan aktifnya.
                    rule_cfs = list(contributions[conclusion].values())
                    combined_cf = rule_cfs[0]
                    for next_cf in rule_cfs[1:]:
                        combined_cf = combine_cf(combined_cf, next_cf)
                    working_memory[conclusion] = round(combined_cf, 6)

            if not changed:
                break

        return self._build_response(
            user_facts=user_facts,
            working_memory=working_memory,
            contributions=contributions,
            active_rule_records=active_rule_records,
            iterations_run=iteration,
        )

    def _build_response(
        self,
        user_facts: dict[str, float],
        working_memory: dict[str, float],
        contributions: dict[str, dict[str, float]],
        active_rule_records: dict[str, dict[str, Any]],
        iterations_run: int,
    ) -> dict[str, Any]:
        """Menyusun hasil rekomendasi berperingkat beserta jejak Explanation Facility."""
        input_fact_list = [
            {
                "code": code,
                "category": self.facts[code]["category"],
                "name": self.facts[code]["name"],
                "cf_user": cf_val,
            }
            for code, cf_val in user_facts.items()
        ]

        derived_profiles = [
            {
                "code": code,
                "name": meta["name"],
                "description": meta["description"],
                "cf": round(working_memory[code], 4),
                "percentage": round(working_memory[code] * 100, 2),
                "supporting_rules": sorted(contributions.get(code, {}).keys()),
            }
            for code, meta in self.intermediate_facts.items()
            if code in working_memory and working_memory[code] > 0.0
        ]
        derived_profiles.sort(key=lambda item: item["cf"], reverse=True)

        ranked_recommendations: list[dict[str, Any]] = []
        suppressed_recommendations: list[dict[str, Any]] = []

        for rec_code, rec_meta in self.recommendations.items():
            if rec_code not in working_memory:
                continue

            final_cf = round(working_memory[rec_code], 4)
            rule_ids = sorted(contributions.get(rec_code, {}).keys())
            rule_details = [
                active_rule_records[rid]
                for rid in rule_ids
                if rid in active_rule_records
            ]

            entry = {
                "code": rec_code,
                "title": rec_meta["title"],
                "price_range": rec_meta["price_range"],
                "specs": rec_meta["specs"],
                "examples": rec_meta["examples"],
                "summary": rec_meta["summary"],
                "cf": final_cf,
                "percentage": round(final_cf * 100, 2),
                "confidence_label": _classify_confidence(final_cf)
                if final_cf > 0
                else "Tidak Direkomendasikan (Konflik Kriteria)",
                "supporting_rules": [
                    detail for detail in rule_details if detail["cf_rule_result"] > 0
                ],
                "penalizing_rules": [
                    detail for detail in rule_details if detail["cf_rule_result"] < 0
                ],
            }

            if final_cf > 0.0:
                ranked_recommendations.append(entry)
            else:
                suppressed_recommendations.append(entry)

        ranked_recommendations.sort(key=lambda item: item["cf"], reverse=True)
        suppressed_recommendations.sort(key=lambda item: item["cf"])

        # Urutkan jejak aturan berdasarkan stage, iteration, dan rule_id
        fired_rules_trace = sorted(
            active_rule_records.values(),
            key=lambda item: (item["iteration"], item["stage"], item["rule_id"]),
        )

        if ranked_recommendations:
            status = "success"
            message = (
                f"Ditemukan {len(ranked_recommendations)} rekomendasi laptop "
                f"dengan rekomendasi utama: {ranked_recommendations[0]['title']} "
                f"({ranked_recommendations[0]['percentage']}%)."
            )
        else:
            status = "no_match"
            message = (
                "Belum ada kategori laptop yang memenuhi kombinasi kriteria Anda. "
                "Coba lengkapi pilihan anggaran dan minimal satu kebutuhan aktivitas utama."
            )

        return {
            "status": status,
            "message": message,
            "iterations": iterations_run,
            "input_facts": input_fact_list,
            "derived_profiles": derived_profiles,
            "recommendations": ranked_recommendations,
            "suppressed_recommendations": suppressed_recommendations,
            "fired_rules": fired_rules_trace,
        }
