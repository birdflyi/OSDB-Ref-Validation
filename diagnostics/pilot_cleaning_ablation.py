import csv
import re
import sys
from pathlib import Path

notes_dir = Path(r".\peerj_cs_prep\prior_github_notes")
sample_dir = notes_dir / "sample_data"

# Load re_ref_patterns from gh_core_GH_CoRE_data_dict_settings.py
namespace = {}
exec((notes_dir / "gh_core_GH_CoRE_data_dict_settings.py").read_text(encoding="utf-8"), namespace)
re_ref_patterns = namespace["re_ref_patterns"]

code_block_pat = re.compile(r"```(.*?)```", re.DOTALL)
inline_code_pat = re.compile(r"`([^`]+)`")
quote_pat = re.compile(r">.*\r?\n")

def mask_only_code(s: str) -> str:
    s = re.sub(code_block_pat, "[CODE_BLOCK]", s)
    s = re.sub(inline_code_pat, "[INLINE_CODE]", s)
    return s

def mask_full(s: str) -> str:
    s = mask_only_code(s)
    s = re.sub(quote_pat, "[SINGLELINE_CODE]", s)
    return s

compiled = {k: [re.compile(p) for p in pats] for k, pats in re_ref_patterns.items()}
msg_cols = ["issue_title", "body", "push_commits.message", "release_body"]

totals = {"raw_unmasked": 0, "after_code_mask": 0, "after_full_mask": 0}
by_family = {k: [0, 0, 0] for k in compiled}
events_with_code_blocks = 0
events_with_quotes = 0
total_events = 0

for csv_path in sorted(sample_dir.glob("repos_dedup_content__*.csv")):
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_events += 1
            texts = [row.get(c, "") or "" for c in msg_cols if row.get(c)]
            joined = "\n".join(texts)
            if "```" in joined or "`" in joined:
                events_with_code_blocks += 1
            if "\n>" in joined or joined.startswith(">"):
                events_with_quotes += 1
            for c in msg_cols:
                val = row.get(c, "") or ""
                if not val or val == "[]":
                    continue
                val_code = mask_only_code(val)
                val_full = mask_full(val)
                for fam, plist in compiled.items():
                    c0 = sum(len(p.findall(val)) for p in plist)
                    c1 = sum(len(p.findall(val_code)) for p in plist)
                    c2 = sum(len(p.findall(val_full)) for p in plist)
                    totals["raw_unmasked"] += c0
                    totals["after_code_mask"] += c1
                    totals["after_full_mask"] += c2
                    by_family[fam][0] += c0
                    by_family[fam][1] += c1
                    by_family[fam][2] += c2

print(f"Total sample events: {total_events} | Events with code spans: {events_with_code_blocks} | Events with > quotes: {events_with_quotes}")
print("Totals:", totals)
elim_total = totals["raw_unmasked"] - totals["after_full_mask"]
print(f"Eliminated false/echo matches by mask_code(): {elim_total} / {totals['raw_unmasked']} ({elim_total / max(totals['raw_unmasked'],1)*100:.2f}%)")
for fam, (c0, c1, c2) in sorted(by_family.items(), key=lambda x: -(x[1][0] - x[1][2])):
    if c0 > 0:
        print(f"  {fam:20s}: raw={c0:5d} -> code_masked={c1:5d} -> full_masked={c2:5d} (suppressed {c0-c2:4d}, {(c0-c2)/c0*100:5.1f}%)")
