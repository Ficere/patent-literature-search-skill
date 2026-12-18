# SUBMISSION — 专利与技术文献检索：找到文献，也保留筛选依据

## 好任务

**真实问题**：技术查新、专利研究和企业研发情报要在有限时间内同时回答五件事：这件专利保护什么、
它与同族其他成员什么关系、现在是否有效、同一技术主题还有谁在做、这些信息自己是否有权访问与
展示。五件事落在不同数据源、不同字段口径和不同许可上，任一环含糊，结论就不能用于研发决策。
现有 Agent 的典型失败是把技术主题丢进通用搜索再从摘要拼答案：公开号与授权号混用，优先权和
申请日混为一谈，关键词命中的几件不同专利被当成同一族，法律状态引用几年前的转载页面，遇到需
登录的商业库直接尝试抓取，或在只有二手记录时仍以「官方著录项」的口吻给结论。

**为什么值得做**：检索结果要能进入真实流程（技术查新记录、内部评审、人工复核），必须做到三件
事：每条结论都能回到底层来源与具体字段/锚点；专利身份（申请号/公开号/授权号/WO/EP）、内容（标题/
摘要/权利要求版本）、状态（法律状态）、授权（许可与可展示范围）分开陈述，无法核验的保留不确定性；
同一批语料与查询式换人按记录重跑能得到相同候选集与证据。本 Skill 把「语料抽取 → 查询计划 →
规范化/检索 → 观察性同族/权项/状态/许可/风险 → 报告 → 独立重跑校验 → 契约组装」固化为可重复流程。

**边界**：只检索提供的有限语料，不联网、不做实时查新；不提供侵权、自由实施、有效性、可专利性
结论，不替代专利律师；不做专利撰写与价值评估；不绕过付费墙、不上传受限数据、不输出凭据。

## 好作品

**入口**：`SKILL.md`（合法 `name`/`description` YAML frontmatter；触发条件、14 条不可违反规则、
运行契约、Step 0–8 工作流、查询计划 schema、异常表、限制、文件分工）。平台把 Skill 装到
`/skills/weekly-skill`，Agent 在 `/input/case.json` + `/input/task.md` + 材料上执行，写 `/app/output`，
`result.json` 含 `case_id` 与全部 `output_contract` 字段。只依赖 Python 3 标准库。

**文件清单**（44 个文本文件，约 860 KB，无二进制/符号链接；合成 PDF 由 selfcheck 生成、不随包）：

| 目录 | 内容 |
|---|---|
| `SKILL.md` | 主流程、硬规则、查询示例、号码类型表、异常处理、限制 |
| `scripts/probe_env.py` | PDF 文本路线（pdftotext/pypdf/PyMuPDF/pdfplumber/内置）、OCR 工具探测 |
| `scripts/discover_case.py` | 文件分类（pdf/record/text）、case_id、`output_contract`、`queries` → `discovery.json`/`case_facts.md` |
| `scripts/patent_numbers.py` | 号码解析/规范化/基号比较/文本抽取：US 授权·公开·申请、WO、EP、其他；OCR 噪声修复、WO 合并标记、类型推断、歧义标记；`kind_label`/`variants`/`same_number` |
| `scripts/extract_corpus.py` | 记录别名映射 → 文档（号码/字段/权项/同族/法律状态/许可/来源类型）；PDF/文本 → 分页分块锚点、号码提及、权项分段、OCR 边界、无文本层标 `needs_ocr`、`extracted/` 外部文本回填；文档 id 去重（`#2`）；反向观察链接；`corpus.json`/`corpus_index.json`/`extract_log.json` |
| `scripts/search_corpus.py` | 号码查询（规范化+基号匹配+字段/文本/同族链接+`kind_confusion`+变体+无命中原因）；主题查询（字段权重 3.0/2.5/2.0/1.0/0.5、同义词 ×0.6、覆盖率、最优字段证据、锚点、片段、IPC/assignee 过滤、`exclude_terms`/`require_terms`、`top_k`）；query_log |
| `scripts/assemble_findings.py` | 专利档案（字段表 `source_located`/`not_available`、号码表、证据强度、标记）；同族观察图（反向链接、共享号重叠、非穷尽/简单扩展族未定/权项范围未断言）；权项版本（逐字、锚点、flags）；法律状态政策与冲突；来源许可分级（绿/黄/红+可展示范围）；风险登记与人工复核；候选行；`candidate_set.csv`、`search_report.md`、`report_claims.json` |
| `scripts/validate_outputs.py` | **重跑**查询并逐项对比候选/分数/覆盖率/证据/锚点/无命中；号码 canonical/候选/类型混淆一致；字段=语料值或确实缺失；权项=锚点原文；同族=观察链接+caveat；法律状态政策（官方登记才可写 official，不得无据写 active）；来源分级覆盖全部文档；风险必备项；候选行=搜索结果=CSV；报告含查询/候选/档案/必备声明；`report_claims` 对账；契约检查 |
| `scripts/assemble_outputs.py` | 复制产物、`search_audit.md`、`reproduce.sh`、契约映射、`result.json`（queries/patents/legal_summary/source_tiers/artifacts/sources/quality/uncertainty/limitations/change_log） |
| `scripts/caseio.py` | `output_contract` 字段→产物映射（文件名提示/键名启发式/覆盖） |
| `scripts/datalib.py` | 文本/表格读写、sha256、JSON 工具 |
| `scripts/selfcheck.py` | 合成语料端到端自检（87 项，含负例、OCR 回填、空输入） |
| `reference/*.md` | 号码格式与歧义、查询与打分/证据/无命中、来源许可与法律状态/权项/同族政策、语料 schema 与锚点、质量检查表 |
| `templates/query_plan.template.json` | 查询计划模板 |
| `examples/` | 合成输入（文本部分）与实际输出（仅文本；合成 PDF 由 selfcheck 生成） |

