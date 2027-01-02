#!/usr/bin/env python3
"""Proposed inert certificate-case record validation; its only cryptography is SHA-2 digests."""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

BASE = "io.nisavid.sacrysty.certificate-case-"
# The checker compares addresses that start here; it never fetches one.
SCHEMA_BASE = "https://sacrysty.nisavid.io/schemas/certificate-case-"
FAMILIES = ("specification", "inspection", "diagnostic", "result", "provenance", "lifecycle")
EVIDENCE_CLASS = "inert-source-proposal"
STAGES = ("implementation-packet", "review", "acceptance", "consumption", "authority",
          "execution-delivery", "post-exit-delivery", "genesis-completion",
          "evidence-review", "admission", "publication")

# Direct source-check limits. They bound this checker's own JSON inputs only.
MAX_BUNDLE_BYTES = 1048576
MAX_SCHEMA_BYTES = 262144
MAX_STRING_TOKEN_BYTES = 262144
MAX_STRING_UTF8_BYTES = 262144
MAX_DEPTH = 32
MAX_CONTAINER_ITEMS = 64

# The six accepted cases in order: id, subject, and the subject's state when the signature is made.
CASE_MEMBERS = ("id", "subject", "state_at_signature")
CASES = (
    ("certificate-live-control", "certificate", "live"),
    ("certificate-expired-at-signature", "certificate", "expired"),
    ("certificate-hard-revoked-at-signature", "certificate", "hard-revoked"),
    ("signing-subkey-live-control", "signing-subkey", "live"),
    ("signing-subkey-expired-at-signature", "signing-subkey", "expired"),
    ("signing-subkey-hard-revoked-at-signature", "signing-subkey", "hard-revoked"),
)
LIVE_CONTROLS = {subject: case_id for case_id, subject, state in CASES if state == "live"}
# What the accepted plan fixes about the packets that every case shares.
COMMON_PACKETS = {
    "primary_direct_key": {"packet": "DirectKey", "issuer": "primary", "target": "primary", "capability": "certify"},
    "subkey_binding": {"packet": "SubkeyBinding", "issuer": "primary", "target": "subkey", "capability": "sign"},
}
EMBEDDED_BINDING = {"required": True, "issuer": "subkey", "target": "primary",
                    "observation": "required-not-observed"}
REFERENCE_MEMBERS = {"identity", "family", "bytes", "sha256"}
# What the accepted rule expects of a signature made in each state.
OUTCOME_MEMBERS = ("proposed_outcome", "proposed_exit", "proposed_good", "proposed_total", "threshold")
LIVE_OUTCOME = ["verify", 0, 1, 1, 1]
REJECTED_OUTCOME = ["target-status-rejection", 1, 0, 1, 1]
EXPIRY_SECONDS = {"E": 345600, "L": 1641600}
DEFINITION_BASE = SCHEMA_BASE + "definitions/v1#/$defs/"
VALUE_TYPES = {"object": dict, "array": list, "string": str, "integer": int}
# The closed schema subset: each keyword with the type of its setting (None: checked apart).
KEYWORD_SETTINGS = {"$id": str, "$schema": str, "$defs": dict, "$ref": str, "const": None, "enum": list,
                    "type": str, "properties": dict, "required": list, "additionalProperties": None,
                    "items": None, "minItems": int, "maxItems": int, "pattern": str,
                    "minimum": int, "maximum": int}
# Each of these schema keywords takes effect only beside its own type.
KEYWORD_TYPES = {"properties": "object", "required": "object", "additionalProperties": "object",
                 "items": "array", "minItems": "array", "maxItems": "array",
                 "pattern": "string", "minimum": "integer", "maximum": "integer"}


class EvidenceError(ValueError):
    """The inert record does not satisfy the proposed source grammar."""


class SchemaFault(Exception):
    """A schema source is unusable, so no bundle can be judged against it."""


def read_bounded(path, limit):
    """Read a source file, holding at most one byte more than its limit."""
    with open(path, "rb") as source:
        data = source.read(limit + 1)
    if len(data) > limit:
        raise EvidenceError(f"LIMIT_INPUT_BYTES: {Path(path).name} exceeds {limit} bytes")
    return data


