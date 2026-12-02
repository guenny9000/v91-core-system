import unittest

from v91_storage_assessment.storage import (
    CostProfile, Evidence, RecyclingProfile, StorageCandidate,
    ValidationError, export_csv, import_csv, rank_candidates,
)


def evidence(ref="E-1"):
    return Evidence(ref, "Pruefbericht / Rechnung", "2026-12-02")


def eco_candidate(**overrides):
    values = dict(
        candidate_id="STORE-1",
        storage_type="BESTAND_WEITERVERWENDUNG",
        existing_or_previously_disturbed_site=True,
        lifetime_years=20.0,
        annual_delivered_kwh=2000.0,
        degradation_per_year=0.0,
        technical_status="BELEGT",
        technical_evidence=evidence(),
        eco_status="ZULAESSIG",
        eco_review_reference="oekopruefung-1",
        eco_habitats_checked=True,
        eco_species_water_checked=True,
        eco_soil_groundwater_checked=True,
        eco_decommissioning_checked=True,
        costs=CostProfile(
            investment_eur=4000.0, replacement_eur=0.0,
            maintenance_eur=800.0, end_of_life_eur=400.0,
            status="BELEGT", evidence=evidence("C-1"),
        ),
        recycling=RecyclingProfile(
            recoverable_mass_fraction=0.82, status="BELEGT",
            material_scope="Metallanteile, Massebasis",
            process="mechanische Aufbereitung",
            evidence=evidence("R-1"),
        ),
    )
    values.update(overrides)
    return StorageCandidate(**values)


class StorageAssessmentTests(unittest.TestCase):
    def test_energy_cost_and_specific_cost(self):
        item = eco_candidate()
        self.assertEqual(item.lifetime_delivered_energy_kwh(), 40000.0)
        self.assertEqual(item.costs.gross_total_eur(), 5200.0)
        self.assertAlmostEqual(item.cost_per_delivered_kwh(), 0.13)
        self.assertEqual(item.evaluation_group(), "NACHGEWIESEN")

    def test_annual_delivered_energy_is_not_efficiency_multiplied_twice(self):
        item = eco_candidate(round_trip_efficiency=0.8)
        self.assertEqual(item.lifetime_delivered_energy_kwh(), 40000.0)

    def test_unverified_recycling_keeps_candidate_preliminary(self):
        item = eco_candidate(recycling=RecyclingProfile(
            recoverable_mass_fraction=0.9, status="ANNAHME"
        ))
        self.assertEqual(item.evaluation_group(), "VORLAEUFIG")

    def test_recycling_claim_requires_scope_process_and_evidence(self):
        with self.assertRaises(ValidationError):
            RecyclingProfile(recoverable_mass_fraction=1.0, status="BELEGT")

    def test_eco_approval_requires_all_checks(self):
        with self.assertRaises(ValidationError):
            eco_candidate(eco_habitats_checked=False)

    def test_csv_transport_roundtrip_preserves_null_and_nested_evidence(self):
        item = eco_candidate(material_kg=123.5)
        restored = import_csv(export_csv([item]))
        self.assertEqual(len(restored), 1)
        self.assertEqual(restored[0]["candidate_id"], "STORE-1")
        self.assertEqual(restored[0]["recycling"]["recoverable_mass_fraction"], 0.82)
        self.assertIsNone(restored[0]["water_initial_m3"])

    def test_partial_sum_is_never_presented_as_complete(self):
        a = eco_candidate(candidate_id="A", material_kg=10.0)
        b = eco_candidate(candidate_id="B", material_kg=None)
        result = rank_candidates([a, b])
        total = result["totals"]["NACHGEWIESEN"]["material_kg"]
        self.assertIsNone(total["value"])
        self.assertEqual(total["status"], "NICHT_VOLLSTAENDIG")
        self.assertEqual(total["missing_count"], 1)

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValidationError):
            rank_candidates([eco_candidate(), eco_candidate()])

    def test_non_finite_values_rejected(self):
        with self.assertRaises(ValidationError):
            eco_candidate(lifetime_years=float("inf"))


if __name__ == "__main__":
    unittest.main()
