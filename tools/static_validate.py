"""Read/compile source only; NEVER import, exec or run demo programs.
Run from a trusted tools directory with Python -I. Standard library only.
Generates static results, hashes and a textual diff against the original ZIP.
"""

import argparse
import ast
import datetime
import difflib
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
import warnings
import zipfile

MAPPING = {
    "zip/downloader/downloader.py": "src/downloader/downloader.py",
    "zip/dropper/dropper.py": "src/dropper/dropper.py",
    "zip/keylogger/keylogger.py": "src/keylogger/keylogger.py",
    "zip/c2/c2client.py": "src/c2/c2client.py",
    "zip/c2/c2server.py": "src/c2/c2server.py",
    "zip/powershell/psexec.py": "src/powershell/powershell_demo.py",
    "zip/all_rules.yar": "rules/all_rules.yar",
}


def decode(data: bytes) -> str:
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return data.decode(encoding)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def literal_constants(text: str) -> dict:
    values = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name):
                try:
                    values[target.id] = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    pass  # Path/function expressions are NEVER evaluated.
    return values


def rule_conditions(text: str) -> dict:
    matches = re.findall(r"rule\s+(\w+)\s*\{.*?condition:\s*(.*?)\n\}", text, re.S)
    return {name: re.sub(r"\s+", "", condition) for name, condition in matches}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--original-zip", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "src").is_dir():
        parser.error("--root must contain src/")
    validation = root / "validation"
    validation.mkdir(exist_ok=True)
    sources = {}
    syntax = []
    for path in sorted((root / "src").rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        text = decode(data)
        sources[relative] = text
        row = {"file": relative, "sha256": hashlib.sha256(data).hexdigest()}
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                compile(text, relative, "exec")  # Compile ONLY, not exec(). No pycache.
            row["syntax"] = "PASS"
            row["warnings"] = [str(item.message) for item in caught]
        except SyntaxError as error:
            row.update(syntax="FAIL", line=error.lineno, error=error.msg)
        syntax.append(row)

    client = literal_constants(sources["src/c2/c2client.py"])
    server = literal_constants(sources["src/c2/c2server.py"])
    checks = [
        {"check": "client_literal_host_is_loopback", "pass": client.get("C2_HOST") == "127.0.0.1"},
        {"check": "server_literal_host_is_loopback", "pass": server.get("HOST") == "127.0.0.1"},
        {"check": "server_fixed_demo_sequence", "pass": server.get("COMMAND_SEQUENCE") == ("PING", "TIME", "HELLO", "EXIT")},
        {"check": "server_literal_whitelist", "pass": server.get("ALLOWED") == {"PING", "TIME", "HELLO", "EXIT"}},
    ]
    for relative in ("src/c2/c2client.py", "src/c2/c2server.py", "src/c2/lab_protocol.py"):
        tree = ast.parse(sources[relative])
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module or "")
        checks.append({"check": "no_subprocess_import_in_" + relative, "pass": "subprocess" not in imports})

    archive_info = None
    if args.original_zip is not None:
        original = args.original_zip.resolve()
        archive_hash = sha256_file(original)
        (validation / "original_archive_sha256.txt").write_text(
            archive_hash + "  zip.zip\n", encoding="utf-8"
        )
        patch = []
        original_syntax = []
        with zipfile.ZipFile(original) as archive:
            for old, new in MAPPING.items():
                info = archive.getinfo(old)
                if info.file_size > 256 * 1024:
                    raise ValueError("Unexpected text file size in archive: " + old)
                before = decode(archive.read(old))
                after = (root / new).read_text(encoding="utf-8-sig")
                patch.extend(difflib.unified_diff(
                    before.splitlines(keepends=True), after.splitlines(keepends=True),
                    fromfile="original/" + old, tofile="revised_demo_v1/" + new,
                ))
                if old.endswith(".py"):
                    try:
                        compile(before, old, "exec")
                        original_syntax.append({"file": old, "syntax": "PASS"})
                    except SyntaxError as error:
                        original_syntax.append({"file": old, "syntax": "FAIL", "error": error.msg})
                if old.endswith(".yar"):
                    original_conditions = rule_conditions(before)
                    revised_conditions = rule_conditions(after)
                    checks.append({
                        "check": "six_YARA_condition_texts_unchanged_NOT_a_YARA_compile",
                        "pass": len(original_conditions) == 6 and original_conditions == revised_conditions,
                    })
        # Include the newly added helper in the diff; documentation is not source patch.
        helper = "src/c2/lab_protocol.py"
        patch.extend(difflib.unified_diff(
            [], sources[helper].splitlines(keepends=True),
            fromfile="/dev/null", tofile="revised_demo_v1/" + helper,
        ))
        (root / "docs" / "03_DIFF_SOURCE.patch").write_text("".join(patch), encoding="utf-8")
        archive_info = {"file": "zip.zip", "sha256": archive_hash, "original_source_syntax": original_syntax}

    passed = all(row["syntax"] == "PASS" for row in syntax) and all(row["pass"] for row in checks)
    report = {
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "validator_python": platform.python_version(),
        "validation_kind": "STATIC_ONLY_NO_DEMO_EXECUTION_OR_IMPORT",
        "source_count": len(syntax),
        "source_syntax": syntax,
        "limited_static_checks": checks,
        "original_archive": archive_info,
        "static_checks_passed": passed,
        "not_run": [
            "demo sources or executables", "network connections or servers",
            "keyboard listener or consent/timer behavior", "PowerShell execution",
            "PyInstaller build", "extraction/decompilation/bytecode execution",
            "YARA compilation or scanning", "VM integration or empirical evaluation",
        ],
        "limitations": [
            "Syntax/constants checks do not prove runtime correctness or safety.",
            "Validator Python version is not the VM Python version.",
            "No source-to-binary correspondence is established.",
        ],
    }
    target = validation / "static_validation.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Source syntax: {sum(row['syntax'] == 'PASS' for row in syntax)}/{len(syntax)}")
    print(f"Limited static checks: {sum(row['pass'] for row in checks)}/{len(checks)}")
    print("Demo execution: NOT RUN")
    print(f"Report: {target}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
