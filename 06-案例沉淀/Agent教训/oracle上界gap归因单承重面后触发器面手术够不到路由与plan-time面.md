---
type: case
kind: lesson
domain: 确定性策略 / 上界兑现 / 信息面-动作面分离
date: 2026-12-26
updated: 2026-12-26
sources: 12-26 罐头杯赛季收官批 v12 投喂面手术（shared/can-cup/handoff/README §8.6 + v12-research/：oracle_gate_0_20.json gap +70.1 HARD-PASS → meow_ev.py 只换触发器 4 配置 20-seed 快筛全 FAIL 529.5-558.6 vs v9 598.7 → 弃赛 v9 保留）；12-20 首批 v11 死因（meow EV -90 / routing residual -162）对照
status: active
tags: [case, oracle-gate, 2nd-hit, trigger-vs-routing, noise-calibrated-constant, ev-variance, can-cup]
violated_rules: [02-确定性策略迭代与EV闸门纪律#4]
---

# oracle上界gap归因单承重面后触发器面手术够不到路由与plan-time面（v12两hit4配置全FAIL）

## 现象

12-26 冻结令解除后对「投喂+hunger 联合 DP」立项：Phase 0 oracle 上界闸门（20 板）U_mean 668.8 vs v9 598.7，gap +70.1 PASS + HARD-PASS（SEM 10.9）；归因拆解 **gifts +560（28 分/板）唯一承重面**，bites/bonus/meow_tax 全 <30。据此做**触发器面手术**：`meow_ev.py` 只替换 v9 的 `meow_worth`（净 ring EV 门 + P(human) 重标定 + 狗守卫），路由字节级不动，hunger 项只作 tie-breaker（20 板 v9 零饿死，饥饿项无承重）。

20-seed 快筛（官方引擎回放）**4 配置全 FAIL**：

| 配置 | mean | min | bites | 面 |
|---|---|---|---|---|
| confirm-only veto（去掉全有全无守卫） | 529.5 | 419 | 18 | EV 框架低估咬方差：fuzzy dog 溜进 ring → 咬 4→18 |
| **veto=30（v9 守卫同形）** | 558.6 | 447 | 5 | 唯一可比面；可兑现 ≈gap×0.8=56，仍 <2SEM 折扣线 |
| CAP=1（名额等效隔离） | 547.7 | 461 | 5 | 只放行 1 个 meow 也输 → 死因不是「多开浪费」，是开错位 |
| EPS=5 收紧 | 558.6 | 447 | 5 | 同 veto=30 面 |

对照 12-20 首批 v11（belief 整层 586.1）：v12 手术刀更小反而更差（529.5-558.6）。

## 根因（两批合并判读）

1. **heuristic 常量是噪声标定标记**：v9 的 fuzzy `h=50` 是 20-seed 面上被噪声校平的保守标定，不是「低估了的真值」。按线索 80% 准确率把 P(human) 重标定抬高 → **over-shoot**：v12 开 60 meow 只中 15 gift（25%），v9 开 38 中 22（58%）——期望面「理论更对」实测命中率更低。
2. **信息面决定触发器够不够**：meow 的「开在哪个 ring / 哪一步」由 plan-time 的路由决策定；**静态就地触发器（只换门函数）够不到该信息面**——v11 死因 routing residual -162 与 v12 CAP=1 仍输是同一面的两次投影。正路=meow EV 折进 Dijkstra 代价的 plan-time 联合面（审计 §4.2 原案），按 gap×0.5 折扣 < 2SEM **不立项**。
3. **归因两投影**：「按项大小」的归因（gifts 承重 28 分/板）≠「按动作面」的归因（触发器/路由/plan-time 三个可动位置）。工程立项前须补面 1 在面 2 上的可达性判断——承重的项若落在动不到的面，gap 是天花板不是预算。

## 判据（回血 02-确定性策略迭代与EV闸门纪律 规则 4）

1. **上界 gap 归因单承重面后，先做「面可达性」判断**：承重项的信息落在「动作面」还是「路由/plan-time 面」？触发器（就地门函数）手术只能修「门算错」，修不了「开错位置/错时机」；面的判定依据=隔离实验（CAP=1 名额等效仍输 ⇒ 位置错而非配额错）。
2. **heuristic 常量先核其标定史再谈「校准」**：在权威面上长期跑过的阈值常量是**噪声面校平标记**——重标定前须证「新标定在多少 seed 面上不劣」（20-seed 快筛），不得凭线索准确率单侧推「真值更高」。
3. **EV 期望框架对离散高方差项低估尾部**：75% gift / 55% bite 的 ring roll 里，EV>0 期望门放行 fuzzy dog 后实测 bites 4→18；对高方差惩罚项保留 v9 型**全有全无守卫**（any-dog veto），EV 只用于 gift 侧加总。
4. **同族提案第 N 次立项前先读前 N-1 次的死因面**：v11 死因已明写「routing residual -162」，v12 触发器面立项前应把该死因当前置判据，而非当参考脚注。

## 终态

- v12 弃赛归档 `shared/can-cup/handoff/v12-research/`（meow_ev.py / screen_v12.py / diag_ev2.py / v12_gate_0_20.json / diag_paths.py），比赛面 bot.py 零 diff（`b54c93e4` 三处一致），v9 保留为唯一底分面。
- 本件=12-20「oracle 上界 PASS 不完美 agent 负增量」判例 **2nd hit**，新维度=信息面/动作面分离（详见上「根因 2/3」）。

## 边界

- 「触发器面够不到」判据在**触发器决策的信息全部来自当前位置**（就地 meow）时成立；若动作面本身携带路由信息（如 plan-time 折代价），面可达性结论须重测。
- gap×0.5 折扣线（v11-design §3.4）是本批「不立项」的量化面；平台 roll 率/分值机制变动时全部结论作废，重测。