**关键设计（逐条对照 rubric）**：

- **实际效果·任务完成度**：走通完整检索核验链——识别查询对象、规范化号码、在语料内取回候选、
  抽取并逐字定位权项、字段表、观察性同族、法律状态政策、来源许可与风险，交付报告 + 候选集 +
  机器可读 findings + result.json。
- **实际效果·正确性**：号码按申请/公开/授权/WO/EP 区分并标注歧义与 OCR 标记；类型混淆保留并解释，
  不静默合并；法律状态只在语料含官方登记数据时写 official，其余 unknown/supplied_unverified 并
  保留值与日期；同族只写观察链接；权项逐字且与锚点一致；校验**重跑**查询对比每个候选的分数/
  覆盖率/证据锚点/片段/无命中。
- **实际效果·完整性**：查询结果表、无命中原因与被过滤文档、每个专利的号码/字段/同族/权项/法律
  状态/证据强度/标记、来源许可分级与可展示范围、逐条风险与人工复核步骤、全局 caveats。
- **实际效果·可核验性**：每个字段/权项/同族/号码提及都有 `source_file` + 锚点（`file#pN#bM` /
  `file#rowN`）；`corpus.json` 附全部文本块与抽取方法；`report_claims.json` 计数由校验对账；
  `result.json.artifacts` 记录每个输出 sha256，输入 sha256 写入报告与 `sources`。
- **使用增益**：把「读题 → 建语料 → 写查询 → 检索 → 核验 → 报告 → 自查」压缩为 6 条可复制命令 +
  一份 JSON 查询计划；校验直接指出问题（search_recompute / fields_vs_corpus / claims_vs_source /
  family_map / legal_status_policy / report / contract）；报告与候选表自动生成，减少逐条回库核对、
  跨库切换与重复整理。
- **创新增益**：(1) **号码规范化与类型混淆保留**（含 OCR 合并/噪声/歧义标记与基号匹配）；
  (2) **观察性同族图**（反向链接只加给专利文档、共享号重叠、显式「非穷尽/简单扩展族未定/权项
  范围未断言」）；(3) **法律状态政策引擎**（unknown/supplied_unverified/provided_official/conflict
  与冲突检测）；(4) **权项版本 + OCR 边界**（逐字、逐版本、锚点可解析、合并编号标记）；(5) **来源
  许可分级与能力降级**（绿/黄/红 + allowed_display + 未声明许可的保守处理）；(6) **独立重跑校验**
  （不信任结果，重算打分与锚点核对）。
- **可靠体验**：中英文触发词；声明式查询计划（号码/主题/过滤）；记录文件 JSON/JSONL/CSV/TSV、
  PDF（多条文本提取路线 + `extracted/` 外部文本回填）、纯文本；文件名/字段别名容错；空输入、
  无文本 PDF、权项缺失、类型混淆、无命中、法律状态冲突、未声明许可、未映射契约字段都有明确处置；
  `status` 只有 `ok/partial/failed`，失败不隐藏。
- **生态贡献**：`SKILL.md` + 5 份 reference + 模板 + 合成示例 + 87 项自检；无案例硬编码；换语料/
  换查询只需改查询计划；公开 GitHub 仓库。

