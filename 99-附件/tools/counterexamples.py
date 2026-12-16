#!/usr/bin/env python3
"""反例自动抽取（counterexamples）：把库内既有证据自动路由进 02 层「反例/边界（偏见审查位）」空位，不靠人抽。

背景（12-15 偏见治理批）：50/50 件 02 规则件建了「反例/边界」位，但全库真实反例内容=0——
占位句「暂无已知反例」没有回填机制就是第二个储备位死文。本工具从两个**库内既有的机读证据源**
自动抽候选，append 进占位节的受管块里：

  S1 正文锚点：02 件原文（反例节之前的正文面）含强反例词（证伪/反转/撤销/翻车/误判/误报/漏判/
     假阳/假阴/死文/假绿/假命中/不成立/打回/纠错）的行 → 该件自己的判例句就是它最好的反例证据。
  S2 教训路由：06 lesson 的 frontmatter `violated_rules: [02-X#N, ...]` → 台账 id 映射回目标 02 件 →
     每条都是「立了规则后来违反了」的真教训，信度最高。
  S2b 教训正文路由（12-16 扩）：`violated_rules` 标注率长期低（<10%），教训正文里大量写着
     `回血 [[02-通用方法论/X|X]] 规则 N` / `[[X]] 规则 N`——这是机读的第二源。
     取教训正文中指向 02 层短名（须是该仓 02 层实际存在的文件，裸名形式才收）的引用行，
     按 (lesson, 02件) 去重，每 lesson 封顶 4 对防灌占位面。没有引用就没有候选，不硬凑。

设计纪律（库内既有判例）：
  - append-only 本体不改：条文正文 0 改动；候选写入的是「反例/边界」节的**受管块**
    （<!-- counterexamples-auto:start --> 到 :end 之间，12-15 偏见批建的派生面，可重复运行刷新）。
  - 默认只出报告（JSON + 人读表），--apply 才写；写前对占位件逐件展示候选量。
  - 候选标注「未核实升格前不得当已证实反例」——抽取是路由不是断言（正确性>完整性）。
  - 同仓口径：02 层目录名按 `02-*` 通配，id 前缀 `02-<短名>` 映射 `<目录>/<短名>.md`。

退出码：0=正常（含零候选）；2=库根不可识别（fail-closed，不假绿）
用法：python3 counterexamples.py <库根> [--apply] [--json]
"""
import json, os, re, sys, glob

STRONG = ["证伪", "反转", "撤销", "翻车", "误判", "误报", "漏判", "假阳", "假阴",
          "死文", "假绿", "假命中", "不成立", "打回", "纠错"]
SECTION = "反例/边界"
PLACEHOLDER = "暂无已知反例"
BLOCK_START = "<!-- counterexamples-auto:start"
BLOCK_END = "<!-- counterexamples-auto:end"
MAX_S1_PER_FILE = 4  # 每文件正文锚点取前 4 条（全量 31 句分散 27 件，4 条/件封顶防灌占位面）
MAX_S2B_PER_LESSON = 4  # S2b 每 lesson 至多 4 个 (lesson, 02件) 对（一 lesson 回血多件时封顶防灌）
# S2b 机判定升格词表（判据先测：全行判据，18 词；「教训」一词标题层过泛不入表。
# 12-16 基线：minis S2b 109 行 → 命中 70 可机判定 / 39 留候选。邻域±2 行判据（94/109）不采纳：
# 邻域的词可能属无关行，宁可留候选不硬升格。）
EV_WORDS = ["回血", "违反", "纠错", "判例", "再命中", "实证", "误判", "误报", "漏判",
            "假阳", "假阴", "翻车", "事故", "坑", "证伪", "打回", "不成立", "复现"]


def fail_closed(root, why):
    print(f"[counterexamples] FAIL-CLOSED 库根不可识别：{why}", file=sys.stderr)
    sys.exit(2)


def l02_dir(root):
    d = sorted(glob.glob(os.path.join(root, "02-*")))
    if not d:
        fail_closed(root, "无 02-* 层目录")
    return d[0]