def scan_raw_limits(data):
    """Reject over-limit raw JSON before decoding; syntax stays with the loader."""
    item_counts = []
    awaiting_item = False
    in_string = escaped = False
    token_bytes = 0
    for byte in data:
        if in_string:
            if byte == 0x22 and not escaped:  # closing quote
                in_string = False
                continue
            token_bytes += 1
            if token_bytes > MAX_STRING_TOKEN_BYTES:
                raise EvidenceError(f"LIMIT_STRING_BYTES: string token exceeds {MAX_STRING_TOKEN_BYTES} bytes")
            escaped = byte == 0x5C and not escaped
            continue
        if byte in b" \t\r\n:":
            continue
        if byte == 0x2C:  # comma
            awaiting_item = True
            continue
        if byte in b"]}":
            if item_counts:
                item_counts.pop()
            awaiting_item = False
            continue
        if awaiting_item and item_counts:
            item_counts[-1] += 1
            if item_counts[-1] > MAX_CONTAINER_ITEMS:
                raise EvidenceError(f"LIMIT_COLLECTION_ITEMS: container exceeds {MAX_CONTAINER_ITEMS} items")
        awaiting_item = False
        if byte == 0x22:
            in_string = True
            token_bytes = 0
        elif byte in b"[{":
            if len(item_counts) == MAX_DEPTH:
                raise EvidenceError(f"LIMIT_DEPTH: nesting exceeds {MAX_DEPTH} levels")
            item_counts.append(0)
            awaiting_item = True


def check_decoded_limits(value, depth=1):
    """Measure the same limits again on the decoded values the checker uses."""
    if type(value) is str:
        if len(value.encode("utf-8", "surrogatepass")) > MAX_STRING_UTF8_BYTES:
            raise EvidenceError(f"LIMIT_STRING_BYTES: decoded string exceeds {MAX_STRING_UTF8_BYTES} bytes")
    elif type(value) in (dict, list):
        if depth > MAX_DEPTH:
            raise EvidenceError(f"LIMIT_DEPTH: decoded nesting exceeds {MAX_DEPTH} levels")
        if len(value) > MAX_CONTAINER_ITEMS:
            raise EvidenceError(f"LIMIT_COLLECTION_ITEMS: decoded container exceeds {MAX_CONTAINER_ITEMS} items")
        if type(value) is dict:
            for key in value:
                check_decoded_limits(key, depth + 1)
            value = value.values()
        for item in value:
            check_decoded_limits(item, depth + 1)


def load_record(data):
    """Read limited JSON source bytes; this does not validate a certificate."""
    def members(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise EvidenceError(f"duplicate member: {name}")
            result[name] = value
        return result

    def reject_number(value):
        raise EvidenceError(f"non-integer JSON number: {value}")

    def integer(value):
        digits = value[1:] if value.startswith("-") else value
        maximum = "9007199254740991"
        if len(digits) > len(maximum) or (len(digits) == len(maximum) and digits > maximum):
            raise EvidenceError("JSON integer outside exact safe domain")
        return int(value)

    scan_raw_limits(data)
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=members,
                           parse_int=integer, parse_float=reject_number, parse_constant=reject_number)
        check_decoded_limits(value)
        _json_value(value)
        return value
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise EvidenceError(str(error)) from error


def _json_value(value):
    """Closed JSON value domain shared by parsing and canonical serialization."""
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise EvidenceError("JSON object member must be a string")
            _json_value(key)
            _json_value(item)
    elif type(value) is list:
        for item in value:
            _json_value(item)
    elif type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeError as error:
            raise EvidenceError("unpaired surrogate in JSON string") from error
    elif type(value) is int:
        if abs(value) > 9007199254740991:
            raise EvidenceError("JSON integer outside exact safe domain")
    elif value is not None and type(value) is not bool:
        raise EvidenceError("unsupported JSON value type")


