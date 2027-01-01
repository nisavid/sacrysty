#!/usr/bin/env python3
"""Explicit inert-data tests at the approved record-validator boundary."""

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

MODULE_PATH = Path(__file__).with_name("check-certificate-case-evidence.py")
SPEC = importlib.util.spec_from_file_location("certificate_case_evidence", MODULE_PATH)
evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence)

ROOT = MODULE_PATH.parent.parent
FIXTURE = ROOT / "fixtures/certificate-case-evidence/inert-bundle-v1.json"
SCHEMAS = ROOT / "conformance/certificate-case-builder/schemas"
RECORDS = {"specification": 0, "inspection": 1, "diagnostic": 2, "result": 3, "provenance": 4}


def inert_sources():
    """Return fresh, independently mutable copies of the bundle and schemas."""
    return evidence.load_record(FIXTURE.read_bytes()), evidence.load_schemas(SCHEMAS)


def body(bundle, family):
    return bundle["records"][RECORDS[family]]["record"]["body"]


def body_schema(schemas, family):
    return schemas[family]["properties"]["body"]["properties"]


def allow_changed_constants(bundle, schemas, family, *members):
    """Move the schema constants along with the record, so it stays locally valid."""
    for member in members:
        body_schema(schemas, family)[member] = {"const": copy.deepcopy(body(bundle, family)[member])}


def rehash(bundle):
    """Recompute every backward reference, so no stale digest can reject first."""
    frozen = {}

    def update(value):
        if type(value) is dict:
            if set(value) == {"identity", "family", "bytes", "sha256"}:
                value.update(frozen[value["identity"]])
            else:
                for item in value.values():
                    update(item)
        elif type(value) is list:
            for item in value:
                update(item)

    def freeze(identity, data):
        frozen[identity] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    for entry in bundle["sources"]:
        freeze(entry["identity"], entry["content_utf8"].encode("utf-8"))
    for entry in bundle["records"]:
        update(entry["record"]["body"])
        freeze(entry["identity"], evidence.canonical_bytes(entry["record"]))


def identifier(error):
    return str(error).split(":", 1)[0]