def parse_lesson_lesson_violated(root):
    """S2：06 层 lesson 的 violated_rules → {目标02短名: [(lesson文件名, [id,...])] }"""
    out = {}
    d06 = sorted(glob.glob(os.path.join(root, "06-*")))
    if not d06:
        return out
    for f in glob.glob(os.path.join(d06[0], "**", "*.md"), recursive=True):
        t = open(f, encoding="utf-8").read()
        m = re.search(r"^violated_rules:\s*\[([^\]]*)\]", t, re.M)
        if not m or not m.group(1).strip():
            continue
        ids = [x.strip() for x in m.group(1).split(",") if x.strip()]
        for i in ids:
            if not i.startswith("02-"):
                continue
            name = i.split("#")[0][3:]
            out.setdefault(name, []).append((os.path.basename(f), i))
    return out


def _strip_frontmatter(t):
    if t.startswith("---"):
        e = t.find("\n---", 4)
        return t[e + 4:] if e >= 0 else ""
    return t


def parse_lesson_body_refs(root, real_02_names):
    """S2b：06 lesson **正文**里的回血引用 → {目标02短名: [(lesson文件名, 引用片段, eligible)]}。

    `violated_rules` frontmatter 标注率长期 <10%，但正文大量写着
    「回血 [[02-通用方法论/X|X]] 规则 N」——机读第二源，覆盖面远大于 frontmatter。
    只收指向**该仓 02 层实际存在的文件**的引用（须命中 real_02_names，防 03/04 层或
    泛指词误路由）；同 lesson 同 02 件只计一次；每 lesson 至多
    MAX_S2B_PER_LESSON 个不同 02 目标（防灌占位面）。
    没有引用就没有候选（不硬凑）：没被任何 lesson 回血提到的 02 件 → S2b 为空。
    eligible（机判定升格位，12-16 补，去掉「未核实升格」的人工环）：引用所在的**行**含
    EV_WORDS 证据词（回血/纠错/判例/误报…同片段的行）=该 lesson 是这条规则的反例实证，
    机判定可直接引；引用行无证据词=仅路由、留「未核实升格」候选。判据先测定版=全行判据
    （邻域±2 行判据不采纳：邻域词可能属无关行，宁可留候选不硬升格）。
    扫描面=06 层「教训」类子目录（如 Agent教训）；无教训子目录时回退全 06，索引件除外。
    """
    d06 = sorted(glob.glob(os.path.join(root, "06-*")))
    if not d06:
        return {}
    files = glob.glob(os.path.join(d06[0], "*", "*.md"))
    lesson_files = [f for f in files if "教训" in f]
    if not lesson_files:
        lesson_files = glob.glob(os.path.join(d06[0], "**", "*.md"), recursive=True)
    lesson_files = [f for f in lesson_files
                    if "索引" not in os.path.basename(f) and "graph" not in f]
    # 第一遍：逐 lesson 逐行扫引用 + 行内证据词 → {short: [(lesson, frag, eligible)]}
    pairs = {}  # lesson 名 -> [(short, frag, line_elig)]（保序）
    for f in sorted(set(lesson_files)):
        body = _strip_frontmatter(open(f, encoding="utf-8").read())
        ln = os.path.basename(f)
        found = {}  # short -> [frag, eligible]（首片段 + 行内命中或）
        for line in body.splitlines():
            for m in list(re.finditer(r"02-[\w\u4e00-\u9fff]+/([\w\u4e00-\u9fff\-]+)\.md", line)) \
                    + list(re.finditer(r"\[\[([^\[\]|]*)(?:\|[^\[\]]*)?\]\]", line)):
                tgt = m.group(1).strip().split(".md")[0]
                if "/" in tgt:
                    layer, _, short = tgt.partition("/")
                    if not layer.startswith("02-"):
                        continue
                else:
                    short = tgt
                if short not in real_02_names:
                    continue
                rec = found.setdefault(short, [m.group(0), False])
                if any(w in line for w in EV_WORDS):
                    rec[1] = True
        if not found:
            continue
        pairs.setdefault(ln, [])
        for i, (short, (frag, elig)) in enumerate(found.items()):
            if i >= MAX_S2B_PER_LESSON:
                break
            pairs[ln].append((short, frag, elig))
    out = {}
    for ln, lst in pairs.items():
        for short, frag, elig in lst:
            out.setdefault(short, []).append((ln, frag, elig))
    return out


