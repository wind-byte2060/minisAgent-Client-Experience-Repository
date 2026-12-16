#!/usr/bin/env python3
"""Obsidian vault 关系图谱生成器（可复现，随库内容每次推送前重跑）。

用法:  python3 '99-附件/tools/generate_graph.py' [vault根目录]
产出:  '00-首页/关系图谱.png' + .svg（+ 同源 .gdot）
原理:  扫描全部 .md 的 [[双链]]（围栏感知，与断链检查同规则）→
       graphviz fdp 力导向布局，按 00–06/99/templates 层着色，顶部署图例。
依赖:  graphviz (fdp)、Noto Sans CJK SC 字体（apk add graphviz font-noto-cjk）
注: 2026-11-29 起每 agent 独立仓（见 维护纪律 §9）；本仓只装 minis 库，
    11-29 拍平后库内容直接在 vault 根（.obsidian/.gitignore 同处根），
    本脚本 layer_of 按 vault 根之下的第一个路径段识别层（LIB_DIR 为空串）。
"""
import os, re, subprocess, sys

VAULT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
FONT = 'Noto Sans CJK SC'
LIB_DIR = ''  # 11-29 拍平：库内容直接在 vault 根，无包裹子目录

LAYER_COLORS = {
    '00': '#f39c12', '01': '#e67e22', '02': '#3498db', '03': '#9b59b6',
    '04': '#2ecc71', '05': '#e74c3c', '06': '#1abc9c',
    '99': '#95a5a6', 'templates': '#bdc3c7', '_root': '#7f8c8d',
}
LAYER_LABELS = {
    '00': '00-首页', '01': '01-用户画像', '02': '02-通用方法论',
    '03': '03-领域规则', '04': '04-任务工作流', '05': '05-项目档案',
    '06': '06-案例沉淀', '99': '99-附件/工具', 'templates': 'templates',
    '_root': '其他Agent/根',
}

def dot_escape(s):
    """DOT 字符串转义（12-16 外部审计批 P2-H：文件名直接插 DOT 文本，特殊字符会劈语法）。
    graphviz label 是普通引号字符串：\\ 与 " 必转；< > & 在 HTML 上下文（legend table）才有效，
    节点名走纯文本路径，保留原字符即可（节点名不含引号/反斜杠的前提由 dot_escape 兜住）。"""
    return s.replace("\\", "\\\\").replace('"', '\\"')

def layer_of(rel):
    # 11-29 拍平后库内容直接在 vault 根，按第一个路径段识别层（外部审计 F7：
    # 原"两层兼容"分支因 LIB_DIR='' 恒不生效，已删；两层结构已不存在）
    parts = rel.split('/')
    top = parts[0]
    if re.match(r'^\d\d-', top):
        return top[:2]
    if top == '99-附件':
        return '99'
    if top == 'templates':
        return 'templates'
    return '_root'

# 1. 名字表（与 libmeta/断链检查同一规则：排除 .obsidian/.git/.trash + 99-附件第三方快照）
#    99-附件 为第三方快照（维护纪律 §7.3：只被引用、不进策展图），其内部双链不参与断链判定
# 12-16 外部审计批 P2-H：节点唯一键 = 相对路径（去 .md），同名文件不再合并；
# 显示名=basename，重名时升级为 层/basename 以区分。
from collections import Counter as _C, defaultdict as _dd
notes, md_files = set(), []
for d, dirs, fs in os.walk(VAULT):
    dirs[:] = [x for x in dirs if x not in ('.obsidian', '.git', '.trash', '99-附件')]
    for f in fs:
        if f.endswith('.md'):
            rel = os.path.relpath(os.path.join(d, f), VAULT)
            md_files.append(rel)
            notes.add(rel[:-3])
_base_cnt = _C(os.path.basename(p)[:-3] for p in md_files)
dup_base = {b for b, c in _base_cnt.items() if c > 1}

