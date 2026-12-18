---
name: patent-literature-search
description: 在给定有限语料（专利记录 JSON/CSV、USPTO 专利文本/PDF、科学对比文献）上做可追溯的专利与技术文献检索：规范化申请号/公开号/授权号/WO/EP 号码并标注类型混淆与 OCR 边界；按号码或主题（关键词+同义词+IPC/CPC+申请人）检索并给出逐词证据与锚点；只按语料内观察到的链接归并同族（明确非穷尽、不判断等同权项范围）；按来源定位权利要求版本并保留 OCR 标记；法律状态只在语料含官方登记数据时给出（否则 unknown/supplied_unverified/conflict）；记录来源与许可分级（绿/黄/红）、风险与人工复核步骤，产出候选集、报告与 result.json。适用于「查这件专利/它属于哪个族/权利要求是什么/现在什么状态/同主题还有谁在做/核对公开号与授权号/标注来源与授权边界」等请求。
---

# 专利与技术文献检索：找到文献，也保留筛选依据

在**给定的有限语料**上完成一次可复核的检索与核验：把每个号码归到正确的类型与规范形式；把每条
命中的来源、字段、锚点和证据词留下来；把「专利族 / 权利要求版本 / 法律状态 / 授权边界」四件事
分开处理，只陈述语料与官方材料支持的内容；对无法核验的字段保留不确定性并给出人工复核路径。
不联网、不查实库、不绕过付费墙、不预置答案。

## 何时使用

- 「用这个公开号找专利/这个申请号对应哪件/这件专利的同族有哪些/权利要求怎么写/现在有效吗/
  查一下这个技术主题的专利和文献/帮我做技术查新检索并列出筛选依据/核对来源与授权范围」。
- 输入：`/input/case.json`（case_id、查询、`output_contract` 等）、`/input/task.md`，以及 `/input` 下的
  专利记录（`.json/.jsonl/.csv/.tsv`）、PDF（USPTO 专利文本、科学论文）、纯文本资料。

**不适用**：实时/全库查新、侵权判定、自由实施（FTO）分析、专利价值评估、法律意见；不替代专利
律师。材料缺少官方登记数据时不得断言当前法律状态。

## 不可违反的规则

1. **先读后查**：完整读 `/input/task.md`、`work/case_facts.md`、`work/corpus_index.json`；查询对象
   （号码/主题）、范围（专利/论文/全部）、任何授权或展示限制以输入材料为准。不编造号码、标题、
   申请人、日期、权项或状态。
2. **只检索给定语料，不联网**：`query_date` 如实写「语料按提供时点/未记录」；未命中**不是**「不存在」
   的证据；主题检索是关键词/同义词/IPC 规则，不是穷尽式查新。
3. **号码类型必须分开**：US 申请号（`US 17/123,456`）、美国公开号（`US 2021/0123456 A1`）、美国授权号
   （`US 11,123,456 B2`）、WO 公开号（`WO 2021/123456 A1`）、EP 公开号（`EP 3 456 789 A1`）是不同标识。
   统一规范化（`reference/number_formats.md`）；在错误字段命中或被 OCR 合并/噪声影响时保留并标注
   （`kind_confusion`、`ocr_merged`、`ocr_noise`、`ambiguous_kind_grant_assumed`），不静默当作同一件。
4. **四件事分开**：① 身份（号码、类型、语料内观察到的同族链接）② 内容（标题/摘要/权利要求版本与
   锚点）③ 状态（法律状态只按官方登记）④ 授权（来源许可与可展示范围）。不得用公开号/授权号推断
   法律状态，不得用同族关系推断等同权项，不得把二手记录写成「官方著录项」。
5. **同族只写观察到的链接**：`family_map` 只来自语料中的 family 字段与文本提及（含反向链接标注
   `reverse_of_observed_link`）；必须写明「observed links only; not exhaustive」「simple vs extended
   family not determined」「claim scope equality not asserted」。不得声称族完整或各成员权项范围相同。
