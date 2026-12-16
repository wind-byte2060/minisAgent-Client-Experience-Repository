#!/usr/bin/env python3
"""规则命中率反馈（violation_stats，12-13 反馈层，三仓同步）。

问题（12-13 审查判据）：lesson → 规则的链路是**单向**的。规则立了之后没人知道它起没起作用——
一条规则立完，同类错误又犯三次，这个事实在库里**不可见**，因为没人记录「这次犯错违反了哪几条已有规则」。

做法：06 lesson 的 frontmatter 增加 `violated_rules`（数组，写 rule_ledger 的 id）——
**不是"这条规则属于什么主题"，而是"这次我违反了几条已经写在库里的规则"**。
聚合后得到两件事：
  ① 「立了等于没立」榜：被违反次数最多的规则 = 下一轮要重写、或补机检、或改成触发词的对象。
  ② 覆盖度：多少 lesson 还没标 —— 未标不等于没违反，只等于没记录。

判据诚实性：`violated_rules` 由人判（Agent 自查），存在**自证偏差**——只会标自己意识到的。
故本工具只做聚合与告警，不拿它当"规则有效性"的充分证据；它是**下限估计**。

用法：
  python3 violation_stats.py [--root <仓根>] [--top 20] [--json]
退出码：0 = 无坏引用；1 = 存在 BAD-REF（id 不在台账里）/ ORPHAN（规则已失联）；
        2 = 台账缺失或不可解析（FAIL-CLOSED，12-16 外部审计批 P1-D：旧版缺台账时 ids=空 →
        `if ids and ...` 整段跳过 = 静默假绿，坏引用全部漏检仍 exit 0）。
"""
import json, os, re, sys

argv = sys.argv[1:]
ROOT = os.getcwd()
TOPN = 20
AS_JSON = "--json" in argv
if "--root" in argv:
    ROOT = os.path.abspath(argv[argv.index("--root") + 1])
if "--top" in argv:
    TOPN = int(argv[argv.index("--top") + 1])

LEDGER = os.path.join(ROOT, "rule_ledger.json")
def load_ledger_ids():
    """台账缺失/损坏 → FAIL-CLOSED exit 2（不降级为空 ids 假绿，12-16 P1-D）。"""
    if not os.path.exists(LEDGER):
        sys.stderr.write(f"[violation_stats] FAIL-CLOSED: 缺台账 {LEDGER}（先跑 rule_ledger.py <仓根>）\n")
        sys.exit(2)
    try:
        data = json.load(open(LEDGER, encoding="utf-8"))
        entries = data.get("entries", [])
        if not isinstance(entries, list):
            raise ValueError("entries 不是列表")
        ids = set()
        for e in entries:
            rid = e.get("id")
            if not isinstance(rid, str):
                raise ValueError("台账条目缺字符串 id")
            ids.add(rid)
        return ids
    except (json.JSONDecodeError, ValueError, AttributeError) as e:
        sys.stderr.write(f"[violation_stats] FAIL-CLOSED: 台账不可解析 {LEDGER}: {e}\n")
        sys.exit(2)

ids = load_ledger_ids()

CASE = os.path.join(ROOT, "06-案例沉淀")
if not os.path.isdir(CASE):
    sys.stderr.write(f"[violation_stats] FAIL-CLOSED: 缺 06-案例沉淀: {ROOT}\n")
    sys.exit(2)

lessons, with_field, counts, bad = [], 0, {}, []
for d, _ds, fs in os.walk(CASE):
    for f in sorted(fs):
        if not f.endswith(".md") or f.endswith("索引.md"):
            continue
        p = os.path.join(d, f)
        t = open(p, encoding="utf-8").read()
        if not t.startswith("---"):
            continue
        e = t.find("\n---", 3)
        head = t[3:e] if e > 0 else ""
        kind = re.search(r"^kind:\s*(\S+)", head, re.M)
        if not kind or kind.group(1) != "lesson":
            continue
        lessons.append(f)
        m = re.search(r"^violated_rules:\s*(.*)$", head, re.M)
        if not m:
            continue
        # 12-16 外部审计批 P2-D：两种 YAML 形态都认——行内数组 `[a, b]` 与块式列表
        # （下一行起 `- a` / `- b`，读到空行或下一个顶层 key 为止）
        val = m.group(1).strip()
        rid_list = []
        if val.startswith("["):
            # 行内数组 [a, b]（跨行时取到本行内的部分，块式数组走下面分支）
            inner = val.strip("[]")
            if "[]" not in inner:
                rid_list = [x.strip().strip('"\'') for x in inner.split(",") if x.strip()]
        elif val:
            rid_list = [x.strip().strip('"\'') for x in val.split(",") if x.strip()]
        else:
            for ln in head[m.end():].splitlines():
                mm = re.match(r"^\s+-\s*(.+)$", ln)
                if mm:
                    rid_list.append(mm.group(1).strip().strip('"\''))
                elif ln.strip():
                    break
        if not rid_list:
            continue
        with_field += 1
        for rid in rid_list:
            counts[rid] = counts.get(rid, 0) + 1
            if rid not in ids:
                bad.append((f, rid))

rank = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))  # 12-16：同分按 id 字典序（显式稳定面）
if AS_JSON:
    print(json.dumps({"lessons": len(lessons), "with_field": with_field,
                      "rank": rank, "bad": bad}, ensure_ascii=False, indent=1))
    sys.exit(1 if bad else 0)

print(f"[violation_stats] lesson={len(lessons)} 已标 violated_rules={with_field} "
      f"({with_field * 100 // max(1, len(lessons))}%)")
if rank:
    print(f"\n『立了等于没立』榜（被违反次数降序，前 {min(TOPN, len(rank))}）：")
    for rid, n in rank[:TOPN]:
        print(f"  {n:2d}×  {rid}")
else:
    print("\n还没有任何 lesson 标注 violated_rules —— 反馈层未启用（不是「没有违反」）")
if bad:
    print(f"\nBAD-REF {len(bad)} 处（id 不在台账，规则可能已改名或删除）：")
    for f, rid in bad[:10]:
        print(f"  {rid}  ← {f}")
    sys.exit(1)
if with_field and with_field * 2 < len(lessons):
    print("\n提示：标注率不足 50%，榜单只反映下限（未标≠没违反）")
sys.exit(0)
