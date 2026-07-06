# 导师/院校库与 CCF 会议截稿模块图

> 适用域：`/schools`（导师检索、分组、详情抽屉）与 `/conferences`（会议清单、时间轴）。
> 图中外部数据只读挂载自 `schools.sqlite` / `conferences.sqlite`，由 `supervisor-claw`、seed 管线或会议爬虫产出，本模块不通过 ORM 写入这些库。

## 第 4 章 需求分析

### 模块用例图

```mermaid
flowchart LR
  anon(["匿名访客"])
  admin(["管理员"])
  ext(["外部系统\n爬虫/seed/supervisor-claw"])

  subgraph SYS["导师/院校库 + CCF 会议截稿模块"]
    UC1(("检索导师"))
    UC2(("按学校/学院/职称/招生/风评筛选"))
    UC3(("查看导师详情抽屉"))
    UC4(("浏览 CCF 会议清单"))
    UC5(("查看会议截稿时间轴"))
    UC6(("自动更新会议截稿"))
    UC7(("手动触发重爬/重载数据"))
  end

  anon --> UC1
  anon --> UC2
  anon --> UC3
  anon --> UC4
  anon --> UC5
  ext --> UC6
  admin --> UC7

  UC1 -. include .-> UC2
  UC3 -. include .-> UC1
  UC5 -. extend .-> UC4
  UC7 -. include .-> UC6
```

### 功能级 DFD：爬取 → 抽取 → 入库 → 只读查询

```mermaid
flowchart LR
  Visitor[匿名访客]
  Admin[管理员]
  External[外部系统\nccfddl / DDG / DeepSeek / supervisor-claw]

  P1((P1 采集与爬取))
  P2((P2 信息抽取与标准化))
  P3((P3 快照入库与 manifest 生成))
  P4((P4 只读查询服务))
  P5((P5 前端展示与交互))

  D1[(schools.sqlite\n导师/院校只读库)]
  D2[(conferences.sqlite\n会议截稿只读库)]
  D3[(manifest.json\n版本/哈希/计数)]

  External -->|网页、YAML、搜索结果、模型抽取结果| P1
  Admin -->|手动重爬/重载命令| P1
  P1 -->|原始页面、候选结果| P2
  P2 -->|结构化导师/会议数据| P3
  P3 -->|advisor/school 等快照| D1
  P3 -->|conference/deadline/crawl_state 快照| D2
  P3 -->|schema_version、sha256、counts| D3

  Visitor -->|检索/筛选/详情/时间轴请求| P5
  P5 -->|HTTP GET| P4
  P4 -->|只读 SQL| D1
  P4 -->|只读 SQL| D2
  P4 -->|读取元数据| D3
  P4 -->|JSON 响应| P5
  P5 -->|导师表格、详情抽屉、会议清单、时间轴| Visitor
```

### 用例叙述：拼音模糊搜索

| 项 | 内容 |
|---|---|
| 用例名称 | 拼音模糊搜索导师 |
| 主要参与者 | 匿名访客 |
| 前置条件 | `schools.sqlite` 已挂载，包含导师姓名、研究方向、简介、FTS5 索引与拼音派生索引 |
| 触发事件 | 访客在导师搜索框输入中文、完整拼音或首字母 |
| 基本流程 | 1. 前端提交 `q` 关键词；2. 后端识别关键词是否包含拉丁字母；3. 对中文/混合文本执行 FTS5 与 LIKE 匹配；4. 对拉丁输入执行拼音索引匹配；5. 将 FTS5、LIKE、拼音命中集合按 OR 合并；6. 叠加学校、学院、职称、招生、风评等筛选；7. 返回分页导师列表 |
| 备选流程 | 若 FTS5 语法字符导致查询风险，先转义后再 MATCH；若拼音索引不存在或为空，仅使用 FTS5 + LIKE |
| 后置条件 | 返回匹配导师列表，列表可继续打开详情抽屉 |
| 异常处理 | `schools.sqlite` 缺失时返回 503，前端显示数据未就绪 |

### 用例叙述：会议自动更新

