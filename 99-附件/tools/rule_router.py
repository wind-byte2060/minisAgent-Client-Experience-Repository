#!/usr/bin/env python3
"""规则路由（rule_router，12-13 触发层，三仓同步；12-14 v2：阈值门 + 功能词滤除）。

问题（12-13 审查实测）：全库 418 条规则、272 条在 02 层，但 frontmatter 的 `triggers` 字段
只有 7% 的文件填了——**规则存在，却没有把「当前任务」和「那条规则」连起来的东西**。
开机检索全靠人记和关键词运气，等于库是「装得下、拿不出」。

本工具做最小可用的事：**给一个任务描述，返回最该先读的那几条规则**。
不建库、不落盘、不引模型——直接读 rule_ledger.json（派生物），内存打分，毫秒级。

打分口径（与 kb_index 同族，避免造第二套检索语义）：
  1. 文本切词：CJK 连续段 → 相邻二字 bigram（单字段保留单字）+ ASCII 小写词元。
     半边是虚词/人称的 bigram（的开/了但/机我 一类）索引与查询两面都不收；
     查询面另滤功能词 bigram（怎么/什么/如何/推荐/介绍/帮我…）——它们不承载症状。
  2. idf = log(1 + n/(1+df))；在 >5% 规则里都出现的泛词直接滤掉（全滤空时退化保留最稀有 8 个）。
  3. 命中词相乘：sum(idf) × 不同命中词数 ÷ 长度归一 (1 + log10(1+内容长/8))；
     正文独占命中（文件名与标题都没中）= 弱证据 ×0.45。
     单撞一个稀有 bigram 只有 ~1 分；多词共证才上 6~50 分。
  4. 排序：分数降序，同分按规则字数升序（短规则=更专指）。

阈值门（12-14 v2；GLOBAL §6 契约里那条「exit 3 零命中」原先没有实现、是死文）：
  top-1 分数 < THRESHOLD（默认 1.0；--threshold 可改）→ 判「零命中」：exit 3，不列候选。
  阈值口径 = 「最高无关峰之上的安全带」：12-14 在 540 单元真实库上取分布——
  36 条无关句 top-1 max 1.91（p50 = 0），其中 ≥1.0 的 3 条（英文名/列表排序/英文语法）
  都是单 bigram 稀词撞词；45 条真实排障句 top-1 median 2.87，20/25 过 1.0 线。
  分数随库规模漂移：库大改后重取分布再定阈值。

用法：
  python3 rule_router.py match "手机存储里出现删不掉的文件" [--top 5] [--root <仓根>]
  python3 rule_router.py match "..." --explain            # 打印每条命中的词
  python3 rule_router.py match "..." --threshold 0.5      # 调阈值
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
# 规则里的通用词（判据类词汇），只作降权用；不设白名单黑名单之外的硬过滤
GENERIC = set("""判据 证据 规则 条件 结论 检查 记录 对象 方法 数据 结果 情况 问题 时间 文件 内容 需要
必须 不得 应当 可以 以及 这个 那个 一个 一条 一条条 一条的""".split())
# 半边是虚词/人称的 bigram（的开/了但/机我 一类）不承载症状
HALF_LEFT = set("的 了 但 是 在 里 后 把 被 就 也 都 又 很 更 还 和 与 及 或 而 且 之 其 这 那 你 我 他 她 它 们 吗 呢 吧 "
                "啊 呀 哦 哈 么 个 些 种 样 时 上 下 中 前 到 得 地 着 过 给 让 从 向 往 于 为 以 因 所 若 则 即 非 不 没 "
                "无 有 会 要 能 可 该 应 须 必 只 仅 才 刚 已 曾 将".split())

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


def index_entry(e):
    """三面加权：文件名（最强，专指）=2.5 / 规则标题=1.8 / 正文=0.6。"""
    base = os.path.splitext(os.path.basename(e.get("file", "")))[0]
    return {
        "file": set(tokens(base)),
        # 标题常把「回血判例的叙述尾巴」也带进来（…20261202投毒包…回血证据里出现…），
        # 那部分是场景叙事不是规则主张，保留会把噪音塞进最强字段——切掉日期与「回血」之后的部分。
        "title": set(tokens(re.split(r"20\d{6}|回血", e.get("title", ""))[0])),
        "text": set(tokens(e.get("text", ""))),
    }


def all_words(ix):
    return ix["file"] | ix["title"] | ix["text"]


def load(root):
    """读台账 + 06 案例摘要并入路由面。环境错返回 None（调用方 fail-closed）。"""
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
    # 12-13：把 06 案例也纳入路由面。规则讲「该怎么做」，案例讲「我这样干坏过」——
    # 后者对「我现在遇到的情况」匹配度更高（trigger 信号最强的就是案例标题与摘要）。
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
                m = re.search(r"^##\s*摘要\s*$(.*?)(?=^##\s)", t, re.M | re.S)
                body = (m.group(1).strip() if m else t[:800])
                kind = re.search(r"^kind:\s*(\S+)", t, re.M)
                entries.append({"id": "06-" + f[:-3], "layer": "06",
                                "file": os.path.relpath(p, root), "no": "§案例",
                                "title": f[:-3], "bytes": len(body),
                                "text": body[:600], "case_kind": (kind.group(1) if kind else "?")})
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
    return 0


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
    # 去掉「在 >5% 规则里都出现」的泛词，它们是命中噪音不是信号；
    # 全被滤掉时退化为保留最稀有的 8 个，保证总有可用查询面。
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
        # 正文独占命中（文件名与标题都没中）= 弱证据，降档
        tight = bool(qt & (ix["file"] | ix["title"]))
        if not tight:
            idf *= 0.45
        # 多词共证相乘 + 长度归一（12-14 v2）：单撞词 ~1 分，多词共证上 6~50 分
        content = len(e.get("text", "")) + len(e.get("title", ""))
        norm_ = 1 + math.log10(1 + content / 8)
        scored.append((idf * len(hits) / norm_, len(ix["text"]), e, sorted(hits), tight))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return scored, qt


def match(entries, q, top=5, explain=False, threshold=None):
    th = THRESHOLD if threshold is None else threshold
    scored, qt = score_all(entries, q)
    if not scored:
        print(f"[rule_router] 0 命中（查询词 {sorted(qt)[:10]}）——换症状词再试")
        return 3
    best = scored[0][0]
    if best < th:
        print(f"[rule_router] 零命中：top-1 分数 {best:.2f} < 阈值 {th:g}（查询词 {sorted(qt)[:10]}）"
              f"——路由面没有与这条描述对得上的规则，换规则里的词面再试；要强看可加 --threshold {max(0.0, best - 0.01):.2f}")
        return 3
    shown = scored[:top] if top > 0 else scored
    print(f"[rule_router] 查询「{q}」→ {len(scored)} 条候选，前 {len(shown)}（阈值 {th:g}）：")
    for score, _l, e, hit, tight in shown:
        flag = "" if score >= th else "  （阈值下·仅参考）"
        print(f"\n  [{score:.2f}] {e['id']}  ({e.get('bytes','?')} 字){flag}")
        print(f"        {e.get('title','')[:80]}")
        print(f"        文件: {e.get('file')}")
        if explain:
            print(f"        命中词: {' '.join(hit[:12])}" + ("" if tight else "  （正文独占·弱证据）"))
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        sys.stderr.write(__doc__)
        return 2
    cmd = argv[0]
    root = os.getcwd()
    top = 5
    explain = "--explain" in argv
    threshold = None
    if "--root" in argv:
        root = os.path.abspath(argv[argv.index("--root") + 1])
    if "--top" in argv:
        top = int(argv[argv.index("--top") + 1])
    if "--threshold" in argv:
        threshold = float(argv[argv.index("--threshold") + 1])
    query = " ".join(a for i, a in enumerate(argv[1:], 1)
                     if not a.startswith("--") and
                     (i < 2 or argv[i - 1] not in ("--root", "--top", "--threshold")))
    entries = load(root)
    if entries is None:
        return 2
    if cmd == "stats":
        return stats(entries)
    if cmd == "match":
        return match(entries, query, top=top, explain=explain, threshold=threshold)
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
