"""Upgrade Figures 1, 2, and 3 to publication-grade Type-42 serif vector graphics
matching Figure 4 (paper-figure-aesthetics-and-grammar Laws 1-5), fixing the 5-bucket
observability label and rendering high-DPI PNGs for pixel-level visual inspection."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

plt.rcParams.update({
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
})

ROOT = Path(r"c:\Users\admin\Documents\ChatGPT\ch4")
FIG_DIR = ROOT / "peerj_cs_overleaf_bundle" / "figures"
PNG_DIR = ROOT / "peerj_cs_prep" / "diagnostics_full_353"
FIG_DIR.mkdir(parents=True, exist_ok=True)
PNG_DIR.mkdir(parents=True, exist_ok=True)

BLUE = "#1F6FB2"
GREEN = "#2E7D47"
ORANGE = "#C86D1F"
RED = "#B84B39"
PURPLE = "#6A3D9A"
SLATE = "#5A6B7C"


def draw_fig1_pipeline():
    fig, ax = plt.subplots(figsize=(10.6, 4.6))
    ax.set_xlim(0, 10.6)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    boxes_top = [
        (0.25, 2.55, 3.10, 1.45, "#F3F8FD", BLUE, "#DCEAF8",
         "Stage 1: OSDB Cohort Curation",
         "• dbdb.io (636) + DB-Engines (250) -> 690\n"
         "• 675 OSS-licensed -> 601 GitHub repo_ids\n"
         "• 383 active (2023) -> 353 OSDBs (92.17%)"),
        (3.75, 2.55, 3.10, 1.45, "#F3F8FD", BLUE, "#DCEAF8",
         "Stage 2: Hygiene & Pre-Masking",
         "• OpenDigger ClickHouse (2023 UTC logs)\n"
         "• dedup_content(): blank repeated issue_title\n"
         "• mask_code(): mask ```code```, `span`, >quote"),
        (7.25, 2.55, 3.10, 1.45, "#F3F8FD", BLUE, "#DCEAF8",
         "Stage 3: Dual-HIN Schema Contract",
         "• 15 entity classes + boundary Object\n"
         "• Rename-invariant keys (PR_<repo>#<num>)\n"
         "• Group rows into 3,085,114 event_id bundles"),
    ]
    boxes_bot = [
        (7.25, 0.38, 3.10, 1.45, "#FFF9F2", ORANGE, "#FCE8D2",
         "Stage 4: 12-Family Pattern Parsing",
         "• Hierarchical autolink & URL regexes\n"
         "• duplicate_matching overlap suppression\n"
         "• Anchor every body ref to host artifact"),
        (3.75, 0.38, 3.10, 1.45, "#FFF9F2", ORANGE, "#FCE8D2",
         "Stage 5: 3-Tier Hybrid Resolution",
         "• Tier 1: Local ClickHouse opened-event lookup\n"
         "• Tier 2: Locality QueryCache (max_size=200)\n"
         "• Tier 3: Multi-token REST/GraphQL fallback"),
        (0.25, 0.38, 3.10, 1.45, "#F2FAF5", GREEN, "#D8EFE0",
         "Stage 6: Audit & FAIR Open Release",
         "• 12.53M rows (8.78M EA + 3.75M Ref, 19-class)\n"
         "• 200 SRS + 100 Rare blind audit & D1-D3 tests\n"
         "• Zenodo (CC BY 4.0) + PyPI gh-core v2.3.1"),
    ]

    for x, y, w, h, fc, ec, hfc, title, body in boxes_top + boxes_bot:
        outer = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.08",
                                       facecolor=fc, edgecolor=ec, linewidth=1.35)
        hdr = patches.FancyBboxPatch((x + 0.03, y + h - 0.34), w - 0.06, 0.31,
                                     boxstyle="round,pad=0.02,rounding_size=0.05",
                                     facecolor=hfc, edgecolor="none")
        ax.add_patch(outer)
        ax.add_patch(hdr)
        ax.text(x + 0.12, y + h - 0.18, title, fontsize=9.1, fontweight="bold", color="#1A1A1A", va="center")
        ax.text(x + 0.12, y + h - 0.46, body, fontsize=7.9, color="#222222", va="top", linespacing=1.38)

    arrow_kw = dict(arrowstyle="-|>,head_width=0.24,head_length=0.38", lw=1.5, color="#333333")
    # Top row left -> right
    ax.annotate("", xy=(3.69, 3.28), xytext=(3.41, 3.28), arrowprops=arrow_kw)
    ax.annotate("", xy=(7.19, 3.28), xytext=(6.91, 3.28), arrowprops=arrow_kw)
    # Right column top -> bottom
    ax.annotate("", xy=(8.80, 1.90), xytext=(8.80, 2.48), arrowprops=arrow_kw)
    ax.text(8.92, 2.19, "8 text-bearing\nevent streams", fontsize=7.4, color=ORANGE, va="center", fontstyle="italic")
    # Bottom row right -> left
    ax.annotate("", xy=(6.91, 1.10), xytext=(7.19, 1.10), arrowprops=arrow_kw)
    ax.annotate("", xy=(3.41, 1.10), xytext=(3.69, 1.10), arrowprops=arrow_kw)

    # Central horizontal banner note between rows
    ax.text(3.55, 2.19, "Automated inside open-source Python package  gh-core  (Stages 2–5)  |  1:1 Event Parity: 3,085,114 events",
            ha="center", va="center", fontsize=8.1, fontweight="bold", color=BLUE,
            bbox=dict(boxstyle="round,pad=0.24", facecolor="#F8FAFD", edgecolor="#B8CCE0", lw=0.8))

    ax.text(5.30, 4.34, "OSDB-Ref Six-Stage Data Lifecycle Governance & gh-core Processing Architecture",
            ha="center", va="center", fontsize=10.8, fontweight="bold", color="#111111")

    fig.savefig(FIG_DIR / "fig1_lifecycle_pipeline.pdf", bbox_inches="tight", pad_inches=0.06)
    fig.savefig(PNG_DIR / "fig1_lifecycle_pipeline.png", dpi=220, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def draw_fig2_schema():
    fig, ax = plt.subplots(figsize=(10.8, 4.45))
    ax.set_xlim(0, 10.8)
    ax.set_ylim(0, 4.45)
    ax.axis("off")

    p1 = patches.FancyBboxPatch((0.15, 0.18), 4.95, 3.95, boxstyle="round,pad=0.06,rounding_size=0.08",
                                facecolor="#FAFBFD", edgecolor="#8C9BAE", lw=1.15)
    p2 = patches.FancyBboxPatch((5.32, 0.18), 5.33, 3.95, boxstyle="round,pad=0.06,rounding_size=0.08",
                                facecolor="#FFFDF9", edgecolor="#D49B63", lw=1.15)
    ax.add_patch(p1)
    ax.add_patch(p2)

    ax.text(2.62, 3.93, "(a) Event-Bundled Dual-Family HIN Schema (EB-CTAHG)",
            ha="center", va="center", fontsize=9.5, fontweight="bold", color=BLUE)
    ax.text(7.98, 3.93, "(b) Event Bundle Instantiation: Kylin event_id = 30278069117",
            ha="center", va="center", fontsize=9.5, fontweight="bold", color=ORANGE)

    nodes_a = [
        (0.95, 2.72, 1.40, 0.90, "Actor Node\nA_<actor_id>\n(188.8K trig / 16.9K ref)", "#DCEAF8", BLUE),
        (2.65, 2.72, 1.48, 0.90, "Host Source Artifact\nPR / Issue / Commit\n(Composite PK)", "#D8EFE0", GREEN),
        (4.32, 2.72, 1.38, 0.90, "Repo / Branch / Tag\nR_<repo_id>\n(353 Source OSDBs)", "#DCEAF8", BLUE),
        (1.62, 0.92, 1.95, 0.92, "Verified Target Entity\n13 Concrete GitHub Classes\n(1.78M rows; 6,563 Repos)", "#FCE8D2", ORANGE),
        (3.88, 0.92, 2.02, 0.92, "Observability Boundary\nObject & <Type>_None\n(1.97M preserved rows)", "#EFE5F7", PURPLE),
    ]
    for cx, cy, w, h, txt, fc, ec in nodes_a:
        box = patches.FancyBboxPatch((cx - w/2, cy - h/2), w, h, boxstyle="round,pad=0.03,rounding_size=0.06",
                                     facecolor=fc, edgecolor=ec, lw=1.25)
        ax.add_patch(box)
        ax.text(cx, cy, txt, ha="center", va="center", fontsize=7.5, color="#111111", linespacing=1.28)

    # Structural EventAction arrows (Host Source Artifact -> Actor and -> Repo/Branch/Tag, matching Listing 1)
    ax.annotate("", xy=(1.67, 2.72), xytext=(1.89, 2.72), arrowprops=dict(arrowstyle="-|>", lw=1.5, color=BLUE))
    ax.annotate("", xy=(3.60, 2.72), xytext=(3.42, 2.72), arrowprops=dict(arrowstyle="-|>", lw=1.5, color=BLUE))
    ax.text(2.65, 3.44, "Solid: EventAction Backbone (8,777,924 edges, 15 event streams)",
            ha="center", va="center", fontsize=7.8, color=BLUE, fontweight="bold")

    # Textual Reference arrows
    ax.annotate("", xy=(1.75, 1.42), xytext=(2.42, 2.24), arrowprops=dict(arrowstyle="-|>", lw=1.5, ls="--", color=ORANGE))
    ax.annotate("", xy=(3.68, 1.42), xytext=(2.90, 2.24), arrowprops=dict(arrowstyle="-|>", lw=1.5, ls="--", color=PURPLE))
    ax.text(2.65, 1.82, "Dashed: Textual Reference (3,749,037 edges, 19 classes)",
            ha="center", va="center", fontsize=7.7, color=ORANGE, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.85))

    # Right panel: center source node
    cbox = patches.FancyBboxPatch((5.48, 1.58), 1.78, 1.08, boxstyle="round,pad=0.04,rounding_size=0.06",
                                  facecolor="#D8EFE0", edgecolor=GREEN, lw=1.45)
    ax.add_patch(cbox)
    ax.text(6.37, 2.12, "Source Artifact\nPR_28738447#2135\n(apache/kylin)\n2023-07-07 21:56:03",
            ha="center", va="center", fontsize=7.6, fontweight="bold", color="#111111", linespacing=1.28)

    targets_b = [
        (9.12, 3.30, "5x EventAction Edges:\nA_49699333 (OpenedBy),\nR_28738447 (x2), 2x Branch", "#DCEAF8", BLUE, "-"),
        (9.12, 2.38, "1x Cross-Repo Entity Ref:\nR_33745913 (h2database)\n[Verified repo_id = 33745913]", "#FCE8D2", ORANGE, "--"),
        (9.12, 1.46, "1x In-Repo Service Object:\nkylin/network/alerts\n[Object + repo_id = 28738447]", "#EFE5F7", PURPLE, "--"),
        (9.12, 0.60, "2x Keyless External Objects:\ndocs.github.com + badge URL\n[Verbatim match_text retained]", "#EFE5F7", PURPLE, "--"),
    ]
    for tx, ty, label, fc, ec, ls in targets_b:
        tb = patches.FancyBboxPatch((tx - 1.38, ty - 0.34), 2.76, 0.68, boxstyle="round,pad=0.03,rounding_size=0.05",
                                    facecolor=fc, edgecolor=ec, lw=1.15)
        ax.add_patch(tb)
        ax.text(tx, ty, label, ha="center", va="center", fontsize=7.25, color="#111111", linespacing=1.22)
        ax.annotate("", xy=(tx - 1.43, ty), xytext=(7.29, 2.12),
                    arrowprops=dict(arrowstyle="-|>", lw=1.35, ls=ls, color=ec))

    fig.savefig(FIG_DIR / "fig2_dual_hin_kylin_schema.pdf", bbox_inches="tight", pad_inches=0.06)
    fig.savefig(PNG_DIR / "fig2_dual_hin_kylin_schema.png", dpi=220, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def draw_fig3_observability():
    data = [
        ("GitHub_Service_External_Links", 0, 0, 1322105, 0, 307825),
        ("PullRequest", 671249, 809, 0, 0, 9),
        ("Actor", 475236, 472, 0, 0, 0),
        ("Issue", 279243, 2495, 0, 0, 10),
        ("Commit", 254927, 143, 0, 0, 0),
        ("GitHub_Files_FileChanges", 0, 0, 0, 193415, 0),
        ("Repo", 74048, 0, 0, 0, 480),
        ("GitHub_GenSer_Other_Links", 0, 0, 62683, 0, 0),
        ("GitHub_Other_Service", 0, 0, 32832, 0, 0),
        ("Branch_Tag_GHDir", 0, 0, 0, 24108, 0),
        ("IssueComment", 13230, 125, 0, 0, 0),
        ("SHA (legacy unconfirmed)", 0, 0, 0, 0, 13127),
        ("PullRequestReview", 0, 8076, 0, 0, 0),
        ("Gollum", 5695, 84, 0, 0, 0),
        ("PullRequestReviewComment", 0, 3775, 0, 0, 0),
        ("Release", 1949, 1, 0, 0, 0),
        ("Branch", 581, 0, 0, 0, 0),
        ("Tag", 300, 0, 0, 0, 0),
        ("CommitComment", 5, 0, 0, 0, 0),
    ]
    data.reverse()
    labels = [d[0] for d in data]
    totals = [sum(d[1:]) for d in data]
    real_id = np.array([d[1] for d in data], dtype=float)
    none_ph = np.array([d[2] for d in data], dtype=float)
    ext_srv = np.array([d[3] for d in data], dtype=float)
    file_dir = np.array([d[4] for d in data], dtype=float)
    other_un = np.array([d[5] for d in data], dtype=float)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 5.8), sharey=True, gridspec_kw={"width_ratios": [1.32, 1.08]})
    plt.subplots_adjust(left=0.22, right=0.98, top=0.86, bottom=0.10, wspace=0.08)
    y = np.arange(len(labels))

    ax1.barh(y, totals, color=BLUE, edgecolor="#164E7F", linewidth=0.5, height=0.68, zorder=3)
    ax1.set_xscale("log")
    ax1.set_xlim(1, 1.4e7)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8.4)
    ax1.set_xlabel("Reference Record Count (Log10 Scale; N = 3,749,037)", fontsize=9.0)
    ax1.set_title("(a) Heavy-Tail Volume Across 19 Categories", fontsize=9.8, fontweight="bold", loc="left", pad=8)
    ax1.grid(axis="x", linestyle="--", linewidth=0.5, alpha=0.45, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for yi, tot in zip(y, totals):
        ax1.text(tot * 1.18, yi, f"{tot:,}", va="center", fontsize=7.6, color="#1A1A1A", fontweight="bold")

    tot_arr = np.array(totals, dtype=float)
    p1 = 100 * real_id / tot_arr
    p2 = 100 * none_ph / tot_arr
    p3 = 100 * ext_srv / tot_arr
    p4 = 100 * file_dir / tot_arr
    p5 = 100 * other_un / tot_arr

    b1 = ax2.barh(y, p1, color=GREEN, height=0.68, label="Verified Entity Key (1,776,463 | 47.4%)")
    b2 = ax2.barh(y, p2, left=p1, color="#E69F00", height=0.68, label="<Type>_None Placeholder (15,980 | 0.4%)")
    b3 = ax2.barh(y, p3, left=p1 + p2, color="#56B4E9", height=0.68, label="External / Service URL (1,417,620 | 37.8%)")
    b4 = ax2.barh(y, p4, left=p1 + p2 + p3, color="#CC79A7", height=0.68, label="File / Branch / Dir Path (217,523 | 5.8%)")
    b5 = ax2.barh(y, p5, left=p1 + p2 + p3 + p4, color="#8C969E", height=0.68, label="Unresolved / Legacy SHA (321,451 | 8.6%)")
    ax2.set_xlim(0, 100)
    ax2.set_xlabel("Within-Category Target-Key Observability Share (%)", fontsize=9.0)
    ax2.set_title("(b) Five-Bucket Target-Key Observability Partition", fontsize=9.8, fontweight="bold", loc="left", pad=8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    # Hoist shared 5-bucket legend cleanly above panels so zero bars are covered!
    handles = [b1, b2, b3, b4, b5]
    leg_labels = [h.get_label() for h in handles]
    fig.legend(handles, leg_labels, loc="upper center", bbox_to_anchor=(0.60, 0.985),
               ncol=3, fontsize=7.9, frameon=True, facecolor="#FAFBFD", edgecolor="#CCCCCC")

    fig.savefig(FIG_DIR / "fig3_reference_19class_observability.pdf")
    fig.savefig(PNG_DIR / "fig3_reference_19class_observability.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    draw_fig1_pipeline()
    draw_fig2_schema()
    draw_fig3_observability()
    print("Upgraded fig1, fig2, fig3 PDFs and PNGs cleanly.")
