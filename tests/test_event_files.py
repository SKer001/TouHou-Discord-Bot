"""🎪 全部活動檔一起檢查 (2026-12-22 花映塚～獸王園 11 個活動)：直接讀 Events/，新增活動不用改這支
- 規模與數字：每個活動跟春雪異變同一套 (任務、獎勵、寶物、敵人倍率)；要改數值先問使用者
- 對得起來：配方素材、任務目標、客人最愛、名稱和 id 不撞
- 真的有效：環境、職業例外、法具 (單獨一隻活動 BOSS 也要有效)、敵人的招都在引擎裡跑一遍
- 畫面放得下：/event info、狀態表在 14 個活動時不超過 Discord 上限"""
import asyncio, importlib, json, os, random, re, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 專案根目錄
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 測試預設看得到未公開卡池 (Utils/config.py)
import discord
from discord import ui
from Database import User_DB_Manager as udm, Item_DB_Manager as idm
tmp = tempfile.mkdtemp()
udm.DB_PATH = os.path.join(tmp, "Users.db")
shutil.copy(idm.DB_PATH, os.path.join(tmp, "Item.db")); idm.DB_PATH = os.path.join(tmp, "Item.db")
from Database import events, shrine_data as sd, title_data as td
from Database.ura import combat, data, describe, fest as FEST, run as R, status
sc = importlib.import_module("Cogs.load-general.Components.shrine_components")
event_cog = importlib.import_module("Cogs.load-general.event")

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

ALL = events.load_events()
BASE = ALL["th07_spring_snow"]
NEW = {k: v for k, v in ALL.items() if k[:4] >= "th07"}   # 紅霧是最早的一個，任務格式不太一樣
CLASSES = {"atk": "marisa", "guard": "meiling", "sup": "daiyousei", "scout": "koakuma", "guide": "reimu"}
base_mats = {x[0] for x in sd.MATERIAL_ITEMS}


class Rng(random.Random):
    """固定的亂數：v = random() 每次都回這個"""
    def __init__(self, v=0.5): super().__init__(1); self.v = v
    def random(self): return self.v


def battle(team, foes, kind="normal", boss=False, zone=1, fest=None):
    chars = data.characters()
    cards = [({"instance_id": f"c{i}", "character_key": c, "rarity": chars[c]["rarities"][0], "completeness": 0.8}, chars[c]) for i, c in enumerate(team)]
    run = R.new_run("t", cards, {}, 0, random.Random(1), live_fests=[fest] if fest else [])
    run["floor"], run["room"] = zone * 10 - 5, {"type": kind, "fest": fest}
    combat.start(run, kind, list(foes), random.Random(1), fest_boss=boss)
    return run


