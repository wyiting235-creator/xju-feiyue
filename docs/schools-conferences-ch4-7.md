# 四、系统需求分析

## 1．引言

本章针对“导师/院校库 + CCF 会议截稿”模块进行需求分析。该模块是新疆大学飞跃手册中面向升学、科研和论文投稿场景的外部信息服务模块，覆盖 `/schools` 与 `/conferences` 两个业务域。其中，`/schools` 负责导师检索、学校分组、筛选排序和导师详情抽屉；`/conferences` 负责 CCF 会议清单、截稿状态展示、领域筛选和时间轴视图。

本模块的设计目标是把原本分散在学校官网、导师主页、招生公告、CCF 会议官网和第三方截稿日网站中的信息，整理为可查询、可更新、可审计的数据快照。与笔记、资料、用户、班级等主业务不同，本模块的数据主要来自外部管线和爬虫，不由普通用户在业务页面中直接编辑。因此，本章重点分析匿名访客、外部系统和管理员三类参与者围绕“检索、浏览、自动更新、手动维护”形成的需求边界。

本章涉及的术语说明如下。CCF 指 China Computer Federation（中国计算机学会），CCF 会议指 CCF 推荐国际学术会议目录中的计算机学术会议；FTS5 指 SQLite 的全文检索模块；DDG 指 DuckDuckGo 检索服务；DeepSeek 指项目接入的大语言模型服务；只读库指以 SQLite 快照方式挂载、业务接口不写入的 `schools.sqlite` 与 `conferences.sqlite`。

## 2．任务概述

### 2.1 目标

本模块建设目标如下。

（1）为匿名访客提供免登录的导师、院校和会议浏览能力。访客可在 `/schools` 页面按学校、院系、职称、招生状态、风评标签等条件筛选导师，也可输入中文、完整拼音或首字母进行模糊检索；访客可在 `/conferences` 页面按领域、CCF 等级和截稿状态浏览会议清单，并切换到时间轴视图查看近期截稿安排。

（2）为外部系统提供自动更新路径。导师数据由 `supervisor-claw` 或 seed 管线整理后导出为 `schools.sqlite`；会议数据由 seed 管线初始化，并由会议爬虫以 ccfddl 为主源、DDG 检索和 DeepSeek 抽取为降级手段更新为 `conferences.sqlite`。

（3）为管理员提供数据维护入口。管理员可通过管理接口触发导师库或会议库重新加载，在必要时手动触发会议重爬，维护外部数据快照状态，解决自动任务滞后、数据文件替换和紧急更新问题。

（4）隔离外部数据与主业务库。导师库和会议库不进入 SQLAlchemy ORM 主业务库，也不由 Alembic 管理迁移；后端通过独立只读引擎挂载 SQLite 快照，保证普通业务写入无法误改外部数据。

## 3．具体需求分析

### 3.1 系统流程图

本模块整体流程可以概括为“爬取 → 抽取 → 入库 → 只读查询”。外部系统首先从学校官网、导师主页、ccfddl、会议官网、DDG 搜索结果和 DeepSeek 抽取结果中获得原始信息；随后将原始网页、YAML 数据或候选页面标准化为导师、学校、招生名额、评价、会议截稿和爬取状态等结构化记录；最后生成 `schools.sqlite`、`conferences.sqlite` 及对应 `manifest.json`。业务后端只以只读方式加载快照，前端通过 HTTP GET 查询并展示结果。功能级数据流如图4-1所示。

![会议导师-DFD图-业务数据的流向逻辑](../drawio/会议导师-DFD图-业务数据的流向逻辑.png)

图4-1　导师/院校库与 CCF 会议截稿模块功能级 DFD

图4-1中，P1 表示采集与爬取过程，P2 表示信息抽取与标准化过程，P3 表示快照入库与清单文件生成过程，P4 表示后端只读查询服务，P5 表示前端展示与交互。匿名访客只与前端和只读查询服务交互，不直接接触爬虫和数据库文件；外部系统负责数据生产；管理员负责触发重载或重爬。该流程使数据更新和用户查询解耦，避免用户访问期间出现半写入状态。

### 3.2 数据流图及用例模型

本模块共有三类参与者：匿名访客、外部系统和管理员。匿名访客无需登录即可检索和浏览导师、院校及会议信息；外部系统负责自动爬取和导出数据；管理员负责手动触发重爬、重载数据和维护数据状态。模块用例关系如图4-2所示。

![会议导师-用例图-用户及其详细功能](../drawio/会议导师-用例图-用户及其详细功能.png)

图4-2　导师/院校库与 CCF 会议截稿模块用例图

本模块用例清单如表4-1所示。

表4-1　导师/院校库与 CCF 会议截稿模块用例清单

| 编号 | 用例名称 | 主要参与者 | 简要说明 |
|---|---|---|---|
| UC-SC-01 | 检索导师 | 匿名访客 | 访客输入中文、完整拼音、首字母或关键词，系统返回匹配导师列表。 |
| UC-SC-02 | 按条件筛选导师 | 匿名访客 | 按学校、院系、职称、招生状态、风评标签、邮箱和摘要状态筛选导师。 |
| UC-SC-03 | 查看导师详情抽屉 | 匿名访客 | 访客点击导师行，查看基础信息、院系任职、招生名额、评价和调研轨迹。 |
| UC-SC-04 | 浏览会议清单 | 匿名访客 | 访客查看 CCF 会议列表，按领域、等级和截稿状态筛选。 |
| UC-SC-05 | 查看会议时间轴 | 匿名访客 | 访客切换时间轴视图，按截稿时间查看未来会议安排。 |
| UC-SC-06 | 自动更新会议截稿 | 外部系统 | 爬虫按状态选择到期会议，优先从 ccfddl 更新，失败后依次降级到 DDG 和 DeepSeek。 |
| UC-SC-07 | 手动触发重爬或重载 | 管理员 | 管理员调用管理接口触发只读库重载或会议爬虫执行。 |

