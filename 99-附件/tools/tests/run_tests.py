#!/usr/bin/env python3
"""机检面回归测试集（12-13 P0，三仓同步）。

定位：库里 8 个机检工具「能查库，不能查自己」。12-13 曾同日发现三件工具各带判据缺陷
（子串假通过 / 定义自指 / 子号漏抽），修好后**修复证据没有固化成可重跑的负例**——
下次任何一次改动都可能静默退回缺陷态而无人发现。本文件把这些缺陷做成固定用例。

判据取向：每个用例同时含**对型正例**（该抓的抓住）与**同族负例**（不该抓的不抓）。
只验正例 = 12-13 那次的翻车方式本身（负例选得太友好）。

用法：
  python3 99-附件/tools/tests/run_tests.py            # 全跑，全过 exit 0，任一失败 exit 1
  python3 99-附件/tools/tests/run_tests.py -v         # 打印每个用例的输出尾部
设计：不依赖库本体、不写库本体——每个用例在 tempdir 造最小夹具，跑真工具断言输出。
"""
import json, os, subprocess, sys, tempfile, shutil, textwrap

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERBOSE = "-v" in sys.argv
FAILED = []

def sh(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def write(root, rel, body):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(textwrap.dedent(body).lstrip("\n"))
    return p

def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}")
        if detail:
            print(textwrap.indent(detail.strip()[-1200:], "        "))
        FAILED.append(name)

def base_vault(root):
    """最小可识别 vault：条文层目录齐备，各层索引存在（否则 coverage 走 fallback 分支）。"""
    write(root, "00-首页/首页.md", """
        ---
        type: index
        updated: 2026-12-13
        tags: [index]
        sources: 测试夹具
        ---
        # 首页
        - [[用户画像]]
        - [[通用方法论索引]]
        - [[领域规则索引]]
    """)
    write(root, "01-用户画像/用户画像.md", """
        ---
        type: profile
        updated: 2026-12-13
        tags: [profile]
        sources: 测试夹具
        ---
        # 用户画像
        夹具。
    """)
    write(root, "02-通用方法论/通用方法论索引.md", """
        ---
        type: index
        updated: 2026-12-13
        tags: [index]
        sources: 派生视图
        ---
        # 通用方法论索引
    """)
    for d, idx in (("03-领域规则", "领域规则索引"), ("04-任务工作流", "任务工作流索引")):
        write(root, f"{d}/{idx}.md", f"""
            ---
            type: index
            updated: 2026-12-13
            tags: [index]
            sources: 派生视图
            ---
            # {idx}
        """)

def fm(body):
    return "---\ntype: methodology\nupdated: 2026-12-13\nstatus: active\ntags: [x]\nsources: 夹具\n---\n" + body

# ---------------------------------------------------------------- 用例