| 项 | 内容 |
|---|---|
| 用例名称 | 会议自动更新 |
| 主要参与者 | 外部系统 |
| 辅助参与者 | 管理员 |
| 前置条件 | `conferences.sqlite` 已存在；会议记录包含 `crawl_state`、`next_check_at`、`target_year` |
| 触发事件 | 定时任务到达检查时间，或管理员手动触发重爬 |
| 基本流程 | 1. 选择未截止且到期的会议；2. 优先读取 ccfddl YAML；3. 匹配失败时使用 DDG 搜索候选页面；4. 页面抽取仍不足时调用 DeepSeek 抽取结构化 JSON；5. 校验 deadline、会期、地点、来源置信度；6. 更新 `conferences.sqlite` 快照与 `manifest.json`；7. 后端只读引擎热加载新快照 |
| 备选流程 | ccfddl 不可用时直接进入搜索降级；搜索无结果时请求模型基于可用上下文返回未发现；抽取失败时只更新 `last_checked_at` 和下一次检查时间 |
| 后置条件 | 会议截稿状态更新为未公布、已公布或已截止 |
| 异常处理 | 已截止会议进入终态，不再排入自动抓取队列 |

## 第 5 章 概要设计

### 外部数据模型 E-R 图

```mermaid
erDiagram
  SCHOOL ||--o{ DEPARTMENT : contains
  SCHOOL ||--o{ ADVISOR : owns
  ADVISOR ||--o{ APPOINTMENT : has
  DEPARTMENT ||--o{ APPOINTMENT : includes
  ADVISOR ||--o{ QUOTA : publishes
  ADVISOR ||--o{ EVALUATION : receives
  ADVISOR ||--o{ TRACE : has
  CONFERENCE ||--o{ CRAWL_LOG : records

  SCHOOL {
    string code PK
    string name_cn
    string name_en
  }

  DEPARTMENT {
    string school_code FK
    string code PK
    string name_cn
  }

  ADVISOR {
    int id PK
    string school_code FK
    string name_cn
    string name_en
    string title
    string homepage
    string source_url
    string email
    boolean email_obfuscated
    json research_interests
    boolean is_recruiting
    float recruiting_confidence
    string reputation_tag
    text enriched_summary
    datetime last_enriched_at
  }

  APPOINTMENT {
    int id PK
    int advisor_id FK
    string school_code FK
    string dept_code FK
  }

  QUOTA {
    int id PK
    int advisor_id FK
    int year
    string degree
    int count
    float confidence
    text raw_text
    string source_url
  }

  EVALUATION {
    int id PK
    int advisor_id FK
    string source
    string source_url
    text content
    float rating
    datetime posted_at
  }

  TRACE {
    int id PK
    int advisor_id FK
    int step_idx
    string kind
    string label
    text detail
  }

  CONFERENCE {
    string id PK
    string abbr
    string name_full
    string field
    string tier
    string publisher
    string dblp
    string homepage
    string cycle
    string location
    string conf_date
    date deadline
    string crawl_state
    float confidence
    string source_url
    datetime last_checked_at
    datetime next_check_at
    int target_year
    int submissions
    int accepted
    float acceptance_rate
  }

  CRAWL_LOG {
    int id PK
    string conference_id FK
    datetime checked_at
    string source
    string status
    text message
  }
```

说明：

- `SCHOOL`、`DEPARTMENT`、`ADVISOR`、`APPOINTMENT`、`QUOTA`、`EVALUATION`、`TRACE` 属于 `schools.sqlite`。
- `CONFERENCE`、`CRAWL_LOG` 属于 `conferences.sqlite`。若实现中未持久化 `CRAWL_LOG`，可作为设计扩展表记录爬取审计轨迹。
- 两个 SQLite 均由外部生产者生成：导师库来自 `supervisor-claw` 导出，会议库来自 seed 管线与会议爬虫更新。
- 业务 API 只读挂载 SQLite 快照，不通过 ORM 管理迁移，也不写入主业务库。
- 外部接口包括 `ccfddl` YAML、DDG 搜索、DeepSeek 结构化抽取服务。

## 第 6 章 详细设计

### 数据模型/类图

