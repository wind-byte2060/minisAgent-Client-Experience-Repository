---
type: case
kind: incident
domain: LLM 客户端协议 / 中间层转换
date: 2026-11-27
updated: 2026-12-03
status: active
sources: 旧会话导出 bc60b406（messages.json 77 条，已转存 /var/minis/shared/agnes-400-case/）
tags: [case, llm-client, openai-responses, serialization, controlled-experiment]
---

# Agnes 3.0 图片工具结果序列化成 `type:"unknown"` 块致 400（图片会话发不出）

## 摘要
Minis 调 Agnes 3.0 Flash 时，只要会话历史里出现过**真正的图片内容块**（`read_image` 结果 / a11y 截图工具结果），后续所有发送都 400；纯文本会话正常，切 2.5 Flash 正常（**12-03 build48 实测证伪**：2.5 图片面同样 400，见 D 项状态更新与 A 项注记）。
**根因**：Agnes 提供方走 OpenAI Responses 协议（`useResponsesAPI: true`）。Minis 重建历史请求体时，图片工具结果块在 OpenAI 方言下映射失败，落成一个字面量 `type:"unknown"` 的内容块；Agnes 3.0 对 content part 的 `type` 是严格白名单（text/thinking/image_url/video_url/audio_url/input_audio/tool_reference），`unknown` 谁都不是 → 所有 union 分支全失败 → 400。2.5 当时宽容（走纯文本路径或不严格）故正常（**11-27 结论系非实测推测：当时 5 轮受控实验全在 3.0 上跑，2.5 仅有模态位旁证；12-03 首次实测 2.5 发图即 400，同形 unknown，证伪**）。
**结论**：缺陷在 Minis 客户端的块序列化层，与图片文件是否在盘、配置模态位无关。旧会话救不回（unknown 块永远带在路上）；图片类工作走 2.5（**12-03 已证伪，改走 B 项流程规避**），根治需给 OpenMinis 报 bug（已报 #622）。

## 事实与证据（可核对）

### 配置层硬事实
| 项 | 值 | 排除项 |
|---|---|---|
| 提供方「通用助手」 | OpenAI 型，`customBaseURL=https://apihub.agnes-ai.com/v1`，`useResponsesAPI: true` | 走 Responses 协议而非 /chat/completions |
| 3.0 vs 2.5 | 同 provider / 同 key / 同 Base URL / 同模型名拼写 | 密钥、网络、Base URL、模型名全部排除 |
| 两模型模态位 | `agnes-3.0-flash` 与 `agnes-2.5-flash` **均**含 `image_input` | 排除"配置说 3.0 不能收图"假设 |

Agnes 允许的 content part type 白名单：`text / thinking / image_url / video_url / audio_url / input_audio / tool_reference`。400 报 20+ 条是 pydantic 对同一错值逐个 union 分支重试的**噪音**；真正致命的只有一条——`content` 数组里第二块 `type` 字面量是 `"unknown"`。同条 user 消息 `role` 报"不在白名单"是连带输出（user 本应走 UserParam），修掉 unknown 块后 role 自然消失。

### 5 轮受控实验（顺序即因果链）
| # | 实验 | 结果 | 排除了什么 |
|---|---|---|---|
| 1 | 新会话 + 纯文本 | 通过 | 排除"新会话也 400 → 基础协议/模型名"；排除历史污染前的密钥网络假设 |
| 2 | 旧会话（含图片工具结果）+ 纯文本 | 复现 400，原文仍是 `unknown` | 锁定"历史上下文被 unknown 块污染" |
| 3 | 把占位 PNG 放回原路径 + 重发 | 仍 400，形状不变 | 排除"文件被 app 清理、读不到而降级"假设（I/O 层） |
| 4 | 本会话 + 截图 JSON 以**文本**进历史 | 通过 | 证明纯文本承载截图信息不炸，问题在"块"不在"文字" |
| 5 | 同会话补一次**真实** `read_image`（文件在盘） | 立刻再 400 | 一锤定音：缺陷在块序列化本身，与文件在盘与否无关 |

**保留意见**：Test 3 的占位 PNG 放在共享目录，但 a11y 截图实为按会话存放（`host_path` 指向 `minis-sessions/<id>/attachments/screenshots/`），占位未必落在旧会话可读处——但 Test 5 已绕开此歧义，I/O 假设整体出局。

