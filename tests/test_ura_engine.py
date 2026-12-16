"""🌀 裏世界引擎 (Database/ura/)：公式、狀態效果、戰鬥、地圖、背包、結算 (純邏輯，不碰資料庫)"""
import json, math, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 測試預設看得到未公開卡池 (Utils/config.py)
from Database.ura import combat, data, rules, status, run as R

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

class Rng(random.Random):
    """random() 照順序給 values (給完用 last)，其他照 random.Random"""
    def __init__(s, values=(), last=0.99, seed=1):
        super().__init__(seed); s.values = list(values); s.last = last
    def random(s): return s.values.pop(0) if s.values else s.last
    def uniform(s, a, b): return 1.0

chars = data.characters()
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def new(team=(("marisa", "SR"), ("meiling", "SR"), ("daiyousei", "SR")), bag=None, seed="s1", rng=None):
    return R.new_run(seed, [card(c, r, i=i) for i, (c, r) in enumerate(team)], bag or {}, 0, rng or random.Random(5))

# ---------------- 資料 ----------------
check("133 characters", len(chars) == 133 and all(c["class"] in rules.CLASS_NAMES for c in chars.values()))
# 🌸 TH07 妖妖夢 (2026-11-24)：11 位，職業 攻擊 3 / 守護 2 / 輔助 2 / 斥候 2 / 嚮導 2；base_stats 在職業數值 ±10% 內
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
th07 = {c: chars[c] for c in {"lily_white", "letty", "chen", "alice_th07", "lunasa", "merlin", "lyrica", "youmu", "yuyuko", "ran", "yukari"}}
check("th07 classes", sorted(c["class"] for c in th07.values()) == sorted(["atk"] * 3 + ["guard"] * 2 + ["sup"] * 2 + ["scout"] * 2 + ["guide"] * 2))
check("th07 base ±10%", all(abs(c["base"][k] / CLASS_BASE[c["class"]][i] - 1) <= 0.1 + 1e-9
                            for c in th07.values() for i, k in enumerate(("hp", "atk", "def"))))
check("all base ±10%", all(abs(c["base"][k] / CLASS_BASE[c["class"]][i] - 1) <= 0.1 + 1e-9
                           for c in chars.values() for i, k in enumerate(("hp", "atk", "def"))))
check("every character has a spell", set(data.spells()) == set(chars))
check("spell statuses exist", all(e.get("status") is None or e["status"] in data.statuses()
                                  for s in data.spells().values() for e in s["effects"]))
check("enemy statuses exist", all(sk.get("status") is None or sk["status"] in data.statuses()
                                  for e in data.enemies().values() for sk in e["skills"]))
check("relic statuses exist", all(r.get("passive") is None or r["passive"] in data.statuses() for r in data.relics().values()))
check("item statuses exist", all(i["effect"].get("status") is None or i["effect"]["status"] in data.statuses() for i in data.items().values()))
check("15 treasures zone 1", [len(v) for v in data.treasures(1).values()] == [4, 3, 3, 2, 2, 1])
base_events = {k: e for k, e in data.events().items() if not e.get("fest")}
check("15 events", len(base_events) == 15 and sorted(e["type"] for e in base_events.values()).count("good") == 5)
check("10 relics", len(data.base_relics()) == 10)
# 🎪 紅霧異變的裏世界內容 (活動檔 "ura") 併進來，帶 fest 標記
F = "th06_scarlet_mist"
check("fest loaded", F in data.fests() and data.fests()[F]["boss"] == "scarlet_flandre")
check("fest events tagged", sorted(k for k, e in data.events().items() if e.get("fest") == F) == ["fest_imp_deal", "fest_maid_tea", "fest_thick_mist"])
check("fest relics tagged", sorted(k for k, r in data.relics().items() if r.get("fest") == F) == ["fest_maid_watch", "fest_vampire_pact"])
check("fest treasures SSR+", set(data.fest_treasures(F)) == {"SSR", "UR", "LR"} and data.treasure_info("fest_gungnir_shard")["zone_key"] == f"fest:{F}")
check("fest statuses / enemies", {"fest_scarlet_mist", "fest_quad", "fest_vampire"} <= set(data.statuses())
      and {"scarlet_fairy", "vampire_bat", "rogue_grimoire", "fairy_maid_chief", "scarlet_flandre"} <= set(data.enemies()))
bad_refs = [s["status"] for e in data.enemies().values() for s in e.get("skills", []) if s.get("status") and s["status"] not in data.statuses()]
check(f"enemy skill statuses exist {bad_refs}", not bad_refs)
check("zones", [z["name"] for z in data.zones()] == ["迷途竹林", "魔界", "妖怪之山", "冥界", "彼岸"] and data.zone_info(6)["id"] == "bamboo")
from Database import shrine_data
check("zone materials exist", all(m in [x[0] for x in shrine_data.MATERIAL_ITEMS] for m in data.zone_info(1)["materials"]))
# 🌌 魔界 (2026-11-21)：自己的名單，不再借竹林
mk = data.zone_by_id("makai")
check("makai own roster", not mk["borrowed"] and mk["treasure_zone"] == "makai" and mk["boss"] == "ura_shinki"
      and mk["normals"] == ["makai_wanderer", "floating_eye", "makai_statue"] and mk["elite"] == "greater_demon")
check("makai materials", mk["materials"] == ["mat_wild_berry", "mat_butter", "mat_milk", "mat_coffee_bean", "mat_ice"])
check("makai 15 treasures", [len(v) for v in data.theme_treasures(mk).values()] == [4, 3, 3, 2, 2, 1])
mats = [x[0] for x in shrine_data.MATERIAL_ITEMS]
real = [z for z in data.zones() if not z["borrowed"]]
check("real zones: enemies / materials exist", all(e in data.enemies() for z in real for e in z["normals"] + [z["elite"], z["boss"]])
      and all(m in mats for z in real for m in z["materials"]))
tids = [x[0] for z in real for lst in data.theme_treasures(z).values() for x in lst] + \
       [x[0] for f in data.fests() for lst in data.fest_treasures(f).values() for x in lst]
check("treasure ids unique", len(tids) == len(set(tids)))
ti = data.treasure_info("ura_genesis_seed")
check("makai treasure info", {k: v for k, v in ti.items() if k != "desc"} == {"id": "ura_genesis_seed", "name": "魔界的創世之種", "emoji": "🌌", "rarity": "LR", "zone_key": "makai"})
# 💎 寶物說明 (2026-11-21)：每個寶物 (含活動寶物) 都有 30～60 字的說明
all_t = [x for z in data.zones() for lst in data.theme_treasures(z).values() for x in lst] +         [x for f in data.fests() for lst in data.fest_treasures(f).values() for x in lst]
check("every treasure has desc", all(len(x) == 4 and 20 <= len(x[3]) <= 70 for x in all_t))
check("treasure_info desc", len(data.treasure_info("fest_gungnir_shard")["desc"]) > 20 and len(data.treasure_info("ura_bamboo_shoot")["desc"]) > 20)
# 📖 怪物圖鑑 (Database/ura/bestiary.py)
from Database.ura import bestiary as BX
secs = BX.sections()
check("bestiary sections", [x["key"] for x in secs] == ["zone:bamboo", "zone:makai", "zone:mountain", "zone:netherworld", "zone:higan", "fest:th06_scarlet_mist", "fest:th07_spring_snow",
                                                     "fest:th08_endless_night"]   # ❄️ 春雪異變 (2026-12-07)、🌙 永夜異變 (2026-12-17)
      and all(len(x["enemies"]) == 5 for x in secs))
eids = [e for x in secs for e, _ in x["enemies"]]
check("bestiary no duplicates", len(eids) == len(set(eids)) == 40)
check("roles", [r for _, r in secs[0]["enemies"]] == ["normal", "normal", "normal", "elite", "boss"] and secs[-1]["enemies"][-1][1] == "fest_boss")
kz = {e: 1 for e, _ in secs[0]["enemies"]}
pg = BX.progress(kz)
check("progress", pg["base"] == (5, 25) and pg["sections"]["zone:bamboo"] == (5, 5) and pg["fest"] == {"th06_scarlet_mist": (0, 5), "th07_spring_snow": (0, 5), "th08_endless_night": (0, 5)})
check("reward ready", BX.reward_ready(kz, "zone:bamboo") and not BX.reward_ready(kz, "zone:makai") and not BX.reward_ready(kz, "all"))
check("all ready", BX.reward_ready({e: 1 for x in secs[:5] for e, _ in x["enemies"]}, "all"))
check("reward amounts", BX.reward_info("zone:bamboo")["money"] == 200000 and BX.reward_info("all")["exp"] == 750
      and BX.reward_info("fest:th06_scarlet_mist")["money"] == 100000 and BX.reward_info("nope") is None)
check("kills_from_stats", BX.kills_from_stats({"ps:ura_kill:a": 2, "ura_kill:b": 1, "ps:other": 5}) == {"a": 2, "b": 1})
check("locked entry hides", BX.entry("ura_mokou", "boss", {}) == {"eid": "ura_mokou", "role": "boss", "role_name": "👹 BOSS", "unlocked": False, "kills": 0})
en = BX.entry("ura_mokou", "boss", {"ura_mokou": 3})
check("entry stats zone 1 boss", en["stats"] == (300, 8, 8) and en["kills"] == 3 and en["hint"])
txt = {sk["name"]: (sk["text"], sk["conds"]) for sk in en["skills"]}
check(f"skill text {txt}", txt["火之鳥"][0] == "打全體 ATK × 0.8；有人嘲諷時只打那一位"
      and txt["不死鳥之尾"] == ("打一位 ATK × 1.4，附加 🔥 燒傷 2 回合", ["冷卻 4 回合"])
      and txt["蓬萊之藥"] == ("自己回 5% HP", ["冷卻 4 回合", "HP 低於 90% 才用"])
      and txt["Possessed by Phoenix"][1] == ["冷卻 4 回合", "第二階段才用"])
check("skill text hits / sanity / party", BX.skill_text({"do": "attack_one", "mult": 0.6, "hits": 3}) == "打一位 ATK × 0.6，連打 3 下"
      and BX.skill_text({"do": "sanity", "value": 40}) == "常識度 −40"
      and BX.skill_text({"do": "apply_party", "status": "debuff_def", "status_value": 0.25, "turns": 2}) == "我方全隊 💔 弱化・DEF 25% 2 回合")
check("dodge shown", BX.entry("crow_tengu", "normal", {"crow_tengu": 1})["dodge"] == 0.2)
check("tea house text generic", "竹林" not in data.events()["tea_house"]["text"])
# 🌸 冥界 (2026-11-21)
nw = data.zone_by_id("netherworld")
check("netherworld own roster", not nw["borrowed"] and nw["boss"] == "ura_yuyuko" and nw["elite"] == "phantom_warrior"
      and nw["normals"] == ["netherworld_ghost", "sakura_youkai", "wandering_dead"])
check("netherworld materials", nw["materials"] == ["mat_sakura", "mat_shiratama", "mat_matcha", "mat_rice", "mat_sugar"])
check("netherworld 15 treasures", [len(v) for v in data.theme_treasures(nw).values()] == [4, 3, 3, 2, 2, 1])
check("death butterfly status", data.statuses()["death_butterfly"]["on"]["round_end"][0] == {"do": "dot_max_hp_pct", "value": 0.05, "boss_mult": 0.5}
      and "cleanse" in data.statuses()["death_butterfly"]["flags"])
# ⛰️ 妖怪之山 (2026-11-21)
mt = data.zone_by_id("mountain")
check("mountain own roster", not mt["borrowed"] and mt["boss"] == "ura_aya" and mt["elite"] == "great_tengu"
      and mt["normals"] == ["white_wolf_tengu", "crow_tengu", "kappa_engineer"])
check("mountain materials", mt["materials"] == ["mat_tea_leaf", "mat_cucumber", "mat_sweet_potato", "mat_spring_water", "mat_lamprey"])
check("mountain 15 treasures", [len(v) for v in data.theme_treasures(mt).values()] == [4, 3, 3, 2, 2, 1])
check("gale status", data.statuses()["gale"]["mods"] == {"dodge_pct": 0.3} and data.statuses()["gale"]["good"])
# 🌊 彼岸 (2026-11-21)：5 個主題都有自己的名單了
hg = data.zone_by_id("higan")
check("higan own roster", not hg["borrowed"] and hg["boss"] == "ura_eiki" and hg["elite"] == "shinigami"
      and hg["normals"] == ["higan_spirit", "stone_pile", "hell_jailer"])
check("higan materials", hg["materials"] == ["mat_onsen_egg", "mat_oni_sake", "mat_hell_pepper", "mat_nectar", "mat_sunflower_seed"])
check("higan 15 treasures", [len(v) for v in data.theme_treasures(hg).values()] == [4, 3, 3, 2, 2, 1])
check("no borrowed zones left", not any(z["borrowed"] for z in data.zones()))
check("judgment status", data.statuses()["judgment"]["mods"] == {"dmg_taken_pct": -0.5} and "atk_break" in data.statuses()["judgment"]["flags"])
# 📝 符卡敘述 (使用者 2026-11-22，分支 ura-skill-desc)：效果從數值產生、三檔標出階級；前 6 位是使用者一位一位定的文字
from Database.ura import describe as DS
check("desc marisa", DS.spell_text("marisa", 1) == "對一隻敵人造成 ATK × 3.3 的傷害"
      and DS.spell_text("marisa") == "對一隻敵人造成 ATK ×〔SR 2.8・SSR 3.3・UR 3.8〕的傷害"
      and DS.spell_note("marisa") == "倍率最高的單體招，沒有附加效果")
check("desc mima", DS.spell_text("mima", 0) == "對全部敵人造成 ATK × 1.2 的傷害；之後自己 😈 魅魔之力 2 回合（ATK +10%）"
      and "最多" not in data.statuses()["mima_power"]["desc"])
check("desc yumemi", DS.spell_text("yumemi", 2) == "對一隻敵人造成 ATK × 3.5 的傷害，無視敵人 50% 的 DEF")
check("desc gengetsu", DS.spell_text("gengetsu", 1) == "連打 2～4 下（2 下 50%、3 下 33%、4 下 17%），每下對隨機一隻敵人造成 ATK × 1 的傷害")
check("desc shinki", DS.spell_text("shinki", 2) == "對全部敵人造成 ATK × 2 的傷害")
check("desc cirno", DS.spell_text("cirno", 0) == "對全部敵人造成 ATK × 1.2 的傷害；打中的每一隻各有 30% 機率 ❄️ 凍住 1 回合（跳過行動，被打也不會醒；BOSS 無效）")
check("desc sakuya tiers", "傷害再 × 1.2" in DS.spell_text("sakuya", 2) and "傷害" not in DS.spell_text("sakuya", 0)
      and "UR 時這回合我方的傷害再 × 1.2" in DS.spell_text("sakuya"))