```mermaid
classDiagram
  class SchoolsPage {
    +selectedSchool
    +filters
    +sort
    +pickedId
    +queryMeta()
    +queryList()
    +queryDetail()
  }

  class ConferencesPage {
    +field
    +filters
    +view
    +queryConferences()
    +classifyDeadline()
  }

  class SchoolsRoute {
    +getSchoolsMeta()
    +listAdvisors()
    +getAdvisorDetail(advisor_id)
  }

  class ConferencesRoute {
    +listConferences()
    +reloadConferences()
    +crawlConferences()
  }

  class SchoolsEngineHolder {
    +sqlite_path
    +manifest
    +get_engine()
    +force_reload()
    +dispose()
  }

  class ConferencesEngineHolder {
    +sqlite_path
    +manifest
    +get_engine()
    +force_reload()
    +dispose()
  }

  class SchoolsQueryService {
    +query_schools_meta()
    +query_advisor_rows()
    +query_advisor_detail()
    -build_where()
    -escape_fts()
    -order_by()
  }

  class ConferencesQueryService {
    +list_conferences()
  }

  class ConferencesCrawler {
    +crawl_sync()
    -fetch_ccfddl()
    -search_ddg()
    -ask_deepseek()
    -derive_state()
    -next_check()
  }

  class ReadOnlySQLite {
    <<external database>>
    +schools_sqlite
    +conferences_sqlite
  }

  SchoolsPage --> SchoolsRoute
  ConferencesPage --> ConferencesRoute
  SchoolsRoute --> SchoolsEngineHolder
  SchoolsRoute --> SchoolsQueryService
  ConferencesRoute --> ConferencesEngineHolder
  ConferencesRoute --> ConferencesQueryService
  ConferencesRoute --> ConferencesCrawler
  SchoolsEngineHolder --> ReadOnlySQLite
  ConferencesEngineHolder --> ReadOnlySQLite
  SchoolsQueryService --> ReadOnlySQLite
  ConferencesQueryService --> ReadOnlySQLite
  ConferencesCrawler --> ReadOnlySQLite
```

### 顺序图 1：导师融合搜索（拼音 + FTS5 + LIKE 三路 OR）

```mermaid
sequenceDiagram
  autonumber
  actor Visitor as 匿名访客
  participant UI as SchoolsPage
  participant API as /schools/list
  participant QS as SchoolsQueryService
  participant PY as PinyinIndex
  participant DB as schools.sqlite

  Visitor->>UI: 输入关键词 q 与筛选条件
  UI->>API: GET /schools/list?q=...&school=...&dept=...
  API->>QS: query_advisor_rows(filters, sort, page)
  QS->>QS: 转义 FTS5 特殊字符
  alt q 包含拉丁字母
    QS->>PY: match(q)
    PY-->>QS: 拼音/首字母 advisor_id 集合
  else 纯中文或空关键词
    QS->>QS: 跳过拼音索引
  end
  QS->>DB: WHERE FTS5 MATCH OR LIKE OR id IN(pinyin_ids)
  DB-->>QS: advisor 基础行与 total
  QS->>DB: 批量查询 appointment/department
  DB-->>QS: 学院列表
  QS-->>API: 合并后的导师行
  API-->>UI: PaginatedAdvisors JSON
  UI-->>Visitor: 展示导师表格
```

### 顺序图 2：会议自动更新三级降级（ccfddl → DDG → DeepSeek）

```mermaid
sequenceDiagram
  autonumber
  participant Timer as 定时任务/管理员
  participant Crawler as ConferencesCrawler
  participant CCFDDL as ccfddl YAML
  participant DDG as DDG Search
  participant DS as DeepSeek
  participant DB as conferences.sqlite
  participant Manifest as manifest.json
  participant API as ConferencesEngineHolder

  Timer->>Crawler: crawl_sync(limit, full_scan)
  Crawler->>DB: 读取 due rows(crawl_state != closed, next_check_at <= now)
  DB-->>Crawler: 待检查会议
  Crawler->>CCFDDL: 拉取 allconf.yml / allacc.yml
  CCFDDL-->>Crawler: YAML 数据或失败

  loop 每个待检查会议
    alt ccfddl 匹配成功
      Crawler->>Crawler: 抽取 deadline/location/conf_date/acceptance
    else ccfddl 未匹配
      Crawler->>DDG: 搜索 CFP / deadline 页面
      DDG-->>Crawler: 候选摘要与 URL
      alt 页面文本足够
        Crawler->>DS: 基于页面文本抽取 JSON
      else 页面文本不足
        Crawler->>DS: 基于有限上下文返回 found=false 或低置信结果
      end
      DS-->>Crawler: 结构化 JSON
    end
    Crawler->>Crawler: 推导 crawl_state 与 next_check_at
    Crawler->>DB: 原子更新会议动态字段
  end

  Crawler->>Manifest: 写入 sha256/counts/exported_at
  Crawler->>API: force_reload()
  API-->>Timer: 新快照可查询
```

### 顺序图 3：导师详情多表联合加载