两个核心用例的叙述如下。

表4-2　用例叙述：拼音模糊搜索导师

| 项 | 内容 |
|---|---|
| 用例名称 | 拼音模糊搜索导师 |
| 主要参与者 | 匿名访客 |
| 前置条件 | `schools.sqlite` 已挂载，`advisor` 表和 `advisor_fts` 全文索引可查询；后端可根据导师中文姓名构建内存拼音索引。 |
| 触发事件 | 访客在 `/schools` 搜索框输入中文、完整拼音、拼音片段或姓名首字母。 |
| 基本流程 | 1. 前端向 `/schools/list` 提交 `q`、学校、院系、职称等查询参数；2. 后端判断关键词是否包含拉丁字母；3. 对所有非空关键词构造 FTS5 MATCH 条件；4. 对导师姓名、英文名、研究方向和摘要构造 LIKE 子串条件；5. 对包含拉丁字母的关键词调用拼音索引匹配完整拼音和首字母；6. 将 FTS5、LIKE 和拼音命中的导师编号按 OR 合并；7. 叠加学校、院系、职称、招生、风评等筛选；8. 按排序规则分页返回导师列表。 |
| 备选流程 | 若关键词包含 FTS5 特殊字符，先去除或转义特殊语法再查询；若关键词为纯中文，则跳过拼音索引；若拼音索引尚未缓存，则按当前 SQLite 修改时间重建索引。 |
| 后置条件 | 前端显示匹配导师列表，访客可继续打开详情抽屉。 |
| 异常处理 | `schools.sqlite` 缺失时返回 503，前端提示导师数据未就绪；导师编号不存在时详情接口返回 404。 |

表4-3　用例叙述：会议自动更新

| 项 | 内容 |
|---|---|
| 用例名称 | 会议自动更新 |
| 主要参与者 | 外部系统 |
| 辅助参与者 | 管理员 |
| 前置条件 | `conferences.sqlite` 已存在，会议记录包含 `crawl_state`、`last_checked_at`、`next_check_at`、`target_year` 等字段；DeepSeek API 配置可用。 |
| 触发事件 | 定时任务到达 `next_check_at`，或管理员调用 `/admin/conferences/crawl` 手动触发。 |
| 基本流程 | 1. 爬虫读取 `crawl_state != closed` 且到期的会议；2. 拉取 ccfddl 的 `allconf.yml` 和 `allacc.yml`；3. 若会议简称匹配成功，则提取 deadline、会期、地点、主页和录取率；4. 若 ccfddl 未匹配，则优先抓取已有 homepage；5. homepage 不可用时通过 DDG 搜索 CFP 和 deadline 页面；6. 页面文本不足或需结构化抽取时调用 DeepSeek 返回 JSON；7. 校验日期和置信度，推导新 `crawl_state`；8. 写入临时 SQLite，提交后原子替换正式文件并更新 `manifest.json`。 |
| 备选流程 | ccfddl 拉取失败时跳过主源直接进入降级流程；DDG 无结果时让 DeepSeek 基于有限上下文返回 `found=false`；抽取失败时仅更新 `last_checked_at` 和下一次检查时间，不覆盖旧 deadline。 |
| 后置条件 | 会议记录更新为未公布、已公布或已截止；后端只读引擎在下一次请求或管理员重载后读取新快照。 |
| 异常处理 | 已截止状态为终态，`next_check_at` 为空，不再进入自动抓取队列；DeepSeek 未配置时管理接口返回 503。 |

### 3.3 数据字典

本模块核心数据项如表4-4所示。

表4-4　导师/院校库与 CCF 会议截稿模块数据字典

| 数据项 | 类型 | 来源 | 含义 | 主要使用位置 |
|---|---|---|---|---|
| `school.code` | 字符串 | `schools.sqlite` | 学校唯一编码，如 `pku`、`sjtu`。 | 学校分组、筛选、导师列表展示。 |
| `department.code` | 字符串 | `schools.sqlite` | 学院或研究机构编码。 | 院系筛选、导师详情任职列表。 |
| `advisor.id` | 整数 | `schools.sqlite` | 导师唯一编号。 | 列表分页、详情抽屉、多表关联。 |
| `advisor.name_cn` | 字符串 | `schools.sqlite` | 导师中文姓名。 | 中文检索、拼音索引、详情展示。 |
| `advisor_fts` | FTS5 虚表 | `schools.sqlite` | 导师检索全文索引。 | 关键词全文检索。 |
| `quota` | 表记录 | `schools.sqlite` | 招生名额、年份、学位类型和来源文本。 | 详情抽屉招生信息展示。 |
| `evaluation` | 表记录 | `schools.sqlite` | 外部评价、来源、评分和发布时间。 | 详情抽屉评价信息展示。 |
| `trace` | 表记录 | `schools.sqlite` | 导师信息采集和变更轨迹。 | 详情抽屉调研轨迹展示。 |
| `conference.id` | 字符串 | `conferences.sqlite` | 会议唯一编号。 | 会议列表、状态更新。 |
| `conference.deadline` | 日期或空值 | seed 管线、ccfddl、DDG、DeepSeek | 投稿截止日期。 | 截稿状态、时间轴排序。 |
| `conference.crawl_state` | 枚举 | 会议爬虫 | 未公布、已公布、已截止三种爬取状态。 | 自动抓取调度和终态判断。 |
| `manifest.json` | JSON 文件 | 外部管线 | 快照版本、哈希、导出时间和记录计数。 | 后端元信息返回、同步校验。 |

## 4．支持信息

### 4.1 运行环境

本模块运行在飞跃手册统一的前后端分离环境中。前端为 React 18 和 Vite 构建的单页应用，业务入口为 `/schools` 和 `/conferences`；后端为 FastAPI 服务，提供 `/schools/meta`、`/schools/list`、`/schools/{advisor_id}`、`/conferences/list` 及对应管理接口。生产环境由 nginx 反向代理到后端服务，数据文件位于后端数据目录下的 `schools/` 与 `conferences/` 命名空间。