def canonical_bytes(value):
    """Proposed canonical record bytes: sorted ASCII JSON, compact, one LF."""
    _json_value(value)
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def load_schemas(directory):
    """Read seven fixed local schema sources; references never fetch remote data."""
    schemas = {}
    for name in ("definitions",) + FAMILIES:
        try:
            schemas[name] = load_record(read_bounded(Path(directory) / (name + "-v1.schema.json"), MAX_SCHEMA_BYTES))
        except EvidenceError as error:
            raise SchemaFault(f"{name}: {error}") from error
    return schemas


def _instant(value):
    """Parse the one accepted spelling of a whole-second UTC instant."""
    spelling = "[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
    if type(value) is str and re.fullmatch(spelling, value):
        try:
            return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:  # no such date or time of day
            pass
    raise EvidenceError("specification time is not a whole-second UTC instant")


def check_time_equations(specification):
    """Derive the time plan from the specification body; equal prose is not enough."""
    times = specification["times"]
    at = {name: _instant(value) for name, value in times.items()}
    seconds = {name: int((at[name] - at["C"]).total_seconds()) for name in EXPIRY_SECONDS}
    construction = specification["construction"]
    signature = construction["signature_form"]
    verifier = specification["verifier"]
    date = times["T"][:10].replace("-", "")
    equations = [
        ("C < U < E", at["C"] < at["U"] < at["E"]),
        ("E = R", at["E"] == at["R"]),
        ("R < S < T < L", at["R"] < at["S"] < at["T"] < at["L"]),
    ]
    for name, expected in EXPIRY_SECONDS.items():
        equations += [
            (f"{name} - C = {expected} seconds", seconds[name] == expected),
            (f"expiry_seconds_from_C.{name} = {name} - C",
             specification["expiry_seconds_from_C"][name] == seconds[name]),
        ]
    equations += [
        ("construction.created_at = C", construction["created_at"] == times["C"]),
        ("construction.signature_form.created_at = S", signature["created_at"] == times["S"]),
        ("construction.signature_form.expires_at = null", signature["expires_at"] is None),
    ]
    for name, control in construction["common_control_lifetimes"].items():
        prefix = f"construction.common_control_lifetimes.{name}"
        equations += [
            (f"{prefix}.created_at = C", control["created_at"] == times["C"]),
            (f"{prefix}.expires_at = L", control["expires_at"] == times["L"]),
            (f"{prefix}.duration_seconds_from_C = L - C", control["duration_seconds_from_C"] == seconds["L"]),
        ]
    equations += [
        ("verifier.signature_liveness_at = T", verifier["signature_liveness_at"] == times["T"]),
        ("verifier.time = T as a date", verifier["time"] == date),
        ("verifier.policy_as_of = T as a date", verifier["policy_as_of"] == date),
        ("verifier.not_before = null", verifier["not_before"] is None),
        ("verifier.not_after = null", verifier["not_after"] is None),
    ]
    for equation, holds in equations:
        if not holds:
            raise EvidenceError("specification time equation differs: " + equation)