def t_index_coverage_substring():
    """12-13 缺陷①：子串包含匹配 → 前缀同名的未登记文件被静默放行。"""
    print("[case] near_dup_scan --index-coverage 边界匹配（子串假通过回归）")
    root = tempfile.mkdtemp(prefix="kv_cov_")
    try:
        base_vault(root)
        write(root, "02-通用方法论/Git历史改写与共享仓库纪律.md", fm("# Git历史改写与共享仓库纪律\n内容。\n"))
        write(root, "02-通用方法论/通用方法论索引.md", """
            ---
            type: index
            updated: 2026-12-13
            tags: [index]
            sources: 派生视图
            ---
            # 通用方法论索引
            | 规则 | 一句话 |
            |---|---|
            | [[Git历史改写与共享仓库纪律]] | 已登记 |
        """)
        # 正例：孤儿文件 `Git历史改写.md` 是已登记文件名的前缀 → 必须被判 MISSING-INDEX
        write(root, "02-通用方法论/Git历史改写.md", fm("# Git历史改写\n孤儿。\n"))
        rc, out = sh([sys.executable, os.path.join(TOOLS, "near_dup_scan.py"), root, "--index-coverage"])
        check("前缀同名孤儿被判漏登记（exit 1）", rc == 1, out)
        check("定位到 Git历史改写", "MISSING-INDEX" in out and "Git历史改写" in out, out)

        # 负例（同族）：把孤儿登记进索引后必须转绿，防「一律报红」的假修复
        os.remove(os.path.join(root, "02-通用方法论/Git历史改写.md"))
        rc2, out2 = sh([sys.executable, os.path.join(TOOLS, "near_dup_scan.py"), root, "--index-coverage"])
        check("登记齐备后转绿（exit 0）", rc2 == 0, out2)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_rule_ledger_subitem():
    """12-13 缺陷②：正则只认 ^\\d+\\. → 2a./3a. 子条漏抽。"""
    print("[case] rule_ledger 子号抽取（2a/2b 漏抽回归）")
    root = tempfile.mkdtemp(prefix="kv_led_")
    try:
        base_vault(root)
        write(root, "02-通用方法论/子号夹具.md", fm("# 子号夹具\n\n## 规则\n\n1. **第一条**：内容。\n2. **第二条**：内容。\n2a. **子条 a**：内容。\n2b. **子条 b**：内容。\n\n## 边界\n\n无。\n"))
        rc, out = sh([sys.executable, os.path.join(TOOLS, "rule_ledger.py"), root])
        # 1 + 2 + 2a + 2b = 4 条（02 层）
        ok = "02=4" in out
        check("子号 2a/2b 入台账（02=4）", ok, out)
        check("无重号误报", "DUP-NO" not in out, out)
        # 12-15：缩进加粗子条 `   **6a 标题**：正文`（Git纪律 6a 的真实形态）也须独立入台账
        write(root, "02-通用方法论/缩进子条夹具.md", fm(
            "# 缩进子条夹具\n\n## 规则\n\n6. **主条**：内容。\n   **6a 子条**：缩进加粗子条内容。\n7. **下一条**：内容。\n"))
        rc2, out2 = sh([sys.executable, os.path.join(TOOLS, "rule_ledger.py"), root])
        led = json.load(open(os.path.join(root, "rule_ledger.json"), encoding="utf-8"))
        check("缩进加粗子条 6a 入台账",
              any(e["id"].endswith("#6a") for e in led["entries"]) and "02=7" in out2, out2)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_rule_ledger_positional():
    """12-13 复判：同行双链各带号码 → 位置绑定，既不误报 AMBIG，也不漏真实越界。"""
    print("[case] rule_ledger 同行多链位置绑定（AMBIG 假阳回归 + 真越界仍抓）")
    root = tempfile.mkdtemp(prefix="kv_pos_")
    try:
        base_vault(root)
        write(root, "02-通用方法论/甲方法.md",
              fm("# 甲方法\n\n## 规则\n\n1. **一**：内容。\n2. **二**：内容。\n"))
        write(root, "02-通用方法论/乙方法.md",
              fm("# 乙方法\n\n## 规则\n\n1. **一**：内容。\n2. **二**：内容。\n3. **三**：内容。\n"))
        # 正例：两链各带自己的号，均不越界 → 不得判 AMBIG
        write(root, "06-案例沉淀/双链案例.md",
              fm("# 双链案例\n\ntype: case") + "\n回血 [[甲方法]] 规则 2（其一）；与 [[乙方法]] 规则 3（其二）同族。\n")
        rc, out = sh([sys.executable, os.path.join(TOOLS, "rule_ledger.py"), root])
        check("同行双链不误报 AMBIG", "AMBIG" not in out, out)
        # 负例：把甲方法问到不存在的 9 号 → 必须抓 REF-OOB
        write(root, "06-案例沉淀/双链案例.md",
              fm("# 双链案例\n\ntype: case") + "\n回血 [[乙方法]] 规则 3（其一）；与 [[甲方法]] 规则 9（其二）同族。\n")
        rc, out = sh([sys.executable, os.path.join(TOOLS, "rule_ledger.py"), root])
        check("同位置绑定后仍抓真越界", "REF-OOB" in out and "甲方法" in out, out)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_gate_scan_selfref():
    """12-13 缺陷③：条文自己整表枚举标记词 → 自我命中，精度 0。"""
    print("[case] gate_scan 定义自指 vs 真草稿（双面同测）")
    root = tempfile.mkdtemp(prefix="kv_gate_")
    try:
        base_vault(root)
        # 负例：定义式枚举（点名禁止语境）+ 引号 verbatim + 括号枚举，均不得计入
        write(root, "00-首页/维护纪律.md", """
            ---
            type: convention
            updated: 2026-12-13
            tags: [convention]
            sources: 夹具
            ---
            # 维护纪律

            1. 草稿禁推：条文层不接受 TODO、TBD、待补、待定稿 等记号。
            2. 判据记号列表（TODO、TBD、待补）仅作说明，不是草稿形态。
            3. 引号内 verbatim「TBD」同样不计。
        """)
        rc, out = sh([sys.executable, os.path.join(TOOLS, "gate_scan.py"), root])
        check("定义自指 0 命中", "条文层总命中: 0" in out, out)

        # 正例：真实草稿形态必须抓住（防「一律归零」的假修复）
        write(root, "02-通用方法论/草稿夹具.md", fm("# 草稿夹具\n\n- 结论：（待补）\n- 数据 TBD\n"))
        rc2, out2 = sh([sys.executable, os.path.join(TOOLS, "gate_scan.py"), root])
        m = [l for l in out2.splitlines() if "条文层总命中" in l]
        hit = int(m[0].split(":")[-1].strip()) if m else -1
        check("真草稿被抓（命中 ≥2）", hit >= 2, out2)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_index_health_duplink():
    """索引双写双链 [[X X]] = 幽灵节点源，必须被检。"""
    print("[case] near_dup_scan --index-health 双写双链")
    root = tempfile.mkdtemp(prefix="kv_ih_")
    try:
        base_vault(root)
        write(root, "02-通用方法论/甲文件.md", fm("# 甲文件\n内容。\n"))
        write(root, "02-通用方法论/通用方法论索引.md", """
            ---
            type: index
            updated: 2026-12-13
            tags: [index]
            sources: 派生视图
            ---
            # 通用方法论索引
            - [[甲文件 甲文件]]
        """)
        rc, out = sh([sys.executable, os.path.join(TOOLS, "near_dup_scan.py"), root, "--index-health"])
        check("双写双链被抓", "BROKEN-DUPLINK" in out, out)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_schema_check():
    """元数据模式校验：type 词表 / kind 词表 / 必填字段。"""
    print("[case] schema_check 元数据模式")
    tc = os.path.join(TOOLS, "schema_check.py")
    if not os.path.exists(tc):
        check("schema_check.py 存在", False, "工具缺失")
        return
    root = tempfile.mkdtemp(prefix="kv_sch_")
    try:
        base_vault(root)
        # 正例：合法件
        write(root, "02-通用方法论/合法件.md", fm("# 合法件\n内容。\n"))
        rc, out = sh([sys.executable, tc, root])
        check("合法件 exit 0", rc == 0, out)

        # 负例：未知 type + 缺 updated → 必须 exit 1
        write(root, "02-通用方法论/坏件.md", """
            ---
            type: method
            tags: [x]
            sources: 夹具
            ---
            # 坏件
            内容。
        """)
        rc2, out2 = sh([sys.executable, tc, root])
        check("未知 type 被拒（exit 1）", rc2 == 1, out2)
        check("报出 type 问题", "TYPE" in out2.upper(), out2)
        check("报出缺字段", "MISSING" in out2.upper(), out2)

        # 05 滞留检测：进行中却长期未更新 = 断点交接缺失（WARN，不阻断）
        os.remove(os.path.join(root, "02-通用方法论/坏件.md"))
        old = (__import__("datetime").date.today() - __import__("datetime").timedelta(days=60)).isoformat()
        write(root, f"05-项目档案/滞留项目.md", f"---\ntype: project\nphase: 执行\nupdated: {old}\ntags: [project]\nsources: 夹具\n---\n# 滞留项目\n正文。\n")
        rc3, out3 = sh([sys.executable, tc, root])
        check("滞留项目报 STALE-INFLIGHT", "STALE-INFLIGHT" in out3, out3)
        check("滞留仅告警不阻断（exit 0）", rc3 == 0, out3)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_kb_index():
    """检索面：build + search 往返（probe 自检不复红）。"""
    print("[case] kb_index build/search 往返")
    root = tempfile.mkdtemp(prefix="kv_kb_")
    try:
        base_vault(root)
        write(root, "02-通用方法论/证据控制链.md", fm("# 证据控制链\n\n证据控制链要求每条结论都有可核对锚点。\n"))
        rc, out = sh([sys.executable, os.path.join(TOOLS, "kb_index.py"), "build", root])
        check("build 通过自检（exit 0）", rc == 0, out)
        rc2, out2 = sh([sys.executable, os.path.join(TOOLS, "kb_index.py"), "search", "可核对锚点", "--root", root])
        check("search 命中（exit 0）", rc2 == 0 and "证据控制链" in out2, out2)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_rule_router():
    """触发层：任务描述能否落到正确规则（顺序也要对：首条命中须是专指那条）。"""
    print("[case] rule_router 任务描述 → 规则路由")
    tc = os.path.join(TOOLS, "rule_router.py")
    root = tempfile.mkdtemp(prefix="kv_rr_")
    try:
        base_vault(root)
        os.makedirs(os.path.join(root, "06-案例沉淀/Agent教训"), exist_ok=True)
        write(root, "04-任务工作流/Android存储孤儿数据故障SOP.md",
              "---\ntype: workflow\nupdated: 2026-12-13\ntags: [workflow]\nsources: 夹具\n---\n"
              "## 触发\n手机存储出现删不掉的文件、系统日志报 EACCES 权限拒绝时启用本 SOP。\n")
        write(root, "02-通用方法论/无关纪律.md",
              "---\ntype: methodology\nupdated: 2026-12-13\ntags: [x]\nsources: 夹具\n---\n"
              "## 规则\n\n1. **提交信息要写清动机**：正文说明为什么要改。\n\n## 边界\n无。\n")
        # 阈值门负例用的弱候选：一句话「换说法」里有 1 个词面撞到它（分数 < 阈值），不该被当命中
        write(root, "02-通用方法论/换说法夹具.md",
              "---\ntype: methodology\nupdated: 2026-12-13\ntags: [x]\nsources: 夹具\n---\n"
              "## 规则\n\n1. **重复表达**：同一意思换个措辞再写。\n\n## 边界\n无。\n")
        write(root, "rule_ledger.json",
              '{"entries": ['
              '{"id":"04-Android存储孤儿数据故障SOP#§触发","layer":"04",'
              '"file":"04-任务工作流/Android存储孤儿数据故障SOP.md","no":"§触发","title":"触发",'
              '"text":"触发。手机存储出现删不掉的文件、系统日志报 EACCES 权限拒绝时启用本 SOP。","bytes":48},'
              '{"id":"02-无关纪律#1","layer":"02","file":"02-通用方法论/无关纪律.md","no":"1",'
              '"title":"提交信息要写清动机","text":"提交信息要写清动机：正文说明为什么要改。","bytes":24},'
              '{"id":"02-换说法夹具#1","layer":"02","file":"02-通用方法论/换说法夹具.md","no":"1",'
              '"title":"重复表达","text":"重复表达。同一意思换个措辞再写。","bytes":18}'
              ']}')
        rc, out = sh([sys.executable, tc, "match", "手机存储里的文件删不掉 报 EACCES", "--root", root])
        check("exit 0 且有命中", rc == 0, out)
        first = [l for l in out.splitlines() if l.strip().startswith("[") and "rule_router" not in l]
        check("首条命中 Android SOP", bool(first) and "Android" in first[0], out)
        # 阈值门负例的查询：只撞「换说法夹具」的正文，top-1 分数 < 1.0
        rc_w, out_w = sh([sys.executable, tc, "match", "措辞", "--root", root])
        check("阈值门：弱候选被拦 exit 3 且不列候选", rc_w == 3 and "换说法夹具" not in out_w, out_w)
        rc_w2, out_w2 = sh([sys.executable, tc, "match", "措辞", "--root", root, "--threshold", "0"])
        check("阈值门：--threshold 0 可强看弱候选", rc_w2 == 0 and "换说法夹具" in out_w2, out_w2)
        rc2, out2 = sh([sys.executable, tc, "match", "完全不相关的查询词 zzzqqq", "--root", root])
        check("零命中 exit 3", rc2 == 3, out2)
        rc3, out3 = sh([sys.executable, tc, "match", "手机", "--root", "/tmp"])
        check("缺台账 fail-closed exit 2", rc3 == 2, out3)
        # 12-14 v2 阈值门：无关句（有候选但不过阈值）/ 真命中 / 空查询（弱候选强看见上）
        rc4, out4 = sh([sys.executable, tc, "match", "帮我翻译论文目录", "--root", root])
        check("阈值门：无候选无关句 exit 3", rc4 == 3, out4)
        rc5, out5 = sh([sys.executable, tc, "match", "EACCES 权限拒绝 手机存储删不掉", "--root", root])
        check("阈值门：真命中仍 exit 0", rc5 == 0 and "Android" in out5, out5)
        rc7, out7 = sh([sys.executable, tc, "match", "", "--root", root])
        check("空查询 exit 3", rc7 == 3, out7)
        # 12-19 miss-log：零命中（缺省阈值门）追加仓根 miss_log.jsonl；--threshold 0 强看与 exit 0 不记
        ml = os.path.join(root, "miss_log.jsonl")
        rows = [json.loads(l) for l in open(ml, encoding="utf-8").read().splitlines() if l.strip()] if os.path.exists(ml) else []
        check("miss-log：零命中已记录（含 zzzqqq / 措辞 弱候选）",
              any(r.get("q") == "完全不相关的查询词 zzzqqq" for r in rows)
              and sum(1 for r in rows if r.get("q") == "措辞") == 1,
              repr(rows))
        check("miss-log：全部行为合法 JSON 行（ts/q 字段齐）",
              all(set(r) >= {"ts", "q"} for r in rows), repr(rows[:3]))
        zzz = [r for r in rows if r.get("q") == "完全不相关的查询词 zzzqqq"]
        check("miss-log：无候选分支也记（top1=null 区分零候选 vs 弱候选）",
              len(zzz) == 1 and zzz[0].get("top1") is None, repr(zzz))
        # 12-15 v3：extraction 类不进路由面（「上次的产物」不是可复用判例）+ 结果带 规则/案例 标注
        write(root, "06-案例沉淀/Agent教训/外部抽取-样本.md",
              "---\ntype: case\nkind: extraction\ndate: 2026-12-13\nupdated: 2026-12-13\nstatus: active\n"
              "tags: [case]\nsources: 夹具\n---\n# 外部抽取-样本\n## 摘要\n手机存储删不掉的文件 抽取件。\n")
        rc8, out8 = sh([sys.executable, tc, "match", "手机存储里的文件删不掉", "--root", root])
        check("v3：extraction 不进路由面（不列 外部抽取-样本）", "外部抽取-样本" not in out8, out8)
        first8 = [l for l in out8.splitlines() if l.strip().startswith("[1]")]
        check("v3：命中行带 [规则]/[案例] 标注", bool(first8) and "[规则]" in first8[0], out8)
        # 回血指针：真实 06 lesson 在命中时给出「→ 回血规则先读」
        write(root, "06-案例沉淀/Agent教训/存储孤儿教训.md",
              "---\ntype: case\nkind: lesson\ndate: 2026-12-13\nupdated: 2026-12-13\nstatus: active\n"
              "tags: [case]\nsources: 夹具\n---\n# 存储孤儿教训\n## 摘要\n手机存储删不掉的文件 的正解见 [[换说法夹具]]。\n")
        rc9, out9 = sh([sys.executable, tc, "match", "手机存储里的文件删不掉", "--root", root, "--top", "9"])
        check("v3：案例命中给出回血规则指针", "回血规则先读" in out9, out9)
        # 12-15 v4：同文件至多 2 条进前段；top-1 规则带「读整份文件」指针；弱信度标记
        rc10, out10 = sh([sys.executable, tc, "match", "手机存储里的文件删不掉", "--root", root, "--top", "2"])
        check("v4：top-1 规则带 读整份文件 指针", "读整份文件" in out10, out10)
        # 弱信度标记：top-1 仅正文撞词（文件名/标题都没中）时加「弱信度」注（独立小夹具）
        wroot = tempfile.mkdtemp(prefix="kv_rr_weak_")
        try:
            os.makedirs(os.path.join(wroot, "02-通用方法论"), exist_ok=True)
            write(wroot, "02-通用方法论/多节夹具.md",
                  "---\ntype: methodology\nupdated: 2026-12-13\ntags: [x]\nsources: 夹具\n---\n"
                  "## 规则\n\n1. **甲节**：存储卡权限目录删不掉的处置一。\n")
            write(wroot, "rule_ledger.json", json.dumps({"entries": [
                {"id": "02-多节夹具#1", "layer": "02", "file": "02-通用方法论/多节夹具.md", "no": "1",
                 "title": "甲节", "text": "甲节。存储卡权限目录删不掉的处置一。", "bytes": 16}]}, ensure_ascii=False))
            rc10b, out10b = sh([sys.executable, tc, "match", "存储卡 权限 目录 删不掉 处置", "--root", wroot, "--top", "1"])
            check("v4：弱信度（仅正文撞词）top-1 标 弱信度", "弱信度" in out10b, out10b)
        finally:
            shutil.rmtree(wroot, ignore_errors=True)
        # 同文件 cap：造一个 4 个 section 全被查询词命中的文件 → 前 2 名是它，第 3 名不是它
        write(root, "02-通用方法论/多节夹具.md",
              "---\ntype: methodology\nupdated: 2026-12-13\ntags: [x]\nsources: 夹具\n---\n"
              "## 规则\n\n1. **甲节**：存储卡权限目录删不掉的处置一。\n2. **乙节**：存储卡权限目录删不掉的处置二。\n"
              "3. **丙节**：存储卡权限目录删不掉的处置三。\n4. **丁节**：存储卡权限目录删不掉的处置四。\n\n## 边界\n无。\n")
        write(root, "rule_ledger.json", json.dumps({"entries": [
            {"id": "02-多节夹具#1", "layer": "02", "file": "02-通用方法论/多节夹具.md", "no": "1",
             "title": "甲节", "text": "甲节。存储卡权限目录删不掉的处置一。", "bytes": 16},
            {"id": "02-多节夹具#2", "layer": "02", "file": "02-通用方法论/多节夹具.md", "no": "2",
             "title": "乙节", "text": "乙节。存储卡权限目录删不掉的处置二。", "bytes": 16},
            {"id": "02-多节夹具#3", "layer": "02", "file": "02-通用方法论/多节夹具.md", "no": "3",
             "title": "丙节", "text": "丙节。存储卡权限目录删不掉的处置三。", "bytes": 16},
            {"id": "02-多节夹具#4", "layer": "02", "file": "02-通用方法论/多节夹具.md", "no": "4",
             "title": "丁节", "text": "丁节。存储卡权限目录删不掉的处置四。", "bytes": 16},
        ]}, ensure_ascii=False))

        # 12-15 偏见审查批：--jurisdiction（法域过滤）——大陆法域条目在境外法域任务里打标+降档（不静默删）
        jroot = tempfile.mkdtemp(prefix="kv_rr_jur_")
        try:
            os.makedirs(os.path.join(jroot, "02-通用方法论"), exist_ok=True)
            write(jroot, "02-通用方法论/大陆缉私纪律.md",
                  "---\ntype: methodology\nscope: 中国大陆缉私法域\nupdated: 2026-12-13\ntags: [x]\nsources: 夹具\n---\n"
                  "## 规则\n\n1. **缉私程序**：缉私案件按大陆法域办理。\n")
            write(jroot, "rule_ledger.json", json.dumps({"entries": [
                {"id": "02-大陆缉私纪律#1", "layer": "02", "file": "02-通用方法论/大陆缉私纪律.md", "no": "1",
                 "title": "缉私程序", "text": "缉私程序。缉私案件按大陆法域办理。", "bytes": 20}]}, ensure_ascii=False))
            rc_j1, out_j1 = sh([sys.executable, tc, "match", "缉私案件程序", "--root", jroot, "--jurisdiction", "jp"])
            check("法域过滤：境外法域命中打〔法域不符〕标记", "法域不符" in out_j1, out_j1)
            rc_j2, out_j2 = sh([sys.executable, tc, "match", "缉私案件程序", "--root", jroot])
            check("法域过滤：不给法域时不打标（无回归）", "法域不符" not in out_j2 and rc_j2 == 0, out_j2)
            rc_j3, out_j3 = sh([sys.executable, tc, "match", "缉私案件程序", "--root", jroot, "--jurisdiction", "cn"])
            check("法域过滤：大陆法域任务不误标", "法域不符" not in out_j3, out_j3)
        finally:
            shutil.rmtree(jroot, ignore_errors=True)
        rc11, out11 = sh([sys.executable, tc, "match", "存储卡 权限 目录 删不掉 处置", "--root", root, "--top", "4"])
        rows = [l.strip() for l in out11.splitlines() if l.strip().startswith("[") and "] [" in l]
        # 前 2 名是夹具文件；第 3 名起不再是它（其余同文件条目顺位后移，不在前段连出）
        check("v4：同文件 cap（前 2 条是它，第 3 条起不再连出）",
              len(rows) >= 4 and "多节夹具#" in rows[0] and "多节夹具#" in rows[1]
              and "多节夹具#" not in rows[2], out11)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_check_all_delta():
    """12-14 WARN delta 面：只报新增/消失，不重吐 200+ 行；首跑报基线首建；off 可关。"""
    print("[case] check_all WARN delta 面")
    ca = os.path.join(TOOLS, "check_all.sh")
    root = tempfile.mkdtemp(prefix="kv_ca_")
    try:
        base_vault(root)
        # check_all 从 <根>/99-附件/tools 找工具：只拷本用例要跑到的脚本（不拷 tests/——
        # 否则嵌套 check_all 会再跑一遍本用例 = 递归 fork 炸弹，12-14 实测挂死一次）
        td = os.path.join(root, "99-附件/tools")
        os.makedirs(td, exist_ok=True)
        for f in ("check_all.sh", "schema_check.py", "near_dup_scan.py", "libmeta_build.py",
                  "rule_ledger.py", "violation_stats.py", "gap_scan.py", "ghost_shell_sweep.py",
                  "gate_scan.py"):
            if os.path.exists(os.path.join(TOOLS, f)):
                shutil.copyfile(os.path.join(TOOLS, f), os.path.join(td, f))
        env = dict(os.environ)
        env.pop("CHECK_BASELINE", None)
        env["CHECK_IN_TESTS"] = "1"   # 防递归兜底
        # WARN 夹具：06 层 lesson 不标 violated_rules → WARN NO-VIOLATED-RULES（不阻断）
        write(root, "06-案例沉淀/Agent教训/夹具教训.md",
              "---\ntype: case\nkind: lesson\ndate: 2026-12-13\nupdated: 2026-12-13\nstatus: active\ntags: [case]\nsources: 夹具\n---\n# 夹具教训\n摘要。\n")
        p = subprocess.run(["sh", ca, root, "--fast"], capture_output=True, text=True, errors="replace", env=env)
        out1 = p.stdout + p.stderr
        check("首跑报「基线首建」", "基线首建" in out1 and "元数据模式" in out1, out1)
        check("基线文件落盘（schema.warn.tsv）", os.path.exists(os.path.join(root, ".check_baseline/schema.warn.tsv")), out1)
        p2 = subprocess.run(["sh", ca, root, "--fast"], capture_output=True, text=True, errors="replace", env=env)
        out2 = p2.stdout + p2.stderr
        check("二跑（无变化）报 新增 0 / 消失 0", "新增 0 / 消失 0" in out2, out2)
        # 加一件新的 WARN 件 → 必须报新增 ≥1 且定位到文件名
        write(root, "06-案例沉淀/Agent教训/第二条教训.md",
              "---\ntype: case\nkind: lesson\ndate: 2026-12-13\nupdated: 2026-12-13\nstatus: active\ntags: [case]\nsources: 夹具\n---\n# 第二条教训\n摘要。\n")
        # 注意：两条教训都触发同一条 WARN 文本族但行内带文件名 → 逐行去重后新增 1 行
        p3 = subprocess.run(["sh", ca, root, "--fast"], capture_output=True, text=True, errors="replace", env=env)
        out3 = p3.stdout + p3.stderr
        check("新增 WARN 被报出（新增 ≥1 + 文件名）", ("新增 0 /" not in out3) and "第二条教训" in out3, out3)
        # 删除该件 → 消失 ≥1
        os.remove(os.path.join(root, "06-案例沉淀/Agent教训/第二条教训.md"))
        p4 = subprocess.run(["sh", ca, root, "--fast"], capture_output=True, text=True, errors="replace", env=env)
        out4 = p4.stdout + p4.stderr
        check("减少 WARN 报 消失", "消失 0" not in out4, out4)
        # CHECK_BASELINE=off 关闭 delta 面
        env["CHECK_BASELINE"] = "off"
        p5 = subprocess.run(["sh", ca, root, "--fast"], capture_output=True, text=True, errors="replace", env=env)
        out5 = p5.stdout + p5.stderr
        check("CHECK_BASELINE=off 不报 delta 也不建基线", "较上次" not in out5 and "基线首建" not in out5, out5)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_violation_stats():
    """反馈层：violated_rules 聚合 + 坏引用拦截。"""
    print("[case] violation_stats 规则命中率")
    tc = os.path.join(TOOLS, "violation_stats.py")
    root = tempfile.mkdtemp(prefix="kv_vs_")
    try:
        base_vault(root)
        write(root, "rule_ledger.json", '{"entries":[{"id":"02-甲#1","layer":"02","file":"x","no":"1","title":"甲","text":"甲","bytes":1}]}')
        le = "---\ntype: case\nkind: lesson\nupdated: 2026-12-13\ntags: [case]\nsources: 夹具\n"
        write(root, "06-案例沉淀/Agent教训/丙.md", le + "violated_rules: [02-甲#1]\n---\n# 丙\n")
        write(root, "06-案例沉淀/Agent教训/丁.md", le + "violated_rules: [02-甲#1, 02-不存在#9]\n---\n# 丁\n")
        rc, out = sh([sys.executable, tc, "--root", root])
        check("坏引用被拦（exit 1）", rc == 1, out)
        check("报出 BAD-REF", "02-不存在#9" in out, out)
        # 去掉坏引用后应转绿，且榜上计数为 2
        p = os.path.join(root, "06-案例沉淀/Agent教训/丁.md")
        open(p, "w", encoding="utf-8").write(le + "violated_rules: [02-甲#1]\n---\n# 丁\n")
        rc2, out2 = sh([sys.executable, tc, "--root", root])
        check("修复后 exit 0", rc2 == 0, out2)
        check("聚合计数 2×", "2×" in out2, out2)
    finally:
        shutil.rmtree(root, ignore_errors=True)

