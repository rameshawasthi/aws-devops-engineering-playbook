"""Create a reproducible ZIP and SHA-256 checksum, without AWS access."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
OUT.mkdir(exist_ok=True)
archive = OUT / "service.zip"
info = ZipInfo("handler.py", (1980, 1, 1, 0, 0, 0))
info.create_system = 3
info.external_attr = 0o100644 << 16
with ZipFile(archive, "w", compression=ZIP_STORED) as z:
    z.writestr(info, (ROOT / "app/handler.py").read_bytes())
digest = sha256(archive.read_bytes()).hexdigest()
(OUT / "service.zip.sha256").write_text(f"{digest}  service.zip\n", encoding="ascii")
print(f"Packaged service.zip: SHA-256 {digest}")
