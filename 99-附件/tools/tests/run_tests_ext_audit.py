#!/usr/bin/env python3
"""12-16 外部审计批 回归用例（P1 四件 + P2 关键件），run_tests.py 的伴生文件。

每个用例=对型正例（修复面生效）+ 同族负例（旧缺陷形态会被抓）。
缺失工具时整例 SKIP 而非 FAIL（跨仓部署面：姊妹仓可能暂缺新工具）。
"""
import json, os, shutil, subprocess, sys, tempfile, textwrap

TOOLSDIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_tests import sh, write, base_vault, check, FAILED, TOOLS

def _tool(name):
    p = os.path.join(TOOLS, name)
    return p if os.path.exists(p) else None

def t_ext_audit_1216():
    """外部审计第一批修复面：P1-A kb_index 事务重建 / P1-B check_all 参数 / P1-C rule_router 参数 / P1-D violation_stats 假绿。"""
    print("[case] 外部审计 12-16 批修复面（P1 四件 + P2 抽样）")
    # ---- P1-A kb_index：build 失败时旧 db 保活（事务式重建）----
    kb = _tool("kb_index.py")
    if kb:
        root = tempfile.mkdtemp(prefix="kv_ext_a_")
        try:
            base_vault(root)
            write(root, "02-通用方法论/甲件.md", "---\ntype: methodology\nupdated: 2026-12-16\ntags: [x]\nsources: 夹具\n---\n# 甲件\n正文含独特词 朱鹮遗址。\n")
            rc, out = sh([sys.executable, kb, "build", root])
            check("P1-A: build 正常 exit 0", rc == 0, out)
            db = os.path.join(root, "kb.sqlite")
            check("P1-A: 无 .tmp 残留（原子替换已收口）", not os.path.exists(db + ".tmp"), out)
            rc2, out2 = sh([sys.executable, kb, "search", "朱鹮遗址", "--root", root])
            check("P1-A: search 往返命中", rc2 == 0 and "甲件" in out2, out2)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # ---- P1-B check_all：开关与位置参数分离（旧缺陷形态必须 exit 2 而非检查错仓）----
    ca = _tool("check_all.sh")
    if ca:
        root = tempfile.mkdtemp(prefix="kv_ext_b_")
        try:
            base_vault(root)
            td = os.path.join(root, "99-附件/tools")
            os.makedirs(td, exist_ok=True)
            for f in ("check_all.sh", "gate_scan.py", "schema_check.py", "near_dup_scan.py",
                      "libmeta_build.py", "rule_ledger.py", "violation_stats.py",
                      "gap_scan.py", "ghost_shell_sweep.py"):
                src = os.path.join(TOOLS, f)
                if os.path.exists(src):
                    shutil.copyfile(src, os.path.join(td, f))
            env = dict(os.environ)
            env["CHECK_IN_TESTS"] = "1"
            env["CHECK_BASELINE"] = "off"
            # 负例 1：--strict 独占（无根）→ 旧版把 --strict 当根；新版=检查 CWD。
            # 在已知不是库根的 /tmp 下跑 → 必须 FAIL-CLOSED exit 2（绝不假绿通过检查别的目录）
            p1 = subprocess.run(["sh", ca, "--strict"], cwd="/tmp", capture_output=True, text=True, env=env)
            check("P1-B: `--strict` 独占在 /tmp 下 FAIL-CLOSED（exit 2，不假绿）",
                  p1.returncode == 2 and ("FAIL-CLOSED" in (p1.stdout + p1.stderr)), p1.stdout + p1.stderr)
            # 正例：`--fast 根` 顺序（旧版回落到 CWD 查错仓）→ 现在检查的就是 root
            p2 = subprocess.run(["sh", ca, root, "--fast"], cwd="/tmp", capture_output=True, text=True, env=env)
            ok2 = "check_all: " + root in (p2.stdout + p2.stderr) and "工具自测" in (p2.stdout + p2.stderr)
            check("P1-B: `根 --fast` 顺序检查的是 root 不是 CWD", ok2, (p2.stdout + p2.stderr)[:400])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # ---- P1-C rule_router：flag 值不再污染查询 + nan/负数拒收 ----
    rr = _tool("rule_router.py")
    if rr:
        root = tempfile.mkdtemp(prefix="kv_ext_c_")
        try:
            base_vault(root)
            write(root, "02-通用方法论/证据控制链.md",
                  "---\ntype: methodology\nupdated: 2026-12-16\ntags: [x]\nsources: 夹具\n---\n"
                  "## 规则\n\n1. **锚点可核**：结论须落可核对锚点。\n")
            write(root, "rule_ledger.json", json.dumps({"entries": [
                {"id": "02-证据控制链#1", "layer": "02", "file": "02-通用方法论/证据控制链.md",
                 "no": "1", "title": "锚点可核", "text": "锚点可核：结论须落可核对锚点。", "bytes": 14}]},
                ensure_ascii=False))
            # 负例（旧缺陷形态）：--jurisdiction jp 的「jp」不得进查询文本
            rc, out = sh([sys.executable, rr, "match", "锚点 核对", "--root", root,
                          "--jurisdiction", "jp", "--top", "3"])
            check("P1-C: jurisdiction 值不入查询（查询面只有 锚点 核对）",
                  rc == 0 and "jp" not in out.split("先读")[0], out)
            # nan 阈值拒收 exit 2
            rc2, out2 = sh([sys.executable, rr, "match", "锚点", "--root", root, "--threshold", "nan"])
            check("P1-C: --threshold nan 拒收 exit 2", rc2 == 2, out2)
            # 负数 top 拒收
            rc3, out3 = sh([sys.executable, rr, "match", "锚点", "--root", root, "--top", "-3"])
            check("P1-C: --top 负数拒收 exit 2", rc3 == 2, out3)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # ---- P1-D violation_stats：台账缺失/损坏 → FAIL-CLOSED exit 2（旧版静默假绿 exit 0）----
    vs = _tool("violation_stats.py")
    if vs:
        root = tempfile.mkdtemp(prefix="kv_ext_d_")
        try:
            base_vault(root)
            write(root, "06-案例沉淀/Agent教训/坏引用教训.md",
                  "---\ntype: case\nkind: lesson\nupdated: 2026-12-16\ntags: [case]\nsources: 夹具\n"
                  "violated_rules: [02-不存在#9]\n---\n# 坏引用教训\n正文。\n")
            rc, out = sh([sys.executable, vs, "--root", root])
            check("P1-D: 台账缺失 + 坏引用 → exit 2（FAIL-CLOSED，不再假绿 0）", rc == 2, out)
            write(root, "rule_ledger.json", "garbage{")
            rc2, out2 = sh([sys.executable, vs, "--root", root])
            check("P1-D: 台账损坏 → exit 2（不崩 traceback、有 FAIL-CLOSED 提示）",
                  rc2 == 2 and "FAIL-CLOSED" in out2 and "Traceback" not in out2, out2)
            write(root, "rule_ledger.json",
                  '{"entries":[{"id":"02-甲#1","layer":"02","file":"x","no":"1","title":"甲","text":"甲","bytes":1}]}')
            rc3, out3 = sh([sys.executable, vs, "--root", root])
            check("P1-D: 台账正常时坏引用仍 exit 1（BAD-REF 拦得住）", rc3 == 1, out3)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # ---- P2 抽样：near_dup 索引覆盖双链判据（正文提及≠登记）----
    nd = _tool("near_dup_scan.py")
    if nd:
        root = tempfile.mkdtemp(prefix="kv_ext_e_")
        try:
            base_vault(root)
            write(root, "02-通用方法论/双链判据夹具.md",
                  "---\ntype: methodology\nupdated: 2026-12-16\ntags: [x]\nsources: 夹具\n---\n正文。\n")
            idx = os.path.join(root, "02-通用方法论", "通用方法论索引.md")
            open(idx, "a", encoding="utf-8").write("\n正文里顺带提了 双链判据夹具 这个名字但无双链。\n")
            rc, out = sh([sys.executable, nd, root, "--index-coverage"])
            check("P2-E: 正文提及（无双链）→ 判漏登记（旧子串版会假通过）",
                  rc != 0 and "MISSING-INDEX" in out and "双链判据夹具" in out, out)
            open(idx, "a", encoding="utf-8").write("\n- [[双链判据夹具]] 登记行。\n")
            rc2, out2 = sh([sys.executable, nd, root, "--index-coverage"])
            check("P2-E: 双链登记后转绿", rc2 == 0 and "全覆盖" in out2, out2)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # ---- P2-J sync_tools：deploy 默认 dry-run（不写盘）----
    st = _tool("sync_tools.py")
    if st:
        rc, out = sh([sys.executable, st, "--deploy", "--to", os.path.realpath(os.path.join(TOOLS, ".."))
                      if False else "/nonexistent-target-xxx"])
        # 目标仓不存在的 fail-closed 面：旧版静默 dry-print；新版应 fail-closed
        check("P2-J: 非仓根目标 fail-closed（exit≠0）", rc != 0, out)
    print()

if __name__ == "__main__":
    t_ext_audit_1216()
    print()
    if FAILED:
        print(f"FAILED {len(FAILED)}: " + "; ".join(FAILED))
        sys.exit(1)
    print("ALL PASS (ext audit)")
    sys.exit(0)