def analyze(root):
    root = os.path.abspath(root)
    d02 = l02_dir(root)
    lessons = parse_lesson_lesson_violated(root)
    real_02_names = {os.path.basename(x)[:-3] for x in glob.glob(os.path.join(d02, "*.md"))}
    body_refs = parse_lesson_body_refs(root, real_02_names)
    recs = []
    for f in sorted(glob.glob(os.path.join(d02, "*.md"))):
        t = open(f, encoding="utf-8").read()
        fm_end = t.find("\n---", 4)
        name = os.path.basename(f)[:-3]
        m = re.search(r"^## [^\n]*" + re.escape(SECTION), t, re.M)
        if not m:
            continue  # 无位（非偏见批覆盖件，如索引件/存根）不入面
        sec = t[m.start():]
        if PLACEHOLDER not in sec:
            continue  # 占位句已被人肉回填 → 不再自动抽（人写优先于机抽）
        body = t[:m.start()]
        lines_all = body.splitlines()
        # frontmatter 区间（首 --- 到次 --- 之间）不算正文证据，但行号保持全文件口径
        fm_start = fm_end = None
        if lines_all and lines_all[0].strip() == "---":
            fm_start = 1
            for i in range(1, len(lines_all)):
                if lines_all[i].strip() == "---":
                    fm_end = i + 1
                    break
        s1 = []
        for no, line in enumerate(lines_all, 1):
            if fm_start and fm_start <= no <= (fm_end or 0):
                continue
            s = line.strip()
            if s and any(w in s for w in STRONG) and not s.startswith("#") and BLOCK_START not in s:
                s1.append((no, s))
            if len(s1) >= MAX_S1_PER_FILE:
                break
        s2 = lessons.get(name, [])
        s2b = body_refs.get(name, [])
        recs.append(dict(file=f, name=name, s1=s1, s2=s2, s2b=s2b, has_block=BLOCK_START in t))
    return recs, len([r for r in recs if r["s1"] or r["s2"] or r["s2b"]])


def render_block(root_date, r):
    lines = [f"{BLOCK_START} {root_date} 自动生成，可重复运行刷新；条文本体 0 改动 -->"]
    lines.append("")
    s2b = r.get("s2b", [])
    if r["s1"] or s2b:
        lines.append("### 自动抽取的反例证据与候选（本机可引的是带「机判定」的条；「候选」须先核源再引）")
        lines.append("")
    for no, s in r["s1"]:
        lines.append(f"- [S1 正文锚点·机判定] 本文件 第 {no} 行原文含反例词：「{s[:44]}{'…' if len(s) > 44 else ''}」")
    if r["s1"]:
        lines.append(f"- （S1 词表：{'/'.join(STRONG)}；命中取前 {MAX_S1_PER_FILE} 条）")
    for lf, i in r["s2"]:
        lines.append(f"- [S2 06 教训·机判定] 《{lf}》frontmatter violated_rules 显式违反本文件规则 `{i}`（读该 lesson 回血）")
    for lf, frag, elig in s2b:
        if elig:
            lines.append(f"- [S2b 06 教训正文·机判定] 《{lf}》正文引用本文件且该 lesson 含反例证据（「{frag[:40]}」），可作反例引该 lesson")
        else:
            lines.append(f"- [S2b 06 教训正文·候选] 《{lf}》正文引用本文件（「{frag[:40]}」）——仅路由：该 lesson 与本案相关但引用行无证据词，引前须核源")
    if s2b:
        lines.append(f"- （S2b 机判定词表：{'/'.join(EV_WORDS)}，判据=引用所在行同片含词，12-16 判据先测定版）")
    lines.append(BLOCK_END)
    lines.append("")
    return lines


def _atomic_write(path, content, mtime_ns=None):
    """12-16 外部审计批 P2-I：临时文件 + os.replace 原子替换（半截写不会留在原文件上）；
    写后复读验证（字节数一致 + 尾部完整）。"""
    import tempfile
    d = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=d, prefix=os.path.basename(path) + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    # 写后完整性验证
    back = open(path, encoding="utf-8").read()
    if back != content:
        raise RuntimeError(f"写入后复读不一致: {path}（期望 {len(content)} 字，实得 {len(back)}）")