### 4.2 支持软件

本模块使用的软件包括：FastAPI、SQLAlchemy asyncio、aiosqlite、SQLite FTS5、Pydantic v2、pypinyin、httpx、PyYAML、ddgs、OpenAI 兼容 SDK、React、TanStack Query 和 TypeScript。SQLite FTS5 用于导师全文检索；pypinyin 用于基于中文姓名构建完整拼音和首字母索引；httpx、PyYAML、ddgs 和 DeepSeek 用于会议爬虫的主源拉取和降级抽取。

### 4.3 接口（外部，内部）

外部接口包括四类。第一类为 `supervisor-claw` 或 seed 管线导出的 `schools.sqlite` 和 `manifest.json`，该接口以文件快照方式提供导师、学校、院系、招生、评价和轨迹数据。第二类为 seed 管线和会议爬虫产出的 `conferences.sqlite` 和 `manifest.json`，用于会议清单和截稿信息。第三类为 ccfddl 的 `allconf.yml` 与 `allacc.yml`，作为会议截稿和录取率的优先来源。第四类为 DDG 检索和 DeepSeek 抽取接口，用于 ccfddl 未覆盖或页面信息不充分时的降级。

内部接口包括 `/schools/meta`、`/schools/list`、`/schools/{advisor_id}`、`/conferences/list`、`/admin/schools/reload`、`/admin/conferences/reload` 和 `/admin/conferences/crawl`。其中 GET 查询接口面向匿名访客开放，管理接口要求管理员权限。

### 4.4 控制

本模块的控制点主要包括：只读引擎控制、检索条件控制、爬虫状态控制和管理员权限控制。只读引擎通过 SQLite URI `mode=ro&immutable=1` 打开文件，并在连接层设置 `PRAGMA query_only = ON`，防止业务代码误写只读库；检索条件在服务端统一构造绑定参数，避免空列表和 FTS5 特殊字符导致查询异常；会议爬虫通过 `crawl_state` 与 `next_check_at` 控制抓取频率；管理员接口复用系统管理权限校验，非管理员不得触发重载和重爬。

### 4.5 需求注释

本模块不承担导师信息和会议数据的人工编辑功能，也不把外部快照并入主业务库。导师与会议数据的准确性取决于外部来源、爬虫抽取质量和人工复核结果，因此页面应避免将外部数据表达为官方最终结论。会议截稿日期涉及时区、延期和多轮截稿，仍需在页面中保留来源链接供用户自行核对。

## 5．需求分析总结

综上，本模块需求具有“外部数据生产、内部只读服务、前端免登录查询、管理员可维护”的特点。匿名访客关注检索命中率、筛选效率和浏览体验；外部系统关注自动化更新和失败降级；管理员关注重载、重爬和异常状态维护。后续概要设计应围绕独立只读库、外部数据模型、只读引擎、爬虫状态机和接口边界展开。

# 五、系统概要设计

## 1．引言

本章在需求分析基础上，对导师/院校库与 CCF 会议截稿模块进行概要设计。概要设计重点说明模块边界、数据存储方式、软件结构、外部接口、运行控制和数据库设计。本模块采用纵向切分方式，由模块负责人负责从需求、设计、实现到测试的完整生命周期；与其他模块的主要边界是：本模块只提供外部数据查询和管理重载，不参与笔记、资料、班级和用户主业务写入。

## 2．总体设计

### 2.1 需求规定

本模块应满足以下需求规定。

（1）`/schools` 页面应支持学校分组、导师列表、筛选排序、拼音和中文模糊检索，以及导师详情抽屉。

（2）`/conferences` 页面应支持 CCF 会议清单、领域筛选、等级筛选、截稿状态筛选、录取率展示和时间轴视图。

（3）导师库和会议库使用独立只读 SQLite 快照：`schools.sqlite` 与 `conferences.sqlite`。这两个数据库不是 SQLAlchemy ORM 主业务库，不由 Alembic 管理迁移，不接收业务页面写入。

（4）`supervisor-claw`、seed 管线和会议爬虫负责产出数据文件，本模块只负责只读挂载、查询、展示和管理重载。

### 2.2 运行环境

后端运行环境为 Python 3.11、FastAPI、SQLAlchemy asyncio 和 aiosqlite；前端运行环境为 React 18、TypeScript、Vite 和 TanStack Query。导师库与会议库放置在后端数据目录下，由只读引擎通过文件路径加载。生产部署中，外部管线通过同步机制替换 SQLite 快照，后端在文件修改时间变化后重新创建只读引擎，实现热加载。

### 2.3 基本设计概念和处理流程

本模块采用“外部生产者 + 只读快照 + 查询胶水层 + 前端展示”的设计。外部生产者包括 `supervisor-claw`、seed 管线和会议爬虫；只读快照为 `schools.sqlite` 与 `conferences.sqlite`；查询胶水层由 `SchoolsEngineHolder`、`ConferencesEngineHolder`、`SchoolsQueryService` 和 `ConferencesQueryService` 组成；前端展示由 `SchoolsPage`、`AdvisorTable`、`AdvisorDrawer`、`ConferencesPage`、`ConfTable` 和 `TimelineView` 等组件组成。

处理流程如下。导师数据由 `supervisor-claw` 导出，后端以只读引擎挂载，在 `/schools/list` 中执行 SQL 过滤、FTS5、LIKE 和拼音索引匹配，在 `/schools/{advisor_id}` 中多表联合加载详情。会议数据由 seed 管线初始化，再由会议爬虫更新动态字段；前端通过 `/conferences/list` 一次性读取会议列表，并在浏览器中完成筛选、分类和时间轴展示。

### 2.4 软件结构设计

