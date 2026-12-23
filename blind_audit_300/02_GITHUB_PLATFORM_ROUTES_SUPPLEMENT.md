# GitHub 平台服务、仓库页面与对象身份核验

CH4 · 冻结版 v2.1 / 全局 V3 · 附页 GHRoutes-01 · 2026-12-21

配合《标注说明书》1.1–1.4 节、第二节“自然 Object”、第四节第 10 项及项目 skill 使用。本文仅说明既有规则的适用条件，所有路径均为通用模板。表格不表示样本中出现了哪些路径。保持原有 14 类、五维判定、风险分级和独立取证要求。

## 1　先看完整链接，再判断命中部分

1. 对照原文、其他候选位置及链接文字，分别保留原始网址、系统实际命中串、系统断言。辨认命中的是整页链接、页内具体对象，还是单独的账号、版本或提交标识。裸的两段字符串不足以证明它是一个仓或平台入口。
2. 核实完整主机名、路径层级、查询参数和片段。下表省略的主机名均为 `github.com`。花括号表示变量，`{o}/{r}` 表示经核实的仓库。不得把任意主机名后的前两段路径自动拼成仓名。服务关键词出现在真实仓名、文件名、分支名中时也不得直接排除。
3. 分开回答两个问题。**链接指向什么对象？这个对象或视图本身有无单一目标仓？** 页面上能跳到的源码仓、组织的其他仓、安装目标仓、评论所在仓、构建用的仓都需要另证。页面上出现一个仓名并不自动建立归属。
4. 按引用时点独立核验。仅用于统计来源、展示外观的参数和决定项目、日志、文件行、具体对象或动态内容的参数应分开处理。边界受损只影响实际丢失信息的维度。完整链接仍可从原文还原时，用它核实语义并单独评估截取边界。

## 2　常见页面及容易混淆的对象

| 网址结构或语境 | 应核对的事实 |
|---|---|
| `/marketplace`、`/marketplace/actions/{slug}`、`/marketplace/{listing}` | 先看是否为市场目录、Action 条目或应用介绍。市场条目可提供源码链接。条目本身、发布者账号、源码仓和某个版本是不同对象。不能把市场路径的前两段当作仓库身份，不能直接改填源码仓。 |
| `/actions/{r}`、`/{o}/{r}/actions`、`/{o}/{r}/actions/runs/{run}/job/{job}` | `actions` 也能处在真实组织名的位置。第一种核实组织和仓。后两种核实仓内 Actions 页面、运行或作业。运行号、作业号不等于提交号。另行出现的工作流 `uses` 值应按其自己的仓、路径和版本语义核验。 |
| `/apps/{slug}` 及其安装页、独立的机器人登录名 | 区分 GitHub App、应用安装、发布者和机器人的账号。应用页面不能直接当作 Actor。确实在提及账号时再核对账号 ID、登录名和账号类型。 |
| `/{login}`、`/orgs/{org}/teams/{team}`、`@{org}/{team}`、`/orgs/{org}/discussions` | 个人或组织账号可对应 Actor。团队和组织讨论板块各自有独立含义。组织讨论可以依托来源仓展示。板块链接不能据此直接填来源仓。若指向一条具体讨论，核实实际对象与归属，勿将讨论编号自动当作 Issue 编号。 |
| `/orgs/{org}/projects/{n}`、`/users/{user}/projects/{n}`、`/sponsors/{login}` | 区分项目看板、赞助页和账号主页。项目可以关联多个仓。仅出现一个仓的卡片或链接不足以证明页面本身有唯一归属。 |
| `/search`、`/explore`、`/topics/{topic}`、`/trending`、`/notifications`、`/settings/…`、`/login`、`/signup` | 识别全站检索、主题、发现、通知、设置和认证入口。搜索范围、回跳参数和搜索结果中的仓库不能直接当作所引页面的目标仓。只使用公开只读信息，不执行登录、授权、安装或其他改变状态的操作。 |
| `/{o}/{r}/issues/new`、`/{o}/{r}/issues`、`/{o}/{r}/pulls`、`/{o}/{r}/network/alerts`、`/{o}/{r}/security/…` | 区分仓内新建表单、列表、告警或安全视图与具体对象。仓内服务视图可以有明确归仓。表单预填的标题或列表筛选条件不能证明已经创建某一 Issue。 |
| `/{o}/{r}/blob/{ref}/{path}`、`/{o}/{r}/tree/…`、`/{o}/{r}/compare/…` | 文件、目录和差异视图可归仓。路径里的提交或版本不自动成为完整链接的目标。分支名和标签名可含斜线，先核对完整 ref 和剩余路径。跨仓比较另查两端及本次所指。 |
| `/{o}/{r}/issues/{n}`、`/{o}/{r}/pull/{n}`、`/{o}/{r}/wiki/…`、`/{o}/{r}/releases/tag/{tag}` | 具体实体优先辨认。核实议题或 PR、评论与评审锚点。Wiki 按仓级 Gollum 键。分别核实 Tag 和正式 Release，源码压缩包、页面标题和链接路径均不能单独证明正式发行。 |
| `gist.github.com`、`api.github.com`、`docs.github.com`、`raw.githubusercontent.com`、`*.github.io` | 分别核对 Gist、API 资源、文档、原始文件、站点的实际含义。Gist 有独立键且无单一归仓。API 可直接标识具体实体。托管域名本身不证明某个仓号或实体类型。 |

