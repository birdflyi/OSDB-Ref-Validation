"""Offline, coordinator-only review of precomputed Table 7 discrepancies."""

import json


def render(items, run_id):
    """Return self-contained HTML. The caller assigns each pair's display order."""
    # Whitelist fields so that internal ordering, sampling and audit-file metadata
    # never enter the client. The free text itself may still identify a source.
    evidence = (
        "sample_id source_repo source_repo_id event_id event_time event_type "
        "event_trigger src_entity_id context_field source_context display_start_in_context "
        "literal_candidate_count candidate_locations additional_contexts "
        "tar_entity_match_text tar_entity_type tar_entity_id target_repo_id target_repo_name"
    ).split()
    keys = (
        "judge_reference judge_span judge_type judge_entity judge_target_repo "
        "corrected_type corrected_target corrected_repo_id corrected_repo_name "
        "uncertainty_reason notes"
    ).split()
    queue = []
    seen = set()
    for item in items:
        sid, left, right = item["sample_id"], item["left"], item["right"]
        if not isinstance(sid, str) or not sid or sid in seen:
            raise ValueError("Missing or duplicate arbitration ID")
        seen.add(sid)
        if any(row.get("sample_id", sid) != sid for row in (left, right)):
            raise ValueError("Mismatched arbitration ID")
        if any(left.get(name) != right.get(name) for name in evidence[1:]):
            raise ValueError("Pair has mismatched evidence for " + sid)
        entry = {
            "sample_id": sid,
            "flags": item.get("flags", []),
            "diff_fields": item.get("diff_fields", []),
            "source": {key: left.get(key, "") for key in evidence[1:]},
        }
        for side in ("left", "right"):
            row = item[side]
            entry[side] = {k: "" if row.get(k) is None else str(row[k]) for k in keys}
        queue.append(entry)
    data = json.dumps({"run_id": run_id, "items": queue}, ensure_ascii=False, allow_nan=False)
    # Escape raw-text end tags and JS line separators, including those in excerpts.
    for char in "<>&\u2028\u2029":
        data = data.replace(char, "\\u%04x" % ord(char))
    return _HTML.replace("__REVIEW_DATA__", data)