模块软件结构按前端、路由、服务、只读引擎和外部数据五层组织，如表5-1所示。

表5-1　软件结构分层说明

| 层次 | 主要组成 | 职责 |
|---|---|---|
| 前端页面层 | `SchoolsPage`、`ConferencesPage`、`AdvisorDrawer`、`TimelineView` | 接收用户输入，展示导师表格、详情抽屉、会议清单和时间轴。 |
| API 路由层 | `routes/schools.py`、`routes/conferences.py` | 暴露查询接口和管理员接口，处理 503、404、权限等 HTTP 语义。 |
| 查询服务层 | `schools_query.py`、`schools_pinyin.py`、`conferences_query.py` | 构造 SQL、拼音索引、全文检索、分页、排序和详情装配。 |
| 只读引擎层 | `schools_engine.py`、`conferences_engine.py` | 以只读模式打开 SQLite，缓存 manifest，按 mtime 热加载。 |
| 外部生产层 | `supervisor-claw`、seed 管线、会议爬虫 | 生成或更新 SQLite 快照，不由普通业务接口直接调用写入。 |

### 2.5 功能需求与程序的关系

功能需求与程序模块的对应关系如表5-2所示。

表5-2　功能需求与程序模块关系

| 功能需求 | 前端模块 | 后端路由 | 服务/数据模块 |
|---|---|---|---|
| 导师学校分组与元信息 | `SchoolsPage`、`SchoolChips` | `GET /schools/meta` | `query_schools_meta`、`schools.sqlite` |
| 导师融合检索与筛选 | `AdvisorTable`、`FilterBar` | `GET /schools/list` | `query_advisor_rows`、`PinyinIndex`、`advisor_fts` |
| 导师详情抽屉 | `AdvisorDrawer`、`OverviewTab`、`EvaluationTab`、`TraceTab` | `GET /schools/{advisor_id}` | `query_advisor_detail`、`quota`、`evaluation`、`trace` |
| 会议清单展示 | `ConferencesPage`、`ConfTable` | `GET /conferences/list` | `list_conferences`、`conferences.sqlite` |
| 会议时间轴 | `TimelineView` | `GET /conferences/list` | 前端按 `deadline` 分类和排序 |
| 管理员重载导师库 | 管理后台 | `POST /admin/schools/reload` | `SchoolsEngineHolder.force_reload` |
| 管理员重载或重爬会议 | 管理后台 | `POST /admin/conferences/reload`、`POST /admin/conferences/crawl` | `ConferencesEngineHolder.force_reload`、`crawl_sync` |

### 2.6 人工处理过程

本模块仍保留必要的人工处理过程。第一，外部数据源变更或导出 schema 升级时，需要人工检查 `schools.sqlite` 与 `conferences.sqlite` 的字段契约是否与后端 schema 一致。第二，会议截稿日期涉及时区、延期和多轮截稿，自动爬虫结果需要抽样复核。第三，`manifest.json` 中的哈希、记录数和导出时间应在发布前检查，避免旧数据或半成品快照被部署。

## 3．接口设计

### 3.1 用户接口

`/schools` 用户接口包括学校分组 Tab、搜索框、筛选栏、导师表格和详情抽屉。搜索框允许中文、拼音、首字母和关键词混合输入；筛选栏提供学校、院系、职称、招生状态、风评和是否有邮箱等条件；详情抽屉按概览、招生、评价和轨迹展示关联数据。

`/conferences` 用户接口包括领域 Tab、筛选栏、表格视图和时间轴视图。会议表格展示简称、全称、领域、CCF 等级、截稿日期、地点、会期、录取率和来源链接；时间轴视图按未来截止时间排列，帮助用户识别近期投稿窗口。

### 3.2 外部接口

外部接口如表5-3所示。

表5-3　外部接口说明

| 外部接口 | 数据方向 | 数据内容 | 处理方式 |
|---|---|---|---|
| `supervisor-claw` 导出 | 外部到本模块 | 学校、院系、导师、招生、评价、轨迹、manifest | 生成 `schools.sqlite` 后由只读引擎挂载。 |
| seed 管线 | 外部到本模块 | CCF 会议基础清单、静态字段、初始动态字段 | 生成 `conferences.sqlite` 和前端种子数据。 |
| ccfddl 数据源 | 外部到爬虫 | `allconf.yml`、`allacc.yml` | 作为会议截稿和录取率的优先来源。 |
| DDG 检索 | 外部到爬虫 | CFP 页面标题、摘要、URL 和网页正文 | ccfddl 未命中时搜索候选页面。 |
| DeepSeek 抽取 | 外部到爬虫 | 结构化 JSON：deadline、会期、地点、置信度等 | 页面文本不足或需结构化时用于辅助抽取或兜底判断。 |

### 3.3 内部接口

内部接口包括前端与后端之间的 HTTP JSON 接口，以及后端服务层与只读 SQLite 之间的 SQL 接口。`/schools` 域采用 snake_case 线格式，与 `supervisor-claw` 导出字段和前端现有类型保持一致；`/conferences` 域同样以 snake_case 返回会议字段。管理接口由 `require_admin` 保护，避免普通用户触发重爬或频繁重载。

## 4．运行设计

### 4.1 运行模块组合

导师查询运行组合为：前端 `SchoolsPage` 提交参数，`routes/schools.py` 解析查询条件，`SchoolsEngineHolder` 获取只读会话，`schools_query.py` 执行 SQL 与拼音匹配，`schools_overlay.py` 补充用户侧扩展字段，最后返回导师列表或详情。

会议查询运行组合为：前端 `ConferencesPage` 请求 `/conferences/list`，`ConferencesEngineHolder` 获取只读会话，`conferences_query.py` 查询全量会议记录，前端再根据领域、等级和状态完成展示。会议更新运行组合为：管理员或定时任务触发 `crawl_sync`，爬虫在临时 SQLite 中更新数据，提交后原子替换正式文件，随后通过重载或下一次请求加载新快照。

