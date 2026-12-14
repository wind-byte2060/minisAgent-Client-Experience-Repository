# 源材料快照 — 三家 AI 官方进展 + RSI 机制（2026-12-14）

## 内容
- `oai/` 13 件：openai.com 新闻列表页 11 条 + 补件 2（perplexity-and-intelligence / an-alien-mind）
- `anthropic/` 26 件：anthropic.com 新闻列表页 24 条 + 补件 2（institute/recursive-self-improvement 官方 RSI 专文 / investigating-incidents-cybersecurity-evals）
- `deepmind/` 18 件：deepmind.google/blog 全量
- `research-google/` 100 件：research.google/blog RSS 全量
- `blog-google/` 14 件：blog.google AI 面 RSS
- `RSI锚点/` 8 件：arXiv RSI 论文摘要（meta-analysis / 经济学 / 可信性 / Gödel 等）
- `extra/` 4 件：Dario Amodei pacing 专文 / METR loss 加速博客 / METR OAI-HF 事件调查 / pacingthefrontier.com 联署声明
- 共 175 件，3.2MB

## 抓取方式与限制
- OAI/Anthropic 经 r.jina.ai 代理通道（直连 TLS 被掐），格式=三段式 markdown
- Google/METR 等直连 HTML→纯文本
- arXiv 仅摘要层（export API），未抓全文 PDF
- OAI 新闻列表页仅给 11 条（页面首屏面，历史条目未全量）
- epoch.ai 两个 RSI URL 404 未抓到；「Egan-Prenaps」arXiv 编号 1908.01143 经核为假命中（实为催化表面论文），未入快照

## 引用纪律
快照内全部数字/断言=源方口径（厂商自报或论文自述），未独立复算。入库引用须标注层级（原文实测/转引/营销口径），宣传绩效数字不入可引用面。