check("desc mugetsu coin", "1、2 回合各一半機率" in DS.spell_text("mugetsu", 1) and "BOSS 無效" not in DS.spell_text("mugetsu", 2))
_all_desc = [DS.spell_text(c, t) for c in chars for t in (None, 0, 1, 2)]
check("desc no nested brackets", not any("（" in x.split("）")[0][x.find("（") + 1:] for x in _all_desc if "（" in x)
      and not any(" 〔" in x or "〕 " in x or "$" in x for x in _all_desc))
check("desc notes set", all(DS.spell_note(c) for c in chars))
check("char file desc synced (python tools/ura_roster.py)", all(
    lv["desc"] == DS.spell_text(cid, ch["gacha"]["rarities"].index(r))
    for cid in chars
    for ch in [json.load(open(next(p for p in __import__("glob").glob(f"Characters/*/{cid}.json")), encoding="utf-8"))]
    for r, lv in ch["special_powers"]["levels"].items()))
check("char file b / cd match spells", all(
    lv["spent"] == data.spells()[cid]["b"] and lv["cooldown"] == data.spells()[cid]["cd"]
    for cid in chars for lv in json.load(open(next(p for p in __import__("glob").glob(f"Characters/*/{cid}.json")), encoding="utf-8"))["special_powers"]["levels"].values()))

# ---------------- 公式 ----------------
check("zone mult", [round(rules.zone_mult(z), 2) for z in (1, 3, 4, 5, 7, 10)] == [1.0, 1.75, 2.69, 4.0, 5.0, 6.5])
check("enemy stats z5", rules.enemy_stats(5, "normal") == (120.0, 20.0, 12.5))
check("boss stats z1", rules.enemy_stats(1, "boss") == (300.0, 8.0, 7.5))
check("reduction", [round(rules.dmg_reduction(d) * 100) for d in (5, 20, 60, 100)] == [13, 38, 57, 60])
check("comp mult", (rules.comp_mult(0.3), rules.comp_mult(1.0)) == (0.8, 1.2))
check("cooldown >0.8", (rules.spell_cooldown(3, 0.81), rules.spell_cooldown(10, 0.9), rules.spell_cooldown(1, 1.0), rules.spell_cooldown(3, 0.8)) == (2, 9, 1, 3))
check("sanity per floor", (rules.sanity_per_floor(1, False), rules.sanity_per_floor(1, True), rules.sanity_per_floor(3, False)) == (10, 7, 20))
check("flee cost", (rules.flee_cost(1, False, "normal"), rules.flee_cost(1, False, "elite"), rules.flee_cost(1, True, "normal")) == (25, 40, 18))
check("persuade", (rules.persuade_chance(10, "normal"), rules.persuade_chance(50, "elite"), rules.persuade_chance(30, "boss"), rules.persuade_chance(200, "normal"))
      == (0.9, 0.4, 0.55, 0.01))
t3 = {k: round(v * 100, 1) for k, v in rules.rarity_table("monster", 3).items()}
check(f"curve z3 {t3}", t3 == {"N": 22.4, "R": 26.7, "SR": 24.9, "SSR": 14.4, "UR": 9.2, "LR": 2.3})
t10 = {k: round(v * 100, 1) for k, v in rules.rarity_table("boss", 10).items()}
check(f"curve boss z10 {t10}", t10 == {"SSR": 33.8, "UR": 54.6, "LR": 11.6})
check("curve flattens", abs(rules.rarity_table("monster", 20)["LR"] - rules.rarity_table("monster", 30)["LR"]) < 0.005)
counts = [rules.weighted_count(1, 3, random.Random(i)) for i in range(3000)]
check(f"weighted count {[counts.count(k) for k in (1, 2, 3)]}", counts.count(1) > counts.count(2) > counts.count(3))
check("money roll 10s", all(rules.money_roll(500, 1000, random.Random(i)) % 10 == 0 and 500 <= rules.money_roll(500, 1000, random.Random(i)) <= 1000 for i in range(50)))
check("mimic money", (rules.mimic_money(1), rules.mimic_money(6), rules.mimic_money(11)) == (10000, 12500, 20000))

# ---------------- 狀態效果 ----------------
u = {"statuses": [], "base_atk": 10}
status.apply(u, "buff_atk", value=0.2)
status.apply(u, "buff_atk", value=0.2, turns=3)
check("same status no stack", len(u["statuses"]) == 1 and u["statuses"][0]["stacks"] == 1)
status.apply(u, "doll_legion", value=0.25)
check("different names add", abs(status.stat_mult(u, "atk_pct") - 1.45) < 1e-9)
status.apply(u, "relic_atk", value=0.1)
check("groups multiply", abs(status.stat_mult(u, "atk_pct") - 1.45 * 1.1) < 1e-9)
for _ in range(5):
    status.apply(u, "mima_power")
check("mima stacks max 3", status.find(u, "mima_power")["stacks"] == 3)
u2 = {"statuses": []}
status.apply(u2, "burn", turns=3); status.tick(u2, "rounds"); status.tick(u2, "rounds")
check("tick", status.find(u2, "burn")["left"] == 1)
status.apply(u2, "burn")
check("refresh", status.find(u2, "burn")["left"] == 3)
status.apply(u2, "buff_atk", value=0.2)
check("cleanse bad only", status.cleanse(u2) == 1 and status.has(u2, "buff_atk"))
boss = {"statuses": [], "ctrl_count": 0}
check("boss immune seal", not status.apply(boss, "seal", is_boss=True))
check("boss half 1 ➔ none", not status.apply(boss, "freeze", turns=1, is_boss=True, rng=Rng()))
check("boss half 2 ➔ 1", status.apply(boss, "sleep", turns=2, is_boss=True, rng=Rng([0.0])) and status.find(boss, "sleep")["left"] == 1)
check("boss resist halves", boss["ctrl_count"] == 1 and not status.apply(boss, "sleep", turns=2, is_boss=True, rng=Rng([0.6])))
check("label", status.label({"id": "burn", "left": 2, "stacks": 1}) == "🔥 燒傷 (2)")

# ---------------- 隊伍 / 數值 ----------------
run = new()
m = run["party"][0]
check(f"member stats {m['base_atk']}", abs(m["base_atk"] - 33 * 1.2 * rules.comp_mult(0.65)) < 1e-9 and m["hp"] == rules.round_half(76 * 1.2))
check("spell tier", m["tier"] == 0 and m["b_cost"] == 8 and m["cd_max"] == 3)
check("json round trip", json.loads(json.dumps(run)) == run)
check("start", run["sanity"] == 1000 and run["b"] == 25 and run["phase"] == "doors" and run["floor"] == 0)

# ---------------- 地圖 ----------------
def doors_for(floor, seed="m"):
    r = new(seed=seed)
    r["floor"] = floor - 1
    return R.gen_doors(r, floor, random.Random(floor))
check("floor 10 boss", [d["type"] for d in doors_for(10)] == ["boss"])
check("floor 9 merchant", [d["type"] for d in doors_for(9)] == ["merchant"])
check("battle floors", all({d["type"] for d in doors_for(f)} <= {"battle", "elite"} for f in (2, 4, 6, 8)))
dup_ok = True
for s in range(40):
    for f in (1, 3, 5, 7):
        ds = [d for d in doors_for(f, f"x{s}") if not d.get("hidden")]
        ts = [d["type"] for d in ds]
        nonbattle = [t for t in ts if t != "battle" and t not in rules.REPEAT_ROOMS]   # 寶箱可以重複 (2026-11-23)
        extra = 1 if any(d.get("guaranteed") for d in ds) else 0   # 保底寶箱：原本沒有寶箱門時多一扇
        if len(nonbattle) != len(set(nonbattle)) or not 2 <= len(ts) <= 3 + extra:
            dup_ok = False
check("odd floors 2~3 doors, no duplicate types", dup_ok)
r = new(seed="caps")
for f in range(1, 10):
    r["floor"] = f - 1
    R.gen_doors(r, f, random.Random(f * 7))
caps = r["caps"]["1"]
check(f"zone caps {caps}", all(caps.get(k, 0) <= v + 0 for k, v in rules.ROOM_CAPS.items() if k != "chest"))
plan = R._guaranteed(new(seed="g1"), 1) and new(seed="g1")
r = new(seed="g1"); R._guaranteed(r, 1)
pl = r["guaranteed"]["0"]
check(f"guaranteed 2 LR + 5 UR {pl}", sorted(pl.values()) == ["LR"] * 2 + ["UR"] * 5 and all(int(k) % 10 in (1, 3, 5, 7) for k in pl))
gf = int(next(k for k, v in pl.items() if v == "LR"))
r["floor"] = gf - 1
ds = R.gen_doors(r, gf, random.Random(3))
check("guaranteed chest door", any(d["type"] == "chest" and d.get("guaranteed") == "LR" for d in ds))
check("door view hidden without scout", R.door_view(r, {"type": "event", "event": "tea_house", "etype": "good"}, False) == {"type": "event"})
check("door view revealed", R.door_view(r, {"type": "event", "event": "tea_house", "etype": "good"}, True)["etype"] == "good")
rs = new(team=(("rumia", "SR"),))
check("scout reveals", R.doors_revealed(rs))
# 🕳️ 沒看穿的陷阱門偽裝成寶箱、寶箱上鎖 50% (2026-11-23 使用者定)
check("trap disguised as chest", R.door_view(r, {"type": "trap"}, False) == {"type": "chest"}
      and R.door_view(r, {"type": "trap"}, True) == {"type": "trap"} and rules.LOCKED_CHANCE == 0.5)
check("floor revealed", R.floor_revealed(rs, 99) and not R.floor_revealed(r, r["floor"] + 2))
# 同一關可以有兩扇真寶箱 (使用者 2026-11-23)：兩扇 💰 時可能兩扇都真、也可能一真一假；陷阱一關最多一扇 ➔ 不會兩扇都假
# 每區寶箱上限 ROOM_CAPS["chest"] 照算 (不算保底寶物另外補的、斥候的隱藏寶箱)
pairs, over, double_trap = set(), [], 0
for seed in range(400):
    rz = new(seed=f"z{seed}")
    rz["guaranteed"] = {"0": {}}           # 不放保底寶物，只看一般抽的門
    rz["caps"] = {}                        # new_run 已經先抽過第 1 關的門 (那次也算進上限)，從頭算
    g = random.Random(seed)
    chests = 0
    for fl in range(1, 9):
        if rules.floor_in_zone(fl) in rules.BATTLE_FLOORS:
            continue
        ds = R.gen_doors(rz, fl, g)
        looks = [R.door_view(rz, d, False)["type"] for d in ds]
        if looks.count("chest") >= 2:
            real = sum(d["type"] == "chest" for d in ds)
            pairs.add("both real" if real == looks.count("chest") else "one fake")
        double_trap += sum(d["type"] == "trap" for d in ds) >= 2
        chests += sum(d["type"] == "chest" and not d.get("hidden") for d in ds)
    if chests > rules.ROOM_CAPS["chest"]:
        over.append((seed, chests))
check(f"two chests per floor {pairs}", pairs == {"both real", "one fake"})
check(f"chest cap per zone {over[:3]}", not over and rz["caps"]["1"].get("chest", 0) <= rules.ROOM_CAPS["chest"])
check("never two traps on one floor", double_trap == 0 and "trap" not in rules.REPEAT_ROOMS)
# 👹 區域 BOSS 報酬照第幾區縮放 (2026-11-23 使用者選 B)：第 1 區賽錢 ×0.3、寶物 1～2；第 5 區回到原本 10,000～15,000、3～5；越深越多
check("boss scale table", [round(rules.boss_money_mult(z), 3) for z in (1, 2, 5, 9)] == [0.3, 0.475, 1.0, 1.7]
      and [rules.boss_treasure_range(z) for z in (1, 2, 3, 4, 9)] == [(1, 2), (2, 3), (2, 4), (3, 5), (3, 5)])
for z, (mlo, mhi), (tlo, thi) in ((1, (3000, 4500), (1, 2)), (3, (6500, 9750), (2, 4)), (5, (10000, 15000), (3, 5)), (9, (17000, 25500), (3, 5))):
    rb = new(seed=f"boss{z}"); rb["floor"] = z * 10
    g = random.Random(z)
    loots = [R.foe_loot(rb, "boss", g) for _ in range(300)]
    ms, ts = [l["money"] for l in loots], [len(l["treasures"]) for l in loots]
    check(f"boss loot zone {z} money {min(ms)}~{max(ms)} treasures {min(ts)}~{max(ts)}",
          mlo <= min(ms) and max(ms) <= mhi and min(ts) == tlo and max(ts) == thi and all(len(l["relics"]) == 1 for l in loots))
rf = new(seed="fb"); rf["floor"] = 10
check("fest boss not scaled", all(10000 <= R.foe_loot(rf, "fest_boss", random.Random(i))["money"] <= 15000 for i in range(50)))
rt = new(); rt["doors"] = [{"type": "trap"}]
R.choose_door(rt, 0, Rng([0.9]))
check("disguised trap room", rt["phase"] == "trap" and rt["room"].get("disguised") is True)
rs["doors"] = [{"type": "trap"}]
R.choose_door(rs, 0, Rng())
check("scout trap not disguised", rs["room"]["result"] == "scout" and not rs["room"].get("disguised"))

# ---------------- 進一關 / 常識度 ----------------
run = new()
run["doors"] = [{"type": "trap"}]
R.choose_door(run, 0, Rng([0.0]))   # 陷阱：丟道具 (沒道具 ➔ 扣血)
check("enter floor", run["floor"] == 1 and run["step"] == 1 and run["sanity"] == 990 and run["b"] == 26 and run["exp"] == 10)
check("trap hp", run["phase"] == "trap" and run["room"]["result"] == "hp" and all(m["hp"] < combat.max_hp(m) for m in run["party"]))
run = new(team=(("reimu", "SR"),))
run["doors"] = [{"type": "trap"}]
R.choose_door(run, 0, Rng())
check("guide discount", run["sanity"] == 993)
run = new(); run["sanity"] = 5; run["doors"] = [{"type": "trap"}]
R.choose_door(run, 0, Rng())
check("sanity 0 fails", run["phase"] == "ended" and run["result"] == "failed")

# ---------------- 戰鬥 ----------------
def battle(team=(("marisa", "SR"), ("meiling", "SR"), ("daiyousei", "SR")), foes=("lost_spirit",), kind="normal", floor=1, bag=None, rng=None):
    r = new(team=team, bag=bag)
    r["floor"] = floor
    combat.start(r, kind, list(foes), rng or Rng())
    return r
