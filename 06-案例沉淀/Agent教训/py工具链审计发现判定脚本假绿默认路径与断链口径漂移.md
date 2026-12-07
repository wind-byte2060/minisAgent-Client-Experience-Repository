---
type: case
kind: lesson
domain: 工具链审计 / 判定脚本工程
date: 2026-12-07
updated: 2026-12-07
sources: 本会话 py 工具链审计（两仓 99-附件/tools 5 脚本：minis gate_scan/generate_graph/ghost_shell_sweep/libmeta_build + todayAgent libmeta_build）；compileall 5/5 + pyflakes 0 + pytest 9.2.0 回归套；D1 修复现场（gate_scan 默认 ROOT 旧挂载名 → CWD 感知 + fail-closed，仓根 47 命中 rc=0 / /tmp rc=2）；D2 口径冲突现场（generate_graph 报 34 BROKEN vs libmeta broken=0）
status: active
tags: [case, py-audit, fail-closed, false-green, caliber-drift, resource-contention]
---

# py 工具链审计发现判定脚本假绿默认路径与断链口径漂移

## 摘要
用户指令「安装 compileall 和 pytest → 目的审计模型工作流中的 py 代码」。本地 py 全貌=两仓 `99-附件/tools/` 共 5 文件（minis 4 + todayAgent 1），compileall 5/5、pyflakes 0 警告、pytest 冒烟 0（无测试层）。审计主线结论 12-06 已下（两仓 libmeta_build 分化判为合法独立演化非漂移）。本次增量=搭 pytest 回归套 + 实跑坐实两个真缺陷 + 修 D1：
- **D1（已修）**：`gate_scan.py` 默认 `ROOT` 写死旧挂载名 `/var/minis/mounts/AI经验沉淀`（现改名 `AI经验沉淀池`），无参跑扫不存在的目录 → 静默 0 命中 exit 0，**假绿**（门禁形同虚设）。修复=默认改 CWD 感知 + 库根不可识别 fail-closed exit 2。
- **D2（已修）**：`generate_graph.py` 断链口径报 34 条 BROKEN（99-附件第三方快照未豁免 + 行内代码里的双链占位符不感知），而权威口径 `libmeta_build.py` 报 broken=0 → 两工具对同一断链事实并排各报各的，口径漂移。修复=graph 豁免 99-附件 + 剥行内代码，对齐 libmeta，重跑 broken=0。
搭回归套时反复 OOM（proot signal 9）不是代码 bug，是**资源特性被误操作放大**：忠实 fixture 含 `.git`/99-附件 57.8M，全库扫描类测试天生慢；`-m slow` 把 3 个重活塞**同一 pytest 进程**串行跑，Python 子进程内存跨测不回收、越叠越高顶穿 4.8G。拆成各起独立进程后全绿。

