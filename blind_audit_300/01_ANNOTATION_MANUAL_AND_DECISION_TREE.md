# CH4（OSDB-Ref → *PeerJ Computer Science*）300 条引用盲标审计说明书、细粒度五值体系与 API 查证规范（五值 v2.1 · 全局 V3）

> **2026-12-21 修订 · A、B 共同执行**　全局 V3 明确以原文在引用时指向的对象评估抽取结果。新增第 1.3、1.4 节，分别规定边界的计分单位和 CI 提交的归仓。沿用 v2.1 五维、五值、14 类主键和表格格式。各标注员须独立核查符合条件的记录。

- **适用文件**：
  - 标注员 A（第一作者）：`annotator_A_lou_blind_300.csv` → 终稿导出 `annotator_A_lou_VERIFIED_FINAL.csv`
  - 标注员 B（独立合作标注员）：`annotator_B_classmate_blind_300.csv` → 终稿导出 `annotator_B_classmate_VERIFIED_FINAL.csv`
## 审计目标与计分单位

本次评估 OSDB-Ref（`gh-core v2.3.1`）已输出的引用记录能否忠实表示原始公开事件中的引用关系。每条记录只计一次，分别判断引用是否成立、边界是否保留必要信息、类型是否准确、复合主键是否正确、目标仓是否符合当时的语境。先从原文辨认所指，再用接口与历史事件核实映射，最后对照系统断言。系统预测、字符串相同或接口可达都不能单独确定所指。

- **具体断言精确率（Concrete Assertion Precision）**　按论文 Table 7 定义，各维分别计算 `Y / (Y + N)`。每次列出分子、分母和未计入的 P、NA、U。若分母为零则不报告该比率。
- **保守占位拦截率（Conservative Abstention Rate）**　在适用的类型、主键和目标仓维度计算 `P / (Y + N + P)`。不把有明确错误断言的记录归为占位。
- **解释边界**　已抽出的记录可以用来评估抽取的准确性和已输出记录中的降级情况。它们本身不能统计系统完全没抽出的引用，也不能单独估计召回率。未经抽样设计与权重处理的样本比例只描述本表。单人结果不得标成双人一致性或仲裁真值。
- **区分维度**　一个真实引用可以发生截断，正确的提交 SHA 也可以配错仓号。一次错误可以影响多个字段，每个维度都要写出独立依据。不能将五列错误数相加当作错误记录数。

---

## 一、三条铁律：盲法边界、API 实证防幻觉与历史快照原则

1. **“盲法”的真实边界（严禁越界，但完全允许查 GitHub 公开 API / 网页！）**：
   - **禁止事项**：两名标注员（及其各自使用的 AI 助手）必须**互盲**（严禁交换中间结果或商量），且严禁打开 `_coordinator_sealed_key/` 目录或 `ch5` 历史审计目录查看哪条样本属于随机层 `SRS_200`、哪条属于稀有层 `RARE_STRATA_100`。
   - **公开取证**　当原文不足以核实数字主键、简写编号、改名、跨仓关系或对象身份时，先查 GitHub API 或网页重定向，必要时按下文回查公开历史事件。Issue 和 PR 共用仓库内的编号空间，必须带仓库核对。账号名、仓名、分支与标签本身不能替代数字 ID。
2. **反幻觉证据留痕铁律（Anti-Hallucination Evidence Logging）**：
   - 按标注员独立维护 `annotator_<A|B>_api_evidence_cache.json`，每次真实请求都记录 `endpoint`、`http_status`、`key_fields_summary`、`queried_at`。在 `annotator_<A|B>_triage.json` 的 `api_evidence` 中写摘要及可追溯的请求编号。相同查询复用本人的缓存，保留失败、重试及前后冲突的原始结果。禁止写入凭据。
   - **严禁大模型未实际请求却脑补编造“已查 API”！** 若遇网络受限或配额耗尽无法查询，必须如实声明并将该条目升为高风险待核（`L1_HIGH`）。
3. **2023 历史文本优先于 2026 外部死链原则**：
   - 判断**“当时是否构成引用（`judge_reference`）”**与**“截取边界（`judge_span`）”**时，严格以 2023 年原始事件快照（`source_context`）为准：即使某个外部 CI 报告链接（如 `do.pingcap.net/...`）在今天已关停 404，只要 2023 年原文中它确为真实 URL，**`judge_reference` 依然判 `Y`**，绝不因外部站点过期而判 `N` 或 `U`！
   - 当前接口不可达时，先按下述程序查历史实体。当前 404、422 或 GraphQL 空值都不能单独证明对象从未存在、已被删除、只在本地存在或因强推而消失。若抽取的是 CI 报告中的 SHA，按 SHA 自身的语境核验。若抽取的是整个外部报告 URL，仍按外链规则处理。

### 1.1　公开历史事件核验规程（A、B 独立执行）

