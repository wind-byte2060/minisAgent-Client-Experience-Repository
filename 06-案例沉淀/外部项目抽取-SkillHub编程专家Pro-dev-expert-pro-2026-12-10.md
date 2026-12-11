---
type: archive
scope: SkillHub 商店技能包 dev-expert-pro v1.1.0（编程专家 Pro）包体事实 + 完整性核验方法 + 商店分发模型抽取——用户指令「看看这个 沉淀到库（不是安装skills）」（2026-12-10）
kind: 技术抽取档案
sources: skillhub.cn 公开商店页（SPA，页内数字均为店方/算法自报口径）+ 包体 zip（api.skillhub.cn 下载接口实测，sha256 b84d76d6ff324459…前 16 位）+ file API 60 路径并发探测 + COS 桶直连抽验（全部 2026-12-10 获取，资源面=活对象，版本升级即变，3 个月后再核）。**信源档声明**：商店社区件（第三方发布者 @indiv-integrator，AI 评分 3.7/5 为店方算法自报，双实验室安全审核报告为店方口径），非官方/独立验证；包内许可声明三档边界按源方口径记录，本档案不升格为许可核验结论（→ [[多源许可合规纪律]] 规则 2 三标注）。
updated: 2026-12-10
status: active
tags: [skill, supply-chain, skillhub, packaging, extraction, integrity]
---

# SkillHub 编程专家Pro（dev-expert-pro v1.1.0）抽取档案（2026-12-10）

> **定位**：一次「商店技能包要不要进库」的判层抽取——包体事实面驻本档案，可迁移控制结构（商店包完整性核验方法）回血 02 规则 10 判例，商店分发模型面挂 03 参照源 #7（agent 供应链 ASI04 映射实例）。本档案不内化 60 个资源文件内容，只留清单指针+哈希面（资源全集活对象，逐文件内容本机暂存 /var/minis/workspace，session 级，不入公开仓——第三方快照进 99-附件须用户明确要，走 [[多源许可合规纪律]] 规则 2 三标注）。

## 1. 商店分发模型面（12-10 实测通道结构）

| 面 | 事实 | 坑/判语 |
|---|---|---|
| SPA 壳假成功 | `skillhub.cn/api/v1/download?slug=…` 对裸 curl 返回 HTTP 200 + text/html 7371B（SPA 壳，含 `<title>SkillHub</title>`）——**按状态码判「下载成功」会拿到 HTML 壳当 zip** | 下载件必过文件类型核验（zip magic `PK`），状态码 200 ≠ 目标文件 |
| 真实后端 | API 域名 `api.skillhub.cn`（前端 bundle 内 `getApiBaseUrl()` 按 hostname 分派），zip 端点 `/api/v1/download?slug=&version=&tag=&namespace=` | 页面 HTML 里的 `href` 端点走 SPA 路由回壳，真接口须换 API 域 |
| 资源逐文件面 | `/api/v1/skills/{slug}/file?path=&version=` → 302 重定向 COS 公开桶 `skillhub-1388575217.cos.accelerate.myqcloud.com/skills/281519/dev-expert-pro/1.1.0/files/{path}`（直连 200 可读）；不存在路径 → 404 `{"error":"file not found"}` | 访问控制面=无鉴权公开桶（时点快照）；桶路径 302 Location 可留作追溯指针 |
| 入口/资源分层分发 | 下载 zip=入口层 5 文件；全部资源（references 58 + scripts 2=60 路径）只在 file API/COS 面 | 完整性核验对象=「zip ∪ API 资源面」双件，见 §3 |
| 引导链（install/skillhub.md 官方件） | `curl -fsSL <COS 安装脚本> \| bash`（含交互式「是否设为 SkillHub 优先安装源」询问 + AskQuestion 指令）——商店自引导 CLI 进 shell | 第三方 CLI+安装脚本入宿主 shell=agent 供应链 ASI04 的最低配面：只记录不执行；「优先源采纳」类会话内策略指令须人工过目后才进纪律面 |

**页面前端自报数字分栏**（→ [[自报数字分栏纪律]]，页面算法/店方口径，非包体实测）：预估消耗 14.5K tokens / 下载 263.9 万次 / AI 评分 3.7 优秀 / 科恩实验室+云鼎实验室「安全无风险」双报告 / 内容指纹+数字签名（页内展示，本档案未验签）。包体实测面（§2）与上述全部分离。

## 2. 包体事实面（zip 解包逐件，12-10）

