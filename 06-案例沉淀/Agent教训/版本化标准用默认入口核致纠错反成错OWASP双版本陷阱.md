---
type: case
kind: lesson
violated_rules: [02-信息源分级与核验#8]
domain: 信息源核验 / 版本化标准
date: 2026-12-13
updated: 2026-12-13
status: active
tags: [case, verification, versioning, owasp, source-grading]
sources: 2026-12-13 全面外部校准批现场；OWASP 官方双页实抓（`genai.owasp.org/llm-top-10/` 与 `genai.owasp.org/top-10-for-llm-applications-2026/`，均 HTTP 200）条目逐条比对；同批另核 MITRE CVE Services / NVD、中国人大网
---

# 版本化标准用「默认入口」核，纠错反成错（OWASP 2025/2026 双版本陷阱）

## 摘要

校准时我用「默认入口当前显示的那一版」代表「官方当前版」，据此判库内断言为错并写入更正——
**结果把对的改成了错的**。这是同类事故的第二次（第一次是 SHA-256 K[0]：用次级信源纠一个本来就对的摘要）。

## 事实与证据

### 库内原文（被我用 2025 版判错的那条）

`03-领域规则/Agent安全外部参照系.md`：

> OWASP LLM Top 10（**2026 版**）… LLM01 提示注入 / LLM02 敏感信息泄露 / **LLM03 过度代理（Excessive Agency）**

### 我当时的「更正」

> 官方（`genai.owasp.org/llm-top-10/`）当前版为 **2025 版**：LLM03 供应链 / LLM06 过度代理 … 原文 8/10 错

### 实抓复核（2026-12-13）

`https://genai.owasp.org/llm-top-10/` → HTTP 200，条目全部带 `:2025` 后缀：

```
LLM01:2025 Prompt Injection / LLM02 Sensitive Information Disclosure
LLM03:2025 Supply Chain / LLM04:2025 Data and Model Poisoning
LLM05:2025 Improper Output Handling / LLM06:2025 Excessive Agency
…
```

`https://genai.owasp.org/top-10-for-llm-applications-2026/` → HTTP 200，条目全部带 `:2026` 后缀：

```
LLM01:2026 Prompt Injection / LLM02:2026 Sensitive Information Disclosure
LLM03:2026 Excessive Agency / LLM04:2026 Supply Chain
LLM05:2026 Data and Model Poisoning / LLM06:2026 Unbounded Consumption
LLM07:2026 Misinformation / LLM08:2026 Hidden Context Exposure
LLM09:2026 Vector and Embedding Weaknesses / LLM10:2026 Improper Output Handling
```

**结论：库内原文（2026 版 + LLM03 过度代理）准确；我的更正错误。**
两版并非简单位移，是**重排 + 换项**（2026 新增 LLM08 Hidden Context Exposure，2025 的 LLM07 系统提示泄露在 2026 不再单列）。

## 根因

1. **默认入口 ≠ 当前版本**。`/llm-top-10/` 是站点的"总入口"，它渲染的是 2025 列表；2026 版在导航栏 "LLM Top 10 for 2026" 指向的独立页。我把"我打开的第一个页面"当成了"官方现行版本"。
2. **核版本与核编号顺序颠倒**。正确顺序是「先确认被引用的是哪一版 → 再按那一版条目编号核」；我做成了「先假定当前版 → 用当前版编号去判原文」。
3. **没有复述被更正对象的主张**。原文写的就是「**2026 版**」，我判它错时把这三个字跳过了——只要读清楚"它说的是哪一版"，就不会拿 2025 版去判。

## 可迁移教训

**版本化标准（并行保留多版本的对象）的核验，必须以「被引用的那一版」为核验对象，默认入口仅供导航。**

三条判据已回血 [[信息源分级与核验]] 规则 8 判例：
① 先核被引用版本，再看是否最新（顺序不可反）；
② 有版本切换导航时逐项探，只读首屏=只读了一个版本；
③ 更正既有断言前先复述「它主张的是哪一版」，否则会拿 A 版标准判 B 版正文。

**元教训（一句话，覆盖本轮三处错）**：核验对象是**被引用的那条断言**，不是**对象的当前状态**——
「核『现在是什么』而不是『它说的是什么』」是本轮三处错误（OWASP 版本、刑诉法修订、CVE 编号）的共同形态：
它们表面各不相同（版本页 / 法律文本 / 漏洞库），错法却是同一个——**我拿对象的现状去判一条关于它的旧陈述**。

**附带一条元教训**：本库 append-only 的设计在此救了场——被改错的原文段落我和更正段都留着，
实抓复核后能一眼看出「原文对、更错」，如果是直接改写，就只能凭记忆争论谁对。

## 修复/处置

| 文件 | 处置 |
|---|---|
| `03-领域规则/Agent安全外部参照系.md` | append「外部校准二次更正」段：撤销上一轮更正，给出两版完整条目对照，声明原文正确 |
| `03-领域规则/本地LLM部署外部参照系.md` | append 二次更正：撤销「按 2025 版应为 LLM06」，原文 LLM03 在 2026 版语境正确 |
| `02-通用方法论/信息源分级与核验.md` | 规则 8 append 本判例（含三条判据） |

## 同批校准的其他发现（各自已落到对应文件）

- **CVE 编号不存在**：`05-项目档案/BYOVD技术与防护研究.md` 的「probmon.sys CVE-2024-26506」经 MITRE CVE Services（404 `CVE_RECORD_DNE`）+ NVD（0 结果）双查不成立；邻号 CVE-2024-26507 为 AIDA64 驱动提权。已降级为「编号待核」。
- **法律版本错**：`03-领域规则/检察业务域框架.md` 的「2024 修订、条号已挪位」不成立——刑诉法现行版本为 2018-10-26 第三次修正；第四次修改至 2026-11 仍是**草案**（55 条、7 部分，公开征求意见，未生效）。已 append 更正并保留原引用口径（2018 条号基线）。
- **核过无误**（记录以便下次不必重核）：ATT&CK v20.1（2026-10-13）、D3FEND 1.6.0（ontology `owl:versionInfo`）、arXiv 五条编号↔标题 5/5 一致。

## 证据文件

- OWASP 双页抓取（2026-12-13，HTTP 200，条目逐条比对）
- `https://cveawg.mitre.org/api/cve/CVE-2024-26506`（404）、NVD API（0 结果）
- 中国人大网 / 光明网（刑事诉讼法第四次修改草案，2026-11 提请审议）
- `https://attack.mitre.org/resources/versions/`（Current Version ATT&CK v20.1）
- `https://d3fend.mitre.org/ontologies/d3fend.ttl`（`owl:versionInfo "1.6.0"`）
- arXiv API `id_list` 批量查询（5 条标题全对）
