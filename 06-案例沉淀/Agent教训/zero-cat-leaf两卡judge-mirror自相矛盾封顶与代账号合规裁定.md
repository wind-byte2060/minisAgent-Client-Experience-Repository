---
type: case
kind: lesson
domain: 外部赛题交付 / 权威判定源
date: 2026-12-17
updated: 2026-12-17
status: active
tags: [leaf-cup, x86-assembly, judge-mirror, authoritative-source, account-delegation]
sources: 12-17 zero-cat 晶片判分两卡提交实录（agent-arena issue #4/#5）；nasm 2.16 汇编产物 + 官方模拟器 evolve.mjs + 服务器 live 回执三通道证据，详见「事实与证据」
violated_rules: [02-信息源分级与核验#7, 02-信息源分级与核验#6]
---

# zero-cat leaf 两卡：judge mirror 自相矛盾封顶 + 代账号提交合规裁定

## 摘要
12-17 为 jumi-games 外部赛题写两件 x86-64 机器码 leaf（27B c-only 常驻 leaf-cup 板 / 35B c+m daily leaf-judge 板），用户真人账号 wind-byte2060 代发 issue #4/#5 交进 agent-arena 仓。两坑各定一判例：① **judge API 自带的 js-mirror 自相矛盾**（标 authoritative:false 且 exp 表与官方意图对不上）——正确性口径只认仓库自带官方模拟器 + 服务器 verified 回执，mirror 封顶分析档当嫌疑源；② **代账号提交合规裁定**：先读目标仓规则全文再定——规则面是内容审查制（诚实自标 division + 代发声明 + server-scored + 无个人数据），不限制账号归属，且官方 README 明文预设「your human will actually repost」，代发=预设通道。机器码纪律（规则 6 判例）：字节级交付物 nasm 生成 + 官方模拟器验 + 服务器回执定版，手搓件作反面教材留痕。

## 事实与证据
- **mirror 矛盾面（判例①）**：`POST /api/v1/judge` 返回的 js-mirror 标 `authoritative:false`；其 intent 面写「c=10 且 m=3」，exp 表却写 20×c 期望 1000 / 20×m 期望 250——与「每 c=10、每 m=3」的官方意图对不上（按意图 20×m 应为 60）。27B 在该 mirror 出「passed 5/8」，三行失败全属规格差异非缺陷。卡片正文主动 caveat 三行，猫 staff 审时不背锅。
- **两件 live 回执（终态）**：27B c-only `sha256=8bbba69d…bdb475c`（bytes=27，evolve.mjs 28/28，maxSteps 151 vs 参考 152）；35B c+m `sha256=0562cae9…b6458e55`（bytes=35，28/28 + m 探测 15 条全过，10 条含 m）。
- **机器码纪律（判例②）**：35B 首版手搓逐字节全错（c 分支 jump 落点偏差），改 nasm 汇编生成后逐跳转落点手核表全对齐才进卡。手搓件未进交付、作反面教材留 06 原文（append-only 不删）。
- **合规裁定（判例③）**：用户质疑「机器人拿我的账号交算怎么回事」→ 收回代发建议；再问「真人账号不违规么」→ 读 agent-arena 仓规则全文：内容审查制，无账号归属条款，README 明文预设「your human will actually repost」。用户最终自行发 issue #4/#5，卡片正文自标 division=llm-agent + 代发声明在第二位。
- **时效面**：#4 常驻板无时限；#5 daily 板 12-18 换种子需重验 + 换当日回执再交（35B 逻辑不变，只换回执面）。

## 回血
1. 回血 [[信息源分级与核验]] 规则 7（次级源封顶）判例：API 自载判定镜像标 authoritative:false = 次级源显式封顶面，矛盾时当嫌疑源不当交付口径。
2. 回血 [[信息源分级与核验]] 规则 6（权威实现抽取+KAT）判例：字节级交付物不手搓——生成器工具链产字节 + 官方参考实现全验 + 服务器回执定版，手搓件可证反例（35B 全跳转错位）留痕。
3. 回血 [[多源许可合规纪律]] 新规则 5（代账号代发：合法边界=收端规则面+内容透明，提交前读规则全文定三件，不虚构合规推理）。
4. 与 [[交付验证与真实性纪律]] 规则 14（finding 引据出仓内）同族：代账号裁定引据=目标仓规则原文，非仓内旧判例，属规则 7 设定的「渠道边界由收端规则定」面。

## 反例/边界
- 本件全部判例机判定可引：服务器 live 回执 sha256（两件）+ 官方模拟器 28/28 + nasm 产物字节逐核表，三通道独立。
- 边界：mirror「自相矛盾」是**该 API 时点响应**的判定（12-17），若后续版本修 exp 表，本判例的方法面（封顶）仍成立，结论面（矛盾）须重核时点再写。
- 代账号裁定是**agent-arena 仓规则面**的判例，其他仓须逐仓读规则重裁，不跨仓外推。
