# CH4 · Table 7 双人一致性、仲裁与统计规程

**协调员专用　2026-12-21 · 全局 V3 · 五值 v2.1**

[离线演示仲裁台](DEMO_arbitration.html) 只有三个虚构案例，决定文件无法导入真实批次。工具不联网。任何配对、仲裁和分层材料都不得添加到独立标注包。保留两份原始终稿、首次配对指标、仲裁签名和每项修订的证据。

## 快速执行

在 `blind_audit_300` 目录使用 Python 3.10+，仅需标准库。保留现有目录结构。默认读取已冻结的 A、空白主表、共同说明书和 A 冻结校验清单。不要把 B 工作区设在这里。直到 B 本人独立定稿后，协调员才把 B 的终稿副本放到该目录。

### 0　无分层的自检

```powershell
python -B -X utf8 scripts/score_blind_audit_table7.py check
python -B -X utf8 -m unittest scripts.test_table7_metrics scripts.test_table7_workflow -v
```

第一条只核验空白表和冻结 A。第二条使用程序生成的独立测试数据。没有任何命令会自动打开密封抽样键。旧版实现保存在 [只读参考副本](legacy_score_blind_audit_table7.py.txt)，不要用旧脚本出表。

### 1　冻结配对，计算仲裁前一致性

B 交付文件名为 `annotator_B_classmate_VERIFIED_FINAL.csv`。将其原样复制到工作目录后执行一次。

```powershell
python -B -X utf8 scripts/score_blind_audit_table7.py prepare
```

如果还取得配套终版分诊，推荐以这一条替代上面的命令。只有分诊匹配最终 CSV 时才提供它。

```powershell
python -B -X utf8 scripts/score_blind_audit_table7.py prepare --ann-b annotator_B_classmate_VERIFIED_FINAL.csv --b-triage annotator_B_triage.json
```

- 硬检查 300 行、样本号顺序、28 列、UTF-8 BOM、全引号、CRLF、前 19 列、五维枚举、短路、占位、U 和更正信息。按样本号核实对应关系，不依赖行号猜测。不能在 Excel 中把 NA 变为空值或把大整数改写为科学计数法。
- 未提供分诊时，B 需要更正仓库的记录会单列核实。不能仅凭备注自动推断仓号。提供分诊时，使用 `corrected_repo.target_repo_id` 和 `target_repo_name`。若归仓错误且实际没有仓，两个值同时为空，备注说明。
- 默认输出到 `coordinator_table7/pair/`。配对表和本次分歧目录只写一次。输入修订后若要另起批次，请在每个阶段指定相同的新参数，例如 `--run coordinator_table7/pair_v2`，另记修订原因。不得在看到一致性后挑选有利批次。
- `input_a.csv`、`input_b.csv`、`pair.json` 固定仲裁前输入和校验值。后续统计使用这两份快照。分诊的结构化仓库更正随批次固定，原始分诊另留档。记录双方提交日期、使用的辅助工具、模型、人工介入范围及是否确认未接触对方答案。哈希校验不能证明独立性。
- `agreement.md`、`agreement.json`、`agreement_by_view.csv`、`confusion_matrices.csv` 保留仲裁前结果。配对期不读取分层信息，只给全 300 条描述。混淆矩阵的行是 A，列是 B，统一显示五个码；不可用类别为零。CSV 的比例用 0 到 1，未定义项留空，JSON 写 null。
- `comparison.json` 覆盖每一行，`discrepancies.csv`、`queue.json` 与 `arbitration.html` 供协调员核查。不要上传或回传给独立标注助手。包含源码、个人信息的材料按内部审计材料管理。

### 2　逐条仲裁并锁定共识

打开 `coordinator_table7/pair/arbitration.html`。每条左右意见独立换序，不显示层别。自由文本中可能有作者线索，因此不声称仲裁人严格盲于来源。由指定仲裁人按冻结手册核对原文、补充位置和必要的公开证据，先核实引用及边界，再评价类型、主键与归仓。不能根据抽样层、对论文指标的影响或多数意见择优。

**队列取并集，不能把队列条数当成五维冲突条数。**

1. 任一维标签不同，包括 P 对 N、NA 对其他值、U 对可判值。引用分歧可能引发四个下游短路差异，按一条记录合并处理，同时保留各维原始差异。
2. 同判但实质更正不同。核对 corrected_type、corrected_target 和结构化更正仓。Y 维重复填写与系统相同的类型或键，相当于该更正留空。仅备注措辞不同不算标签不一致。
3. 任一方的归仓更正缺少结构化记录，核对原始备注并补录。
4. 任一方含 U，包括双方同 U。核实是否有新证据。达到停止条件仍不明，允许有理由地保留 U。共同 U 是对缺证状态的一致判断。

可以取左、取右或逐维填独立决定。必须填写仲裁人、争议理由、可追溯证据及必要更正，逐条确认。记录核对的原文位置、查询编号或历史事件号、UTC、原始响应与缺口。新证据单独存放，不改双方历史缓存。涉及规则以外的新情形时，写明新增判据、适用范围和例外，先保持原始一致性不变，再复核所有受影响记录。

草稿可下载为 `arbitration_draft.json`，同一批次可导入。确认所有记录后将 `arbitration_decisions.json` 保存在 `coordinator_table7/pair/`，再运行下列命令。另存到其他位置可以用 `--decisions` 指明。无待核条目时允许直接执行。

```powershell
python -B -X utf8 scripts/score_blind_audit_table7.py finalize
```

程序会重新核对原始配对与批次号、决定覆盖率和确认状态。未入队的同判项使用共同标签，保留有意义的更正，合并独立备注。输出 `resolved/consensus.csv`、`decisions.json`、`adjudication_log.json`、`descriptive_300.json`、`lock.json`。只有标签共识表可用于最终精确率计算。仓号更正与原始意见的变更维度在日志中，签名和证据保存在决定文件中。分层前的数字只描述混合样本。

