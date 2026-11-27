"""Rebuild the trained CLIP checkpoint from Git LFS chunks after cloning."""

import hashlib
import sys
from pathlib import Path


MODEL_DIR = Path(__file__).resolve().parents[1] / "backend" / "model" / "saved"
OUTPUT = MODEL_DIR / "clip_finetuned.pt"
EXPECTED_SHA256 = "138a6ba78731a2ef9ae984b155e0f930789ebb7d4f058922557bad685fd9f21e"
CHUNK_SIZE = 16 * 1024 * 1024


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    if sys.argv[1:] == ["--split"]:
        if sha256(OUTPUT) != EXPECTED_SHA256:
            raise SystemExit("Source model checksum mismatch.")
        with OUTPUT.open("rb") as source:
            for index, block in enumerate(iter(lambda: source.read(CHUNK_SIZE), b"")):
                (MODEL_DIR / f"clip_finetuned.pt.part{index:03d}").write_bytes(block)
        print("Model split into LFS chunks.")
        return

    if OUTPUT.exists() and sha256(OUTPUT) == EXPECTED_SHA256:
        print(f"Model ready: {OUTPUT}")
        return

    parts = sorted(MODEL_DIR.glob("clip_finetuned.pt.part*"))
    if not parts:
        raise SystemExit("Model chunks missing. Run 'git lfs pull' and try again.")

    temporary = OUTPUT.with_suffix(".pt.tmp")
    try:
        with temporary.open("wb") as destination:
            for part in parts:
                with part.open("rb") as source:
                    for block in iter(lambda: source.read(1024 * 1024), b""):
                        destination.write(block)
        if sha256(temporary) != EXPECTED_SHA256:
            raise SystemExit("Rebuilt model checksum mismatch. Run 'git lfs pull' and try again.")
        temporary.replace(OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Model ready: {OUTPUT}")


if __name__ == "__main__":
    main()
