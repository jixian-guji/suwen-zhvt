# -*- coding: utf-8 -*-
r"""全本验收：① 零丢字（底本 vs 生成 tex 逐字多重集合对校）② 缺字 ③ 空页 ④ 溢出。"""
import re
import json
import collections
import subprocess

TEX = "suwen_full.tex"
PDF = "suwen_full.pdf"
LOG = "suwen_full.log"
PUNCT = set("，。；：？！、”“‘’（）【】《》〈〉·…—　 \t\u3000")


def base_chars():
    pian = json.load(open("pian.json", encoding="utf-8"))
    from pua_map import map_pua
    c = collections.Counter()
    for p in pian:
        for typ, t in p["paras"]:
            for ch in map_pua(t):
                if ch not in PUNCT:
                    c[ch] += 1
    return c


def tex_chars():
    s = open(TEX, encoding="utf-8").read()
    body = s[s.index(r"\begin{document}"):]
    # 正文段：\hspace*{2em}…（\\ 或 \par 收尾）；注段：\zhu{…} / \zhulast{…}
    c = collections.Counter()
    for m in re.finditer(r"\\hspace\*\{2em\}(.*?)(?:\\\\|\\par|\r?\n)", body):
        for ch in re.sub(r"\\[a-zA-Z]+", "", m.group(1)):
            if ch not in PUNCT:
                c[ch] += 1
    for m in re.finditer(r"\\(?:zhu|zhulast)\{(.*?)\}\s*\n", body):
        for ch in re.sub(r"\\[a-zA-Z]+", "", m.group(1)):
            if ch not in PUNCT:
                c[ch] += 1
    return c


def run(*args):
    r = subprocess.run(list(args), capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def pdf_pages():
    m = re.search(r"Pages:\s+(\d+)", run("pdfinfo", PDF))
    return int(m.group(1)) if m else 0


def page_texts():
    txt = run("pdftotext", PDF, "-")
    return ["".join(x.split()) for x in txt.split("\f")]


if __name__ == "__main__":
    b, t = base_chars(), tex_chars()
    miss = b - t
    extra = t - b
    print("底本字数", sum(b.values()), "生成字数", sum(t.values()))
    print("丢字种类", len(miss), "丢字实例", sum(miss.values()))
    for ch, n in miss.most_common(12):
        print("   缺 %r x%d" % (ch, n))
    print("多出种类", len(extra), "多出实例", sum(extra.values()))
    for ch, n in extra.most_common(12):
        print("   多 %r x%d" % (ch, n))

    n = pdf_pages()
    print("PDF 页数", n)
    pages = page_texts()
    empt = [(i + 1, len(x)) for i, x in enumerate(pages) if len(x) < 40]
    print("近空页", empt)
    log = open(LOG, encoding="utf-8", errors="replace").read()
    print("Missing character 次数", log.count("Missing character"))
    print("Overfull 次数", log.count("Overfull \\hbox"))