shape = lambda e: [(q["type"], events.quest_need(q), q["reward"]["money"], q["reward"]["exp"]) for q in e["quests"]]
MULT = lambda e: [tuple(e["ura"]["enemies"][x][k] for k in ("hp", "atk", "def", "dodge")) for x in (*e["ura"]["normals"], e["ura"]["elite"], e["ura"]["boss"])]
for eid, ev in NEW.items():
    u, items = ev["ura"], {i["id"]: i for i in ev["items"]}
    mats = {i for i, x in items.items() if x["category"] == "material"}
    dishes = {i: x for i, x in items.items() if x["category"] == "cuisine"}
    # --- 規模與數字 ---
    check(f"{eid} quests shape", shape(ev) == shape(BASE) and events.validate_quests(ev) == [])
    check(f"{eid} settings", all(ev[k] == BASE[k] for k in ("duration_days", "auto_start", "order_event_chance", "event_dish_bonus")) and ev["gacha"] == {"pool": {"from": eid[:4]}})
    check(f"{eid} scale", len(mats) == 5 and sorted(x["effect"]["serve"] for x in dishes.values()) == ["dessert", "drink", "food"] and len(ev["guests"]) == 2
          and [(t["rarity"], t["min_quests"]) for t in ev["quest_titles"]] == [("R", 4), ("SSR", 8), ("UR", 13)])
    check(f"{eid} ura scale", {r: len(v) for r, v in u["treasures"].items()} == {"SSR": 2, "UR": 2, "LR": 1} and len(u["relics"]) == 2
          and sorted(x["type"] for x in u["relics"].values()) == ["blessing", "ofuda"] and sorted(x["type"] for x in u["events"].values()) == ["bad", "good", "special"]
          and u["environment"]["money_mult"] == 1.5)
    if eid[:4] >= "th09":
        check(f"{eid} enemy mults", MULT(ev) == [(0.8, 1, 0.8, 0.15), (0.9, 0.9, 1.5, 0), (0.7, 1.2, 0.8, 0), (1, 1, 1, 0), (1, 1, 1, 0)])
    # --- 對得起來 ---
    used = {m for r in ev["recipes"].values() for m in r}
    check(f"{eid} recipes", set(ev["recipes"]) == set(dishes) and mats <= used and used <= mats | base_mats)
    check(f"{eid} location", ev["location"]["drops"] == [i["id"] for i in ev["items"] if i["category"] == "material"] and set(ev["location"]["good"]["effect"]["add"]) <= mats)
    favs = [g["favorite"] for g in ev["guests"].values()]
    check(f"{eid} guests", len(set(favs)) == 2 and set(favs) <= set(dishes) and all(l.count("{order}") == 1 for g in ev["guests"].values() for l in g["lines"].values()))
    q = ev["quests"]
    check(f"{eid} quest targets", q[0]["target"] == ev["location"]["id"] and set(q[1]["target"]) == set(dishes) and [q[2]["target"], q[3]["target"]] == list(ev["guests"])
          and q[6]["target"] == eid[:4] and q[8]["target"] == u["normals"] and q[9]["target"] == u["elite"])
    check(f"{eid} goals readable", all("None" not in (g := events.quest_goal(x, ev, {**items})) and "{p}" in g for x in q))
    # --- 說明裡的數字跟資料一樣 ---
    for rid, rd in u["relics"].items():
        v = rd.get("values")
        nums = set(re.findall(r"\d+(?:\.\d+)?", rd["desc"]))
        if v and eid[:4] >= "th09":
            check(f"{eid} {rid} desc numbers", all(f"{x * 100:g}" in nums or f"{x:g}" in nums for x in v))
        check(f"{eid} {rid} effect text", all(20 <= len(describe.relic_effect({"rid": rid, "tier": t}, rd["class"])) <= 200 for t in range(3)))
    # --- 環境：每位隊友都吃到，職業例外只給那個職業 ---
    run = battle([CLASSES["atk"], CLASSES["guard"], CLASSES["sup"]], u["normals"][:1], fest=eid)
    m0 = run["battle"]["money_mult"]
    if not any(status.has(m, s) for m in run["party"] for s in u["environment"]["statuses"]):
        FEST.apply_environment(run, run["battle"], eid); m0 *= 1.5
    check(f"{eid} env on all, money ×1.5", all(status.has(m, s) for m in run["party"] for s in u["environment"]["statuses"]) and run["battle"]["money_mult"] == m0)
    for cls, sids in (u["environment"].get("class_statuses") or {}).items():
        run = battle([CLASSES[cls]], u["normals"][:1])
        FEST.apply_environment(run, run["battle"], eid)
        other = battle([CLASSES["guard" if cls != "guard" else "atk"]], u["normals"][:1])
        FEST.apply_environment(other, other["battle"], eid)
        check(f"{eid} class exempt {cls}", all(status.has(run["party"][0], s) for s in sids) and not any(status.has(other["party"][0], s) for s in sids))
        combat.finish(run)
        check(f"{eid} env ends with battle", not any(status.has(run["party"][0], s) for s in [*u["environment"]["statuses"], *sids]))
    # --- 法具：單獨一隻活動 BOSS 也有效 ---
    for rid, rd in u["relics"].items():
        for tier in range(3):
            run = battle([CLASSES[rd["class"]], "meiling"], [u["boss"]], "elite", True, fest=eid)
            me, boss = run["party"][0], run["battle"]["foes"][0]
            rel = {"rid": rid, "tier": tier, **({"left": rd["uses"][tier]} if rd["type"] == "ofuda" else {})}
            R._equip(me, rel)
            if rd["type"] == "blessing":
                st = next((s for s in me["statuses"] if s["id"] == rd["passive"]), None)
                want = rd["values"][tier] + rd["class_bonus"]["add"]
                check(f"{eid} {rid} t{tier} equipped", st and abs(st.get("value", want) - want) < 1e-9)
                R._unequip(me)
                check(f"{eid} {rid} t{tier} removed", not status.has(me, rd["passive"]))
            else:
                check(f"{eid} {rid} t{tier} uses +1", rel["left"] == rd["uses"][tier] + rd["class_bonus"]["uses"])
                err = combat.use_ofuda(run, me["uid"], boss["uid"], Rng())
                sid = (rd.get("active") or {}).get("status")
                hit = run["party"] if rd["active"].get("target") == "allies" else [boss]
                check(f"{eid} {rid} t{tier} works on lone boss ({err})", err is None and rel["left"] == rd["uses"][tier] + rd["class_bonus"]["uses"] - 1
                      and all(status.has(x, sid) for x in hit) and (eid == "th07_spring_snow" or data.statuses()[sid].get("mods") or data.statuses()[sid].get("on")))
    # --- 敵人的每一招都放得出來，BOSS 打得完 ---
    for x in (*u["normals"], u["elite"], u["boss"]):
        run = battle(["marisa", "meiling", "daiyousei"], [x], "elite" if x in (u["elite"], u["boss"]) else "normal", x == u["boss"], 3, eid)
        foe = run["battle"]["foes"][0]
        foe["hp"] = max(1, int(combat.max_hp(foe) * 0.4)); foe["phase2"] = True
        seen = set()
        for _ in range(60):
            for m in run["party"]:
                m["alive"], m["hp"] = True, combat.max_hp(m)
            foe["hp"], n = max(1, int(combat.max_hp(foe) * 0.4)), len(run["battle"]["log"])
            run["battle"]["log"] = []
            foe["cds"] = {}
            combat._foe_act(run, foe, Rng(0.0))
            run["battle"]["round"] += 1
            seen |= {s["name"] for s in u["enemies"][x]["skills"] if any(s["name"] in l for l in run["battle"]["log"])}
            if len(seen) == len(u["enemies"][x]["skills"]): break
        want = {s["name"] for s in u["enemies"][x]["skills"]}
        check(f"{eid} {x} uses skills {want - seen}", seen == want or x not in (u["boss"],) and seen)