这是一份核验索引，不能用作穷举黑名单。GitHub Enterprise Server 管理员能查询本实例的[保留用户名](https://docs.github.com/en/enterprise-server@3.22/admin/managing-accounts-and-repositories/managing-users-in-your-enterprise/about-reserved-usernames-for-github-enterprise-server)。[REST OpenAPI 描述](https://docs.github.com/en/rest/about-the-rest-api/about-the-openapi-description-for-the-rest-api)覆盖 API。两者均不能代替 GitHub.com 网页路由的逐项核实。

## 3　按维度评价系统断言

前两维沿用说明书。真实服务链接也可以成立。若引用维为 N，执行后四维 NA 短路。以下仅讨论已经成立的引用。

- **类型和主键**　已确认页面在 14 类之外时，合理的 Object 和空主键各记 NA。若误断言某个具体类型或键，对有冲突的断言分别记 N。对能确认的具体实体，缺失、降级或占位按 P 处理，正确具体断言按 Y 处理。
- **目标仓**　无单一归仓且系统也未填仓时记 NA。若把平台服务路径明确写成仓名，即使仓号留空，归仓仍为 N。撤销虚构仓时，在分诊中记 `"corrected_repo": {"target_repo_name": "", "target_repo_id": ""}` 并在 `notes` 说明，保持输入证据原样。不要用发布者、源码仓或源事件仓替补。
- **有仓的视图**　即使类型和键都不适用，归仓仍独立评分。仓号及历史身份正确记 Y，已证归属但系统保守未归仓记 P，具体归错记 N。无法排除多解时，只给缺证维度 U 并记录原因。证据不足与客观无归属应分开。

## 4　未列出的路径如何核验

1. 查公开页面的标题、面包屑、最终地址和重定向链，结合官方功能文档判断是平台、组织、账号、仓库、资源或具体实体。登录墙、权限不足、跳回首页和 HTTP 200 都不能单独定性。只查询公开对象，不发送敏感参数，不向外站转发凭据。
2. 对有合理依据的候选仓，交叉核对 `GET /repos/{owner}/{repo}` 与 `GET /repositories/{id}` 的 `id`、`full_name`、`created_at` 和重定向。核实候选账号时查 `/users/{login}` 和 `/user/{id}`。同名、改名、转移、重建及跨仓可达按手册查事件时点。CI 提交另按 1.4 节核对受测对象和当时 PR 头仓。
3. 对具体编号查对象字段、父对象和时间。Issue 与 PR 共用编号，可用议题响应的 `pull_request` 字段辨别。需要精确定位评论或评审时保留锚点。App、工作流、团队等服务即使有 API 数字 ID，也不能直接套用 14 类的相似键。
4. 记录真实请求、失败、重试与反证。403 或 429 先查权限、配额及限速。404、422 或 GraphQL 空值不能单独排除历史存在。必要时按手册 1.1 节查公开历史事件，仍证据不足时注明范围和缺失字段。未见过的路径可记录主机、脱敏模板、页面作用、是否有单一仓、时间和证据来源，留待复核。
5. 记录本附页版本及采用时间。对已审和未审的相关项按同一规则独立检查。保留修改前后的判断和依据。若遇到必须新增判定口径才能解决的问题，单列待核，不自行变更冻结标准。

### 官方资料索引

- [Marketplace 发布 Action](https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace) · [仓内工作流运行](https://docs.github.com/en/rest/actions/workflow-runs) · [GitHub App 公开页面](https://docs.github.com/en/apps/sharing-github-apps/sharing-your-github-app) · [App 与 Bot 对象](https://docs.github.com/en/graphql/reference/apps)
- [团队](https://docs.github.com/en/rest/teams/teams) · [组织讨论与来源仓](https://docs.github.com/en/organizations/managing-organization-settings/enabling-or-disabling-github-discussions-for-an-organization) · [项目](https://docs.github.com/en/rest/projects/projects)
- [创建议题](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue) · [Issue 与 PR 的编号](https://docs.github.com/en/rest/issues/issues) · [比较提交](https://docs.github.com/en/pull-requests/how-tos/commit-changes/comparing-commits) · [文件永久链接](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files) · [REST 排错](https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api)
