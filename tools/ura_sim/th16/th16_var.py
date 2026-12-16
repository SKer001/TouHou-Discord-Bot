"""TH16 補跑 (2026-12-16，玩法 session 子代理)：舞的 B 點 / 冷卻、小町 UR 對照、背景舞者合奏是誰在出力 (給使用者選，還沒改資料)

用法 (在專案根目錄)：SIM_WORKERS=3 python tools/ura_sim/th16/th16_var.py [每格局數，預設 200]
結果印在畫面上，另存 tools/ura_sim/th16/out/th16_var_out.json / .txt (不要 commit)。
每格跟 th16_sim.py 照常那一格同一個 seed (同一隊、同一串亂數)，只差下面寫的地方：
  v1 = 舞的 B 點 / 冷卻 8 / 4 ➔ 6 / 3 (跟大妖精一樣)，回血、強化・ATK 照設計
  v2 = 舞的冷卻 4 ➔ 3，B 點照設計 8
  拿掉 buff_atk = 舞只回血 (強隊補師位看 ATK + 值多少)
  R·小町UR = 嚮導 UR 靈夢隊的小町 (成美、里乃同類型的對照；跟 R·成美UR 同一個 seed)
  W3 關掉合奏 + 只放大舞 / 里乃 = 合奏 × 1.2 只給其中一位 (看合奏是誰在出力)
  v1n = v1 再關掉合奏 (只跑兩組 💃 合奏隊；第 2 批 TH16_VAR=v1n)
只跑某幾個：TH16_VAR=名字裡的字 (逗號分隔)，輸出檔名變成 th16_var_<字>_out.*
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th16_sim as S   # noqa: E402

V1 = {"teireida_mai": {"b": 6, "cd": 3}}
V2 = {"teireida_mai": {"cd": 3}}
MAI_X12 = {"teireida_mai": {"tiers": [{"h": 0.36, "a": 0.18}, {"h": 0.42, "a": 0.24}, {"h": 0.48, "a": 0.3}]}}
SATONO_X12 = {"satono": {"tiers": [{"s": 36, "b": 2.4}, {"s": 48, "b": 3.6}, {"s": 60, "b": 4.8}]}}
W2 = "W2 背景舞者 芙蘭UR/里乃UR/舞UR 0.9"
W3 = "W3 後戶 隱岐奈LR/里乃UR/舞UR 1.0"
RT_KOMACHI = [("komachi", "UR", S.S), ("meiling", "SSR", S.S), ("daiyousei", "SR", S.S)]


def all_jobs():
    names = list(S.TEAMS)
    seed = lambda n: 1000 + names.index(n)   # noqa: E731
    jobs = []
    for n in ("A·舞SR", "A·舞UR", "DS·舞UR", W2, W3):
        jobs.append((f"{n} | v1 舞 6B/冷卻3", S.TEAMS[n], "", False, V1, [], 8, seed(n)))
    for n in ("A·舞SR", "A·舞UR", "DS·舞UR"):
        jobs.append((f"{n} | v2 舞 8B/冷卻3", S.TEAMS[n], "", False, V2, [], 8, seed(n)))
    jobs.append(("DS·舞UR | 拿掉 teireida_mai 的 buff_atk", S.TEAMS["DS·舞UR"], "", False,
                 S.without("teireida_mai", "buff_atk"), [], 8, seed("DS·舞UR")))
    jobs.append(("R·小町UR", RT_KOMACHI, "", False, None, [], 8, seed("R·成美UR")))
    jobs.append((f"{W3} | 關掉合奏、只放大舞", S.TEAMS[W3], "", False, MAI_X12, ["no_ensemble"], 8, seed(W3)))
    jobs.append((f"{W3} | 關掉合奏、只放大里乃", S.TEAMS[W3], "", False, SATONO_X12, ["no_ensemble"], 8, seed(W3)))
    for n in (W2, W3):   # 第 2 批 (TH16_VAR=v1n)：v1 再關掉合奏，看 v1 之後合奏值多少
        jobs.append((f"{n} | v1n 舞 6B/冷卻3、關掉合奏", S.TEAMS[n], "", False, V1, ["no_ensemble"], 8, seed(n)))
    return jobs


if __name__ == "__main__":
    only = [x for x in os.environ.get("TH16_VAR", "").split(",") if x]
    jobs = [j for j in all_jobs() if not only or any(k in j[0] for k in only)]
    print(f"{len(jobs)} 格 × {S.T.N} 局", flush=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 3), max_tasks_per_child=1) as ex:
        res = list(ex.map(S.job, jobs))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    prefix = "th16_var" + ("_" + "_".join(only) if only else "")
    with open(os.path.join(HERE, "out", f"{prefix}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = "".join(f" [{x}]" for x in r["rules"])
        lines.append(f"{r['name']:<52}{tag} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{prefix}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))
