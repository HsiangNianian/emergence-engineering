from __future__ import annotations

from pathlib import Path

from emergence_engineering.cli import main


def test_validate_example(capsys) -> None:  # type annotation would couple to pytest internals
    path = Path(__file__).parents[1] / "examples" / "baseline_topology.json"

    exit_code = main(["validate", str(path)])

    assert exit_code == 0
    assert '"valid": true' in capsys.readouterr().out


def test_shadow_cli_writes_candidate_and_audit(tmp_path: Path) -> None:
    root = Path(__file__).parents[1]
    candidate = tmp_path / "candidate.json"
    audit = tmp_path / "audit.jsonl"

    exit_code = main(
        [
            "mutate",
            str(root / "examples" / "baseline_topology.json"),
            str(root / "examples" / "reviewer_failover.json"),
            "--mode",
            "shadow",
            "--audit",
            str(audit),
            "--output",
            str(candidate),
        ]
    )

    assert exit_code == 0
    assert candidate.is_file()
    assert audit.is_file()
    assert '"fallback-reviewer"' in candidate.read_text(encoding="utf-8")
    assert '"outcome":"shadowed"' in audit.read_text(encoding="utf-8")
