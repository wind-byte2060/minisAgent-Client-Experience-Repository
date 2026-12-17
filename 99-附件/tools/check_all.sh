#!/bin/sh
# 机检面一键总闸（12-13 P0，三仓同步）。
#
# 为什么需要它：8 个机检工具的参数各不相同（有的吃位置参数、有的吃 --root、有的要 flag），
# 分别手跑必漏跑一条 = 假绿。这个脚本把「收尾该跑的全套」固定成一条命令，统一 exit code。
#
# 用法：
#   sh 99-附件/tools/check_all.sh [vault根]          # 默认 CWD
#   sh 99-附件/tools/check_all.sh [vault根] --strict  # schema 的 WARN 也算失败
#   sh 99-附件/tools/check_all.sh [vault根] --fast    # 跳过 kb build（库大时省时间的降级档）
#
# WARN delta 面（12-14）：每次把 schema_check 的 WARN 全集（排序）存到 <根>/.check_baseline/，
# 下次只报「较上次 新增 N / 消失 M」+ 前 3 条新增内容；首跑只报「基线首建」。
# CHECK_BASELINE=off 关闭；CHECK_BASELINE=<dir> 改基线目录（测试用）。基线是本机件、不入库。
#
# 退出码：0 全绿；1 有 FAIL；2 环境/库根不可识别（fail-closed，绝不静默 0）
set -u

# 参数解析（12-16 外部审计批）：开关参数与位置参数分离——
# 旧写法 ROOT="${1:-$(pwd)}" 会把 `sh check_all.sh --strict` 的 --strict 当成根目录，
# 且 `sh check_all.sh --fast <真仓>` 会静默回落到 CWD 检查**另一个仓**（假绿路径）。
# 现口径：唯一位置参数=vault 根（缺省 CWD）；未知参数 FAIL-CLOSED exit 2，绝不回落。
ROOT_SET=0; STRICT=""; FAST=""
ROOT="$(pwd)"
for a in "$@"; do
  case "$a" in
    --strict) STRICT="--strict" ;;
    --fast)   FAST="1" ;;
    -*) echo "[check_all] FAIL-CLOSED: 未知参数 $a（合法开关只有 --strict / --fast）" >&2; exit 2 ;;
    *)  if [ "$ROOT_SET" = "1" ]; then
          echo "[check_all] FAIL-CLOSED: 位置参数（vault 根）只接受一个: 已见 '$ROOT'，又见 '$a'" >&2; exit 2
        fi
        ROOT="$a"; ROOT_SET=1 ;;
  esac
done
cd "$ROOT" || { echo "[check_all] FAIL-CLOSED: 无法进入 $ROOT"; exit 2; }

# 子进程统一超时（12-16 P1-B）：工具自测与内部子进程无超时 = 挂起就无限等。
# 单步默认 300s，CHECK_STEP_TIMEOUT 可改（秒）；timeout 不可用时降级直跑并报 WARN。
STEP_TIMEOUT="${CHECK_STEP_TIMEOUT:-300}"
have_timeout=0
command -v timeout >/dev/null 2>&1 && have_timeout=1
run_step() {  # run_step <脚本> [args...]；输出继承，退出码透传
  if [ "$have_timeout" = "1" ]; then
    timeout "$STEP_TIMEOUT" python3 "$@"
  else
    echo "[check_all] WARN: timeout 命令不可用，子进程无超时保护"
    python3 "$@"
  fi
}

TOOLS="$ROOT/99-附件/tools"
if [ ! -d "$TOOLS" ]; then
  echo "[check_all] FAIL-CLOSED: 缺工具目录 $TOOLS"; exit 2
fi
if [ ! -d "$ROOT/02-通用方法论" ] && [ ! -d "$ROOT/00-首页" ]; then
  echo "[check_all] FAIL-CLOSED: 库根不可识别（无 00-首页 / 02-通用方法论）: $ROOT"; exit 2
fi

PY=python3
FAIL=0
ROWS=""
ERR_WARN=""      # 元数据模式（schema_check）的 ERROR/WARN 行，用于 delta 面
ERR_WARN_SUM=""  # 该行汇总（ERROR=x WARN=y）

