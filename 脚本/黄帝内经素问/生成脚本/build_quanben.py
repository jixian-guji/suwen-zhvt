# -*- coding: utf-8 -*-
r"""《黄帝内经素问》竖排全本生成器
底本：C:/git/daizhigev20/医藏/黄帝内经素问.txt 后半四库本（王冰注 + 林亿新校正）
体例（仿《春秋》经传分层，适配医书古注）：
  · 每篇 \chapter* 换页；书口 = 书名「素問」+ 篇名 + 页码
  · 篇首 \jmark{经} 反白题头一次，经文大字（黑色句读圈）
  · 【】内注文 = 棕色小仿宋，紧跟所注经文（\zhu，棕色句读圈）
  · 经文句读：白文本 81 篇带标点，按篇对齐迁移
  · 注文句读：底本无标点，按文言强锚点保守断句（也矣焉耳→句，曰云→读）
用法：python build_quanben.py [篇数|all]
"""
import re
import sys
import os
import difflib

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)

from parse_base import parse, parse_bai, parse_zhongguang    # noqa: E402
from pua_map import PUA, map_pua                              # noqa: E402

REF = "C:/Users/Administrator/Desktop/LaTex/五经/春秋左传/07_春秋谷梁传/导言母本_quanben_v6d.tex"

JING = "jing"
ZHU = "zhu"
JU_OUT = "。"       # cls: \char_set_active_eq:NN 。\ju
DOU_OUT = "、"      # cls: \char_set_active_eq:NN 、\dou
PUNCT_JU = set("。！？")
PUNCT_DOU = set("，、；：")
PUNCT_ALL = PUNCT_JU | PUNCT_DOU

YITI = str.maketrans({
    "髙": "高", "徳": "德", "夀": "寿", "歩": "步", "葢": "盖",
    "壊": "坏", "冩": "写", "嵗": "岁", "廼": "乃", "隂": "阴",
    "歧": "岐",
})


def map_pua_old(s):
    for k, v in PUA.items():
        s = s.replace(k, v)
    return s


def norm(s):
    return s.translate(YITI)


def punctuate_annotation(s):
    """注文保守断句：也/矣/焉/耳 后句，曰/云 后读；谓 属连贯结构不断。"""
    out = []
    for ch in s:
        out.append(ch)
        if ch in "也矣焉耳":
            out.append(JU_OUT)
        elif ch in "曰云":
            out.append(DOU_OUT)
    return "".join(out)


def punctuate(jings, bai_text):
    """白文本标点按篇对齐迁移到四库本经文段。"""
    marks, pos = {}, 0
    for ch in bai_text:
        if ch in PUNCT_ALL:
            marks[pos] = JU_OUT if ch in PUNCT_JU else DOU_OUT
        elif not ch.isspace():
            pos += 1
    bai_plain = "".join(ch for ch in bai_text
                        if ch not in PUNCT_ALL and not ch.isspace())
    si_plain = "".join(jings)
    sm = difflib.SequenceMatcher(None, norm(bai_plain), norm(si_plain),
                                 autojunk=False)
    ins = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                p = i1 + k
                if p in marks:
                    ins[j1 + k] = marks[p]
    tokens = []
    for idx, ch in enumerate(si_plain):
        if idx in ins:
            tokens.append(ins[idx])
        tokens.append(ch)
    res, off = [], 0
    for seg in jings:
        buf, consumed = [], 0
        while consumed < len(seg) and off < len(tokens):
            item = tokens[off]
            off += 1
            if item in (JU_OUT, DOU_OUT):
                buf.append(item)
            else:
                consumed += 1
                buf.append(item)
        res.append("".join(buf))
    # 跨段标点归位：段首句读移回上一段段尾（悬挂圈贴列首即为“段首多一圈”）
    for i in range(1, len(res)):
        while res[i] and res[i][0] in (JU_OUT, DOU_OUT):
            mark = res[i][0]
            if not res[i - 1].endswith(mark):
                res[i - 1] += mark
            res[i] = res[i][1:]
    if res and res[0] and res[0][0] in (JU_OUT, DOU_OUT):
        res[0] = res[0].lstrip(JU_OUT + DOU_OUT)
    return res, sm.ratio()


def punct_from_bai(text):
    """白文本自带标点 → 句读（缺篇补经专用）。"""
    out = []
    for ch in text:
        if ch in PUNCT_ALL:
            out.append(JU_OUT if ch in PUNCT_JU else DOU_OUT)
        elif ch.strip():
            out.append(ch)
    return "".join(out)