```mermaid
sequenceDiagram
  autonumber
  actor Visitor as 匿名访客
  participant UI as AdvisorTable/Drawer
  participant API as /schools/{advisor_id}
  participant QS as SchoolsQueryService
  participant DB as schools.sqlite
  participant Overlay as UGC Overlay
  participant MainDB as 主业务库

  Visitor->>UI: 点击导师姓名/详情
  UI->>API: GET /schools/{advisor_id}
  API->>QS: query_advisor_detail(advisor_id)
  QS->>DB: 查询 advisor + school 基础信息
  DB-->>QS: 导师基础信息
  QS->>DB: 查询 appointment + department
  DB-->>QS: 学院任职列表
  QS->>DB: 查询 quota
  DB-->>QS: 招生名额记录
  QS->>DB: 查询 evaluation
  DB-->>QS: 评价证据记录
  QS->>DB: 查询 trace
  DB-->>QS: 调研轨迹记录
  QS-->>API: AdvisorDetail
  API->>Overlay: overlay_ugc_detail(user, detail)
  Overlay->>MainDB: 查询 note_count / is_starred
  MainDB-->>Overlay: 用户侧扩展信息
  Overlay-->>API: 合并后的详情
  API-->>UI: AdvisorDetail JSON
  UI-->>Visitor: 展示详情抽屉
```

### 状态图：会议 crawl_state

```mermaid
stateDiagram-v2
  [*] --> 未公布: 新年度初始化 / deadline=null
  未公布 --> 未公布: 未找到 CFP\nnext_check_at=now+1d
  未公布 --> 已公布: 抽取到未来 deadline\nnext_check_at=now+5d
  已公布 --> 已公布: deadline 仍在未来或发生延期\nnext_check_at=now+5d
  已公布 --> 已截止: deadline < today
  未公布 --> 已截止: 抽取到过期 deadline
  已截止 --> [*]: 终态\n不再自动抓取
```

### 活动图 1：导师融合匹配

```mermaid
flowchart TD
  A([开始]) --> B[接收 q 与筛选条件]
  B --> C{q 是否为空}
  C -- 是 --> H[只应用学校/学院/职称/招生/风评筛选]
  C -- 否 --> D[转义 FTS5 特殊字符]
  D --> E[构造 FTS5 MATCH 条件]
  D --> F[构造 LIKE 子串条件]
  D --> G{q 是否包含拉丁字母}
  G -- 是 --> G1[查询拼音/首字母索引]
  G -- 否 --> G2[跳过拼音索引]
  G1 --> I[三路结果 OR 合并]
  G2 --> I
  E --> I
  F --> I
  H --> J[拼接 WHERE 与 ORDER BY]
  I --> J
  J --> K[查询 advisor 分页与 total]
  K --> L[批量加载 departments]
  L --> M[解析 JSON 字段并转换布尔/空值]
  M --> N[返回导师列表]
  N --> O([结束])
```

### 活动图 2：会议三级降级抓取

```mermaid
flowchart TD
  A([开始]) --> B[读取 due conferences]
  B --> C{是否有待抓取记录}
  C -- 否 --> Z([结束: updated=0])
  C -- 是 --> D[拉取 ccfddl allconf/allacc]
  D --> E[遍历会议]
  E --> F{ccfddl 是否匹配}
  F -- 是 --> G[从 YAML 抽取 deadline/地点/会期/录取率]
  F -- 否 --> H[DDG 搜索 CFP 与 deadline 页面]
  H --> I{是否得到有效页面文本}
  I -- 是 --> J[DeepSeek 基于页面文本抽取 JSON]
  I -- 否 --> K[DeepSeek 基于有限上下文判断 found=false]
  J --> L{抽取是否成功}
  K --> L
  G --> M[校验日期与置信度]
  L -- 是 --> M
  L -- 否 --> N[仅更新 last_checked_at 与 next_check_at]
  M --> O[推导 crawl_state]
  O --> P{是否已截止}
  P -- 是 --> Q[next_check_at=null]
  P -- 否 --> R[未公布+1d / 已公布+5d]
  Q --> S[写入临时 SQLite]
  R --> S
  N --> S
  S --> T{还有会议?}
  T -- 是 --> E
  T -- 否 --> U[原子替换 conferences.sqlite]
  U --> V[生成 manifest.json]
  V --> W[只读引擎热加载]
  W --> X([结束])
```

## 第 7 章 测试设计要点

```mermaid
flowchart LR
  T1[拼音全拼搜索\njiangshaofeng]
  T2[首字母搜索\njsf]
  T3[CJK 子串搜索\n学习]
  T4[closed 终态不再抓取]
  T5[ccfddl 失败后降级 DDG]
  T6[DDG 无有效页面后降级 DeepSeek]
  T7[抽取失败后保留旧值并排下次检查]

  T1 --> R1[命中同一导师]
  T2 --> R1
  T3 --> R2[命中研究方向含机器学习的导师]
  T4 --> R3[next_check_at=null]
  T5 --> R4[仍可得到候选 CFP 文本]
  T6 --> R5[返回 found=false 或低置信 JSON]
  T7 --> R6[更新 last_checked_at]
```
