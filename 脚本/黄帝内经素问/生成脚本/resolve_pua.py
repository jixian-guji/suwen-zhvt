# -*- coding: utf-8 -*-
"""推断全本 PUA 字形：经文用白文本对齐自动定位，注文留上下文供人工判定。"""
import re
import json
import collections
import difflib

SRC = "C:/git/daizhigev20/医藏/黄帝内经素问.txt"
BAI_END = 1591
CH_RE = re.compile(r"篇(?:第)?([一二三四五六七八九十]+)")
PUNCT = set("，。；：？！、”“‘’（）【】《》〈〉·…—")


def clean(s):
    return s.strip().lstrip("\u3000")


def is_pua(ch):
    return 0xE000 <= ord(ch) <= 0xF8FF


def bai_pians():
    lines = open(SRC, encoding="utf-8-sig").read().splitlines()
    out, cur = {}, None
    for raw in lines[:BAI_END]:
        t = clean(raw)
        if not t:
            continue
        m = CH_RE.search(t)
        if m and m.start() < 20 and len(t) < 80:
            cur = m.group(1)
            out[cur] = t[m.end():]
        elif cur:
            out[cur] += t
    return {k: "".join(ch for ch in v if ch not in PUNCT and not ch.isspace())
            for k, v in out.items()}


def main():
    pian = json.load(open("pian.json", encoding="utf-8"))
    bai = bai_pians()
    votes = collections.defaultdict(collections.Counter)
    ctx_auto = collections.defaultdict(list)
    for p in pian:
        jings = [t for typ, t in p["paras"] if typ in ("jing", "jing_bai")]
        if not jings:
            continue
        si = "".join(jings)
        b = bai.get(p["no"])
        if not b:
            continue
        # PUA 置为占位符，便于错位对齐后逐个定位
        si_m = "".join("\x01" if is_pua(ch) else ch for ch in si)
        sm = difflib.SequenceMatcher(None, b, si_m, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "replace" or (i2 - i1) != (j2 - j1):
                continue
            for k in range(i2 - i1):
                orig = si[j1 + k]
                if is_pua(orig):
                    votes[orig][b[i1 + k]] += 1
                    if len(ctx_auto[orig]) < 3:
                        ctx_auto[orig].append(b[max(0, i1 + k - 5):i1 + k + 6])
    # 统计总量
    cnt = collections.Counter()
    ctxs = collections.defaultdict(list)
    for p in pian:
        for typ, t in p["paras"]:
            for k, ch in enumerate(t):
                if is_pua(ch):
                    cnt[ch] += 1
                    if len(ctxs[ch]) < 4:
                        ctxs[ch].append(t[max(0, k - 5):k + 6])
    rows = []
    for ch, c in cnt.most_common():
        v = votes.get(ch)
        cand = v.most_common(1)[0] if v else (None, 0)
        rows.append((ord(ch), ch, c, cand[0] or "", cand[1],
                     " | ".join(ctxs[ch]), " | ".join(ctx_auto[ch])))
    with open("pua_report.txt", "w", encoding="utf-8") as f:
        for r in rows:
            f.write("%04X\t%s\t%d\t自动=%s(%d)\t注文上下文:%s\t经文自动上下文:%s\n" % r)
    print("PUA 种类", len(rows))
    print("经文自动判定成功", sum(1 for r in rows if r[3]), "待人工", sum(1 for r in rows if not r[3]))
    print("实例", sum(r[2] for r in rows), "已自动覆盖实例", sum(r[2] for r in rows if r[3]))


if __name__ == "__main__":
    main()
