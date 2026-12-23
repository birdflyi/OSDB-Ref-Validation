"""CH4 Table 7. Offline paired assessment, adjudication and coordinator reporting."""
import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path
import secrets
import sys

if __package__:
    from .table7_metrics import CODES, JUDGES, agreement, consensus
    from .table7_reports import agreement_files, final_files
    from .table7_arbitration_ui import render
else:
    from table7_metrics import CODES, JUDGES, agreement, consensus
    from table7_reports import agreement_files, final_files
    from table7_arbitration_ui import render

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / "ch4_audit_sample_200_srs_plus_100_strata_blind_MASTER_BLANK.csv"
A = ROOT / "annotator_A_lou_VERIFIED_FINAL.csv"
B = ROOT / "annotator_B_classmate_VERIFIED_FINAL.csv"
LOCK = ROOT / "annotator_A_history/V3_FROZEN_20261221/FREEZE_A_MANIFEST.json"
MANUAL = ROOT / "01_ANNOTATION_MANUAL_AND_DECISION_TREE.md"
ATR = ROOT / "annotator_A_triage.json"
DEFAULT_RUN = ROOT / "coordinator_table7/pair"
SCHEMA = "CH4-v2.1-V3-table7-1"
READONLY = ("sample_id source_repo source_repo_id event_id event_time event_type "
            "event_trigger src_entity_id context_field source_context display_start_in_context "
            "literal_candidate_count candidate_locations additional_contexts tar_entity_match_text "
            "tar_entity_type tar_entity_id target_repo_id target_repo_name").split()
EDIT = JUDGES + ["corrected_type", "corrected_target", "uncertainty_reason", "notes"]
REPO = ["corrected_repo_id", "corrected_repo_name"]
HEADER = READONLY + EDIT
TYPES = set("Repo Actor Issue PullRequest Commit Branch Tag Release Gollum Gist IssueComment "
            "PullRequestReview PullRequestReviewComment CommitComment Object".split())
IDS = [f"C4-{n:03d}" for n in range(1, 301)]
TIERS = {"SRS_200": 200, "RARE_STRATA_100": 100}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def safe(p):
    """Reject excluded locations before opening an explicitly named file."""
    p = Path(p)
    excluded = {"ch5", "_coordinator_sealed_key"}
    for x in (p, p.absolute(), p.resolve()):
        require(not excluded.intersection(k.casefold() for k in x.parts),
                "禁止使用隔离目录。分层仅接受协调员另行提供的两列映射。")
    return p.resolve()


def data(p):
    return safe(p).read_bytes()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()


def parse(raw):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, f"重复 JSON 键 {key}")
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=unique)


def csv_bytes(rows, header=HEADER):
    s = io.StringIO(newline="")
    writer = csv.writer(s, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows([r[k] for k in header] for r in rows)
    return s.getvalue().encode("utf-8-sig")


def read_csv(raw, who):
    lines = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True))
    require(len(lines) == 301 and lines[0] == HEADER, f"{who} 要求 300 行、28 列及原始列序")
    require(all(len(r) == 28 for r in lines), f"{who} 有行宽度错误")
    rows = [dict(zip(HEADER, r)) for r in lines[1:]]
    require([r["sample_id"] for r in rows] == IDS, f"{who} 样本号重复、缺失或顺序变化")
    require(raw == csv_bytes(rows), f"{who} 须 UTF-8 BOM、QUOTE_ALL、CRLF，保留单元格内换行")
    return rows


