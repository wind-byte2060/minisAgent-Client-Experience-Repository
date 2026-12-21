---
type: case
kind: lesson
domain: prompt 优化 / RSI 活体 / 运行环境自测
date: 2026-12-21
updated: 2026-12-21
sources: 自有 12-21 16:35 ③ DSPy/MIPROv2 活体验证（demo_ttp.py TTP 5 类 24 条，关缓存重跑 exit=0 缓存残留 0；untuned holdout 1.00 打满→优化器保持原 instruction 与基线打平；活体坑=dspy 默认 disk cache 致二次编译回放不可信）
status: active
tags: [case, dspy, miprov2, prompt-opt, headroom, disk-cache, rsi-live]
violated_rules: [02-运行环境自测纪律#1, 02-确定性策略迭代与EV闸门纪律#4]
---

# 小语料强基线无headroom致prompt搜索坍缩，且dspy默认disk cache污染二次编译基线不可信

## 摘要
DSPy 3.5 + MIPROv2 跑 TTP 5 类分类（24 条，8 holdout）。基线 untuned holdout 已 1.00（8/8）打满 → MIPROv2 无 headroom，最优 trial 保持原 instruction（Instruction 0）只挑 2 条 few-shot demo，与基线打平。活体坑：`dspy.LM` 默认开 disk cache（`/root/.dspy_cache`），二次编译 1s/1575it/s 全缓存回放——不关缓存读出的「优化结果」不可信。

## 事实与证据
- bridge：shell → 本地 OpenAI HTTP `:18321`（bridge_server.py）→ `minis-model-use`，无 key；3 次重试修偶发空响应后基线 holdout 0.88→1.00。
- `configure_cache(enable_disk_cache=False, enable_memory_cache=False)` + 清 `/root/.dspy_cache` 后重跑 exit=0、缓存残留 0。
- MIPROv2 4 trial，最优「保持原 instruction + 2 persistence demo」，holdout 与基线 1.00 打平（VERDICT 原判词 ties baseline）。
- 3.5 API 坑：`dspy.inspect_text` / `settings.cache` 不存在；demos 存于各 `predictor.demos`（MIPROv2 装配点 `predictor.demos=demo_candidates[i][j]`）。

## 分析链
① **强基线坍缩**：24 条小语料 + 强模型，untuned holdout 已 1.00 → 优化器无 headroom 可寻，搜索退化为「保持原 instruction + 选 few-shot」，与基线打平。与 v11「上界 PASS ≠ 参数面兑现」同族：搜索/优化面在天花板下零增量是权威事实非运气。〔已证实：holdout 打平、instruction 未变〕
② **disk cache 污染**：`dspy.LM` 默认 `enable_disk_cache=True`，确定性候选 prompt 命中同 key 直接回放 → 二次「编译」1s/1575it/s 全缓存假象，若不关缓存不读残留在报「优化生效」= 假信心。〔已证实：清目录 + 关缓存后时间线恢复正常〕

## 可迁移教训
1. **prompt/参数搜索前先测基线 headroom**：untuned 已打满（holdout≈1.00）→ 搜索无增量可兑现，直接不烧搜索（规则 4「先跑基线锁底分，实测差值正才启用」）。见真增量须换 headroom 更大的任务（弱基线或更难语料）。
2. **可复现性面先探默认缓存**：任何「编译/评估」框架开跑前查有无落盘/内存默认缓存，不探=二次跑可能是回放非真算；可信跑法=关缓存 + 清缓存目录 + 跑后核残留为 0（规则 1 干净基线：副作用未冻结时测出的「现状」已被自己污染）。
3. DSPy 3.5 活体：`configure_cache` 关双缓存；`predictor.demos` 才是 few-shot 落点（无 `inspect_text`/`settings.cache`）。

## 修复/处置
demo_ttp.py 关缓存 + dump 打真实 demos；bridge_server.py 加重试。RSI 活体验证 ③④ 均判「强基线/强模型下搜索面零增量」。

## 证据文件
/var/minis/workspace/dspy/{bridge_server.py,demo_ttp.py,run_trusted.log}；12-21 16:35 日志。

## 关联
同族：[[oracle完美信息上界PASS立项，不完美噪声agent兑现不了gap致负增量|v11 上界不兑现]]、[[进化扫描gate集微增过闸但holdout净差在噪声带判平手冻结v9旋钮面|④ 旋钮面判平手]]；回血 [[02-通用方法论/运行环境自测纪律|运行环境自测纪律]] 规则 1（干净基线）+ [[02-通用方法论/确定性策略迭代与EV闸门纪律|EV闸门纪律]] 规则 4（先锁基线 headroom）。

## 反例/边界（偏见审查位，2026-12-21 加）
- 暂无已知反例；「强基线坍缩」边界待后续弱基线/更难语料任务回填（headroom 更大时 MIPROv2 是否真兑现增量）。
