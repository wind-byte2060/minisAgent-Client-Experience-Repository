---
type: case
kind: lesson
domain: 技术
date: 2026-12-01
updated: 2026-12-03
sources: 本仓 git log ba257d7..80f1a49（GitHub YAML 报错现场 + 修复 commit）；关联案例 [[Obsidian图谱幽灵节点空文件]]（报错触发文件）
status: active
tags: [case, yaml, frontmatter, github, obsidian]
---

# frontmatter 双链值触发 GitHub YAML 报错

## 摘要
某 06 案例文件 frontmatter 的 `related` 值写成「双链引用 + 自由文本」——值开头的双括号被 YAML 当 flow sequence 解析，后接散文直接报错，GitHub 文件预览弹 `Error in user YAML: did not find expected key`。根因 = frontmatter 有**双重读者**（Obsidian 属性视图按双链解析 + GitHub 预览按 YAML 解析），给值整串加引号即可两边兼得。已修并全库复验。

## 事实与证据
- 报错源（2026-12-01 17:41 用户截图）：`06-案例沉淀/Agent教训/Obsidian图谱幽灵节点空文件.md` 第 5 行，`related` 值形如：

  ```yaml
  related: [[维护纪律]] §5 幽灵空文件判例、[[LLM系统提示词外部档案]]
  ```

- 解析机制：YAML flow sequence 以 `[` 起头；值里双括号后跟 `维护纪律`（未闭合的 flow）+ 自由文本 `§5…` → `did not find expected key while parsing a block mapping`。
- 全库 72 个 frontmatter 块用 PyYAML `safe_load` 复验：修复前仅本处 1 个违规，修复后 `ok=72 bad=0`（2026-12-01 17:4x 采集）。
- 修复：整串值加引号——引号内双链 Obsidian 照常解析，YAML 视为普通字符串：

  ```yaml
  related: "[[维护纪律]] §5 幽灵空文件判例、[[LLM系统提示词外部档案]]"
  ```

## 分析链
1. GitHub 报错 ≠ 正文问题，先定位 frontmatter（行 1 列 1 = YAML 块映射起点）。
2. 哪个值能炸？正则扫全库 frontmatter 中「值以双括号开头」或「含闭合双括号的 flow」的行 → 命中 1 处。
3. 修法选引号而非改写双链（改写=丢失 Obsidian 属性视图的可点链接，且 §3 链接纪律要求双链同形）——引号是两边读者都接受的交集。
4. 防复发：把「frontmatter YAML 合法性」加入 [[维护纪律]] §5 检查清单，不再靠 GitHub 报错来发现。

## 可迁移教训
**机器可解析块的双重读者原则**：一份文本块（frontmatter / 代码围栏 / 配置 / 嵌入 JSON）若会被多于一个解析器读取（渲染器 A + 校验器 B），格式约束取**最严读者的交集**；且交付前用目标解析器**主动**验证一次，不靠渲染端报错被动发现。已回血 → [[文档输出控制]] 规则 6。

## 修复/处置
- 已做：值加引号；全库 PyYAML 复验 0 失败；commit `80f1a49` 推送并核对远端 head。
- 防复发：[[维护纪律]] §5 检查清单新增「frontmatter YAML 验证」项（可选项，失败即止）。

## 证据文件
- `06-案例沉淀/Agent教训/Obsidian图谱幽灵节点空文件.md`（报错文件，修后状态）
- 远端 commit `80f1a49`（含修复与全库复验）