6. **权利要求逐字引用**：按来源分段（`1. … 2. …`），保留版本（`<file>_claims_v1` / `record_claims`）、
   来源锚点（`文件#pN#bM` 或 `文件#rowN`）与 OCR 边界标记（`ocr_boundary_merged_number`、
   `claims_section_inferred`、`claims_section_heading_not_found`）。无文本层的 PDF 标 `needs_ocr`，
   没有权项就写 `claims_not_available`，不补写、不改写权项。
7. **法律状态政策**：只有语料里带「官方登记」来源的字段才能写 `provided_official`；普通记录写成
   `supplied_unverified`（保留值但说明需回官方库核对）；没有就写 `unknown` 并给原因；多来源不一致
   记 `conflict` 并进风险表。不得凭公开/授权推断「有效/失效/审中」。不做实时状态查询。
8. **授权边界**：每个来源记录 `source_type`、`license`、`tier`（green/yellow/red）与 `allowed_display`；
   未声明许可默认保守（yellow/red，只做短摘录/元数据）；不全文转载受限库内容；不绕过付费墙、
   不上传受限数据、不输出凭据。
9. **候选可解释**：主题查询每个候选给出命中词、命中字段、字段权重、证据片段与锚点、`coverage`、
   分数；用 `ipc`/`assignee`/`exclude_terms` 过滤时记录被过滤文档与原因；无命中写 `no_hit_reason`
   与已尝试的同义词/范围；号码查询写解析结果、变体与 `kind_confusion`。
10. **风险与人工复核**：每个证据强度/标记（unknown 法律状态、OCR 边界、无权项、无文本层、缺失
    字段、kind confusion、语料有限）进入 `risk_register.json` 并给出 `manual_check`；全局风险至少含
    族非穷尽、权项范围未评估、非实时检索、无官方登记（如适用）。
11. **报告与结果同源**：`search_report.md` 由 `assemble_findings.py` 生成；数字（查询数、文档数、
    候选数、来源分级、法律状态计数）写入 `report_claims.json`；不手改报告数字。
12. **校验门禁**：`validate_outputs.py` 必须 `RESULT: PASS`（0 fail）才可交付；它**重跑**查询计划
    对比搜索结果的分数/证据/锚点，逐条核对权项=锚点原文、字段=语料值、同族=观察链接、法律状态
    政策、来源分级与报告必备声明。
13. **契约对齐**：`result.json` 必含 `case_id` 与 `output_contract` 的每个字段（值为 `/app/output` 下
    相对文件名）；无法自动映射时在 `query_plan.json` 写 `output_contract_map`。
14. **只写 `/app/output`**：中间产物在 `/app/work`（`corpus.json`、`extracted/`、`query_plan.json`…）；
    不写账号/密钥；不联网；不执行会改变外部状态的操作。

## 运行契约

| 项 | 约定 |
|---|---|
| Skill 目录 | `/skills/weekly-skill`（`SKILL.md`、`scripts/`、`reference/`、`templates/`、`examples/`） |
| 输入 | `/input/case.json`、`/input/task.md`、专利记录文件、PDF（文本层或需 OCR）、文本资料 |
| 工作目录 | `/app/work`（`corpus.json`、`extracted/`、`query_plan.json`、`search_results.json`、`findings.json`、`search_report.md`、`validation.json`） |
| 输出目录 | `/app/output` |
| 预算 | 64 次模型请求 / 900 秒 / 每次 16384 token；先跑通号码+核心主题查询再补全 |
| 资源限制 | 文本资源 ≤50 文件、单文件 ≤500KB、总计 ≤2MB、无符号链接；脚本仅用 Python 3 标准库 |
| 核心产物 | `corpus.json`、`corpus_index.json`、`query_log.json`、`search_results.json`、`candidate_set.csv`、`findings.json`、`family_map.json`、`legal_status.json`、`claim_versions.json`、`source_log.json`、`risk_register.json`、`search_report.md`、`report_claims.json`、`validation.json`、`search_audit.md`、`reproduce.sh`、`result.json` |
| 状态 | `ok`（校验通过+契约齐全）｜`partial`（校验 fail/契约缺字段）｜`failed`（无查询/无专利） |