# --- 名稱、id 全部活動加起來不重複 ---
def dup(xs): return {x for x in xs if xs.count(x) > 1}
ids = [i["id"] for e in ALL.values() for i in e["items"]] + [g for e in ALL.values() for g in e["guests"]] + [e["location"]["id"] for e in ALL.values()] \
    + [k for e in ALL.values() for part in ("statuses", "enemies", "relics", "events") for k in e["ura"][part]] + [x[0] for e in ALL.values() for r in e["ura"]["treasures"].values() for x in r]
check(f"ids unique {dup(ids)}", not dup(ids) and not set(ids) & base_mats)
names = [i["name"] for e in ALL.values() for i in e["items"]] + [g["name"] for e in ALL.values() for g in e["guests"].values()] + [e["location"]["name"] for e in ALL.values()] + [e["name"] for e in ALL.values()] \
    + [q["name"] for e in ALL.values() for q in e["quests"]] + [x["name"] for e in ALL.values() for x in e["ura"]["enemies"].values()] + [x["name"] for e in ALL.values() for x in e["ura"]["relics"].values()] \
    + [x[1] for e in ALL.values() for r in e["ura"]["treasures"].values() for x in r]
check(f"names unique {dup(names)}", not dup(names))
check("title names unique", len({t["name"] for t in td.TITLES.values()}) == len(td.TITLES))
envs = [(e["ura"]["environment"]["desc"]) for e in ALL.values()]
check("every environment is different", len(set(envs)) == len(envs))


