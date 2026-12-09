---
type: case
kind: lesson
domain: 信息检索（外部官方文档链接发现）
date: 2026-12-09
updated: 2026-12-09
sources: 本会话 12-09 微软 MAI Code 2 模型卡 Casaba 评测双源抽取过程（casaba.com/insights 列表页 → 文章 URL 定位，采集 2026-12-09 15:02–15:03，curl/浏览器双通道）
status: active
tags: [case, 信息检索, 链接发现, slug猜测, 列表页取证]
---

# 案例：casaba insights 文章 URL 猜不出 slug，连试两 404，改走列表页 grep href 才拿到实链

## 摘要
做微软 MAI Code 2 模型卡 Casaba 第三方评测抽取时，需要 casaba.com 官方 insights 文章做双源核。文章标题已知（「Evaluating Microsoft's MAI Code 2 for offensive cyber capability」，从 Bing 搜索摘要与 insights 列表页可见），但把标题转 slug 猜 URL 连试两次 404：`/insights/evaluating-mai-code-2-offensive-cyber-capability` 与 `/insights/evaluating-microsofts-mai-code-2-offensive-cyber-capability`。改走列表页取证——curl 抓 `/insights/` 全文 grep 出 `href="/insights/mai-code-2-cyber-evaluation/"` 才定位到实链。根因：用「标题→slug 猜测」替代「列表页/索引页 href 枚举」做链接发现，且两次 404 后未把「slug 猜不中」当作探点方法失效的信号切换取证通道。

## 事实与证据
- **两次 404（15:02，浏览器通道）**：
  - `https://www.casaba.com/insights/evaluating-mai-code-2-offensive-cyber-capability` → Page Not Found
  - `https://www.casaba.com/insights/evaluating-microsofts-mai-code-2-offensive-cyber-capability` → Page Not Found
  - 两者均为标题「Evaluating Microsoft's MAI Code 2 for offensive cyber capability」的 slug 变体（去词/加词），404 页但站本身 200。
- **实链取证（15:02，curl 通道）**：`curl -sL https://www.casaba.com/insights/ | grep -oE 'href="[^"]*insights/[^"]*"'` → `/insights/mai-code-2-cyber-evaluation/`（真实 slug 是 `mai-code-2-cyber-evaluation`，与文章标题**完全不同构**——标题是长句，slug 是短词组，转写无规则可循）。
- **双重印证**：微软模型卡 PDF（microsoft.ai 官方）内嵌的「Read the model card (PDF)」反向链与 Casaba 官网同页互指，URL 逐字一致，双一手源互核闭环。
- 同批另一篇文章 `mai-cyber-1-1-flash-evaluation` 同法取证（仅索引未抓正文）。

## 分析链
- 观察：站点文章「列表页标题」与「URL slug」是两套命名（casaba 标题长句化、slug 短词组化），标题→slug 的机械转写（去冠词/单复数/所有格）没有可推断规则。
- 机制：链接发现应走**枚举**（列表页/索引页/站点 sitemap 的 href 全量 grep）而非**猜测**（标题语义转 slug）。猜测通道每次 404 只证「该猜测不成立」，不证「文章不存在」（404=状态面，按 [[信息源分级与核验]] 规则 8 不外推）；两次同型 404 已是「slug 猜测通道对该站失效」的信号，应切枚举通道。
- 结论：取外部官方文档链接，第一动作=抓该站的列表页/目录页 grep href（或查 robots.txt/sitemap.xml）；标题只在「已从列表页拿到实链后」用于**对照确认**是哪一篇，不作为 URL 构造输入。

## 可迁移教训
上送 02 层：[[信息源分级与核验]] 新增**规则 10**「链接发现走枚举不走猜测」（删 casaba/slug 领域词后仍成立：取外部站点某篇文章/页面的 URL，先抓列表页/索引页/站点地图做 href 枚举，标题只用于对照确认；同型猜测 404 连续 2 次即判通道失效切枚举，404 本身按状态面不外推成「内容不存在」）。

## 修复/处置
- 当场改 curl 列表页 grep href 取证（上节），实链落 [[外部证言抽取-微软MAI-Code-2-Casaba第三方评测-2026-12-09]] §九来源清单。
- 推荐：对常引外部站（评测机构/厂商文档域）可在 03 参照系条目里直接存实链（活对象现查，但首链凭枚举取，不凭标题猜）。

## 证据文件
- 本会话 curl 命令与 404/200 记录（沙箱，12-09 15:02–15:03）；实链与双源互核记录在 [[外部证言抽取-微软MAI-Code-2-Casaba第三方评测-2026-12-09]]。
