---
type: domain-rule
scope: 本地 LLM 工作站部署工程（量化格式 + 推理引擎 + guardrails 三层选型）
triggers: 本地大模型工作站量化选型、端侧推理引擎选择、guardrails/护栏接入、GGUF vs 其他量化格式决策
sources: ggml-org/llama.cpp（官方/上游仓，README 200）；vLLM 官方量化文档（docs.vllm.ai，官方）；NVIDIA/NeMo-Guardrails（官方，原 leondz/guardrails 已 404 迁至 NVIDIA 名下）；2026-12-05 抓取核验
updated: 2026-12-05
status: active
tags: [domain, llm, deployment, quantization, local]
---

# 本地 LLM 部署外部参照系

> **定位**：03 层「本地 LLM 工作站部署」方向的**外部参照系清单与映射方法**，不是部署手册。三源（llama.cpp / vLLM / NeMo-Guardrails）是**活的上游仓/官方文档**，**只记录「是什么、怎么用、怎么映射」，不内化其版本号与量化参数**（内化即失效——活基准持续更新）。
> 与 03 层关系：CS336（[[LLM训练与系统侧外部参照系]]）管训练/系统原理侧，本文件管**部署/推理工程侧**；与 05 档案 [[本地大模型工作站部署]] 互补（档案记用户实际工作站事实，本文件给外部选型基准）。
> 可信度封顶：三源均官方/上游档（→ [[信息源分级与核验]] 官方/厂商级）；量化参数、引擎特性随版本演进，引用记获取时间不写死。

## 三个参照源（外部基准，引用不内化）

1. **ggml-org/llama.cpp**（官方/上游仓）：GGUF 量化格式 + 端侧/CPU 推理的**事实标准仓**。README 实取要点：GGUF 量化模型可直接 `-hf ggml-org/…-GGUF` 拉取运行；`llama serve`（本地 OpenAI 兼容 API）/ `llama cli` 用法。用法：
   - **端侧/量化选型基准**：本地工作站量化面（GGUF 量化档位）的选型与「量化精度 vs 显存/内存」权衡对照仓内 README 现查，不写死参数。
   - 仓是活对象，量化档位/运行命令随版本变，用时现查 HEAD。
2. **vLLM 官方量化文档**（docs.vllm.ai/en/stable/quantization/）：vLLM 推理引擎的**量化方法学专页**（GPU 高吞吐推理侧）。用法：
   - 工作站走 **GPU 推理**时，量化引擎选型对照 vLLM 量化文档（支持的量化格式/后端），与 llama.cpp（端侧/GGUF）分档——CPU/内存受限面用 llama.cpp，GPU 高吞吐面用 vLLM。
   - 文档页是活对象，支持的量化格式清单随版本增删，现查现标时间戳。
3. **NVIDIA/NeMo-Guardrails**（官方仓，原 leondz/guardrails 已 404 迁至 NVIDIA 名下）：LLM 输入/输出/执行 **guardrails 框架**。用法：
   - 本地工作站「护栏面」选型基准：输入过滤/输出约束/执行边界 guardrail 接入时对照此仓；与 [[Agent安全外部参照系]] 的 agent 威胁面（LLM03 过度代理等）联动——guardrails 是 LLM 应用层护栏，不是 agentic 编排层控制。
   - **仓址更正记录**：`leondz/guardrails` 旧址 404，现官方仓 `NVIDIA/NeMo-Guardrails`（2026-12-05 核）；自动化拉取/引用走新址。

## 映射方法（本层增量）

1. **三层分开选**：量化面（llama.cpp GGUF 档位）/ 推理引擎面（vLLM vs llama serve）/ 护栏面（NeMo-Guardrails），三层独立选型不捆绑——每层缺口与修复物不同（→ [[能力缺口审计方法论]] 按「不修会出什么错」分层排序）。
2. **CPU/端侧 vs GPU/高吞吐 分档**：内存受限端侧 → llama.cpp；GPU 高吞吐 → vLLM；判据是硬件事实（显存/内存），不是「哪个强」。
3. **量化参数不内化**：GGUF 档位 / vLLM 量化格式清单都是活对象，引用记「基于 HEAD 时间戳」，不固化具体数字（→ [[信息源分级与核验]] 时效）。
4. **护栏与威胁面联动**：NeMo-Guardrails（应用层护栏）覆盖的是 [[Agent安全外部参照系]] LLM Top10 的输入输出类风险，agentic 层（工具投毒/级联失效）护栏另算，不混写。

## 领域实例（可替换，不作永久假设）
- 本地工作站（05 档案）：Win11 + Colibri，量化面用 llama.cpp GGUF 档位、推理面视 GPU 走 vLLM、护栏面接 NeMo-Guardrails。
- 端侧受限：纯 CPU / 内存受限 → llama.cpp 端侧部署，量化档位按内存现查。

## 边界
- 训练/微调原理 → [[LLM训练与系统侧外部参照系]]（CS336）；本文件只管**部署/推理工程侧**。
- agent 威胁面安全 → [[Agent安全外部参照系]]；本文件护栏面只指 LLM 应用层。
- 三源自身演进（仓迁移、量化格式增删、文档改版）不追更到库内——用时现查现标时间戳，库只留映射方法；仓迁移类事实（如 leondz→NVIDIA）在映射方法段记更正记录留痕。

## 关联
- 档案：[[本地大模型工作站部署]]（用户实际工作站事实层，本文件是其外部选型基准）
- 方法：[[能力缺口审计方法论]]（三层缺口排序）、[[信息源分级与核验]]（官方/活对象时效）、[[可信度分层]]
- 同层：[[LLM训练与系统侧外部参照系]]（原理侧）、[[Agent安全外部参照系]]（护栏威胁面联动）
- 信息源：llama.cpp / vLLM / NeMo-Guardrails 官方上游仓与文档；均 2026-12-05 抓取核验
