# -*- coding: utf-8 -*-
r"""底本解析：《黄帝内经素问》四库本（后半）按篇切块，输出统计与 PUA 上下文。

底本版面脏点（已逐一处理）：
  1. 卷末「释文」（反切注音）粘在各篇末尾 → strip_shiyin 剔除；
  2. 7 篇篇题行被吞掉，篇名粘在上一篇正文末（如「帝曰善玉版论要篇第十五」）
     → 按篇名精确切分（LOST_DEF）；
  3. 卷目次行（一行两个篇次）→ is_noise 剔除。
"""
import re
import json
import collections

SRC = "C:/git/daizhigev20/医藏/黄帝内经素问.txt"
BAI_END = 1591

CH_RE = re.compile(r"篇(?:第)?([一二三四五六七八九十]+)")

# 篇题被粘进正文的 8 篇：(篇名主干, 篇次, 规范篇题)
LOST_DEF = [
    ("隂阳别论", "七", "隂阳别论篇第七"),
    ("五藏生成", "十", "五藏生成篇第十"),
    ("玉版论要", "十五", "玉版论要篇第十五"),
    ("三部九候论", "二十", "三部九候论篇第二十"),
    ("评热病论", "三十三", "评热病论篇第三十三"),
    ("欬论", "三十八", "欬论篇第三十八"),
    ("标本病传论", "六十五", "标本病传论篇第六十五"),
    ("徴四失论", "七十八", "徴四失论篇第七十八"),
]
LOST_RE = [(name, num, head,
            re.compile(re.escape(name) + r"篇(?:第)?" + num))
           for name, num, head in LOST_DEF]


def clean(s):
    return s.strip().lstrip("\u3000")


def is_noise(t):
    if not t:
        return True
    if t.startswith("黄帝内经素问卷"):
        return True
    if t.startswith("钦定四库全书") or "子部,医家类" in t:
        return True
    if t.startswith("宋\u3000林亿等校正"):
        return True
    if "释文" in t and len(t) < 40:
        return True
    if len(t) <= 40 and "\u3000\u3000" in t:      # 卷目次行
        return True
    return False


def add_text(cur, t):
    """把一段底本文字拆成 经文 / 【注文】 记录。"""
    pos = 0
    while pos < len(t):
        i = t.find("【", pos)
        if i < 0:
            seg = t[pos:].strip()
            if seg:
                cur["paras"].append(("jing", seg))
            break
        if i > pos and t[pos:i].strip():
            cur["paras"].append(("jing", t[pos:i].strip()))
        j = t.find("】", i + 1)
        if j < 0:
            cur["paras"].append(("zhu", t[i + 1:].strip()))
            break
        inner = t[i + 1:j].strip()
        if inner:
            cur["paras"].append(("zhu", inner))
        pos = j + 1


def strip_shiyin(paras):
    """剔除篇末混入的卷末「释文」：短经文字 ＋ 反切注音，成对连续出现。"""
    def pair(a, b):
        if a[0] not in ("jing", "jing_bai") or b[0] != "zhu":
            return False
        ja, zb = a[1], b[1]
        if len(ja) > 10 or len(zb) > 14:
            return False
        return ("切" in zb) or zb.startswith("音") or zb.startswith("上") \
            or zb.startswith("下") or zb.startswith("又")

    n = len(paras)
    j = n
    if j >= 1 and paras[j - 1][0] in ("jing", "jing_bai") and len(paras[j - 1][1]) <= 10:
        j -= 1
    while j >= 2 and pair(paras[j - 2], paras[j - 1]):
        j -= 2
    if n - j >= 6:
        return paras[:j]
    return paras


def parse_bai():
    """前半白文本：81 篇带现代标点，按篇次收录（句读备用源、缺篇补经）。"""
    all_lines = open(SRC, encoding="utf-8-sig").read().splitlines()
    out, cur = {}, None
    for raw in all_lines[:BAI_END]:
        t = clean(raw)
        if not t:
            continue
        if len(CH_RE.findall(t)) >= 2 or "\u3000\u3000" in t:
            continue
        m = CH_RE.search(t)
        if m and m.start() < 20 and len(t) < 80:
            cur = m.group(1)
            out[cur] = {"head": t[:m.end()], "txt": []}
            rest = t[m.end():].strip()
            if rest:
                out[cur]["txt"].append(rest)
        elif cur is not None and not re.match(r"^卷第[一二三四五六七八九十]+$", t):
            out[cur]["txt"].append(t)
    for k in out:
        out[k]["txt"] = "".join(out[k]["txt"])
    return out


def parse_zhongguang():
    """《重广补注黄帝内经素问》（同版本、带现代标点、无 PUA）→ 篇次: 带标点经文。"""
    src = "C:/git/daizhigev20/医藏/重广补注黄帝内经素问.txt"
    try:
        lines = open(src, encoding="utf-8-sig").read().splitlines()
    except FileNotFoundError:
        return {}
    ch = re.compile(r"[○〇]\s*(.+?篇第?([一二三四五六七八九十]+))")
    idx = []
    for i, l in enumerate(lines):
        m = ch.search(l.strip())
        if m:
            idx.append((i, m.group(2)))
    out = {}
    for k, (i, no) in enumerate(idx):
        end = idx[k + 1][0] if k + 1 < len(idx) else len(lines)
        body = "".join(lines[i:end])
        m = ch.search(body)
        body = body[m.end():] if m else body
        out[no] = re.sub(r"[\u3000\s○〇]", "", body)
    return out