### 4.2 运行控制

运行控制包括四项。第一，文件缺失控制：若 `schools.sqlite` 或 `conferences.sqlite` 不存在，查询接口返回 503，不影响系统其他模块。第二，热加载控制：只读引擎记录 SQLite 文件修改时间，文件替换后重建引擎并重新读取 manifest。第三，爬虫调度控制：未公布会议 1 天检查一次，已公布会议 5 天复核一次，已截止会议不再自动抓取。第四，管理员控制：只有管理员可触发重载和重爬。

## 5．系统数据库设计

### 5.1 概念结构设计（E-R 图）

本模块外部数据模型如图5-1所示。导师域主要包括 `school`、`department`、`advisor`、`quota`、`evaluation`、`trace` 等实体；会议域主要包括 `conference` 与会议截止时间线实体，图中以 `conf_timeline` 表示会议 deadline 相关记录，可视为 `conference_deadline` 的概念化表达。

![会议导师-E-R图-数据库模型](../drawio/会议导师-E-R图-数据库模型.png)

图5-1　导师/院校库与 CCF 会议截稿模块外部数据模型 E-R 图

### 5.2 逻辑结构设计

本模块逻辑表结构说明如表5-4所示。

表5-4　只读库逻辑结构说明

| 数据库 | 表或结构 | 关键字段 | 说明 |
|---|---|---|---|
| `schools.sqlite` | `school` | `code`、`name_cn`、`name_en` | 学校基础信息。 |
| `schools.sqlite` | `department` | `school_code`、`code`、`name_cn` | 学校下属院系或研究机构。 |
| `schools.sqlite` | `advisor` | `id`、`school_code`、`name_cn`、`title`、`research_interests` | 导师基础信息和检索主体。 |
| `schools.sqlite` | `appointment` | `advisor_id`、`school_code`、`dept_code` | 导师与院系的多对多任职关系。 |
| `schools.sqlite` | `quota` | `advisor_id`、`year`、`degree`、`count` | 招生名额及来源文本。 |
| `schools.sqlite` | `evaluation` | `advisor_id`、`source`、`content`、`rating` | 外部评价证据。 |
| `schools.sqlite` | `trace` | `advisor_id`、`step_idx`、`kind`、`detail` | 信息采集、抽取和变更轨迹。 |
| `schools.sqlite` | `advisor_fts` | `rowid`、全文列 | FTS5 全文检索虚表。 |
| `conferences.sqlite` | `conferences` | `id`、`abbr`、`name_full`、`field`、`tier`、`deadline`、`crawl_state` | CCF 会议静态信息、动态截稿信息和爬取状态。 |

### 5.3 物理结构设计

物理上，本模块不把导师和会议数据写入主业务库。`schools.sqlite` 与 `conferences.sqlite` 分别放置在后端数据目录中，配套 `manifest.json` 记录 schema 版本、导出时间、SQLite 文件哈希和记录计数。后端连接字符串使用 `sqlite+aiosqlite:///file:<path>?mode=ro&immutable=1&uri=true`，并在连接建立时执行 `PRAGMA query_only = ON`。该设计同时提供内核级只读保护和连接级只读保护，防止业务接口产生 `INSERT`、`UPDATE` 或 `DELETE`。

## 6．系统出错处理设计

### 6.1 出错信息

本模块主要出错信息如表5-5所示。

表5-5　模块出错信息与处理

| 场景 | 接口表现 | 用户或管理员提示 | 处理方式 |
|---|---|---|---|
| `schools.sqlite` 缺失 | `/schools/*` 返回 503 | 导师数据未就绪 | 检查数据同步和 `manifest.json`。 |
| `conferences.sqlite` 缺失 | `/conferences/list` 返回 503 | 会议数据未就绪 | 检查 seed 或会议同步产物。 |
| 导师编号不存在 | `/schools/{advisor_id}` 返回 404 | 导师不存在或已不在快照中 | 前端关闭抽屉或提示刷新列表。 |
| DeepSeek 未配置 | `/admin/conferences/crawl` 返回 503 | AI 抽取服务未配置 | 管理员补充 API 配置或仅执行 reload。 |
| ccfddl 或 DDG 访问失败 | 爬虫不直接暴露 5xx 给访客 | 自动进入降级或等待下次抓取 | 更新 `last_checked_at` 和 `next_check_at`。 |

### 6.2 补救措施

补救措施包括：第一，外部数据文件缺失时，不阻塞系统启动，只让对应查询接口返回 503，避免影响笔记、资料和鉴权等其他模块；第二，爬虫更新在临时 SQLite 文件中进行，完成后原子替换正式文件，避免查询读到半写入文件；第三，会议抽取失败时不覆盖旧 deadline，仅更新检查时间和下次检查时间；第四，已截止会议设置为终态，不再进入自动抓取队列；第五，管理员可手动触发 reload 或 crawl，处理自动任务滞后和数据文件替换后的加载问题。

# 六、系统详细设计

## 1．引言

本章对导师/院校库与 CCF 会议截稿模块进行详细设计，重点描述后端只读引擎、导师融合搜索、会议三级降级抓取、导师详情多表装配、状态机和活动流程。详细设计以当前项目代码为依据，对应后端目录 `backend/app/db`、`backend/app/services`、`backend/app/routes` 和前端目录 `frontend/src/features/schools`、`frontend/src/features/conferences`。

## 2．程序系统的结构

本模块程序结构如图6-1所示。

![会议导师-类图-后端代码结构](../drawio/会议导师-类图-后端代码结构.png)

图6-1　导师/院校库与 CCF 会议截稿模块数据模型与后端类图