## 分析链
- **观察**：400 的报错形状——`content=[{type:text,...}, {type:unknown}]`——与历史里图片工具结果（`[Tool result: <png path | dims | bytes>]`）重建后的块数组形状**一模一样**，第二块本应是图。
- **机制**：Minis 客户端把历史图片块经 OpenAI 方言序列化成 Responses 请求体时，该块类型映射失败，产出字面量 `"unknown"`（是固定 fallback，不是现读文件读失败落的——由 Test 5 证实：文件明明在盘仍 400）。Agnes 3.0 严格白名单校验直接拒。
- **已证实**：触发块 = 真实图片内容块；缺陷位置 = 客户端序列化层；旧会话不可自愈（unknown 块常驻历史）。
- **推测（未拿到请求体，用户明令不假装能查）**：`unknown` 是 Minis 序列化器对"该方言无法表示的块类型"的统一 fallback 值。验证需抓真实出网请求体（本机 minis-model-use 对 3.0 不可用，list 返回 0 模型），故止于此。

## 可迁移教训（泛化，不绑定 Agnes/Minis）
1. **同型对照隔离"序列化层 vs I/O 层"**：一个中间层缺陷常同时可归因于"数据源坏了（文件没了）"或"转换器坏了（序列化错）"。用"补回数据源仍复现"一刀切掉前者——本案例 Test 3/5 就是干这个。数据源修复不改变报错形状 → 锅在转换层。
2. **配置模态位是"声称端"不是"证据端"**：两模型都标 `image_input`，只证明配置层*认为*能收图，不能证明实际序列化出的块类型在服务端白名单内。声称（配置）与证据（真实报文）分两级，别把配置当报文。
3. **union 校验噪音要归约**：pydantic 对 union 逐分支重试会把一个错值刷出 20+ 条报错。读 400 时先归约到"最小致命错"（此处 = `unknown` 块），别被连带输出（role 那条）带偏。
4. **不可自愈的污染要认止损**：unknown 块一旦进历史，该会话在该模型下永久 400。处置 = 换宽松模型救活或弃用，不在这条会话里继续修。
5. **看不到就明说**：用户明令不假装能查请求体；推测项标"未拿到请求体"，不升格为已证实。

> 教训留存：①②④⑤ 本案例内留存（用户选择不回血 02 层，仅作本地教训）；③ 呼应[[证据控制链]]（证据归约 / 最小致命错）；"配置≠证据"亦呼应[[可信度分层]]。

## 领域规则关联（kind: incident，2026-12-01 起必填）
- 04 层 SOP：[[LLM协议序列化层故障定位SOP]]（04 层自本案例抽象，含 5 轮受控实验法）
- 03 层：[[LLM系统设计外部借鉴源]]（协议转换层缺陷定位的对照参考）