# ---- WARN 基线（12-14 delta 面）----
# 为什么：schema_check 的 WARN 是 append-only 存量（TAG-DUP-TYPE 一族占七成），
# 永远清不掉、只会随新文件涨。每次收尾在 200+ 行里人肉比对基线找「新冒出来的那条」= 真信号被稀释。
# 所以每次把 WARN 全集（排序）与逐行清单落到 .check_baseline/（gitignore、本机、不入库），
# 下次只报「新增 / 消失」；基线首建时只报总数、不报 delta。
# 环境：CHECK_BASELINE=path 可改基线目录（测试用）；CHECK_BASELINE=off 关闭 delta 面。
BASELINE_DIR="${CHECK_BASELINE:-$ROOT/.check_baseline}"
BASE_FILE="$BASELINE_DIR/schema.warn.tsv"
gap_fp() { printf '%s\n' "$ERR_WARN" | grep -v '^$' | LC_ALL=C sort | sha256sum | cut -d' ' -f1; }
FP_NEW=$(gap_fp)   # 注意：在 ERR_WARN 赋值之前为空串（12-14 首跑踩到，fp 打印成空串 sha）
DELTA=""   # 形如 "WARN 210（较上次 新增 0 / 消失 0）"

delta_report() {  # 依赖 ERR_WARN / ERR_WARN_SUM / FP_NEW / BASE_FILE / BASELINE_DIR
  [ "$BASELINE_DIR" = "off" ] && return 0
  local cur_file; cur_file=$(mktemp)
  printf '%s\n' "$ERR_WARN" | grep -v '^$' | LC_ALL=C sort > "$cur_file"
  local total; total=$(wc -l < "$cur_file" | tr -d ' ')
  if [ ! -f "$BASE_FILE" ]; then
    DELTA="基线首建（WARN $total 条，fp $(gap_fp | cut -c1-12)）——下次起只报新增"
  else
    local added removed
    added=$(LC_ALL=C comm -23 "$cur_file" "$BASE_FILE" | wc -l | tr -d ' ')
    removed=$(LC_ALL=C comm -13 "$cur_file" "$BASE_FILE" | wc -l | tr -d ' ')
    DELTA="WARN $total（较上次 新增 $added / 消失 $removed）"
    if [ "$added" != "0" ]; then
      DELTA="$DELTA；新增: $(LC_ALL=C comm -23 "$cur_file" "$BASE_FILE" | head -3 | sed 's/^\(WARN\|ERROR\) *//' | $PY -c 'import sys
for l in sys.stdin: print(l.rstrip()[:70])' | tr '\n' '|' | sed 's/|$//')"
    fi
  fi
  # 先写临时再 mv：中断时不留半截基线
  mkdir -p "$BASELINE_DIR" 2>/dev/null
  cp "$cur_file" "$BASE_FILE.tmp" && mv "$BASE_FILE.tmp" "$BASE_FILE"
  rm -f "$cur_file"
}

row() {  # $1=name $2=status $3=detail
  ROWS="$ROWS$1|$2|$3
"
  [ "$2" = "FAIL" ] && FAIL=$((FAIL+1))
}

# ---- 1. 工具自测（回归测试集：三缺陷固定负例）----
# CHECK_IN_TESTS=1（测试集自己跑嵌套 check_all 时设）：跳过工具自测——防「测试套里的 check_all 再跑测试套」递归
if [ -n "${CHECK_IN_TESTS:-}" ]; then
  row "工具自测" SKIP "CHECK_IN_TESTS=1（嵌套）"
