"""Readable and machine-readable outputs, no access to raw keys or annotation files."""
import csv
import io
import json
if __package__:
    from .table7_metrics import JUDGES, CODES
else:
    from table7_metrics import JUDGES, CODES

VIEWS = {"full":"全码", "both_reference_y":"双方真引用", "both_applicable":"双方适用",
         "both_resolved":"双方可判（含 P）", "both_asserted":"双方具体断言"}
CN = dict(zip(JUDGES, ("引用", "边界", "类型", "主键", "归仓")))
EN = dict(zip(JUDGES, ("Reference","Span","Type","Entity key","Repository")))


def dump(v):
    return json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False)+"\n"


def tab(rows):
    s=io.StringIO(newline="")
    w=csv.writer(s,quoting=csv.QUOTE_ALL,lineterminator="\r\n")
    w.writerows(rows)
    return s.getvalue().encode("utf-8-sig")


def pct(v):
    return "—" if v is None else f"{100*v:.2f}%"


def kap(v):
    return "—" if v is None else f"{v:.3f}"


def interval(v):
    return "—" if v is None else f"[{pct(v[0])}, {pct(v[1])}]"


def agreement_md(g):
    fields=g["dimensions"]
    out=[f"五维完全一致 {g['exact']}/{g['n']}（{pct(g['exact_rate'])}）。双方均判误报 {fields[JUDGES[0]]['both_ref_n']} 行。",
         "", "| 维度 | 分析集 | 配对数 | 同判 | 观察一致率 | 机会一致率 | κ |",
         "|---|---|---:|---:|---:|---:|---:|"]
    for f in JUDGES:
        for view,name in VIEWS.items():
            if f==JUDGES[0] and view in ("both_reference_y","both_applicable","both_asserted"):
                continue
            m=fields[f][view]
            out.append(f"| {CN[f]} | {name} | {m['n']} | {m['matches']} | {pct(m['po'])} | {pct(m['pe'])} | {kap(m['kappa'])} |")
    out += ["","| 维度 | 恰一方 NA | 恰一方 P | 至少一方 U | 双方 U |","|---|---:|---:|---:|---:|"]
    for f,d in fields.items():
        out.append(f"| {CN[f]} | {d['na_mismatch']} | {d['p_mismatch']} | {d['u_any']} | {d['u_both']} |")
    return "\n".join(out)


READING = """全码为主分析，逐维计算未加权名义 Cohen’s κ 和观察一致率。NA 包括误报短路。双方同为 U 只代表缺证判断相同。
下游敏感性依次限定双方引用 Y、再剔除任一 NA、再剔除任一 U、最后再剔除任一 P。引用维只另列排除 U 的结果。
这些子集依赖两人判断，不能替代主分析。— 表示不适用或无法定义。未作总体推断。"""


def agreement_tables(groups):
    metrics=[["group","dimension","view","n","matches","p_observed","p_expected","cohen_kappa"]]
    cm=[["group","dimension","view","label_a","label_b","count"]]
    for group,g in groups.items():
        for f,d in g["dimensions"].items():
            for view in VIEWS:
                m=d[view]
                metrics.append([group,f,view]+[m[k] for k in ("n","matches","po","pe","kappa")])
                for x in CODES:
                    for y in CODES:
                        cm.append([group,f,view,x,y,m["matrix"][x][y]])
    return {"agreement_by_view.csv":tab(metrics), "confusion_matrices.csv":tab(cm)}


def agreement_files(g, compare, run_id):
    n_diff=sum(bool(x["judge_differences"]) for x in compare)
    extra=sum(not x["judge_differences"] and bool(x["correction_differences"]) for x in compare)
    queue=[x for x in compare if x["flags"]]
    md=f"""# CH4 · 仲裁前独立一致性

批次 `{run_id}`

全表为混合样本，仅描述本次配对。纯标签分歧 {n_diff} 行，同码但更正值不同 {extra} 行。仲裁与核查并集 {len(queue)} 行。共同 U、结构化仓更正缺失也入队，不能把队列长度当作标签分歧数。

[打开仲裁台](arbitration.html) · [数值明细](agreement_by_view.csv) · [混淆矩阵](confusion_matrices.csv) · [分歧目录](discrepancies.csv)

{READING}

{agreement_md(g)}
"""
    rows=[["sample_id","differences","corrections","flags","A_labels","B_labels"]]
    for x in queue:
        rows.append([x["sample_id"]," | ".join(x["judge_differences"])," | ".join(x["correction_differences"]),
                     " | ".join(x["flags"])," / ".join(x["a"])," / ".join(x["b"])])
    return {"agreement.md":md, "agreement.json":dump(g), "discrepancies.csv":tab(rows),
            **agreement_tables({"ALL_300":g})}


