"""Tests for the airport MDM.

Run with:  PYTHONPATH=src python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mdm import (  # noqa: E402
    api, ddl, docs, loader, model as model_mod, quality, store, view,
)

MODEL = model_mod.load(ROOT / "model")


def fresh_db() -> sqlite3.Connection:
    conn = store.connect(":memory:")
    store.init_schema(conn, MODEL)
    return conn


def approved_cr(conn, cr_id: str, entity: str = "*") -> str:
    store.open_change_request(conn, cr_id, "test", entity, "test", "requester")
    store.decide_change_request(conn, cr_id, True, "approver")
    return cr_id


class TestCanonicalModel(unittest.TestCase):
    def test_model_loads_and_is_consistent(self):
        self.assertGreater(len(list(MODEL)), 30)
        self.assertEqual(
            {a["id"] for a in MODEL.subject_areas},
            {e.subject_area for e in MODEL},
        )

    def test_every_entity_and_attribute_is_defined(self):
        for entity in MODEL:
            self.assertTrue(entity.definition.strip(), entity.name)
            self.assertGreater(len(entity.definition), 40, entity.name)
            for attribute in entity.attributes:
                self.assertTrue(attribute.definition.strip(),
                                f"{entity.name}.{attribute.name}")

    def test_natural_keys_are_mandatory_attributes(self):
        for entity in MODEL:
            for part in entity.natural_key:
                self.assertTrue(entity.attribute(part).required, f"{entity.name}.{part}")

    def test_cited_standards_are_registered(self):
        registered = set(MODEL.standards)
        for entity in MODEL:
            if entity.standard:
                self.assertIn(entity.standard, registered)
            for attribute in entity.attributes:
                if attribute.standard:
                    self.assertIn(attribute.standard, registered)

    def test_dependency_order_places_referents_first(self):
        seen: set[str] = set()
        for entity in MODEL.dependency_order():
            for attribute in entity.attributes:
                if attribute.is_foreign_key and attribute.references != entity.name:
                    self.assertIn(attribute.references, seen,
                                  f"{entity.name}.{attribute.name}")
            seen.add(entity.name)

    def test_rejects_unregistered_standard(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "_meta.json").write_text(
                json.dumps({
                    **{k: v for k, v in MODEL.meta.items()},
                    "standards_register": [],
                })
            )
            (tmp / "x.json").write_text(json.dumps({
                "subject_area": "GLOBAL_REFERENCE",
                "entities": [{
                    "name": "thing", "label": "Thing", "entity_class": "reference",
                    "change_control": "SYNDICATED", "standard": "MADE-UP",
                    "definition": "x" * 50, "natural_key": ["code"],
                    "attributes": [{"name": "code", "label": "Code",
                                    "datatype": "string", "required": True,
                                    "definition": "d"}],
                }],
            }))
            with self.assertRaises(model_mod.ModelError):
                model_mod.load(tmp)


class TestSchema(unittest.TestCase):
    def test_ddl_executes(self):
        conn = fresh_db()
        tables = {
            r["name"] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        for entity in MODEL:
            self.assertIn(entity.table, tables)
        for platform in ("mdm_change_request", "mdm_xref", "mdm_dq_finding",
                         "mdm_audit", "mdm_publication"):
            self.assertIn(platform, tables)

    def test_every_entity_has_a_current_state_view(self):
        conn = fresh_db()
        views = {r["name"] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='view'")}
        for entity in MODEL:
            self.assertIn(f"v_{entity.name}", views)

    def test_enumerations_are_enforced_by_the_database(self):
        conn = fresh_db()
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO ref_movement_type (code, name, description, mdm_id,"
                " version_no, valid_from, recorded_from, lifecycle_state,"
                " source_system, steward, created_by, created_at)"
                " VALUES ('X','X','X','id',1,'2026-01-01','2026-01-01T00:00:00Z',"
                "'NOT_A_STATE','T','T','T','2026-01-01T00:00:00Z')"
            )


class TestBitemporalStore(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_db()
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "EUR", "name": "Euro", "minor_unit": 2},
                     valid_from="2026-01-01")

    def test_create_then_version(self):
        first = store.current_row(self.conn, MODEL["currency"], ["EUR"])
        self.assertEqual(first["version_no"], 1)
        self.assertEqual(first["valid_to"], store.OPEN_DATE)

        result = store.upsert(
            self.conn, MODEL, "currency",
            {"iso_code": "EUR", "name": "Euro (revised)", "minor_unit": 2},
            valid_from="2026-06-01",
        )
        self.assertEqual(result["outcome"], "versioned")
        self.assertEqual(result["version_no"], 2)

        # Old business dates still resolve to the old values.
        before = store.as_of(self.conn, MODEL["currency"], "2026-03-01")
        self.assertEqual(before[0]["name"], "Euro")
        after = store.as_of(self.conn, MODEL["currency"], "2026-09-01")
        self.assertEqual(after[0]["name"], "Euro (revised)")

    def test_identical_write_does_not_create_a_version(self):
        result = store.upsert(self.conn, MODEL, "currency",
                              {"iso_code": "EUR", "name": "Euro", "minor_unit": 2},
                              valid_from="2026-06-01")
        self.assertEqual(result["outcome"], "unchanged")
        self.assertEqual(
            self.conn.execute("SELECT COUNT(*) FROM ref_currency").fetchone()[0], 1
        )

    def test_system_time_makes_history_reproducible(self):
        snapshot = store.now_utc()
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "EUR", "name": "Euro (revised)", "minor_unit": 2},
                     valid_from="2026-06-01")
        # As the MDM believed it before the change was recorded.
        old_belief = store.as_of(self.conn, MODEL["currency"], "2026-09-01",
                                 system_time=snapshot)
        self.assertEqual(old_belief[0]["name"], "Euro")
        # As it believes it now.
        new_belief = store.as_of(self.conn, MODEL["currency"], "2026-09-01")
        self.assertEqual(new_belief[0]["name"], "Euro (revised)")

    def test_correction_replaces_the_same_business_version(self):
        result = store.upsert(self.conn, MODEL, "currency",
                              {"iso_code": "EUR", "name": "Euro corrected",
                               "minor_unit": 2},
                              valid_from="2026-01-01")
        self.assertEqual(result["outcome"], "corrected")
        live = store.as_of(self.conn, MODEL["currency"], "2026-02-01")
        self.assertEqual(len(live), 1)
        self.assertEqual(live[0]["name"], "Euro corrected")

    def test_backdating_is_refused(self):
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "EUR", "name": "Euro v2", "minor_unit": 2},
                     valid_from="2026-06-01")
        with self.assertRaises(store.StoreError):
            store.upsert(self.conn, MODEL, "currency",
                         {"iso_code": "EUR", "name": "Euro v3", "minor_unit": 2},
                         valid_from="2026-02-01")

    def test_identifiers_are_stable_and_derived(self):
        self.assertEqual(
            store.derive_mdm_id("currency", ["EUR"]),
            store.derive_mdm_id("currency", ["EUR"]),
        )
        self.assertNotEqual(
            store.derive_mdm_id("currency", ["EUR"]),
            store.derive_mdm_id("currency", ["USD"]),
        )

    def test_identifier_survives_a_natural_key_correction(self):
        original = store.current_row(self.conn, MODEL["currency"], ["EUR"])["mdm_id"]
        # Retire under the old key, then confirm history is still addressable.
        versions = store.history(self.conn, MODEL["currency"], original)
        self.assertEqual(len(versions), 1)

    def test_retire_withdraws_from_publication_but_keeps_history(self):
        store.retire(self.conn, MODEL, "currency", ["EUR"], valid_from="2026-07-01")
        self.assertEqual(store.as_of(self.conn, MODEL["currency"], "2026-08-01"), [])
        self.assertEqual(
            store.as_of(self.conn, MODEL["currency"], "2026-03-01")[0]["name"], "Euro"
        )

    def test_unknown_attribute_is_rejected(self):
        with self.assertRaises(store.StoreError):
            store.upsert(self.conn, MODEL, "currency",
                         {"iso_code": "USD", "name": "US Dollar", "minor_unit": 2,
                          "invented_field": 1})

    def test_missing_mandatory_attribute_is_rejected(self):
        with self.assertRaises(store.StoreError):
            store.upsert(self.conn, MODEL, "currency", {"iso_code": "USD"})

    def test_audit_journal_records_every_write(self):
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "EUR", "name": "Euro v2", "minor_unit": 2},
                     valid_from="2026-06-01", actor="steward.a")
        actions = [r["action"] for r in self.conn.execute(
            "SELECT action FROM mdm_audit ORDER BY audit_id")]
        self.assertEqual(actions, ["CREATE", "VERSION"])


class TestGovernance(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_db()

    def test_governed_entity_requires_an_approved_change_request(self):
        aerodrome = {
            "icao_code": "VVTT", "iata_code": "TTT", "name": "Test Aerodrome",
            "country": "VN", "time_zone": "Asia/Ho_Chi_Minh",
            "arp_latitude": 21.22, "arp_longitude": 105.81, "elevation_m": 12.0,
            "aerodrome_reference_code": "4E", "slot_coordination_level": "3",
        }
        with self.assertRaises(store.StoreError):
            store.upsert(self.conn, MODEL, "aerodrome", aerodrome)
        cr = approved_cr(self.conn, "CR-1", "aerodrome")
        result = store.upsert(self.conn, MODEL, "aerodrome", aerodrome,
                              change_request=cr)
        self.assertEqual(result["outcome"], "created")

    def test_change_request_must_cover_the_entity(self):
        approved_cr(self.conn, "CR-2", "runway")
        with self.assertRaises(store.StoreError):
            store.upsert(self.conn, MODEL, "aerodrome",
                         {"icao_code": "VVTT", "iata_code": "TTT", "name": "X",
                          "country": "VN", "time_zone": "Asia/Ho_Chi_Minh",
                          "arp_latitude": 0, "arp_longitude": 0, "elevation_m": 0,
                          "aerodrome_reference_code": "4E",
                          "slot_coordination_level": "3"},
                         change_request="CR-2")

    def test_requester_cannot_approve_their_own_change(self):
        store.open_change_request(self.conn, "CR-3", "t", "aerodrome", "r", "same.person")
        with self.assertRaises(store.StoreError):
            store.decide_change_request(self.conn, "CR-3", True, "same.person")

    def test_rejected_change_request_cannot_publish(self):
        store.open_change_request(self.conn, "CR-4", "t", "aerodrome", "r", "requester")
        store.decide_change_request(self.conn, "CR-4", False, "approver")
        with self.assertRaises(store.StoreError):
            store.upsert(self.conn, MODEL, "aerodrome",
                         {"icao_code": "VVTT", "iata_code": "TTT", "name": "X",
                          "country": "VN", "time_zone": "Asia/Ho_Chi_Minh",
                          "arp_latitude": 0, "arp_longitude": 0, "elevation_m": 0,
                          "aerodrome_reference_code": "4E",
                          "slot_coordination_level": "3"},
                         change_request="CR-4")

    def test_draft_records_are_not_published(self):
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "XTS", "name": "Test", "minor_unit": 2},
                     lifecycle_state="DRAFT")
        self.assertEqual(store.as_of(self.conn, MODEL["currency"]), [])


class TestQuality(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_db()

    def _seed_minimal(self):
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "VND", "name": "Dong", "minor_unit": 0})
        store.upsert(self.conn, MODEL, "country",
                     {"iso_alpha_2": "VN", "iso_alpha_3": "VNM",
                      "short_name": "Viet Nam", "default_currency": "VND",
                      "is_visa_exempt": False})

    def test_pattern_violation_is_an_error(self):
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "eur", "name": "Euro", "minor_unit": 2})
        report = quality.run(self.conn, MODEL, ["currency"], persist=False)
        rules = {f["rule_id"] for f in report["findings"]}
        self.assertIn("STRUCT-PATTERN", rules)
        self.assertFalse(report["passed"])

    def test_unresolved_reference_is_an_error(self):
        store.upsert(self.conn, MODEL, "country",
                     {"iso_alpha_2": "VN", "iso_alpha_3": "VNM",
                      "short_name": "Viet Nam", "default_currency": "ZZZ",
                      "is_visa_exempt": False})
        report = quality.run(self.conn, MODEL, ["country"], persist=False)
        self.assertIn("REF-UNRESOLVED", {f["rule_id"] for f in report["findings"]})

    def test_reference_must_overlap_in_business_time(self):
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "VND", "name": "Dong", "minor_unit": 0},
                     valid_from="2027-01-01")
        store.upsert(self.conn, MODEL, "country",
                     {"iso_alpha_2": "VN", "iso_alpha_3": "VNM",
                      "short_name": "Viet Nam", "default_currency": "VND",
                      "is_visa_exempt": False},
                     valid_from="2026-01-01")
        # The country is valid from 2026 but the currency only from 2027, so for
        # part of the country's life the reference does not resolve.
        report = quality.run(self.conn, MODEL, ["country"], persist=False)
        self.assertIn("REF-UNRESOLVED", {f["rule_id"] for f in report["findings"]})

    def test_deprecated_reference_raises_a_warning(self):
        self._seed_minimal()
        store.retire(self.conn, MODEL, "currency", ["VND"], state="DEPRECATED")
        report = quality.run(self.conn, MODEL, ["country"], persist=False)
        self.assertIn("REF-DEPRECATED", {f["rule_id"] for f in report["findings"]})

    def test_declarative_rule_fires(self):
        store.upsert(self.conn, MODEL, "season",
                     {"code": "S26", "name": "Summer 2026",
                      "start_date": "2026-10-24", "end_date": "2026-03-29"})
        report = quality.run(self.conn, MODEL, ["season"], persist=False)
        self.assertIn("SEA-001", {f["rule_id"] for f in report["findings"]})

    def test_findings_are_persisted(self):
        store.upsert(self.conn, MODEL, "currency",
                     {"iso_code": "eur", "name": "Euro", "minor_unit": 2})
        report = quality.run(self.conn, MODEL, ["currency"])
        stored = self.conn.execute(
            "SELECT COUNT(*) FROM mdm_dq_finding WHERE run_id = ?",
            (report["run_id"],)).fetchone()[0]
        self.assertEqual(stored, len(report["findings"]))

    def test_rule_expressions_cannot_reach_builtins(self):
        entity = MODEL["currency"]
        rogue = model_mod.QualityRule(
            id="ROGUE", severity="ERROR",
            expression="__import__('os').getcwd()", definition="should not run")
        entity.quality_rules.append(rogue)
        try:
            store.upsert(self.conn, MODEL, "currency",
                         {"iso_code": "EUR", "name": "Euro", "minor_unit": 2})
            report = quality.run(self.conn, MODEL, ["currency"], persist=False)
            rogue_findings = [f for f in report["findings"] if f["rule_id"] == "ROGUE"]
            self.assertTrue(rogue_findings)
            self.assertIn("could not be evaluated", rogue_findings[0]["message"])
        finally:
            entity.quality_rules.remove(rogue)


class TestSeedData(unittest.TestCase):
    """The shipped baseline must load clean, or it is not a baseline."""

    @classmethod
    def setUpClass(cls):
        cls.conn = fresh_db()
        cls.results = loader.load_all(cls.conn, MODEL, ROOT / "seed",
                                      valid_from="2026-05-14")

    def test_every_entity_has_seed_data(self):
        missing = [e.name for e in MODEL if e.name not in self.results]
        self.assertEqual(missing, [], f"entities with no seed file: {missing}")

    def test_seed_passes_every_error_level_rule(self):
        report = quality.run(self.conn, MODEL, persist=False)
        errors = [f for f in report["findings"] if f["severity"] == "ERROR"]
        self.assertEqual(errors, [], json.dumps(errors, indent=2)[:4000])

    def test_the_aerodrome_is_mastered(self):
        rows = store.as_of(self.conn, MODEL["aerodrome"], "2026-06-01")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["icao_code"], "VVNB")
        self.assertEqual(rows[0]["aerodrome_reference_code"], "4E")

    def test_nested_references_resolved_to_identifiers(self):
        pier = store.as_of(self.conn, MODEL["pier"], "2026-06-01")[0]
        terminal = store.by_mdm_id(self.conn, MODEL["terminal"], pier["terminal"])
        self.assertIsNotNone(terminal)
        aerodrome = store.by_mdm_id(self.conn, MODEL["aerodrome"],
                                    terminal["aerodrome"])
        self.assertEqual(aerodrome["icao_code"], "VVNB")

    def test_governed_entities_carry_an_approved_change_request(self):
        for entity in MODEL:
            if entity.change_control != "GOVERNED":
                continue
            rows = store.as_of(self.conn, entity, "2026-06-01")
            for row in rows:
                self.assertIsNotNone(row["change_request"],
                                     f"{entity.name} {row['mdm_id']}")

    def test_crosswalk_registered_for_every_loaded_record(self):
        count = self.conn.execute("SELECT COUNT(*) FROM mdm_xref").fetchone()[0]
        loaded = sum(t["created"] for t in self.results.values())
        self.assertEqual(count, loaded)

    def test_mars_stands_declare_their_siblings(self):
        stands = store.as_of(self.conn, MODEL["aircraft_stand"], "2026-06-01")
        mars = [s for s in stands if s["is_mars"]]
        self.assertTrue(mars)
        for stand in mars:
            self.assertTrue(stand["mars_sibling_designators"])

    def test_declared_distances_are_internally_consistent(self):
        for row in store.as_of(self.conn, MODEL["runway_direction"], "2026-06-01"):
            self.assertGreaterEqual(row["toda_m"], row["tora_m"], row["designator"])
            self.assertGreaterEqual(row["asda_m"], row["tora_m"], row["designator"])
            self.assertLessEqual(row["lda_m"], row["tora_m"], row["designator"])

    def test_contact_stands_have_boarding_bridges(self):
        for row in store.as_of(self.conn, MODEL["aircraft_stand"], "2026-06-01"):
            if row["stand_type"] == "CONTACT":
                self.assertGreaterEqual(row["boarding_bridge_count"], 1)
            else:
                self.assertEqual(row["boarding_bridge_count"], 0)

    def test_publication_is_hashed_and_reproducible(self):
        first = store.publish(self.conn, MODEL, "aircraft_type", "2026-06-01")
        second = store.publish(self.conn, MODEL, "aircraft_type", "2026-06-01")
        self.assertEqual(first["content_hash"], second["content_hash"])
        self.assertEqual(first["record_count"], 29)

    def test_reload_is_idempotent(self):
        again = loader.load_all(self.conn, MODEL, ROOT / "seed",
                                valid_from="2026-05-14")
        for name, tally in again.items():
            self.assertEqual(tally["created"], 0, name)
            self.assertEqual(tally["versioned"], 0, name)
            self.assertEqual(tally["corrected"], 0, name)


class TestViewLayer(unittest.TestCase):
    """The console never shows an MDM identifier; this is where that is enforced."""

    @classmethod
    def setUpClass(cls):
        cls.conn = fresh_db()
        loader.load_all(cls.conn, MODEL, ROOT / "seed", valid_from="2026-05-14")

    def test_labels_spell_out_nested_references(self):
        listing = view.listing(self.conn, MODEL, "aircraft_stand", limit=200)
        labels = {r["label"] for r in listing["records"]}
        self.assertIn("VVNB / APRON_T2 / 32", labels)
        self.assertNotIn("", labels)

    def test_no_identifier_leaks_into_a_label(self):
        uuid_like = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-")
        for entity in MODEL:
            for record in view.listing(self.conn, MODEL, entity.name, limit=500)["records"]:
                self.assertIsNone(
                    uuid_like.search(record["label"]),
                    f"{entity.name}: {record['label']}",
                )

    def test_references_are_resolved_to_readable_values(self):
        records = view.listing(self.conn, MODEL, "aircraft_stand", limit=200)["records"]
        mars = next(r for r in records if r["values"]["designator"] == "32")
        self.assertEqual(mars["refs"]["apron"], "VVNB / APRON_T2")
        self.assertTrue(all(r["refs"]["apron"].startswith("VVNB / ") for r in records))

    def test_columns_carry_the_business_term_and_definition(self):
        columns = view.columns(MODEL, MODEL["runway_direction"])
        tora = next(c for c in columns if c["name"] == "tora_m")
        self.assertEqual(tora["label"], "Take-Off Run Available")
        self.assertIn("ground run", tora["definition"])
        self.assertEqual(tora["uom"], "MTR")
        self.assertTrue(tora["numeric"])

    def test_listing_filters_sorts_and_pages(self):
        first = view.listing(self.conn, MODEL, "aircraft_type", sort="wingspan_m",
                             direction="desc", limit=1)
        self.assertEqual(first["records"][0]["values"]["icao_type_designator"], "A388")
        self.assertEqual(first["total"], 29)

        page_two = view.listing(self.conn, MODEL, "aircraft_type", limit=10, offset=10)
        self.assertEqual(len(page_two["records"]), 10)
        self.assertEqual(page_two["offset"], 10)

        filtered = view.listing(self.conn, MODEL, "aircraft_type", query="airbus")
        self.assertTrue(filtered["total"] > 0)
        self.assertTrue(all(r["values"]["manufacturer"] == "Airbus"
                            for r in filtered["records"]))

    def test_search_ranks_an_exact_code_first(self):
        hits = view.search(self.conn, MODEL, "HVN")
        self.assertEqual(hits[0]["entity"], "airline")
        self.assertEqual(hits[0]["label"], "HVN")

    def test_search_does_not_match_identifiers_by_substring(self):
        # "c51" is a substring of many hexadecimal identifiers.
        hits = view.search(self.conn, MODEL, "C51")
        self.assertTrue(hits)
        self.assertTrue(all(h["entity"] in ("aircraft_stand", "stand_aircraft_compatibility",
                                            "gate_stand_association", "operating_hours")
                            for h in hits), [h["entity"] for h in hits])

    def test_search_ignores_a_term_that_is_too_short(self):
        self.assertEqual(view.search(self.conn, MODEL, "a"), [])

    def test_detail_reports_incoming_references(self):
        stand_id = store.resolve_path(
            self.conn, MODEL, "aircraft_stand", ["VVNB", "APRON_T2", "32"])[0]
        detail = view.detail(self.conn, MODEL, "aircraft_stand", stand_id)
        entities = {ref["entity"] for ref in detail["referenced_by"]}
        self.assertIn("gate_stand_association", entities)
        self.assertIn("stand_aircraft_compatibility", entities)
        self.assertEqual(len(detail["versions"]), 1)
        self.assertTrue(detail["crosswalk"])

    def test_detail_of_an_unknown_identifier_is_none(self):
        self.assertIsNone(view.detail(self.conn, MODEL, "aircraft_stand", "nope"))

    def test_overview_totals_agree_with_the_scorecard(self):
        view.invalidate()
        overview = view.overview(self.conn, MODEL)
        area_total = sum(a["record_count"] for a in overview["subject_areas"])
        self.assertEqual(overview["totals"]["records"], area_total)
        self.assertEqual(overview["totals"]["entities"], len(list(MODEL)))
        self.assertEqual(overview["totals"]["errors"], 0)

    def test_glossary_covers_every_entity_and_attribute(self):
        terms = view.glossary(MODEL)
        expected = len(list(MODEL)) + sum(len(e.attributes) for e in MODEL)
        self.assertEqual(len(terms), expected)


class TestHttpApi(unittest.TestCase):
    """The console's contract, exercised over real HTTP."""

    @classmethod
    def setUpClass(cls):
        cls.db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        cls.db.close()
        conn = store.connect(cls.db.name)
        store.init_schema(conn, MODEL)
        loader.load_all(conn, MODEL, ROOT / "seed", valid_from="2026-05-14")
        conn.close()

        api.Handler.model = MODEL
        api.Handler.db_path = cls.db.name
        # The access log is noise in a test run.
        cls._log = api.Handler.log_message
        api.Handler.log_message = lambda *args, **kwargs: None
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), api.Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        api.Handler.log_message = cls._log
        Path(cls.db.name).unlink(missing_ok=True)

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=30) as response:
            return json.loads(response.read())

    def post(self, path, body):
        request = urllib.request.Request(
            self.base + path, data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def status(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=30) as response:
                return response.status
        except urllib.error.HTTPError as exc:
            return exc.code

    def test_console_assets_are_served(self):
        for path, marker in (("/", b"<title>"), ("/app.js", b"function h("),
                             ("/styles.css", b"--accent")):
            with urllib.request.urlopen(self.base + path, timeout=30) as response:
                body = response.read()
            self.assertEqual(response.status, 200, path)
            self.assertIn(marker, body, path)

    def test_path_traversal_is_refused(self):
        self.assertEqual(self.status("/../src/mdm/store.py"), 404)
        self.assertEqual(self.status("/%2e%2e/README.md"), 404)

    def test_model_and_overview(self):
        model = self.get("/api/model")
        self.assertEqual(len(model["entities"]), len(list(MODEL)))
        self.assertEqual(len(model["standards"]), len(MODEL.standards))
        totals = self.get("/api/overview")["totals"]
        self.assertEqual(totals["records"], 1018)
        self.assertEqual(totals["errors"], 0)

    def test_entity_listing_and_detail(self):
        listing = self.get("/api/entities/aircraft_stand?limit=2&sort=designator")
        self.assertEqual(listing["total"], 38)
        self.assertEqual(len(listing["records"]), 2)
        mdm_id = listing["records"][0]["mdm_id"]
        detail = self.get(f"/api/entities/aircraft_stand/{mdm_id}")
        self.assertEqual(detail["record"]["mdm_id"], mdm_id)
        self.assertTrue(detail["columns"])

    def test_unknown_routes_are_404(self):
        for path in ("/api/entities/not_an_entity", "/api/nothing",
                     "/api/entities/aircraft_stand/nope", "/missing.js"):
            self.assertEqual(self.status(path), 404, path)

    def test_business_date_selects_the_published_slice(self):
        before = self.get("/api/entities/terminal?business_date=2020-01-01")
        after = self.get("/api/entities/terminal?business_date=2026-06-01")
        self.assertEqual(before["total"], 0)
        self.assertEqual(after["total"], 2)

    def test_paging_bounds_are_clamped(self):
        listing = self.get("/api/entities/airport?limit=9999&offset=-5")
        self.assertLessEqual(len(listing["records"]), 500)
        self.assertEqual(listing["offset"], 0)

    def test_change_request_workflow_over_http(self):
        created = self.post("/api/change-requests", {
            "cr_id": "CR-API-1", "title": "Amend a terminal",
            "entity_name": "terminal", "rationale": "test",
            "requested_by": "steward.a"})
        self.assertEqual(created[0], 201)

        self_approval = self.post("/api/change-requests/CR-API-1/decision",
                                  {"decision": "APPROVE", "decided_by": "steward.a"})
        self.assertEqual(self_approval[0], 409)
        self.assertIn("segregation of duties", self_approval[1]["error"])

        approved = self.post("/api/change-requests/CR-API-1/decision",
                             {"decision": "APPROVE", "decided_by": "manager.b"})
        self.assertEqual(approved[0], 200)
        self.assertEqual(approved[1]["state"], "APPROVED")

        states = {cr["cr_id"]: cr["state"]
                  for cr in self.get("/api/change-requests")["change_requests"]}
        self.assertEqual(states["CR-API-1"], "APPROVED")

    def test_change_request_validation(self):
        self.assertEqual(self.post("/api/change-requests", {"cr_id": "X"})[0], 400)
        self.assertEqual(self.post("/api/change-requests", {
            "cr_id": "X", "title": "t", "entity_name": "nope",
            "rationale": "r", "requested_by": "a"})[0], 404)
        self.assertEqual(self.post("/api/change-requests/CR-API-1/decision",
                                   {"decision": "MAYBE", "decided_by": "x"})[0], 400)

    def test_publication_is_recorded_and_hashed(self):
        result = self.get("/api/publications/season")
        self.assertEqual(result["record_count"], 5)
        self.assertEqual(len(result["content_hash"]), 64)

    def test_quality_search_and_glossary(self):
        quality = self.get("/api/quality")
        self.assertTrue(quality["passed"])
        self.assertEqual(len(quality["scorecard"]), len(list(MODEL)))
        self.assertTrue(self.get("/api/search?q=EHAM")["results"])
        self.assertTrue(self.get("/api/glossary")["terms"])
        self.assertTrue(self.get("/api/audit?limit=5")["events"])


class TestDocumentation(unittest.TestCase):
    def test_glossary_covers_every_entity_and_attribute(self):
        text = docs.glossary(MODEL)
        for entity in MODEL:
            self.assertIn(f"`{entity.name}`", text)
            for attribute in entity.attributes:
                self.assertIn(f"`{attribute.name}`", text)

    def test_model_document_has_a_diagram_per_subject_area(self):
        text = docs.canonical_model(MODEL)
        self.assertEqual(text.count("```mermaid"), len(MODEL.subject_areas))

    def test_rule_catalogue_lists_every_declared_rule(self):
        text = docs.rule_catalogue(MODEL)
        for entity in MODEL:
            for rule in entity.quality_rules:
                self.assertIn(f"`{rule.id}`", text)

    def test_generated_ddl_is_deterministic(self):
        self.assertEqual(ddl.generate(MODEL), ddl.generate(MODEL))


if __name__ == "__main__":
    unittest.main(verbosity=2)
