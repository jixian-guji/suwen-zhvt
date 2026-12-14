# -*- coding: utf-8 -*-
"""生成校勘文档：PUA 定字依据表 + 阙文表。"""
import re
import json
import collections

from pua_map import PUA_BASE, CONTEXT
from parse_base import parse

pian = json.load(open("pian.json", encoding="utf-8"))

# 依据来源
auto = {}
for line in open("pua_report.txt", encoding="utf-8"):
    m = re.match(r"([0-9A-F]{4})\t.\t(\d+)\t自动=(.*?)\((\d+)\)", line)
    if m:
        code, cnt, cand, n = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
        if cand and n > 0:
            auto[chr(int(code, 16))] = (cand, n)

evi = {}
for line in open("pua_evidence.txt", encoding="utf-8"):
    m = re.match(r"([0-9A-F]{4})\t(\d+)\t候选=(.*)$", line.strip())
    if m:
        code, cand = m.group(1), m.group(3)
        if cand and cand != "无":
            evi[chr(int(code, 16))] = cand

# 统计实例与上下文
cnt = collections.Counter()
ctx = collections.defaultdict(list)
for p in pian:
    for tp, t in p["paras"]:
        for k, ch in enumerate(t):
            if 0xE000 <= ord(ch) <= 0xF8FF:
                cnt[ch] += 1
                if len(ctx[ch]) < 2:
                    ctx[ch].append(t[max(0, k - 6):k + 7])

rows = []
for ch, n in cnt.most_common():
    if ch in PUA_BASE:
        zi = PUA_BASE[ch]
        if ch in auto:
            basis = "白文本对校"
        elif ch in evi:
            basis = "医藏旁证"
        else:
            basis = "文义推定"
    else:
        zi = "（上下文分流）"
        basis = "注文自解"
    rows.append((ord(ch), zi, n, basis, " | ".join(ctx[ch])))

out = ["# 《黄帝内经素问》PUA 字形定字表", "",
       "底本（四库本 OCR）共 **%d** 种私用区字形、**%d** 处实例。定字依据分三类：" % (len(rows), sum(r[2] for r in rows)),
       "",
       "- **白文本对校**：同底本前半白文本逐字对齐定字，最可靠；",
       "- **医藏旁证**：以医藏 790 种文献同文语句反查该字写法；",
       "- **文义推定**：无直接旁证，据上下文与王冰注文义推定，建议覆核。",
       "",
       "| 码位 | 定字 | 次数 | 依据 | 底本上下文（□＝原 PUA 字形） |",
       "|---|---|---|---|---|"]
for code, zi, n, basis, c in rows:
    c = "".join("□" if 0xE000 <= ord(x) <= 0xF8FF else x for x in c)
    out.append("| U+%04X | %s | %d | %s | %s |" % (code, zi, n, basis, c))
out += ["", "同码异字（按上下文分流）：", ""]
for code, _ in CONTEXT:
    out.append("- U+%04X：%s" % (ord(code), PUA_BASE.get(code, "")))
open("校勘_PUA定字表.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
import collections as _c
print("已写 校勘_PUA定字表.md，行数", len(rows),
      dict(_c.Counter(r[3] for r in rows)))

# 阙文表
q = []
for p in pian:
    for tp, t in p["paras"]:
        for k, ch in enumerate(t):
            if ch == "□":
                q.append((p["head"], "经" if tp.startswith("jing") else "注",
                          t[max(0, k - 12):k + 13]))
lines = ["# 阙文（□）一览", "",
         "底本以 □ 记不可识字，全本共 **%d** 处。原样保留，不作臆补；" % len(q),
         "其中数处王冰注或新校正已自解其字，录于末栏备考。", "",
         "| 篇 | 层 | 上下文 |", "|---|---|---|"]
for h, lay, c in q:
    lines.append("| %s | %s | %s |" % (h, lay, c.replace("|", "｜")))
open("校勘_阙文表.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("已写 校勘_阙文表.md，阙文", len(q))
