#!/usr/bin/env python3
"""三仓工具同步（canonical = 本仓 99-附件/tools，12-13 架构审查批）。

背景：三仓「同构」此前靠人工 cp，实测已漂移——kb_index.py minis 版含 body-self probe 修正、
姊妹仓仍是旧判据（假红）；libmeta_build.py 姊妹仓少 templates 作用域；WorkBuddy 仓无 libmeta_build。
没有校验的同构 = 口号，故把「一键校对 + 一键部署」做成工具。

口径（与 维护纪律 §9 跨仓移植纪律一致）：工具可共用**算法**，参数须本地化——
故本工具只同步 .py 源文件，不碰各仓条文/索引；部署后仍须在各仓实跑一次自检（fail-closed 会在错根时报 exit 2）。

用法：
  python3 sync_tools.py --check                    # 校对：逐仓逐工具 sha256 比对，漂移 exit 1
  python3 sync_tools.py --deploy --to <仓根> [...]  # 部署：canonical → 目标仓（先 --check 报告，再逐件复制）
  python3 sync_tools.py --deploy --to all --dry-run # 部署到 /var/minis/mounts 下全部经验仓，只打印
选项：--mounts <dir> 挂载根（默认 /var/minis/mounts）；--quiet
  12-16 外部审计批 P2-J：--deploy 默认 dry-run（差异清单不写盘），加 --apply-deploy 才真部署；
  真部署时：目标件本地改过先备份 .sync-bak（首份保留）→ 临时文件原子写 → 逐件 sha 复核，
  不符即从 .sync-bak 回滚并 exit 1。三仓协同判定面：canonical 仍是唯一算法源，保护只防本地漂移误覆盖。
"""
import hashlib, os, shutil, sys

CANON_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS_REL = "99-附件/tools"
MOUNTS = "/var/minis/mounts"
CHECK = "--check" in sys.argv
DEPLOY = "--deploy" in sys.argv
DRY = "--dry-run" in sys.argv
QUIET = "--quiet" in sys.argv
TO = []
i = 0
while i < len(sys.argv):
    a = sys.argv[i]
    if a == "--to":
        i += 1
        while i < len(sys.argv) and not sys.argv[i].startswith("--"):
            TO.append(sys.argv[i]); i += 1
        continue
    if a == "--mounts":
        i += 1; MOUNTS = sys.argv[i]
    i += 1

if not (CHECK or DEPLOY):
    sys.stderr.write(__doc__)
    sys.exit(2)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


canon_dir = os.path.join(CANON_ROOT, TOOLS_REL)
if not os.path.isdir(canon_dir):
    sys.stderr.write(f"[sync_tools] FAIL-CLOSED: canonical 工具目录不存在: {canon_dir}\n")
    sys.exit(2)
# 仅本仓自用的工具（可视化出图，姊妹仓无 graph 资产面）→ 不同步、不算漂移
CANON_ONLY = {"generate_graph.py"}

def collect(dirpath):
    """canonical 清单元数据：顶层 .py/.sh + tests/*.py（12-13 缺口批：总闸与自测集须能部署）。"""
    out = {}
    for f in sorted(os.listdir(dirpath)):
        p = os.path.join(dirpath, f)
        if os.path.isfile(p) and (f.endswith(".py") or f.endswith(".sh")) and f not in CANON_ONLY:
            out[f] = sha(p)
    tdir = os.path.join(dirpath, "tests")
    if os.path.isdir(tdir):
        for f in sorted(os.listdir(tdir)):
            if f.endswith(".py"):
                out["tests/" + f] = sha(os.path.join(tdir, f))
    return out

canon = collect(canon_dir)
if not canon:
    sys.stderr.write(f"[sync_tools] FAIL-CLOSED: canonical 工具目录无 .py: {canon_dir}\n")
    sys.exit(2)


def discover():
    repos = []
    if os.path.isdir(MOUNTS):
        for name in sorted(os.listdir(MOUNTS)):
            p = os.path.join(MOUNTS, name)
            if os.path.isdir(os.path.join(p, TOOLS_REL)) and os.path.isdir(os.path.join(p, ".git")):
                repos.append(p)
    return repos


targets = []
if DEPLOY:
    if not TO:
        sys.stderr.write("[sync_tools] --deploy 需 --to <仓根|all>\n")
        sys.exit(2)
    for t in TO:
        if t == "all":
            targets.extend(discover())
        else:
            p = os.path.abspath(t)
            if not os.path.isdir(os.path.join(p, TOOLS_REL)):
                sys.stderr.write(f"[sync_tools] FAIL-CLOSED: 目标仓无 {TOOLS_REL}: {p}\n")
                sys.exit(2)
            targets.append(p)

