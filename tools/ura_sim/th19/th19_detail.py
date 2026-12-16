"""TH19 細節量測 (2026-12-10)：血槍一次吸回多少 % 最大 HP、美天的猴子打了全隊多少傷害 (每組 40 局，單一行程)

用法 (在專案根目錄)：python tools/ura_sim/th19/th19_detail.py [每組局數，預設 40]
"""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "ura_sim"))
os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")
import spells as S   # noqa: E402
from Database.ura import combat   # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
M, SS = 0.65, 0.9
dmg = {"monkey": 0, "all": 0}
drain = []
orig_deal, orig_log = combat.deal, combat._log


def deal(run, a, t, m, rng, **kw):
    d = orig_deal(run, a, t, m, rng, **kw)
    if a is not None and a.get("side") == combat.ALLY:
        dmg["all"] += d
    return d


def log(run, text):
    g = re.search(r"🩸 (.+) 吸血 (\d+)", text)
    if g:
        u = next((m for m in run["party"] if m["name"] == g.group(1)), None)
        if u is not None and u["cid"] == "chiyari":
            drain.append(int(g.group(2)) / combat.max_hp(u))
    if "🐒 幫忙攻擊" in text:
        dmg["monkey"] += int(text.rsplit(" ", 1)[-1])
    return orig_log(run, text)


combat.deal, combat._log = deal, log
rng = random.Random(7)
for r in ("SR", "SSR", "UR"):
    drain.clear()
    for _ in range(N):
        S.play([("marisa", "SR", M), ("chiyari", r, M), ("daiyousei", "SR", M)], dict(S.BAGS["重裝"]), rng, 8)
    print(f"血槍 {r} (G 隊 0.65)：放 {len(drain)} 次，一次平均吸回最大 HP 的 {sum(drain) / max(1, len(drain)):.0%}"
          f"，中位 {sorted(drain)[len(drain) // 2] if drain else 0:.0%}")
for name, team in (("A 魔理沙SR/美鈴SR/美天SR 0.65", [("marisa", "SR", M), ("meiling", "SR", M), ("biten", "SR", M)]),
                   ("A 魔理沙SR/美鈴SR/美天SSR 0.65", [("marisa", "SR", M), ("meiling", "SR", M), ("biten", "SSR", M)]),
                   ("DS 芙蘭UR/夢子SSR/美天SSR 0.9", [("flandre", "UR", SS), ("yumeko", "SSR", SS), ("biten", "SSR", SS)])):
    dmg["monkey"] = dmg["all"] = 0
    for _ in range(N):
        S.play(team, dict(S.BAGS["重裝"]), rng, 8)
    print(f"{name}：猴子的傷害佔全隊 {dmg['monkey'] / max(1, dmg['all']):.0%}")