def derive_inspection_rows(specification):
    """Derive every complete inspection row from one specification body."""
    def underivable(detail):
        raise EvidenceError("JOIN_INSPECTION_SPECIFICATION: " + detail)

    times = specification["times"]
    construction = specification["construction"]
    policy = construction["status_policy"]
    lifetimes = construction["common_control_lifetimes"]
    binding = lifetimes["subkey_binding"]["embedded_primary_key_binding"]
    for name, accepted in COMMON_PACKETS.items():
        if canonical_bytes({member: lifetimes[name][member] for member in accepted}) != canonical_bytes(accepted):
            underivable(f"{name} is not the accepted common packet")
    if canonical_bytes({member: binding[member] for member in EMBEDDED_BINDING}) != canonical_bytes(EMBEDDED_BINDING):
        underivable("the embedded primary-key binding is not the required one")
    if policy["re_legitimation"] is not False:
        underivable("the status policy allows re-legitimation")
    if policy["independent_other_subject_meaning"] != "independent-metadata-only":
        underivable("the other subject's meaning is not independent metadata")
    if policy["hard_revocation_reason"] != "KeyCompromised":
        underivable("the hard revocation reason is not KeyCompromised")
    if construction["signature_form"]["signer_role"] != "subkey":
        underivable("the signer is not the signing subkey")
    controls = {"certificate": ("primary_direct_key", "subkey_binding", "KeyRevocation"),
                "signing-subkey": ("subkey_binding", "primary_direct_key", "SubkeyRevocation")}

    cases = specification["cases"]
    if [tuple(case[member] for member in CASE_MEMBERS) for case in cases] != list(CASES):
        underivable("the cases are not the six accepted ones in their order")

    rows = []
    for case in cases:
        own_name, other_name, revocation_packet = controls[case["subject"]]
        own, other = lifetimes[own_name], lifetimes[other_name]
        if not _instant(other["created_at"]) <= _instant(times["S"]) < _instant(other["expires_at"]):
            underivable("the other subject's common status does not cover S")
        delta = dict(packet="none", issuer="none", target="none", created_at=None,
                     expires_at=None, capability=None, reason=None, added_packet_count=0)
        state = case["state_at_signature"]
        is_control = state == "live"
        if case["family"] != case["subject"]:
            underivable("a row's family is not its subject")
        if case["control"] != LIVE_CONTROLS[case["subject"]]:
            underivable("a row's control is not the live row of its subject")
        if not is_control:
            delta.update(issuer=own["issuer"], target=own["target"], added_packet_count=1)
        if state == "expired":
            # The replacement keeps the capability of the common packet it replaces.
            delta.update(packet=own["packet"], created_at=times["U"], expires_at=times["E"],
                         capability=own["capability"])
        elif state == "hard-revoked":
            delta.update(packet=revocation_packet, created_at=times["R"],
                         reason=policy["hard_revocation_reason"])
        outcome = LIVE_OUTCOME if is_control else REJECTED_OUTCOME
        if canonical_bytes([case[name] for name in OUTCOME_MEMBERS]) != canonical_bytes(outcome):
            underivable("a row's proposed outcome does not follow from its state")
        rows.append({
            "case_id": case["id"],
            "family": case["family"],
            "subject": case["subject"],
            "control": case["control"],
            "state_at_signature": state,
            "independent_other_subject": "live",
            "actual_signer_role": construction["signature_form"]["signer_role"],
            "embedded_primary_key_binding": binding["observation"],
            "delta": delta,
            "common_inputs": ["payload", "signature", "common-packets"],
            "isolation": "control" if is_control else "equal-common-bytes-plus-one-status-packet",
        })
    return rows


