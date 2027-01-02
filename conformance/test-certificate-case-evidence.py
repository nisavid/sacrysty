#!/usr/bin/env python3
"""Explicit inert-data tests at the proposed record-validator boundary."""

import contextlib
import copy
from datetime import datetime
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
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
        bundle, schemas = inert_sources()
        return bundle, evidence.EvidenceValidator(schemas)

    def test_duplicate_members_are_rejected_before_validation(self):
        with self.assertRaises(evidence.EvidenceError):
            evidence.load_record(b'{"schema":"first","schema":"second"}')

    def test_canonical_bytes_have_one_exact_representation(self):
        self.assertEqual(evidence.canonical_bytes({"z": 2, "a": "é"}),
                         b'{"a":"\\u00e9","z":2}\n')

    def test_inert_six_case_bundle_validates_without_material(self):
        bundle, validator = self.bundle_and_validator()
        self.assertEqual(validator.validate_bundle(bundle), 6)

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
        address = SchemaSourceTests.ADDRESS
        for value in ("io.nisavid.sacrysty.certificate-case-diagnostic/v1",
                      address + "result/v1", address + "diagnostic/v1/"):
            _bundle, schemas = inert_sources()
            schemas["diagnostic"]["$id"] = value
            with self.subTest(value=value), self.assertRaisesRegex(evidence.SchemaFault, "schema identity"):
                evidence.EvidenceValidator(schemas)

    def test_provenance_alias_cannot_be_reused_as_a_later_artifact(self):
        bundle, validator = self.bundle_and_validator()
        bundle["records"][4]["record"]["body"]["entries"][0]["aliases"] = ["implementation-packet"]
        with self.assertRaisesRegex(evidence.EvidenceError, "alias"):
            validator.validate_bundle(bundle)

    def test_wire_parser_rejects_ambiguous_numbers_and_unicode(self):
        for raw, reason in (
                (b'{"x":NaN}', "non-integer JSON number: NaN$"),
                (b'{"x":Infinity}', "non-integer JSON number: Infinity$"),
                (b'{"x":1.0}', r"non-integer JSON number: 1\.0$"),
                (b'{"x":9007199254740992}', "JSON integer outside exact safe domain$"),
                (b'{"x":-9007199254740992}', "JSON integer outside exact safe domain$"),
                (b'{"x":"\\ud800"}', "unpaired surrogate in JSON string$"),
                (b'{"nested":{"x":1,"x":2}}', "duplicate member: x$"),
                (b'{"x":1} trailing', "Extra data"),
                (b'\xff', "'utf-8' codec can't decode byte 0xff")):
            with self.subTest(raw=raw), self.assertRaisesRegex(evidence.EvidenceError, "^" + reason):
                evidence.load_record(raw)

    def test_canonical_bytes_round_trip_valid_unicode_without_normalization(self):
        value = {"composed": "é", "decomposed": "e\u0301", "lowest": -9007199254740991, "flag": True}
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

    def test_reference_fields_must_equal_their_earlier_target(self):
        """Only a provenance artifact may name any family, so only there can family differ.

        The specification has 4295 bytes; the wrong lengths here are one less and one more.
        """
        for family, field, value, reason in (
                ("inspection", "sha256", "0" * 64, "reference sha256 differs from frozen body"),
                ("inspection", "bytes", 4294, "reference bytes differs from frozen body"),
                ("inspection", "bytes", 4296, "reference bytes differs from frozen body"),
                ("provenance", "family", "inspection", "reference family differs from frozen body"),
                ("inspection", "identity", "inspection", "reference is not backward to an available artifact"),
                ("inspection", "identity", "result", "reference is not backward to an available artifact")):
            bundle, validator = self.bundle_and_validator()
            source = body(bundle, family)
            reference = source["entries"][1]["artifact"] if family == "provenance" else source["specification"]
            self.assertEqual(reference["identity"], "specification")
            reference[field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    validator.validate_bundle(bundle)
                self.assertEqual(str(caught.exception), reason)

    def test_reference_grammar_is_closed(self):
        for field, value in (("family", "inspection"),
                             ("identity", "../private"), ("sha256", "A" * 64),
                             ("sha256", "0" * 64 + "\n"), ("bytes", True)):
            bundle, validator = self.bundle_and_validator()
            bundle["records"][1]["record"]["body"]["specification"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(evidence.EvidenceError):
                validator.validate_bundle(bundle)

    def test_diagnostic_spans_are_ordered_disjoint_utf8_byte_ranges(self):
        """The text is a, a two-byte character, b, c: five bytes, with no boundary at 2."""
        outside = "diagnostic span is not ordered, disjoint and within UTF-8 bytes"
        splits = "diagnostic span splits UTF-8"
        for name, spans, reason in (
                ("adjacent", [(0, 1), (1, 3)], None),
                ("to the end", [(3, 5)], None),
                ("overlap", [(0, 3), (1, 4)], outside),
                ("wrong order", [(3, 4), (0, 1)], outside),
                ("empty", [(3, 3)], outside),
                ("past the end", [(3, 6)], outside),
                ("split start", [(2, 3)], splits),
                ("split end", [(0, 2)], splits),
                ("negative start", [(-1, 1)], "diagnostic/body/samples/0/spans/0/start: integer outside domain")):
            bundle, validator = self.bundle_and_validator()
            sample = body(bundle, "diagnostic")["samples"][0]
            sample["text"] = "a\u00e9bc"
            sample["spans"] = [{"start": start, "end": end, "label": "inert-marker"} for start, end in spans]
            rehash(bundle)
            with self.subTest(span=name):
                if reason is None:
                    self.assertEqual(validator.validate_bundle(bundle), 6)
                    continue
                with self.assertRaises(evidence.EvidenceError) as caught:
                    validator.validate_bundle(bundle)
                self.assertEqual(str(caught.exception), reason)
        bundle, validator = self.bundle_and_validator()
        sample = body(bundle, "diagnostic")["samples"][-1]
        sample["spans"][0]["end"] = len(sample["text"].encode("utf-8")) + 1
        with self.subTest(span="past the end of the last sample"):
            with self.assertRaises(evidence.EvidenceError) as caught:
                validator.validate_bundle(bundle)
            self.assertEqual(str(caught.exception), outside)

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

    def test_provenance_comes_after_the_result(self):
        """Provenance does not list the result, so only their order is wrong."""
        bundle, validator = self.bundle_and_validator()
        result, provenance = bundle["records"][3:5]
        entries = provenance["record"]["body"]["entries"]
        entries[:] = [entry for entry in entries if entry["artifact"]["identity"] != result["identity"]]
        bundle["records"][3:5] = [provenance, result]
        rehash(bundle)
        with self.assertRaises(evidence.EvidenceError) as caught:
            validator.validate_bundle(bundle)
        self.assertEqual(str(caught.exception), "provenance must follow all four construction-record families"
                                                " and come before every lifecycle record")

    def test_provenance_comes_before_every_lifecycle_record(self):
        """Provenance lists the lifecycle record, so only their order is wrong."""
        bundle, validator = self.bundle_and_validator()
        provenance, lifecycle = bundle["records"][4:]
        provenance["record"]["body"]["entries"].append({
            "artifact": {"identity": lifecycle["identity"], "family": "lifecycle", "bytes": 0, "sha256": ""},
            "classification": "inert-source-proposal", "roles": ["procedure"], "aliases": []})
        bundle["records"][4:] = [lifecycle, provenance]
        rehash(bundle)
        with self.assertRaises(evidence.EvidenceError) as caught:
            validator.validate_bundle(bundle)
        self.assertEqual(str(caught.exception), "provenance must follow all four construction-record families"
                                                " and come before every lifecycle record")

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

    def assert_bundle_rejected(self, reason, change):
        bundle, validator = self.bundle_and_validator()
        change(bundle)
        rehash(bundle)
        with self.assertRaises(evidence.EvidenceError) as caught:
            validator.validate_bundle(bundle)
        self.assertEqual(str(caught.exception), reason)

    def test_a_later_wrapper_cannot_repeat_an_earlier_identity(self):
        """The repeated record is otherwise a valid next lifecycle stage, and a source is otherwise new."""
        def repeat_record(bundle):
            later = copy.deepcopy(bundle["records"][-1])
            later["record"]["body"].update(stage="review", predecessors=[
                {"identity": later["identity"], "family": "lifecycle", "bytes": 0, "sha256": ""}])
            bundle["records"].append(later)

        def repeat_source(bundle):
            bundle["sources"].append(copy.deepcopy(bundle["sources"][0]))

        for change in (repeat_record, repeat_source):
            with self.subTest(change=change.__name__):
                self.assert_bundle_rejected("repeated artifact identity", change)

    def test_only_the_first_lifecycle_stage_has_no_predecessor(self):
        for stage in evidence.STAGES[1:]:
            with self.subTest(stage=stage):
                self.assert_bundle_rejected(
                    "lifecycle predecessor cardinality differs",
                    lambda bundle: bundle["records"][-1]["record"]["body"].update(stage=stage))

    def test_the_bundle_itself_carries_the_inert_marker(self):
        for member, value in (("schema", "io.nisavid.sacrysty.certificate-case-inert-bundle/v2"),
                              ("evidence_class", "observed-verification")):
            with self.subTest(member=member):
                self.assert_bundle_rejected("only inert-source-proposal bundles are supported",
                                            lambda bundle: bundle.update({member: value}))

    def test_closed_domains_reject_other_values(self):
        def entry(bundle):
            return body(bundle, "provenance")["entries"][0]

        place = "provenance/body/entries/0/roles"
        for change, reason in (
                (lambda bundle: entry(bundle).update(roles=["approver"]), place + "/0: value outside closed domain"),
                (lambda bundle: entry(bundle).update(roles=[]), place + ": array length outside domain"),
                (lambda bundle: bundle["records"][-1]["record"]["body"].update(stage="later"),
                 "lifecycle/body/stage: value outside closed domain")):
            with self.subTest(reason=reason):
                self.assert_bundle_rejected(reason, change)

    def test_wrapper_identities_follow_the_identity_grammar(self):
        """No reference names the last lifecycle record, so only its wrapper can be wrong."""
        for value in ("../x", "/x", "a//b", "a/./b", "", "x\n"):
            with self.subTest(value=value):
                self.assert_bundle_rejected("identity: string outside domain",
                                            lambda bundle: bundle["records"][-1].update(identity=value))

    def test_wrappers_have_exactly_their_members(self):
        for name, reason in (("sources", "public source has wrong members"),
                             ("records", "record wrapper has wrong members")):
            with self.subTest(wrapper=name):
                self.assert_bundle_rejected(reason, lambda bundle: bundle[name][-1].update(note="extra"))

    def test_empty_or_incomplete_bundle_cannot_pass(self):
        bundle, validator = self.bundle_and_validator()
        bundle["records"] = []
        with self.assertRaises(evidence.EvidenceError):
            validator.validate_bundle(bundle)

    def test_oversized_integer_has_a_record_error_without_a_python_conversion_error(self):
        raw = b'{"integer":' + b'1' * 5000 + b'}'
        with mock.patch.object(evidence, "int", create=True) as convert, \
                self.assertRaisesRegex(evidence.EvidenceError, "^JSON integer outside exact safe domain$"):
            evidence.load_record(raw)
        convert.assert_not_called()


class SchemaSourceTests(unittest.TestCase):
    """The seven schema files, and the closed schema subset that the checker enforces."""

    ADDRESS = "https://sacrysty.nisavid.io/schemas/certificate-case-"

    def validator(self):
        return evidence.EvidenceValidator(inert_sources()[1])

    def assert_fault(self, schema, reason):
        with self.assertRaises(evidence.SchemaFault) as caught:
            self.validator()._check_schema(schema, "here")
        self.assertEqual(str(caught.exception), "here: " + reason)

    def test_each_schema_has_its_exact_address(self):
        _bundle, schemas = inert_sources()
        self.assertEqual({family: schema["$id"] for family, schema in schemas.items()},
                         {family: f"{self.ADDRESS}{family}/v1" for family in
                          ("definitions", "specification", "inspection", "diagnostic",
                           "result", "provenance", "lifecycle")})

    def test_only_the_definitions_address_is_a_reference(self):
        accepted = self.ADDRESS + "definitions/v1#/$defs/identity"
        self.validator()._check_schema({"$ref": accepted}, "here")
        self.validator()._check("name", {"$ref": accepted}, "here")
        for schema in ({"$ref": "definitions-v1.schema.json#/$defs/identity"},
                       {"$ref": "#/$defs/identity"},
                       {"$ref": accepted.replace("sacrysty.nisavid.io", "schemas.example")},
                       {"$ref": "file:///schemas/certificate-case-definitions/v1#/$defs/identity"},
                       {"$ref": "x" + accepted},
                       {"$ref": "https://sacrysty.nisavid.io/schemas/other/v1#/$defs/identity"},
                       {"$ref": accepted, "type": "string"}):
            with self.subTest(schema=schema):
                self.assert_fault(schema, "only closed local definition references are supported")

    def test_every_definition_is_used_and_identity_is_spelled_once(self):
        _bundle, schemas = inert_sources()
        definitions = schemas["definitions"]["$defs"]
        used = set(re.findall(r'"\$ref": "[^"]*#/\$defs/([^"]+)"', json.dumps(schemas)))
        self.assertEqual(used, set(definitions))
        text = (SCHEMAS / "definitions-v1.schema.json").read_text(encoding="utf-8")
        self.assertEqual(text.count(json.dumps(definitions["identity"]["pattern"])), 1)

    def test_a_keyword_that_its_type_does_not_enforce_is_refused(self):
        for other, keywords in (
                ("string", {"properties": {}, "required": [], "additionalProperties": False}),
                ("object", {"items": {"type": "string"}, "minItems": 0, "maxItems": 1}),
                ("integer", {"pattern": "a"}),
                ("string", {"minimum": 0, "maximum": 1})):
            for keyword, setting in keywords.items():
                with self.subTest(keyword=keyword):
                    reason = "schema keyword does not apply to its type"
                    self.assert_fault({keyword: setting}, reason)
                    self.assert_fault({"type": other, keyword: setting}, reason)

    def test_a_schema_outside_the_closed_subset_is_refused(self):
        absent = self.ADDRESS + "definitions/v1#/$defs/absent"
        closed = {"type": "object", "additionalProperties": False}
        setting = "schema keyword has a setting of the wrong type"
        for schema, reason in (
                ([], "schema must be an object"),
                ({"type": "array", "items": {"type": "integer"}, "uniqueItems": True}, "unsupported schema keyword"),
                ({"type": "object"}, "object schema must be closed"),
                ({"type": "object", "additionalProperties": True}, "object schema must be closed"),
                ({"type": "object", "additionalProperties": 0}, "object schema must be closed"),
                ({**closed, "required": ["x"]}, "required member is not a property"),
                ({"type": "text"}, "unsupported schema type"),
                ({"type": "array"}, "array schema must describe its items"),
                ({"type": "string", "pattern": "("}, "pattern does not compile"),
                ({"$ref": absent}, "unknown definition absent"),
                ({"$ref": 1}, setting),
                ({"type": ["string"]}, setting),
                ({"enum": "ab"}, setting),
                ({**closed, "required": "x"}, setting),
                ({**closed, "properties": []}, setting),
                ({"type": "string", "pattern": 1}, setting),
                ({"type": "integer", "minimum": True}, setting),
                ({"type": "integer", "maximum": "1"}, setting),
                ({"type": "array", "items": {}, "minItems": "1"}, setting),
                ({"type": "array", "items": {}, "maxItems": "1"}, setting)):
            with self.subTest(schema=schema):
                self.assert_fault(schema, reason)

    def test_a_damaged_schema_is_refused_where_the_fixture_does_not_reach(self):
        """The fixture has no predecessor and no alias, and nothing uses the added definitions."""
        unknown = {"type": "text"}
        loop, other = ({"$ref": self.ADDRESS + "definitions/v1#/$defs/" + name} for name in ("loop", "other"))

        def definition(**values):
            return lambda schemas: schemas["definitions"]["$defs"].update(values)

        for change, reason in (
                (lambda schemas: body_schema(schemas, "lifecycle")["predecessors"].update(items=unknown),
                 "lifecycle/body/predecessors/items: unsupported schema type"),
                (lambda schemas: body_schema(schemas, "provenance")["entries"]["items"]["properties"][
                    "aliases"].update(items=unknown),
                 "provenance/body/entries/items/aliases/items: unsupported schema type"),
                (definition(loop=unknown), "definitions/$defs/loop: unsupported schema type"),
                (lambda schemas: schemas["result"].update({"$defs": {}}),
                 "result: only the definitions schema may hold definitions"),
                (definition(loop={"type": "string", "$defs": {}}),
                 "definitions/$defs/loop: only the definitions schema may hold definitions"),
                (definition(loop=loop), "definitions/$defs/loop: definition loop refers to itself"),
                (definition(loop=other, other=loop), "definitions/$defs/loop: definition loop refers to itself"),
                (definition(loop={"type": "array", "items": loop}),
                 "definitions/$defs/loop/items: definition loop refers to itself"),
                (definition(loop={"type": "object", "additionalProperties": False, "properties": {"x": loop}}),
                 "definitions/$defs/loop/x: definition loop refers to itself")):
            _bundle, schemas = inert_sources()
            change(schemas)
            with self.subTest(reason=reason):
                with self.assertRaises(evidence.SchemaFault) as caught:
                    evidence.EvidenceValidator(schemas)
                self.assertEqual(str(caught.exception), reason)

    def test_each_definition_is_walked_once(self):
        """Ten definitions that each name the next one twice must not double the work ten times."""
        _bundle, schemas = inert_sources()
        with mock.patch.object(evidence.EvidenceValidator, "_check_schema", autospec=True,
                               side_effect=evidence.EvidenceValidator._check_schema) as walk:
            evidence.EvidenceValidator(schemas)
        committed = walk.call_count
        for level in range(10):
            following = {"$ref": f"{self.ADDRESS}definitions/v1#/$defs/level-{level + 1}"}
            schemas["definitions"]["$defs"][f"level-{level}"] = {
                "type": "object", "additionalProperties": False, "properties": {"x": following, "y": following}}
        schemas["definitions"]["$defs"]["level-10"] = {"type": "string"}
        with mock.patch.object(evidence.EvidenceValidator, "_check_schema", autospec=True,
                               side_effect=evidence.EvidenceValidator._check_schema) as walk:
            evidence.EvidenceValidator(schemas)
        self.assertLess(walk.call_count, committed + 100)

    def test_a_value_has_the_type_that_its_schema_names(self):
        closed = {"type": "object", "additionalProperties": False}
        for value, schema in (([], closed), ({}, {"type": "array", "items": {}}), (1, {"type": "string"}),
                              ("1", {"type": "integer"}), (True, {"type": "integer"}), (None, {"type": "string"})):
            with self.subTest(value=value, schema=schema):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    self.validator()._check(value, schema, "here")
                self.assertEqual(str(caught.exception), "here: expected " + schema["type"])

    def test_array_lengths_stay_within_their_bounds(self):
        schema = {"type": "array", "items": {"type": "integer"}, "minItems": 1, "maxItems": 2}
        for value in ([0], [0, 0]):
            self.validator()._check(value, schema, "here")
        for value in ([], [0, 0, 0]):
            with self.subTest(value=value):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    self.validator()._check(value, schema, "here")
                self.assertEqual(str(caught.exception), "here: array length outside domain")

    def test_exactly_the_seven_schemas_in_one_dialect(self):
        for name, change, reason in (
                ("missing", lambda schemas: schemas.pop("result"), "exactly the seven local schemas are required"),
                ("added", lambda schemas: schemas.update(other={}), "exactly the seven local schemas are required"),
                ("dialect", lambda schemas: schemas["result"].update(
                    {"$schema": "http://json-schema.org/draft-07/schema#"}), "schema dialect differs")):
            _bundle, schemas = inert_sources()
            change(schemas)
            with self.subTest(change=name):
                with self.assertRaises(evidence.SchemaFault) as caught:
                    evidence.EvidenceValidator(schemas)
                self.assertEqual(str(caught.exception), reason)

    def test_lifecycle_stages_equal_the_order_of_the_checker(self):
        for name, change in (("added", lambda stages: stages.append("later")),
                             ("reordered", lambda stages: stages.reverse())):
            _bundle, schemas = inert_sources()
            change(body_schema(schemas, "lifecycle")["stage"]["enum"])
            with self.subTest(change=name):
                with self.assertRaises(evidence.SchemaFault) as caught:
                    evidence.EvidenceValidator(schemas)
                self.assertEqual(str(caught.exception), "lifecycle schema stages differ from the checker's order")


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

    def test_an_instant_is_read_alike_on_every_python_version(self):
        self.assertEqual(evidence._instant("0999-12-14T00:00:00Z"), datetime(999, 12, 14))
        for value in ("\uff12026-09-01T00:00:00Z", "2026-09-01T00:00:00Z\n",
                      "0000-09-01T00:00:00Z", "2026-09-01T00:00:60Z", "2026-09-01T24:00:00Z"):
            with self.subTest(value=value), self.assertRaisesRegex(evidence.EvidenceError, "whole-second UTC"):
                evidence._instant(value)

    def test_a_plan_before_the_year_1000_satisfies_the_equations(self):
        bundle, _schemas = inert_sources()
        plan = json.dumps(body(bundle, "specification"))
        evidence.check_time_equations(json.loads(plan.replace("2026-09", "0999-09").replace("202609", "099909")))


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

    def test_expiry_rows_keep_the_capability_of_the_packet_they_supersede(self):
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
            ("fourth row", 3, ("independent_other_subject",), "revoked"),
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
                (("common_control_lifetimes", "primary_direct_key", "packet"), "SubkeyBinding"),
                (("common_control_lifetimes", "primary_direct_key", "issuer"), "subkey"),
                (("common_control_lifetimes", "primary_direct_key", "target"), "subkey"),
                (("common_control_lifetimes", "primary_direct_key", "capability"), "sign"),
                (("common_control_lifetimes", "subkey_binding", "packet"), "DirectKey"),
                (("common_control_lifetimes", "subkey_binding", "issuer"), "subkey"),
                (("common_control_lifetimes", "subkey_binding", "target"), "primary"),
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

    def test_derived_times_follow_the_specification(self):
        """Move every time by one day and call the derivation directly."""
        bundle, _schemas = inert_sources()
        plan = re.sub(r"2026-09-(\d\d)T", lambda found: f"2026-09-{int(found[1]) + 1:02}T",
                      json.dumps(body(bundle, "specification")))
        rows = evidence.derive_inspection_rows(json.loads(plan))
        self.assertEqual([(row["delta"]["created_at"], row["delta"]["expires_at"]) for row in rows],
                         [(None, None), ("2026-09-02T00:00:01Z", "2026-09-06T00:00:00Z"),
                          ("2026-09-06T00:00:00Z", None)] * 2)

    def test_underivable_rows_give_their_reason(self):
        cases = "the cases are not the six accepted ones in their order"
        control = "a row's control is not the live row of its subject"
        for row, member, value, reason in (
                (1, "id", "certificate-expired", cases),
                (1, "state_at_signature", "unknown", cases),
                (1, "subject", "unknown", cases),
                (0, "control", "signing-subkey-live-control", control),
                (1, "control", "certificate-expired-at-signature", control)):
            bundle, _schemas = inert_sources()
            specification = body(bundle, "specification")
            specification["cases"][row][member] = value
            with self.subTest(row=row, member=member):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    evidence.derive_inspection_rows(specification)
                self.assertEqual(str(caught.exception), "JOIN_INSPECTION_SPECIFICATION: " + reason)

    def test_the_accepted_decisions_hold_even_where_every_constant_agrees(self):
        """Move a decision and the constants with it; the direct call proves which rule refuses.

        The inspection rows' signer and delta stay, so for those the whole-bundle
        check would also fail on the older comparison of rows.
        """
        signer = "the signer is not the signing subkey"
        primary = "primary_direct_key is not the accepted common packet"
        subkey = "subkey_binding is not the accepted common packet"
        embedded = "the embedded primary-key binding is not the required one"
        cases = "the cases are not the six accepted ones in their order"
        outcome = "a row's proposed outcome does not follow from its state"
        control = "a row's control is not the live row of its subject"
        accepts = {"proposed_outcome": "verify", "proposed_exit": 0, "proposed_good": 1}
        rejects = {"proposed_outcome": "target-status-rejection", "proposed_exit": 1, "proposed_good": 0}

        def rows(number, **members):
            return lambda plan: plan["cases"][number].update(members)

        def construction(group, **members):
            return lambda plan: plan["construction"][group].update(members)

        def packet(group, **members):
            return lambda plan: plan["construction"]["common_control_lifetimes"][group].update(members)

        def embedded_binding(**members):
            return lambda plan: plan["construction"]["common_control_lifetimes"]["subkey_binding"][
                "embedded_primary_key_binding"].update(members)

        for name, change, reason in (
                ("primary packet", packet("primary_direct_key", packet="SubkeyBinding"), primary),
                ("primary issuer", packet("primary_direct_key", issuer="subkey"), primary),
                ("primary target", packet("primary_direct_key", target="subkey"), primary),
                ("primary may sign", packet("primary_direct_key", capability="sign"), primary),
                ("subkey packet", packet("subkey_binding", packet="DirectKey"), subkey),
                ("subkey issuer", packet("subkey_binding", issuer="subkey"), subkey),
                ("subkey target", packet("subkey_binding", target="primary"), subkey),
                ("subkey cannot sign", packet("subkey_binding", capability="certify"), subkey),
                ("embedded binding not required", embedded_binding(required=False), embedded),
                ("embedded binding required as a number", embedded_binding(required=1), embedded),
                ("embedded issuer", embedded_binding(issuer="primary"), embedded),
                ("embedded target", embedded_binding(target="subkey"), embedded),
                ("embedded binding observed", embedded_binding(observation="observed"), embedded),
                ("live under the expired name", rows(
                    1, state_at_signature="live", control="certificate-expired-at-signature", **accepts), cases),
                ("expired under the revoked name", rows(2, state_at_signature="expired"), cases),
                ("order", lambda plan: plan["cases"].reverse(), cases),
                ("soft reason", construction("status_policy", hard_revocation_reason="KeyRetired"),
                 "the hard revocation reason is not KeyCompromised"),
                ("primary signs", construction("signature_form", signer_role="primary"), signer),
                ("expired verifies", rows(1, **accepts), outcome),
                ("revoked verifies", rows(5, **accepts), outcome),
                ("live is rejected", rows(0, **rejects), outcome),
                ("outcome alone", rows(1, proposed_outcome="verify"), outcome),
                ("exit alone", rows(1, proposed_exit=0), outcome),
                ("good alone", rows(2, proposed_good=1), outcome),
                ("total", rows(3, proposed_total=2), outcome),
                ("threshold", rows(4, threshold=0), outcome),
                ("boolean exit", rows(1, proposed_exit=True), outcome),
                ("absent control", rows(1, control="absent"), control),
                ("control of the other subject", rows(1, control="signing-subkey-live-control"), control),
                ("control that is not live", rows(1, control="certificate-hard-revoked-at-signature"), control),
                ("family", rows(4, family="certificate"), "a row's family is not its subject"),
                ("repeated row", lambda plan: plan["cases"].__setitem__(2, copy.deepcopy(plan["cases"][1])),
                 cases)):
            bundle, schemas = inert_sources()
            specification = body(bundle, "specification")
            change(specification)
            body(bundle, "result")["cases"] = copy.deepcopy(specification["cases"])
            for row, case in zip(body(bundle, "inspection")["cases"], specification["cases"]):
                row.update({member: case[member] for member in ("control", "family")}, case_id=case["id"])
            for sample, case in zip(body(bundle, "diagnostic")["samples"], specification["cases"]):
                sample.update(case_id=case["id"], good=case["proposed_good"], total=case["proposed_total"],
                              threshold=case["threshold"])
            members = body_schema(schemas, "diagnostic")["samples"]["items"]["properties"]
            for member in ("case_id", "good", "total", "threshold"):
                members[member] = {}
            allow_changed_constants(bundle, schemas, "specification", "cases", "construction")
            allow_changed_constants(bundle, schemas, "inspection", "cases")
            allow_changed_constants(bundle, schemas, "result", "cases")
            with self.subTest(change=name):
                self.assert_rejects(bundle, schemas)
                with self.assertRaises(evidence.EvidenceError) as caught:
                    evidence.derive_inspection_rows(specification)
                self.assertEqual(str(caught.exception), "JOIN_INSPECTION_SPECIFICATION: " + reason)

    def test_a_common_status_that_starts_at_S_covers_S(self):
        bundle, _schemas = inert_sources()
        specification = body(bundle, "specification")
        for control in specification["construction"]["common_control_lifetimes"].values():
            control["created_at"] = specification["times"]["S"]
        self.assertEqual(len(evidence.derive_inspection_rows(specification)), 6)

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


class ReferenceFamilyTests(unittest.TestCase):
    """Loosen the schema's reference families; the checker itself still requires the right one."""

    def assert_refused(self, bundle, schemas, family):
        rehash(bundle)
        with self.assertRaises(evidence.EvidenceError) as caught:
            evidence.EvidenceValidator(schemas).validate_bundle(bundle)
        self.assertEqual(str(caught.exception), f"reference names another family than {family}")

    def test_a_result_cannot_exchange_its_inspection_and_diagnostic(self):
        bundle, schemas = inert_sources()
        for values in (body(bundle, "result"), body_schema(schemas, "result")):
            values["inspection"], values["diagnostic"] = values["diagnostic"], values["inspection"]
        self.assert_refused(bundle, schemas, "inspection")

    def test_each_join_names_the_family_that_it_reads(self):
        source = {"identity": "fixtures/signing/message.bin", "family": "public-source", "bytes": 0, "sha256": ""}
        for record, member in (("inspection", "specification"), ("diagnostic", "specification"),
                               ("result", "specification"), ("result", "diagnostic")):
            bundle, schemas = inert_sources()
            body(bundle, record)[member] = dict(source)
            rehash(bundle)
            allow_changed_constants(bundle, schemas, record, member)
            with self.subTest(record=record, member=member):
                self.assert_refused(bundle, schemas, member)

    def test_a_join_reads_only_a_complete_reference(self):
        """The schema is loosened along with the reference, so only the join can refuse it."""
        for record, member in (("inspection", "specification"), ("diagnostic", "specification"),
                               ("result", "specification"), ("result", "inspection"), ("result", "diagnostic")):
            for missing in ("identity", "family", "bytes", "sha256"):
                bundle, schemas = inert_sources()
                del body(bundle, record)[member][missing]
                rehash(bundle)
                allow_changed_constants(bundle, schemas, record, member)
                with self.subTest(record=record, member=member, missing=missing):
                    with self.assertRaises(evidence.EvidenceError) as caught:
                        evidence.EvidenceValidator(schemas).validate_bundle(bundle)
                    self.assertEqual(str(caught.exception), "reference has wrong members")

    def test_a_join_reads_only_a_well_formed_reference(self):
        """A further member, another value in its place, or an identity that is no string."""
        for change, reason in (
                (lambda reference: {**reference, "note": "extra"}, "reference has wrong members"),
                (lambda reference: reference["identity"], "reference has wrong members"),
                (lambda reference: [reference], "reference has wrong members"),
                (lambda reference: {**reference, "identity": [reference["identity"]]},
                 "reference identity must be a string")):
            bundle, schemas = inert_sources()
            values = body(bundle, "inspection")
            values["specification"] = change(values["specification"])
            allow_changed_constants(bundle, schemas, "inspection", "specification")
            with self.subTest(specification=values["specification"]):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    evidence.EvidenceValidator(schemas).validate_bundle(bundle)
                self.assertEqual(str(caught.exception), reason)

    def test_a_bundle_in_memory_holds_only_json_values(self):
        """The command reads its bundle through load_record; a direct caller does not."""
        for change, reason in (
                (lambda bundle: bundle["sources"][0].update(content_utf8="\ud800"),
                 "unpaired surrogate in JSON string"),
                (lambda bundle: bundle["sources"][0].update(content_utf8=b"bytes"),
                 "unsupported JSON value type")):
            bundle, schemas = inert_sources()
            change(bundle)
            with self.subTest(reason=reason):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    evidence.EvidenceValidator(schemas).validate_bundle(bundle)
                self.assertEqual(str(caught.exception), reason)

    def test_a_bundle_in_memory_keeps_the_decoded_limits(self):
        """A bundle that nests without end is refused before anything walks it."""
        bundle, schemas = inert_sources()
        bundle["sources"].append(bundle["sources"])
        with self.assertRaises(evidence.EvidenceError) as caught:
            evidence.EvidenceValidator(schemas).validate_bundle(bundle)
        self.assertEqual(str(caught.exception), "LIMIT_DEPTH: decoded nesting exceeds 32 levels")

    def test_provenance_and_lifecycle_read_only_complete_references(self):
        def artifact(bundle, schemas):
            entries = body_schema(schemas, "provenance")["entries"]["items"]["properties"]
            return body(bundle, "provenance")["entries"][1], entries, "artifact"

        def subject(bundle, schemas):
            return bundle["records"][-1]["record"]["body"], body_schema(schemas, "lifecycle"), "subject"

        for place in (artifact, subject):
            bundle, schemas = inert_sources()
            holder, members, name = place(bundle, schemas)
            reference = holder[name]
            del reference["sha256"]
            members[name] = {}
            with self.subTest(place=name):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    evidence.EvidenceValidator(schemas).validate_bundle(bundle)
                self.assertEqual(str(caught.exception), "reference has wrong members")

    def test_a_lifecycle_subject_is_the_specification(self):
        bundle, schemas = inert_sources()
        bundle["records"][-1]["record"]["body"]["subject"] = copy.deepcopy(body(bundle, "result")["inspection"])
        body_schema(schemas, "lifecycle")["subject"] = {}
        self.assert_refused(bundle, schemas, "specification")

    def test_a_lifecycle_predecessor_is_a_lifecycle_record(self):
        bundle, schemas = inert_sources()
        later = copy.deepcopy(bundle["records"][-1])
        later["identity"] = "review"
        later["record"]["body"].update(stage="review", predecessors=[
            {"identity": "specification", "family": "specification", "bytes": 0, "sha256": ""}])
        bundle["records"].append(later)
        body_schema(schemas, "lifecycle")["predecessors"]["items"] = body_schema(schemas, "result")["specification"]
        self.assert_refused(bundle, schemas, "lifecycle")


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
        changes.append(("last row", lambda rows: rows[-1].update(threshold=2)))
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

    def rejection(self, raw):
        with self.assertRaises(evidence.EvidenceError) as caught:
            self.check(raw)
        return str(caught.exception)

    def schema_fault(self, schemas):
        with self.assertRaises(evidence.SchemaFault) as caught:
            self.check(FIXTURE.read_bytes(), schemas)
        return str(caught.exception)

    def assert_limit(self, expected, raw):
        self.assertEqual(self.rejection(raw).split(":", 1)[0], expected)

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
                self.assertTrue(self.schema_fault(copies).startswith(f"{name.partition('-v1')[0]}: {INPUT}: "))

    def test_schema_files_pass_the_scan_and_the_strict_loader(self):
        name = "result-v1.schema.json"
        shutil.copytree(SCHEMAS, self.directory / "schemas")
        repeated = (SCHEMAS / name).read_bytes().replace(b"{", b'{"type": "object",', 1)
        for raw, reason in ((b"[" * 33 + b"\xff", "LIMIT_DEPTH: "), (repeated, "duplicate member: type")):
            (self.directory / "schemas" / name).write_bytes(raw)
            with self.subTest(reason=reason):
                self.assertTrue(self.schema_fault(self.directory / "schemas").startswith("result: " + reason))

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
                ("object depth", DEPTH, b'{"k":' * 33 + b"\xff"),
                ("depth after an escaped backslash", DEPTH, b'["\\\\",' + b"[" * 32 + b"\xff"),
                ("items", ITEMS, b"[" + b"0," * 64 + b"0]\xff"),
                ("members", ITEMS, b"{" + b",".join(b'"k%d":0' % index for index in range(65)) + b"}\xff"),
                ("items after an escaped quote", ITEMS, b'["\\""' + b",0" * 64 + b"]\xff")):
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


class CommandTests(PipelineTestCase):
    def run_command(self, name, raw):
        path = self.directory / name
        if raw is not None:
            path.write_bytes(raw)
        with contextlib.redirect_stdout(io.StringIO()) as stdout, \
                contextlib.redirect_stderr(io.StringIO()) as stderr:
            status = evidence.main([str(path)])
        return status, stdout.getvalue(), stderr.getvalue()

    def test_success_prints_one_record_and_reads_the_repository_schemas(self):
        """Unusable schema files lie beside the bundle, in the working directory, where nothing may read them."""
        for folder in (self.directory, self.directory / "conformance/certificate-case-builder/schemas"):
            folder.mkdir(parents=True, exist_ok=True)
            for path in SCHEMAS.glob("*.json"):
                (folder / path.name).write_bytes(b"[]")
        with contextlib.chdir(self.directory):
            outcome = self.run_command("bundle.json", FIXTURE.read_bytes())
        self.assertEqual(
            outcome, (0, '{"cryptographic_observation": false, "evidence_class": "inert-source-proposal",'
                         ' "inert_documents": 6}\n', ""))

    def test_rejection_is_one_short_line_of_printable_ascii(self):
        """A reason is escaped first and then cut, so a long one fills exactly 200 characters."""
        key = b'"\\u001b[2J\\r\\n\xc3\xa9"'
        escapes = b'"' + b"\\u001b" * 300 + b'"'
        for name, raw, reason in (
                ("depth.json", b"[" * 33, "LIMIT_DEPTH: "),
                ("escapes.json", b"{" + escapes + b":0," + escapes + b":0}", "duplicate member: \\x1b\\x1b"),
                ("key.json", b"{" + key + b":0," + key + b":0}", "duplicate member: \\x1b[2J\\r\\n\\xe9"),
                ("number.json", b"1." + b"1" * 300000, "non-integer JSON number: 1.1"),
                ("name\x1b[2J.json", b" " * 1048577, "LIMIT_INPUT_BYTES: name\\x1b[2J.json")):
            with self.subTest(input=name):
                status, stdout, stderr = self.run_command(name, raw)
                self.assertEqual((status, stdout), (1, ""))
                self.assertTrue(stderr.startswith("invalid inert record: " + reason), stderr[:300])
                limit = len("invalid inert record: ") + 200 + 1
                self.assertLessEqual(len(stderr), limit)
                if name in ("escapes.json", "number.json"):
                    self.assertEqual(len(stderr), limit)
                self.assertRegex(stderr, r"\A[ -~]+\n\Z")

    def test_a_wrong_command_line_never_exits_0(self):
        """Asking for help is no check, so it must not look like a passed one."""
        for arguments in ([], ["-h"], ["--help"], ["--he"], ["one.json", "two.json"], ["one.json", "--help"]):
            with self.subTest(arguments=arguments), \
                    contextlib.redirect_stdout(io.StringIO()) as stdout, \
                    contextlib.redirect_stderr(io.StringIO()) as stderr:
                with self.assertRaises(SystemExit) as caught:
                    evidence.main(arguments)
                self.assertEqual((caught.exception.code, stdout.getvalue()), (2, ""))
                self.assertIn("usage: ", stderr.getvalue())

    def test_a_bundle_that_cannot_be_judged_is_a_fault_and_not_a_rejection(self):
        """Run the command on a copy of the source tree whose result schema is damaged."""
        program = self.directory / "conformance" / MODULE_PATH.name
        schemas = self.directory / SCHEMAS.relative_to(ROOT)
        shutil.copytree(SCHEMAS, schemas)
        target = schemas / "result-v1.schema.json"
        valid = target.read_bytes()
        open_object = evidence.load_record(valid)
        open_object["additionalProperties"] = True
        text_required = evidence.load_record(valid)
        text_required["required"] = "x"
        long_name = "\u00e9\x1b" + "x" * 230
        for name, schema, reason in (
                ("bundle.json", None, "FileNotFoundError: [Errno 2] "),
                ("bundle.json", b"{", "SchemaFault: result: "),
                ("bundle.json", b"[]", "SchemaFault: result: schema must be an object"),
                ("bundle.json", json.dumps(open_object).encode("ascii"),
                 "SchemaFault: result: object schema must be closed"),
                ("bundle.json", json.dumps(text_required).encode("ascii"),
                 "SchemaFault: result: schema keyword has a setting of the wrong type"),
                (long_name, valid, "FileNotFoundError: [Errno 2] ")):
            target.unlink(missing_ok=True)
            if schema is not None:
                target.write_bytes(schema)
            with self.subTest(bundle=name, reason=reason), mock.patch.object(evidence, "__file__", str(program)):
                status, stdout, stderr = self.run_command(
                    name, FIXTURE.read_bytes() if name == "bundle.json" else None)
                self.assertEqual((status, stdout), (3, ""))
                self.assertTrue(stderr.startswith("checker fault: " + reason), stderr)
                if name == long_name:
                    self.assertEqual(len(stderr), len("checker fault: ") + 200 + 1)
                self.assertRegex(stderr, r"\A[ -~]+\n\Z")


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
