#!/usr/bin/env python3
"""规则路由（rule_router，12-13 触发层，三仓同步）。

问题（12-13 审查实测）：全库 418 条规则、272 条在 02 层，但 frontmatter 的 `triggers` 字段
只有 7% 的文件填了——**规则存在，却没有把「当前任务」和「那条规则」连起来的东西**。
开机检索全靠人记和关键词运气，等于库是「装得下、拿不出」。

本工具做最小可用的事：**给一个任务描述，返回最该先读的那几条规则**。
不建库、不落盘、不引模型——直接读 rule_ledger.json（派生物），内存打分，毫秒级。

打分口径（与 kb_index 同族，避免造第二套检索语义）：
  1. 文本切词：CJK 连续段 → 相邻二字 bigram（单字段保留单字）；ASCII → 小写词元（去停用词）。
  2. 分数 = 命中词数 / min(查询词数, 8)，再乘 idf 修正（在 >30% 规则里都出现的词降权，
     即「规则通用词」如「判据」「证据」不该把一切都捞回来）。
  3. 排序：分数降序，同分按规则字数升序（短规则=更专指）。
  无状态、无缓存：rule_ledger.json 变了就是新结果。

用法：
  python3 rule_router.py match "手机存储里出现删不掉的文件" [--top 5] [--root <仓根>]
  python3 rule_router.py match "..." --explain      # 打印每条命中的词
  python3 rule_router.py stats                      # 台账规模 / 词表规模
规则：退出码 0 = 有命中；3 = 零命中（提示换关键词）；2 = 环境错（fail-closed）。
"""
import json, math, os, re, sys

argv = sys.argv[1:]
if not argv or argv[0] in ("-h", "--help"):
    sys.stderr.write(__doc__)
    sys.exit(2)
CMD = argv[0]
ROOT = os.getcwd()
TOP = 5
EXPLAIN = "--explain" in argv
if "--root" in argv:
    ROOT = os.path.abspath(argv[argv.index("--root") + 1])
if "--top" in argv:
    TOP = int(argv[argv.index("--top") + 1])
QUERY = " ".join(a for i, a in enumerate(argv[1:], 1)
                 if not a.startswith("--") and
                 (i < 2 or argv[i - 1] not in ("--root", "--top")))

LEDGER = os.path.join(ROOT, "rule_ledger.json")
if not os.path.exists(LEDGER):
    sys.stderr.write(f"[rule_router] FAIL-CLOSED: 缺 {LEDGER}，先跑 rule_ledger.py <仓根>\n")
    sys.exit(2)
try:
    DATA = json.load(open(LEDGER, encoding="utf-8"))
except Exception as e:
    sys.stderr.write(f"[rule_router] FAIL-CLOSED: 台账不可解析: {e}\n")
    sys.exit(2)
ENTRIES = DATA.get("entries") or []

# 12-13：把 06 案例也纳入路由面。规则讲「该怎么做」，案例讲「我这样干坏过」——
# 后者对「我现在遇到的情况」匹配度更高（trigger 信号最强的就是案例标题与摘要）。
CASE_DIR = os.path.join(ROOT, "06-案例沉淀")
if os.path.isdir(CASE_DIR):
    for d, _ds, fs in os.walk(CASE_DIR):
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
            ENTRY_CASES = True
            ENTRIES.append({"id": "06-" + f[:-3], "layer": "06",
                            "file": os.path.relpath(p, ROOT), "no": "§案例",
                            "title": f[:-3], "bytes": len(body),
                            "text": body[:600], "case_kind": (kind.group(1) if kind else "?")})
if not ENTRIES:
    sys.stderr.write(f"[rule_router] FAIL-CLOSED: 台账 0 条: {LEDGER}\n")
    sys.exit(2)

# 规则里的通用词（判据类词汇），只作降权用；不设白名单黑名单之外的硬过滤
GENERIC = set("""判据 证据 规则 条件 结论 检查 记录 对象 方法 数据 结果 情况 问题 时间 文件 内容 需要
必须 不得 应当 可以 以及 这个 那个 一个 一条 一条条 一条的""".split())

