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
# 退出码：0 全绿；1 有 FAIL；2 环境/库根不可识别（fail-closed，绝不静默 0）
set -u

ROOT="${1:-$(pwd)}"
STRICT=""; FAST=""
for a in "$@"; do
  [ "$a" = "--strict" ] && STRICT="--strict"
  [ "$a" = "--fast" ] && FAST="1"
done
[ "$ROOT" = "--strict" ] || [ "$ROOT" = "--fast" ] && ROOT="$(pwd)"
cd "$ROOT" || { echo "[check_all] FAIL-CLOSED: 无法进入 $ROOT"; exit 2; }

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

row() {  # $1=name $2=status $3=detail
  ROWS="$ROWS$1|$2|$3
"
  [ "$2" = "FAIL" ] && FAIL=$((FAIL+1))
}

# ---- 1. 工具自测（回归测试集：三缺陷固定负例）----
if [ -f "$TOOLS/tests/run_tests.py" ]; then
  OUT=$($PY "$TOOLS/tests/run_tests.py" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then row "工具自测" PASS "$(echo "$OUT" | grep -c PASS) 项断言"; else
    row "工具自测" FAIL "$(echo "$OUT" | grep FAIL | head -3 | tr '\n' ';')"; fi
else
  row "工具自测" FAIL "缺 tests/run_tests.py"
fi

# ---- 2. 草稿禁推门禁（条文层须 0 命中）----
OUT=$($PY "$TOOLS/gate_scan.py" "$ROOT" 2>&1); RC=$?
HIT=$(echo "$OUT" | sed -n 's/.*条文层总命中: *\([0-9]*\).*/\1/p' | tail -1)
[ -z "$HIT" ] && HIT="?"
if [ $RC -ne 0 ]; then row "草稿禁推" FAIL "exit=$RC"
elif [ "$HIT" = "0" ]; then row "草稿禁推" PASS "条文层 0 命中"
else row "草稿禁推" FAIL "条文层 $HIT 命中"; fi

# ---- 3. 元数据模式 ----
if [ -f "$TOOLS/schema_check.py" ]; then
  OUT=$($PY "$TOOLS/schema_check.py" "$ROOT" $STRICT 2>&1); RC=$?
  SUM=$(echo "$OUT" | tail -1 | sed 's/.*ERROR=/ERROR=/')
  if [ $RC -eq 0 ]; then row "元数据模式" PASS "$SUM"; else row "元数据模式" FAIL "$SUM"; fi
else
  row "元数据模式" FAIL "缺 schema_check.py"
fi

# ---- 4. 索引健康（宽行 + 双写双链）----
OUT=$($PY "$TOOLS/near_dup_scan.py" "$ROOT" --index-health 2>&1); RC=$?
WIDE=$(echo "$OUT" | grep -c '^REVIEW-WIDE')
DUP=$(echo "$OUT" | grep -c '^BROKEN-DUPLINK')
RL=$(echo "$OUT" | grep -c '^REVIEW-LINK')
if [ $RC -ne 0 ]; then row "索引健康" FAIL "exit=$RC"
elif [ "$WIDE" = "0" ] && [ "$DUP" = "0" ]; then row "索引健康" PASS "宽行0 双写0（REVIEW-LINK $RL 人工裁）"
else row "索引健康" FAIL "宽行 $WIDE / 双写 $DUP（REVIEW-LINK $RL）"; fi

# ---- 5. 索引覆盖 ----
OUT=$($PY "$TOOLS/near_dup_scan.py" "$ROOT" --index-coverage 2>&1); RC=$?
if [ $RC -eq 0 ]; then row "索引覆盖" PASS "$(echo "$OUT" | tail -1)"; else
  row "索引覆盖" FAIL "$(echo "$OUT" | grep '^MISSING-INDEX' | head -3 | tr '\n' ';')"; fi

# ---- 6. 同题近重复（只作趋势，人不判不阻断则记超时提示）----
OUT=$($PY "$TOOLS/near_dup_scan.py" "$ROOT" 2>&1); RC=$?
SUS=$(echo "$OUT" | sed -n 's/^suspect pairs: *\([0-9]*\).*/\1/p' | tail -1)
[ -z "$SUS" ] && SUS="?"
if [ $RC -ne 0 ]; then row "近重复" FAIL "exit=$RC"
elif [ "$SUS" = "0" ]; then row "近重复" PASS "suspect 0"
else row "近重复" FAIL "suspect $SUS"; fi

# ---- 7. 规则台账（重号 / 越界引用 / 孤儿引用）----
OUT=$($PY "$TOOLS/rule_ledger.py" "$ROOT" 2>&1); RC=$?
UNITS=$(echo "$OUT" | sed -n 's/.*台账 \([0-9]*\) 条.*/\1/p' | tail -1)
BAD=$(echo "$OUT" | grep -cE '^(DUP-NO|REF-OOB|ORPHAN-REF)')
AMB=$(echo "$OUT" | grep -cE '^AMBIG-REF')
if [ $RC -ne 0 ]; then row "规则台账" FAIL "exit=$RC"
elif [ "$BAD" = "0" ]; then row "规则台账" PASS "$UNITS 条（AMBIG $AMB 人工核）"
else row "规则台账" FAIL "$BAD 处缺陷"; fi

# ---- 8. 元数据缓存重建 ----
if [ -f "$TOOLS/libmeta_build.py" ]; then
  OUT=$($PY "$TOOLS/libmeta_build.py" 2>&1); RC=$?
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
    OUT=$($PY "$TOOLS/kb_index.py" build "$ROOT" 2>&1); RC=$?
    if [ $RC -eq 0 ]; then row "检索面" PASS "build 自检过"; else
      row "检索面" FAIL "$(echo "$OUT" | tail -1)"; fi
  fi
fi

# ---- 10. 幽灵壳（顶层未跟踪空壳）----
if [ -f "$TOOLS/ghost_shell_sweep.py" ]; then
  OUT=$($PY "$TOOLS/ghost_shell_sweep.py" "$ROOT" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then row "幽灵壳" PASS "无空壳"
  else row "幽灵壳" FAIL "$(echo "$OUT" | grep -E 'CLEAN|REVIEW|NESTED|FAIL' | head -3 | tr '\n' ';')"; fi
fi

# ---- 11. 规则路由（触发层：任务描述能否落到规则上）----
if [ -f "$TOOLS/rule_router.py" ] && [ -f "$ROOT/rule_ledger.json" ]; then
  RS=$($PY "$TOOLS/rule_router.py" stats "$ROOT" 2>/dev/null || $PY "$TOOLS/rule_router.py" stats 2>&1)
  if echo "$RS" | grep -q '^units='; then
    row "规则路由" PASS "$(echo "$RS" | head -1 | cut -c1-46)"
  else row "规则路由" FAIL "stats 失败"; fi
else
  row "规则路由" SKIP "未建台账或工具缺失"
fi

# ---- 12. 违规反馈（规则命中率：哪几条立了等于没立）----
if [ -f "$TOOLS/violation_stats.py" ]; then
  VOUT=$($PY "$TOOLS/violation_stats.py" --root "$ROOT" 2>&1); RC=$?
  VSUM=$(echo "$VOUT" | head -1 | sed 's/\[violation_stats\] //')
  if [ $RC -ne 0 ]; then row "违规反馈" FAIL "存在 BAD-REF（规则 id 失联）"
  else row "违规反馈" PASS "$VSUM"; fi
fi

# ---- 15. 断层扫描（结构不连续性：编号缺号/锚点越界/索引双向/案例计数；D 类日期断档为 INFO 不判定）----
if [ -f "$TOOLS/gap_scan.py" ]; then
  GOUT=$($PY "$TOOLS/gap_scan.py" "$ROOT" 2>&1); RC=$?
  if [ $RC -eq 0 ]; then
    row "断层扫描" PASS "无阻断断层（A/B/C/E 全清，D 类日期断档仅 INFO）"
  else
    row "断层扫描" FAIL "$(echo "$GOUT" | rg '^\[' | head -3 | tr '\n' ';')"
  fi
fi

# ---- 11. 三仓工具同步（仅 canonical 仓跑）----
if [ -f "$TOOLS/generate_graph.py" ] && [ -f "$TOOLS/sync_tools.py" ]; then
  OUT=$($PY "$TOOLS/sync_tools.py" --check --quiet 2>&1); RC=$?
  if [ $RC -eq 0 ]; then row "三仓同步" PASS "canonical 无漂移"
  else row "三仓同步" FAIL "$(echo "$OUT" | head -3 | tr '\n' ';')"; fi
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