def apply(root, recs, date):
    d02 = os.path.dirname(recs[0]["file"]) if recs else None
    n = 0
    for r in recs:
        if not (r["s1"] or r["s2"] or r.get("s2b")):
            continue
        p = r["file"]
        t = open(p, encoding="utf-8").read()
        # 幂等：先删旧受管块再插新块（块本身是派生面，可刷新；占位句保留）
        if BLOCK_START in t:
            m1 = re.search(re.escape(BLOCK_START) + r".*?" + re.escape(BLOCK_END) + r"\n?", t, re.S)
            t = t[:m1.start()] + t[m1.end():]
        block = "\n".join(render_block(date, r))
        # 插入点：占位句行之后
        idx = t.find(PLACEHOLDER)
        eol = t.find("\n", idx)
        if eol < 0:
            t += "\n" + block
        else:
            t = t[: eol + 1] + "\n" + block + t[eol + 1:]
        if t == open(p, encoding="utf-8").read():
            continue  # 内容无变化（已注块且新鲜）→ 不动盘、不备份
        # P2-I：备份首个改动前的原文件（幂等：.bak 已存在则保留最早快照，供回滚）
        bak = p + ".bak"
        orig = open(p, encoding="utf-8").read()
        if not os.path.exists(bak):
            open(bak, "w", encoding="utf-8").write(orig)
        _atomic_write(p, t)
        # P2-I：写后验证——块完整 + 占位句仍在
        v = open(p, encoding="utf-8").read()
        if BLOCK_START not in v or BLOCK_END not in v or PLACEHOLDER not in v:
            sys.stderr.write(f"[counterexamples] FAIL-CLOSED: {r['name']} 写后验证不过，已从 {bak} 回滚\n")
            _atomic_write(p, orig)
            sys.exit(1)
        n += 1
    return n


def main():
    argv = sys.argv[1:]
    APPLY = "--apply" in argv
    DO_JSON = "--json" in argv
    rest = [a for a in argv if a not in ("--apply", "--json")]
    root = rest[0] if rest else "."
    recs, withc = analyze(root)
    if DO_JSON:
        print(json.dumps([dict(r) for r in recs if r["s1"] or r["s2"] or r.get("s2b")], ensure_ascii=False, indent=1))
        return
    print(f"[counterexamples] {os.path.basename(os.path.abspath(root))} 反例自动抽取（S1 正文锚点 + S2 教训 frontmatter + S2b 教训正文路由，分「机判定可引」/「候选须核源」两档）")
    total_s1 = sum(len(r["s1"]) for r in recs)
    total_s2 = sum(len(r["s2"]) for r in recs)
    total_s2b = sum(len(r.get("s2b", [])) for r in recs)
    total_elig = sum(1 for r in recs for _, _, e in r.get("s2b", []) if e)
    print(f"  占位面 02 件 {len(recs)}（含占位句且未人肉回填）；含候选 {withc}；S1 句 {total_s1}（可引）/ S2 指针 {total_s2}（可引）/ S2b 回血引用 {total_s2b}（其中机判定可引 {total_elig}，余 {total_s2b - total_elig} 候选须核源）")
    for r in recs:
        if r["s1"] or r["s2"] or r.get("s2b"):
            tag = ("已注块" if r["has_block"] else "待注块")
            e = sum(1 for _, _, x in r.get("s2b", []) if x)
            print(f"  {r['name']}  S1:{len(r['s1'])} S2:{len(r['s2'])} S2b:{len(r.get('s2b', []))}（可引{e}）[{tag}]")
        else:
            print(f"  {r['name']}  零候选（占位句保留，诚实面=本件暂无反例证据）")
    if APPLY:
        from datetime import date as _d
        n = apply(root, recs, _d.today().isoformat())
        print(f"  --apply：写入 {n} 件（受管块幂等刷新；条文本体 0 改动）")
    else:
        print("  （报告面；加 --apply 才写入占位节受管块）")


if __name__ == "__main__":
    main()
