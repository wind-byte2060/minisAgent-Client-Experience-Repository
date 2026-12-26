---
type: case
kind: lesson
domain: 交付验证 / 测量与观测纯度
date: 2026-12-26
updated: 2026-12-26
sources: 12-26 罐头杯 v12 投喂面诊断批：为定位 v9 meow 面死因写 diag_blockers.py，wrapper 内对 `meow_worth`（fire 会突变 `meow_spots`/`last_meow`）调了两次（append 时一次 + return 时一次），第二次被第一次的 fire 挡掉 → 全批复现分从 v9 真实 598.7 掉到 566/0meow；A/B/C 三方式隔离（纯调用 / 纯 wrapper / 双调用）+ 独立进程 L0 vs L2 单调用核实，确认 566 是 harness 伪影非 bot 行为。产物流 shared/can-cup/handoff/v12-research/diag_ev2.py（单调用 L2 版，v9 基线 598.7 逐位复现）
status: active
tags: [case, harness-artifact, observation-purity, state-mutating-call, measurement, can-cup]
violated_rules: [02-动作-效果分离与验证纪律#5]
---

# 诊断harness对带突变副作用的函数调两次产生观测伪影，复现分塌被当bot行为

## 现象

为定位 v9 meow 触发器死因，写 `diag_blockers.py` 包 `bot.meow_worth` 记录每步阻塞原因。该函数 **fire 时会突变 state**（写 `state["meow_spots"][key]+=1`、`state["last_meow"]=step`）。wrapper 里我在「append 日志」和「return 结果」两处各调了一次原函数：

```
def w(st,state,legal,cleft):
    r = ORIG(st,state,legal,cleft)   # 第一次：fire 已突变 meow_spots/last_meow
    LOG.append(..., ORIG(st,state,legal,cleft))  # 第二次：被第一次的 SPOTCAP 挡掉
    return r
```

结果整批 20 板复现分从 v9 真实 622(s00)/598.7(mean) 塌成 566(s00)/0meow，我一度误判「v9 meow 面在某配置下会 0 meow」。

## 定位与核实（A/B/C 隔离 + 独立进程）

- 三方式对照 s00：**A** 纯 `ORIG` / **B** 纯 wrapper（只调一次）/ **C** 双调用 wrapper → A=B=622、C=566。差分锁定在「双调用」本身。
- 独立进程 L0（不调）vs L2（单调用、只读 re-derive 记日志）→ 20 板逐位一致 622/598.7。
- 判据：观测必须对被测对象 **读时幂等**。被测函数若带副作用（fire 改 state），wrapper 内调用次数必须 **恰好一次**；要记日志用第一次的返回值，不得为「保险」再调一次。

## 根因

把「观测」当成「重放」：为拿到「原始返回值」又在日志里重算了一次。对纯函数无害，对 **带突变副作用的决策函数** 第二次调用读到的 state 已被第一次污染 → 产出「被挡」假象 → 整段下游分析（blocker 分布、被挡 EV 面）建在伪影上。

## 判据（回血 02-动作-效果分离与验证纪律 规则 5：处置操作独立验证）

1. **观测纯度前置问句**：给任何被测函数套日志/wrapper 前，先问「它 fire/return 时会不会改它读的那份 state？」会 → wrapper 内调用次数必须锁死为 1，日志 append 复用同一次返回值，不得二次调用取「原始值」。
2. **伪影判别锚**：诊断出的异常若与「基线逐位复现」矛盾（这里 566 vs 已知 622），第一动作是隔离 wrapper（A 纯调用 / B 单 wrapper / C 双调用 三档 A/B/C），先证伪观测通道再信被测对象；不直接把观测输出当被测对象行为。
3. **单调用 L2 才是可信面**：带副作用函数的可信诊断=「恰好调用一次 + 结果读自该次返回」，任何 >1 次都是观测面污染，结论降级「未验证」。

## 终态

- 该伪影未进 v12 裁决（裁决用的 `diag_ev2.py` 是单调用 L2 版，v9 基线 598.7 逐位复现后才开跑）；`diag_blockers.py`（双调用伪影件）仅留档不复用。
- 下次写诊断 wrapper：默认给被测函数加「调用计数断言」(assert calls==per-step 期望值)，>1 直接报警。

## 边界

- 被测函数若**无副作用**（纯读），双调用无伪影，本判据不触发。
- 「隔离 wrapper 三档」成本面：每档一次 20-seed 引擎回放（~47s），比整批作废重来的成本低一个量级——伪影疑似时先跑 A/B/C，不默认信 C。