def check_row(r, strict_repo=False):
    sid = r["sample_id"]

    def ok(cond, tip):
        require(cond, f"{sid} {tip}")
    ok(all(isinstance(r.get(k), str) for k in EDIT + REPO), "仲裁字段需为字符串")
    labels = [r[k] for k in JUDGES]
    ref, span, typ, ent, repo = labels
    ok(ref in ("Y", "N", "U") and span in ("Y", "N", "U", "NA")
       and all(x in CODES for x in labels), "五维枚举非法或为空")
    ct, key, why, note = (r[k].strip() for k in EDIT[5:])
    rid, name = (r[k].strip() for k in REPO)
    ok(all(r[k].strip() == r[k] for k in REPO + EDIT[5:7]), "更正值前后有多余空白")
    ok(bool(why) == ("U" in labels), "U 与 uncertainty_reason 须对应")
    if ref == "N":
        ok(labels[1:] == ["NA"]*4 and note, "误报须后四项全 NA 且注明原因")
        ok(not (ct or key or rid or name), "误报短路后不可残留更正")
        return
    ok(ref != "Y" or span != "NA", "真引用须判断边界")
    st, sk = r["tar_entity_type"], r["tar_entity_id"]
    absent = [st == "Object" or not st, not sk or sk.endswith("_None"),
              not (r["target_repo_id"] or r["target_repo_name"])]
    for field, val, missing in zip(JUDGES[2:], labels[2:], absent):
        ok(val != "P" or missing, f"{field} 已有具体断言，不能判 P")
        ok(val not in ("Y", "N") or not missing, f"{field} 空值或占位符不能判 Y/N")
        if ref == "Y":
            ok(val != "NA" or missing, f"{field} 已做具体断言，需独立评价")
    ok(not ct or ct in TYPES, "未知的 corrected_type")
    ok(typ not in ("P", "N") or (ct and ct != st), "更正类型缺失或仍为原类型")
    ok(typ != "P" or ct != "Object", "类型占位须能恢复具体实体")
    ok(typ != "Y" or not ct or ct == st, "类型判 Y 却更正为其他类型")
    ok(typ != "U" or not ct, "类型未证不填猜测类型")
    ok(ent != "P" or (key and not key.endswith("_None")), "主键 P 需更正为具体键")
    ok(ent != "N" or (key and key != sk) or (ct == "Object" and not key and note),
       "主键 N 需更正，若实际为 Object 且无键请明确说明")
    ok(ent != "U" or not key, "实体未证不填猜测键")
    ok(ent != "Y" or not key or key == sk, "主键判 Y 却更正为其他键")
    ok(not (typ == "Y" and st in ("Actor", "Gist") and repo in ("Y", "P")),
       "Actor 和 Gist 没有单一归属仓")
    ok(repo in ("N", "P") or not (rid or name), "无归仓更正却附带更正仓")
    if repo in ("P", "N"):
        ok(bool(note), "仓库更正须有 notes")
        ok((not rid and not name) or (rid.isascii() and rid.isdecimal() and int(rid)>0
           and len(name.split("/")) == 2 and all(name.split("/"))), "请填写正确仓号和 owner/repo，或同时清空")
        if strict_repo:
            ok(repo != "P" or (rid and name), "归仓 P 需给出正确仓名和数字仓号")
            key_repo = re.match(r"^(?:R|I|PR|C|B|T|RE|G|IC|PRR|PRRC|CC)_(\d+)(?:$|[@:#-])", key)
            if key_repo and ent in ("P", "N"):
                ok(rid == key_repo[1], "归仓更正需与更正键内的仓号一致")
            ok(repo != "N" or not rid or (rid, name) != (r["target_repo_id"], r["target_repo_name"]),
               "错误归仓仍填原仓名及原仓号")


def validate(raw, master, who, repos=None):
    rows = read_csv(raw, who)
    errors = []
    for r, origin in zip(rows, master):
        sid = r["sample_id"]
        changed = [k for k in READONLY if r[k] != origin[k]]
        require(not changed, f"{who} {sid} 只读列被改动 {changed}")
        r.update(dict.fromkeys(REPO, ""))
        if repos:
            r.update(repos.get(sid, {}))
        try:
            check_row(r)
        except ValueError as exc:
            errors.append(str(exc))
    require(not errors, f"{who} 检查未通过，共 {len(errors)} 条\n" + "\n".join(errors))
    return rows


def repos_from(tri, rows):
    """Copy only the structured correction. Do not compare rhetoric or risk ratings."""
    if tri is None:
        return {}
    require(set(tri) == set(IDS), "附带分诊表未覆盖全部样本")
    result = {}
    for r in rows:
        sid = r["sample_id"]
        t = tri[sid]
        require(t.get("needs_review") is not True and t.get("status") != "REVIEW",
                f"{sid} 附带分诊表尚未终核")
        if t.get("human_decision"):
            require(t["human_decision"].get("labels") == " / ".join(r[k] for k in JUDGES),
                    f"{sid} 分诊与终稿不一致")
        q = t.get("corrected_repo")
        if q is not None:
            require(isinstance(q,dict) and {"target_repo_id", "target_repo_name"} <= q.keys(),
                    f"{sid} 分诊更正仓字段不完整")
            result[sid] = {k: str(q[k.replace("corrected_", "target_")] or "") for k in REPO}
    return result


