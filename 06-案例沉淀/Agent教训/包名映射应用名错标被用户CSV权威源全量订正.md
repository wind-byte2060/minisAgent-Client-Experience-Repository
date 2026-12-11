---
type: case
kind: lesson
domain: 信息核验（包名→应用名映射 vs 权威解析源）
date: 2026-12-11
updated: 2026-12-11
sources: 本会话 12-11 应用重装清单生成过程（Shizuku 实测 62 三方应用 + dumpsys/pm 取标签尝试）；用户 12-11 提供权威 CSV shared-9c0c31a5（系统解析应用名列 63 行）
status: active
tags: [case, 信息核验, 包名映射, 权威源, 全量比对]
---

# 案例：包名映射应用名 6 处错标被用户 CSV 权威源全量订正

## 一句话
生成 62 应用重装清单时，Android 14 dumpsys 通道取不到解析后应用标签（`nonLocalizedLabel` 全 null、标签走 `labelRes` 资源引用），按包名语义映射应用名并自标「未定」14 条；用户随后提供系统解析的应用名 CSV，全量比对暴露 **6 处映射错标**，逐一订正并把清单从分析档升到权威源档。

## 事实链
1. **通道面（实测）**：`dumpsys package X | grep -E "label"` 只出 `labelRes=0x7f...`（资源 ID 非文本）；`nonLocalizedLabel=null`（标签走资源引用不内联）；`pm dump`/`cmd package dump` 的 label 段同样只有 `labelRes`/`iconRes`。**Shizuku uid 2000 shell 通道无解析标签手段**（无 PackageManager.getApplicationLabel 的 shell 入口，am/dumpsys 都不出文本标签）。
2. **映射面（分析档）**：按包名语义推 62 应用名，其中拿不准的 14 条显式标「未定」不硬断言。映射时把包名前半段与已知产品串硬对应，推错 6 条：
   - `com.antgroup.leopard.android` 标成「支付宝」，实为**灵光（蚂蚁灵光 AI 助手）**（leopard=灵光代号，不是支付宝主包 com.eg.android.AlipayGKY）
   - `com.kuaishou.nebula` 标成「快影」，实为**快手（快手极速版）**（快影实为 com.smile.gifmaker 系，该包已卸载只剩毒树）
   - `com.luna.music` 标成「Luna音乐」，实为**汽水音乐**（字节系，luna=汽水代号）
   - `com.tencent.hunyuan.app.chat` 标成「混元」，实为**腾讯元宝**（hunyuan.app.chat=元宝端，混元是模型不是 C 端名）
   - `com.iflytek.spark` 标成「讯飞Spark」，实为**讯飞星火**（spark=星火）
   - `com.larus.nova` 标成「豆包」，实为**快手新年红包**（larus=灰雁，非豆包；豆包是 com.larus.nova 误推，张冠李戴）
   判据：6 条全属「包名代号/前缀→产品名」的语义跳跃，跳错了相邻产品（快手系撞车 2 条、讯飞双产品、蚂蚁双产品）。
3. **订正面（用户权威源）**：用户 12-11 给系统解析应用名 CSV（63 行「包名|解析应用名|备注」），全量比对包名集合（62 全对上，我多 3 条=已卸载毒树残留 com.smile.gifmaker/cn.wps.moffice_eng/com.kugou.android.lite，CSV 按当前安装面列故无）+ 逐行核对名字，6 处错标全被权威列戳中。用户另订正 1 处我未映射项（`com.larus.nova` 直接给「快手新年红包」）。

## 可迁移教训（回血 02 信息源分级与核验 规则 11）
1. **映射/推得的名称属分析档，拿到权威源就全量比对逐行订正，不挑改**——只改自己拿不准的会留下与权威源静默漂移的错标项（本次 6 错里 5 条我标了自信名而非「未定」，正因为「自信」才漏过自查）。
2. **映射前先探权威通道，通道不可用再降级映射**——本案例第一动作应是「dumpsys/pm 能否出文本标签」实测（3 条命令 30s），探到 `nonLocalizedLabel=null` 才降级包名映射，并**在文件头显式标「名称=映射非系统标签」**，让下游一眼知道哪些是可被权威源整体替换的分析项。
3. **交付件备注区记「权威源=谁+日期」**，订正后把该件从分析档升官方/独立验证档；错标记录保留在 lesson 不进交付件正文（交付件只留最终订正名 + 一句来源注记）。

## 与其他层关系
- 回血 02：[[信息源分级与核验]] 规则 11（自身分析档判断面对用户权威源的全量订正纪律）
- 关联 04：[[04-任务工作流/Android存储孤儿数据故障SOP]]（本清单即该 SOP 路径 A 恢复出厂前的应用面清单，毒文件案例 [[06-案例沉淀/用户事件/QQ毒文件事件]] 12-11 全设备面增量）