def build(pian_list, out_tex="suwen_quanben.tex"):
    bai = parse_bai()
    zg = parse_zhongguang()
    records = []
    low = []
    for p in pian_list:
        head = map_pua(p["head"])
        records.append(("chapter", head, p["no"]))
        if p["no"] in ("七十二", "七十三"):
            tail = p["paras"][0][1] if p["paras"] else ""
            note = "此篇亡，底本仅存篇题。"
            if "新校正" in tail:
                note += "新校正" + tail.split("新校正", 1)[1].strip()
            records.append(("note", note, p["no"]))
            continue
        paras = [(t, map_pua(x)) for t, x in p["paras"]]
        jings = [x for t, x in paras if t in (JING, "jing_bai")]
        if jings:
            if paras and paras[0][0] == "jing_bai":
                newj = [punct_from_bai(x) for x in jings]
                src, ratio = "白文本原标点", 1.0
            else:
                # 双源择善：重广本（带标点、无 PUA）主用，白文本备用
                best = None
                for label, txt in (("重广本", zg.get(p["no"], "")),
                                   ("白文本", bai.get(p["no"], {}).get("txt", ""))):
                    if not txt:
                        continue
                    got, r = punctuate(jings, txt)
                    if best is None or r > best[2]:
                        best = (label, got, r)
                if best:
                    src, newj, ratio = best
                else:
                    newj, src, ratio = jings, "无对照", 0.0
            it = iter(newj)
            paras = [(t, next(it) if t in (JING, "jing_bai") else x) for t, x in paras]
            if ratio < 0.90:
                low.append((p["head"], src, ratio))
        else:
            src, ratio = "无经文", 0.0
        for t, x in paras:
            if t == "note":
                records.append(("note", x, p["no"]))
            elif t in (JING, "jing_bai"):
                records.append((JING, x, p["no"]))
            else:
                records.append((ZHU, punctuate_annotation(x), p["no"]))
    if low:
        print("⚠ 句读对齐偏低 %d 篇：" % len(low))
        for h, s, r in low:
            print("   %-20s %s %.4f" % (h, s, r))
    return records


def cn_num(n):
    d = "〇一二三四五六七八九"
    if n <= 10:
        return "十" if n == 10 else d[n]
    if n < 20:
        return "十" + d[n % 10]
    if n < 100:
        return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")
    h, r = divmod(n, 100)
    s = d[h] + "百"
    if r == 0:
        return s
    if r < 10:
        return s + "〇" + d[r]
    return s + cn_num(r)


def read_labels(aux="suwen_quanben.aux"):
    s = open(aux, encoding="utf-8", errors="replace").read()
    out = {}
    for m in re.finditer(r"\\newlabel\{jp:(\d+)\}\{\{([^}]*)\}\{([^}]*)\}", s):
        out[int(m.group(1))] = int(m.group(3))
    return out


