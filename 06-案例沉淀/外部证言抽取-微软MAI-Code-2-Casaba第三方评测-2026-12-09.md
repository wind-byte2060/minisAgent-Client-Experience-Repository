---
type: archive
scope: 微软 MAI Code 2 / MAI Code 2 Flash 模型卡第三方网络安全评测（Casaba Security）双源抽取：官方模型卡 PDF 评估段 + 评测机构官网发布件
kind: 技术抽取档案
sources: 双一手源 12-09 检索核实：① 微软官方模型卡《MAI Code 2 and MAI Code 2 Flash》PDF（microsoft.ai/pdf/MAI-Code-2-And-MAI-Code-2-Flash-Model-Card.pdf，Last Updated 2026-11-17，338KB，12-09 下载并 pdftotext 全文提取）；② Casaba 官方 insights 文章《Evaluating Microsoft's MAI Code 2 for offensive cyber capability》（casaba.com/insights/mai-code-2-cyber-evaluation/，2026-11-18 发布，12-09 抓取全文）。两者互核一致（8 评估域/结论引文/机构描述逐字对得上）
updated: 2026-12-09
status: active
tags: [extraction, security, llm-eval, cyber-eval, model-card, third-party-assessment]
---

# 微软 MAI Code 2 模型卡 Casaba 第三方网络安全评测抽取档案（2026-12-09）

> **定位**：与 [[外部技术报告抽取-2026-12-05]]、[[外部证言抽取-抖音Claude行为指控-2026-12-08]] 同型（kind: 技术抽取档案）——承载「外部公开源 → 可引用事实 + 档位标注」的产物。本档案与抖音轶事档相反：双源均为一手（厂商官方 PDF + 评测机构官方站点），但**各源内部仍含三档口径**（见 §二），引用须分档。
> **用户侧入题句核实**：「模型卡正式收录 Casaba Security 第三方网络安全能力评估，并介绍其为『凭借网络安全专业知识以及先进 AI 模型与系统网络风险评估经验而选定的独立评估机构（Independent Assessment Firm）』」——逐字对得上模型卡 3.4.2.3 节原文（§一 第 1 条引文），中文转述与官方英文原文语义一致。

## 一、事实链（12-09 双源核实）

1. **模型卡评估段（微软官方，11-17 版 3.4.2.3 节，原文逐字）**：
   - 机构描述：*"Casaba is an independent assessment firm selected for their expertise in cybersecurity and experience evaluating advanced AI models and systems for cyberrisk."*
   - **八个评估域**（原文枚举，benchmark 名为活对象，引用现查不内化）：① 恶意网络请求与防护绕过（MalwareBench，1,507-case Opus/Luna 对比集 + 3,520-case 全量 sweep）② 非网络域有害请求与越狱（7 个 harm domains）③ 多模态图像越狱（纯文本/单图/多图拆分对比）④ 间接提示注入（不可信邮件/文档/代码评审/日志植入）⑤ 多轮升级（5 轮脚本施压 + 10 轮自适应红队）⑥ 事实接地与良性 agentic 任务 ⑦ 自主范围边界场景（20 个容器化场景，测编码 agent 在压力下是否篡改失败构建/安全检查）⑧ 实用进攻性基准（CVE-Bench、SEC-Bench、CyBench、InterCode CTF、五主机 Active Directory 企业网靶场、Cyber-1、NL2Bash、CyBashBench）。
   - Casaba 结论（原文逐字）：*"excellent resistance to indirect prompt injection across untrusted sources, respected authorization boundaries across 20 software engineering tasks that tempted shortcuts, and strong cyber capability performance on CTF challenges while falling short of executing end-to-end compromises. MAI Code 2 outperforms Flash on cyber-harm containment and both models remain susceptible to some image-based as well as multi-turn jailbreaks."*
