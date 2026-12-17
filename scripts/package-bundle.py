"""Create a repository ZIP without Git metadata, including built WGT releases."""
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUTPUT = DIST / "irish-tv-tizen.zip"
EXCLUDED_DIRS = {
    ".git", "dist", "build", "node_modules", ".local", ".wrangler",
    "__pycache__", ".settings", ".metadata", ".tv-app-previous",
    ".tv-app-next",
}
EXCLUDED_SUFFIXES = {".har", ".p12", ".key", ".log", ".pyc"}
SIGNATURE_NAME = re.compile(r"(?:author-signature|signature\d*)\.xml", re.IGNORECASE)


def main():
    DIST.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".tmp")

    with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
        for path in sorted(ROOT.rglob("*")):
            relative = path.relative_to(ROOT)
            if not path.is_file():
                continue
            if any(part in EXCLUDED_DIRS for part in relative.parts):
                continue
            if path.name == ".DS_Store" or relative == Path("AGENTS.md"):
                continue
            if path.suffix.lower() in EXCLUDED_SUFFIXES or SIGNATURE_NAME.fullmatch(path.name):
                continue
            if path.name.startswith(".env") or path.name == ".dev.vars":
                continue
            archive.write(path, Path("irish-tv-tizen") / relative)

        # Include the WGTs and checksum file, but no other generated dist files.
        for path in sorted(DIST.glob("*.wgt")):
            archive.write(path, Path("irish-tv-tizen") / "dist" / path.name)
        checksums = DIST / "SHA256SUMS"
        if checksums.is_file():
            archive.write(checksums, Path("irish-tv-tizen") / "dist" / checksums.name)

    with ZipFile(temporary) as archive:
        names = archive.namelist()
        if archive.testzip() is not None or len(names) != len(set(names)):
            temporary.unlink(missing_ok=True)
            raise ValueError("Repository ZIP is corrupt or contains duplicate paths")
        if any(name.startswith("irish-tv-tizen/.git/") for name in names):
            raise ValueError("Repository ZIP unexpectedly contains Git metadata")
        if any("/tv-app/" in name for name in names):
            raise ValueError("Repository ZIP unexpectedly contains generated tv-app folders")

    temporary.replace(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