def node_label(rel):
    b = os.path.basename(rel)[:-3]
    return (rel[:-3]) if b in dup_base else b

# 2. 解析双链（围栏感知 + 行内代码剥除 + 99-附件豁免，与 libmeta 断链口径对齐，§5/§7.3）
#    行内代码（`...`）里的 [[ 是示例非真实链接，须先剥除（同 libmeta re.sub 判例）
# 双链语义=Obsidian 短名。重名时：唯一命中→取之；跨层多命中→记 BROKEN-DUPNODE（人裁），
# 不静默猜（12-16 P2-H 附：图谱关系不能反映歧义即失实）。
_by_base = _dd(list)
for p in md_files:
    _by_base[os.path.basename(p)[:-3]].append(p[:-3])

links, broken = set(), set()
for p in md_files:
    src = p[:-3]
    in_fence = False
    with open(os.path.join(VAULT, p), encoding='utf-8') as fh:
        for line in fh:
            if line.strip().startswith('```'):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            line = re.sub(r"`[^`]*`", "", line)  # 剥除行内代码，与 libmeta 同规则
            for m in re.finditer(r'\[\[([^\]|#]+)', line):
                tgt = m.group(1).replace('\\', '').split('|')[0].split('/')[-1].strip()
                if not tgt or tgt.startswith('http'):
                    continue
                cands = [c for c in _by_base.get(tgt, []) if c != src]
                if len(cands) == 1:
                    links.add(frozenset((src, cands[0])))
                elif len(cands) > 1:
                    broken.add((src, tgt + '（同名歧义）'))
                else:
                    broken.add((src, tgt))

# 3. 生成 dot 源
gdot = os.path.join(VAULT, LIB_DIR, '00-首页', '关系图谱.gdot')
lines = [
    'graph G {',
    '  labelloc="b"; label="' + dot_escape(f'{len(notes)} nodes / {len(links)} edges / {len(broken)} broken') + '";',
    f'  node [fontname="{FONT}", fontsize=13, shape=ellipse];',
    '  edge [color="#bdc3c7"];',
]
# 外部审计 F6：删废弃的图例第一版拼接（cells + lines[:-1] 死代码），只留 table 直拼版
table = ('<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="4">'
         + ''.join(f'<TR><TD BGCOLOR="{LAYER_COLORS[k]}">&nbsp;&nbsp;</TD><TD>{LAYER_LABELS[k]}</TD></TR>'
                   for k in LAYER_COLORS)
         + '</TABLE>')
lines.append(f'  legend [shape=table, margin=0, cellpadding=4, cellborder=0, fontsize=11, label=<{table}>];')
for p in md_files:
    lines.append(f'  "{dot_escape(node_label(p))}" [fillcolor="{LAYER_COLORS[layer_of(p)]}", style=filled];')
for e in sorted(links):
    a, b = sorted(e)
    lines.append(f'  "{dot_escape(node_label(a))}" -- "{dot_escape(node_label(b))}";')
lines.append('}')
dot_src = '\n'.join(lines)
with open(gdot, 'w', encoding='utf-8') as f:
    f.write(dot_src + '\n')

# 4. 渲染
svg_out = gdot.replace('.gdot', '.svg')
png_out = gdot.replace('.gdot', '.png')
subprocess.run(['fdp', '-Tsvg', '-Gpad=0.4', '-Gdpi=150', gdot, '-o', svg_out], check=True)
subprocess.run(['fdp', '-Tpng', '-Gpad=0.4', '-Gdpi=150', gdot, '-o', png_out], check=True)
print(f'nodes={len(notes)} edges={len(links)} broken={len(broken)}')
for s, t in sorted(broken):
    print(f'BROKEN: {s} -> {t}')
print('WROTE:', os.path.relpath(png_out, VAULT))
print('WROTE:', os.path.relpath(svg_out, VAULT))
print('WROTE:', os.path.relpath(gdot, VAULT))
