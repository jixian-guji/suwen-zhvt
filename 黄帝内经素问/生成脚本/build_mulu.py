# -*- coding: utf-8 -*-
r"""《黄帝内经素问》卷首总目 · 独立目录册
页码取自正文 .aux 的 \label{jp:N}（flowfram 里 \zhnum{page} 展开偏早，不可信）。
目录册独立编号：封面「一」丢弃，目录页从「目一」起。
"""
import re
import os
import sys
import json
import subprocess

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)

TEX = "suwen_quanben.tex"
MULU = "mulu_suwen"
PAGE_CHARS = "〇一二三四五六七八九十百"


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


def read_labels():
    s = open("suwen_quanben.aux", encoding="utf-8", errors="replace").read()
    out = {}
    for m in re.finditer(r"\\newlabel\{jp:(\d+)\}\{\{([^}]*)\}\{([^}]*)\}", s):
        out[int(m.group(1))] = int(m.group(3))
    return out


def main():
    pian = json.load(open("pian.json", encoding="utf-8"))
    labels = read_labels()
    if len(labels) < len(pian):
        sys.exit("标签不足：%d/%d" % (len(labels), len(pian)))

    tex = open(TEX, encoding="utf-8").read()
    head = tex[:tex.index(r"\begin{document}")]
    # 目录册页码加「目」前缀（独立编号）
    head = head.replace(r"\quad \zhnum { page }", r"\quad 目 \zhnum { page }", 1)

    # 条目：篇名补足 6 字位 + 1.5em + 页码
    rows = [r"\par \hspace{3.5em}黄帝內經素問總目"]
    for i, p in enumerate(pian):
        nm = re.sub(r"篇(?:第)?[一二三四五六七八九十]+$", "", p["head"])
        page = labels[i]
        label = cn_num(page)
        if p["no"] in ("七十二", "七十三"):
            label = "亡"
        pad = "　" * max(0, 6 - len(nm))
        rows.append(r"\par \hspace{3.5em}%s%s\hspace{1.5em}%s" % (nm, pad, label))

    chapter_box = (
        r"\setdynamiccontents * { chapter } {"
        "\n  " r"\shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont"
        "\n  " r"\hbox to \l__zhvt_shukou_chapter_title_height_dim {"
        "\n    " r"素問 \quad { \fontsize { 23.4 } { \l__zhvt_baseline_skip_dim } \selectfont 總目 } \hfil"
        "\n  }"
        "\n}"
    )

    body = [
        r"\begin{document}",
        r"\ExplSyntaxOn",
        r"\setdynamiccontents * { chapter } { }",
        r"\ExplSyntaxOff",
        r"\maketitle",                       # 占位封面，装配时丢弃
        r"\clearpage",
        r"\setcounter{page}{1}",
        r"\ExplSyntaxOn",
        chapter_box,
        r"\ExplSyntaxOff",
        "\n".join(rows),
        r"\end{document}",
    ]
    out = head + "\n".join(body) + "\n"
    open(MULU + ".tex", "w", encoding="utf-8").write(out)
    print("生成", MULU + ".tex", "条目", len(rows))

    cmd = ["xelatex", "-cnf-line=pool_size=20000000", "-interaction=nonstopmode",
           "-halt-on-error", "-jobname=" + MULU, MULU + ".tex"]
    for i in (1, 2):
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        if r.returncode:
            print(open(MULU + ".log", encoding="utf-8", errors="replace").read()[-2500:])
            sys.exit("编译失败")
    r = subprocess.run(["pdfinfo", MULU + ".pdf"], capture_output=True)
    m = re.search(r"Pages:\s+(\d+)", r.stdout.decode("utf-8", "replace"))
    print("目录册页数", m.group(1))


if __name__ == "__main__":
    main()
