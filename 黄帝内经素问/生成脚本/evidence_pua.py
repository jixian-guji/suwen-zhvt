# -*- coding: utf-8 -*-
"""用整个医藏作为旁证库：以 PUA 前后文做通配检索，反查该字在其他版本中的实际写法。"""
import os
import re
import json
import glob
import collections

BASE = "C:/git/daizhigev20/医藏"
SKIP = {"黄帝内经素问.txt", "pua_dump.txt"}


def is_pua(ch):
    return 0xE000 <= ord(ch) <= 0xF8FF


def load_corpus():
    buf = []
    for p in glob.glob(os.path.join(BASE, "*.txt")):
        if os.path.basename(p) in SKIP:
            continue
        try:
            buf.append(open(p, encoding="utf-8-sig", errors="ignore").read())
        except Exception:
            pass
    s = "".join(buf)
    s = re.sub(r"[【】\u3000\s]", "", s)
    return s


def main():
    pian = json.load(open("pian.json", encoding="utf-8"))
    corpus = load_corpus()
    print("旁证库字数", len(corpus))

    # 收集每个 PUA 的上下文实例
    spots = collections.defaultdict(list)   # ch -> [(left, right)]
    for p in pian:
        for typ, t in p["paras"]:
            for k, ch in enumerate(t):
                if is_pua(ch):
                    left = t[max(0, k - 7):k]
                    right = t[k + 1:k + 8]
                    left = re.sub(r"[【】\u3000\s]", "", left)
                    right = re.sub(r"[【】\u3000\s]", "", right)
                    if not any(is_pua(c) for c in left + right):
                        spots[ch].append((left, right))

    out = []
    for ch, lst in spots.items():
        votes = collections.Counter()
        evidence = []
        for left, right in lst[:8]:
            pat = re.escape(left) + "(.)" + re.escape(right)
            hits = re.findall(pat, corpus)
            if hits:
                votes.update(hits)
                evidence.append("%s[%s]%s -> %s" % (left, ch, right,
                                                    "".join(collections.Counter(hits).keys())))
        best = votes.most_common(3)
        out.append((ch, sum(1 for p in pian for typ, t in p["paras"] for c in t if c == ch),
                    best, evidence[:2]))

    out.sort(key=lambda r: -r[1])
    with open("pua_evidence.txt", "w", encoding="utf-8") as f:
        for ch, cnt, best, ev in out:
            f.write("%04X\t%d\t候选=%s\n" % (ord(ch), cnt,
                                             " ".join("%s(%d)" % (c, n) for c, n in best) or "无"))
            for e in ev:
                f.write("    %s\n" % e)
    resolved = sum(1 for ch, cnt, best, ev in out if best)
    print("PUA 种类", len(out), "有旁证候选", resolved, "无候选", len(out) - resolved)


if __name__ == "__main__":
    main()
