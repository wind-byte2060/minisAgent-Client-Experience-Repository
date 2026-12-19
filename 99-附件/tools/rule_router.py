#!/usr/bin/env python3
"""规则路由（rule_router，12-13 触发层，三仓同步；12-15 v2 阈值门；12-15 v3 规则优先 + 摘要层）。

给一个任务描述（含「新批开工」这种新建内容类），返回**先读哪几条**。
不建库、不落盘、不引模型——直接读 rule_ledger.json + 06 案例摘要，内存打分，毫秒级。

为什么 v3（12-15 Agnes 审计后的实测）：
  v2 把 06 案例也按全文字面打分，结果「三家 AI 进展 175 件 采集」这类新批描述 top-1 命中
  上次那份抽取件本身（25.05 分）——路由变成了「你上次写过这个」，不是「你该注意什么」。
  且契约触发条件只列「排障/交付核验/跨会话接力」，新批开工不在列 → 批头没人跑 router。
  v3 两条改法：
  ① **摘要层**：06 案例只取「摘要」的**前 3 句/120 字**（讲清是什么场景），不是全篇 600 字；
     抽取件本身（kind: extraction，外部材料的归档）不进路由面——它是「上次的产物」不是
     「可复用的判例」。回血 lesson 优先于规则（规则讲该怎么做，lesson 讲我这样干坏过）。
  ② **结果分层标注**：每条标 `规则` / `案例`；案例行后给「回血规则 → …」指针（06 判例 → 02 规则）；
     排序按分数混合（不硬分层）——分数高的案例排前，由它的回血指针带出该读的规则。
  ③ **新批开工也在触发面**（GLOBAL 契约改）：新批的「第一步」= router（与排障同列）。
  v4（12-15 真实调用验收后）：同文件至多 2 条进前段；top-1 弱信度（仅正文撞词）标「可加词再查」。
  实测教训：查询词堆多了（「…恶意文档 附件」）会把「附件」这类泛词带进命中——
  加词前先想「这词是任务本身的词面，还是我自己补的关键词」。

打分口径（与 v2 同源，只改 06 案例截断）：
  1. 切词：CJK bigram（滤半边虚词）+ ASCII 词元；查询面另滤功能词 bigram（怎么/推荐/介绍…）。
  2. idf = log(1 + n/(1+df))；在 >5% 规则里都出现的泛词滤掉（全滤空时退化保留最稀有 8 个）。
  3. 命中词相乘：sum(idf) × 不同命中词数 ÷ 长度归一 (1 + log10(1+内容长/8))；正文独占 ×0.45。
  4. 排序：分数降序，同分按字数升序。

阈值门（12-15 v2/v3）：
  top-1 分数 < THRESHOLD（默认 1.0；--threshold 可改）→ 判「零命中」exit 3，不列候选。
  阈值口径 =「最高无关峰之上的安全带」：36 条无关句 top-1 max 1.91（p50 = 0；≥1.0 的 3 条都是
  单 bigram 稀词撞词），45 条真实排障句 p50 2.87、21/25 过 1.0 线。分数随库规模漂移。
  12-19 miss-log：exit 3（零命中 / 无候选）时向仓根追加 miss_log.jsonl 一行（原始查询 +
  时点 + top1 分数）——同义词典机制的需求侧证据面（机抽真实 miss，不手搓词表）；append-only、
  fail-open（写失败不影响路由）、不进判定面（check_all 不查）、阈值 0 强看与空查询不记。

用法：
  python3 rule_router.py match "手机存储里出现删不掉的文件" [--top 5] [--root <仓根>]
  python3 rule_router.py match "..." --explain            # 打印每条命中的词
  python3 rule_router.py match "..." --threshold 0.5      # 调阈值
  python3 rule_router.py match "..." --jurisdiction jp    # 法域过滤（12-15 偏见审查批：不把大陆法域规则推给境外任务）
  python3 rule_router.py stats                           # 台账规模 / 词表规模

退出码：0 = 命中（top-1 ≥ 阈值）；3 = 零命中（换症状词，别硬推）；2 = 环境错（fail-closed）。
"""
import json, math, os, re, sys