print(f"[sync_tools] canonical = {CANON_ROOT}（{len(canon)} 个工具）")
repos = discover()
drift_total = 0
for repo in repos:
    d = os.path.join(repo, TOOLS_REL)
    rows = []
    for f, h in canon.items():
        tp = os.path.join(d, f)
        if not os.path.exists(tp):
            rows.append((f, "MISSING", "-", h)); drift_total += 1
        else:
            th = sha(tp)
            if th != h:
                rows.append((f, "DRIFT", th, h)); drift_total += 1
    tag = "OK" if not rows else f"漂移 {len(rows)}"
    if not QUIET:
        print(f"  - {os.path.basename(repo)} : {tag}")
    for f, st, th, h in rows:
        print(f"      {st:8} {f}  本地={th} canonical={h}")
    extra = [f for f in sorted(os.listdir(d)) if f.endswith(".py") and f not in canon and f not in CANON_ONLY]
    for f in extra:
        print(f"      EXTRA    {f}（目标仓独有，不在 canonical 清单）")

if DEPLOY:
    # 12-16 外部审计批 P2-J 部署保护（三仓协同判定面，不破坏 canonical 单向同源性）：
    #   ① 差异清单先行：DRY 态 = 全量 dry-run，逐件打印；--apply-deploy 才真写
    #   ② 本地修改保护：目标件 sha 与 canonical 不同 且 不同於两仓公共同祖（若可判定）
    #      简化口径=目标件存在且 sha≠canonical → 先备份 .sync-bak（首次），再覆盖；
    #      覆盖后逐件复算 sha 闭环，不符即 exit 1（旧版已有，保留）
    #   ③ 原子写：临时文件 + os.replace（半截拷不落在目标路径上）
    APPLY = "--apply-deploy" in sys.argv
    for repo in dict.fromkeys(targets):
        d = os.path.join(repo, TOOLS_REL)
        if os.path.abspath(repo) == os.path.abspath(CANON_ROOT):
            print(f"  = 跳过 canonical 自身: {repo}")
            continue
        for f, h in canon.items():
            tp = os.path.join(d, f)
            cur = sha(tp) if os.path.exists(tp) else "-"
            if cur == h:
                continue
            if not APPLY:
                print(f"  DRY  部署 {f} → {repo}（{cur} → {h}）（加 --apply-deploy 才真写）")
                continue
            print(f"  部署 {f} → {repo}（{cur} → {h}）")
            os.makedirs(os.path.dirname(tp), exist_ok=True)
            # 本地修改保护：目标件被本地改过（≠canonical）→ 备份最早快照（幂等，首份保留）
            if os.path.exists(tp) and cur != h and not os.path.exists(tp + ".sync-bak"):
                shutil.copyfile(tp, tp + ".sync-bak")
                print(f"    （目标件本地改过，备份 → {os.path.basename(tp) + '.sync-bak'}）")
            # 原子写：临时文件同目录 + os.replace
            import tempfile
            fd, tmp = tempfile.mkstemp(dir=os.path.dirname(tp), prefix=".synctmp.")
            try:
                with open(os.path.join(canon_dir, f), "rb") as src, os.fdopen(fd, "wb") as dst:
                    dst.write(src.read())
                os.replace(tmp, tp)
            except BaseException:
                try: os.unlink(tmp)
                except OSError: pass
                raise
            if sha(tp) != h:
                if os.path.exists(tp + ".sync-bak"):
                    sys.stderr.write(f"[sync_tools] FAIL: 部署后校验不符 {tp}，已从 .sync-bak 回滚\n")
                    shutil.copyfile(tp + ".sync-bak", tp)
                else:
                    sys.stderr.write(f"[sync_tools] FAIL: 部署后校验不符 {tp}\n")
                sys.exit(1)
    if APPLY:
        print("[sync_tools] 部署完成（--apply-deploy）；请在各仓实跑一次自检（如 near_dup_scan.py <仓根> --index-coverage）")
    else:
        print("[sync_tools] dry-run 完成：以上差异件未写盘。确认无误加 --apply-deploy 真部署；")
        print("            部署后总闸 check_all.sh 第 15 项会核三仓漂移闭环。")

sys.exit(1 if (drift_total and not DEPLOY) else 0)
