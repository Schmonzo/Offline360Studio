"""Validate a cloud release and optionally publish a verified draft."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core.version import __version__


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True, encoding="utf-8").strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    version = os.environ["REQUESTED_VERSION"]
    repo = os.environ["GITHUB_REPOSITORY"]
    commit = os.environ["GITHUB_SHA"]
    if repo != "Schmonzo/Offline360Studio" or os.environ["GITHUB_REF"] != "refs/heads/main":
        raise RuntimeError("Only the canonical main branch may release")
    if version != __version__ or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise RuntimeError("Release version mismatch")
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise RuntimeError("Invalid commit")
    if gh("api", f"repos/{repo}/git/ref/heads/main", "--jq", ".object.sha") != commit:
        raise RuntimeError("Remote main has moved")
    tag = f"v{version}"
    refs = json.loads(gh("api", f"repos/{repo}/git/matching-refs/tags/{tag}"))
    if any(ref["ref"] == f"refs/tags/{tag}" for ref in refs):
        raise RuntimeError("Tag already exists")
    pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"))
    if any(r["tag_name"] == tag for page in pages for r in page):
        raise RuntimeError("Release already exists")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8-sig")
    match = re.search(rf"^## {re.escape(version)} \((\d{{4}}-\d{{2}}-\d{{2}})\)\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if not match or not match[2].strip():
        raise RuntimeError("Finalize the dated changelog first")
    datetime.date.fromisoformat(match[1])
    print(f"Release eligibility verified: {tag} at {commit}")
    if not args.publish:
        return
    assets = ROOT / "release-assets"
    zip_path = assets / f"Offline360Studio-{version}-win64-standalone.zip"
    checksum = assets / (zip_path.name + ".sha256")
    if set(assets.iterdir()) != {zip_path, checksum}:
        raise RuntimeError("Unexpected release assets")
    with zip_path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if checksum.read_text(encoding="ascii").strip() != f"{digest}  {zip_path.name}":
        raise RuntimeError("Archive SHA-256 mismatch")
    with tempfile.TemporaryDirectory() as tmp:
        notes = Path(tmp) / "notes.md"
        notes.write_text(match[2].strip(), encoding="utf-8")
        # Create tag via API; an existing tag causes a hard failure, never an overwrite.
        gh("api", "--method", "POST", f"repos/{repo}/git/refs", "-f", f"ref=refs/tags/{tag}", "-f", f"sha={commit}")
        gh("release", "create", tag, str(zip_path), str(checksum), "--repo", repo,
           "--verify-tag", "--draft", "--title", f"Offline360 Studio {tag}", "--notes-file", str(notes))
        release = json.loads(gh("release", "view", tag, "--repo", repo, "--json", "isDraft,assets"))
        if not release["isDraft"] or len(release["assets"]) != 2:
            raise RuntimeError("Unexpected draft state")
        downloaded = Path(tmp) / "download"
        downloaded.mkdir()
        gh("release", "download", tag, "--repo", repo, "--dir", str(downloaded), "--pattern", "*")
        for path in (zip_path, checksum):
            with path.open("rb") as a, (downloaded / path.name).open("rb") as b:
                if hashlib.file_digest(a, "sha256").digest() != hashlib.file_digest(b, "sha256").digest():
                    raise RuntimeError(f"Uploaded asset mismatch: {path.name}")
        if gh("api", f"repos/{repo}/git/ref/heads/main", "--jq", ".object.sha") != commit:
            raise RuntimeError("Remote main moved; draft retained")
        gh("release", "edit", tag, "--repo", repo, "--draft=false", "--latest")
        print(f"Published {tag}")


if __name__ == "__main__":
    main()
