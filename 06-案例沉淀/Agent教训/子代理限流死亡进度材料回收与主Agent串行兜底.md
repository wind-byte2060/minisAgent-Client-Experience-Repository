---
type: case
kind: lesson
domain: 多 Agent 编排 / 限流降级
date: 2026-12-06
updated: 2026-12-06
status: active
tags: [case, multi-agent, rate-limit, fallback]
sources: 本会话（大模型厂商特性对比任务）：主 Agent 派 2 路子代理（US+agentic 线 / 中国线）并行抽取，两路在 30-51s 内先后死亡——US 线 `Socket is closed`（model_error），中国线 `HTTP 429 rate limited`（Agnes 3.0 Flash 免费档限流）；两子代理死前已把全部调研 html 转成 txt/ 纯文本层（63 文件）留盘
---

# 子代理限流集体死亡：进度材料回收与主 Agent 串行兜底

## 摘要
用户「对比所有大模型厂商产品特性（含 manus）抽推理能力经验」任务，我按惯例派 2 路子代理并行（各线读 /var/minis/workspace/vendor-research/ 的官方文档存档、抽控制结构）。两路子代理继承的 tier=primary=Agnes 3.0 Flash，一个撞 `Socket is closed`、一个撞 `HTTP 429` 免费档限流，都在 30-51s 内 `model_error` 死亡且**未写出任何结论文本**——但死前各自已跑完 5-8 个 shell 调用，把调研 html 批量转成了 `txt/` 纯文本层（63 个文件）留在盘上。我没有 resume 重派（同档位 resume 大概率再撞 429），改为**回收子代理留下的 txt/ 进度层 + 主 Agent 自己串行逐文件读承重段**兜底，最终全部承重断言（各厂商 effort 档位映射 / 400 行为矩阵 / encrypted·preserved thinking 契约 / 兼容层命名）都是主 Agent 亲自读原文核过后落库，无一条承重断言是子代理初报未复核就写的。

## 事实与证据
- 两路子代理死亡均为 `model_error`（非我 task 传错）：US 线 `Socket is closed`（elapsed 34s/7 turns/0 文本），中国线 `HTTP 429 ... free users`（elapsed 51s/0 文本）。termination_reason=model_error，delivery_state=pending。
- 子代理死前产出：`/var/minis/workspace/vendor-research/txt/` 下 63 个纯文本（kimi1.txt 154k / zai_glm46.txt 143k / step_r2.txt 131k 等），这批是「html→纯文本」的中间产物，正是主 Agent 后续读承重段的全部底料——**子代理没写出结论，但它的中间产物把主 Agent 的抽取成本降了一档**。
- 我侧抢救路径：`ls txt/ | 按字数排序` 定位有正文的文件（>3000 字才算正文，导航壳/JS 壳文件 <1000 字直接略过）→ 逐文件 `rg` 承重关键词（effort/budget/adaptive/encrypted/thinking/temperature）→ 主 Agent 直接读命中段落原文。所有落库的厂商断言（含 400 行为、档位默认值、映射表）都能 `rg` 到 vendor-research/ 原文。

## 分析链
- 观察：子代理「集体死于限流但留了进度材料」——这是与 12-03《外部校准子代理承重断言未复核》不同的新面。12-03 是子代理**跑完了、结论里有假承重**（要复核）；本次是子代理**没跑完就死、连结论都没有**（要回收中间产物兜底）。
- 机制：① 继承 tier=primary 的子代理共用主 Agent 同一个限流池，主 Agent 自己还在高负载跑，子代理一并发就撞 429/socket——**并行子代理数 × 同档位 = 放大限流风险**，免费档尤其脆；② 子代理即使 `model_error` 死亡，已跑完的 shell 调用落盘产物（转文本/抓页面/写中间文件）**不随进程消失**——这是 checkpoint 的物理形态，天然可回收；③ 回收后主 Agent 不必「重新调研」，只需「补结论」——把死掉的抽取任务降级为主 Agent 串行读已转好的纯文本，成本远低于重抓。
- 结论：子代理限流/网络死亡 ≠ 任务失败。第一动作=看它落盘了什么中间产物（文件/转换层/抓取结果），能回收的回收，只把「子代理没写完的最后一环（结论抽取）」留给主 Agent 补；**不要盲目 resume 同档位重派**（大概率同因再死），确需重派应换 model_choice 档位或让主 Agent 自兜底。

## 可迁移教训
1. **子代理限流/网络死亡先回收进度材料，不盲目重派**：`model_error`（429/socket/超时）死亡的子代理，死前落盘的中间产物（转文本层/抓取文件/写好的草稿）不随进程消失；接手第一动作 = `ls` 子代理工作目录看留下什么 → 能回收的回收 → 只补「子代理没写完的最后一环」；盲目 `resume` 同档位/重派同任务大概率同因再死（限流是档位级的，不是任务级的），确需重派应换 model_choice 档位或主 Agent 自兜底 → 回血 [[多Agent编排纪律]] 规则 9（本次新建）。
2. **并行子代理数放大限流风险**：继承同一 tier 的多路子代理共池子限流额度，免费/轻量档 2 路并发即易撞 429/socket；限流档位上优先「主 Agent 串行 + 子代理只在主 Agent 空闲时单路补」，不轻易同档位多路并发。
3. **承重断言落库仍走主 Agent 独立复核**（复用 12-03 既有纪律，本次正面执行）：子代理没写结论≠主 Agent 可跳过核验——本次全部厂商承重断言由主 Agent 亲自 `rg`+读原文核过才落库，未把任何「子代理初报」当承重事实。

## 修复/处置
- 已做：回收 `txt/` 63 文件作底料；主 Agent 串行读 OpenAI/Claude/xAI/DeepSeek/Kimi/StepFun/Qwen/GLM/Manus/Cognition 承重段并逐条核原文；落 03 新《LLM推理能力横向对照外部参照系》+ 02 新《推理能力控制结构纪律》+ 本 lesson + 双索引；0 条子代理承重断言未复核落库。
- 推荐：子代理任务设计时把「死前必须落盘的中间产物」显式写进 task（如「先 html→txt 转好再抽」），死亡后可回收面最大化。

## 证据文件
- 子代理死亡回报（agent_callback kind=finished，termination_reason=model_error，含 `progress up to the cut-off`）：US 线 job b6e50fa5 / 中国线 job 53538916（均 delivery_state=pending，0 文本）
- 回收底料：/var/minis/workspace/vendor-research/txt/（63 文件）
- 承重原文：/var/minis/workspace/vendor-research/（openai_reasoning.md / claude_thinking*.md / grok_reasoning.md / ds_thinking_mode / kimi1 / step_r2 / qwen3 / zai_* / cog_*.txt）