class RecordTests(unittest.TestCase):
    def bundle_and_validator(self):
        root = MODULE_PATH.parent.parent
        bundle = evidence.load_record((root / "fixtures/certificate-case-evidence/inert-bundle-v1.json").read_bytes())
        validator = evidence.EvidenceValidator(evidence.load_schemas(root / "conformance/certificate-case-builder/schemas"))
        return bundle, validator

    def test_duplicate_members_are_rejected_before_validation(self):
        with self.assertRaises(evidence.EvidenceError):
            evidence.load_record(b'{"schema":"first","schema":"second"}')

    def test_canonical_bytes_have_one_exact_representation(self):
        self.assertEqual(evidence.canonical_bytes({"z": 2, "a": "é"}),
                         b'{"a":"\\u00e9","z":2}\n')

    def test_inert_six_case_bundle_validates_without_material(self):
        bundle, validator = self.bundle_and_validator()
        self.assertEqual(validator.validate_bundle(bundle), 6)

    def test_reference_byte_length_must_match_the_earlier_body(self):
        bundle, validator = self.bundle_and_validator()
        bundle["records"][1]["record"]["body"]["specification"]["bytes"] += 1
        with self.assertRaisesRegex(evidence.EvidenceError, "reference bytes"):
            validator.validate_bundle(bundle)

    def test_diagnostic_span_cannot_extend_beyond_authored_utf8(self):
        bundle, validator = self.bundle_and_validator()
        sample = bundle["records"][2]["record"]["body"]["samples"][0]
        sample["spans"][0]["end"] = 999
        with self.assertRaisesRegex(evidence.EvidenceError, "span"):
            validator.validate_bundle(bundle)

    def test_provenance_classification_must_match_the_referenced_family(self):
        bundle, validator = self.bundle_and_validator()
        bundle["records"][4]["record"]["body"]["entries"][0]["classification"] = "inert-source-proposal"
        with self.assertRaisesRegex(evidence.EvidenceError, "classification"):
            validator.validate_bundle(bundle)

    def test_admission_cannot_skip_evidence_review_in_the_inert_lifecycle(self):
        bundle, validator = self.bundle_and_validator()
        prior = bundle["records"][-1]
        data = evidence.canonical_bytes(prior["record"])
        next_record = copy.deepcopy(prior["record"])
        next_record["body"]["stage"] = "admission"
        next_record["body"]["predecessors"] = [{"identity": prior["identity"],
            "family": "lifecycle", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}]
        bundle["records"].append({"identity": "premature-admission", "record": next_record})
        with self.assertRaisesRegex(evidence.EvidenceError, "lifecycle predecessor"):
            validator.validate_bundle(bundle)

    def test_public_payload_bytes_cannot_be_replaced_by_an_inert_claim(self):
        bundle, validator = self.bundle_and_validator()
        bundle["sources"][0]["content_utf8"] = "X" + bundle["sources"][0]["content_utf8"][1:]
        with self.assertRaisesRegex(evidence.EvidenceError, "payload"):
            validator.validate_bundle(bundle)

    def test_canonical_record_numbers_exclude_floats(self):
        with self.assertRaises(evidence.EvidenceError):
            evidence.canonical_bytes({"sample": 1.5})

    def test_schema_identity_cannot_disagree_with_its_versioned_family(self):
        bundle, validator = self.bundle_and_validator()
        schemas = copy.deepcopy(validator.schemas)
        schemas["diagnostic"]["$id"] = "io.example.other/v1"
        with self.assertRaisesRegex(evidence.EvidenceError, "schema identity"):
            evidence.EvidenceValidator(schemas)

    def test_provenance_alias_cannot_be_reused_as_a_later_artifact(self):
        bundle, validator = self.bundle_and_validator()
        bundle["records"][4]["record"]["body"]["entries"][0]["aliases"] = ["implementation-packet"]
        with self.assertRaisesRegex(evidence.EvidenceError, "alias"):
            validator.validate_bundle(bundle)

    def test_wire_parser_rejects_ambiguous_numbers_and_unicode(self):
        for raw in (b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1.0}',
                    b'{"x":9007199254740992}', b'{"x":"\\ud800"}', b'\xff',
                    b'{"nested":{"x":1,"x":2}}', b'{"x":1} trailing'):
            with self.subTest(raw=raw), self.assertRaises(evidence.EvidenceError):
                evidence.load_record(raw)

    def test_canonical_bytes_round_trip_valid_unicode_without_normalization(self):
        value = {"composed": "é", "decomposed": "e\u0301", "negative": -1, "flag": True}
        self.assertEqual(evidence.load_record(evidence.canonical_bytes(value)), value)

    def test_every_family_is_closed_and_requires_the_inert_marker(self):
        bundle, validator = self.bundle_and_validator()
        for entry in bundle["records"]:
            for action in ("extra", "missing", "measured", "version"):
                record = copy.deepcopy(entry["record"])
                if action == "extra":
                    record["body"]["unrecognized"] = "value"
                elif action == "missing":
                    del record["body"][next(iter(record["body"]))]
                elif action == "measured":
                    record["evidence_class"] = "observed-verification"
                else:
                    record["schema"] = record["schema"].replace("/v1", "/v2")
                with self.subTest(family=entry["identity"], action=action), self.assertRaises(evidence.EvidenceError):
                    validator.validate_document(record)

    def test_fixed_plan_rejects_contract_changes(self):
        bundle, validator = self.bundle_and_validator()
        changes = [("times", "T", "2026-09-11T00:00:00Z"),
                   ("verifier", "not_after", "20260910"),
                   ("verifier", "signing_capability_subject", "primary"),
                   ("construction", "signature_form", {"kind": "detached"}),
                   ("construction", "common_control_lifetimes", {}),
                   ("construction", "hash_algorithm", "SHA512"),
                   ("construction", "user_ids", 1),
                   ("payload", "bytes", 45)]
        for parent, key, value in changes:
            record = copy.deepcopy(bundle["records"][0]["record"])
            record["body"][parent][key] = value
            with self.subTest(parent=parent, key=key), self.assertRaises(evidence.EvidenceError):
                validator.validate_document(record)
        for group, key, value in (("signature_form", "kind", "inline"),
                                  ("signature_form", "data_mode", "text"),
                                  ("signature_form", "signer_role", "primary"),
                                  ("signature_form", "hash_algorithm", "SHA256"),
                                  ("status_policy", "hard_revocation_reason", "KeyRetired"),
                                  ("status_policy", "re_legitimation", True),
                                  ("status_policy", "status_material", "external")):
            record = copy.deepcopy(bundle["records"][0]["record"])
            record["body"]["construction"][group][key] = value
            with self.subTest(group=group, key=key), self.assertRaises(evidence.EvidenceError):
                validator.validate_document(record)
        record = copy.deepcopy(bundle["records"][0]["record"])
        record["body"]["cases"].reverse()
        with self.assertRaises(evidence.EvidenceError):
            validator.validate_document(record)

    def test_packet_plan_rejects_wrong_role_time_algorithm_and_isolation(self):
        bundle, validator = self.bundle_and_validator()
        for key, value in (("issuer", "subkey"), ("target", "subkey"),
                           ("created_at", "2026-09-06T00:00:00Z"),
                           ("added_packet_count", 2), ("reason", "KeyRetired"),
                           ("capability", "sign")):
            record = copy.deepcopy(bundle["records"][1]["record"])
            record["body"]["cases"][2]["delta"][key] = value
            with self.subTest(key=key), self.assertRaises(evidence.EvidenceError):
                validator.validate_document(record)
        for key, value in (("actual_signer_role", "primary"),
                           ("embedded_primary_key_binding", "absent"),
                           ("common_inputs", ["payload"]),
                           ("independent_other_subject", "revoked")):
            record = copy.deepcopy(bundle["records"][1]["record"])
            record["body"]["cases"][1][key] = value
            with self.subTest(key=key), self.assertRaises(evidence.EvidenceError):
                validator.validate_document(record)

    def test_reference_digest_and_family_and_forward_targets_are_rejected(self):
        for field, value in (("sha256", "0" * 64), ("family", "inspection"),
                             ("identity", "result"), ("identity", "inspection"),
                             ("identity", "../private"), ("sha256", "A" * 64),
                             ("sha256", "0" * 64 + "\n"), ("bytes", True)):
            bundle, validator = self.bundle_and_validator()
            bundle["records"][1]["record"]["body"]["specification"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(evidence.EvidenceError):
                validator.validate_bundle(bundle)

    def test_diagnostic_ranges_and_counts_are_joined_to_the_fixed_order(self):
        for action in ("reversed", "overlap", "wrong-count", "duplicate-case", "negative", "empty"):
            bundle, validator = self.bundle_and_validator()
            body = bundle["records"][2]["record"]["body"]
            if action == "reversed":
                body["samples"].reverse()
            elif action == "overlap":
                body["samples"][0]["spans"].append({"start": 3, "end": 7, "label": "inert-marker"})
            elif action == "wrong-count":
                body["samples"][0]["good"] = 0
            elif action == "duplicate-case":
                body["samples"][1]["case_id"] = body["samples"][0]["case_id"]
            elif action == "negative":
                body["samples"][0]["spans"][0]["start"] = -1
            else:
                body["samples"][0]["spans"][0]["end"] = 0
            with self.subTest(action=action), self.assertRaises(evidence.EvidenceError):
                validator.validate_bundle(bundle)

    def test_provenance_rejects_omissions_duplicates_and_colliding_aliases(self):
        for action in ("omission", "duplicate", "role", "alias"):
            bundle, validator = self.bundle_and_validator()
            entries = bundle["records"][4]["record"]["body"]["entries"]
            if action == "omission":
                entries.pop()
            elif action == "duplicate":
                entries.append(copy.deepcopy(entries[0]))
            elif action == "role":
                entries[0]["roles"] = ["payload", "payload"]
            else:
                entries[0]["aliases"] = ["result"]
            with self.subTest(action=action), self.assertRaises(evidence.EvidenceError):
                validator.validate_bundle(bundle)

    def test_complete_inert_lifecycle_is_backward_but_accepts_no_authority(self):
        bundle, validator = self.bundle_and_validator()
        for stage in ("review", "acceptance", "consumption", "authority", "execution-delivery",
                      "post-exit-delivery", "genesis-completion", "evidence-review", "admission", "publication"):
            previous = bundle["records"][-1]
            data = evidence.canonical_bytes(previous["record"])
            record = copy.deepcopy(previous["record"])
            record["body"]["stage"] = stage
            record["body"]["predecessors"] = [{"identity": previous["identity"], "family": "lifecycle",
                "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}]
            bundle["records"].append({"identity": stage, "record": record})
        self.assertEqual(validator.validate_bundle(bundle), 16)
        bundle["records"][-1]["record"]["body"]["decision"] = "accepted"
        with self.assertRaises(evidence.EvidenceError):
            validator.validate_bundle(bundle)

    def test_lifecycle_stages_and_artifact_identities_cannot_be_replaced(self):
        bundle, validator = self.bundle_and_validator()
        duplicate = copy.deepcopy(bundle["records"][-1])
        duplicate["identity"] = "replacement"
        bundle["records"].append(duplicate)
        with self.assertRaisesRegex(evidence.EvidenceError, "replace"):
            validator.validate_bundle(bundle)
        bundle, validator = self.bundle_and_validator()
        bundle["records"].append(copy.deepcopy(bundle["records"][-1]))
        with self.assertRaises(evidence.EvidenceError):
            validator.validate_bundle(bundle)

    def test_empty_or_incomplete_bundle_cannot_pass(self):
        bundle, validator = self.bundle_and_validator()
        bundle["records"] = []
        with self.assertRaises(evidence.EvidenceError):
            validator.validate_bundle(bundle)

    def test_oversized_integer_has_a_record_error_without_a_python_conversion_error(self):
        raw = b'{"integer":' + b'1' * 5000 + b'}'
        with self.assertRaises(evidence.EvidenceError):
            evidence.load_record(raw)


class TimeEquationTests(unittest.TestCase):
    """The checker derives the time plan, even where changed constants agree."""

    def assert_equation_rejects(self, equation, change):
        bundle, schemas = inert_sources()
        change(body(bundle, "specification"))
        allow_changed_constants(bundle, schemas, "specification",
                                "times", "expiry_seconds_from_C", "construction", "verifier")
        rehash(bundle)
        with self.assertRaises(evidence.EvidenceError) as caught:
            evidence.EvidenceValidator(schemas).validate_bundle(bundle)
        self.assertEqual(str(caught.exception), "specification time equation differs: " + equation)

    def test_order_and_duration_equations(self):
        for equation, times in (
                ("C < U < E", {"U": "2026-09-01T00:00:00Z"}),
                ("C < U < E", {"U": "2026-09-05T00:00:00Z"}),
                ("E = R", {"R": "2026-09-05T00:00:01Z"}),
                ("R < S < T < L", {"S": "2026-09-05T00:00:00Z"}),
                ("R < S < T < L", {"T": "2026-09-06T00:00:00Z"}),
                ("R < S < T < L", {"L": "2026-09-10T00:00:00Z"}),
                ("E - C = 345600 seconds", {"E": "2026-09-05T00:00:01Z", "R": "2026-09-05T00:00:01Z"}),
                ("L - C = 1641600 seconds", {"L": "2026-09-20T00:00:01Z"})):
            with self.subTest(equation=equation, times=times):
                self.assert_equation_rejects(equation, lambda plan: plan["times"].update(times))

    def test_recorded_durations_equal_the_derived_ones(self):
        for name in ("E", "L"):
            def change(plan):
                plan["expiry_seconds_from_C"][name] += 1
            with self.subTest(name=name):
                self.assert_equation_rejects(f"expiry_seconds_from_C.{name} = {name} - C", change)

    def test_construction_times_equal_the_plan(self):
        later = "2026-09-07T00:00:00Z"
        cases = [(("created_at",), later, "created_at = C"),
                 (("signature_form", "created_at"), later, "signature_form.created_at = S"),
                 (("signature_form", "expires_at"), later, "signature_form.expires_at = null")]
        for control in ("primary_direct_key", "subkey_binding"):
            prefix = f"common_control_lifetimes.{control}"
            cases += [(("common_control_lifetimes", control, "created_at"), later, f"{prefix}.created_at = C"),
                      (("common_control_lifetimes", control, "expires_at"), later, f"{prefix}.expires_at = L"),
                      (("common_control_lifetimes", control, "duration_seconds_from_C"), 1641601,
                       f"{prefix}.duration_seconds_from_C = L - C")]
        for path, value, equation in cases:
            def change(plan):
                target = plan["construction"]
                for name in path[:-1]:
                    target = target[name]
                target[path[-1]] = value
            with self.subTest(equation=equation):
                self.assert_equation_rejects("construction." + equation, change)

    def test_verifier_times_equal_the_plan(self):
        for name, value, equation in (
                ("signature_liveness_at", "2026-09-10T00:00:01Z", "signature_liveness_at = T"),
                ("time", "20260911", "time = T as a date"),
                ("policy_as_of", "20260911", "policy_as_of = T as a date"),
                ("not_before", "20260901", "not_before = null"),
                ("not_after", "20260910", "not_after = null")):
            with self.subTest(name=name):
                self.assert_equation_rejects("verifier." + equation,
                                             lambda plan: plan["verifier"].update({name: value}))

    def test_an_instant_has_one_exact_spelling(self):
        for value in ("2026-9-01T00:00:00Z", "2026-09-01T00:00:00+00:00", "2026-02-30T00:00:00Z", None):
            bundle, schemas = inert_sources()
            body(bundle, "specification")["times"]["C"] = value
            allow_changed_constants(bundle, schemas, "specification", "times")
            rehash(bundle)
            with self.subTest(value=value), self.assertRaisesRegex(evidence.EvidenceError, "whole-second UTC"):
                evidence.EvidenceValidator(schemas).validate_bundle(bundle)


class JoinTestCase(unittest.TestCase):
    def assert_only_join_rejects(self, join, expected, bundle, schemas):
        """The join rejects; with that join switched off, the same bundle passes."""
        rehash(bundle)
        validator = evidence.EvidenceValidator(schemas)
        with self.assertRaises(evidence.EvidenceError) as caught:
            validator.validate_bundle(bundle)
        self.assertEqual(identifier(caught.exception), expected)
        with mock.patch.object(validator, join):
            self.assertEqual(validator.validate_bundle(bundle), 6)


class InspectionJoinTests(JoinTestCase):
    def assert_rejects(self, bundle, schemas):
        self.assert_only_join_rejects("_join_inspection", "JOIN_INSPECTION_SPECIFICATION", bundle, schemas)

    def test_fixture_rows_derive_exactly_from_the_specification(self):
        bundle, _schemas = inert_sources()
        derived = evidence.derive_inspection_rows(body(bundle, "specification"))
        self.assertEqual(len(derived), 6)
        self.assertEqual(body(bundle, "inspection")["cases"], derived)

    def test_expiry_rows_keep_the_capability_of_the_packet_they_replace(self):
        bundle, _schemas = inert_sources()
        rows = body(bundle, "inspection")["cases"]
        self.assertEqual([row["delta"]["capability"] for row in rows],
                         [None, "certify", None, None, "sign", None])

    def test_locally_valid_row_changes_are_rejected_by_the_join(self):
        certificate, subkey = 1, 4
        changes = [
            ("case_id", certificate, ("case_id",), "certificate-expired"),
            ("family", certificate, ("family",), "signing-subkey"),
            ("subject", certificate, ("subject",), "signing-subkey"),
            ("control", certificate, ("control",), "signing-subkey-live-control"),
            ("state", certificate, ("state_at_signature",), "live"),
            ("signer role", certificate, ("actual_signer_role",), "primary"),
            ("independent other subject", certificate, ("independent_other_subject",), "revoked"),
            ("embedded binding", subkey, ("embedded_primary_key_binding",), "absent"),
            ("U", certificate, ("delta", "created_at"), "2026-09-01T00:00:02Z"),
            ("E", subkey, ("delta", "expires_at"), "2026-09-05T00:00:01Z"),
            ("R", 2, ("delta", "created_at"), "2026-09-05T00:00:01Z"),
            ("issuer", 5, ("delta", "issuer"), "subkey"),
            ("target", 5, ("delta", "target"), "primary"),
            ("packet kind", 2, ("delta", "packet"), "SubkeyRevocation"),
            ("certificate capability", certificate, ("delta", "capability"), "sign"),
            ("signing-subkey capability", subkey, ("delta", "capability"), None),
            ("reason", 5, ("delta", "reason"), "KeyRetired"),
            ("common inputs", certificate, ("common_inputs",), ["payload", "signature"]),
            ("isolation", 0, ("isolation",), "equal-common-bytes-plus-one-status-packet"),
            ("added packet count", certificate, ("delta", "added_packet_count"), 2),
        ]
        for name, row, path, value in changes:
            bundle, schemas = inert_sources()
            target = body(bundle, "inspection")["cases"][row]
            for member in path[:-1]:
                target = target[member]
            self.assertNotEqual(target[path[-1]], value)
            target[path[-1]] = value
            allow_changed_constants(bundle, schemas, "inspection", "cases")
            with self.subTest(change=name):
                self.assert_rejects(bundle, schemas)

    def test_missing_added_and_reordered_rows_are_rejected_by_the_join(self):
        for name, change in (("order", lambda rows: rows.reverse()),
                             ("missing", lambda rows: rows.pop()),
                             ("added", lambda rows: rows.append(copy.deepcopy(rows[-1])))):
            bundle, schemas = inert_sources()
            change(body(bundle, "inspection")["cases"])
            allow_changed_constants(bundle, schemas, "inspection", "cases")
            with self.subTest(change=name):
                self.assert_rejects(bundle, schemas)

    def test_specification_changes_reach_the_derived_rows(self):
        for path, value in (
                (("signature_form", "signer_role"), "primary"),
                (("common_control_lifetimes", "primary_direct_key", "capability"), "sign"),
                (("common_control_lifetimes", "subkey_binding", "capability"), "certify"),
                (("common_control_lifetimes", "subkey_binding", "embedded_primary_key_binding", "observation"),
                 "absent"),
                (("common_control_lifetimes", "subkey_binding", "embedded_primary_key_binding", "required"), False),
                (("status_policy", "hard_revocation_reason"), "KeyRetired"),
                (("status_policy", "re_legitimation"), True),
                (("status_policy", "independent_other_subject_meaning"), "unspecified")):
            bundle, schemas = inert_sources()
            target = body(bundle, "specification")["construction"]
            for member in path[:-1]:
                target = target[member]
            target[path[-1]] = value
            allow_changed_constants(bundle, schemas, "specification", "construction")
            with self.subTest(path=path):
                self.assert_rejects(bundle, schemas)

    def test_unknown_specification_states_and_subjects_have_no_derived_row(self):
        for member in ("state_at_signature", "subject"):
            bundle, schemas = inert_sources()
            for family in ("specification", "inspection", "result"):
                body(bundle, family)["cases"][1][member] = "unknown"
                allow_changed_constants(bundle, schemas, family, "cases")
            with self.subTest(member=member):
                self.assert_rejects(bundle, schemas)

    def test_other_subject_is_live_only_while_its_common_status_covers_S(self):
        """Call the derivation directly: the time equations reject such a bundle first."""
        for control in ("primary_direct_key", "subkey_binding"):
            for member, value in (("created_at", "2026-09-06T00:00:01Z"), ("expires_at", "2026-09-06T00:00:00Z")):
                bundle, _schemas = inert_sources()
                specification = body(bundle, "specification")
                specification["construction"]["common_control_lifetimes"][control][member] = value
                with self.subTest(control=control, member=member), \
                        self.assertRaisesRegex(evidence.EvidenceError, "^JOIN_INSPECTION_SPECIFICATION: .* cover S"):
                    evidence.derive_inspection_rows(specification)

    def test_six_rows_are_required_even_when_every_record_drops_the_same_row(self):
        bundle, schemas = inert_sources()
        for family, member in (("specification", "cases"), ("inspection", "cases"),
                               ("diagnostic", "samples"), ("result", "cases")):
            body(bundle, family)[member].pop()
            allow_changed_constants(bundle, schemas, family, member)
        self.assert_rejects(bundle, schemas)


class DiagnosticJoinTests(JoinTestCase):
    def assert_rejects(self, bundle, schemas):
        self.assert_only_join_rejects("_join_diagnostic", "JOIN_DIAGNOSTIC_SPECIFICATION", bundle, schemas)

    def test_fixture_samples_project_exactly_from_the_specification(self):
        bundle, _schemas = inert_sources()
        self.assertEqual([(s["case_id"], s["good"], s["total"], s["threshold"])
                          for s in body(bundle, "diagnostic")["samples"]],
                         [(c["id"], c["proposed_good"], c["proposed_total"], c["threshold"])
                          for c in body(bundle, "specification")["cases"]])

    def test_order_case_and_good_changes_are_rejected_by_the_join(self):
        for name, change in (
                ("order", lambda samples: samples.reverse()),
                ("case_id", lambda samples: samples[1].update(case_id="certificate-live-control")),
                ("good", lambda samples: samples[0].update(good=0))):
            bundle, schemas = inert_sources()
            change(body(bundle, "diagnostic")["samples"])
            with self.subTest(change=name):
                self.assert_rejects(bundle, schemas)

    def test_locally_valid_total_threshold_and_count_changes_are_rejected_by_the_join(self):
        for name in ("total", "threshold"):
            bundle, schemas = inert_sources()
            body(bundle, "diagnostic")["samples"][2][name] = 2
            sample = body_schema(schemas, "diagnostic")["samples"]["items"]["properties"]
            sample[name] = {"type": "integer", "enum": [1, 2]}
            with self.subTest(change=name):
                self.assert_rejects(bundle, schemas)
        bundle, schemas = inert_sources()
        body(bundle, "diagnostic")["samples"].pop()
        body_schema(schemas, "diagnostic")["samples"]["minItems"] = 5
        self.assert_rejects(bundle, schemas)


class ResultJoinTests(JoinTestCase):
    def test_fixture_rows_and_specification_target_equal_the_specification(self):
        bundle, _schemas = inert_sources()
        result = body(bundle, "result")
        self.assertEqual(result["cases"], body(bundle, "specification")["cases"])
        for family in ("inspection", "diagnostic"):
            self.assertEqual(body(bundle, family)["specification"], result["specification"])

    def test_locally_valid_result_changes_are_rejected_by_the_join(self):
        changes = [(name, lambda rows, name=name, value=value: rows[1].update({name: value}))
                   for name, value in (("id", "certificate-expired"), ("family", "signing-subkey"),
                                       ("subject", "signing-subkey"), ("state_at_signature", "live"),
                                       ("control", "signing-subkey-live-control"),
                                       ("proposed_outcome", "verify"), ("proposed_exit", 0),
                                       ("proposed_good", 1), ("proposed_total", 2), ("threshold", 2))]
        changes.append(("order", lambda rows: rows.reverse()))
        for name, change in changes:
            bundle, schemas = inert_sources()
            change(body(bundle, "result")["cases"])
            allow_changed_constants(bundle, schemas, "result", "cases")
            with self.subTest(change=name):
                self.assert_only_join_rejects("_join_result", "JOIN_RESULT_SPECIFICATION", bundle, schemas)

    def test_a_bundle_cannot_carry_a_second_specification(self):
        bundle, schemas = inert_sources()
        bundle["records"].insert(1, {"identity": "other-specification",
                                     "record": copy.deepcopy(bundle["records"][0]["record"])})
        with self.assertRaisesRegex(evidence.EvidenceError, "repeated singleton"):
            evidence.EvidenceValidator(schemas).validate_bundle(bundle)


class ResultJoinUnitTests(unittest.TestCase):
    """Call the result join directly: a bundle cannot carry two specifications."""

    def join(self, changed=None):
        bundle, schemas = inert_sources()
        bodies = {family: body(bundle, family) for family in ("inspection", "diagnostic", "result")}
        if changed is not None:
            other = copy.deepcopy(bundle["records"][0]["record"])
            other["body"]["decisions"][0] = "Another specification body"
            data = evidence.canonical_bytes(other)
            bodies[changed]["specification"] = {"identity": "other-specification", "family": "specification",
                                                "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        evidence.EvidenceValidator(schemas)._join_result(
            bodies["result"], body(bundle, "specification"), bodies["inspection"], bodies["diagnostic"])

    def test_one_shared_specification_target_passes(self):
        self.join()

    def test_a_different_specification_target_is_rejected(self):
        for changed in ("result", "inspection", "diagnostic"):
            with self.subTest(changed=changed), self.assertRaises(evidence.EvidenceError) as caught:
                self.join(changed)
            self.assertEqual(identifier(caught.exception), "JOIN_RESULT_SPECIFICATION")


INPUT, STRING = "LIMIT_INPUT_BYTES", "LIMIT_STRING_BYTES"
DEPTH, ITEMS = "LIMIT_DEPTH", "LIMIT_COLLECTION_ITEMS"
# 786433 encoded token bytes that would decode to 262145 UTF-8 bytes.
ESCAPED_OVER_LIMIT = b"\\u0080" * 131072 + b"a"


class PipelineTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="certificate-case-evidence-")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def check(self, raw, schemas=SCHEMAS):
        path = self.directory / "bundle.json"
        path.write_bytes(raw)
        return evidence.check_bundle(path, schemas)

    def rejection(self, raw, schemas=SCHEMAS):
        with self.assertRaises(evidence.EvidenceError) as caught:
            self.check(raw, schemas)
        return str(caught.exception)

    def assert_limit(self, expected, raw, schemas=SCHEMAS):
        self.assertEqual(self.rejection(raw, schemas).split(":", 1)[0], expected)

    def with_token(self, token, member="content_utf8"):
        """Return fixture bytes whose named string is spelled exactly as token."""
        bundle, _schemas = inert_sources()
        if member == "content_utf8":
            bundle["sources"][0]["content_utf8"] = "REPLACED"
        else:
            body(bundle, "diagnostic")["samples"][0]["text"] = "REPLACED"
        raw = json.dumps(bundle).encode("ascii")
        self.assertEqual(raw.count(b"REPLACED"), 1)
        return raw.replace(b"REPLACED", token)


class WholePipelineLimitTests(PipelineTestCase):
    """Raw input through the bounded read, scan, parse, walk, and validation."""

    def test_limits_are_the_selected_values(self):
        self.assertEqual((evidence.MAX_BUNDLE_BYTES, evidence.MAX_SCHEMA_BYTES,
                          evidence.MAX_STRING_TOKEN_BYTES, evidence.MAX_STRING_UTF8_BYTES,
                          evidence.MAX_DEPTH, evidence.MAX_CONTAINER_ITEMS),
                         (1048576, 262144, 262144, 262144, 32, 64))

    def test_current_bundle_and_schemas_pass(self):
        self.assertEqual(evidence.check_bundle(FIXTURE, SCHEMAS), 6)

    def test_bundle_size_boundary(self):
        raw = FIXTURE.read_bytes()
        self.assertEqual(self.check(raw.ljust(1048576)), 6)
        self.assert_limit(INPUT, raw.ljust(1048577))

    def test_bounded_read_consumes_at_most_one_byte_over_the_limit(self):
        source = io.BytesIO(b" " * 100)
        source.close = lambda: None
        with mock.patch("builtins.open", return_value=source), \
                self.assertRaisesRegex(evidence.EvidenceError, "^LIMIT_INPUT_BYTES"):
            evidence.read_bounded("bundle.json", 10)
        self.assertEqual(source.tell(), 11)

    def test_schema_size_boundary_for_each_schema_file(self):
        names = sorted(path.name for path in SCHEMAS.glob("*.json"))
        self.assertEqual(len(names), 7)
        for name in names:
            copies = self.directory / name.partition(".")[0]
            shutil.copytree(SCHEMAS, copies)
            raw = (SCHEMAS / name).read_bytes()
            (copies / name).write_bytes(raw.ljust(262144))
            with self.subTest(schema=name):
                self.assertEqual(self.check(FIXTURE.read_bytes(), copies), 6)
                (copies / name).write_bytes(raw.ljust(262145))
                self.assert_limit(INPUT, FIXTURE.read_bytes(), copies)

    def test_string_at_both_ceilings_reaches_structural_validation(self):
        self.assertIn("public payload identity differs", self.rejection(self.with_token(b"x" * 262144)))

    def test_over_limit_string_tokens(self):
        for name, token in (("escape-free", b"x" * 262145),
                            ("newline escape", b"x" * 262143 + b"\\n"),
                            ("decoded limit plus one", ESCAPED_OVER_LIMIT)):
            for member in ("content_utf8", "text"):
                with self.subTest(token=name, member=member):
                    self.assert_limit(STRING, self.with_token(token, member))

    def test_limits_reject_before_decoding(self):
        """An invalid UTF-8 byte follows each limit, so the scan must reject first."""
        for name, expected, raw in (
                ("string value", STRING, b'{"k":"' + b"x" * 262145 + b'\xff"}'),
                ("object key", STRING, b'{"' + b"k" * 262145 + b'\xff":0}'),
                ("escaped string value", STRING, self.with_token(ESCAPED_OVER_LIMIT) + b"\xff"),
                ("escaped diagnostic text", STRING, self.with_token(ESCAPED_OVER_LIMIT, "text") + b"\xff"),
                ("depth", DEPTH, b"[" * 33 + b"\xff"),
                ("items", ITEMS, b"[" + b"0," * 64 + b"0]\xff")):
            with self.subTest(limit=name):
                self.assert_limit(expected, raw)

    def test_depth_boundary(self):
        self.assertIn("bundle has wrong members", self.rejection(b"[" * 32 + b"]" * 32))
        self.assert_limit(DEPTH, b"[" * 33 + b"]" * 33)
        self.assert_limit(DEPTH, b'{"k":' * 33 + b"0" + b"}" * 33)

    def test_container_size_64_reaches_structural_validation(self):
        members = ",".join(f'"k{index}":[{index}]' for index in range(64))
        self.assertIn("bundle has wrong members", self.rejection(b"{" + members.encode("ascii") + b"}"))
        self.assertIn("bundle has wrong members", self.rejection(json.dumps([{"k": [0]}] * 64).encode("ascii")))
        bundle, _schemas = inert_sources()
        bundle["sources"] += [dict(bundle["sources"][0], identity=f"source-{index}") for index in range(63)]
        self.assertIn("provenance omits", self.rejection(json.dumps(bundle).encode("ascii")))

    def test_collections_of_65(self):
        def entries(bundle):
            return body(bundle, "provenance")["entries"]
        changes = {
            "sources": lambda b: b.update(sources=b["sources"] * 65),
            "records": lambda b: b.update(records=b["records"][:1] * 65),
            "provenance entries": lambda b: body(b, "provenance").update(entries=entries(b)[:1] * 65),
            "aliases": lambda b: entries(b)[0].update(aliases=[f"alias-{index}" for index in range(65)]),
            "roles": lambda b: entries(b)[0].update(roles=["payload"] * 65),
            "spans": lambda b: body(b, "diagnostic")["samples"][0].update(
                spans=body(b, "diagnostic")["samples"][0]["spans"][:1] * 65),
            "object members": lambda b: b.update({f"k{index}": 0 for index in range(61)}),
        }
        for name, change in changes.items():
            bundle, _schemas = inert_sources()
            change(bundle)
            with self.subTest(collection=name):
                self.assert_limit(ITEMS, json.dumps(bundle).encode("ascii"))
        self.assert_limit(ITEMS, json.dumps([0] * 65).encode("ascii"))

    def test_string_content_is_not_counted_as_structure(self):
        token = json.dumps('[{,"\\' * 100)[1:-1].encode("ascii")
        self.assertIn("public payload identity differs", self.rejection(self.with_token(token)))

    def test_malformed_input_near_each_limit_is_an_ordinary_rejection(self):
        for name, raw in (
                ("unterminated string", b'{"k":"' + b"x" * 262144),
                ("invalid UTF-8", b'{"k":"' + b"x" * 262143 + b'\xff"}'),
                ("invalid escape", b'{"k":"' + b"x" * 262142 + b'\\x"}'),
                ("unpaired surrogate", b'{"k":"' + b"x" * 262138 + b'\\ud800"}'),
                ("unclosed depth", b"[" * 32),
                ("mismatched close", b"[" * 32 + b"}" * 32),
                ("bare word at depth", b"[" * 32 + b"x" + b"]" * 32),
                ("trailing comma after 64 items", b"[" + b"0," * 64 + b"]"),
                ("repeated commas", b"[" + b"," * 100 + b"]"),
                ("unopened closes", b"]" * 1048576),
                ("trailing data at the size limit", FIXTURE.read_bytes().ljust(1048575) + b"{"),
                ("very long integer", b"1" * 1048576)):
            with self.subTest(input=name):
                self.assertNotIn("LIMIT_", self.rejection(raw))

    def test_command_reports_the_limit_identifier(self):
        path = self.directory / "deep.json"
        path.write_bytes(b"[" * 33)
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(evidence.main([str(path)]), 1)
        self.assertTrue(stderr.getvalue().startswith("invalid inert record: LIMIT_DEPTH"))


class DecodedWalkGuardUnitTests(unittest.TestCase):
    """Call the post-decode walk on constructed values; this is not raw-input evidence."""

    def assert_limit(self, expected, value):
        with self.assertRaises(evidence.EvidenceError) as caught:
            evidence.check_decoded_limits(value)
        self.assertEqual(identifier(caught.exception), expected)

    def test_guard_counts_utf8_bytes_in_values_and_keys(self):
        for exact in ("x" * 262144, "\u0080" * 131072):
            over = exact + "a"
            evidence.check_decoded_limits(exact)
            evidence.check_decoded_limits({exact: 0})
            self.assert_limit(STRING, over)
            self.assert_limit(STRING, {over: 0})

    def test_guard_depth_boundary(self):
        value = []
        for _level in range(31):
            value = [value]
        evidence.check_decoded_limits(value)
        self.assert_limit(DEPTH, [value])
        self.assert_limit(DEPTH, {"k": value})

    def test_guard_container_boundary(self):
        evidence.check_decoded_limits([0] * 64)
        evidence.check_decoded_limits({str(index): 0 for index in range(64)})
        self.assert_limit(ITEMS, [0] * 65)
        self.assert_limit(ITEMS, {str(index): 0 for index in range(65)})


class ScanBypassTests(PipelineTestCase):
    """Disable the raw scan to show that the pipeline calls the decoded walk."""

    def test_scan_bypass_reaches_the_decoded_string_limit(self):
        with mock.patch.object(evidence, "scan_raw_limits") as scan:
            self.assert_limit(STRING, self.with_token(ESCAPED_OVER_LIMIT))
        self.assertTrue(scan.called)


if __name__ == "__main__":
    unittest.main()
