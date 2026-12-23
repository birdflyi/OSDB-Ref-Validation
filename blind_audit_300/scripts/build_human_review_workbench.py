"""Build a standalone interactive HTML Human Verification Workbench (v2.1 Fine-Grained Y/NA/P/N/U + 4-Tier Risk & Cluster Filter + Anti-Hallucination API Evidence Panel)
for the 300-row CH4 (OSDB-Ref -> PeerJ Computer Science) blind audit.

Usage:
  python build_human_review_workbench.py --csv ../annotator_A_prelabeled_300.csv --triage ../annotator_A_triage.json --out ../annotator_A_review_workbench.html --export-name annotator_A_lou_VERIFIED_FINAL.csv
"""
import argparse
import csv
import json
from pathlib import Path

COLUMNS_28 = [
    "sample_id", "source_repo", "source_repo_id", "event_id", "event_time",
    "event_type", "event_trigger", "src_entity_id", "context_field",
    "source_context", "display_start_in_context", "literal_candidate_count",
    "candidate_locations", "additional_contexts", "tar_entity_match_text",
    "tar_entity_type", "tar_entity_id", "target_repo_id", "target_repo_name",
    "judge_reference", "judge_span", "judge_type", "judge_entity",
    "judge_target_repo", "corrected_type", "corrected_target",
    "uncertainty_reason", "notes",
]

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>CH4 OSDB-Ref 300条盲标人工终验台 (v2.1 细粒度 · API防幻觉 · 模式簇版)</title>
<style>
  :root {
    --bg: #f4f6f9; --card: #ffffff; --border: #d8dee9; --blue: #1f6fb2;
    --red: #c0392b; --orange: #d35400; --yellow: #d68910; --green: #1e8449;
    --purple: #6c3483; --slate: #5d6d7e; --text: #1c2833;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: var(--bg); color: var(--text); }
  .topbar {
    position: sticky; top: 0; z-index: 100; background: #1a2530; color: #fff;
    padding: 10px 16px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    box-shadow: 0 2px 8px rgba(0,0,0,0.18);
  }
  .topbar h1 { font-size: 14px; margin: 0; font-weight: 600; }
  .filters { display: flex; gap: 5px; flex-wrap: wrap; align-items: center; }
  .fbtn {
    border: 1px solid rgba(255,255,255,0.28); background: rgba(255,255,255,0.08); color: #fff;
    padding: 5px 8px; border-radius: 5px; cursor: pointer; font-size: 11.8px;
  }
  .fbtn.active { background: #3498db; border-color: #5dade2; font-weight: 600; }
  .actions { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .ebtn {
    background: #27ae60; color: #fff; border: none; padding: 7px 11px; border-radius: 5px;
    cursor: pointer; font-weight: 600; font-size: 12px;
  }
  .ebtn:hover { background: #219150; }
  .sbtn {
    background: #34495e; color: #fff; border: 1px solid #5d6d7e; padding: 6px 8px; border-radius: 5px;
    cursor: pointer; font-size: 11.8px;
  }
  .sbtn:hover { background: #415b76; }
  .legend-bar {
    max-width: 1280px; margin: 10px auto 0; padding: 8px 14px; background: #fff;
    border: 1px solid #d6eaf8; border-left: 4px solid #2980b9; border-radius: 6px;
    font-size: 12px; line-height: 1.6; color: #2c3e50;
  }
  .lg-pill { display: inline-block; padding: 1px 6px; border-radius: 3px; color: #fff; font-weight: 600; font-size: 11.2px; margin-right: 3px; }
  .container { max-width: 1280px; margin: 12px auto; padding: 0 14px 60px; }
  .card {
    background: var(--card); border: 1px solid var(--border); border-left: 5px solid #95a5a6;
    border-radius: 7px; padding: 14px 16px; margin-bottom: 14px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  }
  .card.tier-L1_HIGH { border-left-color: var(--red); }
  .card.tier-L2_PATTERN { border-left-color: var(--orange); }
  .card.tier-L3_LOW_API { border-left-color: var(--blue); }
  .card.tier-L4_ZERO { border-left-color: var(--green); }
  .card.human-done { background: #f8fdf9; }
  .chead { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
  .badge { padding: 2px 8px; border-radius: 4px; font-size: 11.3px; font-weight: 600; }
  .b-L1_HIGH { background: #fdecea; color: var(--red); border: 1px solid #f5b7b1; }
  .b-L2_PATTERN { background: #fbeee6; color: var(--orange); border: 1px solid #edbb99; }
  .b-L3_LOW_API { background: #ebf5fb; color: var(--blue); border: 1px solid #aed6f1; }
  .b-L4_ZERO { background: #eafaf1; color: var(--green); border: 1px solid #a9dfbf; }
  .b-CLUSTER { background: #f4ecf7; color: #5b2c6f; border: 1px solid #d7bde2; margin-left: 6px; }
  .b-NONE { background: #ebedef; color: #566573; }
  .verify-links { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; align-items: center; }
  .vlink {
    display: inline-block; background: #ebf5fb; color: #1b4f72; border: 1px solid #aed6f1;
    padding: 3px 9px; border-radius: 4px; font-size: 11.8px; font-weight: 600; text-decoration: none;
  }
  .vlink:hover { background: #d6eaf8; border-color: #5dade2; }
  .api-evidence-box {
    background: #eef7ff; border-left: 3px solid #2980b9; padding: 6px 10px; font-size: 12.2px;
    margin-bottom: 8px; color: #154360; font-family: Consolas, "Microsoft YaHei", monospace; word-break: break-all;
  }
  .meta-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(225px, 1fr)); gap: 6px 12px;
    background: #f8f9fb; border: 1px solid #e5e8ec; border-radius: 5px; padding: 8px 10px; font-size: 12.5px; margin-bottom: 8px;
  }
  .meta-grid code { background: #eef2f7; padding: 1px 5px; border-radius: 3px; font-family: Consolas, monospace; color: #1b4f72; word-break: break-all; }
  .match-banner {
    background: #fff8e6; border: 1px solid #f0d78c; border-radius: 5px; padding: 7px 10px;
    font-size: 13px; margin-bottom: 8px; word-break: break-all;
  }
  .match-banner strong { color: #7d5a00; }
  .triage-reason {
    background: #fdf2e9; border-left: 3px solid #e67e22; padding: 6px 10px; font-size: 12.4px;
    margin-bottom: 8px; color: #6e2c00;
  }
  .ctx-box {
    background: #1e242b; color: #e6edf3; font-family: Consolas, "Courier New", monospace;
    font-size: 12.5px; line-height: 1.5; padding: 10px 12px; border-radius: 5px;
    white-space: pre-wrap; word-break: break-word; max-height: 240px; overflow-y: auto; margin-bottom: 10px;
  }
  .hl-span { background: #ffeb3b; color: #000; font-weight: bold; padding: 1px 2px; border-radius: 2px; outline: 2px solid #ff9800; }
  .extra-ctx {
    background: #f2f4f7; border: 1px dashed #bdc3c7; padding: 7px 10px; font-family: Consolas, monospace;
    font-size: 11.8px; white-space: pre-wrap; word-break: break-word; max-height: 130px; overflow-y: auto; margin-bottom: 10px;
  }
  .jgrid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 8px; }
  @media (max-width: 1020px) { .jgrid { grid-template-columns: 1fr 1fr; } }
  .jcol { background: #f8f9fa; border: 1px solid #dfe4ea; border-radius: 5px; padding: 6px 7px; }
  .jcol label.jtitle { display: block; font-size: 11.8px; font-weight: 600; margin-bottom: 5px; color: #2c3e50; }
  .opts { display: flex; flex-wrap: wrap; gap: 4px; }
  .opt-btn {
    flex: 1 1 auto; text-align: center; padding: 4px 5px; font-size: 11.4px; font-weight: 600;
    border: 1px solid #cbd5e1; border-radius: 4px; background: #fff; cursor: pointer; white-space: nowrap;
  }
  .opt-btn:hover { border-color: #94a3b8; }
  .opt-btn.sel-Y { background: var(--green); color: #fff; border-color: #196f3d; }
  .opt-btn.sel-NA { background: var(--slate); color: #fff; border-color: #4a5568; }
  .opt-btn.sel-P { background: var(--purple); color: #fff; border-color: #512e5f; }
  .opt-btn.sel-N { background: var(--red); color: #fff; border-color: #922b21; }
  .opt-btn.sel-U { background: var(--yellow); color: #fff; border-color: #b9770e; }
  .inputs-row { display: grid; grid-template-columns: 1fr 1.3fr 1.5fr 2fr; gap: 8px; }
  @media (max-width: 860px) { .inputs-row { grid-template-columns: 1fr; } }
  .inputs-row input {
    width: 100%; padding: 5px 7px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px;
  }
  .chk-human { cursor: pointer; font-size: 12.5px; font-weight: 600; color: #1e8449; user-select: none; }
</style>
</head>
<body>
<div class="topbar">
  <div>
    <h1>CH4 (OSDB-Ref) 300条盲标终验台 v2.1 <span id="statText" style="font-weight:400;font-size:12px;color:#aed6f1;"></span></h1>
  </div>
  <div class="filters">
    <button class="fbtn active" onclick="setFilter('ALL', this)">全部 (300)</button>
    <button class="fbtn" onclick="setFilter('L1_HIGH', this)" id="btnL1">🔴 L1高危个例</button>
    <button class="fbtn" onclick="setFilter('L2_PATTERN', this)" id="btnL2">🟠 L2模式簇</button>
    <button class="fbtn" onclick="setFilter('L3_LOW_API', this)" id="btnL3">🔵 L3 API已证</button>
    <button class="fbtn" onclick="setFilter('L4_ZERO', this)" id="btnL4">🟢 L4零风险</button>
    <button class="fbtn" onclick="setFilter('HAS_P_OR_N', this)" id="btnPN">🟣🔴 含P/N/U</button>
    <button class="fbtn" onclick="setFilter('UNCHECKED', this)" id="btnUnchecked">⬜ 待打钩</button>
    <select id="clusterSelect" onchange="renderList()" style="padding:4px 6px;border-radius:4px;border:none;font-size:11.8px;max-width:190px;">
      <option value="">按模式簇 (Cluster) 筛选...</option>
    </select>
    <input type="text" id="searchBox" placeholder="搜 C4-xxx / 仓库 / 类型..." oninput="renderList()" style="padding:4px 7px;border-radius:4px;border:none;font-size:11.8px;width:145px;">
  </div>
  <div class="actions">
    <button class="sbtn" onclick="markVisibleChecked()" title="将当前筛选结果全部勾选为人工已核验">本页全标已核 ✓</button>
    <button class="sbtn" onclick="resetToEmbedded()" title="清除浏览器旧本地缓存，加载最新一轮大模型重刷后的预标值">↺ 同步最新预标</button>
    <button class="ebtn" onclick="exportCSV()">⬇ 导出最终 28列 CSV</button>
  </div>
</div>

<div class="legend-bar">
  <strong>细粒度五值标尺　·　历史身份存疑时，按说明书第 1.1 节独立核验并保存证据。</strong><br>
  <span class="lg-pill" style="background:#1e8449;">Y · 标对了</span> 符合客观事实与官方 Schema（<code>RE_仓-ID</code>、<code>G_仓:wiki</code>、<code>CC_...#r号</code>、<code>T_仓-标签</code> 均为官方格式）　
  <span class="lg-pill" style="background:#5d6d7e;">NA · 本不适用</span> 外链/源码文件路径(<code>/blob/...</code>)本非14类实体，或 <code>@账号</code>/<code>Gist</code> 无归属仓（切勿误点 N！）　
  <span class="lg-pill" style="background:#6c3483;">P · 保守占位</span> 实为14类具体实体/具体仓，系统安全留为 <code>Object</code> 或 <code>PRR_None</code>/<code>PRRC_None</code> 占位　
  <span class="lg-pill" style="background:#c0392b;">N · 标错了!</span> 误抽签名邮箱/纯数字、吞标点/丢必要参数、或张冠李戴给错具体类型/主键/仓　
  <span class="lg-pill" style="background:#d68910;">U · 证据不足</span> 按说明书 1.1 核查历史事件后仍无法确认。404 不能证明已删除
</div>

<div class="container" id="listContainer"></div>

<script>
const COLUMNS_28 = __COLUMNS_JSON__;
const STORAGE_KEY = __STORAGE_KEY__;
const DATA_FINGERPRINT = __FINGERPRINT_JSON__;
const INITIAL_ROWS = __ROWS_JSON__;
let ROWS = JSON.parse(JSON.stringify(INITIAL_ROWS));
let TRIAGE = __TRIAGE_JSON__;
let currentFilter = 'ALL';

const COL_SPECS = [
  {
    field: "judge_reference",
    title: "1. 是否真实引用 (reference)",
    opts: [
      ["Y", "Y·真引用", "确为真实链接、#编号、@账号、提交SHA或路径引用（模板/机器人真链接亦选Y）"],
      ["N", "N·误抽!", "假阳性误抽（如尖括号签名邮箱、纯十进制计数器1000000误撞短SHA）→ 自动短路后4列为NA"],
      ["U", "U·难辨", "文本残缺完全无法分辨是否为引用"]
    ]
  },
  {
    field: "judge_span",
    title: "2. 截取边界干净 (span)",
    opts: [
      ["Y", "Y·干净", "起止边界准确（仅省略utm追踪参数或?plain=1显示参数仍算Y）"],
      ["N", "N·边界错", "多吞句末标点/HTML残片，或截断了SonarCloud/TeamCity/Prow等决定具体报告身份的必要参数"],
      ["U", "U·难判", "边界语义存在歧义"],
      ["NA", "NA·跳过", "前项为非引用(N)时自动跳过"]
    ]
  },
  {
    field: "judge_type",
    title: "3. 目标实体类型 (type)",
    opts: [
      ["Y", "Y·类型对", "给出了14类具体GitHub类型之一且符合事实"],
      ["NA", "NA·非14类实体", "第三方外链、仓内源码文件路径(/blob/...)或功能页本非14类实体，系统标Object合理！"],
      ["P", "P·保守留Object", "原文实为14类具体GitHub实体，因粘连残片或未过校验被系统保守降级为Object（请填corrected_type）"],
      ["N", "N·类型错!", "张冠李戴给错了具体类型（如团队页误标Actor、明确发行说明/releases/tag/误标Tag）"],
      ["U", "U·未证", "公开证据不足，无法确定引用时的类型"]
    ]
  },
  {
    field: "judge_entity",
    title: "4. 实体主键 (entity_id)",
    opts: [
      ["Y", "Y·主键对", "具体非空主键正确（含RE_仓-ID、A_数字ID、仓库级Wiki键G_仓:wiki、CC_...#r评论号）"],
      ["NA", "NA·本无实体键", "外链/文件路径/非引用等本无14类平台实体主键"],
      ["P", "P·保守占位", "系统显式输出PRR_None/PRRC_None占位符，或随Object保守留空主键（请填corrected_target）"],
      ["N", "N·主键错!", "给出了错误实体ID/错误前缀，或主键内混入句末句号/HTML脏字符"],
      ["U", "U·未证", "公开证据不足，无法确定引用时的实体主键"]
    ]
  },
  {
    field: "judge_target_repo",
    title: "5. 目标仓归属 (target_repo)",
    opts: [
      ["Y", "Y·归仓对", "目标仓库全名与数字ID归属正确（含14类仓属工件及仓内文件路径，同ID改名亦算Y）"],
      ["NA", "NA·本无归属仓", "@Actor账号、Gist、第三方外链、GitHub公共市场/组织页本不归属单一仓库"],
      ["P", "P·保守未归仓", "实属某具体仓库，系统因降级Object将target_repo保守留空"],
      ["N", "N·归仓错!", "把非仓库路径(如marketplace/actions)误填为仓名，或张冠李戴归错仓库"],
      ["U", "U·未证", "现有快照、接口与历史事件不足以确定目标仓库"]
    ]
  }
];

// Auto-sync when underlying CSV was regenerated by a new LLM iteration unless user chooses local edits
try {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) {
    const parsed = JSON.parse(saved);
    if (parsed && parsed.fingerprint === DATA_FINGERPRINT && parsed.rows && parsed.rows.length === ROWS.length) {
      for (let i = 0; i < ROWS.length; i++) {
        if (parsed.rows[i].sample_id === ROWS[i].sample_id) {
          for (const k of ["judge_reference","judge_span","judge_type","judge_entity","judge_target_repo","corrected_type","corrected_target","uncertainty_reason","notes","_human_checked"]) {
            if (parsed.rows[i][k] !== undefined) ROWS[i][k] = parsed.rows[i][k];
          }
        }
      }
    }
  }
} catch (e) {}

function saveLocal() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify({fingerprint: DATA_FINGERPRINT, rows: ROWS})); } catch (e) {}
  updateStats();
}

function resetToEmbedded() {
  if (!confirm("确定清除浏览器中的临时网页点击改动，同步为当前 HTML 内置的最新预标数据吗？")) return;
  localStorage.removeItem(STORAGE_KEY);
  ROWS = JSON.parse(JSON.stringify(INITIAL_ROWS));
  saveLocal();
  renderList();
}

function escHtml(s) {
  return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function getRisk(sid) {
  const t = TRIAGE[sid];
  if (!t) return "NONE";
  const raw = String(t.risk || t.tier || "").toUpperCase();
  if (raw.indexOf("L1") >= 0 || raw === "RED") return "L1_HIGH";
  if (raw.indexOf("L2") >= 0 || raw === "YELLOW") return "L2_PATTERN";
  if (raw.indexOf("L3") >= 0) return "L3_LOW_API";
  if (raw.indexOf("L4") >= 0 || raw === "GREEN") return "L4_ZERO";
  return "NONE";
}

function getCluster(sid) {
  const t = TRIAGE[sid];
  return (t && t.cluster) ? String(t.cluster).trim() : "";
}

function populateClusters() {
  const counts = {};
  for (const r of ROWS) {
    const c = getCluster(r.sample_id);
    if (c) counts[c] = (counts[c] || 0) + 1;
  }
  const sel = document.getElementById("clusterSelect");
  const keys = Object.keys(counts).sort();
  for (const k of keys) {
    const opt = document.createElement("option");
    opt.value = k;
    opt.textContent = `${k} (${counts[k]})`;
    sel.appendChild(opt);
  }
}

function highlightContext(ctx, startStr, matchText) {
  const s = String(ctx || "");
  const m = String(matchText || "");
  const pos = parseInt(startStr, 10);
  if (!isNaN(pos) && pos >= 0 && s.slice(pos, pos + m.length) === m) {
    return escHtml(s.slice(0, pos)) + '<span class="hl-span">' + escHtml(m) + '</span>' + escHtml(s.slice(pos + m.length));
  }
  const idx = s.indexOf(m);
  if (m && idx >= 0) {
    return escHtml(s.slice(0, idx)) + '<span class="hl-span">' + escHtml(m) + '</span>' + escHtml(s.slice(idx + m.length));
  }
  return escHtml(s);
}

function buildVerifyLinks(r) {
  const links = [];
  const mt = String(r.tar_entity_match_text || "").trim();
  const eid = String(r.tar_entity_id || "").trim();
  const repo = String(r.target_repo_name || r.source_repo || "").trim();

  if (/^https?:\/\//i.test(mt)) {
    const cleanUrl = mt.replace(/[">].*$/, "").replace(/[.,;:]+$/, "");
    links.push([cleanUrl, "🔗 打开匹配原链接"]);
  }
  const numMatch = eid.match(/^(?:I|PR)_(\d+)#(\d+)$/);
  if (numMatch && repo) {
    links.push([`https://github.com/${repo}/issues/${numMatch[2]}`, `🔗 GitHub 核验 #${numMatch[2]} (跳Issue/PR)`]);
    links.push([`https://api.github.com/repos/${repo}/issues/${numMatch[2]}`, `🔗 Issues API (#${numMatch[2]})`]);
  } else {
    const bareNum = mt.match(/(?:^|\/issues\/|\/pull\/|#)(\d{1,7})(?:$|[^0-9])/);
    if (bareNum && repo && !/^https?:\/\//i.test(mt)) {
      links.push([`https://github.com/${repo}/issues/${bareNum[1]}`, `🔗 GitHub 核验 #${bareNum[1]}`]);
    }
  }
  const relMatch = eid.match(/^RE_(\d+)-(\d+)$/);
  if (relMatch) {
    links.push([`https://api.github.com/repositories/${relMatch[1]}/releases/${relMatch[2]}`, `🔗 Release API (ID=${relMatch[2]})`]);
  }
  const actMatch = eid.match(/^A_(\d+)$/);
  if (actMatch) {
    links.push([`https://api.github.com/user/${actMatch[1]}`, `🔗 Actor API (ID=${actMatch[1]})`]);
  }
  const loginMatch = mt.match(/^@([A-Za-z0-9-]+)$/);
  if (loginMatch) {
    links.push([`https://github.com/${loginMatch[1]}`, `🔗 GitHub @${loginMatch[1]}`]);
  }
  const cmtMatch = eid.match(/^C_\d+@([0-9a-f]{7,40})$/i) || mt.match(/^([0-9a-f]{7,40})$/i);
  if (cmtMatch && repo) {
    const sha = cmtMatch[1];
    links.push([`https://github.com/${repo}/commit/${sha}`, `🔗 候选仓提交页 (${sha.slice(0,8)})`]);
  }
  if (r.target_repo_id) {
    links.push([`https://api.github.com/repositories/${r.target_repo_id}`, `🔗 Repo API (ID=${r.target_repo_id})`]);
  }
  if (links.length === 0 && r.source_repo) {
    links.push([`https://github.com/${r.source_repo}`, `🔗 源仓 (${r.source_repo})`]);
  }

  return '<div class="verify-links"><span style="font-size:11.6px;color:#566573;font-weight:600;">防幻觉真链接一键复核：</span>' +
    links.map(([u, lbl]) => `<a class="vlink" href="${escHtml(u)}" target="_blank" rel="noopener noreferrer">${escHtml(lbl)}</a>`).join("") +
    '</div>';
}

function isComplete(r) {
  return r.judge_reference && r.judge_span && r.judge_type && r.judge_entity && r.judge_target_repo;
}

function hasPorN(r) {
  return [r.judge_reference, r.judge_span, r.judge_type, r.judge_entity, r.judge_target_repo].some(v => v === "P" || v === "N" || v === "U");
}

function updateStats() {
  let l1 = 0, l2 = 0, l3 = 0, l4 = 0, chk = 0, inc = 0, pn = 0;
  for (const r of ROWS) {
    const rk = getRisk(r.sample_id);
    if (rk === "L1_HIGH") l1++; else if (rk === "L2_PATTERN") l2++; else if (rk === "L3_LOW_API") l3++; else if (rk === "L4_ZERO") l4++;
    if (r._human_checked) chk++;
    if (!isComplete(r)) inc++;
    if (hasPorN(r)) pn++;
  }
  document.getElementById("btnL1").textContent = `🔴 L1高危 (${l1})`;
  document.getElementById("btnL2").textContent = `🟠 L2模式簇 (${l2})`;
  document.getElementById("btnL3").textContent = `🔵 L3 API已证 (${l3})`;
  document.getElementById("btnL4").textContent = `🟢 L4清晰 (${l4})`;
  document.getElementById("btnPN").textContent = `🟣🔴 含P/N/U (${pn})`;
  document.getElementById("btnUnchecked").textContent = `⬜ 待打钩 (${ROWS.length - chk})`;
  document.getElementById("statText").textContent = `| 已填 ${ROWS.length - inc}/300 | 已打钩 ${chk}/300`;
}

function setFilter(f, btn) {
  currentFilter = f;
  document.querySelectorAll(".fbtn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  renderList();
}

function setJudge(idx, field, val) {
  const r = ROWS[idx];
  r[field] = val;
  if (field === "judge_reference" && val === "N") {
    r.judge_span = "NA";
    r.judge_type = "NA";
    r.judge_entity = "NA";
    r.judge_target_repo = "NA";
  }
  saveLocal();
  renderCardInPlace(idx);
}

function setText(idx, field, val) {
  ROWS[idx][field] = val;
  saveLocal();
}

function toggleHumanCheck(idx, checked) {
  ROWS[idx]._human_checked = checked;
  saveLocal();
  const el = document.getElementById("card-" + idx);
  if (el) el.classList.toggle("human-done", checked);
}

function markVisibleChecked() {
  const q = (document.getElementById("searchBox").value || "").toLowerCase();
  const cl = document.getElementById("clusterSelect").value || "";
  ROWS.forEach((r) => {
    if (matchesFilter(r, q, cl)) r._human_checked = true;
  });
  saveLocal();
  renderList();
}

function matchesFilter(r, q, cl) {
  const rk = getRisk(r.sample_id);
  if (["L1_HIGH", "L2_PATTERN", "L3_LOW_API", "L4_ZERO"].includes(currentFilter) && rk !== currentFilter) return false;
  if (currentFilter === "HAS_P_OR_N" && !hasPorN(r)) return false;
  if (currentFilter === "UNCHECKED" && r._human_checked) return false;
  if (cl && getCluster(r.sample_id) !== cl) return false;
  if (q) {
    const tr = TRIAGE[r.sample_id] || {};
    const hay = `${r.sample_id} ${r.source_repo} ${r.tar_entity_type} ${r.tar_entity_match_text} ${r.tar_entity_id} ${r.target_repo_name} ${r.notes} ${tr.cluster||""} ${tr.reason||""} ${tr.api_evidence||""}`.toLowerCase();
    if (hay.indexOf(q) < 0) return false;
  }
  return true;
}

function buildCardInner(idx) {
  const r = ROWS[idx];
  const rk = getRisk(r.sample_id);
  const tr = TRIAGE[r.sample_id] || {};
  const rkLabels = {
    "L1_HIGH": "🔴 L1 高风险个例",
    "L2_PATTERN": "🟠 L2 同模式簇",
    "L3_LOW_API": "🔵 L3 API已实证",
    "L4_ZERO": "🟢 L4 零风险清晰",
    "NONE": "未分级"
  };
  const clusterBadge = tr.cluster ? `<span class="badge b-CLUSTER">簇: ${escHtml(tr.cluster)}</span>` : "";

  let jhtml = '<div class="jgrid">';
  for (const spec of COL_SPECS) {
    const f = spec.field;
    jhtml += `<div class="jcol"><label class="jtitle">${spec.title}</label><div class="opts">`;
    for (const [code, label, tip] of spec.opts) {
      const cls = r[f] === code ? `opt-btn sel-${code}` : "opt-btn";
      jhtml += `<button type="button" class="${cls}" title="${escHtml(tip)}" onclick="setJudge(${idx}, '${f}', '${code}')">${escHtml(label)}</button>`;
    }
    jhtml += `</div></div>`;
  }
  jhtml += '</div>';

  const extraHtml = r.additional_contexts
    ? `<div class="extra-ctx"><strong>同事件其余 ${parseInt(r.literal_candidate_count||1)-1} 处同文上下文 (additional_contexts | ${escHtml(r.candidate_locations)})：</strong>\n${escHtml(r.additional_contexts)}</div>`
    : "";
  const apiHtml = tr.api_evidence
    ? `<div class="api-evidence-box"><strong>公开核验记录（含 API 与历史事件）</strong> ${escHtml(tr.api_evidence)}</div>`
    : "";
  const triageHtml = tr.reason
    ? `<div class="triage-reason"><strong>🤖 预审诊断 / 待拍板焦点：</strong> ${escHtml(tr.reason)}</div>`
    : "";

  return `
    <div class="chead">
      <div>
        <strong style="font-size:15px;">${escHtml(r.sample_id)}</strong>
        <span class="badge b-${rk}" style="margin-left:8px;">${rkLabels[rk] || rk}</span>
        ${clusterBadge}
        <span style="font-size:12.3px;color:#566573;margin-left:10px;">源仓: <b>${escHtml(r.source_repo)}</b> (${escHtml(r.source_repo_id)}) | ${escHtml(r.event_type)} (${escHtml(r.context_field)}) | 同文数: <b>${escHtml(r.literal_candidate_count)}</b></span>
      </div>
      <label class="chk-human">
        <input type="checkbox" ${r._human_checked ? "checked" : ""} onchange="toggleHumanCheck(${idx}, this.checked)"> 人工终验通过 ✓
      </label>
    </div>
    <div class="match-banner">
      <strong>系统截取串 (match_text):</strong> <code style="background:#fff;padding:2px 6px;border:1px solid #d4ac0d;border-radius:3px;font-size:13px;font-weight:bold;">${escHtml(r.tar_entity_match_text)}</code>
    </div>
    <div class="meta-grid">
      <div>系统类型 (tar_entity_type): <code>${escHtml(r.tar_entity_type) || "(空)"}</code></div>
      <div>系统主键 (tar_entity_id): <code>${escHtml(r.tar_entity_id) || "(空)"}</code></div>
      <div>系统目标仓 (target_repo): <code>${escHtml(r.target_repo_name) || "(空)"}</code> [ID: <code>${escHtml(r.target_repo_id) || "(空)"}</code>]</div>
      <div>源实体 (src_entity_id): <code>${escHtml(r.src_entity_id)}</code> (event: <code>${escHtml(r.event_id)}</code>)</div>
    </div>
    ${buildVerifyLinks(r)}
    ${apiHtml}
    ${triageHtml}
    <div class="ctx-box">${highlightContext(r.source_context, r.display_start_in_context, r.tar_entity_match_text)}</div>
    ${extraHtml}
    ${jhtml}
    <div class="inputs-row">
      <input type="text" placeholder="corrected_type (当 type=P 或 N 时填真实类型)" value="${escHtml(r.corrected_type)}" oninput="setText(${idx}, 'corrected_type', this.value)">
      <input type="text" placeholder="corrected_target (当 entity=P 或 N 时填真实目标标识)" value="${escHtml(r.corrected_target)}" oninput="setText(${idx}, 'corrected_target', this.value)">
      <input type="text" placeholder="uncertainty_reason (有 U 时记录实际查询状态、范围和缺失证据)" value="${escHtml(r.uncertainty_reason)}" oninput="setText(${idx}, 'uncertainty_reason', this.value)">
      <input type="text" placeholder="notes (备注说明)" value="${escHtml(r.notes)}" oninput="setText(${idx}, 'notes', this.value)">
    </div>
  `;
}

function renderCardInPlace(idx) {
  const el = document.getElementById("card-" + idx);
  if (el) el.innerHTML = buildCardInner(idx);
}

function renderList() {
  updateStats();
  const q = (document.getElementById("searchBox").value || "").toLowerCase();
  const cl = document.getElementById("clusterSelect").value || "";
  const box = document.getElementById("listContainer");
  let html = "";
  ROWS.forEach((r, idx) => {
    if (!matchesFilter(r, q, cl)) return;
    const rk = getRisk(r.sample_id);
    const doneCls = r._human_checked ? "human-done" : "";
    html += `<div class="card tier-${rk} ${doneCls}" id="card-${idx}">${buildCardInner(idx)}</div>`;
  });
  box.innerHTML = html || '<div style="text-align:center;padding:40px;color:#7f8c8d;">当前筛选条件下无记录</div>';
}

function csvQuote(val) {
  const s = String(val === undefined || val === null ? "" : val);
  return '"' + s.replace(/"/g, '""') + '"';
}

function exportCSV() {
  const incomplete = ROWS.filter(r => !isComplete(r)).map(r => r.sample_id);
  if (incomplete.length > 0) {
    if (!confirm(`还有 ${incomplete.length} 条记录的 5 个判定列未填完整（前5个：${incomplete.slice(0,5).join(", ")}）。仍要导出当前进度吗？`)) {
      return;
    }
  }
  const lines = [];
  lines.push(COLUMNS_28.map(csvQuote).join(","));
  for (const r of ROWS) {
    lines.push(COLUMNS_28.map(c => csvQuote(r[c] || "")).join(","));
  }
  const blob = new Blob(["\uFEFF" + lines.join("\r\n") + "\r\n"], {type: "text/csv;charset=utf-8;"});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = __EXPORT_FILENAME__;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

populateClusters();
renderList();
</script>
</body>
</html>
"""


def main():
    import hashlib
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, required=True, help="Input 28-column blind or pre-labeled CSV")
    ap.add_argument("--triage", type=Path, default=None, help="Optional JSON mapping sample_id -> {risk/tier, cluster, api_evidence, reason}")
    ap.add_argument("--out", type=Path, required=True, help="Output standalone HTML workbench path")
    ap.add_argument("--export-name", type=str, default="annotator_VERIFIED_FINAL_300.csv")
    args = ap.parse_args()

    raw_bytes = args.csv.read_bytes()
    fingerprint = hashlib.sha256(raw_bytes).hexdigest()[:16]

    with args.csv.open("r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))
    assert len(rows) == 300, f"Expected 300 rows, got {len(rows)}"
    assert all(c in rows[0] for c in COLUMNS_28), "Missing required columns from 28-column schema!"
    clean_rows = [{c: r.get(c, "") for c in COLUMNS_28} for r in rows]

    triage = {}
    if args.triage and args.triage.exists():
        triage = json.loads(args.triage.read_text(encoding="utf-8"))

    storage_key = "ch4_blind_audit_v21_" + args.out.stem
    html = (
        HTML_TEMPLATE
        .replace("__COLUMNS_JSON__", json.dumps(COLUMNS_28, ensure_ascii=False))
        .replace("__STORAGE_KEY__", json.dumps(storage_key, ensure_ascii=False))
        .replace("__FINGERPRINT_JSON__", json.dumps(fingerprint, ensure_ascii=False))
        .replace("__ROWS_JSON__", json.dumps(clean_rows, ensure_ascii=False))
        .replace("__TRIAGE_JSON__", json.dumps(triage, ensure_ascii=False))
        .replace("__EXPORT_FILENAME__", json.dumps(args.export_name, ensure_ascii=False))
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html, encoding="utf-8")
    print(f"Generated v2.1 interactive HTML workbench: {args.out} ({args.out.stat().st_size / 1024:.1f} KB, fingerprint={fingerprint})")


if __name__ == "__main__":
    main()
