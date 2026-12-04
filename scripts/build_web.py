"""Copy the locked browser distributions into the app's public assets."""
from base64 import b64encode
from pathlib import Path
from shutil import copy2

root = Path(__file__).resolve().parents[1]
modules = root / "node_modules"
vendor = root / "app" / "public" / "vendor"
vendor.mkdir(parents=True, exist_ok=True)

for name in ("framework7-bundle.min.css", "framework7-bundle.min.js"):
    copy2(modules / "framework7" / name, vendor / name)
icons = modules / "framework7-icons"
font = b64encode((icons / "fonts" / "Framework7Icons-Regular.woff2").read_bytes()).decode("ascii")
(vendor / "framework7-icons.css").write_text(
    "@font-face{font-family:'Framework7 Icons';src:url(data:font/woff2;base64,"
    + font
    + ") format('woff2');font-style:normal;font-weight:400}"
    + (icons / "css" / "framework7-icons.css").read_text().split("}", 1)[1]
)
if (modules / "markdown-it").exists():
    copy2(modules / "markdown-it" / "dist" / "browser" / "markdown-it.umd.min.js", vendor / "markdown-it.min.js")