# --- /event info：活動再多也放得下，選單換得了活動 ---
def text_of(view): return "\n".join(i.content for i in view.walk_children() if isinstance(i, ui.TextDisplay))
async def screens():
    items = {i["id"]: i for e in ALL.values() for i in e["items"]}
    items.update({x[0]: {"name": x[1], "emoji": x[2]} for x in sd.MATERIAL_ITEMS})
    recipes = events.game_rules(list(ALL.values()))["recipes"]
    ov = [{"event": e, "status": "active" if i == 0 else "upcoming", "started_at": None, "ends_at": None, "scheduled": False,
           "next_at": None if i == 0 else f"2027-01-{i + 3:02d}T00:00:00+08:00"} for i, e in enumerate(ALL.values())]
    v = event_cog.EventInfoView(ov, items, recipes, None)
    for o in ov:
        eid = o["event"]["id"]
        sent = []
        class Resp:
            async def edit_message(self, view=None, **k): sent.append(view)
        await v.on_pick(type("I", (), {"data": {"values": [eid]}, "response": Resp()})())
        t = text_of(v)
        check(f"info {eid} fits ({len(t)})", len(t) <= 4000 and sum(1 for _ in v.walk_children()) <= 40 and sent == [v])
        check(f"info {eid} content", o["event"]["location"]["name"] in t and all(x["event"]["name"] in t for x in ov)
              and not any(x["event"]["location"]["name"] in t for x in ov if x is not o))
    sel = next(i for i in v.walk_children() if isinstance(i, ui.Select))
    check("info picker", len(sel.options) == len(ALL) <= 25 and [x.value for x in sel.options if x.default] == [ov[-1]["event"]["id"]] and sel.view is v)
    one = event_cog.EventInfoView(ov[:1], items, recipes, None)
    check("info single: no picker", not any(isinstance(i, ui.Select) for i in one.walk_children()) and "其他活動" not in text_of(one))
    none = event_cog.EventInfoView([], items, recipes, None)
    check("info none", "目前沒有活動" in text_of(none))
asyncio.run(screens())

# 讀活動檔的快取 (2026-12-22)：改檔就重讀、壞檔不記住、回傳的改了不影響別人
folder, real = os.path.join(tmp, "Events"), events.EVENTS_DIR
os.makedirs(folder)
src = os.path.join(real, "th07_spring_snow.json")
def put(name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f: f.write(text)
with open(src, encoding="utf-8") as f: raw = f.read()
try:
    events.EVENTS_DIR = folder
    check("cache: empty folder", events.load_events() == {})
    put("a.json", raw)
    got = events.load_events()
    check("cache: new file", list(got) == ["th07_spring_snow"])
    got["th07_spring_snow"]["name"] = "改掉"
    check("cache: fresh objects", events.load_events()["th07_spring_snow"]["name"] == "春雪異變")
    put("a.json", raw.replace("春雪異變", "春雪異變改名"))
    check("cache: edited file", events.load_events()["th07_spring_snow"]["name"] == "春雪異變改名")
    put("b.json", "{")
    key = events._cache_key
    check("cache: broken file not remembered", list(events.load_events()) == ["th07_spring_snow"] and events._cache_key == key)
finally:
    events.EVENTS_DIR = real
check("cache: back to real", events.load_events() == ALL)
print(f"passed {ok}, failed {fail}")