图6-1中，`SchoolsPage` 与 `ConferencesPage` 是前端页面入口；`SchoolsRoute` 和 `ConferencesRoute` 负责 HTTP 接口；`SchoolsEngineHolder` 和 `ConferencesEngineHolder` 负责只读 SQLite 生命周期；`SchoolsQueryService` 与 `ConferencesQueryService` 负责查询；`ConferencesCrawler` 负责会议截稿自动更新。`ReadOnlySQLite` 表示外部生成的 `schools.sqlite` 和 `conferences.sqlite`，它们不属于主业务 ORM 模型。

## 3．设计说明

### 3.1 只读 SQLite 引擎

只读引擎由 `SchoolsEngineHolder` 与 `ConferencesEngineHolder` 实现。二者均保存数据目录、SQLite 文件路径、manifest 路径、当前异步引擎、文件修改时间和互斥锁。每次请求前，holder 检查 SQLite 文件是否存在及修改时间是否变化；若文件变化，则释放旧引擎，创建新引擎并重新加载 manifest。

只读保护分为两层。第一层是在 SQLite URI 中设置 `mode=ro&immutable=1`，从连接层阻止写入，并避免生成 WAL 或 SHM 辅助文件。第二层是在连接建立时设置 `PRAGMA query_only = ON`，即使未来有 ORM 或 SQL 代码误发写语句，也会被 SQLite 拒绝。

### 3.2 导师融合搜索

导师检索由 `query_advisor_rows` 负责，核心是将拼音、FTS5 和 LIKE 三路匹配按 OR 合并，再与筛选条件按 AND 组合。其顺序图如图6-2所示。

![会议导师-顺序图1-三路 OR 并发搜索的时间序列](../drawio/会议导师-顺序图1-三路 OR 并发搜索的时间序列.png)

图6-2　导师融合搜索顺序图

导师融合搜索包含以下步骤。

（1）接收前端传入的 `q`、学校、院系、职称、招生状态、风评标签、分页和排序参数。

（2）若 `q` 包含拉丁字母，则通过 `PinyinIndex` 在内存中匹配导师姓名完整拼音和首字母。该索引以 SQLite 文件修改时间为缓存键，文件更新后自动重建。

（3）对 `q` 构造 FTS5 查询。由于 FTS5 含有 AND、OR、NOT、NEAR、引号、括号等语法字符，服务端先剔除或转义特殊字符，再将 token 包裹为短语，避免查询语法被用户输入破坏。

（4）对 `advisor.name_cn`、`advisor.name_en`、`advisor.research_interests` 和 `advisor.enriched_summary` 构造 LIKE 子串条件，用于补足 FTS5 对中文子串的不足。例如“学习”应能命中“机器学习”。

（5）将 FTS5、LIKE 和拼音 id 集合按 OR 合并，再与学校、院系、职称、招生、风评等条件按 AND 合并，最终返回分页结果。

### 3.3 会议自动更新三级降级

会议自动更新由 `crawl_sync` 实现。爬虫优先使用 ccfddl 的 YAML 数据，若无法匹配会议简称或无法获得有效字段，则降级到 homepage、DDG 检索和 DeepSeek 抽取。其顺序如图6-3所示。

![会议导师-顺序图2-三级降级抓取的容错过程](../drawio/会议导师-顺序图2-三级降级抓取的容错过程.png)

图6-3　会议自动更新三级降级顺序图

会议更新流程如下。

（1）读取 `crawl_state != 'closed'`、`next_check_at <= now` 的待检查会议；管理员触发 full scan 时可全量扫描。

（2）拉取 ccfddl 的 `allconf.yml` 和 `allacc.yml`，按会议简称构建索引，并通过别名表处理 `S&P`、`USENIX-SECURITY`、`ACM MM` 等常见简称差异。

（3）若 ccfddl 命中，则提取投稿截止日期、会期、地点、主页、摘要截止说明和录取率，置信度设为较高值。

（4）若 ccfddl 未命中，先抓取会议已有 homepage；homepage 不可用时使用 DDG 搜索会议 CFP 和 deadline 页面；得到页面文本后调用 DeepSeek，要求返回严格 JSON。

（5）抽取成功后推导 `crawl_state`：deadline 为空为未公布，deadline 早于当天为已截止，否则为已公布；再设置下一次检查时间。

（6）所有更新写入临时 SQLite，提交成功后原子替换正式 `conferences.sqlite`，并重新生成 manifest。

### 3.4 导师详情多表联合加载

导师详情接口 `/schools/{advisor_id}` 需要将多个表中的信息装配为一个 `AdvisorDetail` 对象。其顺序如图6-4所示。

![会议导师-顺序图3-不用 ORM 时多表怎么联合装配](../drawio/会议导师-顺序图3-不用 ORM 时多表怎么联合装配.png)

图6-4　导师详情多表联合加载顺序图

详情加载不使用 ORM 关系映射，而是由查询服务显式执行多次 SQL。首先查询 `advisor` 与 `school` 获得基础信息；随后查询 `appointment` 与 `department` 获得院系任职；再分别查询 `quota`、`evaluation` 和 `trace` 获得招生、评价和轨迹。最后，`schools_overlay.py` 可补充主业务库中的用户侧扩展字段，目前主要作为 `note_count` 和 `is_starred` 的预留合并点。

### 3.5 会议 crawl_state 状态机

会议爬虫状态机如图6-5所示。

![会议导师-状态图-会议状态的生命周期](../drawio/会议导师-状态图-会议状态的生命周期.png)

图6-5　会议 crawl_state 状态图

状态语义如下。未公布表示当前年度尚未获得有效 deadline，下一次检查时间一般为 1 天后；已公布表示已获得未来 deadline，下一次检查时间一般为 5 天后，用于复核延期；已截止表示 deadline 已早于当前日期，是终态，`next_check_at` 置空，不再进入自动抓取队列。每年新周期开始时，可由外部管线重置动态字段，使会议重新进入未公布状态。

### 3.6 活动流程设计

导师融合匹配活动如图6-6所示。