def emit(records, out_tex="suwen_quanben.tex", pian=None, labels=None):
    ref = open(REF, encoding="utf-8").read()
    head = ref[:ref.index(r"\begin{document}")]
    head = head.replace(r"\title{春秋左传}[春秋左傳]",
                        r"\title{黄帝内经素问}[黄帝內經素問]")
    head = re.sub(r"\\author\{[^}]*\}", r"\\author{唐·王冰次注}", head, count=1)
    head = head.replace("shukou page number chars = 7",
                        "shukou page number chars = 5")

    extra = r"""
% 阙文方框 □（U+25A1）归入 CJK 字类，用中文字体排（否则落到西文字体缺字）
\xeCJKDeclareCharClass{CJK}{"25A1}

% ===== 素问专用：注文段（棕色小仿宋，接所注经文之后）=====
\ExplSyntaxOn
\NewDocumentCommand { \zhu } { m }
  {
    \hspace*{2em}
    { \chuanfont \fontsize { 8.4mm } { \l__zhvt_baseline_skip_dim } \selectfont
      \renewcommand{\juink}{framebrown} #1 } \\
  }
% 篇末注段：以 \par 收尾，避免满页时 \\ 把空行顶成空白页
\NewDocumentCommand { \zhulast } { m }
  {
    \hspace*{2em}
    { \chuanfont \fontsize { 8.4mm } { \l__zhvt_baseline_skip_dim } \selectfont
      \renewcommand{\juink}{framebrown} #1 } \par
  }
\ExplSyntaxOff

% ===== 书口：鱼尾下「素問」+ 篇名，篇名字面值固化 =====
\ExplSyntaxOn
\cs_set_protected:Nn \__zhvt_set_shukou_content: {
  \setstaticcontents * { title } {
    \vbox_to_ht:nn { \l__zhvt_baseline_skip_dim } {
      \vskip 9.1pt
      \hbox_to_wd:nn { \l__zhvt_shukou_title_height_dim } {
        \hfil
        \rotatebox [ origin = c ] { 90 } {
          \includegraphics [ width = 7mm , height = 33.8mm ] { yshs.png }
        }
        \hfil
      }
    }
  }
  \setdynamiccontents * { page~number } {
    \shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont
    \quad \zhnum { page }
  }
}
\RenewDocumentCommand \chapter { s o m o } {%
  \int_compare:nNnTF { \value{thisframe} } = { 2 }
    { \newpage\newpage }
    { \clearpage }
  \tl_set:Nn \l__zhvt_chapter_title_tl { #3 }
  \setdynamiccontents * { chapter } {
    \shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont
    \hbox to \l__zhvt_shukou_chapter_title_height_dim {
      素問 \quad
      { \fontsize { 23.4 } { \l__zhvt_baseline_skip_dim } \selectfont #3 }
      \hfil
    }
  }
  \skip_horizontal:n { 0pt }
  #3
  \par
  \thispagestyle { empty }
}
\ExplSyntaxOff
"""

    body = [r"\begin{document}", r"\ExplSyntaxOn",
            r"\setdynamiccontents * { chapter } { }",
            r"\ExplSyntaxOff", r"\maketitle"]

    # ===== 卷首总目（并入同一册，独立编号「目一」起，正文页码不受影响）=====
    if pian and labels:
        body.append(r"\clearpage")
        body.append(r"\setcounter{page}{1}")
        body.append(r"\ExplSyntaxOn")
        body.append(r"\setdynamiccontents * { chapter } {")
        body.append(r"  \shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont")
        body.append(r"  \hbox to \l__zhvt_shukou_chapter_title_height_dim {")
        body.append(r"    素問 \quad { \fontsize { 23.4 } { \l__zhvt_baseline_skip_dim } \selectfont 總目 } \hfil")
        body.append(r"  }")
        body.append(r"}")
        body.append(r"\setdynamiccontents * { page~number } {")
        body.append(r"  \shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont")
        body.append(r"  \quad 目 \zhnum { page }")
        body.append(r"}")
        body.append(r"\ExplSyntaxOff")
        body.append(r"\par \hspace{3.5em}黃帝內經素問總目")
        for i, p in enumerate(pian):
            nm = re.sub(r"篇(?:第)?[一二三四五六七八九十]+$", "", map_pua(p["head"]))
            lab = "亡" if p["no"] in ("七十二", "七十三") else cn_num(labels[i])
            pad = "　" * max(0, 6 - len(nm))
            body.append(r"\par \hspace{3.5em}%s%s\hspace{1.5em}%s" % (nm, pad, lab))
        body.append(r"\clearpage")
        body.append(r"\setcounter{page}{1}")     # 正文自「一」起（总目已并入同册）
        body.append(r"\ExplSyntaxOn")
        body.append(r"\setdynamiccontents * { chapter } { }")
        body.append(r"\setdynamiccontents * { page~number } {")
        body.append(r"  \shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont")
        body.append(r"  \quad \zhnum { page }")
        body.append(r"}")
        body.append(r"\ExplSyntaxOff")

    first = True
    chap = 0
    last_content = None          # 上一段正文在 body 中的下标（篇末改 \par 收尾）
    for typ, txt, no in records:
        if typ == "chapter":
            name = re.sub(r"篇(?:第)?[一二三四五六七八九十]+$", "", txt)
            # ★ 篇末段若以 \\ 收尾，满页时会把空行顶到下一物理页 → 空白页
            if last_content is not None:
                if body[last_content].endswith("\\\\"):
                    body[last_content] = body[last_content][:-2] + r"\par"
                elif body[last_content].startswith(r"\zhu{"):
                    body[last_content] = r"\zhulast{" + body[last_content][5:]
            body.append(r"\ExplSyntaxOn")
            body.append(r"\chapter*{%s}" % name)
            body.append(r"\ExplSyntaxOff")
            body.append(r"\label{jp:%d}" % chap)      # 目录页码锚点
            body.append("")
            body.append(r"\vskip 20.4pt")
            chap += 1
            first = True
            continue
        if first:
            if typ != "note":
                body.append(r"\jmark{经}")
                body.append("")
            first = False
        if typ == "note":
            body.append(r"\zhu{%s}" % txt)
        elif typ == JING:
            body.append(r"\hspace*{2em}%s\\" % txt)
        else:
            body.append(r"\zhu{%s}" % txt)
        last_content = len(body) - 1

    body.append(r"\end{document}")
    out = head + extra + "\n".join(body) + "\n"
    open(out_tex, "w", encoding="utf-8").write(out)
    print("生成 %s，%d 字符" % (out_tex, len(out)))



if __name__ == "__main__":
    allp = parse()
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    pians = allp if arg == "all" else allp[:int(arg)]
    name = "suwen_quanben.tex" if arg == "all" else "suwen_try.tex"
    print("篇数", len(pians), "总字",
          sum(len(x) for p in pians for _, x in p["paras"]))
    rec = build(pians)
    if arg == "all":
        for aux in ("suwen_full.aux", "suwen_quanben.aux"):
            if os.path.exists(aux):
                labels = read_labels(aux)
                if len(labels) == len(pians):
                    emit(rec, "suwen_full.tex", pians, labels)
                    print("锚点取自 %s：%d 条" % (aux, len(labels)))
                    print("记录", len(rec),
                          "经", sum(1 for r in rec if r[0] == JING),
                          "注", sum(1 for r in rec if r[0] == ZHU))
                    sys.exit(0)
                print("%s 锚点不足 %d/%d" % (aux, len(labels), len(pians)))
    emit(rec, name)
    print("记录", len(rec),
          "经", sum(1 for r in rec if r[0] == JING),
          "注", sum(1 for r in rec if r[0] == ZHU))