RE_CJK = re.compile(r"[\u3400-\u9fff]+")
RE_ASCII = re.compile(r"[A-Za-z][A-Za-z0-9_\-\.]{1,}")

def tokens(text):
    out = []
    for run in RE_CJK.findall(text):
        if len(run) == 1:
            out.append(run)
        else:
            out += [run[i:i + 2] for i in range(len(run) - 1)]
    out += [w.lower() for w in RE_ASCII.findall(text)]
    return out

def index_entry(e):
    """三面加权：文件名（最强，专指）=2.0 / 规则标题=1.5 / 正文=1.0。"""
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

def stats():
    idx = [index_entry(e) for e in ENTRIES]
    vocab = set()
    for ix in idx:
        vocab |= all_words(ix)
    df = {}
    for ix in idx:
        for t in all_words(ix):
            df[t] = df.get(t, 0) + 1
    n = len(ENTRIES)
    print(f"units={n} vocab={len(vocab)} 平均词数={sum(len(all_words(ix)) for ix in idx)//max(1,n)}")
    print(f"通用词(>30% 规则出现)={sum(1 for t,c in df.items() if c > n*0.3)}")
    by_layer = {}
    for e in ENTRIES:
        by_layer[e.get("layer", "?")] = by_layer.get(e.get("layer", "?"), 0) + 1
    print("分层:", by_layer)
    return 0

def match(q):
    qt = set(tokens(q)) - GENERIC
    if not qt:
        sys.stderr.write("[rule_router] 查询里没有可检索词\n")
        return 3
    idx = [index_entry(e) for e in ENTRIES]
    n = len(ENTRIES)
    df = {}
    for ix in idx:
        for t in qt & all_words(ix):
            df[t] = df.get(t, 0) + 1
    # 去掉「在 >5% 规则里都出现」的泛词（出现/文件/内容 一类），它们是命中噪音不是信号；
    # 全被滤掉时退化为保留最稀有的 8 个，保证总有可用查询面。
    cap = max(5, int(0.05 * n))
    keep = {t for t in qt if df.get(t, 0) <= cap}
    if not keep:
        keep = set(sorted(qt, key=lambda t: df.get(t, 0))[:8])
    qt = keep
    scored = []
    for e, ix in zip(ENTRIES, idx):
        hits = {}
        for field, w in (("file", 2.5), ("title", 1.8), ("text", 0.6)):
            for t in qt & ix[field]:
                hits[t] = max(hits.get(t, 0), w)
        if not hits:
            continue
        idf = sum(w * math.log(1 + n / (1 + df.get(t, 1))) for t, w in hits.items())
        # 正文独占命中（文件名与标题都没中）= 弱证据，降档：中文 bigram 在长正文里
        # 撞词的概率很高（"出现""文件"这类），不降档会让无关规则挤占前排（12-13 实测）
        if not (qt & (ix["file"] | ix["title"])):
            idf *= 0.45
        # 长度归一：长规则天然更容易命中，压掉长度优势（0.4 系数=实测调参，非理论值）
        norm_ = 1 + 0.4 * math.log10(1 + len(ix["text"]) / 20)
        scored.append((idf / norm_, len(ix["text"]), e, sorted(hits)))
    scored.sort(key=lambda x: (-x[0], x[1]))
    if not scored:
        print(f"[rule_router] 0 命中（查询词 {sorted(qt)[:10]}）——换症状词再试")
        return 3
    print(f"[rule_router] 查询「{q}」→ {len(scored)} 条候选，前 {min(TOP, len(scored))}：")
    for score, _l, e, hit in scored[:TOP]:
        print(f"\n  [{score:.2f}] {e['id']}  ({e.get('bytes','?')} 字)")
        print(f"        {e.get('title','')[:80]}")
        print(f"        文件: {e.get('file')}")
        if EXPLAIN:
            print(f"        命中词: {' '.join(hit[:12])}")
    return 0

if CMD == "stats":
    sys.exit(stats())
if CMD == "match":
    sys.exit(match(QUERY))
sys.stderr.write(__doc__)
sys.exit(2)
