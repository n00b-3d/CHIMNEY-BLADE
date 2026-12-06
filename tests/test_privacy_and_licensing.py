"""
Privacy, PII hygiene, and noncommercial open-source licensing verification tests.
"""
from __future__ import annotations

import os
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PATTERNS = [
    re.compile(r"[A-Za-z]:[\\/]Users[\\/][A-Za-z0-9._-]+", re.IGNORECASE),
    re.compile(r"\b[C-Zc-z]:\\[A-Za-z0-9._-]+"),
    re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+/"),
    re.compile(r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"),
]


def _all_patterns() -> list[re.Pattern[str]]:
    pats = list(FORBIDDEN_PATTERNS)
    extra = os.environ.get("PRIVACY_EXTRA_TERMS", "")
    for term in extra.split(","):
        t = term.strip()
        if t:
            pats.append(re.compile(re.escape(t), re.IGNORECASE))
    return pats

TEXT_EXTS = {".py", ".md", ".json", ".scad", ".yml", ".yaml", ".toml", ".txt", ""}


def test_required_licenses_and_skill_exist():
    for fname in ("LICENSE", "LICENSE-MODELS", "LICENSE-CODE", "LICENSING.md", "CONTRIBUTING.md", "README.md"):
        p = ROOT / fname
        assert p.exists() and p.stat().st_size > 100, f"Missing or empty {fname}"

    skill = ROOT / ".agents" / "skills" / "vertical-blades-rack" / "SKILL.md"
    assert skill.exists() and skill.stat().st_size > 500, "Missing Agent Skill SKILL.md"


def test_no_personal_identifiers_in_public_repo():
    pats = _all_patterns()
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTS:
            continue
        if any(part in {".git", "__pycache__", ".pytest_cache"} for part in path.parts):
            continue
        txt = path.read_text(encoding="utf-8", errors="ignore")
        for pat in pats:
            m = pat.search(txt)
            assert m is None, f"Personal identifier {pat.pattern!r} leaked in {path}: {m.group(0)!r}"


def test_no_image_metadata_or_timestamp_filenames():
    forbidden_markers = {0xE1, 0xE2, 0xEC, 0xED, 0xEE, 0xFE}
    forbidden_bytes = (b"Exif", b"http://ns.adobe.com/xap", b"Photoshop")

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {".git", "__pycache__", ".pytest_cache"} for part in path.parts):
            continue
        assert not re.match(r"^(?:PXL_|IMG_20)\d+", path.name), (
            f"Raw timestamp camera filename leaked: {path.name}"
        )
        if path.suffix.lower() not in {".jpg", ".jpeg"}:
            continue

        data = path.read_bytes()
        assert data[:2] == b"\xff\xd8", f"{path} invalid JPEG SOI"
        assert data[-2:] == b"\xff\xd9", f"{path} has trailing post-EOI bytes"

        pos = 2
        n = len(data)
        while pos < n - 1:
            assert data[pos] == 0xFF, f"Malformed JPEG marker alignment in {path}"
            while pos < n and data[pos] == 0xFF:
                pos += 1
            marker = data[pos]
            pos += 1
            if marker == 0x00 or (0xD0 <= marker <= 0xD7) or marker == 0xD8:
                continue
            if marker == 0xDA:  # SOS
                break
            assert marker != 0xD9, f"Unexpected premature EOI in {path}"
            assert marker not in forbidden_markers, (
                f"Forbidden metadata segment 0x{marker:02X} present in {path}"
            )
            seg_len = struct.unpack(">H", data[pos:pos + 2])[0]
            pos += seg_len

        for sig in forbidden_bytes:
            assert sig not in data, f"Forbidden metadata signature {sig!r} present in {path}"
