---
type: case
kind: lesson
domain: 技术 / Agent 技能工程（pdf-converter 技能增强批）
date: 2027-01-01
updated: 2027-01-01
status: active
tags: [lesson, eval-baseline, reference-drift, negative-control, machine-check, bool-normalization, skill-engineering]
sources: 2027-01-01 本客户端会话：MiniMax-AI/skills 的 pptx-generator 设计模式 → pdf-converter 技能三增强（references/pitfalls.md 13 条判据 / evals/pitfalls-check.py 13 断言 / evals/run_evals.py 6 条确定性 runner）；翻车现场=runner 首跑 TypeError + 基准 10→9 页分歧 + pdfimages 断言 0 张光栅误读；修复后 6/6 全绿、13/13 全过
violated_rules: [02-假设显式化#5, 02-动作-效果分离与验证纪律#6]
---

# 机检断言纸面先行、基准页码漂移、Match 对象污染——runner 首跑三坑

## 摘要

给 pdf-converter 技能写确定性 eval runner（6 条 eval）时，初版三处「看起来对、实际错」：① id5 断言用 `pdfimages -list` 数 XObject 判 emoji 是否渲染——但 typst 把 Twemoji 嵌成**矢量路径**，0 张光栅才是正确态，断言概念错、真判据是渲染后彩色像素数；② evals.json 与 SKILL.md 写死「10 页」基准，而当前工具链 fresh 转换出 **9 页**——参考副本随工具链升级失步，第一次跑才撞出；③ `ok` 表达式末尾是裸 `re.search(...)`，Python `and` 短路返回 **Match 对象**而非 bool，污染 `sum(results.values())` → 首跑 TypeError 退出 1。三处全部在首跑暴露并修复（断言改彩色像素 + 漂移降 WARN + `--regen-reference`、bool 归一 + 存储处强制），终态 6/6 全绿。可迁移：**机检断言本身也是假设，发布前必须对真实工件实测一遍**；「0 计数」要对着产物机制核 0 是漏还是对；批量表达式结论值包 `bool()`；参考基准与工具链版本绑定，漂移先判「产物坏还是基准旧」。

## 事实与证据

采集时间 2027-01-01 20:3x（本会话），命令可复现：

| 现场 | 证据 | 处置 |
|---|---|---|
| 基准漂移 | bundled `pdf-format-test.pdf`（旧版）`pdfinfo`=Pages 10、274739 B；同批 fresh 转换 `pdfinfo`=Pages 9、279180 B；279 KB 仍在文档 200–350 KB 区间 | 重建基准（9 页）+ 旧版备份 `/var/minis/workspace/pdf-converter-backup/pdf-format-test.pdf.10pg.orig`；runner 把「fresh 页数≠参考页数」判 **WARN 不 FAIL**，提示跑 `--regen-reference` |
| pdfimages 误读 | fresh 转换产物 `pdfimages -list` → 0 张光栅；`pdftotext` 无 U+FFFD；`pdftoppm` p1 彩色像素（max−min>40）=16657、p2=27602 → 彩色确已渲染，emoji=矢量路径非 XObject | 断言改「彩色像素数 >200 + 无 FFFD」；文档明写「0 张光栅=正确态，不是漏」 |
| Match 污染 | 首跑 `python3 evals/run_evals.py`：id1–id6 逐条 PASS 后 `sum(results.values())` 抛 `TypeError: unsupported operand type(s) for +: 'int' and 're.Match'`，EXIT=1 | 根=eval_4 `ok` 末项裸 `re.search(r'(?m)^data$', p1)`；修=表达式外 `bool(...)` + 存储处 `results[eid]=bool(ok)` 双保险；复跑 6/6 EXIT=0 |
| 工具面错配（自纠） | runner preflight 初版查 `pdfimages`（没用到）不查 `pdftoppm`（真用的） | preflight 列表改 `('pandoc','typst','pdftotext','pdfinfo','pdftoppm')`，缺任一即 exit 3 |

旁证：`pitfalls-check.py` 13 条断言首跑 13/13 过（第 7 条临时文件 str/bytes 笔误当场修；第 8 条 theme 键名正则首轮漏配当场修）——同批同病：**脚本写完不跑=纸面断言**。

## 分析链

1. **机检断言是假设不是事实（已证实）**：初版 id5 把「SVG 嵌入 ⇒ 光栅 XObject」当机制推论直接写判据，未对真实 typst 产物探形态。产物实况=SVG 被 typst 展开成矢量路径，`pdfimages` 0 张光栅是**正确态**。判据与产物机制对不上时，「0 计数」既可能漏渲染也可能正常——必须对 0 值做机制归因（此处=渲染后彩色像素非零 + 无 U+FFFD 双证）。对应 02-假设显式化#5「判据参数面逐一先验 + 带对型负例」判例族：本例是其「生成物形态先探」变体。
2. **参考基准与工具链版本绑定（已证实）**：「10 页」写进 evals.json/SKILL.md 时该基准是当时工具链产物；工具链升级合法改变排页（279KB 体积区间未破=内容无损），基准即成过期假设。判据：发现 fresh≠参考，先判方向——体积/内容区间未破 + 仅排页差=**基准旧**（重建基准 + 备份旧版 + 漂移降 WARN 保持回归可跑），不是产物坏；体积区间也破=产物坏，FAIL。基准重建走幂等命令（`--regen-reference`），旧版留档不删（判例面）。
3. **批量判定的结论值类型面（已证实）**：`a and b and re.search(...)` 的 Python 短路语义使末项真值可能是 Match/None，`and` 链一旦混进「计数型/查找型」返回值，`sum()`/`all()`/比较器就炸且**首跑才炸**（逐条打印的 PASS 行全正常，只有汇总行炸——误导性强：像"全过但退出码错"）。判据：批量结果表达式一律 `bool()` 包裹末项；结果字典在**写入处**再强制一次 `results[k]=bool(ok)`（生产处 + 消费处双归一，防未来新增 eval body 复发）。
4. **spec 已真跑才成立（已证实）**：三坑无一是静态审查可查的（语法全合法、逐条打印全 PASS），全部要**真跑首版**才暴露。对照 02-动作-效果分离#6：初版交付措辞「写好了 runner」须降格为「runner 已写、未跑通」，跑完 6/6 才许升回「全绿」。

## 可迁移教训

1. **机检断言本身是对型假设**：任何「我写的检查器」在发布前，必须对**真实工件**（非样例/非自造探针）实跑一遍并核 0 值语义（0 是漏还是正常态）；负例取同族变体（0 计数族：「本该非 0 却 0」与「本该 0 且 0」各一）。
2. **参考基准=工具链版本假设**：所有写死的期望值（页码/体积/页数区间外的常量）都要先答「它绑定哪版工具链」；漂移处置三件套=重建基准幂等命令 + 旧版备份留档 + 漂移判 WARN 不硬 FAIL（防工具链升级让回归套件整体假红）。
3. **`and` 链末项包 `bool()`，结果字典写入处再强制**：Python 短路语义下，含 `re.search`/`len`/计数器的判定表达式结论值不保证是 bool；批量消费（sum/all/比较）前归一。
4. **逐条 PASS ≠ 全绿**：逐条打印的评测器，汇总行/退出码才是终判；报「全绿」只认退出码 + 汇总数字。

## 回血指针

- [[假设显式化]] 规则 5：「生成物/非自明结构先探形态」判例族新增执行样本（矢量 vs 光栅 XObject 断言）。
- [[动作-效果分离与验证纪律]] 规则 6：未跑通的交付物措辞降格判例（runner 首写 ≠ 首跑全绿）。
- 02 层**不新开规则**（三条判据均被既有规则族覆盖，本件=判例证据留存）；工具面修复已落技能仓 `/var/minis/skills/pdf-converter/`（pitfalls-check.py / run_evals.py / evals.json / SKILL.md / 重建的 pdf-format-test.pdf），终态 6/6 + 13/13。