b = battle(foes=("lost_spirit", "lost_spirit"))
check("names A / B", [f["name"] for f in b["battle"]["foes"]] == ["迷途怨靈 A", "迷途怨靈 B"])
f0 = b["battle"]["foes"][0]
mar = b["party"][0]
expect = max(1, rules.round_half(combat.eff_atk(mar) * (1 - rules.dmg_reduction(5))))
R.battle_action(b, "attack", Rng(), uid="p0", target="e0")
check(f"attack damage {30 - f0['hp']} vs {expect}", f0["hp"] == max(0, 30 - expect) or not f0["alive"])
check("one action per round ➔ enemy phase", b["battle"]["round"] == 2 and b["b"] in (27, 28))   # 打倒一隻 +1
b = battle(foes=("bamboo_wraith",) * 3)
check("must pick target when 2+", R.battle_action(b, "attack", Rng(), uid="p0", target=None) is not None)
# 守護者比重 × 4、嘲諷
b = battle()
alive = b["party"]
picks = [combat._choose_target(b, random.Random(i))["cls"] for i in range(2000)]
w_guard = alive[1]["hp"] * 4 / (alive[0]["hp"] + alive[1]["hp"] * 4 + alive[2]["hp"])
check(f"guard weight {picks.count('guard') / 2000:.2f} ~ {w_guard:.2f}", abs(picks.count("guard") / 2000 - w_guard) < 0.04)
status.apply(alive[0], "taunt")
check("taunt", all(combat._choose_target(b, random.Random(i))["uid"] == "p0" for i in range(30)))
# 閃避
b = battle(foes=("shadow_rabbit",))
d = combat.deal(b, b["party"][0], b["battle"]["foes"][0], 1.0, Rng([0.0]), single=True)
check("dodge single", d == 0)
d = combat.deal(b, b["party"][0], b["battle"]["foes"][0], 1.0, Rng([0.0]), single=False)
check("aoe always hits", d > 0)
# 狂暴
b = battle()
foe = b["battle"]["foes"][0]
b["battle"]["round"] = 12
check("enrage +20% at round 12", abs(combat.eff_atk(foe, b["battle"]) - foe["base_atk"] * 1.2) < 1e-9)
b["battle"]["kind"] = "boss"
check("boss no enrage", combat.eff_atk(foe, b["battle"]) == foe["base_atk"])
# 符卡
b = battle(foes=("lost_spirit", "lost_spirit", "lost_spirit"))
check("not enough b", combat.cast(b, "p0", "e0", Rng()) is None)   # 25 B 夠
check("cd set", b["party"][0]["cd"] >= 2 and b["b"] < 25 + 2)
b = battle(team=(("sakuya", "UR"), ("marisa", "SR"), ("meiling", "SR")), foes=("bamboo_wraith",) * 3)
b["b"] = 50
R.battle_action(b, "spell", Rng(), uid="p0")
check("time stop extra actions", b["battle"]["actions_left"] == 2 and b["battle"]["time_stop"] == 1.2 and b["battle"]["round"] == 1)
R.battle_action(b, "attack", Rng(), uid="p1", target="e0")
check("still round 1", b["battle"]["round"] == 1 and b["battle"]["actions_left"] == 1)
check("acted can't act again", R.battle_action(b, "attack", Rng(), uid="p1", target="e1") is not None)
R.battle_action(b, "attack", Rng(), uid="p2", target="e1")
check("round 2 after all acted", b["battle"]["round"] == 2 or b["phase"] != "battle")
b = battle(team=(("mima", "SR"),), foes=("ura_mokou", "bamboo_wraith"), kind="boss")
b["b"] = 50
R.battle_action(b, "spell", Rng(), uid="p0")
check("mima self buff", status.has(b["party"][0], "mima_power"))
b = battle(team=(("cirno", "SR"),), foes=("mad_rabbit", "bamboo_wraith"), kind="elite")
R.battle_action(b, "spell", Rng([0.0, 0.0, 0.99], 0.99), uid="p0")
check("cirno freeze 30%", [status.has(f, "freeze") or not f["alive"] for f in b["battle"]["foes"]].count(True) >= 1)
b = battle(team=(("daiyousei", "SR"), ("marisa", "SR")))
b["party"][1]["hp"] = 10
R.battle_action(b, "spell", Rng(), uid="p0", target="p1")
check("heal ally", b["party"][1]["hp"] > 10)
# 💚 輔助放符卡 ➔ 順便淨化全隊的壞狀態 (好狀態、不能淨化的留著)
b = battle(team=(("daiyousei", "SR"), ("marisa", "SR"), ("meiling", "SR")))
status.apply(b["party"][1], "debuff_def", value=0.25, turns=2)
status.apply(b["party"][1], "burn")
status.apply(b["party"][2], "madness")
status.apply(b["party"][2], "taunt")
R.battle_action(b, "spell", Rng(), uid="p0", target="p1")
check("sup spell cleanses party", not status.has(b["party"][1], "debuff_def") and not status.has(b["party"][1], "burn")
      and not status.has(b["party"][2], "madness") and status.has(b["party"][2], "taunt"))
check("cleanse logged", any("淨化" in x for x in b["battle"]["log"]))
b = battle(team=(("marisa", "SR"), ("meiling", "SR")), foes=("lost_spirit", "lost_spirit"))
status.apply(b["party"][1], "debuff_def", value=0.25, turns=2)
R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("non-sup spell no cleanse", status.has(b["party"][1], "debuff_def"))
# 🧭 嚮導：敵人扣常識度的招式也少扣 30% (四捨五入)
def sanity_hit(team, eid, kind="normal", floor=1):
    b = battle(team=team, foes=(eid,), kind=kind, floor=floor)
    foe = b["battle"]["foes"][0]
    foe["skills"] = [s for s in foe["skills"] if s["do"] == "sanity"]
    if kind == "boss":
        b["battle"]["round"] = 2
    s0 = b["sanity"]
    combat._foe_act(b, foe, Rng([0.0]))
    return s0 - b["sanity"], b
lost, _ = sanity_hit((("marisa", "SR"),), "lost_spirit")
lost_g, bg = sanity_hit((("chiyuri", "R"),), "lost_spirit")
sak_g, _ = sanity_hit((("chiyuri", "R"),), "sakura_youkai")
yu, _ = sanity_hit((("marisa", "SR"),), "ura_yuyuko", "boss", 10)
yu_g, _ = sanity_hit((("chiyuri", "R"),), "ura_yuyuko", "boss", 10)
check(f"enemy sanity guide discount {lost, lost_g, sak_g, yu, yu_g}", (lost, lost_g, sak_g, yu, yu_g) == (10, 7, 11, 40, 28))
check("guide discount logged", any("嚮導少扣" in x for x in bg["battle"]["log"]))
b = battle(team=(("chiyuri", "R"), ("marisa", "SR")), foes=("lost_spirit",))
b["party"][0]["alive"] = False
foe = b["battle"]["foes"][0]; s0 = b["sanity"]
combat._foe_act(b, foe, Rng([0.0]))
check("dead guide no discount", s0 - b["sanity"] == 10)
# 🦋 死蝶：回合結束扣 5% 最大 HP (原本 3%，使用者 2026-11-21 改)
b = battle(team=(("marisa", "SR"),))
m0 = b["party"][0]
status.apply(m0, "death_butterfly")
hp0 = m0["hp"]
combat._trigger(b, m0, "round_end", Rng())
check(f"death butterfly dot {hp0 - m0['hp']}", hp0 - m0["hp"] == max(1, rules.round_half(combat.max_hp(m0) * 0.05)))
b = battle(foes=("ura_yuyuko",), kind="boss", floor=10)
check("yuyuko zone 1 full kit", [s["id"] for s in b["battle"]["foes"][0]["skills"]] == ["bomin_village", "death_butterflies", "resurrection_butterfly", "saigyouji_nirvana"])
# ⛰️ 連續打：hits 下分開算，目標倒下就停
b = battle(team=(("marisa", "SR"),), foes=("great_tengu",), kind="elite")
foe = b["battle"]["foes"][0]
foe["skills"] = [s for s in foe["skills"] if s.get("hits")]
hp0 = b["party"][0]["hp"]
combat._foe_act(b, foe, Rng([0.0]))
line = b["battle"]["log"][-1]
check(f"multi hit 3 {line}", line.count(" / ") == 2 and b["party"][0]["hp"] < hp0)
b = battle(team=(("marisa", "SR"),), foes=("great_tengu",), kind="elite")
foe = b["battle"]["foes"][0]
foe["skills"] = [s for s in foe["skills"] if s.get("hits")]
b["party"][0]["hp"] = 1
combat._foe_act(b, foe, Rng([0.0]))
check("multi hit stops when down", " / " not in b["battle"]["log"][-1] and not b["party"][0]["alive"])
# 🔍 斥候活著 ➔ 敵人閃避減半 (影兔 20% ➔ 10%；擲 0.15：沒斥候閃開、有斥候打中)
def rabbit_hit(team, kill_scout=False):
    b = battle(team=team, foes=("shadow_rabbit",))
    if kill_scout:
        b["party"][1]["alive"] = False
    return combat.deal(b, b["party"][0], b["battle"]["foes"][0], 1.0, Rng([0.15]), single=True)
check("no scout: dodged", rabbit_hit((("marisa", "SR"),)) == 0)
check("scout halves dodge", rabbit_hit((("marisa", "SR"), ("rumia", "SR"))) > 0)
check("dead scout no help", rabbit_hit((("marisa", "SR"), ("rumia", "SR")), kill_scout=True) == 0)
b = battle(team=(("marisa", "SR"), ("rumia", "SR")), foes=("ura_aya",), kind="boss", floor=10)
aya = b["battle"]["foes"][0]
status.apply(aya, "gale", turns=3)
check("aya gale 40% ➔ 20% with scout", combat.deal(b, b["party"][0], aya, 1.0, Rng([0.25]), single=True) > 0
      and combat.deal(b, b["party"][0], aya, 1.0, Rng([0.15]), single=True) == 0)
check("aya zone 1 full kit", [s["id"] for s in aya["skills"]] == ["wind_fan", "peerless_wind", "illusionary_dominance", "fake_scandal"])
check("aya zone 1 dodge 10%", aya["dodge"] == 0.1)
b = battle(foes=("ura_aya",), kind="boss", floor=20)
check("aya zone 2: 1 deep skill, no dodge", [x["id"] for x in b["battle"]["foes"][0]["skills"]] == ["illusionary_dominance"]
      and b["battle"]["foes"][0]["dodge"] == 0)
b = battle(foes=("crow_tengu",), floor=20)
check("crow tengu dodge 20% (zone 2 too)", b["battle"]["foes"][0]["dodge"] == 0.2)
b = battle(team=(("marisa", "SR"), ("rumia", "SR")), foes=("lost_spirit",))
status.apply(b["party"][0], "gale")
check("scout halving only for enemies", combat.deal(b, b["battle"]["foes"][0], b["party"][0], 1.0, Rng([0.2]), single=True) == 0)
# ⚖️ 審判：受到傷害 −50%；⚔️ 攻擊手的普攻 / 單體招打中就破掉 (那一下全額)
def judged(team):
    b = battle(team=team, foes=("ura_eiki",), kind="boss", floor=10)
    e = b["battle"]["foes"][0]
    status.apply(e, "judgment")
    return b, e