THRESHOLD = 1.0
# 查询面功能词（不承载症状的 bigram）：只滤查询词，不滤库面
STOP_BIGRAM = set("""怎么 什么 如何 为何 哪个 哪些 哪里 是谁 多少 是否 能否 可以 一下 一些 一份 一个 这个 那个
这些 那些 我们 你们 他们 帮我 请问 怎样 为啥 干嘛 为什么 怎么样 是不是 有没有 写一 要什 么样 么办 么做 么写 么改
么求 么好 但实 实际 际没 不上 到一 一行 是什 什好 的好 更好 要注 注意 时候 以前 东西 到底 应该 的话 之类 有关
关于 一点 有点 很多 非常 比较 不能 不会 没有 不是 推荐 介绍 学习 名字 今天 明天 那种 这种 需要 如果 因为 所以
然后 自己 大家 觉得 知道 出来 起来 下来 上来 过来 回来 好的 好吧 行不 不行 对不 不对 说得 说不 的是 是在 是哪
哪天 多久 几次 一次 两次 三个 几年 几天 一点 说说 讲讲 聊聊 了解 看看 试试 检查 问题 结果 情况 东西""".split())
# 规则里的通用词（判据类词汇），只作降权用
GENERIC = set("""判据 证据 规则 条件 结论 检查 记录 对象 方法 数据 结果 情况 问题 时间 文件 内容 需要
必须 不得 应当 可以 以及 这个 那个 一个 一条 一条条 一条的""".split())
# 半边是虚词/人称的 bigram（的开/了但/机我 一类）不承载症状
HALF_LEFT = set("的 了 但 是 在 里 后 把 被 就 也 都 又 很 更 还 和 与 及 或 而 且 之 其 这 那 你 我 他 她 它 们 吗 呢 吧 "
                "啊 呀 哦 哈 么 个 些 种 样 时 上 下 中 前 到 得 地 着 过 给 让 从 向 往 于 为 以 因 所 若 则 即 非 不 没 "
                "无 有 会 要 能 可 该 应 须 必 只 仅 才 刚 已 曾 将".split())
# 不进路由面的 06 kind：extraction=外部材料归档（「上次的产物」），不是可复用判例
# （12-15 实测库内还有 extraction 别名：技术抽取档案/外部证言抽取档案/外部项目抽取 → 一并排除）
EXCLUDE_CASE_KINDS = {"extraction", "技术抽取档案", "外部证言抽取档案", "外部项目抽取"}
# 摘要层：06 案例只取摘要前 3 句 / ≤120 字
ABSTRACT_SENTENCES = 3
ABSTRACT_CHARS = 120
# 12-15 v4（Agnes 真实调用验收后的两处修订）：
#   ① 同文件至多 2 条进 top-k（多 section 的 SOP 不该 5 个席全占，但也不能压掉次优文件）
#   ② top-1 不是「紧命中」（文件名/标题没中、只有正文撞词）时，输出「换词提示」「低信度」标记
SAME_FILE_CAP = 2

RE_CJK = re.compile(r"[\u3400-\u9fff]+")
RE_ASCII = re.compile(r"[A-Za-z][A-Za-z0-9_\-\.]{1,}")


def tokens(text, drop_stop=False):
    """切词：CJK bigram（滤半边虚词的）+ ASCII 词元。drop_stop=查询面再滤功能词。"""
    out = []
    for run in RE_CJK.findall(text):
        if len(run) == 1:
            out.append(run)
        else:
            out += [run[i:i + 2] for i in range(len(run) - 1)
                    if run[i] not in HALF_LEFT and run[i + 1] not in HALF_LEFT]
    out += [w.lower() for w in RE_ASCII.findall(text)]
    if drop_stop:
        out = [t for t in out if t not in STOP_BIGRAM]
    return out


def abstract(text):
    """摘要层：前 3 句、≤120 字（讲清是什么场景，不把全篇叙事塞进打分面）。"""
    parts = re.split(r"(?<=[。！？!?])", text.strip())
    s = "".join(parts[:ABSTRACT_SENTENCES])
    return s[:ABSTRACT_CHARS]


def index_entry(e):
    """三面加权：文件名（最强）=2.5 / 标题=1.8 / 正文=0.6。"""
    base = os.path.splitext(os.path.basename(e.get("file", "")))[0]
    return {
        "file": set(tokens(base)),
        # 标题常把「回血判例的叙述尾巴」带进来，切掉日期与「回血」之后的部分
        "title": set(tokens(re.split(r"20\d{6}|回血", e.get("title", ""))[0])),
        "text": set(tokens(e.get("text", ""))),
    }