def fill_lost_pian(pian, bai):
    """兜底：若某篇整篇仍缺失，用同底本白文本补经文（目前应无触发）。"""
    for name, no, head in LOST_DEF:
        if any(p["no"] == no for p in pian):
            continue
        b = bai.get(no)
        if not b or not b["txt"]:
            continue
        blk = {"no": no, "head": head,
               "paras": [("note", "此篇底本阙正文，据白文本补经文，无王冰注。"),
                         ("jing_bai", b["txt"])]}
        idx = len(pian)
        pian.insert(idx, blk)
    return pian


def cn2int(s):
    d = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
         "八": 8, "九": 9}
    if s == "十":
        return 10
    if "十" in s:
        a, _, b = s.partition("十")
        return (d.get(a, 0) or (1 if a == "" else 0)) * 10 + (d.get(b, 0) if b else 0)
    return d.get(s, 0)


def parse():
    all_lines = open(SRC, encoding="utf-8-sig").read().splitlines()
    lines = all_lines[BAI_END:]
    start = next(i for i, l in enumerate(lines) if "上古天真论篇第一" in l)
    lines = lines[start:]

    pian, cur = [], None
    skip_next = False
    for raw in lines:
        t = clean(raw)
        if not t:
            continue
        if "释文" in t:
            skip_next = True
            continue
        if skip_next:
            skip_next = False
            continue
        if is_noise(t):
            continue

        # 1) 篇题被粘进正文：按篇名精确切开（可能连续多篇粘连）
        while True:
            hit = None
            for name, no, head, pat in LOST_RE:
                m = pat.search(t)
                if m:
                    hit = (m, no, head)
                    break
            if not hit:
                break
            m, no, head = hit
            before = t[:m.start()].strip()
            if before and cur is not None:
                add_text(cur, before)
            cur = {"no": no, "head": head, "paras": []}
            pian.append(cur)
            t = t[m.end():].strip()
        if not t:
            continue

        # 2) 常规篇题（行首）
        m = CH_RE.search(t)
        if m and m.start() < 20:
            head = t[:m.end()]
            cur = {"no": m.group(1), "head": head, "paras": []}
            pian.append(cur)
            t = t[m.end():].strip()
            if not t:
                continue
        if cur is None:
            continue
        add_text(cur, t)

    for p in pian:
        p["paras"] = strip_shiyin(p["paras"])
    # 篇末残留的孤立篇题（底本只写篇名、无「篇第N」，如「隂阳别论」）→ 剔除
    names = {re.sub(r"篇(?:第)?[一二三四五六七八九十]+$", "", p["head"]) for p in pian}
    for p in pian:
        while p["paras"] and p["paras"][-1][0] in ("jing", "jing_bai"):
            t = p["paras"][-1][1].strip()
            if t in names:
                p["paras"].pop()
            else:
                break
    bai = parse_bai()
    pian = fill_lost_pian(pian, bai)
    pian.sort(key=lambda p: cn2int(p["no"]))      # 底本亡篇次序错乱，按规范篇次归位
    return pian


if __name__ == "__main__":
    pian = parse()
    print("篇数", len(pian))
    tot_j = tot_z = 0
    pua_cnt = collections.Counter()
    pua_ctx = collections.Counter()
    for p in pian:
        j = sum(len(t) for typ, t in p["paras"] if typ.startswith("jing"))
        z = sum(len(t) for typ, t in p["paras"] if typ == "zhu")
        tot_j += j
        tot_z += z
        npua = sum(1 for typ, t in p["paras"] for ch in t if 0xE000 <= ord(ch) <= 0xF8FF)
        print("%-24s 经%6d 注%6d PUA%4d 段%4d" % (p["head"], j, z, npua, len(p["paras"])))
        for typ, t in p["paras"]:
            for k, ch in enumerate(t):
                if 0xE000 <= ord(ch) <= 0xF8FF:
                    pua_cnt[ch] += 1
                    pua_ctx[t[max(0, k - 4):k + 5]] += 1
    print("合计 经%d 注%d 字%d" % (tot_j, tot_z, tot_j + tot_z))
    print("PUA 种类", len(pua_cnt), "实例", sum(pua_cnt.values()))
    with open("pua_full.txt", "w", encoding="utf-8") as f:
        for ch, c in pua_cnt.most_common():
            ctxs = [x for x, n in pua_ctx.items() if ch in x][:6]
            f.write("%04X\t%s\t%d\t%s\n" % (ord(ch), ch, c, " | ".join(ctxs)))
    json.dump(pian, open("pian.json", "w", encoding="utf-8"), ensure_ascii=False)
