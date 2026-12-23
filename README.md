# OSDB-Ref Validation & Reproducibility Companion Repository

This standalone companion repository provides the pure-Python archive validator, 353-project study whitelist, two-tier blind-audit ledger (`Table 7`), and event-level versus row-level diagnostic scripts (`Table 8`, `Figures 1–4`) for the *PeerJ Computer Science* article:

> **OSDB-Ref: An Event-Bundled Dataset of Developer Actions and Cross-References in Open-Source Database Systems**  
> Zehua Lou and Wei Wang (*School of Data Science and Engineering, East China Normal University*)

## Related Ecosystem Artifacts (Modular Separation of Concerns)

- **Frozen Dataset Archive (`OSDB-Ref v1.0`, Zenodo, `CC BY 4.0`)**: <https://doi.org/10.5281/zenodo.18817348> (`1,122,222,951` bytes, SHA-256: `a27477c2fbeaed759aafcc53a33821dbb98c108c5876497c33959a85eff9a25f`)
- **General-Purpose Extraction Package (`gh-core v2.3.1`, `Apache-2.0`)**: PyPI <https://pypi.org/project/gh-core/> (`pip install gh-core`) | Source <https://github.com/birdflyi/GitHub_Collaboration_Relation_Extraction>
- **Multi-Registry OSDB Alignment & Domain Labeling (`Apache-2.0`)**: <https://github.com/birdflyi/db_feature_data_fusion> and <https://github.com/birdflyi/od_label_issue_gen>

*(Keeping dataset validation and paper reproducibility scripts in this sibling repository decouples dataset-specific audit ledgers from the general-purpose `gh-core` PyPI extraction library.)*

---

## 1. Validating the Downloaded Zenodo Archive (Python 3.9+ Standard Library Only)

After downloading `github_osdb_data-GH_CoRE-2.3.0-Pub-Alpha.tar.gz` from Zenodo (<https://doi.org/10.5281/zenodo.18817348>), run:

```bash
python -B -X utf8 validate_osdb_ref_archive.py --tar /path/to/github_osdb_data-GH_CoRE-2.3.0-Pub-Alpha.tar.gz
```

`validate_osdb_ref_archive.py` requires **only the Python standard library** (zero third-party dependencies) and verifies all five dataset invariants documented in Section 6.1 of the paper:

1. **Cryptographic integrity**: exact byte size (`1,122,222,951` bytes) and SHA-256 digest (`a27477c2fbeaed759aafcc53a33821dbb98c108c5876497c33959a85eff9a25f`);
2. **Three-layer `event_id` set parity**: exact `1:1:1` set equality of all `3,085,114` distinct `event_id` values across raw logs (`repos/`), deduplicated text logs (`repos_dedup_content/`), and extracted relation CSVs (`repos_GH_CoRE/`) over the curated 353-project OSDB whitelist (`whitelist_353.txt`; note that the raw archive retains the full unfiltered batch export of `616` / `536` / `536` CSV files);
3. **Required-column completeness**: zero empty cells in `src_entity_id` and `event_id` across all `12,526,961` rows (`8,777,924` `EventAction` + `3,749,037` `Reference`);
4. **Disjoint relation codes**: zero overlap between `EventAction` (`46` observed codes) and `Reference` (`8` observed codes) across the `54` observed template IDs (`0..57`, including valid code `0`);
5. **Five-state target observability partition**: exact row-count sum across the five mutually exclusive `Reference` target states (`1,776,463` verified entity keys + `15,980` `<Type>_None` placeholders + `1,417,620` external/service URLs + `217,523` file/branch/directory paths + `321,451` unresolved URLs or legacy short SHAs = `3,749,037`).

*(If you have already unpacked the archive, pass `--extracted-dir /path/to/github_osdb_data` instead of `--tar`.)*

---

## 2. Reproducing Blind-Audit Statistics (`Table 7`) & Diagnostic Checks (Standard Library Only)

```bash
python -B -X utf8 reproduce_all_verifications.py
```

Running the command above verifies all file checksums in `SHA256SUMS.txt`, executes all 17 metric and workflow unit tests, reproduces pre-adjudication inter-annotator agreement (`299/300 = 99.67%` exact 5-dimension row match; `199/200 = 99.50%` in `SRS_200`, `100/100 = 100.00%` in `RARE_STRATA_100`) and adjudicated `Table 7` Wilson 95% confidence intervals directly from the frozen paired CSVs and arbitration log, and checks the full-corpus (`N = 12,526,961` rows across 353 OSDB projects) `D1–D3` diagnostic ledger.

---

## Repository Structure

- `validate_osdb_ref_archive.py`: Pure-stdlib streaming validator for the frozen Zenodo `.tar.gz` or unpacked directory.
- `whitelist_353.txt`: Curated 353-project OSDB study whitelist (`<owner>_<repo>_2023.csv`).
- `reproduce_all_verifications.py`: One-command verifier for `SHA256SUMS.txt`, unit tests, `Table 7`, and `D1–D3` ledgers.
- `blind_audit_300/`:
  - `01_ANNOTATION_MANUAL_AND_DECISION_TREE.md` & `02_GITHUB_PLATFORM_ROUTES_SUPPLEMENT.md`: Frozen five-code (`Y / NA / P / N / U`) annotation protocol.
  - `ch4_audit_sample_200_srs_plus_100_strata_blind_MASTER_BLANK.csv`: Interleaved 300-row blind audit master sheet (`SRS_200` + `RARE_STRATA_100`, stratum labels sealed during annotation and adjudication).
  - `frozen_pair/`: Pre-adjudication frozen inputs (`input_a.csv`, `input_b.csv`), discrepancy queue, agreement matrices, and signed arbiter rulings (`arbitration_decisions.json`).
  - `resolved/`: Post-adjudication locked consensus ledger (`consensus.csv`, `adjudication_log.json`, `lock.json`).
  - `tier_map.csv` & `table7/`: Stratum mapping key unsealed after consensus locking and generated `Table 7` artifacts (`table7.tex`, `report.md`, `statistics.csv`, `statistics.json`).
  - `scripts/`: Pure-Python scoring, unweighted Cohen's $\kappa$, Wilson score interval, HTML workbench, and unit-test modules.
- `diagnostics/`:
  - `ch4_event_atomic_diagnostics_results.json`: Full-corpus (`353` OSDB projects, `3,085,114` events, `12,526,961` rows) `D1–D3` output ledger.
  - `run_ch4_event_atomic_diagnostics.py`, `pilot_cleaning_ablation.py`, `upgrade_fig1_to_fig3.py`, `plot_fig4_event_atomic.py`: Diagnostic experiment and vector-figure generation scripts.
- `SHA256SUMS.txt`: Cryptographic SHA-256 manifest for all repository files.
- `LICENSE`: Apache License 2.0.