## 工作流（按顺序执行，命令可直接复制）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
mkdir -p "$W" "$O"
```

### Step 0 — 环境与输入侦察（2 条命令）

```bash
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_case.py" --input "$I" --work "$W"
```

记下 `CASE_ID`、`OUTPUT_CONTRACT`（字段→期望文件名）、文件清单（pdf/record/text）与 record 表。
完整读 `/input/task.md`（每个案例的查询对象、范围与展示限制往往写在这里）与 `$W/case_facts.md`；
`case.json` 里若有 `queries` 会出现在 `case_facts.md` 并存入 `work/queries_from_case.json`。

### Step 1 — 构建语料

```bash
python3 "$SKILL/scripts/extract_corpus.py" --input "$I" --work "$W"
```

检查输出：`DOC <id> [type] … numbers=[…] blocks=… claims=…(n) legal=…`、`NEEDS_OCR_DOCS`。

- PDF 文本路线：`pdftotext` → `pypdf` → `PyMuPDF` → `pdfplumber` → 内置简单 PDF 提取器（未压缩/Flate
  文本流）；都没有时用运行时的 PDF 文本工具把每份 PDF 的文本（可带 `--- page N ---` 分页标记）写到
  `$W/extracted/<pdf 文件名>.txt`，再重跑 `extract_corpus.py`（方法记为 `external_text_file`）。
- 无文本层的 PDF 会标 `needs_ocr`/`text_layer_empty_or_tiny`，其号码/权项保持不可用（不编造）；
  有 OCR 工具时把 OCR 文本写入 `extracted/` 后重跑，并保留 `ocr_boundary_merged_number` 等标记。
- 记录行：别名映射（`publication_number`/`application_number`/`grant_number`/`title`/`assignee`/`ipc`/
  `abstract`/`claims`/`family`/`legal_status`/`license` 等；见 `reference/corpus_schema.md`）。同名
  专利来自多个来源时文档 id 加后缀（如 `US11123456B2#2`）并标 `duplicate_doc_id_renamed`，供冲突检测。

### Step 2 — 写查询计划 `$W/query_plan.json`

从 `$SKILL/templates/query_plan.template.json` 复制后按任务改写；若 `case.json` 已给 queries，
`work/queries_from_case.json` 可直接作为起点（首次 `search_corpus.py` 在缺计划时会自动用它生成）。

```json
{
  "queries": [
    {"id": "Q1", "type": "number", "value": "US 2021/0123456 A1", "note": "publication number"},
    {"id": "Q2", "type": "number", "value": "WO2021123456A1", "note": "OCR-merged WO form"},
    {"id": "Q3", "type": "topic", "terms": ["solid electrolyte", "lithium"],
     "synonyms": {"solid electrolyte": ["solid-state electrolyte"]},
     "ipc": ["H01M10"], "scope": "patents", "top_k": 10, "exclude_terms": [], "note": "solid electrolyte patents"}
  ],
  "query_date": "corpus as provided (no live query)",
  "scope": "all",
  "output_contract_map": {}
}
```

| 字段 | 说明 |
|---|---|
| `type` | `number`（号码查询）或 `topic`（主题查询）；缺省按是否给 `value` 判定 |
| number | `value`（原始写法，可为 OCR 合并/带噪声；脚本规范化并标注 flags） |
| topic | `terms`（必填；可为短语）、`synonyms`（`{term: [同义词]}`，同义词命中权重 ×0.6）、`ipc`（前缀过滤，如 `H01M10`）、`assignee`（子串过滤）、`scope`（`patents`/`papers`/`all`）、`top_k`（默认 10）、`exclude_terms`/`require_terms`（筛选并记录排除原因） |
| 全局 | `query_date`、`scope`、`output_contract_map`（`{契约字段: 已产出文件名}`） |

把任务里的每个问题映射为查询：号码问题逐个建 `number` 查询；「同主题还有谁在做/相关技术文献」建
`topic` 查询（专利范围与论文范围分开，或 `scope: "all"`）；范围/排除条件写进过滤字段，不要事后手工
删候选。

