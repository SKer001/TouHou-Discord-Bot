"""🎪 活動 BOSS 調強度 (2026-12-07 春雪・西行妖；2026-12-17 永夜・八意永琳)：用 fest_battle.py 的 job()，只換 BOSS 的招式數字，跟其他活動 BOSS 比

用法 (在專案根目錄)：python tools/ura_sim/fest/fest_battle_var.py [每格場數，預設 300] [th07 / th08，預設 th08]
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fest_battle as FB   # noqa: E402

WHICH = sys.argv[2] if len(sys.argv) > 2 else "th08"
TARGETS = {   # 活動 ➔ (活動 id, BOSS, 名字, {方案名稱 ➔ {招式 id: {欄位: 值}}})
    "th07": ("th07_spring_snow", "snow_saigyou_ayakashi", "西行妖", {
        "照設計 (櫻吹雪 1.0、吸 10% 冷卻 6、滿開 ATK +25%)": {},
        "櫻吹雪 1.2": {"sumizome_blizzard": {"mult": 1.2}},
        "櫻吹雪 1.2、滿開 ATK +40%": {"sumizome_blizzard": {"mult": 1.2}, "full_bloom": {"status_value": 0.4}},
        "櫻吹雪 1.3、吸 15% 冷卻 5": {"sumizome_blizzard": {"mult": 1.3}, "absorb_spring": {"value": 0.15, "cd": 5}},
    }),
    "th08": ("th08_endless_night", "night_eirin", "永琳", {
        "照設計 (阿波羅 1.0、天文 1.8+夜盲、藥 10% 冷卻 6、天網 1.3)": {},
        "天文 1.5": {"astronomic_burial": {"mult": 1.5}},
        "阿波羅 0.9": {"apollo_13": {"mult": 0.9}},
        "天網 1.2": {"heaven_spider_net": {"mult": 1.2}},
        "藥 冷卻 8": {"hourai_drug": {"cd": 8}},
        "阿波羅 0.9、天網 1.2": {"apollo_13": {"mult": 0.9}, "heaven_spider_net": {"mult": 1.2}},
        "天文 1.5、藥 冷卻 8": {"astronomic_burial": {"mult": 1.5}, "hourai_drug": {"cd": 8}},
    }),
}
FEST_ID, BOSS, BNAME, VARIANTS = TARGETS[WHICH]


def job(args):
    label, team, fest, zone, kind, seed, patch = args
    if patch:
        sys.path.insert(0, FB.ROOT)
        os.chdir(FB.ROOT)
        os.environ.setdefault("SHOW_UNRELEASED", "1")
        from Database.ura import data
        for sk in data.enemies()[BOSS]["skills"]:   # enemies() 有快取，改了這個行程裡都看得到
            sk.update(patch.get(sk["id"], {}))
    return FB.job((label, team, fest, zone, kind, seed))


if __name__ == "__main__":
    jobs = []
    teams = (("一般隊 SR 0.65", FB.A, (1, 3)), ("強隊 UR 0.9", FB.D, (5, 7)))
    if WHICH == "th08":
        teams += (("斥候隊 SR 0.65", FB.AS, (3,)),)
    for team_name, team, zones in teams:
        for zone in zones:
            seed = 100 * zone + 4
            jobs.append((f"{team_name} 第 {zone} 區 紅霧・芙蘭", team, "th06_scarlet_mist", zone, "boss", seed, None))
            if WHICH == "th08":
                jobs.append((f"{team_name} 第 {zone} 區 春雪・西行妖", team, "th07_spring_snow", zone, "boss", seed, None))
            for vname, patch in VARIANTS.items():
                jobs.append((f"{team_name} 第 {zone} 區 {BNAME} {vname}", team, FEST_ID, zone, "boss", seed, patch))
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    for r in res:
        print(f"{r['label']}：勝 {r['win']:.0%}・剩血 {r['hp']:.0%}")