_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>CH4 · 分歧仲裁台</title>
<style>
:root{--navy:#122e41;--ink:#143045;--muted:#526779;--teal:#08695c;--line:#d2dce3;--warn:#99491a}
*{box-sizing:border-box}body{margin:0;background:#f1f5f8;color:var(--ink);font:14px/1.6 system-ui,"Microsoft YaHei",sans-serif}
button,input,select,textarea{font:inherit;color:inherit;background:white;border:1px solid #b6c5cf;border-radius:7px;padding:7px 10px}
input,select,textarea{width:100%;min-width:0}textarea{vertical-align:top;resize:vertical}
button{cursor:pointer;font-weight:600}button:disabled{opacity:.5;cursor:not-allowed}
button:not(:disabled):hover{background:#e5f1f4;border-color:#698b9e}
button.primary{background:var(--teal);border-color:var(--teal);color:white}button.primary:not(:disabled):hover{background:#095449}
:focus-visible{outline:3px solid #1f94b9;outline-offset:2px}
main,header>div{max-width:1310px;margin:auto;padding:15px 22px}
header{background:var(--navy);color:white}header button{color:var(--ink)}
h1,h2,h3,p{margin:0}h1{font-size:21px}h2{font-size:18px}h3{font-size:15px}
.flex{display:flex;align-items:center;flex-wrap:wrap;gap:9px}.split{justify-content:space-between}
header small{color:#c2d9e5}.muted,small{color:var(--muted);font-size:13px}
small{display:block}#run{font:12px/1.5 monospace;overflow-wrap:anywhere;max-width:100%}
.status{padding:9px 0;color:var(--muted)}#saveError{color:var(--warn);font-weight:bold}
#progress{font-variant-numeric:tabular-nums}progress{height:10px;accent-color:var(--teal);max-width:100%}
#queue{display:grid;grid-template-columns:minmax(130px,1fr) minmax(130px,1fr) minmax(170px,2fr) auto;gap:8px;align-items:center}
.panel{background:white;border:1px solid var(--line);border-radius:12px;margin:15px 0;padding:18px}
.tag{font-size:13px;color:#813e0d;background:#fff0d9;border-radius:6px;padding:3px 8px;overflow-wrap:anywhere}
.ok{color:#125b4f;background:#dcf5ef}.data{overflow-wrap:anywhere;white-space:pre-wrap}
#meta{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:13px 0}
#match{background:#fff6dc;padding:9px 12px;border-radius:8px;font:14px/1.65 monospace;overflow-wrap:anywhere;white-space:pre-wrap}
pre{background:#142d3c;color:#f1f9fc;padding:14px;font:13px/1.55 ui-monospace,monospace;border-radius:8px;white-space:pre-wrap;overflow-wrap:anywhere;max-height:48vh;overflow:auto}
mark{background:#ffe77c;color:#171900;border-radius:2px;padding:0 2px}
summary{cursor:pointer;color:#195c74;font-weight:650}
.source{margin:12px 0 0}.source small{margin-bottom:6px}.legend{margin:7px 0 12px}
.rule{color:var(--muted);font-size:13px;margin-top:7px}
.matrix{display:grid;grid-template-columns:13% 27% 27% minmax(0,1fr);border-top:1px solid var(--line)}
.matrix>*{min-width:0;padding:8px;overflow-wrap:anywhere;white-space:pre-wrap;align-self:stretch}
.matrix .field{font-weight:600;align-self:center}
.matrix .right,.matrix .left{border-left:1px solid var(--line)}
.matrix .out{background:#eff8f6}.matrix.diff .field{color:#813e0d}
.matrix.diff .left,.matrix.diff .right{background:#fff6e7}
.matrix .opt{font-weight:700;font-size:16px}.matrix .out input,.matrix .out textarea{font-size:13px}
.matrix.top{align-items:center;background:#f4f8fb;font-weight:bold}
.matrix.top>div{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.matrix.top button{font-size:13px}
#fields{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:13px 0}
#fields label:last-child{grid-column:1/-1}
label{font-weight:600}label input,label textarea{display:block;font-weight:400;margin-top:4px}
#message{margin:12px 0;color:var(--warn);background:#fff5e3;padding:9px 12px;border-radius:7px}#message:empty{display:none}
#confirmBox{font-size:14px}.end{padding-bottom:25px;overflow-wrap:anywhere}
[hidden]{display:none!important}
@media(max-width:770px){
main,header>div{padding:12px}.panel{padding:12px}
#queue,#meta{grid-template-columns:1fr 1fr}#queue .choices{grid-column:1/-1}
#fields{grid-template-columns:1fr}
.matrix{grid-template-columns:1fr 1fr;margin-top:10px}.matrix>*{padding:7px}
.matrix .field,.matrix .out{grid-column:1/-1}.matrix .left,.matrix .right{border:0}
.matrix .left:before,.matrix .right:before{display:block;font-size:11px;color:var(--muted);font-weight:500}
.matrix:not(.top) .left:before{content:"左侧"}.matrix:not(.top) .right:before{content:"右侧"}
.matrix.top .field,.matrix.top .out{display:none}.matrix.top>div{flex-direction:column;align-items:stretch}
input,select,textarea{font-size:16px}
}
</style>
</head>
<body>
<header><div class="flex split">
<div><h1>CH4　分歧仲裁台</h1><small>OSDB-Ref　/　Table 7　·　v2.1　·　仅供协调人离线使用</small></div>
<div class="flex">
<input type="file" accept=".json,application/json" id="upload" hidden>
<button id="load">导入记录</button><button id="draft">导出草稿</button>
<button id="finish" class="primary">导出仲裁决定</button>
</div>
</div></header>
<main>
<div class="flex split"><div class="flex"><strong id="progress"></strong><progress id="meter"></progress></div>
<small id="saveError" role="status"></small></div>
<p class="status">每条独立排列左右意见，备注可能含来源线索。先核对原文，再逐维裁决。仲裁结果不参与重新计算原始一致性。</p>
<div id="queue">
<input type="search" placeholder="样本号、仓库或命中串" id="search" aria-label="查找记录">
<select id="filter" aria-label="筛选记录"><option value="all">全部</option><option value="open">待确认</option><option value="closed">已确认</option><option value="u">任一原判含 U</option></select>
<select id="choose" class="choices" aria-label="选择记录"></select>
<div class="flex"><button id="back">上一条</button><button id="next">下一条</button></div>
</div>
<div id="empty" class="panel" hidden></div>
<div id="record" hidden>
<section class="panel">
<div class="flex split"><h2 id="sid"></h2><div id="flags" class="flex"></div></div>
<div id="meta"></div>
<div id="match"></div>
<div class="source"><small id="where"></small><pre id="context"></pre></div>
<details id="extraBox"><summary>其他候选位置与补充语境</summary><pre id="extra"></pre></details>
</section>
<section class="panel">
<div class="flex split"><h2>五维裁决与更正</h2><button id="clear">清空本条</button></div>
<p class="muted legend">橙色标出不同内容。可以复制任一整套意见后调整，也可以独立填写。采用方案不会自动确认。</p>
<div class="matrix top">
<div class="field">维度</div><div class="left">左侧意见<button id="useLeft">取左侧整套</button></div>
<div class="right">右侧意见<button id="useRight">取右侧整套</button></div><div class="out">仲裁填写</div>
</div>
<div id="matrix"></div>
<div class="rule">Y 正确　·　NA 不适用　·　P 可证实的保守占位　·　N 错误　·　U 仍缺证据</div>
<div class="rule">引用为 N 时后四维自动填 NA，清空更正与缺证原因，备注解释误报。归仓为 N 且目标本无归属仓时，仓号与仓名同时留空并在备注解释。</div>
</section>
<section class="panel">
<h2>仲裁记录</h2>
<p class="rule">说明争议和采信依据，写清原文位置、请求编号或历史事件及核对结果。不得写入凭据。每次修改后须重新确认。</p>
<div id="fields">
<label>仲裁人<input id="arbiter" autocomplete="off" placeholder="姓名或项目内签名" required></label>
<label>取证依据<textarea rows="2" id="evidence" required></textarea></label>
<label>仲裁理由<textarea rows="3" id="rationale" required></textarea></label>
</div>
<div id="message" role="alert"></div>
<div class="flex split"><strong id="confirmBox" role="status"></strong>
<div class="flex"><button id="unconfirm">撤销确认</button><button id="confirm" class="primary">确认整条并转下一待核</button></div></div>
</section>
</div>
<div class="end"><small>本机暂存按批次区分。请定期导出草稿，同一批次只在一个窗口编辑。导入会替换当前批次的本机草稿。</small><small id="run"></small></div>
</main>
<script>
"use strict";
const data=__REVIEW_DATA__;
const queue=data.items, byID=new Map(queue.map(x=>[x.sample_id,x]));
const $=id=>document.getElementById(id);
const text=(id,value)=>{$(id).textContent=value};
const fields=[
  ["judge_reference","真实引用",["Y","N","U"]],
  ["judge_span","边界",["Y","N","NA","U"]],
  ["judge_type","类型",["Y","NA","P","N","U"]],
  ["judge_entity","实体主键",["Y","NA","P","N","U"]],
  ["judge_target_repo","目标仓库",["Y","NA","P","N","U"]],
  ["corrected_type","更正类型"],["corrected_target","更正主键"],
  ["corrected_repo_id","更正仓号"],["corrected_repo_name","更正仓名"],
  ["uncertainty_reason","缺证原因"],["notes","备注"]
];
const labels=fields.slice(0,5).map(v=>v[0]), values=fields.map(v=>v[0]);
const sign=["arbiter","rationale","evidence"], keys=values.concat(sign);
const storageKey="ch4_table7_arbitration_v1_"+data.run_id;
const makeDecision=()=>({...Object.fromEntries(keys.map(k=>[k,""])),confirmed:false});
const blank=()=>Object.fromEntries(queue.map(x=>[x.sample_id,makeDecision()]));
let answers=blank(), selected=null, shown=[];
function node(tag,content="",cls=""){
  const e=document.createElement(tag);
  e.textContent=content;
  if(cls)e.className=cls;
  return e;
}
function issues(d,sid=selected){
  const failures=[];
  const need=(key,why)=>{if(!d[key].trim())failures.push(why)};
  for(const [field,title,opts] of fields.slice(0,5)){
    if(!opts.includes(d[field]))failures.push("请核定"+title);
  }
  const {judge_reference:ref,judge_span:span,judge_type:t,judge_entity:k,judge_target_repo:r}=d;
  if(ref==="N"){
    if(labels.slice(1).some(f=>d[f]!=="NA"))failures.push("误报后四维只能填 NA");
    if(values.slice(5,10).some(f=>d[f].trim()))failures.push("请清空误报的更正和缺证原因");
    need("notes","请在备注说明误报原因");
  }
  if(ref==="Y"&&span==="NA")failures.push("真实引用的边界不能跳过");
  if(labels.some(f=>d[f]==="U"))need("uncertainty_reason","请填写 U 所缺的证据");
  else if(d.uncertainty_reason.trim())failures.push("无 U 时请清空缺证原因");
  if(t==="P"||t==="N")need("corrected_type","请填写更正类型");
  if(t==="U"&&d.corrected_type.trim())failures.push("类型未证时不要填更正类型");
  if(k==="U"&&d.corrected_target.trim())failures.push("主键未证时不要填更正键");
  if(k==="P"||k==="N"){
    if(k==="N"&&d.corrected_type.trim()==="Object"&&!d.corrected_target.trim())need("notes","请说明为何没有具体主键");
    else need("corrected_target","请填写更正主键");
  }
  const rid=d.corrected_repo_id.trim(),repo=d.corrected_repo_name.trim();
  if(r==="P"||r==="N")need("notes","请在备注记录归仓更正");
  if((r==="P"&&(!rid||!repo))||Boolean(rid)!==Boolean(repo))failures.push("更正仓号与仓名须成对填写");
  if(rid&&!/^[1-9]\d*$/.test(rid))failures.push("仓号须为正整数字符串");
  if(repo&&!/^[^\s/]+\/[^\s/]+$/.test(repo))failures.push("仓名应为 owner/repo");
  if(r==="U"&&(repo||rid))failures.push("归仓未证时不要填更正仓");
  const orig=byID.get(sid).source;
  if(ref!=="N"){
    const absent=[!orig.tar_entity_type||orig.tar_entity_type==="Object",
      !orig.tar_entity_id||orig.tar_entity_id.endsWith("_None"),!orig.target_repo_id&&!orig.target_repo_name];
    [t,k,r].forEach((v,i)=>{
      const f=["类型","主键","归仓"][i];
      if(v==="P"&&!absent[i])failures.push(f+"已有具体断言，不能判 P");
      if((v==="Y"||v==="N")&&absent[i])failures.push(f+"没有具体断言，不能判 Y 或 N");
      if(ref==="Y"&&v==="NA"&&!absent[i])failures.push(f+"已有具体断言，不能判 NA");
    });
    if(t==="Y"&&d.corrected_type && d.corrected_type!==orig.tar_entity_type)failures.push("类型为 Y，请检查更正类型");
    if((t==="N"||t==="P")&&d.corrected_type===orig.tar_entity_type)failures.push("更正类型仍为原类型");
    if(k==="Y"&&d.corrected_target && d.corrected_target!==orig.tar_entity_id)failures.push("主键为 Y，请检查更正键");
    if(k==="N"&&d.corrected_target===orig.tar_entity_id)failures.push("更正主键仍为原键");
    if(!["N","P"].includes(r)&&(rid||repo))failures.push("无归仓更正，请留空更正仓");
    const keyRepo=/^(?:R|I|PR|C|B|T|RE|G|IC|PRR|PRRC|CC)_(\d+)(?:$|[@:#-])/.exec(d.corrected_target);
    if(keyRepo&&["P","N"].includes(k)&&["P","N"].includes(r)&&rid!==keyRepo[1])failures.push("更正仓号与更正键不一致");
    if(r==="N"&&rid&&rid===orig.target_repo_id&&repo===orig.target_repo_name)failures.push("归仓更正仍为原仓");
  }
  need("arbiter","请填写仲裁人");
  need("rationale","请填写仲裁理由");
  need("evidence","请填写取证依据");
  return failures;
}
function contents(){
  return {run_id:data.run_id,decisions:answers};
}
function parse(raw){
  const file=JSON.parse(raw);
  if(!file||file.run_id!==data.run_id)throw Error("批次标识不一致");
  if(!file.decisions||typeof file.decisions!=="object"||Array.isArray(file.decisions))throw Error("需要 decisions 对象");
  const next=blank();
  for(const [sid,d] of Object.entries(file.decisions)){
    if(!byID.has(sid)||!d||typeof d!=="object"||Array.isArray(d))throw Error("记录编号或格式错误");
    for(const [key,v] of Object.entries(d)){
      if(key==="confirmed" ? typeof v!=="boolean" : !keys.includes(key)||typeof v!=="string")throw Error(sid+" 含无效字段");
      next[sid][key]=v;
    }
    for(const [key,caption,opts] of fields.slice(0,5)){
      if(next[sid][key]&&!opts.includes(next[sid][key]))throw Error(sid+" 的"+caption+"编码无效");
    }
    const invalid=issues(next[sid],sid);
    if(next[sid].confirmed&&invalid.length)throw Error(sid+"　"+invalid.join("，"));
  }
  return next;
}
function persist(){
  try{
    localStorage.setItem(storageKey,JSON.stringify(contents()));
    text("saveError","已在当前浏览器暂存");
  }catch(e){
    text("saveError","无法本机暂存，请在离开前导出草稿");
  }
}
function progress(){
  const n=queue.length,done=queue.filter(x=>answers[x.sample_id].confirmed).length;
  $("meter").max=n||1;
  $("meter").value=done;
  text("progress","已确认 "+done+" / "+n+"　·　待核 "+(n-done));
  $("finish").disabled=done!==n;
  if(selected){
    const ready=answers[selected].confirmed;
    text("confirmBox",ready?"✓ 已确认":"待确认");
    $("unconfirm").disabled=!ready;
    $("confirm").disabled=ready;
  }
}

function optionText(x){
  return (answers[x.sample_id].confirmed?"✓ ":"○ ")+x.sample_id+" · "+x.source.source_repo;
}
function choice(){
  const opt=Array.from($("choose").options).find(o=>o.value===selected);
  if(opt)opt.textContent=optionText(byID.get(selected));
}
function markDraft(){
  answers[selected].confirmed=false;
  text("message","");
  progress(); choice(); persist();
}
function edit(key,value){
  const d=answers[selected],previous=d[key];
  if(value===previous)return;
  d[key]=value;
  if(key==="judge_reference"){
    if(value==="N"){
      for(const f of labels.slice(1))d[f]="NA";
      for(const f of values.slice(5,10))d[f]="";
    }else if(previous==="N"){
      for(const f of labels.slice(1))d[f]="";
    }else if(value==="Y"&&d.judge_span==="NA"){
      d.judge_span="";
    }
  }
  if(labels.includes(key))updateInputs();
  markDraft();
}
function updateInputs(){
  const d=answers[selected];
  for(const f of values){
    const e=$(f);
    e.value=d[f];
    e.disabled=d.judge_reference==="N"&&f!=="judge_reference"&&f!=="notes";
    if(f==="judge_span")for(const opt of e.options)if(opt.value==="NA")opt.disabled=d.judge_reference==="Y";
  }
}
function makeOpt(value,title){
  const opt=node("option",title);
  opt.value=value;
  return opt;
}
function pick(side){
  const d=answers[selected];
  if(values.some(k=>d[k])&&!confirm("替换本条五维与更正、原因和备注，并清空此前仲裁理由和取证依据？"))return;
  for(const k of values)d[k]=byID.get(selected)[side][k];
  d.rationale=d.evidence="";
  updateInputs();
  $("rationale").value=$("evidence").value="";
  markDraft();
}
function card(){
  const x=byID.get(selected),d=answers[selected],r=x.source;
  text("message","");text("sid",selected);
  const tags=$("flags");tags.replaceChildren();
  for(const f of x.flags)tags.append(node("span",f,"tag"));
  const meta=$("meta");meta.replaceChildren();
  for(const [title,value] of [
    ["源仓",r.source_repo+"　"+r.source_repo_id],["源事件 · UTC",r.event_time+"　"+r.event_id],
    ["事件 · 动作",r.event_type+"　"+r.event_trigger],["源实体",r.src_entity_id],
    ["系统类型与主键",r.tar_entity_type+"　"+(r.tar_entity_id||"〔空键〕")],
    ["系统目标仓",(r.target_repo_name||"〔空仓〕")+"　"+r.target_repo_id]
  ]){
    const cell=node("div");
    cell.append(node("small",title),node("div",value,"data"));meta.append(cell);
  }
  text("match","系统命中　"+r.tar_entity_match_text);
  text("where",r.context_field+"　窗口偏移 "+r.display_start_in_context+"　同文候选 "+r.literal_candidate_count+" 处");
  const context=$("context"),chars=Array.from(r.source_context),n=Number(r.display_start_in_context),m=Array.from(r.tar_entity_match_text).length;
  context.replaceChildren();
  if(m&&Number.isInteger(n)&&n>=0&&chars.slice(n,n+m).join("")===r.tar_entity_match_text){
    context.append(chars.slice(0,n).join(""),node("mark",r.tar_entity_match_text),chars.slice(n+m).join(""));
  }else context.textContent=r.source_context;
  $("extraBox").open=Boolean(r.additional_contexts);
  text("extra",[r.candidate_locations,r.additional_contexts].filter(Boolean).join("\n\n")||"无补充位置");
  const matrix=$("matrix");matrix.replaceChildren();
  for(const [key,title,opts] of fields){
    const left=x.left[key],right=x.right[key],diff=left!==right||x.diff_fields.includes(key);
    const row=node("div","","matrix"+(diff?" diff":""));
    const label=node("label",title+(diff?"  · 异":""),"field");label.htmlFor=key;
    const out=node("div","","out");
    const control=node(opts?"select":key==="corrected_type"||key==="corrected_repo_id"?"input":"textarea");
    control.id=key;control.autocomplete="off";
    if(opts){
      control.append(makeOpt("","待选"));
      for(const v of opts)control.append(makeOpt(v,v));
    }else control.rows=["notes","uncertainty_reason"].includes(key)?3:2;
    control.addEventListener(opts?"change":"input",()=>edit(key,control.value));
    out.append(control);
    const cls=opts?" opt":"";
    row.append(label,node("div",left||"—","left"+cls),node("div",right||"—","right"+cls),out);
    matrix.append(row);
  }
  updateInputs();
  for(const k of sign)$(k).value=d[k];
}
function refresh(want=selected){
  const q=$("search").value.trim().toLowerCase(),mode=$("filter").value;
  shown=queue.filter(x=>{
    const done=answers[x.sample_id].confirmed;
    if((mode==="open"&&done)||(mode==="closed"&&!done))return false;
    if(mode==="u"&&!labels.some(k=>x.left[k]==="U"||x.right[k]==="U"))return false;
    return [x.sample_id,x.source.source_repo,x.source.tar_entity_match_text,x.source.target_repo_name,...x.flags].join(" ").toLowerCase().includes(q);
  });
  selected=shown.some(x=>x.sample_id===want)?want:shown.length?shown[0].sample_id:null;
  const pick=$("choose");pick.replaceChildren();
  for(const x of shown)pick.append(makeOpt(x.sample_id,optionText(x)));
  pick.disabled=!selected;
  if(selected)pick.value=selected;
  const index=shown.findIndex(x=>x.sample_id===selected);
  $("back").disabled=index<=0;
  $("next").disabled=index<0||index===shown.length-1;
  $("record").hidden=!selected;
  $("empty").hidden=Boolean(selected);
  text("empty",queue.length?"当前筛选下没有记录，请更改筛选条件。":"没有需要仲裁的记录，可以直接导出空决定。");
  if(selected)card();
  progress();
}
function navigate(delta){
  const index=shown.findIndex(x=>x.sample_id===selected)+delta;
  if(shown[index])refresh(shown[index].sample_id);
  window.scrollTo(0,0);
}
function approve(){
  const d=answers[selected],problems=issues(d);
  if(problems.length){
    text("message",problems.join("。")+"。");
    return;
  }
  if(!confirm(selected+"　"+labels.map(k=>d[k]).join(" / ")+"\n已逐项复核原文、更正与取证依据，确认本条裁决？"))return;
  d.confirmed=true;
  persist();
  const start=shown.findIndex(x=>x.sample_id===selected);
  let target=shown.slice(start+1).concat(shown.slice(0,start)).find(x=>!answers[x.sample_id].confirmed);
  if(!target&&queue.some(x=>!answers[x.sample_id].confirmed)){
    $("search").value="";
    $("filter").value="open";
    target=queue.find(x=>!answers[x.sample_id].confirmed);
  }
  if(!target&&$("filter").value==="open")$("filter").value="all";
  refresh(target?target.sample_id:selected);
  window.scrollTo(0,0);
}
function download(final){
  if(final&&queue.some(x=>!answers[x.sample_id].confirmed||issues(answers[x.sample_id],x.sample_id).length)){
    alert("还有未确认或未通过检查的记录，请先导出草稿。");return;
  }
  const json=JSON.stringify(contents(),null,2)+"\n";
  const a=node("a");
  a.href=URL.createObjectURL(new Blob([json],{type:"application/json;charset=utf-8"}));
  a.download=final?"arbitration_decisions.json":"arbitration_draft.json";
  document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
async function restore(){
  const file=$("upload").files[0];
  if(!file)return;
  try{
    const next=parse(await file.text());
    const done=queue.filter(x=>next[x.sample_id].confirmed).length;
    if(!confirm("导入本批次 "+done+" 条已确认记录及相关草稿？将替换当前全部编辑，未提供的条目会清空。"))return;
    answers=next;
    persist();refresh();
  }catch(e){alert("导入失败，原记录保留。\n"+e.message)}
  finally{$("upload").value=""}
}
for(const k of sign)$(k).oninput=()=>edit(k,$(k).value);
$("useLeft").onclick=()=>pick("left");
$("useRight").onclick=()=>pick("right");
$("back").onclick=()=>navigate(-1);
$("next").onclick=()=>navigate(1);
$("choose").onchange=()=>refresh($("choose").value);
$("filter").onchange=()=>refresh();
$("search").oninput=()=>refresh();
$("confirm").onclick=approve;
$("unconfirm").onclick=()=>{markDraft();refresh()};
$("clear").onclick=()=>{
  if(!confirm("清空本条的编辑、仲裁记录与确认状态？"))return;
  answers[selected]=makeDecision();
  persist();refresh();
};
$("draft").onclick=()=>download(false);
$("finish").onclick=()=>download(true);
$("load").onclick=()=>$("upload").click();
$("upload").onchange=restore;
text("run","批次　"+data.run_id);
try{
  const raw=localStorage.getItem(storageKey);
  if(raw){
    answers=parse(raw);text("saveError","已恢复当前浏览器的本批次编辑");
  }
}catch(e){text("saveError","本机暂存不可用或格式不符。请从已导出的草稿恢复。")}
refresh();
</script>
</body>
</html>
"""