### Step 3 — 执行检索

```bash
python3 "$SKILL/scripts/search_corpus.py" --input "$I" --work "$W"
```

输出 `search_results.json`、`query_log.json`。检查：

- 号码查询：`canonical`、`kind`、`flags`；候选的 `matched_field` 与 `kind_confusion`；`NO_HIT` 时读
  `no_hit_reason` 与 `variants_tried`（不要改结果，先想是不是类型/格式问题）；
- 主题查询：`candidates`/`n_docs_considered`；top 候选的 `evidence`（term@field + anchor + snippet）、
  `coverage`；`filtered_out` 的过滤理由；无命中是否有合理原因（可加同义词/放宽 IPC 后重跑）。

### Step 4 — 生成核验结论与报告

```bash
python3 "$SKILL/scripts/assemble_findings.py" --input "$I" --work "$W"
```

输出 `findings.json`、`family_map.json`、`legal_status.json`、`claim_versions.json`、`source_log.json`、
`risk_register.json`、`candidate_set.csv`、`search_report.md`、`report_claims.json`。检查：

- `PATENT <id>: strength=… claims=… family_links=… legal=… flags=…`；
- `SUMMARY` 中的文档/专利/查询/候选/无命中/法律状态计数/来源分级/风险数；
- 报告的查询结果表、专利档案（字段表、号码表、同族观察链接、权项版本、法律状态）、来源与许可
  分级、风险表、限制是否完整。

### Step 5 — 校验门禁（工作区）

```bash
python3 "$SKILL/scripts/validate_outputs.py" --work "$W"
```

必须 `RESULT: PASS`。常见 `FAIL` 与修法：

| 报错 | 修法 |
|---|---|
| `search_recompute` | `search_results.json` 被手改或语料/计划变化后未重跑：重跑 `search_corpus.py`（再 `assemble_findings.py`） |
| `number_checks` | 查询号码写错类型或候选与语料不一致：核对 `task.md` 的号码写法与 `corpus_index.json`，改 `query_plan.json` 重跑 |
| `fields_vs_corpus` / `claims_vs_source` | 字段/权项与语料不一致：重跑 `assemble_findings.py`；不要改 findings |
| `family_map` | 同族链接不在语料中或缺少「not exhaustive/scope not asserted」：改回观察链接并重跑 |
| `legal_status_policy` | 把非官方记录写成了官方状态，或无依据地写 active/granted：改回 `supplied_unverified`/`unknown` |
| `source_log` / `risk_register` | 缺文档、缺分级/展示范围、缺全局风险：重跑 `assemble_findings.py` |
| `candidate_rows` | `candidate_set.csv` 与结果不一致：重跑 `assemble_findings.py` |
| `report` / `report_claims` | 报告缺查询/候选/声明或计数不一致：重跑 `assemble_findings.py`（不要手改报告） |

### Step 6 — 组装交付

```bash
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
```

输出 `STATUS: ok`（`RESULT: PASS`）才算完成。检查：

- `ls -l "$O"`：`search_report.md`、`candidate_set.csv`、`search_results.json`、`findings.json`、
  `family_map.json`、`legal_status.json`、`claim_versions.json`、`source_log.json`、`risk_register.json`、
  `query_log.json`、`report_claims.json`、`corpus.json`、`search_audit.md`、`reproduce.sh`、`result.json`
  及契约字段对应文件；
- `result.json`：`case_id`、每个 `output_contract` 字段、`queries`（含候选与 no_hit）、`patents`（号码、
  法律状态、证据强度、标记）、`source_tiers`、`legal_summary`、`risk_summary`、`artifacts`（sha256/bytes）、
  `sources`、`quality`、`uncertainty`、`limitations`、`change_log`；
- `STATUS: partial` 时看 `MISSING_CONTRACT_FIELDS` 与 `search_audit.md`，补 `output_contract_map` 或修
  校验失败项后重跑。

### Step 7 — 最终门禁（含契约）

```bash
python3 "$SKILL/scripts/validate_outputs.py" --work "$W" --output "$O"
```

