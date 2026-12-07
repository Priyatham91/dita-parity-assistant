"""Replay the writer-approved historical runs and report drift.

Run from the repository root with:
    python evaluation/replay_approved_runs.py

The replay writes only to temporary directories. It compares operation
counts and canonical XML for every topic the original run wrote.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.article_html_parser import expand_blocks_for_diff, parse_help_center_html
from app.diff_engine import diff
from app.map_parser import parse_ditamap_entries, parse_reltable_entries
from app.patch_engine import ResultCategory, apply_ops
from app.publication_reconstructor import reconstruct

RUN_ROOTS = (ROOT / "output" / "runs", ROOT / "dist" / "output" / "runs")
REFERENCE_RUN_IDS = {
    "20260610_145635_0180db",
    "20260610_164146_271390",
    "20260610_170353_bbae5a",
    "20260611_132030_9f92e8",
    "20260612_104609_121476",
}
COUNT_FIELDS = {
    "total": "Total ops processed",
    "applied": "Applied",
    "skipped": "Skipped (safety)",
    "detected": "Detected (manual)",
    "map_edits": "Map edits (reltable)",
    "warnings": "Applied with warnings",
    "files_written": "Files written",
}


def read_reference_counts(report_path: Path) -> dict[str, int]:
    report = report_path.read_text(encoding="utf-8", errors="replace")
    counts: dict[str, int] = {}
    for key, label in COUNT_FIELDS.items():
        match = re.search(rf"^{re.escape(label)}:\s+(\d+)\s*$", report, re.M)
        if not match:
            raise ValueError(f"Missing '{label}' in {report_path}")
        counts[key] = int(match.group(1))
    return counts


def operation_counts(report) -> dict[str, int]:
    counts = Counter(result.category.value for result in report.results)
    return {
        "total": len(report.results),
        "applied": counts[ResultCategory.APPLIED.value],
        "skipped": counts[ResultCategory.SKIPPED.value],
        "detected": counts[ResultCategory.DETECTED.value],
        "map_edits": counts[ResultCategory.MAP_EDIT.value],
        "warnings": sum(
            bool(result.warning)
            for result in report.results
            if result.category == ResultCategory.APPLIED
        ),
        "files_written": len(report.files_written),
    }


def canonical_xml(path: Path) -> str:
    return ET.canonicalize(xml_data=path.read_text(encoding="utf-8"))


def replay(run_dir: Path) -> dict:
    inputs = run_dir / "inputs"
    approved_outputs = run_dir / "outputs"
    maps = sorted(inputs.glob("*.ditamap"))
    article_path = inputs / "article_source.html"
    report_path = approved_outputs / "patch_report.txt"
    if len(maps) != 1 or not article_path.is_file() or not report_path.is_file():
        raise ValueError(f"Expected one map, saved HTML, and patch report in {run_dir}")

    map_path = maps[0]
    reference = read_reference_counts(report_path)
    map_entries = parse_ditamap_entries(map_path)
    reltable_entries = parse_reltable_entries(map_path)
    publication = reconstruct(map_entries)
    html = article_path.read_text(encoding="utf-8", errors="replace")
    article_blocks = parse_help_center_html(html)
    updated_text, article_origins = expand_blocks_for_diff(article_blocks)
    operations = diff(publication, updated_text, article_blocks=article_origins)

    with tempfile.TemporaryDirectory(prefix="dita-parity-replay-") as temp:
        replay_dir = Path(temp)
        actual = apply_ops(
            operations,
            replay_dir,
            article_blocks=article_origins,
            publication=publication,
            reltable_entries=reltable_entries,
        )
        current = operation_counts(actual)
        expected_names = {
            path.name for path in approved_outputs.glob("*.dita")
        }
        actual_paths = {path.name: path for path in actual.files_written}
        actual_names = set(actual_paths)
        common_names = expected_names & actual_names
        xml_matches = {
            name: canonical_xml(approved_outputs / name) == canonical_xml(actual_paths[name])
            for name in sorted(common_names)
        }
        return {
            "run_id": run_dir.name,
            "reference": reference,
            "replay": current,
            "counts_match": reference == current,
            "expected_dita_outputs": sorted(expected_names),
            "replayed_dita_outputs": sorted(actual_names),
            "xml_matches": xml_matches,
            "missing_outputs": sorted(expected_names - actual_names),
            "unexpected_outputs": sorted(actual_names - expected_names),
            "in_sync": (
                reference == current
                and expected_names == actual_names
                and all(xml_matches.values())
            ),
            "needs_review": not (
                reference == current
                and expected_names == actual_names
                and all(xml_matches.values())
            ),
        }


def main() -> int:
    run_dirs = [
        run_dir
        for parent in RUN_ROOTS
        if parent.is_dir()
        for run_dir in sorted(parent.iterdir())
        if run_dir.is_dir() and run_dir.name in REFERENCE_RUN_IDS
    ]
    results = [replay(run_dir) for run_dir in run_dirs]
    reference_totals = {
        key: sum(item["reference"][key] for item in results)
        for key in COUNT_FIELDS
    }
    replay_totals = {
        key: sum(item["replay"][key] for item in results)
        for key in COUNT_FIELDS
    }
    output = {
        "dataset": "writer-approved historical runs",
        "writer_approval": "all reported changes were approved by the writers",
        "runs": results,
        "runs_checked": len(results),
        "runs_in_sync": sum(item["in_sync"] for item in results),
        "runs_needing_review": sum(item["needs_review"] for item in results),
        "reference_totals": reference_totals,
        "replay_totals": replay_totals,
        "replay_auto_apply_rate_pct": round(
            100 * replay_totals["applied"] / replay_totals["total"], 1
        ) if replay_totals["total"] else 0,
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
