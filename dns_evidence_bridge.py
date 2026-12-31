#!/usr/bin/env python3
import hashlib
import json
import sys
import os
from pathlib import Path

SHOWCASE_PARSED = Path(os.environ.get("DNS_EVIDENCE_DIR", Path.home() / "security/public_showcase/logs/parsed")).expanduser()
MANIFEST = SHOWCASE_PARSED / "sha256_manifest_20261128.txt"
MANIFEST_SHA = SHOWCASE_PARSED / "sha256_manifest_20261128.txt.sha256"
SUMMARY_MD = SHOWCASE_PARSED / "dns_summary_20261128.md"
PREFIXES_JSON = SHOWCASE_PARSED / "ip_prefixes_20261128.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_manifest() -> int:
    if not MANIFEST.is_file() or not MANIFEST_SHA.is_file():
        raise FileNotFoundError(f"Missing manifest or sidecar in {SHOWCASE_PARSED}")

    expected_manifest_hash = MANIFEST_SHA.read_text().split()[0]
    actual_manifest_hash = sha256_file(MANIFEST)
    if actual_manifest_hash != expected_manifest_hash:
        raise ValueError("Manifest sidecar SHA-256 mismatch")

    verified = 0
    for line in MANIFEST.read_text().splitlines():
        if not line.strip():
            continue
        expected_hash, filepath_str = line.split(None, 1)
        raw_target = Path(filepath_str.strip())
        target = raw_target if raw_target.is_absolute() else (SHOWCASE_PARSED / raw_target)
        if target == MANIFEST:
            continue
        if not target.is_file():
            raise FileNotFoundError(f"Missing tracked artifact: {target}")
        if sha256_file(target) != expected_hash:
            raise ValueError(f"SHA-256 mismatch for {target}")
        verified += 1
    return verified


def load_verified_evidence() -> dict:
    count = verify_manifest()
    prefixes = json.loads(PREFIXES_JSON.read_text()) if PREFIXES_JSON.is_file() else {"ipv4": [], "ipv6": []}
    summary = SUMMARY_MD.read_text().strip()
    return {
        "verified_artifacts": count,
        "manifest": str(MANIFEST),
        "ipv4_prefixes": prefixes.get("ipv4", []),
        "ipv6_prefixes": prefixes.get("ipv6", []),
        "summary_markdown": summary,
    }


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    try:
        data = load_verified_evidence()
    except (OSError, ValueError, KeyError) as exc:
        print(f"[-] DNS evidence verification failed: {exc}", file=sys.stderr)
        sys.exit(1)

    if mode == "verify":
        print(
            f"[+] DNS Evidence Store: OK ({data['verified_artifacts']} artifacts, "
            f"{len(data['ipv4_prefixes'])} IPv4 supernets, {len(data['ipv6_prefixes'])} IPv6 supernets)"
        )
    elif mode == "markdown":
        print("## Verified DNS & Infrastructure Evidence")
        print(f"- **Manifest:** `{data['manifest']}` ({data['verified_artifacts']} SHA-256 verified artifacts)")
        print(f"- **Collapsed IPv4 Prefixes ({len(data['ipv4_prefixes'])}):** " + ", ".join(f"`{x['prefix']}`" for x in data["ipv4_prefixes"]))
        print(f"- **Collapsed IPv6 Prefixes ({len(data['ipv6_prefixes'])}):** " + ", ".join(f"`{x['prefix']}`" for x in data["ipv6_prefixes"]))
        print("\n" + data["summary_markdown"])
    else:
        print(json.dumps(data, indent=2))