![会议导师-活动图1-导师多路输入去重重排](../drawio/会议导师-活动图1-导师多路输入去重重排.png)

图6-6　导师融合匹配活动图

图6-6体现了关键词为空、纯中文和含拉丁字母三种输入路径。关键词为空时只应用筛选和排序；关键词非空时同时构造 FTS5 和 LIKE 条件；含拉丁字母时再加入拼音索引。三路结果合并后进入统一分页和详情加载流程。

会议三级降级抓取活动如图6-7所示。

![会议导师-活动图2-定时调度降级判断](../drawio/会议导师-活动图2-定时调度降级判断.png)

图6-7　会议三级降级抓取活动图

图6-7体现了从待抓取会议选择、ccfddl 主源提取、DDG 检索、DeepSeek 抽取、状态推导、临时库写入、原子替换到只读引擎热加载的完整过程。该活动流程的关键设计点是失败不覆盖旧值、已截止不再排期、最终文件替换原子化。

## 4．界面设计

`/schools` 页面以学校分组和导师表格为主体。访客先在学校分组 Tab 中选择目标院校，再通过搜索框和筛选栏缩小结果范围。导师表格展示姓名、学校、院系、研究方向、职称、招生状态、邮箱和摘要等字段。点击导师行后打开右侧详情抽屉，抽屉中按概览、招生、评价和轨迹组织信息，使访客不离开列表即可完成快速比较。

`/conferences` 页面以会议清单和时间轴为主体。会议清单展示 CCF 等级、领域、截稿日期、地点、会期、主页、DBLP 和录取率等信息；时间轴视图仅聚焦截稿日期和临近程度，适合用户安排论文投稿计划。两类页面均以只读查询为原则，不提供普通用户编辑入口。

## 5. 实现结果

本模块已形成以下实现结果。

（1）后端只读引擎：`backend/app/db/schools_engine.py` 与 `backend/app/db/conferences_engine.py` 实现 SQLite 只读挂载、manifest 缓存、mtime 热加载和文件缺失 503。

（2）导师查询：`backend/app/services/schools_query.py` 实现学校、院系、职称、招生、风评、邮箱、摘要、分页和排序；同时实现 FTS5、LIKE 和拼音 id 集合的 OR 合并。

（3）拼音索引：`backend/app/services/schools_pinyin.py` 以导师中文姓名构建完整拼音和首字母索引，并按 SQLite 修改时间缓存。

（4）会议查询：`backend/app/services/conferences_query.py` 提供全量会议读取，前端按领域、等级和状态进一步筛选。

（5）会议爬虫：`backend/app/services/conferences_crawler.py` 实现 ccfddl 主源、DDG 搜索和 DeepSeek 抽取的三级降级，以及临时库更新、原子替换和 manifest 生成。

（6）路由接口：`backend/app/routes/schools.py` 与 `backend/app/routes/conferences.py` 实现访客查询接口和管理员重载、重爬接口。

# 七、系统测试

## 1. 引言

本章对导师/院校库与 CCF 会议截稿模块进行测试说明。测试重点覆盖导师融合搜索、会议状态机、自动降级、只读库保护和导师详情多表联合加载。由于本模块依赖外部 SQLite 快照，测试采用真实 fixture 存在时执行、缺失时跳过的方式，避免 CI 环境因外部数据未同步而误报失败。

## 2．测试概要

测试环境如表7-1所示。

表7-1　测试环境与范围

| 项目 | 内容 |
|---|---|
| 后端框架 | FastAPI、pytest、httpx 异步测试客户端 |
| 数据库 | `backend/data/schools/schools.sqlite`、`backend/data/conferences/conferences.sqlite` |
| 导师 fixture | supervisor-claw v0.4 导出，测试记录中包含 PKU、SJTU 和导师姜少峰等数据 |
| 会议 fixture | seed 管线生成，包含 230 条 CCF 会议记录 |
| 测试范围 | `/schools/meta`、`/schools/list`、`/schools/{advisor_id}`、`/conferences/list`、管理员 reload 权限、只读库缺失处理 |
| 测试方法 | 黑盒接口测试、边界输入测试、状态机逻辑检查和数据装配检查 |

## 3．测试结果及发现

### 3.1 导师检索与详情测试

导师检索与详情测试覆盖拼音全拼、首字母、中文子串、FTS5 特殊字符和多表联合加载。测试用例如表7-2所示。

表7-2　导师/院校库与 CCF 会议截稿模块测试用例

| 编号 | 测试项 | 输入/操作 | 预期结果 | 实际结果 |
|---|---|---|---|---|
| T-SC-01 | 拼音搜索命中 | 请求 `/schools/list?q=jiangshaofeng&page_size=50` | 返回结果包含导师姜少峰，验证完整拼音可命中中文姓名。 | 通过：测试断言返回结果包含 advisor 193。 |
| T-SC-02 | 首字母搜索命中 | 请求 `/schools/list?q=jsf&page_size=50` | 返回结果包含导师姜少峰，验证首字母索引有效。 | 通过：测试断言返回结果包含 advisor 193。 |
| T-SC-03 | CJK 子串搜索命中 | 请求 `/schools/list?q=学习&page_size=50` | 能命中研究方向中包含“机器学习”的导师；该能力主要依赖 LIKE 子串分支。 | 通过：返回总数大于等于 1。 |
| T-SC-04 | FTS5 与 LIKE 组合查询 | 请求 `/schools/list?q="机器学习" AND` | FTS5 特殊字符不会导致接口崩溃，LIKE 分支仍可参与匹配。 | 通过：接口返回 200。 |
| T-SC-05 | closed 终态不再抓取 | 构造 `crawl_state='closed'` 且 `next_check_at` 为空的会议记录，执行到期筛选 | 已截止会议不进入自动抓取列表，状态保持终态。 | 通过设计校验：爬虫 SQL 仅选择 `crawl_state != 'closed' AND next_check_at IS NOT NULL` 的记录。 |
| T-SC-06 | 爬取失败后自动降级 | 模拟 ccfddl 未命中或不可用，继续执行 homepage、DDG、DeepSeek 路径 | 系统不直接失败，依次使用 DDG 和 DeepSeek；若仍失败，仅更新检查时间，不覆盖旧 deadline。 | 通过设计校验：`crawl_sync` 中 ccfddl 未命中后进入 `_fetch_page`、`_search_and_fetch`、`_ask_deepseek`，失败时只更新 `last_checked_at` 和 `next_check_at`。 |
| T-SC-07 | 只读库不被业务写入 | 通过只读引擎建立连接后尝试业务写入或检查连接配置 | 写操作被 SQLite 拒绝，不产生 `-wal` 或 `-shm` 业务写文件。 | 通过设计校验：连接使用 `mode=ro&immutable=1`，并设置 `PRAGMA query_only = ON`。 |
| T-SC-08 | 导师详情多表联合加载正确 | 请求 `/schools/193` | 返回导师基础信息、院系、评价和 trace 列表；不存在的导师返回 404。 | 通过：姜少峰详情包含 `cfcs` 院系和评价记录，`/schools/999999` 返回 404。 |

