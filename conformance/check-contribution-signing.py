#!/usr/bin/env python3
"""Finite documentary checks; no signing, hosted verdict, or invocation proof."""

from pathlib import Path


DOCUMENT_PATHS = (
    "AGENTS.md",
    "CONTRIBUTING.md",
    "docs/agents/genesis-validation.md",
    "docs/agents/commit-signing.md",
    "docs/adr/0006-contribution-signing.md",
    "docs/explanation/contribution-signing-threats.md",
    "docs/explanation/contribution-signing-compatibility.md",
)

REQUIRED_LINKS = {
    "AGENTS.md": ("docs/agents/commit-signing.md",),
    "CONTRIBUTING.md": ("docs/agents/commit-signing.md",),
    "docs/agents/genesis-validation.md": ("commit-signing.md",),
    "docs/agents/commit-signing.md": (
        "../adr/0006-contribution-signing.md",
        "../explanation/contribution-signing-threats.md",
        "../explanation/contribution-signing-compatibility.md",
        "dco-provisioning.md",
    ),
    "docs/adr/0006-contribution-signing.md": (
        "../agents/commit-signing.md",
        "../explanation/contribution-signing-threats.md",
        "../explanation/contribution-signing-compatibility.md",
    ),
    "docs/explanation/contribution-signing-threats.md": (
        "../agents/commit-signing.md", "../adr/0006-contribution-signing.md",
    ),
    "docs/explanation/contribution-signing-compatibility.md": (
        "../agents/commit-signing.md", "../adr/0006-contribution-signing.md",
    ),
}

SOURCE_STATUS = (
    "Source status: candidate until merged; approved source on main; not activated."
)
WRITER_ROUTES = {
    "Local humans",
    "GitHub web edits and squash",
    "Dependabot GitHub Actions",
    "Dependabot Cargo",
}


_EMPHASIS = str.maketrans("", "", "*_`")


def _is_status_line(line: str) -> bool:
    """True for a 'Source status:' label, whatever its emphasis or spacing."""
    plain = " ".join(line.lower().translate(_EMPHASIS).split())
    return "source status:" in plain.replace(" :", ":")


def check_documents(documents: dict[str, str]) -> list[str]:
    """Return documentary-source omissions, without interpreting hosted state."""
    problems = []
    for path in DOCUMENT_PATHS:
        text = documents.get(path, "")
        if not text.strip():
            problems.append(f"missing or empty contribution document: {path}")
        # Only simple inline Markdown destinations are checked. This is not a
        # full Markdown parser or proof of an agent's discovery/application.
        destinations = {
            part.split(")", 1)[0].split("#", 1)[0]
            for part in text.split("](")[1:]
        }
        for target in REQUIRED_LINKS[path]:
            if target not in destinations:
                problems.append(f"missing contribution link in {path}: {target}")
        if path in DOCUMENT_PATHS[3:]:
            status_lines = [
                line for line in text.splitlines() if _is_status_line(line)
            ]
            if status_lines != [SOURCE_STATUS]:
                problems.append(f"missing or conflicting source status: {path}")
    procedure = documents.get("docs/agents/commit-signing.md", "")
    section = procedure.partition("## Writer routes\n")[2].partition("\n## ")[0]
    routes = [
        line.strip().strip("|").split("|")[0].strip()
        for line in section.splitlines()
        if "|" in line
    ]
    routes = [route for route in routes if route not in {"Route", "---"}]
    if len(routes) != 4 or set(routes) != WRITER_ROUTES:
        problems.append("procedure must retain the four selected writer route rows")
    return problems


def main(root: Path | None = None) -> None:
    base = Path(__file__).resolve().parents[1] if root is None else root
    documents: dict[str, str] = {}
    problems: list[str] = []
    for path in DOCUMENT_PATHS:
        try:
            documents[path] = (base / path).read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            problems.append(
                f"invalid UTF-8 in contribution document {path}: {exc}"
            )
    if not problems:
        problems = check_documents(documents)
    if problems:
        raise SystemExit("\n".join(problems))
    print(
        "contribution-signing documentary checks passed; "
        "no hosted, signing, activation, or consumer-invocation evidence"
    )


if __name__ == "__main__":
    main()