def latex(srs):
    def val(x):
        return "--" if x is None else f"{100*x:.1f}"
    def kappa(x):
        return "--" if x is None else f"{x:.3f}"
    def rate(cell,field,num,den):
        v=cell[field]
        if v is None:
            return "-- & --"
        lo,hi=cell[field+"_ci"]
        return f"{cell['counts'][num]}/{cell[den]} & {val(v)} [{val(lo)}, {val(hi)}]"
    first,second=[],[]
    for f,c in srs["consensus"]["dimensions"].items():
        m=srs["agreement"]["dimensions"][f]["full"]
        counts=" & ".join(str(c["counts"][k]) if k!="P" or f in JUDGES[2:] else "--" for k in CODES)
        first.append(f"{EN[f]} & {counts} & {val(m['po'])} & {kappa(m['kappa'])} "+r"\\")
        second.append(f"{EN[f]} & {rate(c,'precision','Y','assert_n')} & {rate(c,'abstention','P','resolved_n')} "+r"\\")
    return r"""% Insert in the manuscript where the table is to be numbered.
\begin{table*}[htbp]
\centering
\caption{Independent agreement and adjudicated outcomes for the simple random sample of 200 extraction records.}
\label{tab:ch4-audit}
\begingroup\scriptsize
\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrrr@{}}
\hline
Dimension & Y & NA & P & N & U & Agreement (\%) & $\kappa$ \\
\hline
"""+"\n".join(first)+r"""
\hline
\end{tabular*}
\par\medskip
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrr@{}}
\hline
 & \multicolumn{2}{c}{Assertion precision} & \multicolumn{2}{c}{Conservative abstention} \\
Dimension & Ratio & \% [95\% CI] & Ratio & \% [95\% CI] \\
\hline
"""+"\n".join(second)+r"""
\hline
\end{tabular*}
\par\smallskip\raggedright
Observed agreement and unweighted Cohen's $\kappa$ use the two independent
annotation sets before adjudication, with all permitted codes retained.
Counts and ratios use adjudicated labels. Y and N denote correct and incorrect
assertions, P denotes a conservative placeholder, NA denotes non-applicability,
and U denotes insufficient evidence. Precision is $Y/(Y+N)$ and abstention
is $P/(Y+N+P)$. Intervals are two-sided Wilson score intervals.
A dash denotes a quantity that is undefined or inapplicable.\par
\endgroup
\end{table*}
"""


def final_files(payload):
    groups=payload["groups"]
    md=["# CH4 · Table 7 统计报告","",f"批次 `{payload['run_id']}`","",
        "主表使用 SRS_200。稀有层是专门抽取的样本，仅作补充。所有比例按输出行计数，不加权。五维不能当作独立重复观测。",
        "独立标注部分汇报两份工具辅助终稿的一致性。精确率、占位率来自仲裁后共识。双方同错也可能一致。","",
        "Wilson 95% 区间只针对主表有定义的比例，属于常规二项近似，未校正同事件内相关性或抽样设计效应。未估计召回率。",
        "",READING,""]
    flat=[["group","dimension",*CODES,"assert_n","precision","precision_lo","precision_hi",
           "resolved_n","abstention","abstention_lo","abstention_hi","pre_n","pre_observed","pre_kappa"]]
    for tier,d in groups.items():
        note="随机样本主表" if tier=="SRS_200" else "补充描述"
        md+=[f"## {tier} · {note}","",
             f"{d['consensus']['n']} 行，{d['events']} 个来源事件。进入仲裁或核查 {d['queue_n']} 行，最终含 U {d['u_rows']} 行。","",
             "| 维度 | Y | NA | P | N | U | Y/(Y+N) | 精确率 | 95% CI | P/(Y+N+P) | 占位率 | 95% CI |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|"]
        for f,c in d["consensus"]["dimensions"].items():
            cnt=c["counts"]
            m=d["agreement"]["dimensions"][f]["full"]
            pr=f"{cnt['Y']}/{c['assert_n']}" if c["assert_n"] else "—"
            ab=f"{cnt['P']}/{c['resolved_n']}" if f in JUDGES[2:] and c["resolved_n"] else "—"
            md.append("| "+" | ".join([CN[f],*[str(cnt[k])for k in CODES],pr,pct(c["precision"]),
                    interval(c["precision_ci"]),ab,pct(c["abstention"]),interval(c["abstention_ci"])])+" |")
            flat.append([tier,f,*[cnt[k]for k in CODES],c["assert_n"],c["precision"],
                         *(c["precision_ci"]or[None,None]),c["resolved_n"],c["abstention"],
                         *(c["abstention_ci"]or[None,None]),m["n"],m["po"],m["kappa"]])
        md+=["","### 仲裁前独立一致性","",agreement_md(d["agreement"]),""]
    return {"table7.tex":latex(groups["SRS_200"]), "report.md":"\n".join(md),
            "statistics.json":dump(payload), "statistics.csv":tab(flat),
            **agreement_tables({t:x["agreement"]for t,x in groups.items()})}
