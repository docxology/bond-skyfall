"""Documentation link integrity: relative Markdown links and images resolve."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUTPUT = ROOT / "output"

_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def _relative_targets(markdown: str) -> list[str]:
    targets: list[str] = []
    for match in _LINK_RE.finditer(markdown):
        target = match.group(1).strip()
        if not target or target.startswith("#") or _SCHEME_RE.match(target):
            continue
        targets.append(target.split("#", 1)[0])
    return targets


def test_docs_relative_links_resolve(tmp_path: Path) -> None:
    """Every relative link under ``docs/`` resolves.

    Links into the gitignored ``output/`` tree are checked against a fresh
    generator run, so generated figures are validated without committing them.
    """
    generated = tmp_path / "output"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "z_generate_manuscript_variables.py"),
            "--output-dir",
            str(generated),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr

    broken: list[str] = []
    for doc in sorted(DOCS.rglob("*.md")):
        for target in _relative_targets(doc.read_text(encoding="utf-8")):
            resolved = (doc.parent / target).resolve()
            if resolved.is_relative_to(OUTPUT):
                generated_target = generated / resolved.relative_to(OUTPUT)
                if not generated_target.exists():
                    broken.append(f"{doc.relative_to(ROOT)} -> {target}")
            elif not resolved.exists():
                broken.append(f"{doc.relative_to(ROOT)} -> {target}")
    assert broken == [], "\n".join(broken)


def test_layer_contract_lists_every_pure_domain_module() -> None:
    """The machine-readable contract cannot drift from the facade's module set."""
    import yaml

    import skyfall

    contract = yaml.safe_load(
        (DOCS / "manuscript" / "layer_contract.yaml").read_text(encoding="utf-8")
    )
    pure_domain = contract["layer_contract"]["src"]["pure_domain"]
    assert len(pure_domain) == len(set(pure_domain))
    assert set(pure_domain) == set(skyfall.__all__)
