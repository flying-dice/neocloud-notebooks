#!/usr/bin/env python3
"""Package the runtime files of an app into a NeoCloud release asset."""

import argparse
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import tarfile
from urllib.parse import urlsplit

APP_NAME = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,46}[a-z0-9])?")
NUMBER = r"(?:0|[1-9][0-9]*)"
PRERELEASE = r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
VERSION_TAG = re.compile(rf"v{NUMBER}\.{NUMBER}\.{NUMBER}{PRERELEASE}")
class BrowserEntry(HTMLParser):
    def __init__(self):
        super().__init__()
        self.modules = []
        self.styles = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "script" and attrs.get("type") == "module" and attrs.get("src"):
            self.modules.append(attrs["src"])
        if tag == "link" and attrs.get("rel") == "stylesheet" and attrs.get("href"):
            self.styles.append(attrs["href"])


def check_notebooks_browser_files(files):
    required = {"public/index.html", "public/notices.txt"}
    missing = required - files.keys()
    if missing:
        raise ValueError(f"missing Notebooks browser assets: {', '.join(sorted(missing))}")

    parser = BrowserEntry()
    parser.feed(files["public/index.html"].read_text(encoding="utf-8"))
    if not parser.modules or not parser.styles:
        raise ValueError("the Notebooks browser entry needs a built Vite module and stylesheet")
    for reference in parser.modules + parser.styles:
        url = urlsplit(reference)
        path = url.path.removeprefix("./")
        if url.scheme or url.netloc or not path.startswith("assets/") or ".." in Path(path).parts:
            raise ValueError(f"use a mount-relative Notebooks asset: {reference}")
        if f"public/{path}" not in files:
            raise ValueError(f"missing Notebooks browser assets: public/{path}")


def bundle_files(source: Path):
    """Select Luau modules and public assets. Leave local and hidden files out."""
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError(f"symlinks are unsupported in app packages: {relative}")
        if path.is_file() and (relative.parts[0] == "public" or path.suffix in {".lua", ".luau"}):
            yield relative.as_posix(), path


def package(source: Path, tag: str, output: Path) -> Path:
    if VERSION_TAG.fullmatch(tag) is None:
        raise ValueError("use a version tag such as v1.2.3 or v1.2.3-rc.1")

    manifest_path = source / "neocloud.json"
    if manifest_path.is_symlink():
        raise ValueError("neocloud.json must be a file inside the app")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    app = manifest.get("app")
    if not isinstance(app, str) or APP_NAME.fullmatch(app) is None:
        raise ValueError("neocloud.json needs an app name with lowercase letters, digits and inner hyphens")

    files = dict(bundle_files(source))
    if app == "notebooks":
        check_notebooks_browser_files(files)
    entry = manifest.get("entry", "main.luau")
    if not isinstance(entry, str) or entry not in files or Path(entry).suffix not in {".lua", ".luau"}:
        raise ValueError("neocloud.json needs an entry pointing to a Luau file inside the app")

    manifest["version"] = version = tag[1:]
    encoded = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    output.mkdir(parents=True, exist_ok=True)
    archive = (output / f"{app}-{version}.tar.gz").resolve()
    with tarfile.open(archive, "w:gz") as release:
        header = tarfile.TarInfo("neocloud.json")
        header.size = len(encoded)
        release.addfile(header, io.BytesIO(encoded))
        for name, path in files.items():
            release.add(path, arcname=name, recursive=False)
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "app"
    try:
        archive = package(source, args.tag, args.output)
    except (OSError, ValueError, tarfile.TarError) as error:
        parser.error(str(error))
    print(archive)


if __name__ == "__main__":
    main()