b, e = judged((("meiling", "SR"),))
plain = battle(team=(("meiling", "SR"),), foes=("ura_eiki",), kind="boss", floor=10)
full = combat.deal(plain, plain["party"][0], plain["battle"]["foes"][0], 1.0, Rng(), single=True)
half = combat.deal(b, b["party"][0], e, 1.0, Rng(), single=True)
check(f"judgment halves {half} vs {full}", half == max(1, rules.round_half(full / 2)) or abs(half - full / 2) <= 1)
check("guard can't break judgment", status.has(e, "judgment"))
b, e = judged((("marisa", "SR"),))
plain = battle(team=(("marisa", "SR"),), foes=("ura_eiki",), kind="boss", floor=10)
full = combat.deal(plain, plain["party"][0], plain["battle"]["foes"][0], 1.0, Rng(), single=True)
d = combat.deal(b, b["party"][0], e, 1.0, Rng(), single=True)
check(f"attacker breaks judgment, full damage {d} vs {full}", not status.has(e, "judgment") and d == full)
check("break logged", any("打破了" in x for x in b["battle"]["log"]))
b, e = judged((("marisa", "SR"),))
combat.deal(b, b["party"][0], e, 1.0, Rng(), single=False)
check("aoe doesn't break judgment", status.has(e, "judgment"))
b = battle(foes=("ura_eiki",), kind="boss", floor=10)
check("eiki zone 1 full kit", [s["id"] for s in b["battle"]["foes"][0]["skills"]] == ["wandering_sin", "rod_of_remorse", "crystal_mirror", "ten_kings"])
# 🌀 敵人的反擊架式 (獄卒)：被打時反擊
b = battle(team=(("marisa", "SR"),), foes=("hell_jailer",))
j = b["battle"]["foes"][0]
j["skills"] = [x for x in j["skills"] if x["id"] == "jailer_stance"]
combat._foe_act(b, j, Rng([0.0]))
hp0 = b["party"][0]["hp"]
combat.deal(b, b["party"][0], j, 0.1, Rng(), single=True)
check("jailer counter hits back", status.has(j, "counter") and b["party"][0]["hp"] < hp0)
b = battle(foes=("ura_shinki",), kind="boss", floor=10)
check("shinki zone 1 full kit", [s["id"] for s in b["battle"]["foes"][0]["skills"]] == ["genesis_light", "mother_curse", "makai_mercy", "six_wings"])
b = battle(team=(("remilia", "SSR"),), foes=("ura_mokou",), kind="boss", floor=10)
b["party"][0]["hp"] = 20
R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("remilia drain", b["party"][0]["hp"] > 20 or not b["party"][0]["alive"])
check("boss can't flee", R.battle_action(b, "flee", Rng()) is not None)
# 逃跑、糰子
b = battle(foes=("lost_spirit", "lost_spirit"))
combat.deal(b, b["party"][0], b["battle"]["foes"][0], 100, Rng())
s0 = b["sanity"]
R.battle_action(b, "flee", Rng())
check("flee cost + keep killed loot", b["sanity"] == s0 - 25 and b["phase"] == "doors" and b["pocket"] > 0)
b = battle(foes=("lost_spirit",), bag={"dango": 2}, floor=10)
R.battle_action(b, "item", Rng([0.0]), item="dango", target=None)
check("persuade success ➔ win + loot", b["phase"] == "doors" and b["kills"].get("lost_spirit") == 1 and b["pocket"] >= 500)
b = battle(foes=("ura_mokou",), kind="boss", bag={"dango": 2}, floor=10)
R.battle_action(b, "item", Rng([0.0]), item="dango")
check("boss breach", status.has(b["battle"]["foes"][0], "breach"))
check("one try per foe", R.battle_action(b, "item", Rng([0.0]), item="dango") is not None)
foe = b["battle"]["foes"][0]
check("breach def floor", combat.eff_def(foe) == math.floor(foe["base_def"] * 0.9))
# 替身人形 / 復活
b = battle(team=(("marisa", "SR"),), bag={"substitute_doll": 1, "phoenix_feather": 1})
combat.deal(b, b["battle"]["foes"][0], b["party"][0], 999, Rng())
check("substitute doll", b["party"][0]["alive"] and b["party"][0]["hp"] == 1 and "substitute_doll" not in b["bag"]["items"])
# BOSS 第二階段 + 嘲諷改打守護者
b = battle(foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
boss["hp"] = combat.max_hp(boss) // 2 + 1
combat.deal(b, b["party"][0], boss, 0.5, Rng())
check("phase 2", boss["phase2"] and abs(combat.eff_atk(boss, b["battle"]) - boss["base_atk"] * 1.3) < 1e-9)
status.apply(b["party"][1], "taunt")
hp0 = [m["hp"] for m in b["party"]]
combat._foe_act(b, boss, Rng()) if False else None
sk = next(s for s in boss["skills"] if s["id"] == "phoenix")
boss["cds"] = {}
orig = combat._pick_skill
combat._pick_skill = lambda run, foe, rng: sk
combat._foe_act(b, boss, Rng())
combat._pick_skill = orig
check("phoenix redirect to taunt", b["party"][0]["hp"] == hp0[0] and b["party"][2]["hp"] == hp0[2] and b["party"][1]["hp"] < hp0[1])

# 區域 BOSS：第 1 區完整招式；第 2 區起照 deep_order 開放 (2～5 區 1 招、6～10 區 2 招…)、數值 × 0.8、每 4 回合 (2026-11-21 使用者選 T3)
#            持續扣血最低留 1、常識度最多 1000 (2026-11-20)
b = battle(foes=("ura_mokou",), kind="boss", floor=10)
check("zone 1 boss keeps skills", len(b["battle"]["foes"][0]["skills"]) == 4 and "skill_every" not in b["battle"]["foes"][0])
b = battle(foes=("ura_mokou",), kind="boss", floor=20)
check("zone 2 boss: first deep skill", [x["id"] for x in b["battle"]["foes"][0]["skills"]] == ["possessed_phoenix"]
      and b["battle"]["foes"][0]["skill_every"] == 4)
b = battle(foes=("ura_mokou",), kind="boss", floor=60)
sk6 = b["battle"]["foes"][0]["skills"]
check("zone 6 boss: 2 deep skills ×0.8", [x["id"] for x in sk6] == ["possessed_phoenix", "phoenix_tail"] and abs(sk6[1]["mult"] - 1.12) < 1e-9)
check("shared data untouched", next(x for x in data.enemies()["ura_mokou"]["skills"] if x["id"] == "phoenix_tail")["mult"] == 1.4)
check("deep counts", [rules.deep_boss_skill_count(z) for z in (2, 5, 6, 10, 11, 16, 30)] == [1, 1, 2, 2, 3, 4, 6])
check("deep skills capped at 4", len(combat.deep_boss_skills("ura_eiki", 30)) == 4)
check("deep death butterfly 1 round", [x.get("turns") for x in combat.deep_boss_skills("ura_yuyuko", 6)] == [1, 1]
      and next(x for x in data.enemies()["ura_yuyuko"]["skills"] if x["id"] == "death_butterflies")["turns"] == 2)
check("sanity skill scaled to int", next(x for x in combat.deep_boss_skills("ura_yuyuko", 11) if x["do"] == "sanity")["value"] == 32)
check("every boss has full deep_order", all(sorted(data.enemies()[z["boss"]]["deep_order"]) == sorted(x["id"] for x in data.enemies()[z["boss"]]["skills"])
                                           for z in data.zones()))
b = battle(foes=("ura_shinki",), kind="boss", floor=20)
sh = b["battle"]["foes"][0]
b["battle"]["round"] = 2
check("deep boss: no skill on round 2", combat._pick_skill(b, sh, Rng()) is None)
b["battle"]["round"] = 4
check("deep boss: skill on round 4", (combat._pick_skill(b, sh, Rng()) or {}).get("id") == "mother_curse")
b2 = battle(foes=("ura_shinki",), kind="boss", floor=10)
b2["battle"]["round"] = 2
check("zone 1 boss: skill on round 2", combat._pick_skill(b2, b2["battle"]["foes"][0], Rng()) is not None)
# 每區隨機主題：不跟前三區重複、照 seed 決定、第 1 區也隨機
zone_ids = [z["id"] for z in data.zones()]
firsts, bad = set(), []
for i in range(300):
    r1 = {"seed": f"t{i}"}
    seq = [R.zone_theme(r1, z)["id"] for z in range(1, 13)]
    firsts.add(seq[0])
    if any(seq[k] in seq[max(0, k - 3):k] for k in range(len(seq))):
        bad.append(seq)
    r2 = {"seed": f"t{i}"}
    if [R.zone_theme(r2, z)["id"] for z in range(12, 0, -1)][::-1] != seq:   # 先問深的區也一樣
        bad.append(("order", seq))
check(f"themes no repeat in 4 {bad[:1]}", not bad)
check(f"zone 1 random {firsts}", firsts == set(zone_ids))
run = new(seed="th")
check("themes stored", len(run["themes"]) >= 1 and run["themes"][0] in zone_ids)
t0 = R.zone_theme(run, 1)
check("theme drives roster", set(f for d in run["doors"] if d["type"] in ("battle", "elite") for f in d["foes"]) <= set(t0["normals"]) | {t0["elite"]})
b = battle(team=(("marisa", "SR"),))
m0 = b["party"][0]; m0["hp"] = 2
status.apply(m0, "burn")
combat._trigger(b, m0, "round_end", Rng())
check("burn leaves 1", m0["alive"] and m0["hp"] == 1)
run = new(bag={"gensokyo_engi": 1}); run["sanity"] = 800
R.use_item(run, "gensokyo_engi", None, Rng())
check("sanity cap 1000", run["sanity"] == 1000)

# ---------------- 背包 ----------------
run = new(bag={"bamboo_herb": 5})
check("heal cat max", R.can_add(run, "items", "village_onigiri") is not None)
check("item max", R.item_limit_reason({"phoenix_feather": 1}, "phoenix_feather") is not None)
run = new(bag={"dango": 5})
check("stack slots", R.slots_used(run["bag"]) == 1)
run["bag"]["items"]["dango"] = 6
check("stack overflow slot", R.slots_used(run["bag"]) == 2)
run["bag"]["materials"] = {"mat_rice": 21}
check("material 20 per slot", R.slots_used(run["bag"]) == 4)
run["capacity"] = 4
R.stash(run, {"treasures": [{"id": "ura_pebble", "rarity": "N", "zone": 1}]})
check("full ➔ pending", len(run["pending"]) == 1 and not run["bag"]["treasures"])
R.discard(run, "materials", "mat_rice", 21)
check("take pending", R.take_pending(run, 0) is None and len(run["bag"]["treasures"]) == 1)

# ---------------- 寶箱 / 事件 / 商人 ----------------
run = new(bag={"chest_key": 1})
run["doors"] = [{"type": "chest", "locked": True, "mimic": False}]
R.choose_door(run, 0, Rng())
check("chest phase", run["phase"] == "chest")
check("open locked with key", R.open_chest(run, random.Random(1)) is None
      and run["bag"]["items"].get("chest_key", 0) == run["room"]["loot"]["items"].get("chest_key", 0)   # 原本那把用掉了 (寶箱也可能掉鑰匙)
      and run["pocket"] >= 3000 and 2 <= len(run["bag"]["treasures"]) <= 5)
check("chest treasures SR+", all(t["rarity"] in ("SR", "SSR", "UR", "LR") for t in run["bag"]["treasures"]))
run = new()
run["doors"] = [{"type": "chest", "locked": True, "mimic": False}]
R.choose_door(run, 0, Rng())
check("locked no key", R.open_chest(run, Rng()) is not None and R.leave_room(run, Rng()) is None and run["phase"] == "doors")
run = new()
run["doors"] = [{"type": "chest", "locked": False, "mimic": True, "foes": ["mad_rabbit"]}]
R.choose_door(run, 0, Rng())
R.open_chest(run, Rng())
check("mimic ➔ battle", run["phase"] == "battle" and run["battle"]["kind"] == "mimic")
run = new()
run["doors"] = [{"type": "event", "event": "dense_fog", "etype": "bad"}]
status.apply(run["team"], "clover")
R.choose_door(run, 0, random.Random(2))
check("clover ➔ good event", data.events()[run["room"]["event"]]["type"] == "good" and not status.has(run["team"], "clover"))
run = new()
run["doors"] = [{"type": "event", "event": "tengu_gamble", "etype": "special"}]
R.choose_door(run, 0, Rng())
check("gamble needs money", R.event_choice(run, True, Rng()) is not None)
run["pocket"] = 5000
R.event_choice(run, True, Rng([0.0]))
check("gamble win x3", run["pocket"] == 5000 - 1000 + 3000)
run = new()
run["floor"] = 8
run["doors"] = [{"type": "merchant"}]
R.choose_door(run, 0, random.Random(4))
stock = run["room"]["stock"]
check("merchant stock", run["phase"] == "merchant" and len([s for s in stock if s["kind"] == "item"]) == 4
      and all(s["id"] not in ("return_talisman", "phoenix_feather", "substitute_doll") for s in stock if s["kind"] == "item"))
check("merchant price x1.2", all(s["price"] == rules.round_half(data.items()[s["id"]]["price"] * 1.2) for s in stock if s["kind"] == "item"))
check("buy needs money", R.buy(run, 0) is not None)
run["pocket"] = 10 ** 6
check("buy", R.buy(run, 0) is None and run["pocket"] < 10 ** 6)

# ---------------- 道具 ----------------
run = new(bag={"bunbunmaru": 1, "reroll_dice": 1, "sukima": 1, "return_talisman": 1})
R.use_item(run, "bunbunmaru", None, Rng())
check("sanity item (cap 1000)", run["sanity"] == 1000)
old = run["doors"]
R.use_item(run, "reroll_dice", None, random.Random(99))
check("reroll", "reroll_dice" not in run["bag"]["items"])
R.use_item(run, "sukima", None, random.Random(3))
check("sukima skip floor", run["floor"] == 1 and run["phase"] == "doors" and run["sanity"] == 990)
R.use_item(run, "return_talisman", None, Rng())
check("return talisman", run["phase"] == "ended" and run["result"] == "evacuated")

# ---------------- 法具 ----------------
run = new(team=(("marisa", "SR"), ("meiling", "SR")))
run["bag"]["relics"] = [{"rid": "war_blessing", "tier": 0}, {"rid": "seal_ofuda", "tier": 0, "left": 2}]
atk0 = combat.eff_atk(run["party"][0])
run["phase"], phase0 = "battle", run["phase"]   # 戰鬥中不能裝 (0.36.001 起資料層也擋)
check("equip in battle", R.equip_relic(run, 0, "p0") == "戰鬥中不能裝備法具" and not run["party"][0].get("relic")
      and len(run["bag"]["relics"]) == 2)
run["phase"] = phase0
R.equip_relic(run, 0, "p0")
check("war blessing + attacker bonus", abs(combat.eff_atk(run["party"][0]) - atk0 * 1.15) < 1e-9)
R.equip_relic(run, 0, "p0")
check("swap back to bag", run["bag"]["relics"][0]["rid"] == "war_blessing" and abs(combat.eff_atk(run["party"][0]) - atk0) < 1e-9)
run["bag"]["relics"].append({"rid": "life_blessing", "tier": 2})
hp0 = run["party"][1]["hp"]
R.equip_relic(run, 1, "p1")
check("life blessing hp up", run["party"][1]["hp"] > hp0)
# 卸下 (0.35.109，使用者 2026-11-21 要加)：戰鬥中不行、沒裝不行、背包滿了不行；卸下後加成拿掉、血量不超過上限
check("unequip nobody", R.unequip_relic(run, "p9") == "這位隊友沒有裝法具")
run["phase"] = "battle"
check("unequip in battle", R.unequip_relic(run, "p1") == "戰鬥中不能卸下法具" and run["party"][1]["relic"])
run["phase"], cap = "doors", run["capacity"]
run["capacity"] = R.slots_used(run["bag"])
check("unequip bag full", R.unequip_relic(run, "p1") == "背包滿了，先丟掉一些東西" and run["party"][1]["relic"])
run["capacity"] = cap
check("unequip ok", R.unequip_relic(run, "p1") is None and run["party"][1]["relic"] is None
      and run["bag"]["relics"][-1]["rid"] == "life_blessing" and run["party"][1]["hp"] <= combat.max_hp(run["party"][1])
      and not status.has(run["party"][1], "relic_life"))
ofuda = run["party"][0]["relic"]   # 上面換裝時 p0 拿到封魔札 (不是斥候，沒有次數加成)
R.unequip_relic(run, "p0")
check("unequip ofuda keeps uses", ofuda["rid"] == "seal_ofuda" and ofuda["left"] == 2 and run["party"][0]["relic"] is None
      and R.unequip_relic(run, "p0") == "這位隊友沒有裝法具")

# ---------------- 結算 ----------------
run = new()
run["exp"], run["pocket"] = 101, 5000
run["bag"]["treasures"] = [{"id": "ura_pebble", "rarity": "N", "zone": 1}]
run["party"][2]["alive"] = False
R._end(run, "evacuated", "")
s = R.settle(run)
check("evacuate settle", s["money"] == 5000 and s["exp"] == 101 and s["penalty"] == ["c2"] and len(s["treasures"]) == 1 and s["deepest"] == 0)
run["result"] = "failed"
s = R.settle(run)
check("fail settle", s["money"] == 0 and s["exp"] == 50 and s["penalty"] == ["c0", "c1", "c2"] and not s["treasures"] and s["deepest"] is None)

# ---------------- 🎪 活動關卡 (紅霧異變) ----------------
from Database.ura import fest
check("exp mult", rules.exp_for("normal", 1) == 5 and rules.exp_for("normal", 5) == 7 and rules.exp_floor(10) == 19
      and rules.exp_for("fest_boss", 1) == 100 and rules.exp_for("boss", 3) == 240)
# 沒有活動：完全不出 🎪 門，也不多擲亂數 (同一個 seed 的地圖跟以前一樣)
a, b2 = new(seed="nofest"), R.new_run("nofest", [card(c, r, i=i) for i, (c, r) in enumerate((("marisa", "SR"), ("meiling", "SR"), ("daiyousei", "SR")))], {}, 0, random.Random(5), live_fests=[])
check("no fest same doors", a["doors"] == b2["doors"] and not any(d.get("fest") for d in a["doors"]))
# 有活動：大約 10% 的關卡有一扇 🎪 門；第 9、10 關不換；每區最多 2 扇；保留房間類型
seen_types, per_zone, bad, fest_doors, total = set(), {}, [], 0, 0
for i in range(300):
    run = R.new_run(f"f{i}", [card("marisa", "SR")], {}, 0, random.Random(i), live_fests=[F])
    for floor in range(1, 31):
        ds = R.gen_doors(run, floor, random.Random(f"{i}:{floor}"))
        total += 1
        for d in ds:
            if d.get("fest"):
                fest_doors += 1
                seen_types.add(d["type"])
                per_zone[(i, rules.zone_of(floor))] = per_zone.get((i, rules.zone_of(floor)), 0) + 1
                if rules.floor_in_zone(floor) >= 9 or d["type"] not in rules.FEST_ROOM_TYPES or d.get("hidden"):
                    bad.append((floor, d))
                if d["type"] == "battle" and not set(d["foes"]) <= set(data.fests()[F]["normals"]):
                    bad.append(("foes", d))
                if d["type"] == "event" and data.events()[d["event"]].get("fest") != F:
                    bad.append(("event", d))
check(f"fest door rate {fest_doors}/{total}", 0.05 < fest_doors / total < 0.11)
check(f"fest door rules {bad[:2]}", not bad and max(per_zone.values()) <= rules.FEST_ZONE_CAP)
check(f"fest door types {seen_types}", {"battle", "event"} <= seen_types and "trap" not in seen_types)
# 活動 BOSS：精英門 25%，一局最多一次
run = new()
run["live_fests"] = [F]
d1, d2 = {"type": "elite", "foes": ["mad_rabbit", "lost_spirit"]}, {"type": "elite", "foes": ["mad_rabbit"]}
fest.convert(run, d1, F, Rng(values=[0.1] * 3))   # 假 Rng 的 choice() 也會吃 random() 的值 (先排精英小弟)
fest.convert(run, d2, F, Rng(values=[0.1] * 3))
check("fest boss doors", d1.get("fest_boss") and d1["foes"] == ["scarlet_flandre"] and d2.get("fest_boss")
      and not run.get("fest_boss_seen"))   # 「一局一次」等真的打到才算 (換門、偷看下下一關、選別扇都不會用掉)
view = R.door_view(run, d1, False)
check("door view fest", view.get("fest") == F and "foes" not in view)
run["floor"], run["doors"] = 2, [d1]
R.choose_door(run, 0, random.Random(1))
check("fight fest boss marks seen", run["battle"]["fest_boss"] and run["fest_boss_seen"])
run["phase"], run["battle"], run["doors"] = "doors", None, [d2]
R.choose_door(run, 0, random.Random(1))
check("second boss door falls back", not run["battle"]["fest_boss"] and run["battle"]["foes"][0]["eid"] == "fairy_maid_chief"
      and run["battle"]["kind"] == "elite")
gen_boss = 0
for i in range(400):   # 同一局一直生門：活動 BOSS 門可以出現很多次，但打過一次之後就不會再打到
    r2 = R.new_run(f"b{i}", [card("marisa", "SR")], {}, 0, random.Random(i), live_fests=[F])
    r2["fest_boss_seen"] = True
    dd = {"type": "elite", "foes": ["mad_rabbit"]}
    fest.convert(r2, dd, F, random.Random(i))
    gen_boss += bool(dd.get("fest_boss"))
check("seen stops new boss doors", gen_boss == 0)

# 敵人在敵方回合施加的「N 回合」狀態：從我方下一回合才開始算 ➔ 剛好蓋到我方 N 回合 (使用者 2026-11-20)
def our_turns_with(unit, sid, rng_seed=1):
    """敵方回合剛施加完 ➔ 數接下來我方有幾回合還帶著這個狀態 (每個敵方回合照真的流程跑)"""
    n = 0
    while status.has(unit, sid) and n < 10:
        n += 1                                    # 我方一回合
        for u in combat.living(run["party"]) + combat.living(run["battle"]["foes"]):
            combat._trigger(run, u, "round_end", Rng())
        for u in run["party"] + run["battle"]["foes"]:
            status.tick(u, "rounds")
    return n
run = battle(foes=("bamboo_wraith",))
fl = combat.make_foe(0, "scarlet_flandre", "fest_boss", 1)
fl["fest_boss"], fl["kind"] = True, "boss"
run["battle"]["foes"], run["battle"]["kind"] = [fl], "boss"
quad = next(s for s in fl["skills"] if s["id"] == "four_of_a_kind")
run["battle"]["round"] = 2                        # BOSS 偶數回合放招
fl["rot"] = fl["skills"].index(quad)
combat._foe_act(run, fl, Rng())                   # 芙蘭在敵方回合用「四重存在」
check("quad applied fresh", status.find(fl, "fest_quad") and status.find(fl, "fest_quad").get("fresh"))
for u in run["party"] + run["battle"]["foes"]:   # 那個敵方回合結尾
    status.tick(u, "rounds")
check(f"quad covers 2 of our turns", our_turns_with(fl, "fest_quad") == 2)
# 燒傷 3 回合：一樣扣 3 次，也蓋到我方 3 回合
run = battle(foes=("bamboo_wraith",))
mei = run["party"][1]
status.apply(mei, "burn", turns=3, fresh=True)
for u in combat.living(run["party"]):             # 施加的那個敵方回合結尾：還不扣
    combat._trigger(run, u, "round_end", Rng())
check("fresh burn no tick same round", mei["hp"] == combat.max_hp(mei))
for u in run["party"]:
    status.tick(u, "rounds")
hp0 = mei["hp"]
turns = our_turns_with(mei, "burn")
dot = max(1, rules.round_half(combat.max_hp(mei) * 0.05))
check(f"burn 3 turns 3 ticks {turns}", turns == 3 and mei["hp"] == hp0 - 3 * dot)
# 我方施加的照舊 (例：符卡的凍住、強化)：施加的那個敵方回合結尾就開始扣
run = battle(foes=("bamboo_wraith",))
status.apply(run["battle"]["foes"][0], "freeze", turns=1)
check("ally-applied unchanged", not status.find(run["battle"]["foes"][0], "freeze").get("fresh"))
# 環境：紅霧 (全隊回合結束 −2%、守護者受傷 −10%、錢 ×1.5)
run = new()
run["floor"], run["room"] = 1, {"type": "battle", "fest": F}
combat.start(run, "normal", ["scarlet_fairy"], Rng())
bt = run["battle"]
check("env statuses", all(status.has(m, "fest_scarlet_mist") for m in run["party"])
      and status.has(run["party"][1], "fest_mist_guard") and not status.has(run["party"][0], "fest_mist_guard")
      and bt["money_mult"] == 1.5 and bt["fest"] == F)
hp0 = [m["hp"] for m in run["party"]]
bt["foes"][0]["statuses"].append({"id": "freeze", "left": 3, "stacks": 1})   # 敵人不動，只看紅霧
combat.enemy_phase(run, Rng())
check("mist dot", all(m["hp"] == h - max(1, rules.round_half(combat.max_hp(m) * 0.02)) for m, h in zip(run["party"], hp0)))
combat.finish(run)
check("env ends with battle", not any(status.has(m, "fest_scarlet_mist") for m in run["party"]))
# 四重存在：單體攻擊 40% 閃開，全體必中
f0 = make = combat.make_foe(0, "scarlet_fairy", "normal", 1)
f0["dodge"] = 0
status.apply(f0, "fest_quad")
run = new(); run["floor"] = 1; combat.start(run, "normal", ["lost_spirit"], Rng()); run["battle"]["foes"] = [f0]
check("quad dodge single", combat.deal(run, run["party"][0], f0, 1.0, Rng(values=[0.3]), single=True) == 0)
check("quad no dodge all", combat.deal(run, run["party"][0], f0, 1.0, Rng(values=[0.3])) > 0)
# 吸血鬼的契約：打出的傷害 20% 回血
run = battle(foes=("bamboo_wraith",))
mar = run["party"][0]
mar["hp"] = 10
R._equip(mar, {"rid": "fest_vampire_pact", "tier": 2})
d = combat.deal(run, mar, run["battle"]["foes"][0], 1.0, Rng(), single=True)
check(f"lifesteal {d}", mar["hp"] == min(combat.max_hp(mar), 10 + max(1, rules.round_half(d * 0.25))))   # 攻擊手 +5%
# 女僕長的懷錶：這回合多一次行動
run = battle(foes=("bamboo_wraith",))
run["battle"]["foes"][0]["base_hp"] = run["battle"]["foes"][0]["hp"] = 9999   # 打不死，才看得到換敵方回合
R._equip(run["party"][2], {"rid": "fest_maid_watch", "tier": 0, "left": 1})
check("watch uses + sup bonus", run["party"][2]["relic"]["left"] == 2)
why = combat.use_ofuda(run, "p2", None, Rng())
check(f"watch extra action {why}", why is None and run["battle"]["actions_left"] == 2)
combat.attack(run, "p0", None, Rng())
check("still our turn", run["battle"]["round"] == 1 and run["battle"]["actions_left"] == 1)
combat.attack(run, "p1", None, Rng())
check("then enemy turn", run["battle"]["round"] == 2)
# 活動 BOSS 戰：當成 BOSS (不能逃)，數值 ×6 / ×1.5 / ×1.4；打完不是 boss_clear，給活動法具 + 保留格
run = new()
run["floor"], run["room"] = 3, {"type": "elite", "fest": F, "fest_boss": True}
combat.start(run, "elite", ["scarlet_flandre"], Rng(), fest_boss=True)
fb = run["battle"]["foes"][0]
hp, atk, df = rules.enemy_stats(1, "fest_boss")
check("fest boss stats", run["battle"]["kind"] == "boss" and fb["fest_boss"] and fb["base_hp"] == hp == 180
      and abs(atk - 7.5) < 1e-9 and fb["skills"])
check("fest boss no flee", R.battle_action(run, "flee", Rng()) == "BOSS 戰不能逃")
fb["hp"] = 1
exp0 = run["exp"]
R.battle_action(run, "attack", Rng(), uid="p0")
last = run["last"]
check("fest boss after", run["phase"] == "doors" and run["boss_cleared"] == 0 and run["exp"] - exp0 == 100)
loot = last["loot"]
fest_t = [t for t in loot["treasures"] if t.get("fest") == F]
check(f"fest boss loot {loot['relics']}", any(data.relics()[r["rid"]].get("fest") == F for r in loot["relics"])
      and 1 <= len(fest_t) <= 2 and all(t["rarity"] in ("SSR", "UR", "LR") for t in fest_t)
      and len(loot["treasures"]) == len(fest_t))
# 保留格：本來就有寶物才擲 (0 / 1 / 2 = 20 / 70 / 10%)；法具 50% 換成活動法具 (等級不變)
cnt = {0: 0, 1: 0, 2: 0}
g = random.Random(1)
for _ in range(4000):
    lt = {"treasures": [{"id": "ura_pebble", "rarity": "N", "zone": 1}], "relics": []}
    fest.decorate_loot({}, F, "normal", lt, 1, g)
    cnt[len(lt["treasures"]) - 1] += 1
check(f"slot dist {cnt}", abs(cnt[0] / 4000 - 0.2) < 0.03 and abs(cnt[1] / 4000 - 0.7) < 0.03 and abs(cnt[2] / 4000 - 0.1) < 0.03)
lt = {"treasures": [], "relics": []}
fest.decorate_loot({}, F, "normal", lt, 1, g)
check("no treasure no slot", lt["treasures"] == [])
lt = {"treasures": [], "relics": [{"rid": "war_blessing", "tier": 1}]}
fest.decorate_loot({}, F, "elite", lt, 1, Rng(values=[0.1]))
check("relic swapped keeps tier", data.relics()[lt["relics"][0]["rid"]].get("fest") == F and lt["relics"][0]["tier"] == 1)
check("normal relic pool no fest", all(not data.relics()[R.roll_relic(1, random.Random(i))["rid"]].get("fest") for i in range(200)))
check("normal event door no fest", all(not data.events()[R._event_door({}, random.Random(i))["event"]].get("fest") for i in range(200)))
# 🎪 寶箱：保留格；小惡魔的交易
run = new(bag={})
run["floor"], run["phase"], run["room"] = 1, "chest", {"type": "chest", "fest": F, "locked": False, "mimic": False}
R.open_chest(run, random.Random(3))
check("fest chest", "loot" in run["room"])
run = new()
run["floor"], run["phase"], run["pocket"] = 2, "event", 5000
run["room"] = {"type": "event", "fest": F, "event": "fest_imp_deal", "etype": "special", "pending_choice": "fest_imp_deal"}
why = R.event_choice(run, True, random.Random(1))
check(f"imp deal {why}", why is None and run["pocket"] == 2000 and run["bag"]["treasures"][-1].get("fest") == F)
run["room"]["pending_choice"], run["pocket"] = "fest_imp_deal", 100
check("imp deal poor", "不夠" in R.event_choice(run, True, random.Random(1)))
# 活動門進去：🎪 戰鬥的敵人是活動怪物、環境生效
run = new()
run["live_fests"] = [F]
run["doors"] = [{"type": "battle", "foes": ["scarlet_fairy", "vampire_bat"], "fest": F}]
R.choose_door(run, 0, random.Random(2))
check("enter fest battle", run["phase"] == "battle" and run["battle"]["fest"] == F
      and {f["eid"] for f in run["battle"]["foes"]} == {"scarlet_fairy", "vampire_bat"})

# ---------------- 給畫面用：要不要選目標、現在能用的道具 ----------------
run = battle(foes=("lost_spirit", "shadow_rabbit"), bag={"eientei_salve": 1, "dango": 1, "telescope": 1, "phoenix_feather": 1, "bomb": 1})
check("target attack 2 foes", R.target_kind(run, "attack", "p0") == "enemy")
check("target heal 3 allies", R.target_kind(run, "item", item="eientei_salve") == "ally")
check("target dango", R.target_kind(run, "item", item="dango") == "enemy")
check("target bomb none", R.target_kind(run, "item", item="bomb") is None)
check("target revive nobody dead", R.target_kind(run, "item", item="phoenix_feather") is None)
check("spell target", R.target_kind(run, "spell", "p0") in ("enemy", None))
u = R.usable_items(run)
check(f"usable in battle {u}", "dango" in u and "bomb" in u and "telescope" not in u and "phoenix_feather" not in u)
run["battle"]["foes"][1]["alive"] = False
check("target attack 1 foe", R.target_kind(run, "attack", "p0") is None)
run["party"][2]["alive"], run["party"][1]["alive"] = False, False
check("revive 2 dead", R.target_kind(run, "item", item="phoenix_feather") == "dead" and "phoenix_feather" in R.usable_items(run))
check("heal 1 alive", R.target_kind(run, "item", item="eientei_salve") is None)
run = new(bag={"telescope": 1, "dango": 1, "return_talisman": 1, "substitute_doll": 1})
u = R.usable_items(run)
check(f"usable at doors {u}", "telescope" in u and "return_talisman" in u and "dango" not in u and "substitute_doll" not in u)

# ---------------- 🌸 TH07 妖妖夢的新機制 (2026-11-24) ----------------
# 👻 妖夢半靈追擊：打倒目標 ➔ 再打另一隻 ATK × 1.0；沒有別隻就不打；沒打倒也不追
_deal_calls, _orig_deal = [], combat.deal
def _spy_deal(run, a, t, m, rng, **kw):
    _deal_calls.append((t["uid"], m)); return _orig_deal(run, a, t, m, rng, **kw)
combat.deal = _spy_deal   # cast 裡用的是模組的 deal，記下打了誰、倍率多少 (戰鬥打完 battle 會清掉，看不到 log)
b = battle(team=(("youmu", "SR"),), foes=("lost_spirit",) * 3)
e0 = b["battle"]["foes"][0]
R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"youmu kills + pursuit {_deal_calls[:2]}", not e0["alive"] and _deal_calls[0] == ("e0", 2.5)
      and _deal_calls[1][0] in ("e1", "e2") and _deal_calls[1][1] == 1.0)