- **zip 本体**：5 文件 11974B 解包后（SKILL.md 7646 / THIRD_PARTY_NOTICES.md 2307 / LICENSE.md 1253 / _skillhub_meta.json 661 / _meta.json 107）；zip 文件 sha256 `b84d76d6ff324459…`（前 16，全量本机留档）。
- **frontmatter 面**：name=dev-expert-pro，version 1.1.0，canonicalName=@indiv-integrator/dev-expert-pro（namespace indiv-integrator，页面 slug 写 @user_e6857b8c——**页面展示 slug 与 canonical namespace 不一致**，按 _meta.json 机器面记 indiv-integrator）；_meta.json publishedAt=2026-11-24 13:46 +08。
- **规模宣称 vs 登记面**：SKILL.md 路由表宣称「原 19 主专题及 46 份完整目录」+ THIRD_PARTY 宣称「46 份工程专题、31 份 Python 辅助源码、62 份平台/探测资源」（源方口径）；包内 integration-map.json 实测 registry_version=1、topics 57、解出引用路径 60（references 58 + scripts 2）——**宣称数字与登记面有差（46 vs 58），引用按登记面，源方自述数字只作分栏佐证**（与 [[多源许可合规纪律]] 12-10 罪名 KG「自报 202 实测 201」判例同型）。
- **许可三档（源方自述，随引不升格）**：① 集成入口/索引/适配=MIT（LICENSE.md，Copyright 2026 AKE）② 上游「编程专家 2.0.3」=原作者 MIT 声明（保留署名，许可材料 licenses/dev-expert-MIT.txt 在 file API 面，zip 内无）③ 鸿蒙/微信平台资源=「未附已独立核验的统一再分发许可证…平台审核状态也不构成许可证明」（THIRD_PARTY_NOTICES 原文口径）——三档边界记录完整，是包内卫生面较好的实例。
- **卫生面缺陷**：`_skillhub_meta.json` 内嵌发布者本机 `iconLocalPath: "C:\Users\HP****\.workbuddy\skills\dev-expert-pro__skillhub\_icon.png"`（Windows 本机路径+用户名，§11 样式脱敏记 HP****）与 `installedAt=2026-10-21 11:51 +08`（发布者本机安装时点早于 publishedAt 54 天，说明包体为存量件再发布）——**商店件公开 zip 混入发布者本机 PII，属发布卫生判例**（全量值本机留档 /var/minis/workspace/dev-expert-pro/_skillhub_meta.json，不入公开仓）。

## 3. 完整性核验面（方法，已回血 02 规则 10 判例）

12-10 实测三栏：

| 栏 | 对象 | 结果 |
|---|---|---|
| 入口完整性 | zip 内 SKILL.md/frontmatter/LICENSE 三件 | 全在，入口层合格 |
| 资源清单一致性 | integration-map 57 topics + SKILL.md 自引 13 路径，去重 60 条对 file API 并发探测（ThreadPool 10） | **存活 60 / 缺失 0**（总字节 678907≈663KB，references 651KB+scripts 12KB） |
| 分发通道可恢复面 | 抽验 3 条（threat-modeling.md 等）302→COS 直连 200 + 负向对照（zzz-does-not-exist.md）404 JSON | 通道活，缺失件有逐文件恢复通道 |

**判语结构（可迁移）**：商店技能包完整性=入口层 ∪ 资源清单一致性 ∪ 分发通道可恢复面三栏，缺一栏不判「包完整」。本例结论=**zip 件 0 资源附件，但 API/COS 面全存活——分发模式而非损坏**；若三栏第二栏出现缺失且第三栏无恢复通道，才判「资源面不完整」并封顶「仅入口层可用」。清单指针：60 路径+字节数+总面值 manifest 驻本机暂存 /var/minis/workspace/resource-manifest.json（session 级；第三方清单件入公开仓 99-附件须用户明确要，走 [[多源许可合规纪律]] 规则 2 三标注）。

## 4. 判层去向与不外化清单

- 可迁移控制结构 → [[Agent技能工程纪律]] 规则 10 判例（商店包三栏完整性核验+zip magic 假成功+清单一致性）；
- 商店分发模型/供应链面 → [[Agent安全外部参照系]] 参照源 #7（ASI04 agentic 供应链的商店实例映射，12-10 挂）；
- 许可三档/卫生面 → 本档案 §2 驻档，[[多源许可合规纪律]] 规则 2 三标注的正面实例（本包三标注齐全，可作「合格样本」对照 12-10 罪名 KG 双仓「未见 LICENSE」负面样本）；
- **不内化**：60 资源文件正文（活对象+第三方快照双边界）、页面前端自报数字（只分栏记录）、skillhub CLI 安装链（只记录不执行）；
- **不安装**：用户指令「沉淀到库（不是安装skills）」，本客户端 skills 目录零写入，/var/minis/skills 未动。

## 5. 时效与追溯

- 资源全集=活对象（COS 桶，v1.1.0 时点 60/60 全存活 678907B）；版本升级/下架即变，3 个月后再核（同 #6 模型卡活文档口径）。
- 追溯指针：zip sha256 前 16 `b84d76d6ff324459`（全量本机）/ 桶路径 `…/skills/281519/dev-expert-pro/1.1.0/files/` / file API 端点 / publishedAt 2026-11-24 +08。
- 本机暂存（session 级）：zip 原件+解包件+probe 结果清单+逐文件 sha256，路径 /var/minis/workspace（dev-expert-pro.zip / dev-expert-pro/ / probe-result.json / resource-manifest.json）。
