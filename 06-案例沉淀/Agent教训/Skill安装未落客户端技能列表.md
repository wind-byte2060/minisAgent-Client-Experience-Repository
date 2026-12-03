---
type: case
kind: lesson
domain: Agent 技能工程 / 平台安装
date: 2026-12-02
updated: 2026-12-03
sources: 本 agent 会话 npx skills add -g 安装记录；/var/minis/skills/agently-mail/SKILL.md 与 ~/.agents/skills/agently-mail/ 双路径实测对照（安装即消费端核验，12-02）
status: active
tags: [case, skill, installation, platform-divergence]
---

# Skill 安装未落客户端技能列表（安装「成功」但消费端不可见）

## 摘要
按第三方文档 `npx skills add … -g` 安装 agently-mail skill 后，在 Minis 全局技能列表里看不到它——安装命令落在通用 agent 目录 `~/.agents/skills/`，而 Minis 消费端读的是 `/var/minis/skills/`，两个目录体系不通。修复=手工复制到消费端目录。教训：**skill/插件安装类任务必须以「消费端注册表/列表可见」为验收面，安装命令退出 0 只是动作层完成，不是效果层达成。**

## 事实与证据
- 采集时间：2026-12-02 07:4x（沙箱 Alpine）。
- 文档步骤（agent.qq.com/doc/cli-setup.md）：`npx skills add https://agent.qq.com --skill -g -y`。
  ① 首次按文档原样执行报错 `[SKILLS_OPTION_REQUIRES_VALUE] --skill requires a skill name`；
  ② 补技能名 `--skill agently-mail` 后成功，输出 `✓ ~/.agents/skills/agently-mail`（universal + symlink 到 49 个 agent 工具目录）。
- 装完即在 Minis「全局通用 skills 列表」不可见（用户报告）；
- `ls /var/minis/skills/` 只有 `skill-creator`；`~/.agents/skills/agently-mail/` 有 SKILL.md（10932B）；
- 修复：`cp -r ~/.agents/skills/agently-mail /var/minis/skills/` → 两侧并存，原目录保留不影响其他 agent 工具。
- 旁证：Minis 的 skill 契约（系统提示词 available_skills 段）只声明 `/var/minis/skills/<name>/SKILL.md` 一个来源，无 `~/.agents` 回退。

## 分析链
- 观察：安装输出自报成功 → 消费端列表不可见。
- 机制：`skills` 安装器按「通用 agent 目录约定」落盘（`~/.agents/skills/` + symlink 矩阵），各客户端运行时是否读取该目录**逐家不同**；Minis 是白名单式单目录加载，不读通用目录。安装器输出里「universal: … +14 more」的 supported 列表并未宣称覆盖 Minis 类自管 skill 目录的客户端。
- 结论（已证实）：安装目标目录 ≠ 消费端加载目录，装完必做消费端可见性核验。
- 推测（未独立验证）：Minis 可能未接入 `~/.agents` 约定是因为其 skill 体系早于该约定/有意隔离（未查源码）。

## 可迁移教训
1. **安装类任务的双层验收**（回血 02）：动作层（命令 exit 0 + 文件落盘）与效果层（消费端注册表/技能列表/命令 `which` 可见）分开记账；交付时按 [[动作-效果分离与验证纪律]] 写明当前停在第几层。已回血 → [[Agent技能工程纪律]] 规则 10。
2. **目录约定差异先探测后安装**：装 skill/插件前 `ls` 消费端实际读取的目录（Minis=`/var/minis/skills/`），装完立即回读该目录确认——一查就知道两边是否同源，成本一步 `ls`。
3. **第三方文档的「通用安装命令」按本机平台重新实例化**：文档面向其「supported agents」列表写；目标客户端不在列表 ≠ 命令无效，而是落点不可用。文档里的选项缺省/必填（如 `--skill` 实际必填技能名）以本机实测报错为准，不按文档字面复读。

## 修复/处置
- 已做：复制到 `/var/minis/skills/agently-mail`；原 `~/.agents/skills/` 目录保留（其他 agent 工具仍可用）。
- 推荐：同类安装（CLI 插件、agent skill、IDE 扩展）交付语术统一为「已安装到 X；消费端 Y 已核验可见」或「已安装到 X；消费端 Y 未核验，待重启/刷新后确认」。

## 证据文件
- `/var/minis/skills/agently-mail/SKILL.md`（复制后实例）
- `~/.agents/skills/agently-mail/`（原安装产物）
