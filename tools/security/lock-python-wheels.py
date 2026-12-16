"""Generate or validate a reviewed Windows CPython wheel lock from official PyPI metadata."""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = ROOT / "requirements.txt"
LOCK = ROOT / "requirements-win64.lock"


def pins():
    result = {}
    for line in PINS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.!+-]+)", line)
        if not match:
            raise ValueError(f"Invalid pin: {line}")
        name, version = match.groups()
        key = re.sub(r"[-_.]+", "-", name).lower()
        if key in result:
            raise ValueError(f"Duplicate dependency: {name}")
        result[key] = (name, version)
    return result


def generate():
    lines = ["# Windows x64 CPython 3.15; generated from official PyPI release metadata."]
    for name, version in pins().values():
        url = f"https://pypi.org/pypi/{urllib.parse.quote(name, safe='')}/{urllib.parse.quote(version, safe='')}/json"
        with urllib.request.urlopen(url, timeout=30) as response:
            if urllib.parse.urlparse(response.geturl()).hostname != "pypi.org":
                raise ValueError("Unexpected metadata host")
            release = json.load(response)
        candidates = []
        for item in release["urls"]:
            filename = item["filename"]
            if item["packagetype"] != "bdist_wheel" or item["yanked"]:
                continue
            if urllib.parse.urlparse(item["url"]).hostname != "files.pythonhosted.org":
                continue
            if filename.endswith(("-py3-none-any.whl", "-py2.py3-none-any.whl", "-cp315-cp315-win_amd64.whl")):
                digest = item["digests"]["sha256"]
                if not re.fullmatch(r"[a-f0-9]{64}", digest):
                    raise ValueError(f"Invalid digest: {filename}")
                candidates.append((filename, digest))
        if len(candidates) != 1:
            raise ValueError(f"Expected exactly one compatible wheel for {name}: {candidates}")
        filename, digest = candidates[0]
        print(f"{filename}: {digest}")
        lines.append(f"{name}=={version} --hash=sha256:{digest}")
    return "\n".join(lines) + "\n"


def validate():
    expected = pins()
    actual = {}
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.!+-]+) --hash=sha256:([a-f0-9]{64})", line)
        if not match:
            raise ValueError(f"Invalid lock entry: {line}")
        name, version, _ = match.groups()
        key = re.sub(r"[-_.]+", "-", name).lower()
        if key in actual:
            raise ValueError(f"Duplicate lock entry: {name}")
        actual[key] = version
    if actual != {key: value[1] for key, value in expected.items()}:
        raise ValueError("Lock does not match requirements.txt")
    print("Wheel lock matches pinned requirements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", help="Explicitly regenerate lock for review")
    args = parser.parse_args()
    if args.generate:
        content = generate()
        LOCK.write_text(content, encoding="utf-8", newline="\n")
    validate()