def all_words(ix):
    return ix["file"] | ix["title"] | ix["text"]


def load(root):
    """读台账 + 06 案例摘要层（extraction 类除外）。环境错返回 None（fail-closed）。"""
    ledger = os.path.join(root, "rule_ledger.json")
    if not os.path.exists(ledger):
        sys.stderr.write(f"[rule_router] FAIL-CLOSED: 缺 {ledger}，先跑 rule_ledger.py <仓根>\n")
        return None
    try:
        data = json.load(open(ledger, encoding="utf-8"))
    except Exception as e:
        sys.stderr.write(f"[rule_router] FAIL-CLOSED: 台账不可解析: {e}\n")
        return None
    entries = list(data.get("entries") or [])
    # 12-15 偏见审查批：把 scope 挂到 entry 上供 --jurisdiction 过滤（读文件 frontmatter 的 scope 行）
    for e in entries:
        _f = os.path.join(root, e.get("file", ""))
        try:
            _head = open(_f, encoding="utf-8").read(4000)
        except OSError:
            _head = ""
        m = re.search(r"^scope:\s*(.+)$", _head, re.M)
        e["scope"] = (m.group(1).strip() if m else "")
    case_dir = os.path.join(root, "06-案例沉淀")
    if os.path.isdir(case_dir):
        for d, _ds, fs in os.walk(case_dir):
            for f in sorted(fs):
                if not f.endswith(".md") or f.endswith("索引.md"):
                    continue
                p = os.path.join(d, f)
                try:
                    t = open(p, encoding="utf-8").read()
                except OSError:
                    continue
                kind_m = re.search(r"^kind:\s*(\S+)", t, re.M)
                kind = kind_m.group(1) if kind_m else "?"
                if kind in EXCLUDE_CASE_KINDS:
                    continue
                m = re.search(r"^##\s*摘要\s*$(.*?)(?=^##\s)", t, re.M | re.S)
                body = abstract(m.group(1).strip() if m else "")
                entries.append({"id": "06-" + f[:-3], "layer": "06",
                                "file": os.path.relpath(p, root), "no": "§案例",
                                "title": f[:-3], "bytes": len(body),
                                "text": body, "case_kind": kind})
    if not entries:
        sys.stderr.write(f"[rule_router] FAIL-CLOSED: 台账 0 条: {ledger}\n")
        return None
    return entries


def stats(entries):
    idx = [index_entry(e) for e in entries]
    vocab = set()
    for ix in idx:
        vocab |= all_words(ix)
    df = {}
    for ix in idx:
        for t in all_words(ix):
            df[t] = df.get(t, 0) + 1
    n = len(entries)
    print(f"units={n} vocab={len(vocab)} 平均词数={sum(len(all_words(ix)) for ix in idx)//max(1,n)}")
    print(f"通用词(>30% 规则出现)={sum(1 for t,c in df.items() if c > n*0.3)}")
    by_layer = {}
    for e in entries:
        by_layer[e.get("layer", "?")] = by_layer.get(e.get("layer", "?"), 0) + 1
    print("分层:", by_layer)
    print(f"阈值门 top1>={THRESHOLD}")


def score_all(entries, q):
    """返回 (scored, q_kept)。scored 已按分数降序；每项 (分数, 字数, 条目, 命中词, 是否紧命中)。"""
    qt = set(tokens(q, drop_stop=True)) - GENERIC
    if not qt:
        return [], qt
    idx = [index_entry(e) for e in entries]
    n = len(entries)
    df = {}
    for ix in idx:
        for t in qt & all_words(ix):
            df[t] = df.get(t, 0) + 1
    cap = max(5, int(0.05 * n))
    keep = {t for t in qt if df.get(t, 0) <= cap}
    if not keep:
        keep = set(sorted(qt, key=lambda t: df.get(t, 0))[:8])
    qt = keep
    scored = []
    for e, ix in zip(entries, idx):
        hits = {}
        for field, w in (("file", 2.5), ("title", 1.8), ("text", 0.6)):
            for t in qt & ix[field]:
                hits[t] = max(hits.get(t, 0), w)
        if not hits:
            continue
        idf = sum(math.log(1 + n / (1 + df.get(t, 1))) for t in hits)
        tight = bool(qt & (ix["file"] | ix["title"]))
        if not tight:
            idf *= 0.45
        content = len(e.get("text", "")) + len(e.get("title", ""))
        norm_ = 1 + math.log10(1 + content / 8)
        s = idf * len(hits) / norm_
        if e.get("_jur_mismatch"):
            s *= 0.6   # 12-15 偏见审查批：法域不符降档（仍可见，不静默删）
        scored.append((s, len(ix["text"]), e, sorted(hits), tight))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return scored, qt


