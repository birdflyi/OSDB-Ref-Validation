"""Offline Event-Atomic vs. Edge-Flattened Diagnostic Suite (M0 + D1 + D2 + D3) for CH4 (OSDB-Ref -> PeerJ Computer Science).

Supports two 100% offline modes (0 GitHub API calls):
  1. Pilot sample mode (runs inside ch4 workspace on real apache_kylin_2023 & TuGraph_2023 CSVs):
     python peerj_cs_prep/scripts/run_ch4_event_atomic_diagnostics.py --sample-dir peerj_cs_prep/prior_github_notes/sample_data --out-dir peerj_cs_prep/diagnostics_pilot
  2. Full 353-project archive mode (for Codex against local 1.12 GB Zenodo tar.gz):
     python run_ch4_event_atomic_diagnostics.py --tar <path_to_tar.gz> --whitelist <path_to_353_csv_or_json> --out-dir <output_dir>
"""
import argparse
import csv
import io
import json
import math
import tarfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

EA = "EventAction"
REF = "Reference"
CREATION_MARKERS = ("OpenedBy", "CreatedIn", "CreatedBy", "CreatedOn", "AddedBy", "PublishedBy")


def classify_fine_category(row):
    """Lightweight deterministic classifier aligned with released 14-col CSV fields."""
    tt = row[3]
    pattern = row[12]
    prop = row[13]
    has_key = ("'repo_id'" in prop) or ("'actor_id'" in prop)
    if has_key:
        if tt != "Object":
            return tt
        return pattern
    if pattern == "GitHub_Other_Service":
        return "GitHub_Other_Service"
    return "GitHub_Service_External_Links"


def iter_csv_streams_from_dir(sample_dir: Path):
    files = sorted(p for p in sample_dir.glob("GitHub_Collaboration_Network_repos__*.csv"))
    if not files:
        files = sorted(p for p in sample_dir.glob("*_2023.csv"))
    for p in files:
        clean_name = p.name.split("__")[-1]
        with p.open("r", encoding="utf-8", newline="") as f:
            yield clean_name, csv.reader(f)


def iter_csv_streams_from_tar(tar_path: Path, whitelist_names: set):
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf:
            if not member.isfile():
                continue
            parts = Path(member.name).parts
            if len(parts) < 2 or parts[-2] not in ("repos_GH_CoRE", "GitHub_Collaboration_Network_repos"):
                continue
            fn = parts[-1]
            if not fn.endswith(".csv"):
                continue
            if whitelist_names and fn not in whitelist_names:
                continue
            fobj = tf.extractfile(member)
            if fobj is None:
                continue
            text_stream = io.TextIOWrapper(fobj, encoding="utf-8", newline="")
            yield fn, csv.reader(text_stream)


def gini_coeff(arr: np.ndarray) -> float:
    if len(arr) == 0:
        return 0.0
    x = np.sort(arr.astype(np.float64))
    n = len(x)
    s = x.sum()
    if s == 0:
        return 0.0
    idx = np.arange(1, n + 1, dtype=np.float64)
    return float((2.0 * np.sum(idx * x) / (n * s)) - (n + 1.0) / n)


def parse_timestamp_sec(ts: str) -> int:
    # Fast ASCII parser for 'YYYY-MM-DD HH:MM:SS' within single calendar year 2023
    # Days per month in non-leap year 2023
    cum_days = (0, 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)
    try:
        m = int(ts[5:7])
        d = int(ts[8:10])
        hh = int(ts[11:13])
        mm = int(ts[14:16])
        ss = int(ts[17:19])
        return ((cum_days[m] + (d - 1)) * 86400) + hh * 3600 + mm * 60 + ss
    except Exception:
        return 0


