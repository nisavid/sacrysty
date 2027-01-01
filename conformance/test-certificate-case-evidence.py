#!/usr/bin/env python3
"""Explicit inert-data tests at the approved record-validator boundary."""

import importlib.util
import copy
import hashlib
from pathlib import Path
import unittest

MODULE_PATH = Path(__file__).with_name("check-certificate-case-evidence.py")
SPEC = importlib.util.spec_from_file_location("certificate_case_evidence", MODULE_PATH)
evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence)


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
                   ("construction", "revocation_reason", "KeyRetired"),
                   ("construction", "re_legitimation", True),
                   ("construction", "primary_capability", "sign"),
                   ("construction", "user_ids", 1),
                   ("payload", "bytes", 45)]
        for parent, key, value in changes:
            record = copy.deepcopy(bundle["records"][0]["record"])
            record["body"][parent][key] = value
            with self.subTest(parent=parent, key=key), self.assertRaises(evidence.EvidenceError):
                validator.validate_document(record)
        record = copy.deepcopy(bundle["records"][0]["record"])
        record["body"]["cases"].reverse()
        with self.assertRaises(evidence.EvidenceError):
            validator.validate_document(record)

    def test_packet_plan_rejects_wrong_role_time_algorithm_and_isolation(self):
        bundle, validator = self.bundle_and_validator()
        for key, value in (("issuer", "subkey"), ("target", "subkey"),
                           ("created_at", "2026-09-06T00:00:00Z"),
                           ("added_packet_count", 2), ("reason", "KeyRetired")):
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


if __name__ == "__main__":
    unittest.main()
