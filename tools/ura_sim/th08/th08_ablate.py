"""TH08 永夜抄・每招符卡 / 新機制值多少 (2026-11-30)：同一隊同一個 seed，比「照常」「整招不放」「拿掉新機制那一段」

用法 (在專案根目錄)：python tools/ura_sim/th08/th08_ablate.py [每格局數，預設 200] [輸出前綴]
輸出 tools/ura_sim/th08/out/<前綴>_out.txt (不要 commit)。平均關數 = 一局平均走到第幾關 (比打完第幾區細)。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th08_ablate"
M, S, U = T.M, T.S, T.U
OFF = {"b": 999}   # B 點永遠不夠 = 整招不放


def effects_without(cid, *drop):
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    return {cid: {"effects": [e for e in data.spells()[cid]["effects"] if e.get("status") not in drop and e["do"] not in drop]}}


# (隊伍名稱, 隊伍, 符卡是誰的, 拿掉哪一段 (None = 只比整招不放))
CASES = [
    ("G·慧音SR", T.TEAMS["G·慧音SR"], "keine", None),
    ("G·慧音UR (白澤)", T.TEAMS["G·慧音UR (白澤)"], "keine", "cleanse_all"),
    ("A·永琳SSR", T.TEAMS["A·永琳SSR"], "eirin", "hourai_elixir"),
    ("N2 頂尖 妹紅LR/蕾米莉亞LR/永琳LR", T.TEAMS["N2 頂尖 妹紅LR/蕾米莉亞LR/永琳LR"], "eirin", "hourai_elixir"),
    ("C·莉格露SR", T.TEAMS["C·莉格露SR"], "wriggle", "debuff_def"),
    ("C·鈴仙SR", T.TEAMS["C·鈴仙SR"], "reisen", None),
    ("F2 永遠亭 0.9 輝夜UR/永琳UR/鈴仙SSR", T.TEAMS["F2 永遠亭 0.9 輝夜UR/永琳UR/鈴仙SSR"], "reisen", None),
    ("A·米斯蒂婭SR", T.TEAMS["A·米斯蒂婭SR"], "mystia", "night_blind"),
    ("A·因幡帝SR", T.TEAMS["A·因幡帝SR"], "tewi", "clover"),
    ("D·輝夜UR", T.TEAMS["D·輝夜UR"], "kaguya", "extend"),
    ("B·輝夜SSR", T.TEAMS["B·輝夜SSR"], "kaguya", "extend"),
    ("M 輝夜SSR/梅露蘭SR/美鈴SR (延長強化)", T.TEAMS["M 輝夜SSR/梅露蘭SR/美鈴SR (延長強化)"], "kaguya", "extend"),
    ("D·妹紅UR", T.TEAMS["D·妹紅UR"], "mokou", "phoenix"),
    ("E·妹紅LR", T.TEAMS["E·妹紅LR"], "mokou", "phoenix"),
]
CONTROLS = {   # 永琳的對照：全隊回血的雪與舞放進同一個位置
    "E·雪與舞SR (神綺LR/蕾米LR/雪與舞SR 1.0)": [("shinki", "LR", U), ("remilia", "LR", U), ("yuki_mai", "SR", U)],
    "E·永琳LR (神綺LR/蕾米LR/永琳LR 1.0)": [("shinki", "LR", U), ("remilia", "LR", U), ("eirin", "LR", U)],
    "E 頂尖 神綺LR (大妖精SR 1.0)": T.TEAMS["E 頂尖 神綺LR"],
    "D·雪與舞SR (芙蘭UR/夢子SSR/雪與舞SR 0.9)": [("flandre", "UR", S), ("yumeko", "SSR", S), ("yuki_mai", "SR", S)],
    "D·永琳UR (芙蘭UR/夢子SSR/永琳UR 0.9)": [("flandre", "UR", S), ("yumeko", "SSR", S), ("eirin", "UR", S)],
    "D 強隊 芙蘭UR (大妖精SR 0.9)": T.TEAMS["D 強隊 芙蘭UR"],
}

if __name__ == "__main__":
    jobs = []
    for i, (name, team, cid, drop) in enumerate(CASES):
        seed = 6000 + i
        jobs.append((f"{name} | 照常", team, "", False, None, [], 8, seed))
        jobs.append((f"{name} | {cid} 整招不放", team, "", False, {cid: OFF}, [], 8, seed))
        if drop:
            jobs.append((f"{name} | 拿掉 {drop}", team, "", False, effects_without(cid, drop), [], 8, seed))
    for i, (name, team) in enumerate(CONTROLS.items()):
        jobs.append((name, team, "", False, None, [], 8, 7000 + i // 3))   # 同一組 (E / D) 同一個 seed
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(T.job, jobs))
    lines = [f"{r['name']:<56} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
             + "  符卡/局 " + "、".join(f"{k} {v}" for k, v in r["casts"].items())
             + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else "") for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))
