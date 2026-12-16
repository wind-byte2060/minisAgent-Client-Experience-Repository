---
type: workflow
domain: Android 移动端 / 隐私与性能配置治理
updated: 2026-12-16
sources: 抽象自 06 案例 [[部分枚举下完成结论被用户补扫纠正]]（12-12 某中端机型厂商 ROM 实操：settings 三命名空间 + device_config 全 dump，共落写一批隐藏追踪键；先漏第 4 源 device_config 与 3 颗追踪键被用户「有遗漏的隐藏开关 你补扫一下」纠正才补出；**厂商私有追踪键名清单属可封堵面，不入公开仓（判据见文末红线：按厂商反应通道分档，与故障反馈实名面不混）**）；回血 02 [[动作-效果分离与验证纪律]] 规则 7（负面/完成类结论前先全源面枚举）。校验面：12-16 同版本 OTA 重批回弹复查活体（boot reason=ota、build 未动，secure 面 2 键回弹，步骤 5 回弹判读通道面即出自本批；各批次设备/键名属可封堵面，本 SOP 只留通用结构）
status: active
tags: [workflow, android, settings, privacy, hidden-toggles, sop]
---

# Android 隐藏配置开关面全扫 SOP

> 垂直专项：扫清一台 Android 设备上**用户 UI 无入口（或入口极深）但 shell 可达**的配置/开关面（隐藏 settings 键、device_config 旗标、persist 属性），用于隐私去追踪、性能调优，或在**恢复出厂/大版本 OTA 后复查关开关面是否回弹**。
> 核心结论先行：开关源面不止 settings 三命名空间——**device_config 是第 4 源、persist 是只读面、vendor 命名空间固件相关**；「全扫完」的判定=逐源面探活在清单上打勾，漏探一面=结论不成立。
> 适用面：Android 11+ 厂商 ROM（本 SOP 在一台中端 SoC 机型验证，**键名跨 ROM/机型不通用，枚举面通用**；具体键名与值属厂商私有面，逐机型现查，不入公开仓——判据见文末「敏感面红线」，**与厂商故障反馈（保留实名）不混**）。

## 触发
- 用户问「还有没有隐藏开关/暗门/上帝模式」（指 UI 藏起来但底层留着的开关，非 root）
- 恢复出厂 / 大版本 OTA 后复查此前关掉的开关面是否回弹
- 批量写 settings 关开关后的长期效果验收

## 前置
- Shizuku 或 adb shell（uid 2000 足够，settings/device_config 读写全在 shell 层，**无需 root**）
- 设备型号 + Android 版本 + 厂商 ROM 名（键名与源面可用性随固件漂移，**记进本地结论、不入公开仓**）
- 写前留基线快照：每个源面全量 dump 存盘（`settings list <ns>` / `cmd device_config list` / `getprop`），diff 才有依据

## 步骤

### 1. 源面全量枚举（5 面逐一探活，漏探=结论不成立）

| 面 | 枚举命令 | 写通道 | 判活判据 |
|---|---|---|---|
| settings global | `settings list global` | `settings put global <k> <v>` | 非空 |
| settings secure | `settings list secure` | `settings put secure <k> <v>` | 非空 |
| settings system | `settings list system` | `settings put system <k> <v>` | 非空 |
| **device_config** | `cmd device_config list`（二进制 `/system/bin/device_config`，Android 12+） | `cmd device_config set <ns>/<k> <v>` | **最易漏的第 4 源** |
| persist 属性 | `getprop \| grep -E '^persist\.'` | **shell 写不进**（`setprop persist.*` 探针实测 Failed，仅 system_server 可写） | 只读面，无用户可控开关，记「不可写」即可 |

另探 `settings list vendor`：部分固件报 `Invalid namespace 'vendor'`=该固件 settings 命令面不存在此命名空间（**记「该固件无」，不外推成「所有固件无」，换固件重探**）。

### 2. 关键词粗筛（活件 dump 存盘后本地筛，勿在 shell 里跑多行循环）

大小写不敏感词表（通用）：
```
track|telemetry|analytic|stat|collect|crowd|diagnostic|feedback|upload|report|uep|experiment|personal|recommend|ad|suggest|push|oaid|privacy
```
命中件逐个读语义定档。**通道坑**：shizuku exec 内联多行 for/while 循环会被 sh 拼接成畸形命令（BusyBox 判例），dump 一条命令拉回本地文件再 grep/rg 筛。

### 3. 三档判定（写之前先判开关极性，勿统一写 0）

| 档 | 判据 | 处置 |
|---|---|---|
| A 纯追踪面 | 数据回传/读取/采集，关掉零功能损失 | 写 0（或限制态） |
| B 功能取舍面 | 关掉有实际代价（反诈云/云同步/自动更新/安全扫描） | **留人审口给用户挑**，不代决 |
| C 性能面 | 动画缩放/帧率类，纯体验参数 | 按用户偏好写，**档位随机型性能分档**（判例见下） |

