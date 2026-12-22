---
type: case
kind: lesson
domain: 交付验证 / PDF 版面层
date: 2026-12-22
updated: 2026-12-22
sources: 12-22 会话：pdf-converter 产 troubleshooting-manual.pdf 后我用 pdftotext 回读文字判「已核」，用户交付后报「PDF 质量不行 有乱码」→ 实为排版重叠（用户：「不是豆腐块 是字糊一起了 重叠」）；pdftotext -bbox 量得 page3 重叠 343 处（其余页 0/0/1），page3 表 6 行序号 5~10 与单元格文字叠在同一点
status: active
tags: [case, delivery-verification, pdf, layout-geometry, overlap, text-layer-only]
violated_rules: [02-交付验证与真实性纪律#1]
---

# PDF 交付前只核文本层字对，未核版面几何，整表重叠版上线

## 摘要

pdf-converter 产 `troubleshooting-manual.pdf` 后我只用 `pdftotext` 回读，文字内容一字不差就判「交付已核」，未见版面层。用户拿到后报「有乱码」——追查是**字糊在一起重叠**：`pdftotext -bbox` 量得 page3 重叠 343 处（page1/2/4 为 0/0/1），重叠全在 page3 页脚区 y≈795-829，**同一 y 上叠着表格 #列 第 5~10 行序号（`5 6 7 8 9 10` x全在 122~125）+ 完完全全别的行文字（`shell_execute`/`ping`/`shizuku_not_authorized`/`--help`）**。整张 4 列 10 行症状表被压到一页高，行与行互相覆盖。

## 事实与证据

| 页 | words | 重叠对数 |
|---|---|---|
| page1 | 134 | 0 |
| page2 | 8 | 0 |
| page3 | 219 | **343** |
| page4 | 150 | 1 |

- page3 max x = 515（页宽 595），min x = 122；header 行 `#`@125、`症状`@230、`第一动作`@332、`参考面`@451，同列文字 x 不对齐（行号 `1`@98 / `2`@269 / `3`@417）→ 行被压扁、跨列重叠。
- 不是缺字体：`font-noto-cjk` 已装、`fc-list` 有 Noto CJK / Cantarell；模板字体 `DejaVu Sans` / `WenQuanYi Zen Hei` 本机不存在（typst warning）但**换字体后重叠暴增**（page3 343→12708）→ 换字体是加重项，非根因。
- 排除模板 leading/inset 假设：最小复现 `/tmp/wrap.typ`、`/tmp/wrap2.typ`（Noto CJK、加 leading 0.8em、加 table stroke/inset）自身换行正常、无重叠——Typst 默认换行没问题，问题在 pandoc→typst 转换链给的列宽（`columns: (25%,25%,25%,25%)` 经 `_fix_table_widths` 改写）与大表行高约束。

## 分析链

- 文本层「字对」≠ 版面层「字在」。`pdftotext` 只验字符流，`-bbox` 可见坐标才见重合。PDF 交付验货至少三镜：文字层（内容对不对）、版面几何层（字框叠不叠、出不出页）、视觉层（人眼见到的样子）。
- 我没过后两镜就判「已核」，把「文字回读正确」等同于「交付物正确」——验证强度封顶错档。

## 可迁移教训

1. **PDF 类交付验货须标量几何层实测**：`pdftotext -bbox` 解字框坐标，算两两 `min(x2,a2)-max(x1,a1)>1 and min(y2,b2)-max(y1,b1)>1` 得重叠对数；目标 0，>0 即未过。不能只回读文本流。
2. **换字体暴增=反向判据**：排除字体假设要看「改后更糟」这面；别只看 warning 下结论。
3. **报缺陷定位须挖到「谁和谁叠」**：本次 343 对里要抓出「是页脚区表行序号叠」，才知道是跨页/行高问题，不是全篇乱码。
4. 对应 02 规则：交付物须按「验证状态分级声明」写清各层面的验证档位，文本层过 ≠ 版面层过。

## 修复/处置

- 尚未修：待用户定修订模板（`assets/template.typ` `#set table` 加行高/breakable 约束），改后须用题 1 的重叠对数复量到 0 才算闭环。
- 本件入 06 索引。

## 证据文件

- 待修 PDF：`/var/minis/workspace/troubleshooting-manual.pdf`；工具：`pdftotext -bbox`（poppler-utils）
- 同族复盘：本仓 06《Agnes3.0图片块序列化400》（同会话「图像 400」复发）