class EvidenceValidator:
    """Validate proposed inert record grammar. No OpenPGP or authority validation."""

    def __init__(self, schemas):
        if set(schemas) != {"definitions", *FAMILIES}:
            raise SchemaFault("exactly the seven local schemas are required")
        self.schemas = schemas
        self._walked = set()  # definitions already accepted, so that each is walked once
        for family, schema in schemas.items():
            self._check_schema(schema, family)
            if schema.get("$id") != SCHEMA_BASE + family + "/v1":
                raise SchemaFault("schema identity differs from versioned family")
            if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
                raise SchemaFault("schema dialect differs")
        if schemas["lifecycle"]["properties"]["body"]["properties"]["stage"]["enum"] != list(STAGES):
            raise SchemaFault("lifecycle schema stages differ from the checker's order")

    def _check_schema(self, schema, location, references=()):
        """Refuse a schema outside the closed subset, also where no bundle would reach it."""
        if type(schema) is not dict:
            raise SchemaFault(f"{location}: schema must be an object")
        for keyword, setting in schema.items():
            if keyword not in KEYWORD_SETTINGS:
                raise SchemaFault(f"{location}: unsupported schema keyword")
            if keyword == "$defs" and schema is not self.schemas["definitions"]:
                raise SchemaFault(f"{location}: only the definitions schema may hold definitions")
            if KEYWORD_SETTINGS[keyword] not in (None, type(setting)):
                raise SchemaFault(f"{location}: schema keyword has a setting of the wrong type")
        if "$ref" in schema:
            reference = schema["$ref"]
            if set(schema) != {"$ref"} or not reference.startswith(DEFINITION_BASE):
                raise SchemaFault(f"{location}: only closed local definition references are supported")
            name = reference[len(DEFINITION_BASE):]
            if name in references:
                raise SchemaFault(f"{location}: definition {name} refers to itself")
            definition = self.schemas["definitions"].get("$defs", {}).get(name)
            if definition is None:
                raise SchemaFault(f"{location}: unknown definition {name}")
            if name not in self._walked:
                self._check_schema(definition, location, (*references, name))
                self._walked.add(name)
            return
        kind = schema.get("type")
        if any(KEYWORD_TYPES.get(keyword, kind) != kind for keyword in schema):
            raise SchemaFault(f"{location}: schema keyword does not apply to its type")
        if kind is not None and kind not in VALUE_TYPES:
            raise SchemaFault(f"{location}: unsupported schema type")
        if kind == "object":
            if schema.get("additionalProperties") is not False:
                raise SchemaFault(f"{location}: object schema must be closed")
            properties = schema.get("properties", {})
            if any(name not in list(properties) for name in schema.get("required", [])):
                raise SchemaFault(f"{location}: required member is not a property")
            for name, member in properties.items():
                self._check_schema(member, f"{location}/{name}", references)
        elif kind == "array":
            if "items" not in schema:
                raise SchemaFault(f"{location}: array schema must describe its items")
            self._check_schema(schema["items"], location + "/items", references)
        elif "pattern" in schema:
            try:
                re.compile(schema["pattern"])
            except re.error as error:
                raise SchemaFault(f"{location}: pattern does not compile") from error
        for name, definition in schema.get("$defs", {}).items():
            self._check_schema(definition, f"{location}/$defs/{name}", (name,))

    def _check(self, value, schema, location):
        """Judge one value by a schema that `_check_schema` has accepted."""
        if "$ref" in schema:
            schema = self.schemas["definitions"]["$defs"][schema["$ref"][len(DEFINITION_BASE):]]
            return self._check(value, schema, location)
        kind = schema.get("type")
        if "const" in schema and canonical_bytes(value) != canonical_bytes(schema["const"]):
            raise EvidenceError(f"{location}: fixed contract value differs")
        if "enum" in schema and not any(canonical_bytes(value) == canonical_bytes(v) for v in schema["enum"]):
            raise EvidenceError(f"{location}: value outside closed domain")
        if kind is not None and type(value) is not VALUE_TYPES[kind]:
            raise EvidenceError(f"{location}: expected {kind}")
        if kind == "object":
            properties = schema.get("properties", {})
            if set(schema.get("required", [])) - value.keys():
                raise EvidenceError(f"{location}: required member missing")
            if value.keys() - properties.keys():
                raise EvidenceError(f"{location}: unknown member")
            for key, item in value.items():
                self._check(item, properties[key], location + "/" + key)
        elif kind == "array":
            if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", len(value)):
                raise EvidenceError(f"{location}: array length outside domain")
            for index, item in enumerate(value):
                self._check(item, schema["items"], f"{location}/{index}")
        elif kind == "string" and "pattern" in schema:
            if re.fullmatch(schema["pattern"], value) is None:
                raise EvidenceError(f"{location}: string outside domain")
        elif kind == "integer":
            if value < schema.get("minimum", value) or value > schema.get("maximum", value):
                raise EvidenceError(f"{location}: integer outside domain")

    def validate_document(self, record):
        """Validate one document structurally; joined references require a bundle."""
        if type(record) is not dict:
            raise EvidenceError("record must be an object")
        _json_value(record)
        family = next((f for f in FAMILIES if record.get("schema") == BASE + f + "/v1"), None)
        if family is None:
            raise EvidenceError("unknown certificate-case record family/version")
        self._check(record, self.schemas[family], family)
        return family

    def _join_inspection(self, inspection, specification):
        expected = derive_inspection_rows(specification)
        if canonical_bytes(inspection["cases"]) != canonical_bytes(expected):
            raise EvidenceError("JOIN_INSPECTION_SPECIFICATION: rows differ from the specification")

    def _join_diagnostic(self, diagnostic, specification):
        projected = [[sample[name] for name in ("case_id", "good", "total", "threshold")]
                     for sample in diagnostic["samples"]]
        expected = [[case[name] for name in ("id", "proposed_good", "proposed_total", "threshold")]
                    for case in specification["cases"]]
        if canonical_bytes(projected) != canonical_bytes(expected):
            raise EvidenceError("JOIN_DIAGNOSTIC_SPECIFICATION: samples differ from the specification")

    def _join_result(self, result, specification, inspection, diagnostic):
        target = canonical_bytes(result["specification"])
        if any(canonical_bytes(record["specification"]) != target for record in (inspection, diagnostic)):
            raise EvidenceError("JOIN_RESULT_SPECIFICATION: records name different specifications")
        if canonical_bytes(result["cases"]) != canonical_bytes(specification["cases"]):
            raise EvidenceError("JOIN_RESULT_SPECIFICATION: rows differ from the specification")

    def validate_bundle(self, bundle):
        """Check an ordered bundle of authored records, without constructing material."""
        check_decoded_limits(bundle)
        _json_value(bundle)
        if type(bundle) is not dict or set(bundle) != {"schema", "evidence_class", "sources", "records"}:
            raise EvidenceError("bundle has wrong members")
        if bundle["schema"] != BASE + "inert-bundle/v1" or bundle["evidence_class"] != EVIDENCE_CLASS:
            raise EvidenceError("only inert-source-proposal bundles are supported")
        if type(bundle["sources"]) is not list or type(bundle["records"]) is not list:
            raise EvidenceError("bundle sources/records must be ordered arrays")
        available = {}
        declared_aliases = set()
        def register(identity, family, data, record=None):
            self._check(identity, self.schemas["definitions"]["$defs"]["identity"], "identity")
            if identity in available:
                raise EvidenceError("repeated artifact identity")
            if identity in declared_aliases:
                raise EvidenceError("artifact identity collides with a provenance alias")
            available[identity] = dict(family=family, bytes=len(data),
                                       sha256=hashlib.sha256(data).hexdigest(), record=record, data=data)

        def resolve(reference):
            """Check a reference where it is read, whatever shape the schema gives it."""
            if type(reference) is not dict or set(reference) != REFERENCE_MEMBERS:
                raise EvidenceError("reference has wrong members")
            if type(reference["identity"]) is not str:
                raise EvidenceError("reference identity must be a string")
            target = available.get(reference["identity"])
            if target is None:
                raise EvidenceError("reference is not backward to an available artifact")
            for field in ("family", "bytes", "sha256"):
                if reference[field] != target[field]:
                    raise EvidenceError(f"reference {field} differs from frozen body")
            return target

        for entry in bundle["sources"]:
            if type(entry) is not dict or set(entry) != {"identity", "family", "content_utf8"}:
                raise EvidenceError("public source has wrong members")
            if entry["family"] != "public-source" or type(entry["content_utf8"]) is not str:
                raise EvidenceError("source must be public UTF-8 text")
            register(entry["identity"], "public-source", entry["content_utf8"].encode("utf-8"))
        def referenced_body(reference, family):
            """Return the body of the record that a reference names."""
            target = resolve(reference)
            if target["family"] != family:
                raise EvidenceError(f"reference names another family than {family}")
            return target["record"]["body"]

        seen = set()
        lifecycle_stages = set()
        for entry in bundle["records"]:
            if type(entry) is not dict or set(entry) != {"identity", "record"}:
                raise EvidenceError("record wrapper has wrong members")
            family = self.validate_document(entry["record"])
            if family == "specification":
                payload = entry["record"]["body"]["payload"]
                source = available.get(payload["path"])
                if (source is None or source["family"] != "public-source"
                        or source["bytes"] != payload["bytes"] or source["sha256"] != payload["sha256"]
                        or hashlib.sha512(source["data"]).hexdigest() != payload["sha512"]):
                    raise EvidenceError("public payload identity differs from fixed specification")
                check_time_equations(entry["record"]["body"])
            elif family == "inspection":
                body = entry["record"]["body"]
                self._join_inspection(body, referenced_body(body["specification"], "specification"))
            elif family == "diagnostic":
                body = entry["record"]["body"]
                self._join_diagnostic(body, referenced_body(body["specification"], "specification"))
                for sample in body["samples"]:
                    data = sample["text"].encode("utf-8")
                    last_end = 0
                    for span in sample["spans"]:
                        start, end = span["start"], span["end"]
                        if not (last_end <= start < end <= len(data)):
                            raise EvidenceError("diagnostic span is not ordered, disjoint and within UTF-8 bytes")
                        try:
                            data[:start].decode("utf-8")
                            data[:end].decode("utf-8")
                        except UnicodeError as error:
                            raise EvidenceError("diagnostic span splits UTF-8") from error
                        last_end = end
            elif family == "result":
                # Both dependencies are already registered, so their own joins passed.
                body = entry["record"]["body"]
                self._join_result(body, *(referenced_body(body[name], name)
                                          for name in ("specification", "inspection", "diagnostic")))
            elif family == "provenance":
                body = entry["record"]["body"]
                if seen != {"specification", "inspection", "diagnostic", "result"}:
                    raise EvidenceError("provenance must follow all four construction-record families"
                                        " and come before every lifecycle record")
                names, aliases = set(), set()
                for item in body["entries"]:
                    reference = item["artifact"]
                    resolve(reference)
                    identity = reference["identity"]
                    expected_class = "public-source" if reference["family"] == "public-source" else EVIDENCE_CLASS
                    if item["classification"] != expected_class:
                        raise EvidenceError("provenance classification differs from family")
                    if identity in names or len(set(item["roles"])) != len(item["roles"]):
                        raise EvidenceError("provenance identity/role repeated")
                    names.add(identity)
                    for alias in item["aliases"]:
                        if alias in aliases or alias in available or alias == entry["identity"]:
                            raise EvidenceError("provenance alias collides with an artifact or alias")
                        aliases.add(alias)
                if names != set(available):
                    raise EvidenceError("provenance omits or adds an earlier artifact")
                declared_aliases.update(aliases)
            elif family == "lifecycle":
                body = entry["record"]["body"]
                stage = body["stage"]
                referenced_body(body["subject"], "specification")
                index = STAGES.index(stage)
                predecessors = body["predecessors"]
                if len(predecessors) != (0 if index == 0 else 1):
                    raise EvidenceError("lifecycle predecessor cardinality differs")
                if predecessors:
                    previous = referenced_body(predecessors[0], "lifecycle")
                    if previous["stage"] != STAGES[index - 1] or previous["subject"] != body["subject"]:
                        raise EvidenceError("lifecycle predecessor stage/subject differs")
                key = (body["subject"]["identity"], stage)
                if key in lifecycle_stages:
                    raise EvidenceError("lifecycle stage cannot replace an immutable earlier stage")
                lifecycle_stages.add(key)
            if family in seen and family != "lifecycle":
                raise EvidenceError("repeated singleton record family")
            seen.add(family)
            register(entry["identity"], family, canonical_bytes(entry["record"]), entry["record"])
        if seen != set(FAMILIES):
            raise EvidenceError("bundle must include all six inert record families")
        return len(bundle["records"])


def check_bundle(path, schema_directory):
    """Run the whole source check on one bundle file; return its record count."""
    validator = EvidenceValidator(load_schemas(schema_directory))
    return validator.validate_bundle(load_record(read_bounded(path, MAX_BUNDLE_BYTES)))


def _report(prefix, reason):
    """Print one line; the reason can quote the input, so escape and shorten it."""
    print(f"{prefix}: {ascii(reason)[1:-1][:200]}", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parent.parent
    try:
        count = check_bundle(args.bundle, root / "conformance/certificate-case-builder/schemas")
    except EvidenceError as error:
        _report("invalid inert record", str(error))
        return 1
    except Exception as error:  # the bundle was not judged, so this is not a rejection
        _report("checker fault", f"{type(error).__name__}: {error}")
        return 3
    print(json.dumps({"evidence_class": EVIDENCE_CLASS, "inert_documents": count,
                      "cryptographic_observation": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
