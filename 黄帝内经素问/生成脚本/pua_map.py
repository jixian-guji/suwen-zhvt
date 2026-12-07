# -*- coding: utf-8 -*-
r"""《黄帝内经素问》四库本 PUA 字形映射表
来源与依据：
  1) 经文 PUA：底本前半白文本 81 篇同文对校（difflib 逐字对齐，见 resolve_pua.py）；
  2) 注文 PUA：医藏 790 种文献同文旁证（见 evidence_pua.py）+ 文义判定；
  3) 同一 PUA 码在经、注中对应异字者，按上下文分流（见 CONTEXT）。
存疑字（旁证与文义均不强者）已在 校勘_PUA存疑表.md 中列明，供覆核。
"""
import re

# 单字映射（码 → 通行字）
PUA_BASE = {
    "\ue7b5": "候", "\uea20": "玄", "\ue6a2": "雨", "\ueb8e": "弦",
    "\uec93": "淫", "\uef6e": "扬", "\uef2e": "鼽", "\ued3f": "眩",
    "\uec30": "腰", "\ue3cc": "冥", "\ue6af": "囟", "\uec1a": "臾",
    "\uedab": "弦", "\uef6b": "疡", "\uef3f": "搏", "\ue57d": "膂",
    "\uea5b": "传", "\ue414": "嚏", "\ue5cd": "癃", "\ue1be": "痿",
    "\uec41": "枣", "\ued28": "疟", "\ueb91": "发", "\ueb97": "形",
    "\ue1b4": "鼻", "\ue805": "冥", "\ue1a2": "眚", "\ue645": "紧",
    "\ue898": "瓜", "\ue408": "嗽", "\uec48": "权", "\uee60": "蒙",
    "\ueafe": "卵", "\uec95": "滑", "\ued41": "脊", "\uecf0": "说",
    "\ue8aa": "恶", "\ue14a": "瞬", "\ued7f": "冥", "\uee9c": "逆",
    "\ue7ec": "瘛", "\ued6a": "复", "\ueed7": "关", "\ueca5": "溜",
    "\ued6b": "褊", "\ueeef": "霪", "\uea36": "殊", "\uea57": "遍",
    "\ueb4d": "蚩", "\uebad": "本", "\ued26": "疿", "\ueda3": "粱",
    "\uec55": "郁", "\uebbc": "渎", "\ued2f": "疠", "\uee38": "蚕",
    "\uef34": "脱", "\uebb8": "博", "\uebb1": "息", "\ueef0": "灵",
    "\uec25": "脉", "\ueaab": "毅", "\ueb28": "管", "\uebd9": "泻",
    "\uebd5": "扪", "\uec0c": "甚", "\uec53": "郁", "\ueb13": "误",
    "\ueb6d": "庚", "\uee39": "恶", "\uef3b": "逆", "\ueea1": "抵",
    "\ue04e": "逆", "\ueb64": "带", "\ue7af": "甘", "\uee6e": "颐",
    "\uef03": "饥", "\uee51": "诊", "\uef5b": "鬼", "\ued7b": "迹",
    "\uedb6": "缚", "\ueb86": "旋", "\uebf8": "肃", "\ue730": "龟",
    "\ueb08": "卷", "\ue7b6": "候", "\ueb25": "孤", "\ued8d": "笑",
    "\uebb7": "慄", "\ued2e": "颓", "\uec7c": "窅", "\ueb9d": "衒",
}

# 同码异字：按后文（或前文）分流
CONTEXT = [
    # 隂阳「冲冲」积传为一 / 「惊」则心无所倚
    ("\ue7e8", lambda pre, nxt: "惊" if nxt.startswith("则心") else "冲"),
    # 「崩」中 / 「掣」引、掣读为导
    ("\ue7e9", lambda pre, nxt: "掣" if nxt[:1] in ("引", "读", "作") else "崩"),
    # 目内「眦」上额交巅 / 三日「背」膂筋痛
    ("\uec2a", lambda pre, nxt: "眦" if nxt.startswith("上额") else "背"),
    # 此大「经」谓大经之气 / 中分应「气」交天地之气
    ("\uec67", lambda pre, nxt: "经" if nxt.startswith("谓") else "气"),
]


def map_pua(s):
    """按表替换 PUA；同码异字按上下文分流。"""
    if not any(0xE000 <= ord(c) <= 0xF8FF for c in s):
        return s
    out = []
    for i, ch in enumerate(s):
        if not (0xE000 <= ord(ch) <= 0xF8FF):
            out.append(ch)
            continue
        pick = None
        for code, fn in CONTEXT:
            if ch == code:
                pick = fn(s[max(0, i - 3):i], s[i + 1:i + 4])
                break
        out.append(pick or PUA_BASE.get(ch, ch))
    return "".join(out)


# 兼容旧接口
PUA = PUA_BASE


def residual(s):
    return [c for c in s if 0xE000 <= ord(c) <= 0xF8FF]


if __name__ == "__main__":
    import json
    pian = json.load(open("pian.json", encoding="utf-8"))
    left = []
    for p in pian:
        for tp, t in p["paras"]:
            left += residual(map_pua(t))
    print("映射后残留 PUA", len(left))
    print("表单条数", len(PUA_BASE), "上下文规则", len(CONTEXT))