**何时启动**　原文或当前 GitHub 查询无法确定引用当时的身份、主键或归属，或有改名、同名重建、标签复用、删分支、强推、正文编辑等时间冲突时，须在作出相关维度的最终判定前补查公开历史事件。若缺口与 GitHub 事件无关，记录原因即可。真实限流、权限限制或断网要记录为查询受阻，留在 L1 待重试。检查 403/429 的响应正文、配额与重置头，检查 GraphQL 的 errors 及具体返回值。禁止把未查、未返回或下载不完整算作阴性证据。

1. **固定引用快照。** 以各自盲表的前 19 列为基准，逐一查看主、补充语境与所有候选位置。以源事件 ID、源仓号、事件时间（UTC）、类型和字段定位原始来源。核对原文、出现次数及偏移。编辑后的正文只能作对照。无法找到源事件时说明缺口，不改写输入，也不连带否定可独立确认的其他维度。
2. **定位目标事件。** 由语境、仓库、版本或 PR 头仓与分支推导候选，先查引用附近，再按时间线、版本创建或相邻推送扩展到有依据的时段。可用 [GH Archive](https://www.gharchive.org/) 的 UTC 小时文件 `https://data.gharchive.org/YYYY-MM-DD-H.json.gz`（小时为 0–23），也可用 BigQuery 或公开索引定位。以可还原关键字段的原始事件为准。索引零行、缺失字段及归档空窗均不能证明从未存在。多个同源副本只算一份证据。
3. **检验对应关系。** 区分源事件与目标事件。用目标事件中的仓号、对象字段、引用上下文和时间独立重建标识，然后与系统给出的键逐项比较。完整 exid 本身不能验证自己。后来的同名对象不能倒推为当时的对象。证据冲突时保存正反结果，无法排除多解的维度保留 U。

| 待核对象 | 可据以确认的字段与条件 | 证据不足时的处理 |
|---|---|---|
| Release 与 Tag | 核对 `ReleaseEvent` 的 `repo.id` 和仓名历史、`payload.action = published`、`payload.release.tag_name`、`html_url`、`draft = false` 及 `published_at`。版本、链接与引用语境一致，且已在引用时发布，按 `RE_<repo.id>-<payload.release.id>` 重建。已发布的预发行版也属 Release。 | `CreateEvent` 的 `ref_type = tag` 与对应 `ref` 可证标签。仅有标签、路径、网页标题或 commit 日期不能证明已发布 Release。发行号不能用事件号、标签名或提交号替代。对某一版本有明确的发布证据，但不能核对系统所给发行号时，类型可确认，具体发行键单独判 U。泛称整组链接为 release notes 不属于单个版本的发布证据。 |
| Commit 与 Fork | CI 提交先按第 1.4 节识别受测对象。核对 PR 所指的头仓、数字仓号、完整 `ref` 与时序。在相符的 `PushEvent` 中对照完整 SHA 与 `payload.head`、`payload.before` 或 `payload.commits[].sha`。前两者分别为推送后、推送前的分支尖端。按对应仓构造 `C_<repo_id>@<sha>`。 | `before` 只能直接证明更新前的指向。零值指针不代表提交。短 SHA 须在相关仓和时段唯一解析。相同对象可存在于多仓，不能只凭 CI 域名、评论名单、仓主、提交作者或当前 PR 头仓断定本次归属。 |
| 其他具体实体 | 按第二节主键语法，在相应事件中核对永久 ID、仓库、父对象编号、操作和时间。区分 Issue、PR、评审和评论，分支归属需核对相关时点的仓号与分支名。 | 同名、相邻编号、正文提到某串或后来的重定向均不足以单独解决身份冲突。按维度列明还缺哪个字段。 |

**Tag 与 Release 的证据优先级。** [GitHub 已发布的 Release 以 Git Tag 为基础](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)，发布时可以[选用旧标签或创建新标签](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)，两者的时间可能不同。存在标签不推出存在发行版。已发布的发行记录可以佐证其标签在发布时存在，后来的删除也不追溯否定该事实。

- **逐项核对。** 先查该版本的仓库、名称、时间和对象字段。列表统称 “release notes” 不能证明每项都发布过 GitHub Release。相邻版本或不同语言版本的证据不能套用。
- **按实际断言评分。** 同一版本链接可以对应并存的两个对象。能核实同仓同版 Tag 时，系统标为 Tag 的类型判 Y，即使还查到相应 Release 或文中提及发行说明。系统标为 Release 时，仍须有具体发行对象的证据。两类主键各自核对，不能互换。详见第四节判例 6。

**推送截断与停止条件。** 对历史 PushEvent 同时记下 `size`、实际可见的 `commits` 条数和前后指针。[历史事件字段说明](https://docs.github.com/en/enterprise-server%403.14/rest/using-the-rest-api/github-event-types#pushevent) 中的时间线提交数组上限为 20 条，按当时实际载荷判断，不能外推到所有接口。若有截断，核查相关分支前后推送、可用的完整 PR 提交列表、提交对象或比较接口，检查分页和时间是否对应。名单重合、提交数相符或作者相同均不能补出未列明的 SHA。公开线索查完仍无唯一映射时，记录检索范围和缺失字段，停止并保留相应 U。只有出现可直接检验的新证据才重开。无需取得仓主权限或索取私人材料。

**按维度落标。** 当前不可见不改变历史快照中成立的引用和边界。已证正确的具体断言为 Y，已证错误的具体断言为 N，确认有具体对象但系统保守留空或占位为 P，本维不适用为 NA。仍无法确定的维度单独取 U。例如原文明确引用 GitHub 提交且系统给出 Object、空键和空仓，确认完整主键及归仓时后三维为 `P / P / P`，仅能确认类型且键、仓均待证时为 `P / U / U`。按需填写 `corrected_type`、`corrected_target`，更正仓名与仓号写在本人的分诊记录或备注中。U 不填猜测键。在 `uncertainty_reason` 写实际状态、查过的范围及仍缺的证据，仅当真实收到 404 才写 `[API 404: …]`。

**留痕与互盲。** 记录本人检索的 UTC 时间窗、查询条件、原始文件名和行号、事件 ID 与类型、事件时间、核对字段、冲突及结论。以 `annotator_<A|B>_gharchive_evidence.json` 保存索引，以 `annotator_<A|B>_gharchive_events.jsonl` 保存必要的公开事件原文，记录文件和原始行的 SHA-256、行号起点及换行约定。共享说明书仅载规则。双方独立查证，不读取或复用对方的样本清单、缓存、取证文件、分诊、工作台或裁决。存在公开作者资料的事件文件仅用于审计，公开分享前检查个人信息。

参阅 [GitHub 发行接口](https://docs.github.com/en/rest/releases/releases) 和 [REST API 错误排查](https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api)。

### 1.2　同名仓库的历史身份与分支归属

**先确定引用的时点和对象。** 保存 UTC 的源事件时间、仓名、完整分支名（可含斜线）、上下游角色及 PR 号。仓名可改、可复用，分支名也可复用。核验的是引用所指时点的仓库身份。若明确回指过去的版本，另记该版本的目标时间和依据。

1. **先查双向映射。** 对照 `/repos/{owner}/{repo}` 与 `/repositories/{repo_id}`，记录跳转、`id`、`full_name`、`created_at` 及对应的分支接口。改名或迁移且前后数字 ID 相同，仍按同一仓判断。若当前仓创建晚于引用、旧 ID 不可见、存在多次 Fork 或映射冲突，执行第 1.1 节。单次 404 不说明旧仓为何消失。
2. **建立时间线。** 同名 Fork 按 `ForkEvent.payload.forkee.id`、`full_name`、`created_at` 分开列出。该事件顶层的 `repo.id` 指被 Fork 的仓库。用 `CreateEvent.repo.id`、`payload.ref_type=branch`、完整 `payload.ref` 确认分支创建。对 PR 核对同一时段 `payload.pull_request.head.repo.id`、`head.ref` 和 `head.sha`，区分 `base.repo.id`。优先使用当时的事件载荷。若途中有删除、重建或改名，分段处理。
3. **用推送补强。** 只在同一仓号、同一完整 `refs/heads/…` 下比较引用前的 `head` 与后一次的 `before`，结合邻近操作和源文判断。前后相同可以佐证当时的指向，不能排除未收录的中间更新。禁止把今天的分支尖端回填到过去。仓号和分支已证实即可核验 Branch 键，无需为缺少当时的尖端 SHA 否定这个键。
4. **分维评分。** 若引用与边界均正确，类型确为 Branch，但系统在分支键与归仓中都填了同名仓的另一时期 ID，则判 `Y / Y / Y / N / N`。构造 `B_<当时仓号>:<完整分支名>`，保留正确的仓名，在个人分诊的 `corrected_repo` 中记正确仓号和仓名。若只错一维，只改该维。若只证明今天的映射，且有未解的历史冲突，只对受影响维度留 U。前 19 列一律不改。

**复用方法。** [项目核验技能](skills/ch4-reference-audit/SKILL.md) 给出查询选择、证据边界和回写检查。按各自标注员隔离取证。全局 V3 指本轮审核版本，沿用 v2.1 五值定义。

### 1.3　URL 边界与多处同文的计分单位

**以抽取行计分。** 先读完整链接、上下文和每个候选位置，辨认引用对象和需要定位的粒度。以 `?` 引入的查询和 `#` 引入的片段分别检查。能打开基础网页只能证明地址可访问。

| 省略的内容 | 如何判断边界 | 其他维度 |
|---|---|---|
| 只记录来源、跟踪或纯显示方式，路径已锁定目标 | Y。例如已锁定仓库和 PR 的覆盖率报告，仅去掉来源和推广参数。 | 按原对象独立评分。 |
| 必要的项目、PR、构建、指标、筛选、具体日志或文件行，或动态资源的有效载荷 | N。例如通用报告入口缺项目编号、明确指向某文件的链接丢掉文件锚点，或图片缺生成内容所需的参数。 | 保留仍成立的引用。仓库仍可确定时照实评分。第三方自然 Object 无具体类型、主键或单一仓，空值对应 NA。 |
| 无法从原文判断参数功能 | 查原始快照、链接文本及可用字段。仍不足时只在相应维度留 U 并说明缺口。 | 只有其他具体断言也确实错误、保守占位或缺证时，才分别取 N、P 或 U。 |

**多处同文。** 有唯一可信抽取偏移时，按该位置评分。展示窗口的起点、第一处出现和字面候选列表均不自动等于生产抽取偏移。没有唯一偏移时，按以下步骤处理。

1. 核实主语境和所有补充位置，尽量按可追溯版本复查屏蔽、匹配和合并。排除被屏蔽的位置与只能产生更长匹配串的前缀，逐处保存偏移及判据。
2. 对同一报告与其细节链接共用前缀的情况，若至少一处能独立生成系统所给同串、目标与该记录一致且必要定位完整，行级 `judge_span=Y`。其他位置丢失文件锚点等问题仍须记载。这个 Y 只描述该行有完整的原文依据，不能外推为每个位置均完整。
3. 若所有可生成该串的位置都截断了必要信息，判 N。若存在实质不同的对象、锚点改变实体类型，或无法确定候选与输出的对应关系，不得拿无关的完整位置替另一对象作证。按证据逐维判定，无法消解的维度判 U。

### 1.4　CI 报告、提交标识与 PR 头仓

**先定语义，再验身份，最后判归仓。** 核对实际命中的字符、列标题、链接文字、整行语义及同一报告中的其他行。区分报告所列的版本、构建任务、日志、基线、合并测试版本与重跑命令。CI 报告由外部服务生成或由机器人转贴，本身不决定其中每个字段的类型。

1. **明确的提交引用。** `Commit`、`Commit ID` 或“针对该版本的检查结果”等语义可将 SHA 指向具体受测版本。相邻的 `Details`、`Build Logs` 或 `FAILURE` 通常是另一条引用。若命中的是整个外部报告或日志 URL，按外部资源核验。若只是状态值、计数或无引用功能的代码，按误报短路。
2. **核对具体版本。** 用同一 PR 的原始评论、事件时点和完整 SHA，核对相符的 `head.repo.id`、`head.ref`、`head.sha`。同一时期的 PR 或评审载荷若直接给出这三个字段且与文本相符，可据此定案。也可用 PR 头仓、完整分支和同仓 `PushEvent` 串起时间线，按第 1.1 节解释 `head`、`before`、提交数组及截断。当前 PR 尖端不能回填历史值。这里核验报告明确标识的受测提交，无法由此独立证明 CI 执行器检出了哪些文件。
3. **双仓可达。** 语境和历史事件明确指向 PR 的受测头提交时，以当时头仓为该关系的目标，重建 `C_<head.repo.id>@<完整SHA>`。上游和 Fork 的提交接口同时返回 200，只能证明两仓均能解析。若系统类型和完整 SHA 正确、却在主键与目标仓中都断言了基仓号，且引用和边界正确，则判 `Y / Y / Y / N / N`。更正键、仓号及仓名，保留前 19 列。该规则不表示 Git 对象只能属于一个仓，也不证明提交是否已经合并。
4. **例外。** 明确指向基仓提交、合并测试提交、旧版本或其他仓时，依据相应语义和历史对象单独核验。明确只指向外部服务对象或外部修订且无 GitHub 实体语义时，系统合理输出 Object 和空键空仓，后三维为 NA。若系统仍断言了与实际对象冲突的具体类型、键或仓，对错误断言分别判 N。GitHub 映射不明不能直接推出外部归属。类型已明但仓号仍有多解时，保留可确认维度，依规则对无法确定的复合键和仓号判 U。已证实的实体若被系统留空或降级，按 P 处理。

---

## 二、OSDB-Ref（`gh-core v2.3.1`）官方 14 类具体 GitHub 实体与主键精确规范

批改前必须熟知本数据集双层异质图 Schema **白纸黑字定义的 14 类具体 GitHub 实体及其精确主键语法**（注意连接符细节，切勿凭印象误判格式！）：

| # | `tar_entity_type` | 官方主键格式（`tar_entity_id`） | 语法示例与核验要点 |
|:-:|---|---|---|
| 1 | `Repo` | `R_<repo_id>` | `R_354136133`（GitHub 仓库本身，数字 ID 可由 `/repositories/<id>` 核实） |
| 2 | `Actor` | `A_<actor_id>` | `A_5076964`（GitHub 个人或组织账号 `@login`；数字 ID 可由 `/user/<id>` 核实；若为 `A_None` 占位则实体列判 `P`；**注意 `Actor` 不归属单一仓库，故 `judge_target_repo` 恒为 `NA`**） |
| 3 | `Issue` | `I_<repo_id>#<issue_number>` | `I_16563587#99519`（注意 GitHub 上 Issue 与 PR 共用 `#编号`；访问 `/issues/<号>` **未发生 `/pull/` 跳转**且 API 不含 `pull_request` 字段方为真 `Issue`！） |
| 4 | `PullRequest` | `PR_<repo_id>#<pr_number>` | `PR_385634291#3879`（访问 `/issues/<号>` 自动 302 跳转至 `/pull/<号>` 或 API 含 `pull_request` 字段即为真 `PullRequest`） |
| 5 | `Commit` | `C_<repo_id>@<sha>` | `C_41986369@37c3c3dbcbdfed8c47ff8cc5e2438d04d33d3531`（连接符为 `@`） |
| 6 | `Branch` | `B_<repo_id>:<branch_name>` | `B_123456:docs-refresh`（虚构语法示例，连接符为 `:`；注意跨仓 Fork 分支的 `<repo_id>` 应为该 Fork 仓 ID 而非上游源仓 ID！） |
| 7 | `Tag` | `T_<repo_id>-<tag_name>` | `T_4463453-v2.2.3`（**注意官方连接符为连字符 `-`**，不是 `@`！） |
| 8 | `Release` | `RE_<repo_id>-<release_id>` | `RE_501687-64551639`（**注意官方前缀就是 `RE_`**，后接连字符 `-` 与 GitHub REST API 的永久数字 `release_id`；查 `/repositories/501687/releases/64551639` 核对 `tag_name` 一致即判 **`Y`**！） |
| 9 | `Gollum` | `G_<repo_id>:wiki` | `G_5349565:wiki`（`Gollum` 是 GitHub 官方对 Wiki 的内部命名。**关键 Schema 规范**：为与 `GollumEvent` 节点主键对齐，本数据集将 `Gollum` 统一定义为**仓库级 Wiki 知识库容器节点 `G_<repo_id>:wiki`**，不拆分单页 slug；凡指向某仓 `/wiki/...` 且 `repo_id` 正确的，类型与主键**一律判 `Y`**！） |
| 10 | `Gist` | `GIST_<gist_id>` | `GIST_6378857777706e568c1949c7578592cc`（个人代码片段 `gist.github.com/...`；**不归属仓库，`judge_target_repo = NA`**） |
| 11 | `IssueComment` | `IC_<repo_id>#<number>#<comment_id>` | `IC_41986369#49049#1833983728`（Issue 或 PR 主讨论流下的普通评论 `#issuecomment-<id>`） |
| 12 | `PullRequestReview` | `PRR_None`（显式类型占位） | 指向 `#pullrequestreview-<id>` 的 PR 评审总评。当前发行版识别类型与目标仓（均判 `Y`），主键显式输出占位符 `PRR_None`（**`judge_entity` 判 `P`**，并在 `corrected_target` 记 `PRR_<repo_id>#<pr>#<review_id>`） |
| 13 | `PullRequestReviewComment` | `PRRC_None`（显式类型占位） | 指向 `#discussion_r<id>` 或 `/pull/<pr>/files#r<id>` 的 PR 行级代码评审评论。主键显式输出 `PRRC_None`（**`judge_entity` 判 `P`**，并在 `corrected_target` 记 `PRRC_<repo_id>#<pr>#<comment_id>`） |
| 14 | `CommitComment` | `CC_<repo_id>@<sha>#r<comment_id>` | `CC_77385607@ed5b095b...#r96059129`（**注意评论号前带 `#r` 为 `gh-core` 官方标准语法**，与 URL 锚点 `#commitcomment-96059129` 完全等价，核对一致即判 **`Y`**！） |

> **不属于上述 14 类的 `Object` 自然范畴（类型与主键应判 `NA`，绝不是 `N` 或 `P`！）**：
> - 所有非 GitHub 第三方网站链接（Jira、SonarCloud、Codecov、TeamCity、Prow、Slack、Apache/K8s 文档、徽章图片 `shields.io` 等）；
> - GitHub 仓内的具体**源码文件或目录视图**（`/blob/<ref>/path/to/file`、`/tree/<ref>/subdir`）、**PR 文件差异行锚点视图**（`/pull/<pr>/files#diff-<hash>R<line>` 或 `/pull/<pr>#diff-<hash>`，当上下文意在指向具体代码文件行差异时）、以及仓内功能服务页（`/actions`、`/network/alerts`、`/compare/v1...v2`、`/issues/new`）；
> - GitHub 平台级非个人实体路由（如 `github.com/apps/<bot-app>` 应用页、`github.com/marketplace/actions/...` 市场页、`github.com/orgs/<org>/teams/<team>` 团队页、`github.com/orgs/<org>/discussions` 组织讨论区首页）。

---

## 三、细粒度五值标签体系（`Y / NA / P / N / U`）精确定义

| 代号 | 含义 | 各列允许范围与判定准则 |
|:---:|---|---|
| **`Y`** | **断言正确** | 所有 5 列可用。系统给出的引用、截取边界、具体类型、具体主键或目标仓库符合客观事实与第二节官方 Schema 规范。 |
| **`NA`** | **本维度不适用** | 第 2~5 列可用：<br>• 若第 1 列 `judge_reference = N`（误抽非引用），后 4 列**强制短路全填 `NA`**；<br>• 若目标属于上文“`Object` 自然范畴”（第三方外链、仓内源码文件路径 `/blob/...`、平台公共页等，本来就不属于 14 类具体实体），系统标 `Object` + 空主键完全合理，故 `judge_type = NA`、`judge_entity = NA`；<br>• 若目标本不归属任何单一 GitHub 仓库（`@Actor`、`Gist`、第三方外链、平台 `marketplace`/`orgs` 页），且系统未乱填仓名，故 `judge_target_repo = NA`。 |
| **`P`** | **保守占位 / 降级**<br>*(未标错，按边界留空/占位)* | **仅用于第 3/4/5 列（`type` / `entity` / `target_repo`）**：<br>系统**没有张冠李戴给出错误的标签**，而是触发了保守边界（输出 `tar_entity_type = Object`、空主键 `""`、空目标仓，或显式占位符 `PRR_None` / `PRRC_None` / `A_None`）；但经上下文、API 或历史事件查证，**该样本客观上确实对应某个可确认的 14 类具体 GitHub 实体（或具体仓库）**！<br>• 填 `P` 时，务必在 `corrected_type`（当 `type=P`）和 `corrected_target`（当 `entity=P`）填出真实类型与目标标识。 |
| **`N`** | **断言错误**<br>*(真抽错 / 真标错！)* | 所有 5 列可用，**仅在系统做出错误声称时使用**：<br>• `judge_reference = N`：把非引用（如提交签名尖括号邮箱 `<user@domain>`、十进制纯数字 `1000000` 误撞短 SHA、普通除号代码词）误抽为引用；<br>• `judge_span = N`：匹配串多吞了句末标点 `.`/`:`、HTML 闭合残片 `">code</a>`、下一节标题 `###`，或截断了决定具体报告/视图身份的功能性必要查询参数；<br>• `judge_type = N`：系统给出了某个 14 类具体类型，但**给错了**（如团队页 `@org/team` 或组织讨论页误标 `Actor`；把已证实与该版本无关的对象错标为 `Tag`；Issue 误标 PR 或反之）；<br>• `judge_entity = N`：系统给出了具体非占位主键，但**错了**（类型前缀错、指错实体号，或主键字符串内混入了句末句号/HTML 脏字符如 `T_510607652-v0.14.1.`）；<br>• `judge_target_repo = N`：把非仓库路径（如 `marketplace/actions`）误填为仓库名，或归属到了错误的仓库。 |
| **`U`** | **证据不足，暂不能确定** | 五列均可用，遵守引用误报短路规则。仅在按第一节核验后仍缺必要证据或无法消解冲突的维度使用。未完成的查询须区分限流、权限与网络问题，保留 L1 待核。写明 `uncertainty_reason`。不设置 U 数量上限。 |

---

## 四、GitHub 引用抽取中的 12 类高频“弯弯绕绕”权威判例全解

为了让大模型预审与两轮人机对齐零死角，以下列出本领域最典型的 12 类复杂边界及标准处理方式（遇到拿不准的同类变体，大模型应将其归入对应**模式簇 `L2_PATTERN`** 向人类集中汇报拍板）：

1. **Git 提交尾部签名邮箱（`Signed-off-by:` / `Co-authored-by:` / `Reviewed-by:`）**：
   - 尖括号内的 `user@company.com` 或 `12345+login@users.noreply.github.com` 属于 Git 元数据电子邮箱联系方式，不是网页链接也不是正文中呼叫他人的 `@login` 提及（即便系统碰巧从 noreply 邮箱截出了某个子串甚至配上了 `A_xxx`）。标准判法：`judge_reference = N`，后四列全 `NA`。
2. **纯十进制统计数字 / 性能指标 / 普通十六进制常量误撞 7 位短 SHA 正则**：
   - 如基准测试表里的行数 `1000000`、`get_hits 3139706`、内存地址或错误码，恰巧由 `0-9a-f` 组成且满 7 位。标准判法：`judge_reference = N`，后四列全 `NA`。
3. **PR 模板 HTML 注释 `<!-- ... -->`、机器人自动指令提示、引用回复块 `> ...` 中的真实链接**：
   - 只要该字符串在字面上确为一处真实的文档 URL、Issue/PR 链接或账号提及，**一律按客观字面事实判 `judge_reference = Y`**（不揣测发言人是否“只是没删模板”）。
4. **URL 查询参数（`?query=...`）被截断怎么判 `judge_span`？**
   - 按第 1.3 节判定必要定位信息。注意分开处理查询参数和片段。
     - 仅省略营销追踪参数（`?utm_source=...`、`?src=pr&el=flags`）或纯展示方式参数（GitHub 文件 `?plain=1`），截取出的基础 URL 仍唯一定位同一目标资源 $\to$ **`judge_span = Y`**；
     - 截断了决定具体项目/PR/报告身份的功能性必要参数——典型如 SonarCloud 通用端点 `https://sonarcloud.io/project/issues`（丢了 `?id=apache_hive&pullRequest=4678&types=BUG` 后变成空白总入口）、TeamCity 构建结果丢了区分故障日志与构建产物的 `?buildTab=log` vs `?buildTab=artifacts`、Prow 测试历史 `https://prow.tidb.net/pr-history` 丢了 `?org=pingcap&repo=tidb&pr=45241`、Shields 动态徽章 `https://img.shields.io/static/v1` 丢了 `?label=...&message=...` $\to$ **`judge_span = N`**（因均为外部网站，后三列仍为 `NA / NA / NA`）。
5. **URL 末尾吞入英文句末标点或 HTML/Markdown 粘连残片**：
   - 如 `...#benchmarks.`（句末句号）、`.../pull/18568###`（下一行 Markdown 标题符）、`.../pull/6604#:`（Text Fragment `#:~:text=` 被腰斩残留 `#:`）、`.../tree/v2.2.3">code</a>`（HTML `<a>` 标签闭合粘连） $\to$ **`judge_span = N`**。
   - 若因此导致本该识别的 PR/Issue/Tag 掉入空 `Object`：则 `judge_type = P`、`judge_entity = P`（保守降级），并在 `corrected_type` / `corrected_target` 填出剥离残片后的真实实体！
   - 若系统虽识别为 `Tag` 但把粘连脏字符一起塞进了主键（如 `T_510607652-v0.14.1.`、`T_75244322-0.29.0.gfm.5">Added`）：这属于给出了受污染的错误主键，`judge_entity = N`！
6. **`/releases/tag/<版本号>` URL 被标为 `Tag` vs `Release`**：
   - **逐版本核实。** 查同仓同版本的发行接口、Git 标签与引用时点，存在历史缺口时执行第 1.1 节。单凭 `/releases/tag/` 路径、网页标题、列表统称或当前接口的 404，都不足以区分两类。
   - **核对时间与下载内容。** 核对标签在引用时是否已存在，并检查其间有无删除、同名重建或改指的证据。提交时间、标签创建事件时间、发行发布时间和引用时间应分别记录，无需相等。网页只显示日期时依原始事件核对时序。仅有创建事件且载荷中没有目标 SHA 时，只能证实当时创建了这个名称的标签，不能据当前指向断言从未改指。
   - **识别自动生成的源码包。** GitHub 可为[普通标签生成 ZIP 与 tar.gz 源码快照](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives#downloading-source-code-archives-from-a-tag)。页面上的 `Assets` 数量及 `Source code (zip)`、`Source code (tar.gz)` 本身不构成 Release 存在或曾被删除的证据。另有发行附件时再查对应的发行对象或历史事件。
   - **只有标签得到实证，原文仅有集合性表述。** 若在相应时点已核实该仓的具体 Tag，标签名、`T_<repo_id>-<tag>` 及归仓正确，且无针对该版本的相反证据，后三维判 `Y / Y / Y`。无需因总标题写有 “release notes” 改判 N 或 U。记录核到的对象与查证范围，避免断言历史上从未存在发行版。
   - **Tag 和 Release 同时成立。** 对含精确版本号的发行链接，若同仓同版本的 Git ref 或历史标签事件可核实，系统断言 Tag 的类型判 Y。核对 `T_<repo_id>-<tag>`，键干净且正确判 Y。若匹配及键都吞入标点或 HTML 残片，边界和主键判 N，类型仍可判 Y，按干净的标签更正 T_ 键。不要为了改成 RE_ 键而将真实标签判错。
   - **单独核对 Release。** 系统断言 Release 时，须确认具体发行对象，按仓号和发行号验证 RE_ 键。仅有标签或发行页路径不能证明存在发行版。若对同一引用另有一条 Release 记录，按各自证据判断，可在备注标明可能重复，重复计数留给独立去重分析。只发现两对象并存不能证明数据集已重复抽取。
   - **证据边界。** “可查”须能从相应仓库和链接中核对精确版本。网页仅返回 HTTP 200、同名异仓、版本不符或查询时才出现的同名新标签，都不能替代该项核验。若当前不可见，按第 1.1 节回查历史。仅在有直接反证时判错误，无法消解的时间或身份冲突留 U，其他已核实维度不受影响。
7. **简写 `#编号`（如 `[#18442]`、`Fixes #90837`、`(#23652) (#23656)`）的 Issue vs PR 真伪核验**：
   - 单看文本往往难以 100% 区分 Issue 与 PR。**标准动作**：直接请求 `https://api.github.com/repos/{owner}/{repo}/issues/{number}`（在 GitHub Issues API 中，若返回 JSON 含有 `"pull_request"` 键则为 **`PullRequest`**，不含 `"pull_request"` 键则为纯 **`Issue`**！）或检查 `https://github.com/{owner}/{repo}/issues/{number}` 是否 302 跳转到 `/pull/{number}`。一查即有 100% 铁证，彻底消灭盲猜！
8. **仓库历史改名、组织迁移或同名重建**：
   - 例如 URL 写旧名 `apache/incubator-iotdb` 或 `apache/arrow-datafusion`，而系统属性字典映射出的 `target_repo_name` 是新名（或反之），只要通过 GitHub API `/repositories/<target_repo_id>` 核实二者指向**同一个永久数字 `repo_id`**，`judge_target_repo` 一律判 **`Y`**（在 `notes` 注明同 ID 改名即可）。
   - 同名却在不同时期有不同数字 ID 时，按第 1.2 节逐一核对事件时点的仓号。仅凭同名、今天的跳转或旧号失效不能判 Y 或 N。
9. **第三方 GitHub 镜像跳转域名（如更新日志生成器常用的 `https://togithub.com/facebook/jest/pull/12316`、`https://togithub.com/Cito`）**：
   - 字面域名为第三方重定向服务 `togithub.com`（非 `github.com` 官方域名），`gh-core` 按外部链接归入 `Object`（`NA / NA / NA`）。此类边界样本请大模型归入独立模式簇（`CL-MIRROR-DOMAIN`）向人类汇报确认，确保全表口径前后 100% 统一。
10. **团队提及 `@org/team`（如 `https://github.com/orgs/FerretDB/teams/core`）与组织讨论区（`/orgs/<org>/discussions`）**：
    - 它们指向组织级团队页或讨论板块，并非单一用户/组织账号主页；若系统误提取组织名赋上了 `Actor`（`A_<org_id>`），属于类型与实体错配，判 `judge_type = N`、`judge_entity = N`、`judge_target_repo = NA`。
11. **同一事件多处字面重复出现（`literal_candidate_count > 1`）**：
    - 例如同一条 CI 评论表格里有 4 行测试失败都列出了同一个 40 位 Commit SHA，或 PR 标题与正文同时写了 `#41411`。需结合 `source_context` 与 `additional_contexts` 一起看：只要各处指向的是同一个客观对象，正常按该对象打分即可。
    - 当完整报告与细节位置的边界不一致，按第 1.3 节逐处核准，再按输出行评分。CI 表格中的 SHA 与详情链接按第 1.4 节分别核查。
12. **PR 文件差异定位链接（`/pull/19155/files#diff-...R364` 或 `/pull/13137#diff-...`）**：
    - 当原文如 `in [tablestreamer.go](https://github.com/.../pull/13137#diff-...)` 旨在定位某次变更中的具体代码文件差异视图时，不在 14 类顶层实体主键内，系统归为 `Object` + 正确 `target_repo` 判 `Y / Y / NA / NA / Y`（放入模式簇供人类复核确认）。

---

## 五、人机协同四级风险分诊与“同模式簇多轮迭代”工作协议

为避免人工盲目大海捞针，AI 预审助手必须为全部 300 条样本输出结构化风险分级（写入 `annotator_<A|B>_triage.json`）：

| 风险等级 | 定义与人机协作动作 |
|---|---|
| **`L1_HIGH`**<br>*(高风险单例 · 逐条拍板)* | 语境存在独特冲突、外部查证尚未解决身份问题、有 U、查询受阻或无法归入通用规则的个例。大模型必须在汇报文档中逐条列出上下文、API 实证结果与正反理由，请人类逐一裁决。 |
| **`L2_PATTERN`**<br>*(中风险模式簇 · 拍板一条批量收敛)* | 属于同一类边界现象的成簇样本（如 `CL-TRAILER-EMAIL`、`CL-QUERY-TRUNC`、`CL-REL-AS-TAG`、`CL-PRR-PLACEHOLDER`、`CL-OBJECT-FALLBACK`、`CL-MIRROR-DOMAIN` 等）。大模型按**“簇”**汇报：每簇展示总条数 + 1~2 条代表样本 + 建议填法；**人类只需对每簇拍板一次，大模型立即自动批量对齐同簇全部样本并重算风险等级！** |
| **`L3_LOW_API`**<br>*(低风险 · API 已实证核验)* | 单看离线文本曾有不确定性（如 `#编号` Issue/PR 区分、`RE_` / `A_` 数字 ID 校验），但**实际查询 GitHub API，HTTP 200 且返回的目标字段直接确认断言**的样本。网页卡片上直接展示 `📡 API 查询实证摘要` + `🔗 真链接`，人类只需随机抽点几条防幻觉即可批量通过。 |
| **`L4_ZERO`**<br>*(零风险 · 完全自明)* | 完整清晰的常规 URL / 标准外链 / 仓内文件路径，字面证据与 Schema 100% 吻合无任何争议，最终在 HTML 核验台快速扫视验收即可。 |

**历史核验的分诊**　同类归档证据可归入 L2 模式簇，逐条验证关键字段后再统一口径。归档文件下载成功或 GraphQL 仅返回 HTTP 200 不满足 L3。风险等级与人工审核状态分开保存，人工确认保留 U 后可结束该条审核，无需为清空队列改判。
