#!/usr/bin/env python3
"""In-memory documentary mutations; no subprocesses or operational consumers."""

import importlib.util
import json
from pathlib import Path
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
            "Source status: candidate; final source approval and activation pending.",
            "Source status: approved; enforcement activated.",
        )
        self.assertTrue(CHECKER.check_documents(documents))

    def test_cargo_deferral_cannot_disappear_from_the_route_table(self) -> None:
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

    def test_another_writer_cannot_silently_join_the_selected_route_table(self) -> None:
        documents = dict(FIXTURE)
        path = "docs/agents/commit-signing.md"
        documents[path] = documents[path].replace(
            "\n## Qualification and activation",
            "| Another bot | admitted | unobserved |\n"
            "\n## Qualification and activation",
        )
        self.assertTrue(CHECKER.check_documents(documents))

    def test_conflicting_status_is_rejected_even_with_the_candidate_line_retained(self) -> None:
        documents = dict(FIXTURE)
        path = "docs/explanation/contribution-signing-compatibility.md"
        documents[path] += "Source status: approved; enforcement activated.\n"
        self.assertTrue(CHECKER.check_documents(documents))


if __name__ == "__main__":
    unittest.main()