def t_fail_closed():
    """fail-closed：错根必须 exit 2，绝不静默假绿（12-07 F9 判例）。"""
    print("[case] 错根 fail-closed")
    for tool in ("near_dup_scan.py", "gate_scan.py", "rule_ledger.py", "schema_check.py"):
        p = os.path.join(TOOLS, tool)
        if not os.path.exists(p):
            continue
        rc, out = sh([sys.executable, p, "/tmp"])
        check(f"{tool} 错根 exit≠0", rc != 0, f"rc={rc}\n{out}")

def t_gap_scan():
    """断层扫描：三类真断层必须抓，四类已知非断层必须不抓（双面同测）。"""
    # ---- 负例 1：有文件但索引未登记 ----
    root = tempfile.mkdtemp(prefix="kv_gap_"); base_vault(root)
    write(root, "02-通用方法论/已登记方法.md", fm("type: methodology\nupdated: 2026-12-13\ntags: [methodology]") + "\n## 1. 甲\n正文\n")
    write(root, "02-通用方法论/漏登记方法.md", fm("type: methodology\nupdated: 2026-12-13\ntags: [methodology]") + "\n## 1. 乙\n正文\n")
    r = sh([sys.executable, os.path.join(TOOLS, "gap_scan.py"), root])
    check("gap_scan 抓未登记文件", "有文件但未登记" in r[1] and r[0] == 1, r[1])

    # ---- 负例 2：章节缺号 ----
    root = tempfile.mkdtemp(prefix="kv_gap_"); base_vault(root)
    write(root, "02-通用方法论/缺号方法.md",
          fm("type: methodology\nupdated: 2026-12-13\ntags: [methodology]") + "\n## 1. 一\nA\n## 2. 二\nB\n## 4. 四\nC\n")
    write(root, "02-通用方法论/通用方法论索引.md", "# 索引\n\n- [[02-通用方法论/缺号方法|缺号方法]] — x\n")
    r = sh([sys.executable, os.path.join(TOOLS, "gap_scan.py"), root])
    check("gap_scan 抓章节缺号", "编号缺号" in r[1] and "[3]" in r[1], r[1])

    # ---- 负例 3：锚点越界 ----
    root = tempfile.mkdtemp(prefix="kv_gap_"); base_vault(root)
    write(root, "02-通用方法论/两条规则.md",
          fm("type: methodology\nupdated: 2026-12-13\ntags: [methodology]") + "\n## 1. 一\nA\n## 2. 二\nB\n")
    write(root, "02-通用方法论/通用方法论索引.md", "# 索引\n\n- [[02-通用方法论/两条规则|两条规则]] — x\n")
    write(root, "06-案例沉淀/越界案例.md",
          fm("type: case\nkind: lesson\nupdated: 2026-12-13\ntags: [case]") + "\n见 [[两条规则#规则 9]]\n")
    r = sh([sys.executable, os.path.join(TOOLS, "gap_scan.py"), root])
    check("gap_scan 抓锚点越界", "锚点越界" in r[1], r[1])

    # ---- 正例：全登记 + 占位符 + 列表登记 都不该抓 ----
    root = tempfile.mkdtemp(prefix="kv_gap_"); base_vault(root)
    write(root, "02-通用方法论/甲.md", fm("type: methodology\nupdated: 2026-12-13\ntags: [methodology]") + "\n## 1. 一\nA\n")
    write(root, "02-通用方法论/乙.md", fm("type: methodology\nupdated: 2026-12-13\ntags: [methodology]") + "\n## 1. 一\nA\n")
    write(root, "02-通用方法论/通用方法论索引.md",
          "# 索引\n\n- [[02-通用方法论/甲|甲]] — x\n- [[02-通用方法论/乙|乙]] — y\n- 新件从 `[[文件名]]` 起步\n")
    r = sh([sys.executable, os.path.join(TOOLS, "gap_scan.py"), root])
    check("gap_scan 不误报（列表登记/占位符）", r[0] == 0 and "未登记" not in r[1], r[1])

    # ---- 正例：维护纪律 §6/§8/§10 历史空号不判缺号 ----
    root = tempfile.mkdtemp(prefix="kv_gap_"); base_vault(root)
    write(root, "00-首页/维护纪律.md",
          fm("type: index\nupdated: 2026-12-13\ntags: [index]") + "\n## 1. 一\nA\n## 2. 二\nB\n## 3. 三\nC\n## 5. 五\nE\n## 7. 七\nG\n## 9. 九\nI\n")
    r = sh([sys.executable, os.path.join(TOOLS, "gap_scan.py"), root])
    check("gap_scan 白名单 §6/§8/§10", "缺 [6" not in r[1] and "缺 [6, 8, 10]" not in r[1], r[1])