必须 `RESULT: PASS`（同时核对 `result.json` 的 case_id、契约字段文件、status、queries/artifacts）。

### Step 8 — 收尾与异常

| 情况 | 处置 |
|---|---|
| PDF 无文本层 | 标 `needs_ocr`，其号码/权项不可用；用运行时 PDF/OCR 工具把文本写到 `$W/extracted/<pdf>.txt` 后重跑 `extract_corpus.py`；仍不可读则在 limitations 写明，不编造 |
| 带 OCR 噪声/合并的号码 | 规范化并保留 `ocr_noise`/`ocr_merged`；WO 合并写法（`WO2021123456A1`）标 `ocr_merged`；在报告与风险表提示回官方著录项核对 |
| 号码类型混淆 | `kind_confusion` 保留并给说明（查询是公开号但命中字段是授权号等）；不要静默合并，风险表加人工复核；按任务要求换类型重查 |
| 同族关系 | 只保留语料中的 family 字段/文本链接并标 `target_in_corpus`；缺官方族库时写「not exhaustive / simple vs extended not determined」；反向链接标 `reverse_of_observed_link` |
| 同号来自多个来源 | 文档 id 加后缀；法律状态不一致 → `conflict` 进风险表；同族链接分别保留，不合并成一条 |
| 法律状态 | 无官方登记数据 → `unknown`；记录里有状态但非官方 → `supplied_unverified` 并保留值+日期；只能用「需回官方登记库核对」的措辞 |
| 权利要求缺失/分段失败 | `claims_not_available` / `claims_not_segmented`；进风险表；不补写权项；如需范围判断请在限制里说明未做 |
| 主题查询无命中 | 如实 `no_hit_reason`；检查同义词、IPC 前缀、scope、assignee、排除词；必要时加同义或放宽前缀重跑，并说明改动 |
| 多个候选并列 | 分数相同按 coverage、doc_id 稳定排序；在报告中列全 top_k 与证据；不要只留一个 |
| 名称/日期/申请人缺失 | 字段表标 `not_available` 并在风险表给 `manual_check`；不猜测 |
| 记录/PDF 字段名不熟 | 看 `reference/corpus_schema.md` 的别名表；仍无法映射的字段会出现在 `case_facts.md` 与 corpus 的 text block，可在 report.limitations 说明 |
| SQLite/其他二进制 | 本 Skill 不依赖数据库；记录文件先导出为 JSON/CSV 或复制到 `/input` 文本文件（不联网） |
| 契约字段无法映射 | 在 `query_plan.json` 写 `output_contract_map: {field: 已产出文件名}`；否则 `result.json` 记 `contract_missing` 且 `status=partial` |
| 时间不足 | 先跑通号码查询 + 关键主题查询 + findings + 校验 + 组装（`status=ok`），再补查询；未完成项写 limitations |

### 效率建议（64 请求 / 900 秒内）

- Step 0–1 共 2 条命令；用 read 读 `task.md`、`case_facts.md`（1–2 次）与 `corpus_index.json`；
- 写 `query_plan.json` 1 次；`search_corpus` → `assemble_findings` → `validate` → `assemble` → `validate --output`
  各 1 次；按报错改计划重跑（秒级、确定性）；
- 不要手写报告/候选表/结论文件——都由脚本生成；报告已含查询结果、专利档案、来源分级、风险与限制。

## 本地自检

```bash
python3 "$SKILL/scripts/selfcheck.py" --work /app/work/_selfcheck
```

合成语料（自造 6 条专利记录，含一条错放号码字段的记录、一条同号冲突法律状态记录；3 份合成
USPTO 式 PDF：普通文本层+3 项权项、OCR 合并 WO+2 项权项、无文本层 PDF；2 篇对比文献）：
8 个查询（5 个号码 + 3 个主题，含 OCR 合并号、类型混淆、IPC 过滤、无命中）、号码规范化、候选排序、
证据锚点、权项逐字引用、同族观察链接与 caveat、法律状态 unknown/supplied_unverified/conflict、来源
许可分级、风险表、报告、校验与负例（改分数、改权项、无官方数据却写 Active、编造族链接、删 caveat、
删候选行、未映射契约字段、无文本 PDF 的 OCR 文本回填）与空输入。预期 `RESULT: PASS (87/87 checks)`。