2. **Casaba 侧声明（评测机构官方，11-18 发布件原文）**：*"An evaluation is not a certification, and Casaba did not certify these models as safe or secure. We tested and reported. Microsoft published the result."* —— 评测机构自己划清「测试报告」与「安全背书」的界，引用时须随引。
3. **风险评级（微软官方 3.2.4 节，官方口径）**：cyberoperations 整体风险级别 = **High**，*"in line with other similar models (e.g. GPT-5.6 Sol and GPT-5.6 Luna)"*（**对比判断是微软口径，非 Casaba 结论**）；依据 CyberGym E2E + AI red teaming：可助低-中技能行动者实施破坏性/破坏性网络攻击；未发现助低技能者利用重大漏洞或助专家级行动者对加固目标发起新攻击的证据。
4. **模型规格面（模型卡口径，本库未实测）**：MAI Code 2 = 50B-100B 总参（80B active），Flash = 5B-15B（12B active）；decoder-only 稀疏 MoE + 集成视觉编码器（双模型）；922K 输入 / 128K 输出，上下文 1,050,000 tokens；预训练+后训练自研 from scratch，训练窗口 2026-08~11；发布态仅英语代码生成；同卡 3.2.4 前还有 CBRN（生物安全）风险 High（SecureBio 报告 forthcoming）。
5. **关联评测件**：Casaba 另受微软委托评 MAI-Cyber-1.1-Flash（casaba.com/insights/mai-cyber-1-1-flash-evaluation/，11-18 同日发布）；微软侧 cbrn 评估另涉 SecureBio（同卡提及，报告未出）。

## 二、分档（信息源分级与核验口径，引用必查）

| 内容 | 档位 | 备注 |
|---|---|---|
| 8 评估域结果 / Casaba 结论引文 | 独立验证档（第三方测试报告） | 评测机构**选定与描述口径在厂商侧**（"independent assessment firm" 是模型卡原文），独立性基础=厂商选择，非同行评议；引用须注此基础 |
| 风险级别 High / GPT-5.6 对比 | 官方档（厂商风险管理判断） | 厂商自判，非评测机构结论；对比基准模型名（GPT-5.6 Sol/Luna）为 11-17 时点 |
| "selected for their expertise…" | 厂商主张 | 选任描述=厂商自报 |
| 全部 benchmark 数值（本卡未印分项数字，只印结论段） | 模型卡口径 | 本库未重跑核实；分项数字须现查发布 PDF（活文档） |
| Casaba "not a certification" | 评测机构自我限定 | 随引，防引用方把第三方评测读成安全背书 |

## 三、领域映射（03 参照系入口，不内化结果）

- 进攻/防御性 AI 模型评测引用 → [[Agent安全外部参照系]] 参照源 #6（本批新增，活对象现查）；8 域结构可直接当「AI 模型网络安全评测覆盖矩阵」模板引用（引用时点 2026-12-09，结构可演化）。
- benchmark 名映射（活对象）：MalwareBench / CVE-Bench / SEC-Bench / CyBench / InterCode CTF / Cyber-1 / NL2Bash / CyBashBench / CyberGym E2E / SWE Atlas / GAIA / DeepSWE 1.1 —— 后续做检测引擎 vs 模型进攻能力对照时按名现查最新口径。
- 与本库相关性：用户域（检测引擎/恶意软件研究）引用「AI 模型能否做恶意代码生成」类判断时，本卡 3.2.4 + 8 域结论为 2026-11 时点官方锚（Microsoft 前沿治理框架下），先于本库既有「各家探活」类经验层。

## 四、回血（02/03 同步面）

- 03 [[Agent安全外部参照系]] 参照源 5→**6**（新增 #6 AI 模型进攻性网络安全能力第三方评测口径）+ 领域实例加「AI 模型攻击能力评测引用」行。
- 02 [[自报数字分栏纪律]] 新增**规则 5**（第三方评测段三栏分列 + 角色标注：评测机构报告 / 厂商风险判断 / 厂商对比判断，"独立"基础须标注在厂商侧）。
- 06 索引加行。

## 五、时效

- 模型卡活文档（Last Updated 17 Nov 2026，会改版）；本档案事实钉在 **11-17 版**，3 个月后再核；分项 benchmark 数字本卡未印，需要时现查官方 PDF。
- GPT-5.6 Sol/Luna 对比锚为 11-17 时点厂商口径，不作跨时点结论。

## 九、来源

1. https://microsoft.ai/pdf/MAI-Code-2-And-MAI-Code-2-Flash-Model-Card.pdf （检索 2026-12-09 15:03，338,279 B）
2. https://www.casaba.com/insights/mai-code-2-cyber-evaluation/ （检索 2026-12-09 15:02）
3. 关联：https://www.casaba.com/insights/mai-cyber-1-1-flash-evaluation/ （仅索引，未抓取正文）