**极性反常规判例（写 0 前必查语义）**：限制/防止类开关的 ON=保护——「限制某设备广告 ID 发放」类键写 ON/true 才是收紧，写 0/false 反而是放开；「后台管理总闸」类键关了反而放行垃圾。**统一「追踪键全写 0」是错的，须逐键读语义定极性**——具体键名与正确值逐机型现查，不入公开仓。

**动画档位判例（C 档）**：三项 `*_animation_scale`（默认 1.0）不宜无脑写 0.5。**高端机（高刷常驻 + GPU 余量大）0.5 收益大；中端机 0.5 常为负优化**，三层机制：① 帧数摊薄（短动画在高刷被 SoC 压回低刷场景时帧数不足，跳步感）；② 内容与动画脱钩（中端机 App 内容就绪慢，动画先演完接空白画面，体感更滞）；③ 厂商自持动效失速（vendor 硬编码时长不吃 framework 乘数，压缩后两套节奏错拍）。**中端机保持 1.0 或 0.75 更稳；C 档属体验面，拿不准按 B 档留人审口，不替用户按「默认快」推。**

### 4. 落写 + 双复读 + 回摆监控

```
settings put <ns> <k> <v>（逐键，逐键回执）
20s 复读一次 + 37~60s 再复读一次，全 = 期望值才结案
```
- **回摆判例**：部分服务会周期性回写默认值——写完即复读 0 不等于长期生效，**挂延迟复读任务（~1h）做长时监控**，UI 层开关才是持久面。
- 服务自持键（引擎服务重启时可能回写默认值）记**观察项**不回写，避免与服务写冲突。

### 5. 关闭面回弹复查（重置/OTA 后场景）
- 对照基线快照逐键 diff：回弹件逐个写回；禁用包面（`pm list packages -d`）同法复查（APEX 包 dumpsys 报 enabled 是假阴性，以 pm disable 回执为准——见既有判定 SOP）。
- 回执面全 0 后才许声明「关开关面复原」，并标注「持久性受服务回写限制，UI 层才是持久面」。
- **回弹判读须带通道面（12-16 同版本 OTA 重刷批活体追加）**：① 复查前先核 build 指纹是否真动——同版本 OTA 重刷（build 不变、boot reason 带 ota 标记、数据面时间戳更新）同样会重置活键，「没升版本=没动我的键」是假安全；② 回弹件逐颗**登记回弹键所在命名空间**（secure/system/global），作为下一轮假设输入——12-16 实证：同批 22 键中 secure 面 2 颗回弹、global/system 面 0 颗，**「secure 面回弹概率更高」暂作工作假设（样本 2/2 vs 0，未成法，按假设显式化纪律留待更多复查轮次印证，勿当判例引用）**；③ 回弹判定必须写明对照基线是哪一版终态（12-12 落写 / 12-16 修复后 / …），无基线的 diff 不成立（02 动作-效果分离规则 7 同源）。

## 验收
- 5 源面逐一探活有清单记录（漏探面=本次「全扫」结论不成立）
- 三档判定全过，B 档留有人审记录
- 落写件双复读（20s+37~60s）全 = 期望值
- 长时回摆监控任务已挂（延迟复读）
- **键名+值+命名空间基线快照存本地（会话级 workspace，结论进 06/05），厂商私有键名不推公开仓**

## 边界
- 本 SOP 只管**shell 可达配置面**；root 面（persist 写入/系统分区）另计——锁 bootloader + user 构建 + SELinux Enforcing 时 shell 即天花板。
- 包级组件（预装 App 该不该禁）走 [[04-任务工作流/Android预装组件广告垃圾判定SOP]]；存储面垃圾走 [[04-任务工作流/Android共享存储垃圾扫描与清理SOP]]；毒树走 [[04-任务工作流/Android存储孤儿数据故障SOP]]。
- **敏感面红线（12-12 定版，判据=厂商反应通道，非「含不含指纹」一刀切）**：入仓前问一句「厂商看到这份内容后的反应通道是什么」——**反应=封堵该操作通道（关私有追踪键的 shell 写面）→ 抽象**：本 SOP 的通用结构（5 源面/三档/极性/回摆监控/枚举清单）可公开，但**厂商私有追踪键的具体键名/键值清单只留本地**（会话产物 workspace，不入仓、不入 99-附件）——暴露=把「可打的配置面地图」发给厂商，其响应是写面打补丁而非修复，故须抽象。**反应=修 bug（厂商故障反馈）→ 保留实名**：毒文件/预装误判类案例里机型/路径/真实 APK 名/复现命令是促使厂商修复的正常反馈渠道（厂商不会因用户报 bug 而封堵 shell），**不适用本红线**（对照 06《QQ毒文件事件》《批量预装清理按包名面盲禁误伤功能组件》实名面=既定入仓行为）。