def backref_file(root, entry):
    """06 案例「回血指针」：正文里出现的 02/03/04 文件名 → 先读的那份规则面。"""
    f = os.path.join(root, entry.get("file", ""))
    try:
        t = open(f, encoding="utf-8").read()
    except OSError:
        return []
    hits = []
    for m in re.finditer(r"\[\[([^\]|#]+)", t):
        name = m.group(1).strip()
        # 只收「像规则文件」的链接：带层前缀路径（02-/03-/04-）或名字是纪律/SOP 类；
        # 其它（案例互链、外部参照）不算回血指针
        if (name.startswith(("02-", "03-", "04-")) or "/02-" in m.group(0) or "/03-" in m.group(0)
                or "/04-" in m.group(0)
                or any(x in name for x in ("纪律", "SOP", "原则", "假设", "链", "框架", "夹具"))):
            if name not in hits:
                hits.append(name)
    return hits[:3]


def log_miss(root, q, top1, threshold):
    """12-19 miss-log：零命中（exit 3）时向仓根追加 miss_log.jsonl 一行。
    需求侧证据面：词典/同义面机制该不该做，看真实 miss 的族分布，不手搓词表。
    纪律：append-only；fail-open（写失败静默丢弃，不影响路由结果）；
    只在缺省阈值门（threshold 为 None）时记——--threshold 0 强看是显式降级，不算 miss。"""
    if not root or threshold is not None:
        return
    import datetime
    try:
        with open(os.path.join(root, "miss_log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.date.today().isoformat(),
                                "q": q, "top1": (round(top1, 2) if top1 is not None else None)},
                               ensure_ascii=False) + "\n")
    except Exception:
        pass

def match(entries, q, top=5, explain=False, threshold=None, root=None, jurisdiction=None):
    th = THRESHOLD if threshold is None else threshold
    if jurisdiction:
        # 12-15 偏见审查批：法域不是「大陆」时，把 scope 声明为大陆法域的条目标记并降档，
        # 不让「词面相似」把大陆法域的规则默认推给其他法域任务（不删，只提示「法域不符」）
        _jur = jurisdiction.lower()
        _cn = {"cn", "china", "zh", "zh-cn", "大陆", "中国"}
        for e in entries:
            sc = (e.get("scope") or "")
            if re.search(r"大陆|中国大陆|法域默认大陆|zh-cn", sc) and _jur not in _cn:
                e["_jur_mismatch"] = True
            else:
                e.pop("_jur_mismatch", None)
    scored, qs = score_all(entries, q)
    if not scored:
        print(f"[rule_router] 0 命中（查询词 {sorted(qs)[:10]}）——换症状词再试")
        log_miss(root, q, None, threshold)
        return 3
    best = scored[0][0]
    if best < th:
        print(f"[rule_router] 零命中：top-1 分数 {best:.2f} < 阈值 {th:g}（查询词 {sorted(qs)[:10]}）"
              f"——路由面没有与这条描述对得上的规则，换规则里的词面再试；要强看可加 --threshold {max(0.0, best - 0.01):.2f}")
        log_miss(root, q, best, threshold)
        return 3
    # 混合排序 = 分数降序，但每条只取各层中过阈值的；阈值下的规则不进前段（除非没有过线的）
    # 12-15 实测：纯分层（规则全在前）会把 1.88 分的案例压到 0.70 分规则后面——
    # 「案例强命中但规则弱」时先读案例，由案例的回血指针带出规则
    # 同文件至多 SAME_FILE_CAP 条进前段（其余顺位后移，仍可 --top 多看）
    head, tail, used = [], [], {}
    for x in scored:
        f = x[2].get("file", "")
        if used.get(f, 0) < SAME_FILE_CAP:
            head.append(x); used[f] = used.get(f, 0) + 1
        else:
            tail.append(x)
    order = head + tail
    shown = order[:top] if top > 0 else order
    print(f"[rule_router] 查询「{q}」→ {len(scored)} 条候选"
          f"（规则 {sum(1 for x in scored if x[2].get('layer') != '06')} / "
          f"案例 {sum(1 for x in scored if x[2].get('layer') == '06')}），"
          f"先读前 {len(shown)}（阈值 {th:g}）：")
    for i, (score, _l, e, hit, tight) in enumerate(shown, 1):
        tag = "案例" if e.get("layer") == "06" else "规则"
        flag = "" if score >= th else "  （阈值下·仅参考）"
        if i == 1 and not tight:
            flag += "  （弱信度：仅正文撞词，非文件名/标题命中——可加词再查）"
        _jm = "  〔法域不符：本条 scope=大陆法域，当前任务法域=%s〕" % jurisdiction if e.get("_jur_mismatch") else ""
        print(f"\n  [{i}] [{tag}] [{score:.2f}] {e['id']}  ({e.get('bytes','?')} 字){flag}{_jm}")
        print(f"        {e.get('title','')[:80]}")
        print(f"        文件: {e.get('file')}")
        if i == 1 and tag == "规则":
            # 文件级指针（12-15 v4）：命中总是某一个 section，多 section 的 SOP/纪律
            # 只读这一段会漏「步骤/触发」——top-1 指给你整份文件，读整份
            print(f"        → 读整份文件（命中是其中 `{e.get('no')}` 段，同文件其余条目见下）")
        if tag == "案例" and root:
            back = backref_file(root, e)
            if back:
                print(f"        → 回血规则先读: {' | '.join(back)}")
        if explain:
            print(f"        命中词: {' '.join(hit[:12])}" + ("" if tight else "  （正文独占·弱证据）"))
    return 0


