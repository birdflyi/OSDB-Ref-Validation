#!/usr/bin/env python3
"""Standalone pure-standard-library integrity and schema validator for the frozen
OSDB-Ref v1.0 Zenodo archive (https://doi.org/10.5281/zenodo.18817348).

Requires only Python >= 3.9 standard library (zero third-party packages).
Verifies the five dataset invariants documented in Section 6.1 of the paper:
  1. SHA-256 cryptographic digest and byte count of the frozen .tar.gz archive;
  2. Exact 1:1:1 set equality of all 3,085,114 distinct event_id values across
     raw logs (repos/), deduplicated text logs (repos_dedup_content/), and
     extracted relation tables (repos_GH_CoRE/) for the 353-project OSDB whitelist;
  3. Zero empty cells in required columns src_entity_id and event_id across all
     12,526,961 rows (8,777,924 EventAction + 3,749,037 Reference);
  4. Non-overlapping relation template codes (54 observed codes, including
     valid code 0) between the EventAction and Reference row families;
  5. Mutually exclusive five-state target observability partition summing to
     3,749,037 Reference rows (1,776,463 verified entity keys + 15,980 <Type>_None
     placeholders + 1,417,620 external/service URLs + 217,523 file/branch/dir
     paths + 321,451 unresolved URLs or legacy short SHAs).

Usage:
  python validate_osdb_ref_archive.py --tar /path/to/github_osdb_data-GH_CoRE-2.3.0-Pub-Alpha.tar.gz
  python validate_osdb_ref_archive.py --extracted-dir /path/to/github_osdb_data
"""
import argparse
import csv
import hashlib
import io
import sys
import tarfile
import time
from pathlib import Path

EXPECTED_SHA256 = "a27477c2fbeaed759aafcc53a33821dbb98c108c5876497c33959a85eff9a25f"
EXPECTED_BYTES = 1_122_222_951
EXPECTED_WHITELIST_PROJECTS = 353
EXPECTED_EVENTS = 3_085_114
EXPECTED_TOTAL_ROWS = 12_526_961
EXPECTED_EA_ROWS = 8_777_924
EXPECTED_REF_ROWS = 3_749_037
EXPECTED_FIVE_STATES = (1_776_463, 15_980, 1_417_620, 217_523, 321_451)

EXT_SRV_PATTERNS = frozenset((
    "GitHub_Service_External_Links",
    "GitHub_GenSer_Other_Links",
    "GitHub_Other_Service",
))
FILE_DIR_PATTERNS = frozenset((
    "GitHub_Files_FileChanges",
    "Branch_Tag_GHDir",
))

# Allow large Markdown text fields in raw/dedup event payloads
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