def run_suite(stream_iter, out_dir: Path, mc_null_trials: int = 50, pert_trials: int = 15):
    t0 = time.perf_counter()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Compact columnar arrays over all rows so 12.53M rows fit cleanly in ~1.2 GB RAM
    per_file_stats = {}
    event_id_to_idx = {}
    event_times = []         # int32 seconds in 2023 per event_idx
    row_event_idx = []       # int32 event_idx per row
    row_is_ref = []          # uint8 (0=EA, 1=REF)
    row_cat_code = []        # int16 category code (-1 for EA)
    row_src_code = []        # int32 interned src_entity_id
    row_tar_code = []        # int32 interned tar_entity_id or match_text
    row_is_actor_ea = []     # uint8: 1 if EA linking src artifact to an Actor
    row_actor_code = []      # int32 interned actor key for EA-Actor rows, else -1
    row_is_create = []       # uint8: 1 if creation-like EA on src_entity_id

    entity_intern = {}
    cat_intern = {}
    cat_names = []

    def intern_ent(s: str) -> int:
        v = entity_intern.get(s)
        if v is None:
            v = len(entity_intern)
            entity_intern[s] = v
        return v

    def intern_cat(s: str) -> int:
        v = cat_intern.get(s)
        if v is None:
            v = len(cat_names)
            cat_intern[s] = v
            cat_names.append(s)
        return v

    n_files = 0
    for fn, reader in stream_iter:
        header = next(reader, None)
        if not header:
            continue
        n_files += 1
        f_ev_all = set()
        f_ev_ref = set()
        f_ea = 0
        f_ref = 0
        f_real_id_ref = 0

        for r in reader:
            if len(r) < 14:
                continue
            src, st, tar, tt, lab, rel, desc, ev_str, trig, et, dt, txt, pat, prop = r
            ev_int = int(ev_str)
            eidx = event_id_to_idx.get(ev_int)
            if eidx is None:
                eidx = len(event_times)
                event_id_to_idx[ev_int] = eidx
                event_times.append(parse_timestamp_sec(dt))

            f_ev_all.add(eidx)
            s_code = intern_ent(src)
            is_ref = 1 if rel == REF else 0

            if is_ref:
                f_ref += 1
                f_ev_ref.add(eidx)
                if tar and not tar.endswith("_None"):
                    f_real_id_ref += 1
                c_name = classify_fine_category(r)
                c_code = intern_cat(c_name)
                t_key = tar if (tar and not tar.endswith("_None")) else f"SPAN:{pat}:{txt[:60]}"
                t_code = intern_ent(t_key)
                is_act_ea = 0
                act_c = -1
                is_cr = 0
            else:
                f_ea += 1
                c_code = -1
                t_code = intern_ent(tar) if tar else -1
                if tt == "Actor" and tar:
                    is_act_ea = 1
                    act_c = t_code
                elif st == "Actor" and src:
                    is_act_ea = 1
                    act_c = s_code
                else:
                    is_act_ea = 0
                    act_c = -1
                is_cr = 1 if any(mk in desc for mk in CREATION_MARKERS) else 0

            row_event_idx.append(eidx)
            row_is_ref.append(is_ref)
            row_cat_code.append(c_code)
            row_src_code.append(s_code)
            row_tar_code.append(t_code)
            row_is_actor_ea.append(is_act_ea)
            row_actor_code.append(act_c)
            row_is_create.append(is_cr)

        per_file_stats[fn] = {
            "distinct_events": len(f_ev_all),
            "ref_emitting_events": len(f_ev_ref),
            "total_rows": f_ea + f_ref,
            "event_action_rows": f_ea,
            "reference_rows": f_ref,
            "real_entity_key_refs": f_real_id_ref,
        }

    # Convert to numpy arrays
    ev_arr = np.asarray(row_event_idx, dtype=np.int32)
    is_ref_arr = np.asarray(row_is_ref, dtype=np.uint8)
    cat_arr = np.asarray(row_cat_code, dtype=np.int16)
    src_arr = np.asarray(row_src_code, dtype=np.int32)
    tar_arr = np.asarray(row_tar_code, dtype=np.int32)
    act_ea_arr = np.asarray(row_is_actor_ea, dtype=np.uint8)
    act_code_arr = np.asarray(row_actor_code, dtype=np.int32)
    create_arr = np.asarray(row_is_create, dtype=np.uint8)
    ev_time_arr = np.asarray(event_times, dtype=np.int32)

    del row_event_idx, row_is_ref, row_cat_code, row_src_code, row_tar_code, row_is_actor_ea, row_actor_code, row_is_create
    n_rows = len(ev_arr)
    n_events = len(ev_time_arr)
    print(f"Loaded {n_files} files: {n_events:,} atomic events, {n_rows:,} relational rows in {time.perf_counter()-t0:.2f}s")

    # =========================================================================
    # MODULE D1: Event Bundle Multiplicity & Intra-Event Target Co-Occurrence Lift
    # =========================================================================
    ev_tot_counts = np.bincount(ev_arr, minlength=n_events)
    ref_mask = is_ref_arr == 1
    ev_ref_counts = np.bincount(ev_arr[ref_mask], minlength=n_events)
    active_ref_bundles = ev_ref_counts[ev_ref_counts > 0]

    d1_summary = {
        "n_files": n_files,
        "n_events": int(n_events),
        "n_rows": int(n_rows),
        "n_ea_rows": int((~ref_mask).sum()),
        "n_ref_rows": int(ref_mask.sum()),
        "n_ref_emitting_events": int(len(active_ref_bundles)),
        "bundle_all_mean": round(float(ev_tot_counts.mean()), 4),
        "bundle_all_median": float(np.median(ev_tot_counts)),
        "bundle_all_p90": float(np.percentile(ev_tot_counts, 90)),
        "bundle_all_p99": float(np.percentile(ev_tot_counts, 99)),
        "bundle_all_max": int(ev_tot_counts.max()) if n_events else 0,
        "bundle_all_gini": round(gini_coeff(ev_tot_counts), 4),
        "share_rows_in_multirow_events_ge2": round(float(ev_tot_counts[ev_tot_counts >= 2].sum() / max(n_rows, 1) * 100), 2),
        "share_rows_in_compound_events_ge5": round(float(ev_tot_counts[ev_tot_counts >= 5].sum() / max(n_rows, 1) * 100), 2),
        "share_rows_in_burst_events_ge10": round(float(ev_tot_counts[ev_tot_counts >= 10].sum() / max(n_rows, 1) * 100), 2),
        "bundle_ref_mean": round(float(active_ref_bundles.mean()), 4) if len(active_ref_bundles) else 0.0,
        "bundle_ref_p90": float(np.percentile(active_ref_bundles, 90)) if len(active_ref_bundles) else 0.0,
        "bundle_ref_p99": float(np.percentile(active_ref_bundles, 99)) if len(active_ref_bundles) else 0.0,
        "bundle_ref_max": int(active_ref_bundles.max()) if len(active_ref_bundles) else 0,
        "share_refs_in_multiref_events_ge2": round(float(active_ref_bundles[active_ref_bundles >= 2].sum() / max(int(ref_mask.sum()), 1) * 100), 2),
        "share_refs_in_multiref_events_ge5": round(float(active_ref_bundles[active_ref_bundles >= 5].sum() / max(int(ref_mask.sum()), 1) * 100), 2),
    }

    # Intra-event category co-occurrence on multi-ref events (m_Ref(e) >= 2)
    n_cats = len(cat_names)
    ref_ev = ev_arr[ref_mask]
    ref_cat = cat_arr[ref_mask]
    order_ref = np.argsort(ref_ev, kind="mergesort")
    s_ev = ref_ev[order_ref]
    s_cat = ref_cat[order_ref]
    splits = np.flatnonzero(np.diff(s_ev)) + 1
    starts = np.concatenate(([0], splits))
    ends = np.concatenate((splits, [len(s_ev)]))
    lengths = ends - starts
    multi_idx = np.flatnonzero(lengths >= 2)

    def count_cooc_pairs(cat_seq):
        mat = np.zeros((n_cats, n_cats), dtype=np.int64)
        for idx_m in multi_idx:
            st_i, en_i = starts[idx_m], ends[idx_m]
            uniq_c = np.unique(cat_seq[st_i:en_i])
            if len(uniq_c) == 1:
                # Same-category multi-ref event
                c0 = uniq_c[0]
                if en_i - st_i >= 2:
                    mat[c0, c0] += 1
            else:
                # All distinct pairs + self if count>=2
                counts_c = Counter(cat_seq[st_i:en_i].tolist())
                for c0, cnt0 in counts_c.items():
                    if cnt0 >= 2:
                        mat[c0, c0] += 1
                for a_i in range(len(uniq_c)):
                    for b_i in range(a_i + 1, len(uniq_c)):
                        mat[uniq_c[a_i], uniq_c[b_i]] += 1
        return mat

    obs_mat = count_cooc_pairs(s_cat)
    rng_d1 = np.random.default_rng(20261225)
    null_mats = np.zeros((mc_null_trials, n_cats, n_cats), dtype=np.float64)
    perm_cat = s_cat.copy()
    for tr in range(mc_null_trials):
        rng_d1.shuffle(perm_cat)
        null_mats[tr] = count_cooc_pairs(perm_cat)

    null_mean = null_mats.mean(axis=0)
    null_std = null_mats.std(axis=0)
    lift_rows = []
    for i in range(n_cats):
        for j in range(i, n_cats):
            obs_v = int(obs_mat[i, j])
            exp_v = float(null_mean[i, j])
            if obs_v >= 5 and exp_v >= 1.0:
                sd_v = float(null_std[i, j])
                lift = obs_v / exp_v
                z = (obs_v - exp_v) / sd_v if sd_v > 1e-9 else 0.0
                lift_rows.append({
                    "cat_a": cat_names[i],
                    "cat_b": cat_names[j],
                    "is_cross_type": i != j,
                    "observed_events": obs_v,
                    "null_expected_events": round(exp_v, 2),
                    "lift": round(lift, 3),
                    "z_score": round(z, 2),
                })
    lift_rows.sort(key=lambda x: (-x["is_cross_type"], -abs(x["z_score"]), -x["lift"]))

    # =========================================================================
    # MODULE D2: Matched-Budget Structural Perturbation (Edge vs Event-Uniform vs Event-Burst)
    # =========================================================================
    # Pre-index per-event row slices for fast evaluation
    order_all = np.argsort(ev_arr, kind="mergesort")
    sp_all = np.flatnonzero(np.diff(ev_arr[order_all])) + 1
    ev_starts = np.concatenate(([0], sp_all))
    ev_ends = np.concatenate((sp_all, [n_rows]))
    ev_sizes = ev_ends - ev_starts  # matches ev_tot_counts for present events

    # Baseline 2-hop accountability paths: (actor_code, src_code, tar_code)
    # Map each src_code -> list of row indices that are actor_EA, and each REF row -> (src_code, tar_code)
    ea_act_rows = np.flatnonzero(act_ea_arr == 1)
    ref_rows = np.flatnonzero(ref_mask)

    # Pre-compute total co-contextual reference pairs within the same event: sum_{e} C(m_Ref(e), 2)
    base_co_pairs = int(np.sum(ev_ref_counts.astype(np.int64) * (ev_ref_counts.astype(np.int64) - 1) // 2))
    # Pre-compute baseline valid 2-hop (src_code having >=1 surviving actor_EA) weighted over surviving REF rows
    src_actor_deg_full = np.bincount(src_arr[ea_act_rows], minlength=len(entity_intern))
    base_2hop_refs = int(np.sum(src_actor_deg_full[src_arr[ref_rows]] > 0))
    multi_row_events_mask = ev_sizes >= 2
    n_multirow_events = int(multi_row_events_mask.sum())

    def eval_keep_mask(keep: np.ndarray):
        # 1. Surviving 2-hop accountable Reference records (src artifact still has >=1 surviving Actor EventAction AND Reference row survives)
        surv_ea_act = ea_act_rows[keep[ea_act_rows]]
        surv_src_deg = np.bincount(src_arr[surv_ea_act], minlength=len(entity_intern))
        surv_refs = ref_rows[keep[ref_rows]]
        acc_2hop = int(np.sum(surv_src_deg[src_arr[surv_refs]] > 0))
        acc_pct = 100.0 * acc_2hop / max(base_2hop_refs, 1)

        # 2. Surviving co-contextual reference pairs inside same event
        surv_ev_ref_cnt = np.bincount(ev_arr[surv_refs], minlength=n_events).astype(np.int64)
        co_pairs = int(np.sum(surv_ev_ref_cnt * (surv_ev_ref_cnt - 1) // 2))
        co_pct = 100.0 * co_pairs / max(base_co_pairs, 1)

        # 3. Frankenstein / Partially Mutilated Multi-Row Event Rate (% of multi-row events that survive partially with 1 <= kept < m(e))
        kept_per_ev = np.bincount(ev_arr[keep], minlength=n_events)
        surv_multi = (ev_sizes >= 2) & (kept_per_ev > 0)
        mutilated = surv_multi & (kept_per_ev < ev_sizes)
        mutil_pct = 100.0 * int(mutilated.sum()) / max(int(surv_multi.sum()), 1)

        return acc_pct, co_pct, mutil_pct

    rng_d2 = np.random.default_rng(20261226)
    budgets = [0.01, 0.05, 0.10, 0.20]
    d2_results = []

    # Burst event weights proportional to bundle size^1.5 to model compound release/PR/review event replacement
    burst_weights = (ev_sizes.astype(np.float64) ** 1.5)
    burst_probs = burst_weights / burst_weights.sum()

    for p in budgets:
        target_drop = max(1, int(round(p * n_rows)))
        for regime in ("Edge-Uniform", "Event-Uniform", "Event-Burst"):
            acc_list, co_list, mut_list, actual_drops = [], [], [], []
            for _ in range(pert_trials):
                keep = np.ones(n_rows, dtype=bool)
                if regime == "Edge-Uniform":
                    drop_idx = rng_d2.choice(n_rows, size=target_drop, replace=False)
                    keep[drop_idx] = False
                elif regime == "Event-Uniform":
                    perm_ev = rng_d2.permutation(n_events)
                    csum = np.cumsum(ev_sizes[perm_ev])
                    k_ev = int(np.searchsorted(csum, target_drop, side="left")) + 1
                    chosen_evs = perm_ev[:k_ev]
                    dropped = 0
                    for ce in chosen_evs:
                        st_i, en_i = ev_starts[ce], ev_ends[ce]
                        if dropped + (en_i - st_i) <= target_drop or dropped == 0:
                            keep[order_all[st_i:en_i]] = False
                            dropped += (en_i - st_i)
                        elif abs((dropped + en_i - st_i) - target_drop) < abs(target_drop - dropped):
                            keep[order_all[st_i:en_i]] = False
                            dropped += (en_i - st_i)
                            break
                        else:
                            break
                else:  # Event-Burst
                    perm_ev = rng_d2.choice(n_events, size=min(n_events, max(50, int(target_drop * 1.5))), replace=False, p=burst_probs)
                    dropped = 0
                    for ce in perm_ev:
                        st_i, en_i = ev_starts[ce], ev_ends[ce]
                        if dropped + (en_i - st_i) <= target_drop or dropped == 0:
                            keep[order_all[st_i:en_i]] = False
                            dropped += (en_i - st_i)
                        elif abs((dropped + en_i - st_i) - target_drop) < abs(target_drop - dropped):
                            keep[order_all[st_i:en_i]] = False
                            dropped += (en_i - st_i)
                            break
                        else:
                            break
                actual_drops.append(int((~keep).sum()))
                a_p, c_p, m_p = eval_keep_mask(keep)
                acc_list.append(a_p)
                co_list.append(c_p)
                mut_list.append(m_p)

            d2_results.append({
                "budget_p": p,
                "target_drop_rows": target_drop,
                "mean_actual_drop_rows": round(float(np.mean(actual_drops)), 1),
                "regime": regime,
                "accountability_2hop_retention_pct": round(float(np.mean(acc_list)), 3),
                "accountability_2hop_sd": round(float(np.std(acc_list)), 3),
                "co_contextual_pair_survival_pct": round(float(np.mean(co_list)), 3),
                "co_contextual_pair_sd": round(float(np.std(co_list)), 3),
                "frankenstein_partial_event_mutilation_pct": round(float(np.mean(mut_list)), 3),
            })

    # =========================================================================
    # MODULE D3: Matched-Budget Temporal Perturbation (Edge-Time-Swap vs Event-Time-Swap)
    # =========================================================================
    # Determine observed creation time t_create(entity) for entities having creation_arr == 1
    row_times_base = ev_time_arr[ev_arr]
    INF_T = 2_000_000_000
    t_create = np.full(len(entity_intern), INF_T, dtype=np.int32)
    cr_rows = np.flatnonzero(create_arr == 1)
    if len(cr_rows) > 0:
        np.minimum.at(t_create, src_arr[cr_rows], row_times_base[cr_rows])

    # Check target references & non-creation actions pointing to created in-corpus artifacts
    valid_tar_mask = (tar_arr >= 0)
    tar_has_birth = np.zeros(n_rows, dtype=bool)
    tar_birth_t = np.full(n_rows, INF_T, dtype=np.int32)
    tar_birth_t[valid_tar_mask] = t_create[tar_arr[valid_tar_mask]]
    tar_has_birth = tar_birth_t < INF_T

    src_birth_t = t_create[src_arr]
    src_has_birth = (src_birth_t < INF_T) & (create_arr == 0)

    # Baseline violations in raw unperturbed data
    base_viol_mask = (tar_has_birth & (row_times_base < tar_birth_t)) | (src_has_birth & (row_times_base < src_birth_t))
    base_eval_denom = int(np.sum(tar_has_birth | src_has_birth))
    base_viol_cnt = int(base_viol_mask.sum())

    rng_d3 = np.random.default_rng(20261227)
    d3_results = []
    for p in (0.01, 0.05, 0.10):
        target_swap_rows = max(2, int(round(p * n_rows)))
        for regime in ("Edge-Time-Swap", "Event-Time-Swap"):
            excess_viol_pcts = []
            split_time_ev_pcts = []
            max_burst_clusters = []
            p99_burst_clusters = []

            for _ in range(pert_trials):
                rt = row_times_base.copy()
                if regime == "Edge-Time-Swap":
                    k_pairs = max(1, target_swap_rows // 2)
                    chosen = rng_d3.choice(n_rows, size=2 * k_pairs, replace=False)
                    a_idx, b_idx = chosen[:k_pairs], chosen[k_pairs:]
                    tmp = rt[a_idx].copy()
                    rt[a_idx] = rt[b_idx]
                    rt[b_idx] = tmp
                    # Per-fault burst size (each swapped pair is 1 independent fault affecting 2 edges)
                    fault_viol_a = ((tar_has_birth[a_idx] & (rt[a_idx] < tar_birth_t[a_idx])) | (src_has_birth[a_idx] & (rt[a_idx] < src_birth_t[a_idx]))).astype(np.int32)
                    fault_viol_b = ((tar_has_birth[b_idx] & (rt[b_idx] < tar_birth_t[b_idx])) | (src_has_birth[b_idx] & (rt[b_idx] < src_birth_t[b_idx]))).astype(np.int32)
                    fault_clusters = fault_viol_a + fault_viol_b
                else:  # Event-Time-Swap
                    perm_ev = rng_d3.permutation(n_events)
                    csum = np.cumsum(ev_sizes[perm_ev])
                    n_sel = max(2, int(np.searchsorted(csum, target_swap_rows, side="left")) + 1)
                    if n_sel % 2 == 1:
                        n_sel = min(n_events - (n_events % 2), n_sel + 1)
                    sel_evs = perm_ev[:n_sel]
                    half = len(sel_evs) // 2
                    ev_a, ev_b = sel_evs[:half], sel_evs[half:2 * half]
                    fault_clusters = []
                    for ea_i, eb_i in zip(ev_a, ev_b):
                        ta = ev_time_arr[ea_i]
                        tb = ev_time_arr[eb_i]
                        sl_a = order_all[ev_starts[ea_i]:ev_ends[ea_i]]
                        sl_b = order_all[ev_starts[eb_i]:ev_ends[eb_i]]
                        rt[sl_a] = tb
                        rt[sl_b] = ta
                        va = int(np.sum((tar_has_birth[sl_a] & (tb < tar_birth_t[sl_a])) | (src_has_birth[sl_a] & (tb < src_birth_t[sl_a]))))
                        vb = int(np.sum((tar_has_birth[sl_b] & (ta < tar_birth_t[sl_b])) | (src_has_birth[sl_b] & (ta < src_birth_t[sl_b]))))
                        fault_clusters.append(va + vb)
                    fault_clusters = np.asarray(fault_clusters, dtype=np.int32) if len(fault_clusters) else np.zeros(1, dtype=np.int32)

                new_viol_mask = (tar_has_birth & (rt < tar_birth_t)) | (src_has_birth & (rt < src_birth_t))
                excess_v = max(0, int(new_viol_mask.sum()) - base_viol_cnt)
                excess_viol_pcts.append(100.0 * excess_v / max(base_eval_denom, 1))

                # Check intra-event timestamp desynchronization across multi-row events
                rt_ordered = rt[order_all]
                ev_min_t = np.minimum.reduceat(rt_ordered, ev_starts)
                ev_max_t = np.maximum.reduceat(rt_ordered, ev_starts)
                split_multi = int(np.sum((ev_sizes >= 2) & (ev_min_t != ev_max_t)))
                split_time_ev_pcts.append(100.0 * split_multi / max(n_multirow_events, 1))

                nz_clusters = fault_clusters[fault_clusters > 0]
                p99_burst_clusters.append(float(np.percentile(nz_clusters, 99)) if len(nz_clusters) else 0.0)
                max_burst_clusters.append(int(fault_clusters.max()) if len(fault_clusters) else 0)

            d3_results.append({
                "budget_p": p,
                "regime": regime,
                "causal_checkable_rows": base_eval_denom,
                "excess_causal_violation_pct": round(float(np.mean(excess_viol_pcts)), 4),
                "desynchronized_multirow_events_pct": round(float(np.mean(split_time_ev_pcts)), 3),
                "cascading_violation_cluster_p99": round(float(np.mean(p99_burst_clusters)), 2),
                "cascading_violation_cluster_max": round(float(np.mean(max_burst_clusters)), 1),
            })

    # Top repositories sorted by reference_rows and by total_rows
    top_repos = sorted(
        [{"file": k, **v} for k, v in per_file_stats.items()],
        key=lambda x: (-x["reference_rows"], -x["total_rows"]),
    )
    top_repos_by_total = sorted(
        [{"file": k, **v} for k, v in per_file_stats.items()],
        key=lambda x: (-x["total_rows"], -x["reference_rows"]),
    )
    d1_summary["n_files_with_reference"] = sum(1 for v in per_file_stats.values() if v["reference_rows"] > 0)

    payload = {
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
        "d1_bundle_and_cooccurrence_summary": d1_summary,
        "d1_top_cooccurrence_lifts": lift_rows[:25],
        "d2_structural_perturbation": d2_results,
        "d3_temporal_perturbation": d3_results,
        "top_repositories_dual_family": top_repos[:20],
        "top_repositories_by_total_rows": top_repos_by_total[:20],
    }

    out_json = out_dir / "ch4_event_atomic_diagnostics_results.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved diagnostic results to {out_json} (total runtime: {payload['elapsed_seconds']}s)")
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample-dir", type=Path, default=None, help="Directory with unzipped sample *_2023.csv files")
    ap.add_argument("--tar", type=Path, default=None, help="Path to frozen Zenodo .tar.gz archive")
    ap.add_argument("--whitelist", type=Path, default=None, help="Optional file containing 353 whitelist CSV filenames")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory for JSON/MD results")
    ap.add_argument("--mc-null", type=int, default=50)
    ap.add_argument("--pert-trials", type=int, default=15)
    args = ap.parse_args()

    if args.tar:
        wl = set()
        if args.whitelist and args.whitelist.exists():
            txt = args.whitelist.read_text(encoding="utf-8")
            for tok in txt.replace(",", "\n").replace('"', "\n").splitlines():
                tok = tok.strip()
                if tok.endswith("_2023.csv"):
                    wl.add(Path(tok).name)
        run_suite(iter_csv_streams_from_tar(args.tar, wl), args.out_dir, args.mc_null, args.pert_trials)
    elif args.sample_dir:
        run_suite(iter_csv_streams_from_dir(args.sample_dir), args.out_dir, args.mc_null, args.pert_trials)
    else:
        raise SystemExit("Specify either --sample-dir or --tar")


if __name__ == "__main__":
    main()
