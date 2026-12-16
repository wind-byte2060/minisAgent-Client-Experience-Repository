#!/usr/bin/env python3
"""偏见面机检（bias_scan，12-15 偏见审查批）：把「偏见面」变成可观测数字，不是判对错。

六查（与 02《偏好与规程偏差审计纪律》规则 2 对齐，只做结构度量、不裁内容）：
  A 反例/边界位覆盖率   —— 02 层有多少文件带「反例/边界」节（缺位=无异议位）
  B 单源文件            —— sources 里只出现 1 个来源标记（无「+」「；」「、」等第二源）的文件数
  C 法域/视角声明缺失    —— 03/04 里出现「中国/大陆/法域」相关词但 scope 未写「法域」的文件
  D 时效固化            —— 出现版本号/年份快照断言（如 vNN / 20NN 版）但没有「核于/核实于/获取/校准」时间戳
  E superseded 仍可命中  —— status: superseded 的文件（append-only 旧条）；仅列出，不判错
  F 路由弱命中           —— 可选：给 --query 跑 rule_router，top-1 是否「非紧命中（仅正文撞词）」

用法：
  python3 99-附件/tools/bias_scan.py [仓根] [--query "……"] [--json]

退出码：0 = 正常出报告（本工具度量不判定）；2 = 仓根不可识别 / 关键文件缺失（fail-closed）。
"""
import json
import os
import re
import subprocess
import sys

LAYERS = ["02-通用方法论", "03-领域规则", "04-任务工作流"]
BIAS_SECTION = "反例/边界"


def read(p):
    try:
        return open(p, encoding="utf-8").read()
    except OSError:
        return ""


def frontmatter(t):
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    return m.group(1) if m else ""


def body(t):
    m = re.match(r"^---\n.*?\n---\n", t, re.S)
    return t[m.end():] if m else t


def walk_md(root, layer):
    out = []
    d = os.path.join(root, layer)
    for dp, _ds, fs in os.walk(d):
        for f in fs:
            if f.endswith(".md") and f != "领域规则索引.md" and f != "任务工作流索引.md":
                out.append(os.path.join(dp, f))
    return sorted(out)


