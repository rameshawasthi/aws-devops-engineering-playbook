"""Verify expected archive contents and recorded checksum."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

out = Path(__file__).resolve().parents[1] / "dist"
archive = out / "service.zip"
expected = (out / "service.zip.sha256").read_text(encoding="ascii").split()
if expected != [sha256(archive.read_bytes()).hexdigest(), "service.zip"]:
    raise SystemExit("Artifact checksum verification failed")
with ZipFile(archive) as z:
    if z.namelist() != ["handler.py"] or z.testzip() is not None:
        raise SystemExit("Unexpected or corrupt ZIP content")
print("Artifact checksum and ZIP contents verified")