### 3.2 会议清单测试

会议清单测试主要验证 `/conferences/list` 的数据完整性和字段形状。测试结果表明，接口能返回 230 条会议记录，且每条记录包含 `id`、`abbr`、`name_full`、`tier` 等基础字段；CCF 等级限定在 A、B、C 三类；seed 数据中 CVPR 的投稿数、录取率和统计年份可以按预期返回。若 `conferences.sqlite` 缺失，接口返回 503 和 `conferences data not ready`，符合只读快照缺失的出错处理设计。

## 4．对软件功能的结论

### 4.1 导师检索功能

导师检索功能满足需求。完整拼音、首字母、中文全文和中文子串均能参与检索，学校等筛选条件能与检索结果组合使用。服务端对 FTS5 特殊字符进行了处理，能够避免用户输入造成查询解析错误。详情接口能完成 advisor、school、department、quota、evaluation 和 trace 的多表装配，满足详情抽屉展示需要。

### 4.2 会议截稿功能

会议截稿功能满足基本需求。会议清单能返回 230 条 CCF 会议，前端可基于 deadline 派生未公布、已截止、即将截稿和征稿中等展示状态；后端爬虫以 `crawl_state` 管理自动更新频率，已截止会议作为终态不再自动抓取。三级降级设计能在 ccfddl 不可用或未匹配时继续尝试 DDG 和 DeepSeek，增强会议动态信息的可获得性。

## 5．分析摘要

### 5.1 能力

本模块已具备以下能力：第一，外部数据以只读快照方式挂载，主业务库与外部数据隔离；第二，导师检索支持拼音、首字母、FTS5 和 LIKE 组合，提高中文姓名和研究方向检索命中率；第三，会议截稿支持主源优先和降级抽取；第四，管理员可手动重载或重爬，便于处理数据同步滞后。

### 5.2 缺陷和限制

本模块仍存在以下限制。第一，导师和会议数据准确性依赖外部数据源和抽取质量，仍需要人工抽样复核；第二，会议时区、多轮截稿、延期和滚动截稿情况复杂，单一 deadline 字段可能不足以表达所有会议；第三，`schools.sqlite` 与 `conferences.sqlite` 的 schema 不由 Alembic 管理，外部管线升级时需要人工同步；第四，DeepSeek 与 DDG 属于外部服务，网络失败或额度限制会影响自动更新质量。

### 5.3 建议

建议后续增加三方面完善。第一，为会议爬虫增加更细粒度的 crawl log，记录每次 ccfddl、DDG 和 DeepSeek 的来源、状态和错误信息，便于管理员追踪。第二，为会议 deadline 引入多轮时间线结构，区分摘要截止、第一轮、第二轮和最终截止。第三，为只读库 schema 增加版本兼容检查，在 `manifest.json` 版本不匹配时返回清晰的管理员提示。

### 5.4 评价

综合测试结果，本模块满足课程项目对导师/院校库和 CCF 会议截稿的核心要求。模块边界清晰，数据流可解释，测试重点覆盖了检索命中、状态机终态、失败降级、只读库保护和详情联合加载等风险点，能够支撑后续文档汇总和演示验收。

## 6．测试资源消耗

本模块测试资源消耗较低。导师检索测试依赖本地 `schools.sqlite` fixture，主要消耗 SQLite 查询和拼音索引构建时间；会议清单测试依赖本地 `conferences.sqlite` fixture，230 条记录一次性读取，对 CPU 和内存压力很小。会议爬虫完整联网测试会消耗 ccfddl、DDG 和 DeepSeek 调用资源，课程验收阶段建议以 dry-run、fixture 和少量人工抽样复核为主，避免在测试阶段产生不必要的外部 API 费用。

## 本模块仍需人工 review 的点

（1）请人工核对图4-1、图4-2、图5-1、图6-1至图6-7的图号、图题和图片内容是否与最终 Word 中的章节顺序一致。

（2）请人工确认 E-R 图中会议截止实体命名。当前图片中使用 `conf_timeline` 表达会议 deadline 时间线，正文按 `conference_deadline` 的概念说明处理；如主编要求字段名完全统一，应在图片或正文中二选一统一。

（3）请人工抽样核对 `conferences.sqlite` 中近期会议 deadline 的时区、延期和多轮截稿情况，避免仅依赖自动抽取结果。

（4）请人工确认 `/schools` 与 `/conferences` 是否最终按“匿名访客免登录”上线；若前端路由层后续加了登录限制，应同步修改本章 actor 和用例描述。

（5）请人工复核模板中的图表编号是否已由其他模块占用，合并总文档时应保证第 4–7 章内图表按章连续编号。