**最小调用示例**（合成，非正式案例）：

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
mkdir -p "$W" "$O"
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_case.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/extract_corpus.py" --input "$I" --work "$W"
# 读 task.md / case_facts.md / corpus_index.json，写 $W/query_plan.json（见 templates/）
python3 "$SKILL/scripts/search_corpus.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/assemble_findings.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/validate_outputs.py" --work "$W"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --work "$W" --output "$O"
```

**适用条件**：有限语料包含专利记录（JSON/CSV/TSV）和/或 PDF/文本（USPTO 专利文本、科学论文），
以及可表达的号码或主题查询。**不适用**：实时全库检索、法律意见、侵权/FTO/有效性判断。

## 好效果

**本地真实执行证据（合成自备语料，不涉及任何隐藏/正式案例）**：

1. `python3 outputs/scripts/selfcheck.py --work work/_selfcheck` → **`RESULT: PASS (87/87 checks)`**：
   - 语料：12 个文档（6 条专利记录 + 1 条同号第二来源 + 3 份合成 USPTO 式 PDF + 2 篇论文）；文本层
     PDF 解析出号码与 3 项权项；OCR 合并 WO 解析出 2 项权项并标 `ocr_boundary_merged_number`；无
     文本层 PDF 标 `needs_ocr`（0 块、0 权项，不编造）；论文提及的专利号被规范化；
   - 号码：`US 2021/0123456 A1 → US20210123456A1`、`US 16/123,456 → US16/123456`、
     `US 11,123,456 B2 → US11123456B2`、`WO2021123456A1 → WO2021123456A1`（`ocr_merged`）、错放字段的
     公开号触发 `kind_confusion`；申请号同时命中两条记录的 `application_number`；授权号命中记录与
     文本提及；
   - 主题：Q6（solid electrolyte + lithium，IPC H01M10）把 US11123456B2 文档排第一（两词全中、
     coverage 1.0、证据带锚点与片段），H01M50/403 的膜记录被 IPC 过滤并记录原因；Q7 命中 WO 阴极
     文档与阴极论文；Q8（perovskite/solar）为诚实无命中；
   - 核验：权项逐字且与锚点一致（US 3 项、WO 2 项、OCR 标记保留）；观察同族链接含反向链接与共享
     号重叠；法律状态：unknown（9 个文档）、supplied_unverified（3 个文档，含 Active 与 Expired 冲突并
     生成 high 风险）；来源分级 green（9 个文档）/yellow（3 个文档）；
     风险 111 条含 `family_not_exhaustive`/`claim_scope_not_assessed`/`finite_corpus_not_live_search`/
     `no_official_register_in_corpus`/`legal_status_conflict`；
   - 校验：`validate_outputs.py` → `pass=14 warn=1 fail=0`；组装 `status=ok`；最终门禁 `pass=23 fail=0`；
   - 确定性：重跑检索与 findings，`search_results.json`/`findings.json`/`search_report.md` 字节一致；
   - 负例：改分数 → `search_recompute`；改权项文本 → `claims_vs_source`；无官方数据却写
     `provided_official/Active` → `legal_status_policy`；编造族链接 → `family_map`；删掉「not
     exhaustive」→ `report`；删候选行 → `candidate_rows`；未映射契约字段 → `partial` +
     `contract_missing` + 最终门禁拒绝；OCR 文本回填后 `needs_ocr` 清除、权项可分段、校验通过；空输入
     → 零文档、诚实无命中。
2. **示例运行**：`examples/synthetic_case` + selfcheck 的 3 份合成 PDF → `examples/example_output`
   （17 个文本产物）：8 个查询、22 条候选行、10 个专利档案、111 条风险（3 条 high），校验 `pass=23 fail=0`，
   `result.json` `status=ok`。
3. **SHA 可核验**：`result.json.artifacts` 记录每个输出 sha256/bytes；输入 sha256 记录在报告与
   `sources` 中；`query_log.json` 记录语料指纹与查询范围。

**尚未验证 / 限制（如实说明）**：

- 未在平台 3 个固定隐藏案例上运行，**没有平台分数**；本报告不含任何 benchmark 分数。
- 未做本地「基础 Agent vs Skill Agent」对照——该对照由平台在固定案例 × 3 次重复上产生；本包提供
  可复跑流程、合成自检与可复算的证据链。
- 检索只在提供的有限语料上；未命中/候选少不能说明不存在或其他现有技术；主题打分为确定性的
  词项/同义词/IPC 启发式，不是语义或法律查新。
- 号码解析覆盖 US 申请/公开/授权、WO、EP 与常见两字母局码；非常规/旧式格式可能落到 `other` 并标
  `unknown_kind`，需人工核对；OCR 合并/噪声标注保留，但不能自动保证与官方文本逐字一致。
- PDF 文本层依赖提取路线；无文本层需运行时 PDF/OCR 工具或外部文本回填（本地只用自造未压缩 PDF
  验证内置提取器；真实 PDF 优先 pdftotext/pypdf/PyMuPDF）。
- 同族仅观察链接（不查询官方族库、不判断简单/扩展族）；法律状态仅按语料是否含官方登记数据；
  不提供侵权/FTO/有效性/可专利性结论；来源许可分级基于材料声明，未声明时保守处理。
- 不预置任何正式案例答案；3 个固定案例在平台运行时由本 Skill 从 `/input` 实时生成。