def frozen():
    lock = parse(data(LOCK))["sha256"]
    def checked(p):
        raw = data(p)
        require(lock[p.name] == digest(raw), f"冻结文件已变动 {p.name}")
        return raw
    master = data(MASTER)
    require(lock["annotator_A_lou_blind_300.csv"] == digest(master), "空白主表与冻结校验值不符")
    base = read_csv(master, "MASTER")
    require(all(not any(r[k] for k in EDIT) for r in base), "主表存在预填值")
    version = digest(checked(MANUAL))
    return base, lock, version


def left_right(a, b, salt):
    return (a, b) if hashlib.sha256((salt+a["sample_id"]).encode()).digest()[0] % 2 else (b, a)


def differences(a, b, ra, rb):
    fields = [k for k in JUDGES if a[k] != b[k]]
    reasons = []
    if fields:
        reasons.append("五维判定不一致")
    def effective(r, k):
        value = r.get(k,"")
        if k == "corrected_type" and r["judge_type"] == "Y":
            return value or r["tar_entity_type"]
        if k == "corrected_target" and r["judge_entity"] == "Y":
            return value or r["tar_entity_id"]
        return value
    extra = [k for k in EDIT[5:7]+REPO if effective(a,k)!=effective(b,k)]
    if extra:
        reasons.append("更正值不一致")
    if any(r["judge_target_repo"] in ("N","P") and (r["sample_id"] not in repos or
           (r["judge_target_repo"] == "P" and not r.get("corrected_repo_id")))
           for r,repos in ((a,ra),(b,rb))):
        reasons.append("更正仓缺少结构化记录，核对备注")
    if any(r[k] == "U" for k in JUDGES for r in (a,b)):
        reasons.append("存在 U，复核证据或确认保留")
    return fields, extra, reasons


def write_stage(directory, files):
    directory = safe(directory)
    require(not directory.exists(), f"已有目录，不覆盖既有结果 {directory}。请检查或另指定 --run。")
    directory.parent.mkdir(parents=True, exist_ok=True)
    tmp = directory.with_name("."+directory.name+"-"+secrets.token_hex(6))
    tmp.mkdir()
    try:
        for name, payload in files.items():
            require(Path(name).name == name, "非法输出文件名")
            (tmp/name).write_bytes(payload if isinstance(payload,bytes) else payload.encode("utf-8"))
        tmp.rename(directory)
    except Exception:
        for name in files:
            if (tmp/name).is_file():
                (tmp/name).unlink()
        tmp.rmdir()
        raise


def paired_inputs(aa, bb, base, ra, rb, salt):
    a = validate(aa, base, "A", ra)
    b = validate(bb, base, "B", rb)
    pending, compare = [], []
    for x,y in zip(a,b):
        k = x["sample_id"]
        fields, extra, reasons = differences(x, y, ra, rb)
        compare.append({"sample_id":k, "judge_differences":fields, "correction_differences":extra,
                        "flags":reasons, "a":[x[f] for f in JUDGES],"b":[y[f] for f in JUDGES]})
        if reasons:
            l,r = left_right(x,y,salt)
            pending.append(dict(sample_id=k, flags=reasons, diff_fields=fields+extra, left=l, right=r))
    return a,b,pending,compare


def prepare(args):
    base, lock, manual = frozen()
    aa = data(args.ann_a)
    require(digest(aa) == lock[A.name], "A 表与冻结版不一致")
    at = data(ATR)
    require(digest(at) == lock[ATR.name], "A 分诊文件与冻结版不一致")
    a = validate(aa,base,"A")
    ra = repos_from(parse(at), a)
    a = validate(aa,base,"A",ra)
    print("A 冻结表和盲表 QA 通过。300 行、5,700 个原始字段、1,500 个判定。")
    if args.stage == "check":
        return
    bpath = args.ann_b or B
    require(safe(bpath) != safe(args.ann_a), "A 与 B 不能指向同一文件")
    bb = data(bpath)
    if aa == bb:
        print("注意：两份 CSV 连备注也逐字节相同。请核实文件来源与独立性。",file=sys.stderr)
    b = validate(bb,base,"B")
    bt = data(args.b_triage) if args.b_triage else None
    rb = repos_from(parse(bt) if bt else None, b)
    meta = dict(schema=SCHEMA, blank=digest(csv_bytes(base)), manual=manual, a=digest(aa),
                b=digest(bb), a_triage=digest(at), b_triage=digest(bt) if bt else None,
                a_repo=ra, b_repo=rb, salt=secrets.token_hex(16))
    run_id = digest(encode(meta))
    a,b,items,compare = paired_inputs(aa,bb,base,ra,rb,meta["salt"])
    agree = agreement(a,b)
    outputs = {"input_a.csv":aa, "input_b.csv":bb, "pair.json":encode({"run_id":run_id,**meta}),
               "comparison.json":encode(compare), "queue.json":encode({"run_id":run_id,"items":items}),
               "arbitration.html":render(items,run_id),
               **agreement_files(agree,compare,run_id)}
    write_stage(args.run, outputs)
    print(f"独立判定完全相同 {agree['exact']}/300。须仲裁或复核 {len(items)} 条。")
    print("仲裁台",safe(args.run)/"arbitration.html")
    print("尚未计算最终精确率。请保存独立确认的仲裁记录，勿向标注员回传协调文件。")


