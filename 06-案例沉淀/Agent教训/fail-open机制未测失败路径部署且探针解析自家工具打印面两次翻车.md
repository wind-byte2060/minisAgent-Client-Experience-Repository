---
type: case
kind: lesson
domain: 工具自测 / 异常容错
date: 2026-12-19
updated: 2026-12-19
sources: 自有 12-19 miss-log 接线批实录（rule_router.py +log_miss 与 probe.py 两轮实现翻车，2026-12-19）
status: active
tags: [case, tool-self-test, fail-open, stdout-parsing, structured-interface]
violated_rules: [02-假设显式化#5]
---

# fail-open 机制部署前未自测失败路径，探针解析自家工具打印面两次翻车

## 摘要

同批两个活体坑：① `log_miss`（fail-open 写盘）首版 `round(None, 2)` 在零候选分支炸 TypeError，且 `except OSError` 兜不住——**异常容忍机制自身在部署前没走过一遍失败路径**，靠撞一次真实崩溃才修（改 `except Exception` + None 分支）。② probe.py 两次解析 bug（regex 对不上 CLI 输出格式 / tag 带空格致统计全偏）→ 最终版放弃解析 stdout，改 `importlib` 直接调 `score_all` 拿结构化数据。

## 事实与证据

1. **fail-open 面**：`log_miss` 设计意图=「写失败静默丢弃，不影响路由」，但首版 `top1` 参数在「无候选」分支传 None，`round(None, 2)` 抛 TypeError 被 `except OSError` 漏接 → 路由主路径 rc=1（fail-open 变 fail-closed，且是设计外异常）。修=异常面探全（`except Exception` + 各参数面 None 分支各过一遍），三仓部署前补真跑零候选 + 弱候选 + 强看三条路径。
2. **打印面解析**：probe.py 第一版 regex 匹配 CLI 的人类可读输出（行首 `[tag] [score]` 格式），词表带空格全偏；第二版改 parse 仍不稳；最终版 `importlib` 加载 `rule_router.score_all` 直接取结构化返回——解析翻车两次后判定「打印面=展示派生面，源码在手时函数接口=权威面」。

## 判例（已回血 02-假设显式化 规则 5 判例区）

- **异常容忍路径的第一份测试=失败形态表**：fail-open / 降级 / 兜底类机制，部署前须把「各参数取什么值会让这条路径真的不工作」逐一实跑一遍（None / 不可写 / 权限 / 磁盘满同族变体各一条），过了才许进仓——「我写了 except」≠「except 面探全」，判据=对每个入参面自问「这个值打进来会不会在 try 块里炸」，炸而 except 类型接不住=漏面。同 12-17「判据函数退化输入形态表」判例同族（那条管正常判据函数，本条管异常容忍路径）。
- **测自家工具：源码在手时不 parse 打印面**：对自写工具做批量/探针测试，取结果走函数级结构化接口（import 调用返回 dict/list），不走「跑 CLI 再 regex stdout」——打印面给人看（格式随展示需求变更、tag 内空格/数字漂移都会让下游统计静默全偏），接口面给机器用（与源码同步演化）。判据：解析翻车一次即改接口通道，不再修第二版 regex（第二版 regex 仍是同族假闭环风险）。例外=工具只在子进程通道可达（跨语言/跨容器）才允许解析 stdout，且须对输出格式断言先行（首行哨兵 / schema 自检）。

## 关联

- 回血规则：[[02-通用方法论/假设显式化]] 规则 5（退化输入形态=基线判例同族；负例同族变体判例补 fail-open 失败面）
- 近亲：[[判据函数退化输入与状态机阈值死区致僵直]]（12-17，判据函数退化输入首测）；[[自建机检面三缺陷子串假通过定义自指子号漏抽]]（机检负例同族变体）；[[确定性策略迭代与EV闸门纪律]]（翻转信号同帧落地）
