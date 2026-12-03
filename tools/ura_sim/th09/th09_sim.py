"""TH09 花映塚數值模擬 (2026-11-30)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程，主題 / 數值的修改不會帶到下一組)

用法 (在專案根目錄)：python tools/ura_sim/th09/th09_sim.py [每格局數，預設 200] [輸出前綴]
結果印在畫面上，另存 tools/ura_sim/th09/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、每位一局放幾次符卡、新機制觸發幾次 (有罪加成、太陽花田反擊)。
「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉新機制那一段 (看那一招在模擬裡值多少)。
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th09_sim"
EVENTS = {"guilty": "有罪的", "counter": "反擊", "dodge": "閃開了"}


def job(args):
    T.EVENTS = EVENTS
    return T.job(args)


def without(cid, drop):
    """符卡拿掉 drop 那一段 (狀態 id / do / 效果裡的欄位)"""
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    effs = []
    for e in data.spells()[cid]["effects"]:
        if e.get("status") == drop or e["do"] == drop:
            continue
        effs.append({k: v for k, v in e.items() if k != drop})
    return {cid: {"effects": effs}}


M, S, U = T.M, T.S, T.U
A, G, C, D, E, B = T.A, T.G, T.C, T.D, T.E, T.B
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]   # 靈夢隊換靈夢
TEAMS = {
    # 對照
    "A 一般隊 魔理沙SR": T.TEAMS["A 一般隊 魔理沙SR"],
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·莉格露SR": T.TEAMS["C·莉格露SR"],
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·妖夢UR": T.TEAMS["D·妖夢UR"],
    "D·妹紅UR": T.TEAMS["D·妹紅UR"],
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "E·輝夜LR": T.TEAMS["E·輝夜LR"],
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "B·輝夜SSR": T.TEAMS["B·輝夜SSR"],
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·愛麗絲SSR": G(("alice_th07", "SSR", M)),
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·紫UR": RT(("yukari", "UR", S)),
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·米斯蒂婭SR": T.TEAMS["A·米斯蒂婭SR"],
    # 📷 文 (SR～UR)
    "A·文SR (對照魔理沙SR)": [("aya", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    "D·文UR": D(("aya", "UR", S)),
    # ⚖️ 映姬 (SSR～LR)
    "D·映姬UR": D(("eiki", "UR", S)),
    "E·映姬LR": E(("eiki", "LR", U)),
    "B·映姬SSR": B(("eiki", "SSR", M)),
    "S 審判 映姬SSR/梅蒂欣SR/雪與舞SR": [("eiki", "SSR", M), ("medicine", "SR", M), ("yuki_mai", "SR", M)],
    "S·對照 琪露諾SR/梅蒂欣SR/雪與舞SR": [("cirno", "SR", M), ("medicine", "SR", M), ("yuki_mai", "SR", M)],
    # 🌻 幽香 (SSR～LR，第一位 LR 守護者)
    "G·幽香SSR": G(("yuuka", "SSR", M)),
    "D2 強隊換守護 芙蘭UR/幽香UR/大妖精SR": [("flandre", "UR", S), ("yuuka", "UR", S), ("daiyousei", "SR", S)],
    "T 頂尖+守護 神綺LR/幽香LR/大妖精SR": [("shinki", "LR", U), ("yuuka", "LR", U), ("daiyousei", "SR", U)],
    "T·對照 神綺LR/夢子SSR/大妖精SR 1.0": [("shinki", "LR", U), ("yumeko", "SSR", U), ("daiyousei", "SR", U)],
    # 🧪 梅蒂欣 (R～SSR)
    "C·梅蒂欣SR": C(("medicine", "SR", M)),
    # 🛶 小町 (SR～UR)
    "A·小町SR": A(("komachi", "SR", M)),
    "R·小町UR": RT(("komachi", "UR", S)),
    # 🌻 花映塚隊
    "H 花映塚 映姬SSR/幽香SSR/小町SR": [("eiki", "SSR", M), ("yuuka", "SSR", M), ("komachi", "SR", M)],
    "H2 0.9 映姬UR/幽香UR/文SSR": [("eiki", "UR", S), ("yuuka", "UR", S), ("aya", "SSR", S)],
    "H3 頂尖 映姬LR/幽香LR/永琳LR": [("eiki", "LR", U), ("yuuka", "LR", U), ("eirin", "LR", U)],
}
HIGAN = ["A 一般隊 魔理沙SR", "D 強隊 芙蘭UR", "E 頂尖 神綺LR", "B 全體隊 琪露諾SR", "G·美鈴SR",
         "A·文SR (對照魔理沙SR)", "D·文UR", "D·映姬UR", "E·映姬LR", "B·映姬SSR", "G·幽香SSR", "D2 強隊換守護 芙蘭UR/幽香UR/大妖精SR",
         "C·梅蒂欣SR", "A·小町SR", "H 花映塚 映姬SSR/幽香SSR/小町SR", "H2 0.9 映姬UR/幽香UR/文SSR"]
AOE = ["B 全體隊 琪露諾SR", "B·映姬SSR", "D·映姬UR", "E·映姬LR", "S 審判 映姬SSR/梅蒂欣SR/雪與舞SR"]
DEEP = ["E 頂尖 神綺LR", "E·映姬LR", "T 頂尖+守護 神綺LR/幽香LR/大妖精SR", "T·對照 神綺LR/夢子SSR/大妖精SR 1.0",
        "H3 頂尖 映姬LR/幽香LR/永琳LR"]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 只比整招不放))
    ("A·文SR (對照魔理沙SR)", "aya", "scoop"),
    ("D·文UR", "aya", "scoop"),
    ("S 審判 映姬SSR/梅蒂欣SR/雪與舞SR", "eiki", "guilty"),
    ("S 審判 映姬SSR/梅蒂欣SR/雪與舞SR", "medicine", None),
    ("D·映姬UR", "eiki", "guilty"),
    ("G·幽香SSR", "yuuka", "sunflower_field"),
    ("D2 強隊換守護 芙蘭UR/幽香UR/大妖精SR", "yuuka", "sunflower_field"),
    ("C·梅蒂欣SR", "medicine", "lily_poison"),
    ("A·小町SR", "komachi", "shorten_distance"),
]

if __name__ == "__main__":
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "higan", False, None, [], 8, 2000 + i) for i, n in enumerate(HIGAN)]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    for i, (n, cid, drop) in enumerate(ABLATE):
        seed = 1000 + list(TEAMS).index(n)   # 跟上面照常那一格同一個 seed
        jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = ("彼岸" if r["theme"] == "higan" else "隨機") + (" 單BOSS也放全體" if r["aoe"] else "") \
            + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "")
        lines.append(f"{tag:<16}{r['name']:<46} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 " + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))