def reload_pair(run):
    base,lock,rule = frozen()
    meta = parse(data(run/"pair.json"))
    run_id = meta.pop("run_id")
    require(meta["schema"]==SCHEMA and run_id==digest(encode(meta)), "配对清单已改动或版本不兼容")
    aa,bb = data(run/"input_a.csv"), data(run/"input_b.csv")
    require(meta["blank"]==digest(csv_bytes(base)) and meta["manual"]==rule, "输入或冻结规范不符")
    require(digest(aa)==meta["a"]==lock[A.name] and digest(bb)==meta["b"], "冻结的配对表已变更")
    a,b,items,compare = paired_inputs(aa,bb,base,meta["a_repo"],meta["b_repo"],meta["salt"])
    require(parse(data(run/"comparison.json"))==compare and
            parse(data(run/"queue.json"))==dict(run_id=run_id,items=items), "分歧队列与原表不一致")
    require(parse(data(run/"agreement.json"))==agreement(a,b), "原始一致性报告与输入不符")
    return run_id,base,a,b,items,compare


def adjudicate(pair, document):
    run_id,base,a,b,items,compare = pair
    require(document["run_id"]==run_id, "仲裁文件所属批次不符")
    dec = document["decisions"]
    needed = {x["sample_id"] for x in items}
    require(isinstance(dec,dict) and set(dec)==needed, "仲裁记录缺失或包含队列外条目")
    result,log = [],{}
    for x,y,c,o in zip(a,b,compare,base):
        k = x["sample_id"]
        if k in needed:
            d = dec[k]
            require(d.get("confirmed") is True, k+" 尚未经仲裁人确认")
            for f in EDIT+REPO+["arbiter","rationale","evidence"]:
                require(isinstance(d.get(f),str), f"{k} 仲裁缺字段 {f}")
            require(all(d[f].strip() for f in ("arbiter","rationale","evidence")),
                    k+" 缺仲裁人、理由或证据")
            row = {**o, **{f:d[f] for f in EDIT+REPO}}
            origin = "adjudicated"
        else:
            # Equal substantive answers, but optional redundant values and prose can differ.
            row = dict(x)
            for f in EDIT[5:7]:
                row[f] = x[f] or y[f]
            for f in EDIT[7:]:
                row[f] = "\n".join(sorted({v for v in (x[f],y[f]) if v}))
            origin = "matched"
        check_row(row, strict_repo=True)
        result.append(row)
        log[k] = {"origin":origin, "flags":c["flags"], "left_as_u":[f for f in JUDGES if row[f]=="U"],
                  "changed_vs_a":[f for f in JUDGES if row[f]!=x[f]],
                  "changed_vs_b":[f for f in JUDGES if row[f]!=y[f]],
                  **{f:row[f] for f in REPO}}
    return result,log


def finalize(args):
    run = args.run
    pair = reload_pair(run)
    run_id,_,a,b,items,_ = pair
    if items or args.decisions:
        document = parse(data(args.decisions or run/"arbitration_decisions.json"))
    else:
        document = {"run_id":run_id,"decisions":{}}
    results,log = adjudicate(pair,document)
    raw = csv_bytes(results)
    stats = consensus(results)
    outputs = {"consensus.csv":raw, "decisions.json":encode(document),
               "adjudication_log.json":encode(log), "descriptive_300.json":encode(stats)}
    meta = {"run_id":run_id, "n_reviewed":len(items), "sha256":{k:digest(v)for k,v in outputs.items()}}
    outputs["lock.json"] = encode(meta)
    write_stage(run/"resolved",outputs)
    print("仲裁后共识表",safe(run)/"resolved/consensus.csv")
    print("已确认",len(items),"条。保留 U 的记录",sum(bool(x["left_as_u"]) for x in log.values()))
    print("仅保存 300 条未加权描述。尚未生成分层 Table 7。")