## 事实与证据（2026-12-07，独立实跑，非采信推断）
1. **D1 假绿坐实 + 修复验证**：`rg` 盘两仓 tools 写死挂载路径，唯一命中=`gate_scan.py` 旧挂载名；仓根无参跑修复后 `条文层总命中: 47`（坐实 12-03 基线）、rc=0；`/tmp` 无参跑 `[gate_scan] FAIL-CLOSED: 库根不可识别`、rc=2。两仓 tools 无残留写死旧挂载名的活代码。
2. **D2 口径漂移坐实 + 修复验证**：`generate_graph.py` 修复前输出 `broken=34`（逐条 99-附件快照 + 行内代码假阳性），`libmeta_build.py` 输出 `broken=0`。根因=graph 的 `os.walk` 只排 `.obsidian/.git/.trash`，**未豁免 99-附件第三方快照**；正则只跳 ``` 围栏、**不跳 backtick 行内代码**，把 `06-案例沉淀/Agent教训/第三方仓库审计与纪律文本补平.md` 第 43 行的字面双链占位符示例（F-8 既判例）里的省略号被当成断链 target。libmeta 有豁免层 + 行内代码感知（维护纪律 §5 第 67 行 `re.sub` 剥行内代码），graph 没有 → 口径分叉。**修复**：graph 的 `os.walk` 排除项加 `99-附件`（对齐 §7.3 快照豁免）+ 双链解析前加 `re.sub(r'`[^`]*`', '', line)` 剥行内代码（对齐 §5 判例）；重跑 `broken=0`，与 libmeta 口径一致。修前判例：35 条 broken 全为假阳性（33 条 src 在 99-附件 + 3 条省略号 target，非 99 且非省略号=0），无一条真断链被误吞——先枚举分类再动手，避免豁免面误伤真断链。
3. **OOM 真因分诊（资源特性，非代码 bug）**：单测最重项各独立跑均绿——compileall 0.55s / pyflakes 0.59s / libmeta 各 <1s / graphviz 各 ~13s 峰值 ~400MB / gate_scan 全库 ~72s。`-m "not slow"` 默认快套 2.76s（6 passed + 1 xfail）。死的全是「3 重活同进程串跑」叠穿 4.8G；单起进程全过。`generate_graph.py` 只吃 `[vault根]` 一参、dpi 150 写死、无 `--dpi`/`--check`（早先「假设加了 72dpi 开关」的 edit 实际 old_string 未命中失败，测试现干净只传 `"."`，无假 flag）。

## 分析链
观察：审计一个"看起来秒级"的回归套反复被 signal 9 杀、用户三次追问"为什么慢/有 bug"。→ 机制：把「代码 bug」和「资源特性」混为一谈，又用 `| tail` 管道吞中间输出造成"挂死 10 分钟"的观感，两者叠加放大焦虑。→ 真因分三层：**① 资源特性**（重活同进程串跑内存不回收）非代码 bug，解法=重活各起独立进程 + 默认快套排除重项；**② 工具自身真缺陷 D1**（默认路径随环境漂移→假绿）已修，fail-closed 是正确形态；**③ 工具自身真缺陷 D2**（两生成物对同一事实并排报不同值）是口径漂移，权威只有一个（libmeta），graph 应对齐而非并排。→ 结论：慢≠bug，先把"资源特性 / 真缺陷 / 测试自身缺陷"三族分开，再各自对症；判定/扫描脚本的默认参数不写死随环境漂移的绝对路径，无参运行库根不可识别即 fail-closed，杜绝"扫空目录静默 0 命中"假绿。

## 可迁移教训
- **主回血 → [[02-通用方法论/判定型脚本的fail-closed纪律|判定型脚本的fail-closed纪律]] 新增规则 7**（默认路径/参数不写死随环境漂移的绝对路径，CWD 感知；无参运行库根不可识别 fail-closed exit 非零，不静默 0 命中；边界扩展：只读扫描类失效面=假绿非误删，同样适用）。
- **次回血 → [[02-通用方法论/单一事实来源纪律|单一事实来源纪律]] 规则 1 补判例**：D2 是"两个生成物对同一断链事实并排各报各的"漂移实例（graph 34 vs libmeta 0），权威载体唯一=libmeta，另一工具复用其豁免层+行内代码感知规则对齐，不并排维护第二套口径。
- **记一笔（不上 02，判例留存）**：重活回归套资源特性=重测各起独立进程、默认套排除重项（`pytest -m "not slow"` + 重测单独跑），别 `-m slow` 一把选全塞同进程；用 `--durations` 定位真正慢点，不靠 `| tail` 盲跑制造挂死观感。
- **记一笔（不上 02，文档示例纪律的自洽陷阱）**：写文档描述「某缺陷/某判据」时，自己正文里别放字面双链占位示例（哪怕只为举例说明该缺陷形态）——libmeta 断链正则只要见裸双开括号就抓 target，而 `re.sub(r'`[^`]*`')` 剥行内代码是成对剥除，一行里反引号奇偶错位时该占位会落在"非代码"区间被当成断链 target。本次写 D2 描述时自己踩了（正文放了"双开括号+省略号"占位，libmeta 报 broken=1，改成"双链占位符"文字描述后归 0）；且**本条教训自己在举例时必须避开它描述的缺陷**——若为说明它而再写一次裸双开括号占位，就当场复现一次 broken=1（递归陷阱：描述缺陷的文档自身要遵守它描述的纪律）。这是维护纪律 §3 第 2 条「示例双链/占位词放围栏内、正文不写裸双开括号」的又一实例，新细化触发面=「同行多反引号时行内代码剥除奇偶错位」。

## 修复/处置
- 已修：D1 gate_scan 默认 ROOT → CWD 感知 + fail-closed（挂载区 file_edit 原子写，未用 sed -i），仓根 47 命中 rc=0 / /tmp rc=2 验证全绿。
- 已修：D2 generate_graph 断链口径对齐 libmeta —— `os.walk` 排除项加 `99-附件`（§7.3 快照豁免）+ 双链解析前 `re.sub(r'`[^`]*`', '', line)` 剥行内代码（§5 判例）。重跑 `broken=0`，与 libmeta 一致。修前判例=先枚举 35 条 broken 全为假阳性（33 src 在 99-附件 + 3 省略号 target）才动手，避免豁免误伤真断链；改动静不大（两处各一行 + docstring 同步），原判「改动静大」是未枚举分布前的误判。
- 回归套：`/var/minis/workspace/audit-py-tools/test_py_tools.py` + `pytest.ini`（默认快套 2.76s），fixture rev 键控复用（源仓 HEAD 未变不重建），D1/D2 已修，回归套两族去 xfail marker 转稳定通过，D1 无参跑翻绿、D2 独立进程 `broken=0` 翻绿；`test_libmeta_minis_broken_zero` 的 md_files 基线随库新增 1 条 06 lesson 由 118→119（记录族，内容变更需人工刷新，非缺陷）。

## 证据文件
- 回归套：`/var/minis/workspace/audit-py-tools/`（test_py_tools.py 10 测试 + pytest.ini + fixtures/ 两仓忠实副本 + .rev）
- D1 修复现场：仓根无参 `条文层总命中: 47` rc=0；/tmp 无参 `FAIL-CLOSED` rc=2
- D2 现场：修复前 `generate_graph.py` 报 broken=34 vs `libmeta_build.py` broken=0；修复后 graph `broken=0` 对齐
- 两仓 5 脚本：`rg --files 99-附件/tools -g '*.py'`（minis 4 + todayAgent 1）