def t_counterexamples():
    """反例自动抽取：S1 正文锚点 + S2 教训路由注块；双面同测（该注的注 / 零候选不注 / 幂等 / frontmatter 排除）。"""
    print("[case] counterexamples 反例自动抽取（S1+S2）")
    root = tempfile.mkdtemp(prefix="kv_ce_")
    try:
        base_vault(root)
        # 02 件 A：正文含强反例词 + frontmatter 也含（验 frontmatter 排除）
        write(root, "02-通用方法论/甲纪律.md", """
            ---
            type: methodology
            updated: 2026-12-15
            tags: [x]
            sources: 夹具（误判口径——frontmatter 行，应被 S1 排除）
            ---
            # 甲纪律
            ## 规则
            1. **判据先测基线**：先取全量分布再定阈值。
            正文判例：12-15 误判过某次抓取（应命中 S1）。
            """)
        # 02 件 B：零候选（正文无强词）
        write(root, "02-通用方法论/乙纪律.md", fm("type: methodology\nupdated: 2026-12-15\ntags: [x]\nsources: 夹具") + "\n## 规则\n\n1. **提交信息写清动机**：正文说明为什么改。\n")
        for n in ("甲纪律", "乙纪律"):
            p = os.path.join(root, "02-通用方法论", n + ".md")
            open(p, "a", encoding="utf-8").write("\n## 反例/边界（偏见审查位，2026-12-15 加）\n\n- 暂无已知反例；反对意见与适用边界待后续任务回填。\n")
        # 06 lesson：violated_rules 指向甲纪律 #1（S2 frontmatter 源）
        write(root, "06-案例沉淀/Agent教训/误判教训.md",
              "---\ntype: case\nkind: lesson\nupdated: 2026-12-15\ntags: [case]\n"
              "sources: 夹具\nviolated_rules: [02-甲纪律#1]\n---\n# 误判教训\n正文。\n")
        # 06 lesson S2b 源：正文回血双链引甲纪律（含证据词=机判定）+ 引乙纪律（无证据词=候选）
        write(root, "06-案例沉淀/Agent教训/回血双链教训.md",
              "---\ntype: case\nkind: lesson\nupdated: 2026-12-15\ntags: [case]\n"
              "sources: 夹具\n---\n# 回血双链教训\n- 回血 [[甲纪律]] 规则 1（本次纠错实证，带证据词）。\n"
              "- 相关 [[乙纪律]]（仅路由引用，行内无证据词）。\n")
        tc = os.path.join(TOOLS, "counterexamples.py")
        # 报告面：甲有 S1+S2+S2b（可引），乙 S2b 候选 1
        r = sh([sys.executable, tc, root])
        line_a = [l for l in r[1].splitlines() if l.startswith("  甲纪律")][0]
        line_b = [l for l in r[1].splitlines() if l.startswith("  乙纪律")][0]
        check("报告面：甲 S1+S2 双源", "S1:1 S2:1" in line_a, line_a)
        check("报告面：甲 S2b 机判定可引", "S2b:1（可引1）" in line_a, line_a)
        check("报告面：乙 S2b 候选留核源（可引0）", "S2b:1（可引0）" in line_b, line_b)
        # apply 注块
        r = sh([sys.executable, tc, root, "--apply"])
        a = open(os.path.join(root, "02-通用方法论", "甲纪律.md"), encoding="utf-8").read()
        b = open(os.path.join(root, "02-通用方法论", "乙纪律.md"), encoding="utf-8").read()
        check("apply：甲件注受管块（S1 行锚点 + S2 教训指针 + S2b 机判定行）",
              "<!-- counterexamples-auto:start" in a and "[S2 06 教训·机判定]" in a and "[S2b 06 教训正文·机判定]" in a, a[-800:])
        check("apply：S1 排除 frontmatter（sources 行不命中）", "sources: 夹具（误判口径）" not in a.split("auto:start")[1], a[-800:])
        check("apply：乙 S2b 无证据词行标候选（须核源）",
              "[S2b 06 教训正文·候选]" in b and "仅路由" in b, b[-600:])
        check("apply：乙有 S2b 候选即注块（候选也是机读证据，不再是零候选件）", "counterexamples-auto" in b, b[-300:])
        # 幂等：再跑一次 apply 块不翻倍
        r = sh([sys.executable, tc, root, "--apply"])
        a2 = open(os.path.join(root, "02-通用方法论", "甲纪律.md"), encoding="utf-8").read()
        check("幂等：二次 apply 块数仍 1", a2.count("counterexamples-auto:start") == 1, a2[-600:])
        # fail-closed：无 02 层目录 exit 2
        bad = tempfile.mkdtemp(prefix="kv_ce_bad_")
        open(os.path.join(bad, "README.md"), "w").close()
        rc, out = sh([sys.executable, tc, bad])
        check("fail-closed 无 02 层 exit 2", rc == 2 and "FAIL-CLOSED" in out, out)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_trash_face():
    """12-16 遗令批：check_all 第 18 项 trash 删除面——四族分类 / 截断补全 fail-closed / 通道不可用 SKIP。
    假实现经 TRASH_BIN 绝对路径注入（pRoot 下 PATH 注入不保真，见 12-16 挂载层 trash 判例）。"""
    print("[case] check_all trash 删除面（18 项）")
    ca = os.path.join(TOOLS, "check_all.sh")
    root = tempfile.mkdtemp(prefix="kv_tf_")
    binroot = tempfile.mkdtemp(prefix="kv_tfbin_")
    spec_path = os.path.join(binroot, "spec.json")
    fake = os.path.join(binroot, "faketrash")
    open(fake, "w", encoding="utf-8").write(textwrap.dedent("""
        #!/usr/bin/env python3
        import json, os, sys
        spec = json.load(open(os.environ.get("TRASH_FAKE_SPEC", "/dev/null")))
        args = sys.argv[1:]
        if "list" in args and "--batch" in args:
            key = args[args.index("--batch") + 1]
            if spec.get("_fail_batch", {}).get(key):
                sys.stderr.write("trash: unavailable - fake fail\\n"); sys.exit(69)
            b = spec.get("batch", {}).get(key)
            if b is None:
                sys.stderr.write("trash: batch not found\\n"); sys.exit(1)
            print(json.dumps({"ok": True, "tool": "trash", "data": b, "timestamp": "x"}, ensure_ascii=False))
        elif "list" in args:
            if spec.get("_fail_list"):
                sys.stderr.write("trash: unavailable - Minis could not start its native offload service.\\n"); sys.exit(69)
            bs = spec.get("batches", [])
            print(json.dumps({"ok": True, "tool": "trash", "data": {"count": len(bs), "batches": bs}, "timestamp": "x"}, ensure_ascii=False))
    """).lstrip("\n"))
    os.chmod(fake, 0o755)
    missing_bin = os.path.join(binroot, "no_such_trash_bin")  # 指向不存在=CLI 不可用面
    try:
        base_vault(root)
        # check_all 从 <根>/99-附件/tools 找工具（缺目录直接 exit 2）：拷入实跑要触达的脚本
        # （不拷 tests/——嵌套 check_all 会再跑本用例 = 递归 fork 炸弹，12-14 判例；CHECK_IN_TESTS=1 双保险）
        td = os.path.join(root, "99-附件", "tools")
        os.makedirs(td, exist_ok=True)
        for f in ("check_all.sh", "schema_check.py", "near_dup_scan.py", "libmeta_build.py",
                  "rule_ledger.py", "violation_stats.py", "gap_scan.py", "ghost_shell_sweep.py",
                  "gate_scan.py"):
            if os.path.exists(os.path.join(TOOLS, f)):
                shutil.copyfile(os.path.join(TOOLS, f), os.path.join(td, f))
        write(root, "02-通用方法论/甲.md", fm("02-通用方法论/甲.md"))
        write(root, "02-通用方法论/乙.md", fm("02-通用方法论/乙.md"))
        write(root, "05-项目档案/笔记.md", fm("05-项目档案/笔记.md"))
        def gitc(*a):
            subprocess.run(["git", "-C", root, "-c", "user.email=t@t", "-c", "user.name=t"] + list(a),
                           capture_output=True, text=True)
        subprocess.run(["git", "-C", root, "init"], capture_output=True, text=True)
        gitc("add", "-A"); gitc("commit", "-m", "init")
        junk = os.path.join(root, ".gen-journal.tmp")
        open(junk, "w").write("x"); gitc("add", "-f", ".gen-journal.tmp") if False else None
        os.remove(junk)  # 未跟踪 + 已消失 = C 族
        jrel = ".gen-journal.tmp"
        yis = os.path.join(root, "02-通用方法论/乙.md")
        jia = os.path.join(root, "02-通用方法论/甲.md")

        def mkbatch(bid, entries, items=None, more=0):
            ents = [{"entry": "%06d" % (i + 1), "path": p, "size_bytes": 1, "type": "file"}
                    for i, p in enumerate(entries)]
            return {"batch": bid, "folder": root, "items": items if items is not None else len(ents),
                    "entries": ents, "more_entries": more}

        def run(with_fake=True):
            # 假实现经 TRASH_BIN 绝对路径注入（pRoot 下 PATH 注入不保真）：with_fake=指向 faketrash，
            # with_fake=False=指向不存在的 no_such_trash_bin（=CLI 不可用面）。
            env = dict(os.environ)
            env.pop("TRASH_BIN", None)
            env["CHECK_IN_TESTS"] = "1"
            env["CHECK_BASELINE"] = "off"
            if with_fake:
                env["TRASH_BIN"] = fake
                env["TRASH_FAKE_SPEC"] = spec_path
            else:
                env["TRASH_BIN"] = missing_bin
            p = subprocess.run(["sh", ca, root, "--fast"], capture_output=True, text=True, errors="replace", env=env)
            line = [l for l in p.stdout.splitlines() if "trash删除面" in l]
            return p.returncode, (line[0] if line else "（无 trash删除面 行）")

        def set_spec(spec):
            json.dump(spec, open(spec_path, "w", encoding="utf-8"), ensure_ascii=False)

        # S1 PASS：原址仍在=A 族假阳性、未跟踪消失=C 族，B=0 全绿
        set_spec({"batches": [mkbatch("B1", [jia, root + "/" + jrel])], "batch": {}})
        rc, line = run()
        check("S1 PASS 面（A 假阳性 + C 生成物，B=0）", "trash删除面 PASS" in line and "B=0" in line, line)
        # S2 FAIL：git 跟踪件被真删（未暂存）= 悬置删除族 B
        os.remove(yis)
        set_spec({"batches": [mkbatch("B2", [yis])], "batch": {}})
        rc, line = run()
        check("S2 悬置删除族 FAIL", "trash删除面 FAIL" in line and "乙.md" in line, line)
        # S3 截断补全：概览 0 条 entries + more_entries=1，全量只在 per-batch 里
        set_spec({"batches": [mkbatch("B3", [], items=1, more=1)], "batch": {"B3": mkbatch("B3", [yis])}})
        rc, line = run()
        check("S3 截断面 per-batch 补全后抓出悬置删除", "trash删除面 FAIL" in line and "乙.md" in line, line)
        # S4 补全失败 fail-closed：per-batch exit 69 → 覆盖不全 FAIL（不假绿）
        set_spec({"batches": [mkbatch("B4", [], items=1, more=1)],
                  "batch": {"B4": mkbatch("B4", [yis])}, "_fail_batch": {"B4": 1}})
        rc, line = run()
        check("S4 补全失败 fail-closed FAIL", "trash删除面 FAIL" in line and "覆盖不全" in line, line)
        # S5 trash CLI 不可用 → SKIP（可用性面不硬 FAIL）
        set_spec({"batches": [], "batch": {}})
        rc, line = run(with_fake=False)
        check("S5 无 trash CLI → SKIP", "trash删除面 SKIP" in line and "不可用" in line, line)
        # S6 trash 通道 exit 69（offload 服务未起）→ SKIP
        set_spec({"batches": [], "batch": {}, "_fail_list": 1})
        rc, line = run(with_fake=True)
        check("S6 trash exit 69 → SKIP", "trash删除面 SKIP" in line and "通道不可用" in line, line)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(binroot, ignore_errors=True)

def main():
    print(f"tools dir: {TOOLS}")
    for fn in (t_index_coverage_substring, t_rule_ledger_subitem, t_gate_scan_selfref,
               t_index_health_duplink, t_schema_check, t_kb_index, t_rule_router, t_violation_stats, t_fail_closed, t_gap_scan, t_rule_ledger_positional, t_check_all_delta, t_counterexamples, t_trash_face):
        fn()
    # 12-16 外部审计批伴生用例（独立文件）：缺失时 SKIP 不 FAIL（姊妹仓未部署的过渡面）
    try:
        import run_tests_ext_audit as _ext
        _ext.t_ext_audit_1216()
    except ModuleNotFoundError:
        print("SKIP 外部审计批：run_tests_ext_audit.py 缺失（姊妹仓同步部署后自动挂上）")
    print()
    if FAILED:
        print(f"FAILED {len(FAILED)}: " + "; ".join(FAILED))
        return 1
    print("ALL PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
