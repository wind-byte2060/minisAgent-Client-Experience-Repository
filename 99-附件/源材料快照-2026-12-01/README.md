# 源材料快照 2026-12-01：LLM/Agent 系统提示词外部档案

用户指定来源，2026-12-01 抓取。两源均为**外部活材料**：本快照是当日横截面，不追更；引用结论必须带获取时间戳（见 03 层 [[LLM系统设计外部借鉴源]]）。

## 源 1：CL4R1T4S（GitHub）

- 仓库：`elder-plinius/CL4R1T4S`（独立社区 / 个人维护，非厂商官方）
- 快照：`CL4R1T4S/repo/`（浅克隆，head `93a584765460c2fb0ad58380bba476f2149df138`，2026-12-01）
- 内容：26 家厂商/产品目录（ANTHROPIC×17、OPENAI×18、XAI×7 等），82 文件 8.2MB；主体是系统提示词全文，含工具定义 JSON（`OPENAI/Codex_Desktop/*_Tools.json`、`ZAI/ZCode/Tools.json`、`WINDSURF/Windsurf_Tools.md`、`CURSOR/Cursor_Tools.md`）
- 许可证：**AGPL-3.0**（LICENSE 原件已随快照保留在 `CL4R1T4S/repo/LICENSE`）
- 内容性质：leak/extract（部分为官方披露）。**厂商素材、非官方渠道**——信息源分级按「独立社区归档（厂商素材）」，声明强度封顶于渠道核验级，不表述为厂商官方确认的设计意图。

## 源 2：phistory.cc（网站）

- 站点：`https://phistory.cc/`（独立社区，活档案；未见 LICENSE，robots `index,follow` 仅允许索引；本仓为**个人备份渠道而非分发渠道**，快照随仓公开可访问属「本地非商用研究材料上链」，非来源站点原始权利授权范围（12-01 审计 F-3 风险注记，仓主知情接受））
- 快照：
  - `phistory/manifest.json`（4.2MB，自网站内嵌 manifest 原样提取：15 agent × 24 variant 的版本序列、fingerprint、逐版 diff 行数、change level、zh-CN 翻译索引）
  - `phistory/phistory-index.json`（912KB，派生索引：**全部 1985 个版本快照**的 agent/version/variant/model/发布时间/捕获时间/行数/变更级别/全文 URL）
  - `phistory/latest-fulltext/`（24 文件 1.5MB，15 个 agent 各 variant 最新版的提示词全文）
- 数据形态：manifest 嵌在首页 HTML 的 `<script id="manifest">` 里（无独立 manifest.json，站点 404），全文按需抓 `https://phistory.cc/<manifest 中 prompt 路径>`（curl 200 验证；Python urllib 默认 UA 会被 403，须带浏览器 UA 或用 curl）
- 覆盖 agent：claude-code、codex、dsh（DeepSeek Harness）、antigravity、claude-tag、grokbot、grok（Grok Build）、kimi-code、mimo、openclaw、hermes、kimi、opencode、pi、omp（Oh My Pi）

## 文件清单

全量文件与体积：`_清单.txt`（109 行）。

## 合规边界（本库 LICENSE）

小范围非商用研究可用、须注明来源（本 README 即来源标注）；机器/AI 用途一律禁止——本快照仅供本库研究引用，不得进训练/RAG 管线。

〔第三方快照例外（LICENSE 第四节例外 2，2026-12-01 审计 F-1 定版）：本目录为第三方内容，本仓自定义许可的「严禁商用 / 禁止 AI 训练」条款不追加约束本目录；CL4R1T4S 按上游 AGPL-3.0 原件（`CL4R1T4S/repo/LICENSE`）处理，phistory 按来源站点原始权利边界处理。**本仓为仓主个人异地备份渠道（非分发渠道）**：仓主主观上无二次分发故意，仅以个人异地备份为目的；第三方内容随仓公开可访问，客观上亦不构成对来源方的主动再分发（属研究材料上链的知情留存）；来源自述「本地非商用研究」的边界由仓主知情接受（风险留痕），外部摘用该内容的定性归其上游许可/站点条款，与本仓许可无关。〕