def main(argv):
    # 12-16 外部审计批 P2-C：参数解析改 argparse——
    # 旧写法 `jp`（--jurisdiction 值）会被拼进查询文本、`--threshold nan` 绕过阈值门、
    # `--top -3` 静默走零命中分支。现在 flag 值不再进查询词，类型与取值范围显式校验。
    import argparse
    import math as _math
    ap = argparse.ArgumentParser(prog="rule_router.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("match")
    m.add_argument("query", nargs="+", help="任务描述（flag 值不会混进来）")
    m.add_argument("--root", default=".")
    m.add_argument("--top", type=int, default=5)
    m.add_argument("--threshold", type=float, default=None)
    m.add_argument("--jurisdiction", default=None)
    m.add_argument("--explain", action="store_true")
    st = sub.add_parser("stats")
    # check_all 以 `stats <vault根>` 位置参调用（12-16 外部审计批 P2-C 修参数解析时的回归面）：
    # 位置根与 --root 并存，位置根优先（缺省走 --root 的 CWD 缺省）
    st.add_argument("root_pos", nargs="?", default=None)
    st.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    if args.cmd == "stats":
        root = os.path.abspath(args.root_pos if args.root_pos else args.root)
    else:
        root = os.path.abspath(args.root)
    entries = load(root)
    if entries is None:
        return 2
    if args.cmd == "stats":
        stats(entries)
        return 0
    if args.top < 0:
        sys.stderr.write("[rule_router] FAIL: --top 须 ≥ 0\n")
        return 2
    threshold = args.threshold
    if threshold is not None and not (_math.isfinite(threshold) and threshold >= 0):
        sys.stderr.write("[rule_router] FAIL: --threshold 须为有限非负数（nan/inf 拒绝，防绕过阈值门）\n")
        return 2
    jurisdiction = args.jurisdiction.strip().lower() if args.jurisdiction else None
    if jurisdiction is not None and not jurisdiction:
        sys.stderr.write("[rule_router] FAIL: --jurisdiction 空值\n")
        return 2
    query = " ".join(args.query).strip()
    if not query:
        sys.stderr.write("[rule_router] FAIL: match 无查询词（flag 值不再计入查询，只拼位置参数）\n")
        return 3
    return match(entries, query, top=args.top, explain=args.explain, threshold=threshold,
                 root=root, jurisdiction=jurisdiction)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