elif [ -f "$TOOLS/tests/run_tests.py" ]; then
  OUT=$(run_step "$TOOLS/tests/run_tests.py" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then row "工具自测" PASS "$(echo "$OUT" | grep -c PASS) 项断言"; else
    row "工具自测" FAIL "$(echo "$OUT" | grep FAIL | head -3 | tr '\n' ';')"; fi
else
  row "工具自测" FAIL "缺 tests/run_tests.py"
fi

# ---- 2. 草稿禁推门禁（条文层须 0 命中）----
OUT=$(run_step "$TOOLS/gate_scan.py" "$ROOT" 2>&1); RC=$?
HIT=$(echo "$OUT" | sed -n 's/.*条文层总命中: *\([0-9]*\).*/\1/p' | tail -1)
[ -z "$HIT" ] && HIT="?"
if [ $RC -ne 0 ]; then row "草稿禁推" FAIL "exit=$RC"
elif [ "$HIT" = "0" ]; then row "草稿禁推" PASS "条文层 0 命中"
else row "草稿禁推" FAIL "条文层 $HIT 命中"; fi

# ---- 3. 元数据模式 ----
if [ -f "$TOOLS/schema_check.py" ]; then
  OUT=$(run_step "$TOOLS/schema_check.py" "$ROOT" $STRICT 2>&1); RC=$?
  ERR_WARN=$(echo "$OUT" | grep -E '^(WARN|ERROR) ')
  ERR_WARN_SUM=$(echo "$OUT" | tail -1 | sed 's/.*ERROR=/ERROR=/')
  if [ $RC -eq 0 ]; then row "元数据模式" PASS "$ERR_WARN_SUM"; else row "元数据模式" FAIL "$ERR_WARN_SUM"; fi
else
  row "元数据模式" FAIL "缺 schema_check.py"
fi

# ---- 4. 索引健康（宽行 + 双写双链）----
OUT=$(run_step "$TOOLS/near_dup_scan.py" "$ROOT" --index-health 2>&1); RC=$?
WIDE=$(echo "$OUT" | grep -c '^REVIEW-WIDE')
DUP=$(echo "$OUT" | grep -c '^BROKEN-DUPLINK')
RL=$(echo "$OUT" | grep -c '^REVIEW-LINK')
if [ $RC -ne 0 ]; then row "索引健康" FAIL "exit=$RC"
elif [ "$WIDE" = "0" ] && [ "$DUP" = "0" ]; then row "索引健康" PASS "宽行0 双写0（REVIEW-LINK $RL 人工裁）"
else row "索引健康" FAIL "宽行 $WIDE / 双写 $DUP（REVIEW-LINK $RL）"; fi

# ---- 5. 索引覆盖 ----
OUT=$(run_step "$TOOLS/near_dup_scan.py" "$ROOT" --index-coverage 2>&1); RC=$?
if [ $RC -eq 0 ]; then row "索引覆盖" PASS "$(echo "$OUT" | tail -1)"; else
  row "索引覆盖" FAIL "$(echo "$OUT" | grep '^MISSING-INDEX' | head -3 | tr '\n' ';')"; fi

# ---- 6. 同题近重复（只作趋势，人不判不阻断则记超时提示）----
OUT=$(run_step "$TOOLS/near_dup_scan.py" "$ROOT" 2>&1); RC=$?
SUS=$(echo "$OUT" | sed -n 's/^suspect pairs: *\([0-9]*\).*/\1/p' | tail -1)
[ -z "$SUS" ] && SUS="?"
if [ $RC -ne 0 ]; then row "近重复" FAIL "exit=$RC"
elif [ "$SUS" = "0" ]; then row "近重复" PASS "suspect 0"
else row "近重复" FAIL "suspect $SUS"; fi

# ---- 7. 规则台账（重号 / 越界引用 / 孤儿引用）----
OUT=$(run_step "$TOOLS/rule_ledger.py" "$ROOT" 2>&1); RC=$?
UNITS=$(echo "$OUT" | sed -n 's/.*台账 \([0-9]*\) 条.*/\1/p' | tail -1)
BAD=$(echo "$OUT" | grep -cE '^(DUP-NO|REF-OOB|ORPHAN-REF)')
AMB=$(echo "$OUT" | grep -cE '^AMBIG-REF')
if [ $RC -ne 0 ]; then row "规则台账" FAIL "exit=$RC"
elif [ "$BAD" = "0" ]; then row "规则台账" PASS "$UNITS 条（AMBIG $AMB 人工核）"
else row "规则台账" FAIL "$BAD 处缺陷"; fi

# ---- 8. 元数据缓存重建 ----
if [ -f "$TOOLS/libmeta_build.py" ]; then
  OUT=$(run_step "$TOOLS/libmeta_build.py" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then row "libmeta 重建" PASS "ok"; else row "libmeta 重建" FAIL "$(echo "$OUT" | tail -2 | tr '\n' ';')"; fi
else
  row "libmeta 重建" FAIL "缺 libmeta_build.py"
fi

# ---- 9. 双链可解析 + YAML 合法（铁律层不变量 2 的执法，取自 libmeta stats）----
if [ -f "$ROOT/libmeta.json" ]; then
  STATS=$($PY -c "import json,sys;d=json.load(open(sys.argv[1]));s=d.get('stats',{});print(s.get('broken_links','?'),len(s.get('yaml_error_files') or []))" "$ROOT/libmeta.json" 2>&1)
  BL=$(echo "$STATS" | cut -d' ' -f1); YE=$(echo "$STATS" | cut -d' ' -f2)
  if [ "$BL" = "0" ] && [ "$YE" = "0" ]; then row "双链/YAML" PASS "断链 0 / YAML 错 0"
  else row "双链/YAML" FAIL "断链 $BL / YAML 错 $YE"; fi
else
  row "双链/YAML" FAIL "libmeta.json 未生成"
fi

# ---- 10. 检索面 build（可降级）----
if [ -f "$TOOLS/kb_index.py" ]; then
  if [ -n "$FAST" ]; then row "检索面" SKIP "--fast"
  else
    OUT=$(run_step "$TOOLS/kb_index.py" build "$ROOT" 2>&1); RC=$?
    if [ $RC -eq 0 ]; then row "检索面" PASS "build 自检过"; else
      row "检索面" FAIL "$(echo "$OUT" | tail -1)"; fi
  fi
fi

# ---- 11. 幽灵壳（顶层未跟踪空壳）----
if [ -f "$TOOLS/ghost_shell_sweep.py" ]; then
  OUT=$(run_step "$TOOLS/ghost_shell_sweep.py" "$ROOT" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then row "幽灵壳" PASS "无空壳"
  else row "幽灵壳" FAIL "$(echo "$OUT" | grep -E 'CLEAN|REVIEW|NESTED|FAIL' | head -3 | tr '\n' ';')"; fi
fi

# ---- 12. 规则路由（触发层：任务描述能否落到规则上）----
if [ -f "$TOOLS/rule_router.py" ] && [ -f "$ROOT/rule_ledger.json" ]; then
  RS=$(run_step "$TOOLS/rule_router.py" stats "$ROOT" 2>/dev/null || run_step "$TOOLS/rule_router.py" stats 2>&1)
  if echo "$RS" | grep -q '^units='; then
    row "规则路由" PASS "$(echo "$RS" | head -1 | cut -c1-46)"
  else row "规则路由" FAIL "stats 失败"; fi
else
  row "规则路由" SKIP "未建台账或工具缺失"
fi

# ---- 13. 违规反馈（规则命中率：哪几条立了等于没立）----
if [ -f "$TOOLS/violation_stats.py" ]; then
  VOUT=$(run_step "$TOOLS/violation_stats.py" --root "$ROOT" 2>&1); RC=$?
  VSUM=$(echo "$VOUT" | head -1 | sed 's/\[violation_stats\] //')
  if [ $RC -ne 0 ]; then row "违规反馈" FAIL "存在 BAD-REF（规则 id 失联）"
  else row "违规反馈" PASS "$VSUM"; fi
fi

# ---- 14. 断层扫描（结构不连续性：编号缺号/锚点越界/索引双向/案例计数；D 类日期断档为 INFO 不判定）----
if [ -f "$TOOLS/gap_scan.py" ]; then
  GOUT=$(run_step "$TOOLS/gap_scan.py" "$ROOT" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then
    row "断层扫描" PASS "无阻断断层（A/B/C/E 全清，D 类日期断档仅 INFO）"
  else
    row "断层扫描" FAIL "$(echo "$GOUT" | rg '^\[' | head -3 | tr '\n' ';')"
  fi
fi

# ---- 15. 三仓工具同步（仅 canonical 仓跑）----
if [ -f "$TOOLS/generate_graph.py" ] && [ -f "$TOOLS/sync_tools.py" ]; then
  OUT=$(run_step "$TOOLS/sync_tools.py" --check --quiet 2>&1); RC=$?
  if [ $RC -eq 0 ]; then row "三仓同步" PASS "canonical 无漂移"
  else row "三仓同步" FAIL "$(echo "$OUT" | head -3 | tr '\n' ';')"; fi
fi

# ---- 16. 偏见面度量（bias_scan，12-15 偏见审查批；度量不判定，只测结构不裁内容）----
if [ -f "$TOOLS/bias_scan.py" ]; then
  BOUT=$(run_step "$TOOLS/bias_scan.py" "$ROOT" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then
    BINFO=$(echo "$BOUT" | rg '^[ \t]*[A-E] ' | tr '\n' '；')
    row "偏见面度量" PASS "$BINFO（度量面，非判定项）"
  else
    row "偏见面度量" FAIL "$(echo "$BOUT" | head -3 | tr '\n' ';')"
  fi
fi

# ---- 17. 反例新鲜度（counterexamples 报告面；12-15 自动化批加。判定=新鲜度，写动作由 agent 跑 --apply 承接）----
if [ -f "$TOOLS/counterexamples.py" ]; then
  COUT=$(run_step "$TOOLS/counterexamples.py" "$ROOT" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then
    PENDING=$(echo "$COUT" | rg -c '\[待注块\]' || true)
    if [ "${PENDING:-0}" -gt 0 ]; then
      row "反例新鲜度" FAIL "$PENDING 件占位面有待注候选（agent 跑 counterexamples.py <仓根> --apply 注块后复跑）"
    else
      row "反例新鲜度" PASS "候选面全已注块（--apply 产物新鲜；S1/S2 零候选件=诚实面不注块）"
    fi
  else
    row "反例新鲜度" FAIL "$(echo "$COUT" | head -3 | tr '\n' ';')"
  fi
fi

# ---- 18. trash 删除面识别（12-16 遗令解决批；运行环境自测 #3 判例=识别+对账面）----
# 挂载层文件系统审计把工具原子替换（os.replace）/ SQLite journal 清理误报为「MOVED TO THE TRASH」
# （判例=06《挂载层trash提示误报原子替换误删信号核验面》）。本项=识别+双通道对账，trash 条目按原始位置实况分四族：
#   A 原子替换族（原址仍在=审计假阳性，只计数不 restore）
#   B 悬置删除族（git 跟踪 + 原址没了 + 未暂存删除=真删除面，FAIL）
#   C 预期消失族（未跟踪 / journal·临时文件等生成物，INFO）
#   D 已暂存删除族（staged 删除待 commit，INFO）
# 截断面 fail-closed（12-16 遗令批实测补强）：trash list 概览每批只回 5 条 entries（more_entries 截断），
# 悬置删除若落在截断区=漏判假绿——凡截断批必 `trash list --batch <id>` 补全；补不到=覆盖不全 FAIL（宁可红不可假绿）。
# trash 通道不可用（CLI 缺失 / offload 服务未起 exit 69 / 非 JSON）→ SKIP（可用性面不硬 FAIL，运行环境自测 #7）。
# TRASH_BIN（12-16 遗令批注入点）：默认取系统 trash；测试可指向绝对路径假实现（pRoot 下 PATH 注入不保真，
# 直执行绝对路径才可靠——见 06《挂载层trash提示误报原子替换误删信号核验面》同批测试判例）。
TRASH_BIN="${TRASH_BIN:-trash}"
if command -v "$TRASH_BIN" >/dev/null 2>&1 || [ -x "$TRASH_BIN" ]; then
  TFOUT=$($PY - "$ROOT" "$TRASH_BIN" <<'TFPY'
import json, os, re, subprocess, sys
root = os.path.abspath(sys.argv[1])
BIN = sys.argv[2] if len(sys.argv) > 2 else "trash"
def gitrun(*a):
    try:
        p = subprocess.run(["git", "-C", root] + list(a), capture_output=True, timeout=60)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else ""
    except Exception:
        return ""
def trash_call(*args):
    try:
        r = subprocess.run([BIN] + list(args), capture_output=True, text=True, timeout=10)
    except Exception as e:
        return None, "exc %s" % type(e).__name__
    if r.returncode != 0:
        return None, "exit %d %s" % (r.returncode, (r.stderr or r.stdout or "").strip()[:60].replace("\n", " "))
    return r.stdout, None
z = "\0"
tracked = set(filter(None, gitrun("ls-files", "-z").split(z)))
staged_del = set(filter(None, gitrun("diff", "--cached", "--name-only", "--diff-filter=D", "-z").split(z)))
out0, err0 = trash_call("list")
if out0 is None:
    print("TRASHSKIP trash 通道不可用（%s；真删除面暂由 git status/三仓同步兜底，通道恢复后复跑本项）" % err0); sys.exit(0)
try:
    data = json.loads(out0 or "{}")
except Exception:
    print("TRASHSKIP trash list 输出非 JSON（通道异常，同上不判定）"); sys.exit(0)
batches = (data.get("data") or {}).get("batches") or []
def local(b):
    f = b.get("folder") or ""
    return f == root or f.startswith(root + os.sep)
mine = [b for b in batches if local(b)]
paths, partial = [], []
for b in mine:
    bid = str(b.get("batch") or "")
    ents = b.get("entries") or []
    trunc = int(b.get("more_entries") or 0) > 0 or len(ents) < int(b.get("items") or 0)
    if trunc:
        o1, err1 = trash_call("list", "--batch", bid)
        got = []
        if o1 is not None:
            got = [m for m in re.findall(r'"path"\s*:\s*"((?:[^"\\]|\\.)*)"', o1) ]
            got = [json.loads('"%s"' % p) for p in got]  # unescape
        if not got:
            partial.append(bid or "?")  # 补全失败 → 覆盖不全
            print("TRASHPART 批 %s 补全失败（%s），覆盖不全 fail-closed" % (bid, err1))
        else:
            paths.extend(got)
    else:
        paths.extend((e.get("path") or "").replace("\\", "") for e in ents)
A = B = C = D = 0; bl, cl, dl = [], [], []
for p in set(paths):
    if not (p == root or p.startswith(root + os.sep)):
        continue
    rel = os.path.relpath(p, root)
    if os.path.exists(p):
        A += 1
    elif rel in tracked:
        if rel in staged_del:
            D += 1; dl.append(rel)
        else:
            B += 1; bl.append(rel)
    else:
        C += 1; cl.append(rel)
print("TRASHFACE A=%d B=%d C=%d D=%d（本仓 batches %d，entries 去重后 %d）" % (A, B, C, D, len(mine), len(set(paths))))
if partial: print("TRASHFAIL 覆盖不全：批 %s 无法补全全量 entries，本项判 FAIL（防截断区漏判悬置删除）" % ";".join(partial))
if bl: print("TRASHB %s ← 悬置删除族：git 跟踪且原址消失未暂存，交叉 git status 后处置（有意则先 commit，误删则 trash restore）" % "; ".join(bl[:3]))
if cl: print("TRASHC %s ← 预期消失族（未跟踪/生成物，无需动作）" % "; ".join(cl[:3]))
if dl: print("TRASHD %s ← 已暂存删除族（待 commit）" % "; ".join(dl[:3]))
TFPY
  )
  if echo "$TFOUT" | grep -q '^TRASHSKIP'; then
    row "trash删除面" SKIP "$(echo "$TFOUT" | sed -n 's/^TRASHSKIP //p' | head -1)"
  elif echo "$TFOUT" | grep -q '^TRASHFAIL'; then
    row "trash删除面" FAIL "$(echo "$TFOUT" | grep '^TRASHFAIL' | head -1)"
  elif echo "$TFOUT" | grep '^TRASHFACE' | grep -q 'B=[1-9]'; then
    row "trash删除面" FAIL "$(echo "$TFOUT" | grep '^TRASH' | head -4 | tr '\n' ';')"
  elif echo "$TFOUT" | grep -q '^TRASHFACE'; then
    row "trash删除面" PASS "$(echo "$TFOUT" | sed -n 's/^TRASHFACE //p' | head -1)（B=0 无悬置删除面；A=原子替换假阳性 C=预期消失 D=待commit）"
  else
    row "trash删除面" SKIP "trash 面输出不可解析（缺 TRASHFACE 行），可用性面不硬 FAIL"
  fi
else
  row "trash删除面" SKIP "trash CLI 不可用"
fi

# ---- WARN delta（元数据模式那行的注）----
delta_report
if [ -n "$DELTA" ]; then
  ROWS=$(printf '%s' "$ROWS" | awk -v d="$DELTA" 'BEGIN{FS=OFS="|"} $1=="元数据模式"{$3=$3"｜"d} {print}')
fi

# ---- 汇总 ----
echo "================ check_all: $ROOT ================"
printf "%-12s %-6s %s\n" "项" "结果" "说明"
echo "$ROWS" | while IFS='|' read -r n s d; do
  [ -z "$n" ] && continue
  printf "%-12s %-6s %s\n" "$n" "$s" "$d"
done
if [ $FAIL -eq 0 ]; then
  echo "-----------------------------------------------"
  echo "ALL GREEN"
  exit 0
fi
echo "-----------------------------------------------"
echo "FAILED: $FAIL 项"
exit 1
