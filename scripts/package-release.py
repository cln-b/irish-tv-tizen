"""Package already-built TV apps as unsigned WGT release assets."""

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
APPS = ("rte-player", "virgin-media-play", "tg4")
PRIVATE_SUFFIXES = {".p12", ".key", ".har", ".log"}
SIGNATURE_NAME = re.compile(r"(?:author-signature|signature\d*)\.xml", re.IGNORECASE)
HELPER_GLOBALS = {
    "rte-player": "__rteLoginHelper",
    "tg4": "__tg4LoginHelper",
}


def build_dir(name):
    """Return the generated app directory. Every app uses the same layout."""
    if name not in APPS:
        raise ValueError(f"Unknown app: {name}")
    return ROOT / "apps" / name / "build" / "tv"


def validate(name):
    """Check only release prerequisites, then return the app and build paths."""
    app = ROOT / "apps" / name
    source = build_dir(name)
    version_file = app / "VERSION"
    manifest_file = source / "config.xml"

    if not version_file.is_file():
        raise FileNotFoundError(f"{name}: missing {version_file.relative_to(ROOT)}")
    if not manifest_file.is_file():
        raise FileNotFoundError(f"{name}: build output is missing; run its build first")

    version = version_file.read_text(encoding="utf-8").strip()
    manifest = ET.parse(manifest_file).getroot()
    # Tizen's widget manifest uses a three-part version for the two-part
    # versions stored in this repository.
    expected_version = version + ".0" if version.count(".") == 1 else version
    if manifest.get("version") != expected_version:
        raise ValueError(f"{name}: VERSION and config.xml versions do not match")

    widget_ns = "{http://www.w3.org/ns/widgets}"
    for tag in ("content", "icon"):
        element = manifest.find(widget_ns + tag)
        asset = element.get("src") if element is not None else None
        if not asset:
            raise ValueError(f"{name}: config.xml is missing its {tag} entry")
        asset_path = (source / asset).resolve()
        if source.resolve() not in asset_path.parents or not asset_path.is_file():
            raise ValueError(f"{name}: config.xml {tag} file does not exist inside the build")

    # The public WGT must never contain a personal Worker URL or helper key.
    helper_global = HELPER_GLOBALS.get(name)
    if helper_global:
        helper_file = source / "login-helper-config.js"
        if not helper_file.is_file():
            raise ValueError(f"{name}: missing login-helper-config.js")
        expression = re.compile(
            rf"\s*window\.{re.escape(helper_global)}\s*=\s*(\{{.*\}})\s*;\s*",
            re.DOTALL,
        )
        match = expression.fullmatch(helper_file.read_text(encoding="utf-8"))
        if not match:
            raise ValueError(f"{name}: login helper config is not in the expected format")
        settings = json.loads(match.group(1))
        if not isinstance(settings, dict) or settings.get("url") != "" or settings.get("key") != "":
            raise ValueError(f"{name}: public login helper URL and key must be blank")

    return app, source, version


def is_private_file(relative_path):
    """Return whether a build file must be kept out of a public WGT."""
    suffix = PurePosixPath(str(relative_path)).suffix.lower()
    return suffix in PRIVATE_SUFFIXES

def verify_package(app_name, path):
    """Check archive integrity and prevent private or signed files being shipped."""
    with ZipFile(path) as archive:
        names = archive.namelist()
        if archive.testzip() is not None:
            raise ValueError(f"{app_name}: WGT archive is corrupt")
        if len(names) != len(set(names)):
            raise ValueError(f"{app_name}: WGT contains duplicate paths")
        if not {"config.xml", "index.html", "CONFIGURE.md"}.issubset(names):
            raise ValueError(f"{app_name}: WGT is missing a required file")

        for name_in_archive in names:
            item = PurePosixPath(name_in_archive)
            if item.is_absolute() or ".." in item.parts or "\\" in name_in_archive:
                raise ValueError(f"{app_name}: unsafe WGT path {name_in_archive}")
            if is_private_file(item) or SIGNATURE_NAME.fullmatch(item.name):
                raise ValueError(f"{app_name}: private or signed file in WGT: {name_in_archive}")


def package_app(name, output_dir):
    app, source, version = validate(name)
    output = output_dir / f"{name}-{version}-unsigned.wgt"
    temporary = output.with_suffix(".tmp")

    with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            relative = path.relative_to(source)
            if not path.is_file() or any(part.startswith(".") for part in relative.parts):
                continue
            if SIGNATURE_NAME.fullmatch(path.name):
                continue
            if is_private_file(relative):
                raise ValueError(f"{name}: private file in app build: {relative.as_posix()}")
            archive.write(path, relative.as_posix())

        archive.write(app / "README.md", "CONFIGURE.md")

    verify_package(name, temporary)
    temporary.replace(output)
    print(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--app", choices=(*APPS, "all"), default="all")
    selection.add_argument("--apps", nargs="+", choices=APPS)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()

    if args.apps:
        selected = tuple(dict.fromkeys(args.apps))
    elif args.app == "all":
        selected = APPS
    else:
        selected = (args.app,)

    args.output.mkdir(parents=True, exist_ok=True)
    packaged = [package_app(name, args.output) for name in selected]
    checksums = [
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}"
        for path in packaged
    ]
    (args.output / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