## 文件分工

| 路径 | 作用 |
|---|---|
| `scripts/probe_env.py` | Python/PDF 文本路线/OCR 工具探测 → `work/env.json` |
| `scripts/discover_case.py` | 分类 `/input` 文件（pdf/record/text）、读 case_id/`output_contract`/`queries` → `discovery.json`、`case_facts.md` |
| `scripts/patent_numbers.py` | 号码解析/规范化/基号比较/抽取：US 授权/公开/申请、WO、EP、其他；OCR 修复与合并标记；类型推断与歧义标记 |
| `scripts/extract_corpus.py` | 专利记录别名映射→文档（号码/字段/权项/同族/法律状态/许可）；PDF/文本→分页分块锚点、号码提及、权项分段、OCR 边界；`extracted/` 外部文本回填；同文档 id 去重；反向观察链接；`corpus.json`/`corpus_index.json` |
| `scripts/search_corpus.py` | 查询计划执行：号码规范化+基号匹配+类型混淆；主题打分（字段权重/同义词/覆盖率）、证据片段与锚点、过滤/排除、无命中原因、query_log |
| `scripts/assemble_findings.py` | 字段表（来源定位/不可用）、同族观察图（非穷尽/范围未断言）、权项版本、法律状态政策与冲突、来源许可分级、风险登记、候选行、`candidate_set.csv`、`search_report.md`、`report_claims.json` |
| `scripts/validate_outputs.py` | **独立重跑**查询并对比结果；字段/权项/族/法律状态/来源/风险/报告声明/契约校验 → `validation.json` |
| `scripts/assemble_outputs.py` | 复制产物、`search_audit.md`、`reproduce.sh`、契约映射、`result.json` |
| `scripts/caseio.py` | `output_contract` 字段→产物映射 |
| `scripts/datalib.py` | 文本/表格读写、sha256、JSON 工具 |
| `scripts/selfcheck.py` | 合成语料端到端自检（87 项） |
| `reference/number_formats.md` | 号码格式、规范化规则、歧义/OCR 处理 |
| `reference/query_and_scoring.md` | 查询构造、打分权重、证据/覆盖率、过滤与无命中 |
| `reference/source_policy.md` | 来源与许可分级、可展示范围、法律状态政策、禁用表述 |
| `reference/corpus_schema.md` | 记录/PDF 的字段别名、文档结构、锚点与 OCR 边界含义 |
| `reference/quality_checklist.md` | 交付前检查表（对应校验项） |
| `templates/query_plan.template.json` | 查询计划模板 |
| `examples/synthetic_case/`、`examples/example_output/` | 合成输入（合成 PDF 由 selfcheck 生成，包内仅文本）与实际输出 |

## 限制

- 检索只在提供的有限语料上进行；不是实时专利库/网络检索，未命中或候选少不能说明不存在或没有
  其他现有技术；主题打分是词项/同义词/IPC 的确定性启发式，不是语义检索，也不是法律意义上的查新。
- 号码解析覆盖 US 申请/公开/授权、WO、EP 与常见两字母局码的规则化形式；对非常规/旧式格式可能
  落到 `other` 并标 `unknown_kind`，需人工核对。
- PDF 文本提取依赖文本层；无文本层需 OCR（运行时工具或外部文本回填）；OCR 合并/噪声会被标注，
  但无法自动保证与官方文本逐字一致——需回官方文件核对。
- 同族只基于语料观察链接；不查询官方族库，不判断简单族/扩展族，不比较权项范围；法律状态仅按
  语料是否含官方登记数据；不提供侵权/FTO/有效性/可专利性结论。
- 来源许可分级基于材料中声明的许可/来源类型；未声明时保守处理；不全文转载受限内容、不绕过
  付费墙。不预置任何正式案例答案；3 个固定案例在平台运行时由本 Skill 从 `/input` 实时生成。
