#!/usr/bin/env python3
"""Fixture mutations and temp-dir UTF-8 check; no subprocesses or consumers."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECKER_PATH = ROOT / "conformance/check-contribution-signing.py"
SPEC = importlib.util.spec_from_file_location("contribution_documentary", CHECKER_PATH)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)
FIXTURE = json.loads(
    (ROOT / "fixtures/contribution-signing/documentary-links.json").read_text(
        encoding="utf-8"
    )
)


class ContributionDocumentaryTests(unittest.TestCase):
    def test_complete_documentary_specimen_has_no_omissions(self) -> None:
        self.assertEqual(CHECKER.check_documents(dict(FIXTURE)), [])

    def test_local_publication_cannot_lose_its_procedure_link(self) -> None:
        documents = dict(FIXTURE)
        documents["CONTRIBUTING.md"] = "# Contributing\nDCO signoff remains required.\n"
        self.assertTrue(CHECKER.check_documents(documents))

    def test_source_candidate_cannot_claim_activation(self) -> None:
        documents = dict(FIXTURE)
        documents["docs/adr/0006-contribution-signing.md"] = documents[
            "docs/adr/0006-contribution-signing.md"
        ].replace(
            CHECKER.SOURCE_STATUS,
            "Source status: approved; enforcement activated.",
        )
        self.assertTrue(CHECKER.check_documents(documents))

    def test_cargo_route_cannot_disappear_from_the_route_table(self) -> None:
        documents = dict(FIXTURE)
        path = "docs/agents/commit-signing.md"
        documents[path] = documents[path].replace(
            "| Dependabot Cargo | first real PR before merge | pending |\n", ""
        )
        self.assertTrue(CHECKER.check_documents(documents))

    def test_missing_consumer_or_owning_document_is_rejected(self) -> None:
        for path in FIXTURE:
            with self.subTest(path=path):
                documents = dict(FIXTURE)
                documents.pop(path)
                self.assertTrue(CHECKER.check_documents(documents))

    def test_former_candidate_status_is_rejected_in_each_owning_document(self) -> None:
        former = (
            "Source status: candidate; final source approval and activation pending."
        )
        for path in CHECKER.DOCUMENT_PATHS[3:]:
            with self.subTest(path=path):
                documents = dict(FIXTURE)
                documents[path] = documents[path].replace(CHECKER.SOURCE_STATUS, former)
                self.assertEqual(
                    CHECKER.check_documents(documents),
                    [f"missing or conflicting source status: {path}"],
                )

    def test_missing_status_is_rejected_in_each_owning_document(self) -> None:
        for path in CHECKER.DOCUMENT_PATHS[3:]:
            with self.subTest(path=path):
                documents = dict(FIXTURE)
                documents[path] = documents[path].replace(
                    CHECKER.SOURCE_STATUS + "\n", ""
                )
                self.assertEqual(
                    CHECKER.check_documents(documents),
                    [f"missing or conflicting source status: {path}"],
                )

    def test_another_writer_cannot_silently_join_the_selected_route_table(self) -> None:
        path = "docs/agents/commit-signing.md"
        for row in (
            "| Another bot | admitted | unobserved |",
            "|Another bot|admitted|unobserved|",
            "Another bot | admitted | unobserved |",
            "  | Another bot | admitted | unobserved |",
        ):
            with self.subTest(row=row):
                documents = dict(FIXTURE)
                documents[path] = documents[path].replace(
                    "\n## Qualification and activation",
                    f"{row}\n\n## Qualification and activation",
                )
                self.assertEqual(
                    CHECKER.check_documents(documents),
                    ["procedure must retain the four selected writer route rows"],
                )

    def test_second_status_is_rejected_beside_the_retained_line(self) -> None:
        path = "docs/explanation/contribution-signing-compatibility.md"
        for line in (
            "Source status: approved; enforcement activated.",
            "**Source status:** approved; enforcement activated.",
            "- Source status: approved; enforcement activated.",
            "> Source status: approved; enforcement activated.",
            "  Source status: approved; enforcement activated.",
            "source status: approved; enforcement activated.",
            "**Source status**: approved; enforcement activated.",
            "__Source status__: approved; enforcement activated.",
            "`Source status`: approved; enforcement activated.",
            "Source status : approved; enforcement activated.",
            "Source  status: approved; enforcement activated.",
        ):
            with self.subTest(line=line):
                documents = dict(FIXTURE)
                documents[path] += f"{line}\n"
                self.assertEqual(
                    CHECKER.check_documents(documents),
                    [f"missing or conflicting source status: {path}"],
                )

    def test_invalid_utf8_document_reports_its_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path, content in FIXTURE.items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            (root / "CONTRIBUTING.md").write_bytes(b"# Contributing\n\xff\xfe\n")
            with self.assertRaises(SystemExit) as cm:
                CHECKER.main(root)
        message = str(cm.exception)
        self.assertIn("CONTRIBUTING.md", message)
        self.assertIn("UTF-8", message)
        self.assertNotIn("missing or empty", message)


if __name__ == "__main__":
    unittest.main()