_deal_calls.clear()
b = battle(team=(("youmu", "SR"),), foes=("lost_spirit",))
R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"youmu pursuit needs another foe {_deal_calls}", [c for c in _deal_calls if c[1] == 1.0] == [] and _deal_calls[0] == ("e0", 2.5))
combat.deal = _orig_deal
b = battle(team=(("youmu", "SR"),), foes=("ura_mokou", "lost_spirit"), kind="boss", floor=10)
R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("youmu no kill no pursuit", b["battle"]["foes"][0]["alive"] and b["battle"]["foes"][1]["hp"] == b["battle"]["foes"][1]["base_hp"]
      and not any("半靈追擊" in x for x in b["battle"]["log"]))
# 🦋 死蝶給敵人用：每回合扣 5% 最大 HP、BOSS 扣一半 (2.5%)、扣到剩 1 不會打死
b = battle(team=(("yuyuko", "SSR"),), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
R.battle_action(b, "spell", Rng(), uid="p0")
check("yuyuko butterflies on boss", status.has(boss, "death_butterfly"))
hp_after_dmg = boss["hp"]
b2 = json.loads(json.dumps(b))
boss2 = b2["battle"]["foes"][0]
combat._trigger(b2, boss2, "round_end", Rng())
check(f"boss half dot {hp_after_dmg - boss2['hp']}", hp_after_dmg - boss2["hp"] == max(1, rules.round_half(combat.max_hp(boss2) * 0.025)))
f = {"uid": "x", "side": "enemy", "kind": "normal", "name": "t", "emoji": "", "alive": True, "base_hp": 100, "hp": 100,
     "statuses": [{"id": "death_butterfly", "left": 2, "stacks": 1}]}
combat._trigger(b2, f, "round_end", Rng())
check("normal foe full dot", f["hp"] == 95)
f["hp"] = 3; combat._trigger(b2, f, "round_end", Rng())
check("dot leaves 1", f["hp"] == 1 and f["alive"])
check("party dot unchanged (not boss)", data.statuses()["death_butterfly"]["on"]["round_end"][0]["value"] == 0.05)
# 🎻 騷靈合奏：三位都在隊上 (活著) ➔ 數字 × 1.2；固定的賽錢 × 1.2 不變；少一位 / 倒下就沒有
PR = (("lunasa", "SR"), ("merlin", "SR"), ("lyrica", "SR"))
b = battle(team=PR, foes=("lost_spirit", "lost_spirit"))
R.battle_action(b, "spell", Rng(), uid="p1")   # 梅露蘭：ATK +25% × 1.2 = 30%
v = status.find(b["party"][0], "buff_atk")["value"]
check(f"ensemble merlin {v}", abs(v - 0.3) < 1e-9 and any("騷靈合奏" in x for x in b["battle"]["log"]))
b = battle(team=PR, foes=("lost_spirit", "lost_spirit"))
R.battle_action(b, "spell", Rng(), uid="p0")   # 露娜薩：ATK −20% / DEF −15% × 1.2
e = b["battle"]["foes"][0]
check("ensemble lunasa", abs(status.find(e, "debuff_atk")["value"] - 0.24) < 1e-9 and abs(status.find(e, "debuff_def")["value"] - 0.18) < 1e-9)
b = battle(team=PR, foes=("lost_spirit", "lost_spirit"))
b["sanity"] = 500
R.battle_action(b, "spell", Rng(), uid="p2")   # 莉莉卡：常識度 +60 × 1.2 = 72，賽錢 × 1.2 (不放大)
check(f"ensemble lyrica {b['sanity']}", b["sanity"] == 572 and b["battle"]["spell_money"] == 1.2)
b = battle(team=PR, foes=("lost_spirit", "lost_spirit"))
b["party"][2]["alive"] = False
R.battle_action(b, "spell", Rng(), uid="p1")
check("ensemble needs all alive", abs(status.find(b["party"][0], "buff_atk")["value"] - 0.25) < 1e-9)
b = battle(team=(("merlin", "SR"), ("lunasa", "SR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
R.battle_action(b, "spell", Rng(), uid="p0")
check("ensemble needs all three", abs(status.find(b["party"][0], "buff_atk")["value"] - 0.25) < 1e-9
      and not any("騷靈合奏" in x for x in b["battle"]["log"]))
# 💰 莉莉卡的 × 1.2 跟小惡魔的 × 1.3 不疊，同一場取高的
b = battle(team=(("lyrica", "SR"), ("koakuma", "SR")), foes=("lost_spirit", "lost_spirit"))
R.battle_action(b, "spell", Rng(), uid="p0"); b["battle"]["acted"], b["battle"]["actions_left"] = [], 1
R.battle_action(b, "spell", Rng(), uid="p1")
check(f"money no stack {b['battle']['spell_money']}", b["battle"]["spell_money"] == 1.3)
# 🎎 人偶替身：受到的傷害 −40% (愛麗絲 SSR)
b = battle(team=(("alice_th07", "SSR"),), foes=("lost_spirit",))
al = b["party"][0]
R.battle_action(b, "spell", Rng(), uid="p0")
check("alice taunt + doll", status.has(al, "taunt") and abs(status.find(al, "doll_guard")["value"] - 0.4) < 1e-9)
hp0 = al["hp"]; foe = b["battle"]["foes"][0]
d = combat.deal(b, foe, al, 10, Rng())
exp = max(1, rules.round_half(combat.eff_atk(foe) * 10 * (1 - rules.dmg_reduction(combat.eff_def(al))) * 0.6))
check(f"doll guard cuts {d} vs {exp}", d == exp)
# 🌸 莉莉霍瓦特：全隊回血 + 春之祝福 ATK +10% (跟梅露蘭的強化・ATK 是不同狀態，會相加)
b = battle(team=(("lily_white", "R"), ("merlin", "R"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
ma = b["party"][2]
R.battle_action(b, "spell", Rng(), uid="p1"); b["battle"]["acted"], b["battle"]["actions_left"] = [], 1
ma["hp"], ma["alive"] = 10, True   # 敵人回合可能打過她，放莉莉前才設成 10
R.battle_action(b, "spell", Rng(), uid="p0")
check("lily heal", ma["hp"] > 10)
check(f"lily + merlin stack {status.stat_mult(ma, 'atk_pct')}", abs(status.stat_mult(ma, "atk_pct") - 1.3) < 1e-9)
# ❄️ 蕾蒂：嘲諷 + 敵人全體 ATK −10%；🐈 橙：連打 3 下 + 疾風；🦊 藍：連打 4～6 下；☂️ 紫：全體 + 常識度
b = battle(team=(("letty", "R"),), foes=("lost_spirit", "lost_spirit"))
R.battle_action(b, "spell", Rng(), uid="p0")
check("letty", status.has(b["party"][0], "taunt") and all(abs(status.find(f, "debuff_atk")["value"] - 0.1) < 1e-9 for f in b["battle"]["foes"]))
b = battle(team=(("chen", "R"),), foes=("ura_mokou",), kind="boss", floor=10)
R.battle_action(b, "spell", Rng(), uid="p0")
check("chen 3 hits + gale", any("打了 3 下" in x for x in b["battle"]["log"]) and status.has(b["party"][0], "gale"))
b = battle(team=(("ran", "SSR"),), foes=("ura_mokou",), kind="boss", floor=10)
R.battle_action(b, "spell", Rng(), uid="p0")
check("ran 4-6 hits", any(f"打了 {n} 下" in x for n in (4, 5, 6) for x in b["battle"]["log"]))
b = battle(team=(("yukari", "SSR"),), foes=("lost_spirit", "lost_spirit"))
b["sanity"] = 500
R.battle_action(b, "spell", Rng(), uid="p0")
check("yukari all + sanity", b["sanity"] == 540 and all(f["hp"] < 30 or not f["alive"] for f in b["battle"]["foes"]))
# 📝 敘述
check("desc youmu", DS.spell_text("youmu", 0) == "對一隻敵人造成 ATK × 2.5 的傷害；打倒的話 👻 半靈追擊另一隻敵人 ATK × 1（沒有別隻就不打）")
check("desc chen fixed hits", DS.spell_text("chen", 0).startswith("連打 3 下，每下對隨機一隻敵人造成 ATK × 0.6 的傷害"))
check("desc ensemble", DS.spell_text("lyrica", 1) == "常識度 +60；這場戰鬥的賽錢 × 1.2（不疊）；🎻 騷靈合奏：露娜薩、梅露蘭、莉莉卡都在隊上 (活著) 時，常識度的數字 × 1.2"
      and "弱化・ATK、弱化・DEF 的數字 × 1.2" in DS.spell_text("lunasa") and "騷靈合奏" not in DS.spell_text("yuyuko"))
check("desc yuyuko boss half", "BOSS 扣一半" in DS.spell_text("yuyuko", 2))
# ✅ 使用者 2026-11-24 確認數值表：莉莉回血 15 / 20 / 25%；「攻擊類」增益 / 弱化 2 ➔ 3 回合 (一回合只有一人能動，2 回合只蓋到 1 次我方行動)
lw, lu = data.spells()["lily_white"], data.spells()["lunasa"]
check("lily heal 15/20/25", [t["h"] for t in lw["tiers"]] == [0.15, 0.2, 0.25])
check("3 turns: spring / lunasa DEF; 2 turns: lunasa ATK", [e.get("turns") for e in lw["effects"]] == [None, 3]
      and {e["status"]: e["turns"] for e in lu["effects"]} == {"debuff_atk": 2, "debuff_def": 3})
for caster, sid, on_foe in (("lily_white", "spring_blessing", False), ("lunasa", "debuff_def", True)):
    b = battle(team=((caster, "R"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
    R.battle_action(b, "spell", Rng(), uid="p0")
    got = 0
    for _ in range(5):
        if b["phase"] != "battle":
            break
        holder = b["battle"]["foes"][0] if on_foe else b["party"][1]
        got += status.has(holder, sid)
        R.battle_action(b, "attack", Rng(), uid="p1", target="e0")
    check(f"{sid} 3 turns ➔ 2 ally actions ({got})", got == 2)

# 🌕 TH08 永夜抄 (2026-11-30)：8 位，職業 攻擊 2 / 守護 1 / 輔助 1 / 斥候 2 / 嚮導 2
th08 = {c: chars[c] for c in ("wriggle", "mystia", "keine", "tewi", "reisen", "eirin", "kaguya", "mokou")}
check("eirin heal 25/28/30 (2026-11-30 模擬後只補低階)", [t["h"] for t in data.spells()["eirin"]["tiers"]] == [0.25, 0.28, 0.3])
check("th08 classes", sorted(c["class"] for c in th08.values()) == sorted(["atk"] * 2 + ["guard"] + ["sup"] + ["scout"] * 2 + ["guide"] * 2))
def no_skill_foe(b, i=0):
    f = b["battle"]["foes"][i]; f["skills"] = []
    return f
def solo_turn(b):   # 我方這回合可以多動幾次，放符卡後不會馬上進敵方回合 (測狀態用)
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
# 💨 敵人的普攻 / 單體招是「單體攻擊」：疾風 (橙) 閃得掉 (TH07 時沒算到，TH08 夜盲一起修)
b = battle(team=(("chen", "R"),), foes=("lost_spirit",))
ch_, foe = b["party"][0], no_skill_foe(b)
status.apply(ch_, "gale"); status.apply(ch_, "taunt")
hp0 = ch_["hp"]; combat._foe_act(b, foe, Rng([0.0]))
check("chen gale dodges enemy attack", ch_["hp"] == hp0 and any("閃開了" in x for x in b["battle"]["log"]))
# 🦉 夜盲 (米斯蒂婭)：敵人的普攻 / 單體招有機率打空；全體招照樣打中
b = battle(team=(("mystia", "SSR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
b["sanity"] = 500; solo_turn(b)
R.battle_action(b, "spell", Rng(), uid="p0")
foe = no_skill_foe(b)
check("mystia sanity + night blind", b["sanity"] == 550 and all(abs(status.find(f, "night_blind")["value"] - 0.3) < 1e-9 for f in b["battle"]["foes"]))
ma = b["party"][1]; status.apply(ma, "taunt")
hp0 = ma["hp"]; combat._foe_act(b, foe, Rng([0.0]))
check("night blind miss", ma["hp"] == hp0 and any("打空了" in x for x in b["battle"]["log"]))
combat._foe_act(b, foe, Rng([0.5]))
check("night blind 30%: 0.5 hits", ma["hp"] < hp0)
hp1 = ma["hp"]; combat.deal(b, foe, ma, 1.0, Rng([0.0]))
check("night blind: aoe always hits", ma["hp"] < hp1)
# 🌀 波長錯亂 (鈴仙)：中了的敵人這次行動改打同伴；沒有同伴就照常行動；BOSS 機率減半
b = battle(team=(("reisen", "UR"), ("meiling", "SR")), foes=("lost_spirit", "lost_spirit"))
hp_party = [m["hp"] for m in b["party"]]
R.battle_action(b, "spell", Rng([0.0, 0.0]), uid="p0")   # 兩隻都中 (50%) ➔ 敵方回合互打
check("confused foes hit each other", sum("攻擊了同伴" in x for x in b["battle"]["log"]) >= 1
      and [m["hp"] for m in b["party"]] == hp_party and not any(status.has(f, "wave_confusion") for f in b["battle"]["foes"]))
b = battle(team=(("reisen", "UR"),), foes=("lost_spirit",))
foe = no_skill_foe(b); rs = b["party"][0]
status.apply(foe, "wave_confusion"); status.apply(rs, "taunt")
hp0 = rs["hp"]; combat._foe_act(b, foe, Rng())
check("lone confused foe acts normally", rs["hp"] < hp0 and not any("攻擊了同伴" in x for x in b["battle"]["log"]))
for roll, want in ((0.3, False), (0.2, True)):   # UR 50% × BOSS 0.5 = 25%
    b = battle(team=(("reisen", "UR"),), foes=("ura_mokou",), kind="boss", floor=10)
    solo_turn(b); R.battle_action(b, "spell", Rng([roll]), uid="p0")
    check(f"boss confusion 25% (roll {roll})", status.has(b["battle"]["foes"][0], "wave_confusion") == want)
# 💊 / 🔥 倒下時撐住、復活 (永琳 1 HP、妹紅照比例)：一位角色一場戰鬥只能被救一次
b = battle(team=(("eirin", "SSR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
ma, foe = b["party"][1], b["battle"]["foes"][0]
ma["hp"] = 5; solo_turn(b)
R.battle_action(b, "spell", Rng(), uid="p0")
check("eirin heal + elixir to lowest", ma["hp"] > 5 and status.has(ma, "hourai_elixir") and not status.has(b["party"][0], "hourai_elixir"))
combat.deal(b, foe, ma, 999, Rng())
check("elixir: hold at 1 HP once", ma["alive"] and ma["hp"] == 1 and not status.has(ma, "hourai_elixir")
      and b["battle"]["saved"] == [ma["uid"]] and any("撐住了" in x for x in b["battle"]["log"]))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("saved ally skipped ➔ elixir to the other", not status.has(ma, "hourai_elixir") and status.has(b["party"][0], "hourai_elixir"))
combat.deal(b, foe, ma, 999, Rng())
check("second hit kills", not ma["alive"])
b = battle(team=(("mokou", "UR"),), foes=("ura_mokou",), kind="boss", floor=10, bag={"substitute_doll": 1})
mo, foe = b["party"][0], b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("mokou burn + phoenix", status.has(foe, "burn") and abs(status.find(mo, "phoenix")["value"] - 0.3) < 1e-9)
combat.deal(b, foe, mo, 999, Rng())
check("phoenix revive 30% before the doll", mo["alive"] and mo["hp"] == rules.round_half(combat.max_hp(mo) * 0.3)
      and b["bag"]["items"].get("substitute_doll") == 1)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("phoenix once per battle", not status.has(mo, "phoenix") and any("已經被救過" in x for x in b["battle"]["log"]))
combat.deal(b, foe, mo, 999, Rng())
check("then the doll", mo["alive"] and mo["hp"] == 1 and "substitute_doll" not in b["bag"]["items"])
b = battle(team=(("marisa", "SR"),), foes=("lost_spirit",))
ma = b["party"][0]
status.apply(ma, "hourai_elixir"); status.apply(ma, "phoenix", value=0.4)
combat.deal(b, b["battle"]["foes"][0], ma, 999, Rng())
check("both ➔ use the bigger, drop both", ma["hp"] == rules.round_half(combat.max_hp(ma) * 0.4)
      and not status.has(ma, "hourai_elixir") and not status.has(ma, "phoenix"))
combat.finish(b); combat.start(b, "normal", ["lost_spirit"], Rng())
check("next battle can save again", not b["battle"].get("saved"))
# ⏳ 輝夜：我方好狀態、敵人壞狀態 +1 回合 (只算 rounds；跳過行動的、無敵不延長)
b = battle(team=(("kaguya", "SSR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
ka, ma, foe = b["party"][0], b["party"][1], b["battle"]["foes"][0]
status.apply(ma, "buff_atk", turns=3, value=0.2); status.apply(ma, "madness", turns=2); status.apply(ma, "invuln", turns=1)
status.apply(ma, "shield", value=0.3)
status.apply(foe, "debuff_def", turns=3, value=0.1); status.apply(foe, "freeze", turns=1); status.apply(foe, "gale", turns=2)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
left = lambda u, s: status.find(u, s)["left"]
check("kaguya extend", (left(ma, "buff_atk"), left(ma, "madness"), left(ma, "invuln"), left(ma, "shield")) == (4, 2, 1, 1)
      and (left(foe, "debuff_def"), left(foe, "freeze"), left(foe, "gale")) == (4, 1, 2) and any("⏳" in x for x in b["battle"]["log"]))
# 📚 慧音：嘲諷 + 全隊 DEF；最高階 (UR 白澤) 再淨化全隊
for r, cleansed in (("SR", False), ("UR", True)):
    b = battle(team=(("keine", r), ("marisa", "SR")), foes=("lost_spirit",))
    ma = b["party"][1]; status.apply(ma, "madness", turns=3)
    solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
    check(f"keine {r}", status.has(b["party"][0], "taunt") and status.has(ma, "buff_def") and status.has(ma, "madness") != cleansed)
# 🍀 因幡帝：常識度 + 四葉草 (隊伍) 1・2・3 次；🐛 莉格露：連打 5 下 + 打中的 DEF 弱化
b = battle(team=(("tewi", "SR"),), foes=("lost_spirit",))
b["sanity"] = 500; solo_turn(b)
R.battle_action(b, "spell", Rng(), uid="p0")
check("tewi sanity + 3 clovers", b["sanity"] == 540 and status.find(b["team"], "clover")["left"] == 3)
b = battle(team=(("wriggle", "SSR"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("wriggle 5 hits + def down", any("打了 5 下" in x for x in b["battle"]["log"])
      and abs(status.find(b["battle"]["foes"][0], "debuff_def")["value"] - 0.2) < 1e-9)
check("desc th08", "淨化" not in DS.spell_text("keine", 0) and "淨化全隊" in DS.spell_text("keine", 2) and "UR 再淨化" in DS.spell_text("keine")
      and "四葉草 3 次" in DS.spell_text("tewi", 2) and "〔SR 30%・SSR 40%・UR 50%〕" in DS.spell_text("reisen")
      and "BOSS 機率減半" in DS.spell_text("reisen") and "不延長" in DS.spell_text("kaguya"))

# 🌻 TH09 花映塚 (2026-11-30)：5 位，職業 攻擊 2 / 守護 1 / 斥候 1 / 嚮導 1
th09 = {c: chars[c] for c in ("aya", "medicine", "yuuka", "komachi", "eiki")}
check("th09 classes", sorted(c["class"] for c in th09.values()) == sorted(["atk"] * 2 + ["guard", "scout", "guide"]))
# 📷 文：單體 + 📸 取材 (這場戰鬥受到的傷害 +) + 自己疾風
b = battle(team=(("aya", "SSR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
ay, ma, boss = b["party"][0], b["party"][1], b["battle"]["foes"][0]
d0 = combat.deal(b, ma, boss, 1.0, Rng())
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("aya scoop + gale", abs(status.find(boss, "scoop")["value"] - 0.15) < 1e-9 and status.has(ay, "gale"))
d1 = combat.deal(b, ma, boss, 1.0, Rng())
check(f"scoop +15% ({d0} ➔ {d1})", abs(d1 - d0 * 1.15) <= 1)
# 🧪 梅蒂欣：☠️ 鈴蘭之毒 (回合結束扣最大 HP，BOSS 一半) + ATK 弱化
b = battle(team=(("medicine", "SR"),), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("medicine poison + atk down", all(abs(status.find(f, "lily_poison")["value"] - 0.04) < 1e-9
                                        and abs(status.find(f, "debuff_atk")["value"] - 0.15) < 1e-9 for f in b["battle"]["foes"]))
for kind, foe_id, half in (("normal", "bamboo_wraith", 1), ("boss", "ura_mokou", 0.5)):
    b = battle(foes=(foe_id,), kind=kind, floor=10)
    f = b["battle"]["foes"][0]
    status.apply(f, "lily_poison", value=0.04)
    hp0 = f["hp"]; combat._trigger(b, f, "round_end", Rng())
    check(f"lily poison {kind}", hp0 - f["hp"] == max(1, rules.round_half(combat.max_hp(f) * 0.04 * half)))
# 🌻 幽香：嘲諷 + 太陽花田 (受到的傷害 −40%、被打時反擊 ATK × 0.8 = 數字 × 2)
b = battle(team=(("yuuka", "UR"),), foes=("ura_mokou",), kind="boss", floor=10)
yu, foe = b["party"][0], b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("yuuka taunt + field", status.has(yu, "taunt") and abs(status.find(yu, "sunflower_field")["value"] - 0.4) < 1e-9
      and [a["mult"] for _, a in status.actions(yu, "on_hit")] == [0.8])
fhp = foe["hp"]
d = combat.deal(b, foe, yu, 1.0, Rng())
exp = max(1, rules.round_half(combat.eff_atk(foe, b["battle"]) * (1 - rules.dmg_reduction(combat.eff_def(yu))) * 0.6))
check(f"field cuts {d} vs {exp} + counter", d == exp and foe["hp"] < fhp and any("反擊" in x for x in b["battle"]["log"]))
# 🛶 小町：常識度 + 縮短距離〔2・3・4〕關 (每關少扣 25%，跟嚮導的少扣相乘)
b = battle(team=(("komachi", "SSR"),), foes=("lost_spirit",))
b["sanity"] = 500; solo_turn(b)
R.battle_action(b, "spell", Rng(), uid="p0")
check("komachi sanity + 3 floors", b["sanity"] == 540 and status.find(b["team"], "shorten_distance")["left"] == 3)
for team, guide in (((("komachi", "SR"),), True), ((("marisa", "SR"),), False)):
    r = new(team=team)
    status.apply(r["team"], "shorten_distance", turns=2)
    drops = []
    for _ in range(3):
        s0 = r["sanity"]; R._enter_floor(r, Rng()); drops.append(s0 - r["sanity"])
    full = rules.sanity_per_floor(1, guide)
    check(f"shorten distance 2 floors (guide {guide}) {drops}", drops == [rules.round_half(full * 0.75)] * 2 + [full])
# ⚖️ 映姬：全體；有罪 (身上有壞狀態，狂暴不算) 的再 × 1.5
b = battle(team=(("eiki", "SSR"),), foes=("bamboo_wraith", "bamboo_wraith"), floor=75)
ek, (f0, f1) = b["party"][0], b["battle"]["foes"]
status.apply(f0, "debuff_def", turns=3, value=0.0001); status.apply(f1, "enrage")
check("guilty: bad status yes, enrage no", combat.is_guilty(f0) and not combat.is_guilty(f1))
exp = lambda f, m: max(1, rules.round_half(combat.eff_atk(ek) * m * (1 - rules.dmg_reduction(combat.eff_def(f)))))
e0, e1 = exp(f0, 1.2 * 1.5), exp(f1, 1.2)
h0, h1 = f0["hp"], f1["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"eiki guilty x1.5 ({h0 - f0['hp']} vs {e0}, {h1 - f1['hp']} vs {e1})", h0 - f0["hp"] == min(h0, e0) and h1 - f1["hp"] == min(h1, e1)
      and any("有罪" in x for x in b["battle"]["log"]))
check("desc th09", "反擊 ATK ×〔SSR 0.6・UR 0.8・LR 1〕" in DS.spell_text("yuuka") and "縮短距離〔SR 2・SSR 3・UR 4〕關" in DS.spell_text("komachi")
      and "⚖️ 有罪" in DS.spell_text("eiki") and "BOSS 扣一半" in DS.spell_text("medicine") and "取材" in DS.spell_text("aya", 0))

# 🍁 TH10 風神錄 8 位 + 萃香 (2026-12-03)：輔助 3 / 守護 1 / 嚮導 1 / 斥候 1 / 攻擊 3 (含萃香)
th10 = {c: chars[c] for c in ("shizuha", "minoriko", "hina", "nitori", "momiji", "sanae", "kanako", "suwako", "suika")}
check("th10 classes", sorted(c["class"] for c in th10.values()) == sorted(["sup"] * 3 + ["guard", "guide", "scout"] + ["atk"] * 3))
# ✅ 2026-12-03 使用者看過模擬「都照建議」：雛 144、荷取每次 1 個、早苗 / 秋穰子回血 20・22・25%、椛改千里眼
SP = data.spells()
check("th10 final numbers", chars["hina"]["base"] == {"hp": 144, "atk": 15.5, "def": 21.5}
      and [t["c"] for t in SP["nitori"]["tiers"]] == [1, 1, 1]
      and [t["h"] for t in SP["sanae"]["tiers"]] == [0.2, 0.22, 0.25] and [t["h"] for t in SP["minoriko"]["tiers"]] == [0.2, 0.22, 0.25]
      and any(e.get("status") == "clairvoyance" for e in SP["momiji"]["effects"]))
# 🍂 秋靜葉：全隊落葉 (閃避)；秋之姊妹合奏 × 1.2
b = battle(team=(("shizuha", "N"), ("marisa", "SR")), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("shizuha leaves 15%", abs(status.find(b["party"][1], "fallen_leaves")["value"] - 0.15) < 1e-9)
b = battle(team=(("shizuha", "N"), ("minoriko", "R")), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("autumn sisters x1.2", abs(status.find(b["party"][1], "fallen_leaves")["value"] - 0.18) < 1e-9 and any("秋之姊妹" in x for x in b["battle"]["log"]))
# 🍠 秋穰子：全隊回血 + 這場料理素材 × 1.5 (多的照素材表抽，小數照機率)
b = battle(team=(("minoriko", "R"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("minoriko drop x1.5", b["battle"]["drop_mult"] == 1.5)
_orig_loot = R.foe_loot
R.foe_loot = lambda run, kind, rng, mult=1.0: {"items": {}, "materials": {"mat_rice": 2}, "treasures": [], "relics": [], "money": 0}
for dm, want in ((1.0, 2), (1.5, 3)):
    b = battle(team=(("marisa", "SR"),), foes=("lost_spirit",))
    b["battle"]["drop_mult"] = dm
    b["battle"]["killed"].append({"eid": "lost_spirit", "kind": "normal", "how": "killed"})
    for f in b["battle"]["foes"]:
        f["alive"] = False
    R._after_battle_step(b, Rng())
    got = sum(b["bag"]["materials"].values()) + sum(1 for p_ in b["pending"] if p_["kind"] == "materials")
    check(f"materials x{dm} = {got}", got == want)
R.foe_loot = _orig_loot
# 🎀 雛：嘲諷 + 厄運之輪 (反彈) + 收走「其他」隊友的壞狀態 (自己的留著)
b = battle(team=(("hina", "SR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
hi, ma, foe = b["party"][0], b["party"][1], b["battle"]["foes"][0]
status.apply(hi, "madness", turns=3); status.apply(ma, "madness", turns=3)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("hina taunt + wheel + cleanse others", status.has(hi, "taunt") and abs(status.find(hi, "misfortune_wheel")["value"] - 0.2) < 1e-9
      and not status.has(ma, "madness") and status.has(hi, "madness"))
fhp = foe["hp"]; d = combat.deal(b, foe, hi, 1.0, Rng())
check(f"wheel reflects 20% ({fhp - foe['hp']} of {d})", fhp - foe["hp"] == max(1, rules.round_half(d * 0.2)))
# 🥒 荷取：常識度 + 光學迷彩〔1・1・2〕次；選門時也能放 (戰鬥外)
r = new(team=(("nitori", "UR"),))
r["sanity"], r["b"] = 500, 50
check("nitori outside cast", R.cast_outside(r, "p0", Rng()) is None and r["sanity"] == 540
      and status.find(r["team"], "camo")["left"] == 1 and r["party"][0]["cd"] > 0 and r["b"] == 42)
R._start_room(r, {"type": "battle", "foes": ["lost_spirit"]}, Rng())
check("camo skips a normal battle", r["phase"] == "doors" and not status.has(r["team"], "camo"))
r = new(team=(("chiyuri", "R"),)); r["b"] = 50; R._set_doors(r, Rng())
check("chiyuri outside still rerolls", R.cast_outside(r, "p0", random.Random(3)) is None and any("可能性移動船" in x for x in r["log"]))
# 🐺 椛：單體 + 👀 千里眼〔2・3・4〕關 = 接下來那幾次選門都多看下下一關的門 (斥候效果她自己就有)
b = battle(team=(("momiji", "R"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("momiji clairvoyance 3 floors", status.find(b["team"], "clairvoyance")["left"] == 3)
r = new(team=(("momiji", "R"),))
status.apply(r["team"], "clairvoyance", turns=2)
seen = []
for _ in range(3):
    R._set_doors(r, random.Random(len(seen)))
    nxt = r["floor"] + 1
    seen.append(bool(r.get("peek")) and r["peek"]["floor"] == nxt + 1)
    R._enter_floor(r, Rng())
check(f"clairvoyance: 2 door choices peek ({seen})", seen == [True, True, False])
r = new(team=(("momiji", "R"),)); r["floor"] = 7
status.apply(r["team"], "clairvoyance", turns=1)
R._set_doors(r, random.Random(1)); peek_doors = r["peek"]["doors"]; R._enter_floor(r, Rng())
R._set_doors(r, random.Random(2))
check("peeked doors are the next doors", r["doors"] == peek_doors and r["floor"] + 1 == 9)
# 🌬️ 早苗 / 🗻 神奈子 / 🐸 諏訪子：守矢一家合奏 × 1.2 (傷害倍率、B 點也放大；B 點四捨五入)
b = battle(team=(("sanae", "SSR"), ("marisa", "SR")), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("sanae atk +20%", abs(status.find(b["party"][1], "buff_atk")["value"] - 0.2) < 1e-9)
MORIYA = (("sanae", "SSR"), ("kanako", "UR"), ("suwako", "UR"))
b = battle(team=MORIYA, foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("moriya sanae x1.2", abs(status.find(b["party"][1], "buff_atk")["value"] - 0.24) < 1e-9)
for team, want in (((("kanako", "UR"),), 4), (MORIYA, 5)):
    b = battle(team=team, foes=("ura_mokou",), kind="boss", floor=10)
    solo_turn(b); b["b"] = 30
    uid = "p1" if len(team) == 3 else "p0"
    R.battle_action(b, "spell", Rng(), uid=uid)
    check(f"kanako B +{want}", b["b"] == 30 - 15 + want and b["battle"]["foes"][0]["alive"])
b = battle(team=(("suwako", "UR"),), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("suwako tatari 5% + atk -10%", abs(status.find(boss, "tatari")["value"] - 0.05) < 1e-9 and abs(status.stat_mult(boss, "atk_pct") - 0.9) < 1e-9)
hp0 = boss["hp"]; combat._trigger(b, boss, "round_end", Rng())
check("tatari boss half", hp0 - boss["hp"] == max(1, rules.round_half(combat.max_hp(boss) * 0.05 * 0.5)))
b = battle(team=MORIYA, foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p2", target="e0")
check("moriya suwako tatari x1.2", abs(status.find(b["battle"]["foes"][0], "tatari")["value"] - 0.06) < 1e-9)
# 🍶 萃香：全體 + 醉意 (這場戰鬥 ATK +10%，最多疊 3 層；戰鬥結束就沒了)
b = battle(team=(("suika", "UR"),), foes=("ura_mokou",), kind="boss", floor=10)
su = b["party"][0]
for _ in range(4):
    solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"suika drunk x3 ({status.find(su, 'drunk')['stacks']})", status.find(su, "drunk")["stacks"] == 3 and abs(status.stat_mult(su, "atk_pct") - 1.3) < 1e-9)
combat.finish(b)
check("drunk ends with battle", not status.has(su, "drunk"))
check("desc th10", "1.35" in DS.spell_text("suika") and "收走" in DS.spell_text("hina") and "光學迷彩 1 次" in DS.spell_text("nitori") and "千里眼〔N 2・R 3・SR 4〕關" in DS.spell_text("momiji")
      and "B 點 +〔SSR 3・UR 4・LR 5〕" in DS.spell_text("kanako") and "料理素材 × 1.5" in DS.spell_text("minoriko")
      and "守矢一家" in DS.spell_text("suwako") and "傷害倍率" in DS.spell_text("suwako"))

# ❄️ 春雪異變 (2026-12-07)：我方被凍住不能動 (冬之妖精的雪球)；全隊都動不了就自動跳過這回合
from Database.ura import fest as FEST
b = battle(team=(("marisa", "SR"), ("meiling", "SR")), foes=("winter_fairy",))
ma, me, wf = b["party"][0], b["party"][1], b["battle"]["foes"][0]
status.apply(ma, "taunt")
combat._foe_act(b, wf, Rng([0.0]))   # 0.0 ➔ 放招 (雪球)，嘲諷 ➔ 打魔理沙
check("snowball freezes ally", status.has(ma, "freeze") and wf["cds"].get("snowball", 0) > 0)
check("frozen ally can't act, other can", not combat.can_act(b, ma) and combat.can_act(b, me))
b = battle(team=(("marisa", "SR"),), foes=("winter_fairy",))
ma, wf = b["party"][0], b["battle"]["foes"][0]
wf["skills"] = []
status.apply(ma, "freeze", turns=1, fresh=True)   # 敵人施加的 1 回合 ➔ 蓋到我方下一回合
r0 = b["battle"]["round"]
combat.enemy_phase(b, Rng())
check(f"all frozen ➔ skip a round ({b['battle']['round'] - r0})", b["battle"]["round"] == r0 + 2 and not status.has(ma, "freeze")
      and combat.can_act(b, ma) and any("全隊都動不了" in x for x in b["battle"]["log"]))
# 🌨️ 春雪：我方 ATK −10%，⚔️ 攻擊手另外 +10% 抵銷 (同一類 env 相加)；錢 × 1.5
b = battle(team=(("marisa", "SR"), ("meiling", "SR")), foes=("winter_fairy",))
mult0 = b["battle"]["money_mult"]
FEST.apply_environment(b, b["battle"], "th07_spring_snow")
check("spring snow env", abs(status.stat_mult(b["party"][0], "atk_pct") - 1.0) < 1e-9
      and abs(status.stat_mult(b["party"][1], "atk_pct") - 0.9) < 1e-9 and b["battle"]["money_mult"] == mult0 * 1.5)
# 🌀 紫的隙間 (御札)：一隻敵人這回合不能行動，BOSS 也有效
b = battle(team=(("marisa", "SR"),), foes=("snow_saigyou_ayakashi",), kind="boss", floor=10)
ma, boss = b["party"][0], b["battle"]["foes"][0]
ma["relic"] = {"rid": "fest_yukari_gap_relic", "tier": 0, "left": 1}
hp0 = ma["hp"]
check("gap ofuda on boss", combat.use_ofuda(b, "p0", "e0", Rng()) is None and status.has(boss, "fest_yukari_gap"))
combat.enemy_phase(b, Rng())
check("boss skipped by gap", ma["hp"] == hp0 and any("動不了" in x for x in b["battle"]["log"]) and not status.has(boss, "fest_yukari_gap"))

# 🌙 永夜異變 (2026-12-17)：🌃 永夜 我方普攻、單體招 10% 打空，🔍 斥候另外 −10% 抵銷 (同一類 env 相加)；錢 × 1.5
b = battle(team=(("marisa", "SR"), ("koakuma", "SR")), foes=("night_firefly_swarm",))
ma, ko, ff = b["party"][0], b["party"][1], b["battle"]["foes"][0]
mult0 = b["battle"]["money_mult"]
FEST.apply_environment(b, b["battle"], "th08_endless_night")
check("endless night env", abs(status.mod(ma, "miss_pct") - 0.1) < 1e-9 and abs(status.mod(ko, "miss_pct")) < 1e-9
      and status.has(ko, "fest_night_eyes") and not status.has(ma, "fest_night_eyes") and b["battle"]["money_mult"] == mult0 * 1.5)
# 🪲 螢光亂舞：打一位，打中 🦉 夜盲 20% 2 回合 (沿用米斯蒂婭的夜盲)，冷卻 3 ➔ 跟永夜疊起來 30%；斥候只剩夜盲 20%
status.apply(ma, "taunt")
combat._foe_act(b, ff, Rng([0.0]))   # 0.0 ➔ 放招，嘲諷 ➔ 打魔理沙
check("firefly blinds ally", status.has(ma, "night_blind") and abs(status.mod(ma, "miss_pct") - 0.3) < 1e-9
      and ff["cds"].get("firefly_dance", 0) > 0)
status.apply(ko, "night_blind", turns=2, value=0.2, fresh=True)
check("scout only blind", abs(status.mod(ko, "miss_pct") - 0.2) < 1e-9)
ff["hp"] = 9999
check("miss under 30%", combat.deal(b, ma, ff, 1.0, Rng([0.25]), single=True) == 0 and any("打空了" in x for x in b["battle"]["log"]))
check("hit over 30%", combat.deal(b, ma, ff, 1.0, Rng([0.35, 0.99]), single=True) > 0)   # 0.99 ➔ 沒被閃開
check("aoe ignores miss", combat.deal(b, ma, ff, 1.0, Rng([0.0])) > 0)
combat.finish(b)
check("endless night ends with battle", not any(status.has(m, s) for m in b["party"] for s in ("fest_endless_night", "fest_night_eyes")))
# ♾️ 永遠之術 (被動)：受到的傷害 −10 / 15 / 20%，🛡️ 守護者再 −5%
b = battle(team=(("marisa", "SR"), ("meiling", "SR")), foes=("stopped_clock",))
ma, me, sc = b["party"][0], b["party"][1], b["battle"]["foes"][0]
d0 = combat.deal(b, sc, ma, 3.0, Rng([0.99]), single=True)
ma["hp"] = combat.max_hp(ma)
R._equip(ma, {"rid": "fest_eternity_relic", "tier": 2})
R._equip(me, {"rid": "fest_eternity_relic", "tier": 2})
d1 = combat.deal(b, sc, ma, 3.0, Rng([0.99]), single=True)
check(f"eternity -20% ({d0} ➔ {d1})", abs(status.mod(ma, "dmg_taken_pct") + 0.2) < 1e-9 and abs(d1 - d0 * 0.8) <= 1)
check("eternity guard -25%", abs(status.mod(me, "dmg_taken_pct") + 0.25) < 1e-9)
# 🎯 赤眼催眠 (御札)：一隻敵人 🎯 幻覺 2 回合，普攻、單體招 50% 打空 (全體招照樣打中)；BOSS 也有效；🔍 斥候 +1 次
# (統整 2026-12-17 定案：原本的波長錯亂對單獨出場的活動 BOSS 沒用，改成幻覺)
b = battle(team=(("koakuma", "SR"), ("meiling", "SR")), foes=("night_eirin",), kind="boss", floor=10)
ko, me, boss = b["party"][0], b["party"][1], b["battle"]["foes"][0]
rel = {"rid": "fest_mind_shaker_relic", "tier": 0, "left": 1}
R._equip(ko, rel)
check("eye scout +1", rel["left"] == 2)
check("eye ofuda on boss", combat.use_ofuda(b, ko["uid"], boss["uid"], Rng()) is None and rel["left"] == 1
      and status.find(boss, "fest_red_eyes")["left"] == 2 and abs(status.mod(boss, "miss_pct") - 0.5) < 1e-9
      and "boss_immune" not in status.info("fest_red_eyes").get("flags", []))
me["hp"] = 99999
check("illusion miss under 50%", combat.deal(b, boss, me, 1.0, Rng([0.49]), single=True) == 0)
check("illusion hit at 50%", combat.deal(b, boss, me, 1.0, Rng([0.5, 0.99]), single=True) > 0)
check("illusion aoe still hits", combat.deal(b, boss, me, 1.0, Rng([0.0])) > 0)
status.tick(boss, "rounds")
check("illusion lasts 2 rounds", status.has(boss, "fest_red_eyes"))
status.tick(boss, "rounds")
check("illusion gone after 2", not status.has(boss, "fest_red_eyes"))
# 🏹 永夜・八意永琳：阿波羅 13 全體、天文密葬法 單體 ×1.5 + 夜盲、蓬萊之藥 血少回血、第二階段天網全體 ×1.3
ei = data.enemies()["night_eirin"]
check("eirin skills", [(s["id"], s["do"]) for s in ei["skills"]] == [("apollo_13", "attack_all"), ("astronomic_burial", "attack_one"),
                                                                      ("hourai_drug", "heal_self"), ("heaven_spider_net", "attack_all")]
      and ei["skills"][1]["status"] == "night_blind" and ei["skills"][3].get("phase2") and not ei["skills"][0].get("phase2"))

# ---------------- 決定性：同一個進度 + 同一個動作 = 同一個結果 ----------------
a = new(seed="det"); b2 = json.loads(json.dumps(a))
R.choose_door(a, 0, R.action_rng(a)); R.choose_door(b2, 0, R.action_rng(b2))
check("deterministic", a == b2)

# ---------------- 整局跑一次 (自動玩家) ----------------
import importlib.util
spec = importlib.util.spec_from_file_location("ura_sim", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
sim = importlib.util.module_from_spec(spec); spec.loader.exec_module(sim)
res = [sim.play([("flandre", "UR", 0.9), ("yumeko", "SSR", 0.9), ("daiyousei", "SR", 0.9)], dict(sim.BAGS["重裝"]), random.Random(i), 3) for i in range(5)]
check(f"full runs {[r['floor'] for r in res]}", all(r["floor"] >= 10 for r in res) and all(json.loads(json.dumps(r)) == r for r in res))

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)