def tiers(raw):
    lines = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True))
    require(len(lines)==301 and lines[0]==["sample_id","sample_tier"] and
            all(len(r)==2 for r in lines), "请仅提供 sample_id,sample_tier 两列和 300 条数据")
    mapping = dict(lines[1:])
    require(set(mapping)==set(IDS), "分层映射存在缺失、重复或无关样本号")
    for name,n in TIERS.items():
        require(sum(v==name for v in mapping.values())==n, f"{name} 行数须为 {n}")
    return mapping


def publish(args):
    run = args.run
    pair = reload_pair(run)
    run_id,_,a,b,items,compare = pair
    folder = run/"resolved"
    meta = parse(data(folder/"lock.json"))
    require(meta["run_id"]==run_id and meta["n_reviewed"]==len(items), "仲裁批次不一致")
    for name in ("consensus.csv","decisions.json","adjudication_log.json","descriptive_300.json"):
        require(digest(data(folder/name))==meta["sha256"][name], f"仲裁归档文件已变更 {name}")
    results,log = adjudicate(pair,parse(data(folder/"decisions.json")))
    require(csv_bytes(results)==data(folder/"consensus.csv") and log==parse(data(folder/"adjudication_log.json")),
            "无法由仲裁证据复现共识表")
    # Only here, after the complete, reproducible adjudication, is a two-column map read.
    raw = data(args.tier_map)
    mapping = tiers(raw)
    stats = {}
    for tier in [*TIERS,"ALL_300"]:
        idx = [i for i,sid in enumerate(IDS) if tier=="ALL_300" or mapping[sid]==tier]
        stats[tier] = dict(agreement=agreement([a[i]for i in idx],[b[i]for i in idx]),
                           consensus=consensus([results[i]for i in idx]),
                           queue_n=sum(bool(compare[i]["flags"])for i in idx),
                           u_rows=sum(bool(log[IDS[i]]["left_as_u"])for i in idx),
                           events=len({results[i]["event_id"] for i in idx}))
        if tier!="SRS_200":
            # The enriched and pooled subsets are descriptive, not binomial population samples.
            for cell in stats[tier]["consensus"]["dimensions"].values():
                cell["precision_ci"]=cell["abstention_ci"]=None
    payload = {"run_id":run_id,"tier_map_sha256":digest(raw),
               "consensus_sha256":meta["sha256"]["consensus.csv"],"groups":stats}
    output = final_files(payload)
    write_stage(run/"table7",output)
    print("Table 7 已生成",safe(run)/"table7")
    print("SRS_200 为主表，稀有层及合并样本均单列描述。")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage",nargs="?",choices=["check","prepare","finalize","publish"])
    ap.add_argument("--ann-a",type=Path,default=A)
    ap.add_argument("--ann-b",type=Path,help="B frozen 28-column CSV, prepare only")
    ap.add_argument("--b-triage",type=Path,help="Optional B final triage with corrected_repo")
    ap.add_argument("--decisions",type=Path,help="Confirmed arbitration JSON for finalize")
    ap.add_argument("--tier-map",type=Path,help="Coordinator-provided two-column mapping, publish only")
    ap.add_argument("--run",type=Path,default=DEFAULT_RUN,help="New output directory or an existing pair directory")
    ap.add_argument("--dry-check",action="store_true",help="Legacy alias for check. No tier access.")
    args = ap.parse_args(argv)
    if not args.stage:
        args.stage = "prepare" if args.ann_b else "check"
    if args.dry_check and args.stage!="check":
        ap.error("--dry-check only supports check")
    if args.stage!="prepare" and (args.ann_b or args.b_triage):
        ap.error("Specify B only for prepare")
    if args.stage!="finalize" and args.decisions:
        ap.error("--decisions is only for finalize")
    if bool(args.tier_map)!=(args.stage=="publish"):
        ap.error("Only publish requires --tier-map")
    if args.stage in ("finalize","publish") and args.ann_a!=A:
        ap.error("Use the frozen inputs of --run")
    args.run = safe(args.run)
    if args.stage in ("check","prepare"):
        prepare(args)
    elif args.stage=="finalize":
        finalize(args)
    else:
        publish(args)


if __name__=="__main__":
    try:
        main()
    except (OSError, ValueError, csv.Error, KeyError, TypeError, AttributeError) as exc:
        print("未生成新结果。",exc,file=sys.stderr)
        sys.exit(2)
