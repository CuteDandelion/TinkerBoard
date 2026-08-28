"""Fail CI when canonical TinkerBoard documentation drifts from source."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_DOCS = (
    ROOT / "README.md",
    ROOT / "AGENTS.md",
    ROOT / "server" / "AGENTS.md",
    ROOT / "web" / "AGENTS.md",
    ROOT / "web" / "README.md",
    ROOT / "docs" / "qa-critic.md",
)


def literal_assignments(path: Path) -> dict[str, object]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    values: dict[str, object] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        try:
            values[target.id] = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            continue
    return values


def make_targets() -> set[str]:
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    return set(re.findall(r"(?m)^([A-Za-z0-9][A-Za-z0-9_-]*):", text))


def local_markdown_links(path: Path) -> list[Path]:
    text = path.read_text(encoding="utf-8")
    links: list[Path] = []
    for raw in re.findall(r"!?(?:\[[^\]]*\])\(([^)]+)\)", text):
        target = raw.strip().strip("<>").split("#", 1)[0]
        if not target or "://" in target or target.startswith(("#", "mailto:")):
            continue
        links.append((path.parent / target).resolve())
    return links


def main() -> int:
    errors: list[str] = []
    targets = make_targets()
    llm = literal_assignments(ROOT / "server" / "app" / "llm.py")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    web_readme = (ROOT / "web" / "README.md").read_text(encoding="utf-8")
    web_agent = (ROOT / "web" / "AGENTS.md").read_text(encoding="utf-8")

    required_sections = {
        ROOT / "AGENTS.md": "## Documentation synchronization",
        ROOT / "docs" / "qa-critic.md": "## Screenshot evidence protocol",
        ROOT / "web" / "AGENTS.md": "## Screenshot QA checklist",
    }
    for path, heading in required_sections.items():
        if heading not in path.read_text(encoding="utf-8"):
            errors.append(f"{path.relative_to(ROOT)} is missing {heading!r}")

    repeated = {
        "DEFAULT_MODEL": readme,
        "DEFAULT_JUDGE_MODEL": readme,
        "JUDGE_FALLBACK_MODEL": readme,
    }
    for name, destination in repeated.items():
        value = str(llm.get(name) or "")
        if not value or value not in destination:
            errors.append(f"README.md does not match server/app/llm.py {name}={value!r}")

    timeout = llm.get("DEFAULT_TIMEOUT_S")
    if timeout is None or f"default `{float(timeout):g}`" not in readme:
        errors.append("README.md does not match server DEFAULT_TIMEOUT_S")

    context = llm.get("CONTEXT_WINDOW_TOKENS")
    if context is None or f"{int(context):,}" not in web_agent:
        errors.append("web/AGENTS.md does not match server context-window size")

    for expected in (
        "http://127.0.0.1:5173",
        "http://127.0.0.1:8000",
    ):
        if expected not in readme or expected not in web_readme:
            errors.append(f"canonical README port documentation is missing {expected}")

    make_command = re.compile(r"`make\s+([A-Za-z0-9_-]+)")
    for doc in CANONICAL_DOCS:
        if not doc.is_file():
            errors.append(f"missing canonical document: {doc.relative_to(ROOT)}")
            continue
        text = doc.read_text(encoding="utf-8")
        for target in make_command.findall(text):
            if target not in targets:
                errors.append(
                    f"{doc.relative_to(ROOT)} documents missing Make target {target!r}"
                )
        for link in local_markdown_links(doc):
            if not link.exists():
                missing = link.relative_to(ROOT) if link.is_relative_to(ROOT) else link
                errors.append(
                    f"{doc.relative_to(ROOT)} links missing local path {missing}"
                )

    workflow = ROOT / ".github" / "workflows" / "ci.yml"
    if not workflow.is_file() or "make docs-check" not in workflow.read_text(
        encoding="utf-8"
    ):
        errors.append("deterministic CI does not run make docs-check")

    if errors:
        print("Documentation synchronization failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("Documentation synchronization passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
