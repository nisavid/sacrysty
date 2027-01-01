#!/usr/bin/env python3
"""Proposed inert certificate-case record validation; no cryptographic operations."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

BASE = "io.nisavid.sacrysty.certificate-case-"
FAMILIES = ("specification", "inspection", "diagnostic", "result", "provenance", "lifecycle")
EVIDENCE_CLASS = "inert-source-proposal"
STAGES = ("implementation-packet", "review", "acceptance", "consumption", "authority",
          "execution-delivery", "post-exit-delivery", "genesis-completion",
          "evidence-review", "admission", "publication")


class EvidenceError(ValueError):
    """The inert record does not satisfy the proposed source grammar."""


def load_record(data):
    """Read JSON source bytes; this does not validate a certificate."""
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

    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=members,
                           parse_int=integer, parse_float=reject_number, parse_constant=reject_number)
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
    return {name: load_record((Path(directory) / (name + "-v1.schema.json")).read_bytes())
            for name in ("definitions",) + FAMILIES}


class EvidenceValidator:
    """Validate proposed inert record grammar. No OpenPGP or authority validation."""

    def __init__(self, schemas):
        if set(schemas) != {"definitions", *FAMILIES}:
            raise EvidenceError("exactly the seven local schemas are required")
        self.schemas = schemas
        for family, schema in schemas.items():
            if schema.get("$id") != BASE + family + "/v1":
                raise EvidenceError("schema identity differs from versioned family")
            if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
                raise EvidenceError("schema dialect differs")

    def _check(self, value, schema, location):
        supported = {"$id", "$schema", "$defs", "$ref", "const", "enum", "type",
                     "properties", "required", "additionalProperties", "items",
                     "minItems", "maxItems", "uniqueItems", "minimum", "maximum", "pattern"}
        if set(schema) - supported:
            raise EvidenceError(f"{location}: unsupported schema keyword")
        if "$ref" in schema:
            prefix = "definitions-v1.schema.json#/$defs/"
            reference = schema["$ref"]
            if set(schema) != {"$ref"} or not reference.startswith(prefix):
                raise EvidenceError(f"{location}: only closed local definition references are supported")
            name = reference[len(prefix):]
            definition = self.schemas["definitions"].get("$defs", {}).get(name)
            if definition is None:
                raise EvidenceError(f"{location}: unknown definition {name}")
            return self._check(value, definition, location)
        if "const" in schema and canonical_bytes(value) != canonical_bytes(schema["const"]):
            raise EvidenceError(f"{location}: fixed contract value differs")
        if "enum" in schema and not any(canonical_bytes(value) == canonical_bytes(v) for v in schema["enum"]):
            raise EvidenceError(f"{location}: value outside closed domain")
        kind = schema.get("type")
        types = {"object": dict, "array": list, "string": str, "integer": int}
        if kind is not None and (kind not in types or type(value) is not types[kind]):
            raise EvidenceError(f"{location}: expected {kind}")
        if kind == "object":
            properties = schema.get("properties", {})
            if set(schema.get("required", [])) - value.keys():
                raise EvidenceError(f"{location}: required member missing")
            if schema.get("additionalProperties") is not False:
                raise EvidenceError(f"{location}: object schema must be closed")
            if value.keys() - properties.keys():
                raise EvidenceError(f"{location}: unknown member")
            for key, item in value.items():
                self._check(item, properties[key], location + "/" + key)
        elif kind == "array":
            if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", len(value)):
                raise EvidenceError(f"{location}: array length outside domain")
            if schema.get("uniqueItems") and len({canonical_bytes(v) for v in value}) != len(value):
                raise EvidenceError(f"{location}: repeated item")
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

    def validate_bundle(self, bundle):
        """Check an ordered bundle of authored records, without constructing material."""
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

        def references(value):
            if type(value) is dict:
                if set(value) == {"identity", "family", "bytes", "sha256"}:
                    target = available.get(value["identity"])
                    if target is None:
                        raise EvidenceError("reference is not backward to an available artifact")
                    for field in ("family", "bytes", "sha256"):
                        if value[field] != target[field]:
                            raise EvidenceError(f"reference {field} differs from frozen body")
                else:
                    for item in value.values():
                        references(item)
            elif type(value) is list:
                for item in value:
                    references(item)

        for entry in bundle["sources"]:
            if type(entry) is not dict or set(entry) != {"identity", "family", "content_utf8"}:
                raise EvidenceError("public source has wrong members")
            if entry["family"] != "public-source" or type(entry["content_utf8"]) is not str:
                raise EvidenceError("source must be public UTF-8 text")
            register(entry["identity"], "public-source", entry["content_utf8"].encode("utf-8"))
        seen = set()
        lifecycle_stages = set()
        for entry in bundle["records"]:
            if type(entry) is not dict or set(entry) != {"identity", "record"}:
                raise EvidenceError("record wrapper has wrong members")
            family = self.validate_document(entry["record"])
            references(entry["record"]["body"])
            if family == "specification":
                payload = entry["record"]["body"]["payload"]
                source = available.get(payload["path"])
                if (source is None or source["family"] != "public-source"
                        or source["bytes"] != payload["bytes"] or source["sha256"] != payload["sha256"]
                        or hashlib.sha512(source["data"]).hexdigest() != payload["sha512"]):
                    raise EvidenceError("public payload identity differs from fixed specification")
            elif family == "diagnostic":
                body = entry["record"]["body"]
                specification = available[body["specification"]["identity"]]["record"]["body"]
                for sample, case in zip(body["samples"], specification["cases"]):
                    if sample["case_id"] != case["id"] or sample["good"] != case["proposed_good"]:
                        raise EvidenceError("diagnostic case order/count join differs")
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
            elif family == "provenance":
                body = entry["record"]["body"]
                if seen != {"specification", "inspection", "diagnostic", "result"}:
                    raise EvidenceError("provenance must follow all four construction-record families")
                names, aliases = set(), set()
                for item in body["entries"]:
                    reference = item["artifact"]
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
                index = STAGES.index(stage)
                predecessors = body["predecessors"]
                if len(predecessors) != (0 if index == 0 else 1):
                    raise EvidenceError("lifecycle predecessor cardinality differs")
                if predecessors:
                    previous = available[predecessors[0]["identity"]]["record"]["body"]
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="authored inert bundle JSON; no crypto input")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    try:
        validator = EvidenceValidator(load_schemas(root / "conformance/certificate-case-builder/schemas"))
        count = validator.validate_bundle(load_record(args.bundle.read_bytes()))
    except (EvidenceError, OSError, UnicodeError, RecursionError) as error:
        print(f"invalid inert record: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"evidence_class": "source-only", "inert_documents": count,
                      "cryptographic_observation": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