### 3　仲裁结束后由协调员分层出表

此步需要有权协调员另行提供的最小映射 `coordinator_table7/tier_map.csv`，UTF-8 CSV，表头为 `sample_id,sample_tier`，只允许两列。须与主表一一对应，顺序不限。层名要求 `SRS_200` 恰 200 行、`RARE_STRATA_100` 恰 100 行。不能从编号、排列或样本内容推断。程序验证结构和数量，映射来源真实性由协调员核实。未经授权不要访问密封目录。不得将映射发给标注员。

```powershell
python -B -X utf8 scripts/score_blind_audit_table7.py publish --tier-map coordinator_table7/tier_map.csv
```

程序先校验共识文件与逐项决定能否复现，成功后才读取单独的分层映射。以冻结 A、B 快照回算各层的仲裁前一致性，以逐行裁决定稿计算精确率和占位率。分层信息的哈希保存在 `pair/table7/statistics.json` 中。输出目录 `coordinator_table7/pair/table7/`。

| 文件 | 用途 |
|---|---|
| `table7.tex` | 英文主表，只含 SRS 200，按主稿位置自动编号 |
| `report.md` | 主样本、稀有样本与全表并列，分开解释 |
| `statistics.csv`、`statistics.json` | 五值计数、分母、比例、区间及仲裁前统计 |
| `agreement_by_view.csv` | 分维度分口径的一致率、期望一致率、κ 和有效样本量 |
| `confusion_matrices.csv` | 各分析集的完整列联表，可复算并定位最常见的混淆 |

## 一致性定义

样本单位为一条输出记录。同一行的多个候选位置不重复计数。五个维度相互依赖，不合为 1,500 个独立样本，也不把五个 κ 简单平均成一个总体 κ。

**主分析。** 每维对仲裁前两份冻结表的所有成对记录计算精确匹配比例和未加权名义 Cohen’s κ。引用维取 Y、N、U，边界维另含 NA，后三维再含 P。P、NA、U 的意义不同，均为有效名义类别，不设优劣距离。双 NA、双 P、双 U 在原始流程一致性中均视为同判。另报五维全同的行数和比例。

设该维列联表为 `nᵢⱼ`，配对数为 `n`，行列边际数分别为 `aᵢ` 和 `bᵢ`。

- 观察一致率 `Po = Σ nᵢᵢ / n`。
- 机会一致率 `Pe = Σ (aᵢ / n) × (bᵢ / n)`。
- `κ = (Po − Pe) / (1 − Pe)`。若 n 为零或 Pe 为 1，κ 无定义。双方全部给出同一常量时 Po 为 100%，仍不能把 κ 写成 1。负值如实保留。

**敏感性分析。** 下游四维按下表逐层缩小范围，不覆盖主分析。引用维只需再报告排除 U 后的 Y/N 结果。机器表为便于统一读取保留重复口径，文字报告合并了引用维的重复项。

| 口径 | 纳入规则 | 作用 |
|---|---|---|
| full | 原始全码 | 衡量完整判定流程的一致性 |
| both_reference_y | 下游要求双方都判真引用 | 看短路及引用争议的影响 |
| both_applicable | 再剔除该维任一 NA | 看适用性筛选后的结果 |
| both_resolved | 再剔除任一 U，保留 P | 看能否区分具体正确、占位和错误 |
| both_asserted | 再剔除任一 P | 仅看双方均判具体断言时的 Y/N 一致性 |

每一级并列报告 n、Po 和 κ。上述筛选依赖两人的判断，可能排除最困难或最有争议的记录。不能只报条件一致率。查看一方 NA、至少一方 U、双方 U、一方 P 及 P 与 N 的混淆格。标签极不平衡时，即使 Po 很高，κ 也可能较低。结合边际分布、分母与分歧类型解释，不用固定阈值替代证据审查。

## Table 7 统计口径

| 指标 | 仲裁后分子与分母 |
|---|---|
| 具体断言精确率 | 每维 `Y / (Y + N)` |
| 保守占位拦截率 | 仅类型、主键和归仓，`P / (Y + N + P)` |
| 覆盖说明 | 每维完整列 Y、NA、P、N、U 五个数量，和应为该层行数 |

NA 与 U 保留计数，均不计入上述比率。P 不充当错误断言。引用维的 U 不自动抹去已能单独核实的其他维度。分母为零时比率及区间均无定义。Wilson 双侧 95% 区间仅用于 SRS 主样本的两类比例，不用于 κ。按原脚本保留常规二项近似，不作有限总体修正或聚类稳健推断，检查来源事件重复。稀有层和混合样本只作描述。评估对象是抽取器已输出的记录，不能由此估计召回率。

## 论文写作提示

提交前据实补齐双方的人机协作程度、辅助模型/版本及共享规范、介入环节和仲裁责任人。若双方使用相同模型或模板，应说明可能的共同偏差。高一致性不能证明客观准确性，不能把自动通过的记录表述为双人逐条手工核验。以下英文建议只在相应步骤确实完成后使用。

> We assessed agreement between two independently completed, tool-assisted annotation sets before adjudication. For each dimension, we report observed agreement and unweighted Cohen’s kappa across the permitted nominal categories. The primary analysis retained non-applicability, conservative placeholders and insufficient evidence as distinct judgments. We also examined agreement in nested subsets to quantify the influence of eligibility and unresolved cases. A separate review addressed label disagreements, conflicting corrections and unresolved evidence. Adjudicated labels were used to estimate assertion precision and conservative abstention in the simple random sample. We report the enriched sample separately for diagnostic purposes.
