"""Inspect fixed-input run records without executing a scientific workflow."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def evidence_path(root, path):
    resolved = (root / str(path).replace("\\", "/")).resolve()
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise FileNotFoundError(path)
    return resolved


def manifest(path):
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        raise ValueError("Expected a JSON object in validation evidence")
    return record


def checks_passed(record):
    checks = record.get("checks")
    return isinstance(checks, dict) and bool(checks) and all(value is True for value in checks.values())


def inspect_run(root, row, *, verify_files=False):
    root = Path(root).resolve()
    run = {}
    try:
        run_path = evidence_path(root, row.get("validation_manifest") or "(run manifest not recorded)")
        run = manifest(run_path)
        if run.get("case_id") != row["case_id"]:
            return "invalid", "Validation record belongs to a different case", run
        if run.get("status") != "passed":
            return "failed-checks", f"Run status is {run.get('status', 'missing')!r}", run
        if not checks_passed(run):
            return "failed-checks", "Completed checks missing or not all true", run

        script = evidence_path(root, row["local_code_path"])
        source_path = evidence_path(root, row["tested_input_manifest"])
        assets = [
            ("Script", script, "script_sha256", "source_version"),
            ("Source manifest", source_path, "source_manifest_sha256", "tested_input_manifest_sha256"),
        ]
        if row.get("tested_helper_path") or row.get("tested_helper_sha256") or run.get("helper_sha256"):
            helper = evidence_path(root, row["tested_helper_path"])
            assets.append(("Helper", helper, "helper_sha256", "tested_helper_sha256"))
        for label, path, hash_key, index_hash_key in assets:
            recorded = run.get(hash_key)
            if not recorded or sha256(path) != recorded or row.get(index_hash_key, recorded) != recorded:
                return "changed", f"{label} changed or command provenance missing; rerun required", run

        source = manifest(source_path)
        inputs = source.get("files", [])
        archive = source.get("archive")
        if isinstance(inputs, list) and inputs and isinstance(archive, dict) and archive.get("path") and archive.get("sha256"):
            inputs = [*inputs, archive]
        for label, files in (("Source input", inputs), ("Output artifact", run.get("artifacts"))):
            if not isinstance(files, list) or not files:
                return "invalid", f"{label} checksums missing", run
            for file in files:
                digest = file["sha256"]
                if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                    return "invalid", f"{label} checksum invalid: {file['path']}", run
                actual = evidence_path(root, file["path"])
                if verify_files and sha256(actual) != digest:
                    return "changed", f"{label} changed: {file['path']}", run
    except FileNotFoundError as error:
        return "missing", f"Local evidence file missing: {error}", run
    except (KeyError, TypeError, ValueError, OSError) as error:
        return "invalid", f"Cannot read local validation evidence: {error}", run

    if verify_files:
        return "files-verified", "Recorded input and output file hashes matched; no analysis was run", run
    return "manifests-matched", "Script and source manifest matched, including any recorded helper; input and output files present but their hashes were not checked", run


def adapter_evidence(root, code):
    """Method cards have a declared scope but no local run manifest."""
    status = code["validation_status"]
    path = code.get("validation_record")
    if not path and status != "smoke-tested-fixed-input":
        return {"validation_record_path": None, "historical_validation_status": status,
                "evidence_status": "registered-only", "evidence_reason": "仅方法卡登记，未附可核对的实测记录。"}
    script = code["reference"]
    record_path = None
    try:
        if not path:
            raise FileNotFoundError("实测记录")
        record_path = evidence_path(root, path)
        record = manifest(record_path)
        cases = record["cases"]
        if (record["adapter"] != script or record["validation_status"] != status
                or not re.fullmatch(r"[a-f0-9]{64}", record["adapter_sha256_utf8_lf"])
                or not isinstance(cases, list) or not cases
                or not all(case["tls_rows"] == case["section_sum"] == case["section_location_sum"]
                           and case["tls_rows"] > 0 for case in cases)):
            raise ValueError
        data = evidence_path(root, script).read_text(encoding="utf-8").encode("utf-8")
        current = hashlib.sha256(data).hexdigest()
        recorded = record["adapter_sha256_utf8_lf"]
        if current == recorded:
            return {"validation_record_path": record_path.as_posix(), "historical_validation_status": status,
                    "validation_scope": record["scope"], "evidence_status": "historical-only",
                    "evidence_reason": "已核对适配脚本和历史记录中的分组总数，未核验当前项目数据或复跑。"}
        state = "changed"
        reason = (f"{Path(script).name} 已变更。当前副本 SHA-256 为 {current[:12]}…，历史记录为 {recorded[:12]}…"
                  "（UTF-8、LF）。当前字段只能归于当前副本，原版字段需查相应版本的脚本或方法卡。")
    except FileNotFoundError as error:
        state, reason = "missing", f"缺少 {Path(error.filename or str(error)).name}，无法核对历史实测。"
    except (KeyError, TypeError, ValueError, OSError):
        state, reason = "invalid", f"{Path(path).name} 无法读取，或脚本标识、分组总数与记录不符。"
    return {"validation_record_path": record_path.as_posix() if record_path else None,
            **({"current_sha256": current, "recorded_sha256": recorded} if state == "changed" else {}),
            "validation_status": "validation-evidence-stale", "historical_validation_status": "historical-evidence-unverified",
            "evidence_status": state, "evidence_reason": reason}


def historical_case(root, row):
    try:
        record = manifest(evidence_path(root, row["historical_validation_record"]))
        if record.get("status") not in {"passed", "passed-fixed-input"}:
            raise ValueError
        case = next(case for case in record.get("cases", [])
                    if isinstance(case, dict) and case.get("case_id") == row["case_id"])
        if case.get("status", "passed") != "passed" or not checks_passed(case):
            raise ValueError
        command = case.get("command")
        checksums = dict(command, **case) if isinstance(command, dict) else case
        script = Path(row["local_code_path"])
        assets = [(script, checksums["script_sha256"])]
        assets.extend((script.with_name(name), digest) for name, digest in record.get("scripts", {}).items())
        helper_hash = checksums.get("helper_sha256") or row.get("tested_helper_sha256")
        if helper_hash:
            helper = row.get("tested_helper_path") or script.with_name(
                "common.R" if row["language"].lower() == "r" else "common.py"
            )
            assets.append((Path(helper), helper_hash))
        for path, expected in assets:
            if sha256(evidence_path(root, path)) != expected:
                return "changed", f"{path.name} 已变更，与历史实测记录不符。", {}
        method_reviews = {name: detail for name, detail in record.get("method_reviews", {}).items()
                          if name.lower().startswith(row["language"].lower() + " ")}
        return "historical-only", "已核对历史记录及所列脚本，当前缺少本地运行清单。", {
            "validation_scope": record.get("scope", ""),
            "validation_limitations": case.get("limitations", []),
            "validation_method_reviews": method_reviews}
    except FileNotFoundError as error:
        return "missing", f"缺少 {Path(error.filename or str(error)).name}，无法核对历史实测。", {}
    except (AttributeError, KeyError, TypeError, ValueError, OSError, StopIteration):
        return "invalid", f"{Path(row['historical_validation_record']).name} 无法读取或未通过历史记录核对。", {}


def case_evidence(root, row, *, verify_files=False):
    root = Path(root).resolve()
    state, reason, run = inspect_run(root, row, verify_files=verify_files)
    historical = row.get("validation_status", "not-validated")
    details = {}
    if row.get("historical_validation_record"):
        history, note, details = historical_case(root, row)
        if not details:
            historical = "historical-evidence-unverified"
        if (state == "missing" and not run) or history in {"changed", "missing"}:
            state, reason = history, note
    if not details and run.get("case_id") == row["case_id"]:
        details = {"validation_limitations": run.get("limitations", [])}

    validation = {"files-verified": "smoke-tested-fixed-input",
                  "manifests-matched": "validation-files-unverified"}.get(state, "validation-evidence-stale")
    return {"validation_status": validation, "historical_validation_status": historical,
            "evidence_status": state, "evidence_reason": reason, **details}