def main(argv):
    root = os.getcwd()
    query = None
    as_json = "--json" in argv
    # 12-16 外部审计批：--query 的值须从位置参数面剔除（旧写法 query 值不以 -- 开头
    # 会被当成仓根 → 缺仓根时误 FAIL-CLOSED exit 2；--json 无值不受影响）
    skip_next = False
    args = []
    for a in argv:
        if skip_next:
            skip_next = False
            continue
        if a == "--query":
            skip_next = True
            continue
        if not a.startswith("--"):
            args.append(a)
    if args:
        root = os.path.abspath(args[0])
    if "--query" in argv:
        i = argv.index("--query")
        if i + 1 >= len(argv):
            sys.stderr.write("bias_scan: --query 缺值\n")
            return 2
        query = argv[i + 1]

    for layer in LAYERS:
        if not os.path.isdir(os.path.join(root, layer)):
            sys.stderr.write(f"[bias_scan] FAIL-CLOSED: 缺 {layer}（仓根不可识别）: {root}\n")
            return 2

    rep = {"root": root, "checks": {}}

    # A 反例/边界位覆盖（02 层）
    f02 = walk_md(root, "02-通用方法论")
    # 索引件不是规则面；superseded 存根不要求反例位（12-15 加）
    f02 = [p for p in f02 if "通用方法论索引" not in os.path.basename(p)
           and not re.search(r"^status:\s*superseded", read(p), re.M)]
    has = [p for p in f02 if ("## " + BIAS_SECTION) in read(p)]
    rep["checks"]["A_bias_section"] = {
        "dir": "02-通用方法论",
        "total": len(f02),
        "with_section": len(has),
        "without": [os.path.relpath(p, root) for p in f02 if p not in has],
    }

    # A2 反例自动抽取块（counterexamples.py --apply 产物；12-15 自动化批加，度量不判定）
    auto_block = [p for p in has if "<!-- counterexamples-auto:start" in read(p)]
    auto_cand = []
    for p in auto_block:
        t = read(p)
        i = t.find("<!-- counterexamples-auto:start")
        j = t.find("<!-- counterexamples-auto:end", i)
        seg = t[i:j] if j > i else ""
        n = len(re.findall(r"^-\s\[S[12]", seg, re.M))
        if n:
            auto_cand.append((p, n))
    rep["checks"]["A2_counterexample_block"] = {
        "placeholder_files": len(has),
        "with_block": len(auto_block),
        "files_with_candidates": len(auto_cand),
        "candidate_lines": sum(n for _, n in auto_cand),
    }

    # B 单源文件（sources 只有 1 个来源标记）
    allf = []
    for layer in LAYERS:
        allf += walk_md(root, layer)
    single = []
    for p in allf:
        fm = frontmatter(read(p))
        m = re.search(r"^sources:\s*(.*)$", fm, re.M)
        s = (m.group(1) if m else "").strip()
        # 分隔标记：+ / ； / 、 / ； 或列表的 - （多行 sources 视为多源）
        multi = bool(re.search(r"[+；、;]", s)) or len(re.findall(r"^\s*-\s", fm, re.M)) > 1
        if s and not multi:
            single.append(os.path.relpath(p, root))
    rep["checks"]["B_single_source"] = {"total": len(allf), "single_source": len(single),
                                        "files": single[:40]}

    # C 法域/视角声明缺失（03/04 含法域词但 scope 无「法域」）
    c03 = []
    for layer in ("03-领域规则", "04-任务工作流"):
        for p in walk_md(root, layer):
            t = read(p)
            fm = frontmatter(t)
            if re.search(r"中国|大陆|法域|日本|美国", t) and "法域" not in fm and "法域" not in body(t)[:2000]:
                c03.append(os.path.relpath(p, root))
    rep["checks"]["C_jurisdiction_scope"] = {"files": c03}

    # D 时效固化：正文有版本号/年份快照断言但无时间戳词
    td = []
    for p in allf:
        t = read(p)
        b = body(t)
        if re.search(r"(当前|现版|最新|current).{0,12}(v\d|20\d{2})|20\d{2}\s*版", b) and \
           not re.search(r"核于|核实于|校准|获取时间|抓取|20\d{2}-\d{2}-\d{2}", t):
            td.append(os.path.relpath(p, root))
    rep["checks"]["D_time_frozen"] = {"files": td}

    # E superseded 文件（append-only 旧条仍在）
    sup = []
    for layer in LAYERS + ["06-案例沉淀"]:
        for dp, _ds, fs in os.walk(os.path.join(root, layer)):
            for f in fs:
                if f.endswith(".md") and re.search(r"^status:\s*superseded", read(os.path.join(dp, f)), re.M):
                    sup.append(os.path.relpath(os.path.join(dp, f), root))
    rep["checks"]["E_superseded"] = {"count": len(sup), "files": sup}

    # F 路由弱命中（可选）
    if query:
        rr = os.path.join(root, "99-附件", "tools", "rule_router.py")
        try:
            out = subprocess.run([sys.executable, rr, "match", query, "--top", "1", "--root", root],
                                 capture_output=True, text=True, timeout=120)
            rep["checks"]["F_router"] = {"query": query, "exit": out.returncode,
                                         "top1_digest": (out.stdout or out.stderr).strip().split("\n")[:3]}
        except Exception as e:  # noqa
            rep["checks"]["F_router"] = {"query": query, "error": str(e)}

    if as_json:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0

    print(f"[bias_scan] {os.path.basename(root)} 偏见面机检（度量不判定）")
    a = rep["checks"]["A_bias_section"]
    print(f"  A 反例/边界位覆盖：{a['with_section']}/{a['total']}（缺 {a['total']-a['with_section']}）")
    a2 = rep["checks"]["A2_counterexample_block"]
    print(f"  A2 反例自动抽取块：占位件 {a2['with_block']}/{a2['placeholder_files']} 已注块，候选行 {a2['candidate_lines']}（counterexamples.py --apply 产物；0=尚无自动反例路由）")
    b = rep["checks"]["B_single_source"]
    print(f"  B 单源文件：{b['single_source']}/{b['total']}（sources 只有 1 个来源）")
    c = rep["checks"]["C_jurisdiction_scope"]
    print(f"  C 法域声明缺失：{len(c['files'])}")
    d = rep["checks"]["D_time_frozen"]
    print(f"  D 时效固化候选：{len(d['files'])}")
    e = rep["checks"]["E_superseded"]
    print(f"  E superseded 仍在库：{e['count']}")
    if query:
        f = rep["checks"].get("F_router", {})
        print(f"  F 路由（查询「{query}」）：exit={f.get('exit')} " + " | ".join(f.get("top1_digest", [])[:2]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
