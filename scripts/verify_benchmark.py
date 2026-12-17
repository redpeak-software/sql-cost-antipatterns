#!/usr/bin/env python3
"""Run one advisory QueryTroll review per SQL file and check the JSON report."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
GATE = Path(os.environ.get("QUERYTROLL_DIR", ROOT.parent / "snowflake-cost-gate")).resolve()

# Each tuple lists all findings expected from the bad model, including co-triggers.
CASES = {
    "01_forced_refresh": ("snowflake", ("SCG001", "SCG003")),
    "02_lost_guard": ("snowflake", ("SCG002", "SCG003")),
    "03_wide_rebuild": ("snowflake", ("SCG003", "SCG008", "SCG009")),
    "04_catalog_product": ("snowflake", ("SCG004", "SCG005")),
    "05_warehouse_size": ("snowflake", ("SCG006",)),
    "06_sort_before_rollup": ("snowflake", ("SCG007",)),
    "07_partition_key": ("bigquery", ("BQ001",)),
    "08_preview_limit": ("bigquery", ("BQ002", "BQ005")),
    "09_page_lookup": ("bigquery", ("BQ003",)),
    "10_merge_target": ("bigquery", ("BQ001", "BQ004")),
}


def check_inventory():
    paths = {p.relative_to(ROOT / "cases") for p in (ROOT / "cases").rglob("*.sql")}
    expected = {Path(case) / file for case in CASES for file in ("bad.sql", "fixed.sql")}
    if len(CASES) != 10 or paths != expected:
        raise ValueError(f"Expected ten pairs. Unexpected or missing files: {sorted(paths ^ expected)}")
    if not (GATE / "run.py").is_file():
        raise FileNotFoundError("Set QUERYTROLL_DIR to the QueryTroll checkout containing run.py")


def review(case, filename):
    engine, _ = CASES[case]
    path = Path("cases") / case / filename
    name = case.split("_", 1)[1]
    uid = f"model.benchmark.{name}"
    node = {"resource_type": "model", "name": name, "original_file_path": path.as_posix()}

    with TemporaryDirectory(dir=ROOT) as folder:
        work = Path(folder)
        manifest = work / "manifest.json"
        manifest.write_text(json.dumps({"nodes": {uid: node}}), encoding="utf-8")
        cmd = [
            sys.executable, "-I", "-B", str(GATE / "run.py"),
            "--engine", engine, "--project", str(ROOT), "--manifest", str(manifest),
            "--metadata", str(ROOT / "metadata" / f"{engine}.json"),
            "--output", str(work / "reports"),
        ]
        # The removed guard and materialization rules compare against a prior revision.
        if filename == "bad.sql" and case in ("02_lost_guard", "03_wide_rebuild"):
            prior = (ROOT / path.parent / "fixed.sql").read_text(encoding="utf-8")
            base = work / "base.json"
            base.write_text(json.dumps({"nodes": {uid: dict(node, raw_code=prior)}}), encoding="utf-8")
            cmd.extend(["--base-manifest", str(base)])

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            raise RuntimeError(f"{path}: exit {result.returncode} {result.stdout} {result.stderr}")
        report = json.loads((work / "reports/report.json").read_text(encoding="utf-8"))

    model, = report["models"]
    if (report["engine"], model["id"], model["path"]) != (engine, uid, path.as_posix()):
        raise ValueError(f"{path}: unexpected engine or model")
    if not model["head"]["sources"] or model.get("hidden"):
        raise ValueError(f"{path}: missing inputs or incomplete findings")
    return report, result.stdout.strip()


def verify(case, filename):
    _, rules = CASES[case]
    expected = rules if filename == "bad.sql" else ()
    verdict = "WARN" if expected else "PASS"
    report, stdout = review(case, filename)
    model = report["models"][0]
    actual = tuple(sorted(f["rule"] for f in model["head"]["findings"]))
    observed = (report["exit_code"], stdout, report["status"], model["status"], actual)
    wanted = (0, f"QueryTroll {verdict}", verdict, verdict, expected)
    if observed != wanted:
        raise AssertionError(f"{case}/{filename}: expected {wanted}, got {observed}")
    return report["totals"]["usd_per_run"]


def main():
    check_inventory()
    for case, (engine, rules) in CASES.items():
        bad = verify(case, "bad.sql")
        fixed = verify(case, "fixed.sql")
        print(f"{case} ({engine})  WARN {', '.join(rules)} -> PASS  ${bad:.2f} -> ${fixed:.2f}/run", flush=True)
    print("Verified 10 pairs: 10 expected warnings, 10 clean fixes.")


if __name__ == "__main__":
    main()