def load_whitelist(wl_path: Path) -> set:
    names = {
        line.strip()
        for line in wl_path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    assert len(names) == EXPECTED_WHITELIST_PROJECTS, (
        f"Expected {EXPECTED_WHITELIST_PROJECTS} whitelist filenames, got {len(names)}"
    )
    return names


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def iter_archive_members_tar(tar_path: Path):
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf:
            if not m.isfile() or not m.name.endswith(".csv"):
                continue
            parts = m.name.replace("\\", "/").split("/")
            if len(parts) < 2:
                continue
            folder, fn = parts[-2], parts[-1]
            if folder in ("repos", "repos_dedup_content", "repos_GH_CoRE"):
                fobj = tf.extractfile(m)
                if fobj is not None:
                    yield folder, fn, io.TextIOWrapper(fobj, encoding="utf-8", newline="")


def iter_archive_members_dir(root_dir: Path):
    for folder in ("repos", "repos_dedup_content", "repos_GH_CoRE"):
        sub = root_dir / folder
        if not sub.is_dir():
            candidates = list(root_dir.rglob(folder))
            if candidates:
                sub = candidates[0]
        if not sub.is_dir():
            raise FileNotFoundError(f"Missing layer directory: {folder} under {root_dir}")
        for p in sorted(sub.glob("*.csv")):
            with p.open("r", encoding="utf-8", newline="") as f:
                yield folder, p.name, f


def validate(tar_path: Path = None, extracted_dir: Path = None, wl_path: Path = None, skip_sha256: bool = False):
    t0 = time.perf_counter()
    here = Path(__file__).resolve().parent
    wl_path = wl_path or (here / "whitelist_353.txt")
    whitelist = load_whitelist(wl_path)

    if tar_path is not None:
        print("=== 1. Frozen Zenodo Tarball Size & SHA-256 Check ===")
        actual_bytes = tar_path.stat().st_size
        assert actual_bytes == EXPECTED_BYTES, (
            f"Archive byte mismatch: {actual_bytes:,} != {EXPECTED_BYTES:,}"
        )
        if not skip_sha256:
            digest = sha256_file(tar_path)
            assert digest == EXPECTED_SHA256, f"SHA-256 mismatch: {digest} != {EXPECTED_SHA256}"
            print(f"  [PASS] Bytes = {actual_bytes:,} | SHA-256 = {digest}")
        else:
            print(f"  [PASS] Bytes = {actual_bytes:,} (SHA-256 skipped via --skip-sha256)")
        stream_iter = iter_archive_members_tar(tar_path)
    else:
        print("=== 1. Extracted Directory Mode (Tarball SHA-256 N/A) ===")
        stream_iter = iter_archive_members_dir(extracted_dir)

    raw_total_files = {"repos": 0, "repos_dedup_content": 0, "repos_GH_CoRE": 0}
    wl_seen_files = {"repos": set(), "repos_dedup_content": set(), "repos_GH_CoRE": set()}
    event_sets = {"repos": set(), "repos_dedup_content": set(), "repos_GH_CoRE": set()}

    ea_rows = 0
    ref_rows = 0
    empty_required = 0
    ea_codes = set()
    ref_codes = set()

    s1_verified_key = 0
    s2_none_placeholder = 0
    s3_ext_service = 0
    s4_file_dir = 0
    s5_unresolved = 0

    print("\n=== 2-5. Streaming Three CSV Layers & Checking Schema/Observability Invariants ===")
    for folder, fn, text_f in stream_iter:
        raw_total_files[folder] += 1
        if fn not in whitelist:
            continue
        wl_seen_files[folder].add(fn)
        rdr = csv.reader(text_f)
        hdr = next(rdr, None)
        assert hdr is not None, f"Empty file without header: {folder}/{fn}"

        if folder in ("repos", "repos_dedup_content"):
            id_idx = hdr.index("id")
            ev_set = event_sets[folder]
            for r in rdr:
                eid = r[id_idx]
                assert eid and eid.isdigit(), f"Invalid raw event id in {folder}/{fn}: {eid!r}"
                ev_set.add(int(eid))
        else:
            assert len(hdr) == 14, f"Expected 14 columns in {fn}, got {len(hdr)}"
            ev_set = event_sets["repos_GH_CoRE"]
            for r in rdr:
                src_id = r[0]
                tar_id = r[2]
                code_str = r[4]
                rel_type = r[5]
                eid = r[7]
                pat = r[12]

                if not src_id or not eid or not eid.isdigit():
                    empty_required += 1
                ev_set.add(int(eid))
                code_int = int(code_str)

                if rel_type == "EventAction":
                    ea_rows += 1
                    ea_codes.add(code_int)
                elif rel_type == "Reference":
                    ref_rows += 1
                    ref_codes.add(code_int)
                    if tar_id:
                        if "_None" in tar_id:
                            s2_none_placeholder += 1
                        else:
                            s1_verified_key += 1
                    else:
                        if pat in EXT_SRV_PATTERNS:
                            s3_ext_service += 1
                        elif pat in FILE_DIR_PATTERNS:
                            s4_file_dir += 1
                        else:
                            s5_unresolved += 1
                else:
                    raise AssertionError(f"Unexpected relation_type {rel_type!r} in {fn}")

    print(
        f"  Physical archive CSVs: repos={raw_total_files['repos']}, "
        f"repos_dedup_content={raw_total_files['repos_dedup_content']}, "
        f"repos_GH_CoRE={raw_total_files['repos_GH_CoRE']}"
    )
    for k in ("repos", "repos_dedup_content", "repos_GH_CoRE"):
        assert len(wl_seen_files[k]) == EXPECTED_WHITELIST_PROJECTS, (
            f"Layer {k} matched {len(wl_seen_files[k])} whitelist files != {EXPECTED_WHITELIST_PROJECTS}"
        )

    assert len(event_sets["repos"]) == EXPECTED_EVENTS, f"repos events={len(event_sets['repos'])}"
    assert event_sets["repos"] == event_sets["repos_dedup_content"] == event_sets["repos_GH_CoRE"], (
        "1:1:1 event_id set parity failed across the three CSV layers!"
    )
    print(f"  [PASS] Check 2: Exact 1:1:1 set equality across all 3 layers = {EXPECTED_EVENTS:,} event_id values.")

    total_rows = ea_rows + ref_rows
    assert empty_required == 0, f"Found {empty_required} empty/non-digit cells in src_entity_id or event_id!"
    assert (total_rows, ea_rows, ref_rows) == (EXPECTED_TOTAL_ROWS, EXPECTED_EA_ROWS, EXPECTED_REF_ROWS), (
        f"Row count mismatch: {(total_rows, ea_rows, ref_rows)}"
    )
    print(
        f"  [PASS] Check 3: Required columns 100% non-empty across {total_rows:,} rows "
        f"({ea_rows:,} EventAction + {ref_rows:,} Reference)."
    )

    overlap_codes = ea_codes & ref_codes
    union_codes = ea_codes | ref_codes
    assert not overlap_codes, f"Overlapping relation_label_id codes: {overlap_codes}"
    assert len(union_codes) == 54 and 0 in union_codes, (
        f"Expected 54 observed codes including 0, got {len(union_codes)} codes: {sorted(union_codes)}"
    )
    print(
        f"  [PASS] Check 4: Disjoint relation codes verified ({len(ea_codes)} EventAction + "
        f"{len(ref_codes)} Reference = {len(union_codes)} observed codes across "
        f"{min(union_codes)}..{max(union_codes)}, including code 0)."
    )

    five_tuple = (s1_verified_key, s2_none_placeholder, s3_ext_service, s4_file_dir, s5_unresolved)
    assert sum(five_tuple) == ref_rows == EXPECTED_REF_ROWS
    assert five_tuple == EXPECTED_FIVE_STATES, (
        f"Five-state partition mismatch: {five_tuple} != {EXPECTED_FIVE_STATES}"
    )
    print(
        "  [PASS] Check 5: Five-state observability counts add up to 3,749,037: "
        f"verified={s1_verified_key:,}, _None={s2_none_placeholder:,}, "
        f"ext/srv={s3_ext_service:,}, file/dir={s4_file_dir:,}, unresolved={s5_unresolved:,}."
    )
    print(f"\n[ALL 5 OSDB-REF ARCHIVE INTEGRITY CHECKS PASSED in {time.perf_counter() - t0:.1f}s!]")


def main():
    parser = argparse.ArgumentParser(description="Validate OSDB-Ref v1.0 Zenodo archive (standard library only).")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tar", type=Path, help="Path to github_osdb_data-GH_CoRE-2.3.0-Pub-Alpha.tar.gz")
    group.add_argument("--extracted-dir", type=Path, help="Path to extracted github_osdb_data directory")
    parser.add_argument("--whitelist", type=Path, default=None, help="Path to whitelist_353.txt")
    parser.add_argument("--skip-sha256", action="store_true", help="Skip initial full-file SHA-256 pass")
    args = parser.parse_args()
    validate(tar_path=args.tar, extracted_dir=args.extracted_dir, wl_path=args.whitelist, skip_sha256=args.skip_sha256)


if __name__ == "__main__":
    main()