## 修复/处置
- **A 立即可用（本案例）**：图片/a11y 截图类工作走 Agnes 2.5 Flash；3.0 会话禁带真实图片块（`read_image`、截图工具结果入历史即污染）。旧会话 3.0 下弃用或切 2.5。【**12-03 失效**：build48 实测 2.5 图片面（user-attached 发图）同样 400 unknown，A 项"切 2.5 救活"不成立；图片类工作改走 **B 项流程规避**（读图只取元数据/结论入文字、即弃图块会话），3.0/2.5 均不得带真实图片块入历史。】
- **B 流程规避**：短命附件（截图）读完立刻把关键信息写进**文字**结论，附件被清理后旧会话不再 400；截完图马上新开会话继续。
- **D 已提交**（2026-11-27 11:27）：OpenMinis issue [#622](https://github.com/OpenMinis/OpenMinis/issues/622)「Bug: image tool-result blocks serialize to a literal type:"unknown" content part under the OpenAI Responses protocol → 400, session permanently unrecoverable」已开（标签 bug/triage，state open），证据包 evidence-agnes-400.zip 已附。跟踪：维护者回复/fix 后回补本案例与 [[动作-效果分离与验证纪律]] 口径（声明强度随证据层级封顶：当前仍"已提交未修复"，不得表述为"已解决"）。
  - **状态更新 11-29**：维护者 wsvn53 于 11-28 12:11 UTC 给 #622 打标签 **`fixed` + `needs-verification`**（state 仍 open，0 评论，无关联 PR/commit 交叉引用）。按信息源分级：`fixed` 属维护者主张（非独立验证）；且公开 release 停在 `0-beta-build47`（=1.16-beta.9，本 issue 报的正是 47 版本）→ **修复尚未进任何公开 build**。待 48+ 或下个 beta 出来后用 5 轮受控实验法验证，通过后方可将本案例声明升级为"已修复"。
  - **状态更新 12-03（上午）**：**build48 已发布**（`0-beta-build48`，12-03 09:09 UTC ≈ 北京 17:09），官方 changelog 中英双份原文均含对应条目：「Fixed every send failing with a 400 error on OpenAI-compatible providers that use the Responses API, once a chat held a screenshot or a read_image result」= 本 issue 症状精确对应。声明强度升级一档：修复**进公开官方 changelog**（维护者主张+渠道定性，非独立验证）；#622 单上仍无动作（标签/updated 停在 11-28，0 评论，needs-verification 未摘）。**待办：装 build48 → 5 轮受控实验（关键=实验 5：真实 `read_image` 进 Agnes 3.0 会话发图确认不再 400）→ 通过才升级"独立验证已修复"，并在 #622 评论请维护者摘 needs-verification。**
  - **状态更新 12-03（晚，build48 已装，独立验证 = 失败）**：`docs/VERSION` 实锤本机已装 `1.16-beta.10(48)`。受控实验结果：**V3（3.0 会话历史含 1 次成功 `read_image` 图块，CLI 重发纯文本）→ 400，unknown 形状与 11-27 payload 逐条同形（29 条，字节级同 cascade）**，失败签名 total=52/count=1（失败回复体不持久化，11-27 已知 CLI 缺陷）；**V5（3.0 纯文本新会话）→ PASS**（排除基础协议/密钥/网络/模型名）。→ **changelog 修复主张未复现，不满足"升级独立验证已修复"条件；#622 维持 needs-verification、不可摘**。并**新暴露 user-attached 图片面**（0663e4b0：build48 上 2.5-flash 新会话 + 用户附图 6709B PNG → 400，23 条同形 unknown，会话内 read_image=0，纯附件触发）——changelog 修复措辞只覆盖 "screenshot or a read_image result"（tool-result 面），附件面不在范围。→ **11-27「2.5 宽容/切 2.5 救活」彻底证伪**（A 项已注记失效）。条数结案：3.0=29 / 2.5=23 条 = 各模型 schema union 分支数差，非 build 差异（build47 的 3.0 payload 亦 29 条，build48 零变化）。缺陷定位升级：客户端序列化层对**模型无关**（直接实测 2×2 矩阵对角两格：tool-result×3.0、user-attached×2.5，形状全同；其余两格=根因推断非实测）。双 verbatim 与完整现场已落 `/var/minis/shared/agnes-400-case/`（verbatim-v3-3.0-29err.txt、verbatim-0663e4b0-2.5-23err-12-03.txt、build48-userattach-400-report-12-03.md、issue-en-build48-residual.md=跟进评论稿）；18:57 已在 #622 中文首报"没修好"，英文跟进评论待用户授权贴出。遗留：V4（2.5 纯文本，定 2.5 能否当文本面 fallback）。
- **C 根治（给 OpenMinis 的 bug 报告）**：
  - 现象：OpenAI Responses 协议下，历史图片工具结果重建请求体时图片块序列化成 `type:"unknown"`；
  - 期望：读不到文件 / 无法映射的块应降级为文本（如 `[image unavailable: path]`）或从 content 数组剔除；
  - 实际：产出白名单外字面量 `type:"unknown"` → 服务端 400；
  - 证据：400 payload（`content=[{type:text},{type:unknown}]`）+ 本文 5 轮受控实验 + 模态位事实。

## 证据文件
- `/var/minis/shared/agnes-400-case/messages.json`（旧会话 77 条全量，含 5 轮实验的 toolResult 原文）、`session.json`（session_id=bc60b406，model=agnes-2.5-flash 导出时挂载模型）
- 原始 zip：`/var/minis/attachments/uploads/_Minis_Agnes_400_-bc60b406.zip`
- 400 关键 payload（脱敏摘录）：`content=[{'type':'text','text':'...'},{'type':'unknown'}]`；`role` 连带报错为 pydantic union 噪音。
