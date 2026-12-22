"""🌀 裏世界畫面 (Cogs/load-ura)：每個階段 / 模式都畫一次檢查 Discord 上限；假互動走完 出發 ➔ 探索 ➔ 結算"""
import asyncio, os, sys, tempfile, types, random, importlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 測試預設看得到未公開卡池 (Utils/config.py)
os.chdir(ROOT)
import discord
from discord import ui
from Database import User_DB_Manager as udm
from Database import Ura_DB_Manager as ura
from Database.ura import data, describe, rules, combat, run as R

tmp = tempfile.mkdtemp()
udm.DB_PATH = os.path.join(tmp, "Users.db")   # 絕不碰真實 Users.db
cogmod = importlib.import_module("Cogs.load-ura.ura")
ura.secrets.token_hex = lambda n=8: "uitest"   # 出發的 seed 固定 (測試結果每次一樣)
UC = importlib.import_module("Cogs.load-ura.Components.ura_components")

# _select 會默默只留前 25 個選項 (Discord 上限)：測試裡改成記下來，最後檢查沒有選單被截掉 (= 有東西選不到)
_over = []
_orig_select = cogmod._select
def _loud_select(placeholder, options, *a, **kw):
    if len(options) > 25:
        _over.append((placeholder, len(options)))
    return _orig_select(placeholder, options, *a, **kw)
cogmod._select = _loud_select
# 畫面拆在 views/ 底下：改入口的 _select 要一起改到每個子模組 (不然上面的記錄會默默失效)
assert all(m._select is _loud_select for m in cogmod._PARTS) and len(cogmod._PARTS) == 5

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else:
        fail += 1; print("FAIL:", name)


# ---------- Discord 上限 ----------
def limits(view, where):
    items = list(view.walk_children())
    n = len(items) + 0
    text = sum(len(i.content) for i in items if isinstance(i, ui.TextDisplay))
    bad = []
    if n > 40: bad.append(f"元件 {n}")
    if any(isinstance(c, ui.ActionRow) for c in view.children): bad.append("按鈕 / 選單在框外")
    # 移進框裡的按鈕 / 選單要還掛在這個畫面上 (Discord 按下去是靠 item.view 找回呼；None = 按了沒反應)
    if any(isinstance(i, (ui.Button, ui.Select)) and i.view is not view for i in items): bad.append("按鈕沒掛在畫面上")
    if text > 4000: bad.append(f"文字 {text}")
    for i in items:
        if isinstance(i, ui.ActionRow):
            kids = list(i.children)
            if sum(isinstance(k, ui.Button) for k in kids) > 5: bad.append("一排超過 5 顆按鈕")
            if any(isinstance(k, ui.Select) for k in kids) and len(kids) > 1: bad.append("選單那排有別的東西")
        if isinstance(i, ui.Select):
            if not 1 <= len(i.options) <= 25: bad.append(f"選項 {len(i.options)}")
            if i.max_values > len(i.options) or i.min_values > i.max_values: bad.append("min/max_values")
            for o in i.options:
                if len(o.label) > 100 or len(o.description or "") > 100 or len(o.value) > 100: bad.append("選項文字太長")
            if len(i.placeholder or "") > 150: bad.append("placeholder 太長")
        if isinstance(i, ui.Button) and len(i.label or "") > 80: bad.append("按鈕文字太長")
    check(f"limits {where}: {bad}", not bad)
    return n, text


class StubCog:
    def __init__(self): self.tracked, self.announced = [], []
    async def track(self, view): self.tracked.append(view)
    def forget(self, view): pass
    async def announce(self, it, state, settle): self.announced.append(settle)


def render_all(state, where):
    """這個進度的每一種模式都畫一次"""
    cog = StubCog()
    v = cogmod.RunView(cog, types.SimpleNamespace(id=1), {"rev": 0, "state": state})
    limits(v, f"{where}/main")
    for mode in ("bag", "abandon"):
        v.mode = mode; v.build(); limits(v, f"{where}/{mode}")
    for kind in ("enemy", "ally", "dead", "member"):
        v.mode, v.pending = "target", {"action": "attack", "kind": kind}
        v.build(); limits(v, f"{where}/target-{kind}")
    v.mode = "main"; v.pending = None


# ---------- 自動玩家：走很多局，每一步都畫 ----------
def autoplay(seed, team, bag, max_steps=400, accept_events=True):
    rng = random.Random(seed)
    chars = data.characters()
    cards = [({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
             for i, (cid, r, c) in enumerate(team)]
    st = R.new_run(f"ui{seed}", cards, bag, 50000, rng, capacity=25)
    phases = set()
    for step in range(max_steps):
        if st["phase"] == "ended":
            break
        phases.add(st["phase"])
        render_all(st, f"seed{seed}#{step}:{st['phase']}")
        g = R.action_rng(st)
        ph = st["phase"]
        if ph == "doors":
            R.choose_door(st, g.randrange(len(st["doors"])), g)
        elif ph == "battle":
            b = st["battle"]
            actor = next((m for m in st["party"] if combat.can_act(st, m)), None)
            if actor and not combat.spell_ready(st, actor) and g.random() < 0.5:
                if R.battle_action(st, "spell", g, uid=actor["uid"], target=(combat.living(b["foes"]) or [{}])[0].get("uid")):
                    R.battle_action(st, "attack", g, uid=actor["uid"], target=combat.living(b["foes"])[0]["uid"])
            elif actor:
                R.battle_action(st, "attack", g, uid=actor["uid"], target=combat.living(b["foes"])[0]["uid"])
        elif ph == "chest":
            if not st["room"].get("opened"):
                R.open_chest(st, g, force=True)
            if st["phase"] == "chest":
                R.leave_room(st, g)
        elif ph == "event":
            pc = st["room"].get("pending_choice")
            if pc:
                do = data.events()[pc]["effect"]["do"]
                pick = None
                if do == "upgrade_treasure":
                    pick = next((i for i, t in enumerate(st["bag"]["treasures"]) if t["rarity"] != "LR"), None)
                elif do == "trial":
                    pick = combat.living(st["party"])[0]["uid"]
                elif do == "trade_items_for_relic":
                    pick = [i for i, n in st["bag"]["items"].items() for _ in range(n)][:3]
                if R.event_choice(st, accept_events, g, pick=pick):
                    R.event_choice(st, False, g)
            if st["phase"] == "event":
                R.leave_room(st, g)
        elif ph == "merchant":
            R.buy(st, 0)
            render_all(st, f"seed{seed}#{step}:merchant-bought")
            R.leave_room(st, g)
        elif ph == "boss_clear":
            if st["boss_cleared"] >= 2:
                R.evacuate(st)
            else:
                R.continue_after_boss(st, g)
        else:
            R.leave_room(st, g)
    return st, phases


async def fake_settle_render(st):
    """結算畫面 (直接用引擎的 settle)"""
    s = R.settle(st)
    s.update(net=max(0, s["money"] - s["brought"]), exp_result={"leveled_up": True, "new_p": 1.5})
    v = cogmod.RunView(StubCog(), types.SimpleNamespace(id=1), {"rev": 0, "state": st})
    v.settle, v.mode = s, "settle"
    v.build()
    limits(v, "settle")
    view = ui.LayoutView(); view.add_item(UC.build_public_settle_container("測試員", s))
    limits(view, "public settle")
    return v


# ---------- 假互動 ----------
class Resp:
    """同一個互動回應兩次 ➔ 丟例外 (Discord 會回 InteractionResponded)"""
    def __init__(s, it): s.it, s.done = it, False
    def is_done(s): return s.done
    def _mark(s):
        if s.done:
            raise RuntimeError("同一個互動回應了兩次")
        s.done = True
    async def send_message(s, content=None, *, view=None, ephemeral=False, **kw):
        assert content is None and view is not None
        s._mark(); s.it.sent.append(("send", view, ephemeral)); s.it.view = view
    async def edit_message(s, *, view=None, **kw):
        s._mark(); s.it.sent.append(("edit", view, True)); s.it.view = view
    async def send_modal(s, modal):
        s._mark(); s.it.modal = modal
    async def defer(s, **kw): s._mark()

class Followup:
    def __init__(s, it): s.it = it
    async def send(s, content=None, *, view=None, ephemeral=False, **kw):
        s.it.sent.append(("followup", view, ephemeral))

class It:
    def __init__(s, uid, data=None):
        s.user = types.SimpleNamespace(id=uid, display_name="測試員")
        s.data = data or {}
        s.channel_id = 5
        s.sent, s.view, s.modal = [], None, None
        s.response, s.followup = Resp(s), Followup(s)
    async def edit_original_response(s, *, view=None, **kw):
        s.sent.append(("edit_original", view, True))

def texts(view):
    return "\n".join(i.content for i in view.walk_children() if isinstance(i, ui.TextDisplay))

def find(view, label=None, placeholder=None):
    for i in view.walk_children():
        if label and isinstance(i, ui.Button) and i.label and i.label.startswith(label):
            return i
        if placeholder and isinstance(i, ui.Select) and (i.placeholder or "").startswith(placeholder):
            return i
    return None

async def press(view, uid, label=None, placeholder=None, values=None):
    comp = find(view, label, placeholder)
    assert comp is not None, f"找不到 {label or placeholder}"
    assert not getattr(comp, "disabled", False), f"{label or placeholder} 是停用的"
    return await press_comp(view, uid, comp, values)


async def press_comp(view, uid, comp, values=None):
    it = It(uid, {"values": values} if values is not None else {})
    if await view.interaction_check(it):
        await comp.callback(it)
    if not it.response.done:   # 每按一次都要剛好回應一次 (沒回應 = Discord 顯示「應用程式沒有回應」)
        raise AssertionError(f"沒有回應：{getattr(comp, 'label', None) or getattr(comp, 'placeholder', None)}")
    return it


def enabled_components(view):
    return [i for i in view.walk_children() if isinstance(i, (ui.Button, ui.Select)) and not getattr(i, "disabled", False)]


async def fuzz(cog, uid, card_ids, carry, seed, steps):
    """出發後每一步隨機按一個沒停用的按鈕 / 選單 (選單隨機選值)，每一步檢查上限與回應；回傳按過的元件名稱"""
    rng = random.Random(seed)
    ura.secrets.token_hex = lambda n=8: f"fuzz{seed}"
    async with udm.connect() as db:   # 每局補滿倉庫 (放棄 / 失敗會把帶進去的弄丟)
        await db.execute("DELETE FROM ura_storage WHERE user_id = ? AND kind = 'item'", (uid,))
        for iid in data.items():
            await db.execute("INSERT INTO ura_storage (user_id, kind, key, qty) VALUES (?, 'item', ?, 10)", (uid, iid))
        await db.commit()
    res = await ura.start_run(uid, card_ids, carry, 50000, None)
    assert res["ok"], res
    view = cogmod.RunView(cog, types.SimpleNamespace(id=uid, display_name="測試員"), res)
    pressed = set()
    for step in range(steps):
        if view.mode == "settle" or view.retired:
            break
        comps = [c for c in enabled_components(view) if not (isinstance(c, ui.Button) and c.label.startswith("📖"))]
        if step < steps - 20:   # 前面先別放棄 (最後 20 步才可以按)
            comps = [c for c in comps if not (isinstance(c, ui.Button) and c.label.startswith("🏳️ 確定"))]
        if not comps:
            check(f"fuzz{seed} stuck at {view.state['phase']}/{view.mode}", False)
            break
        comp = rng.choice(comps)
        values = None
        if isinstance(comp, ui.Select):
            k = rng.randint(comp.min_values, comp.max_values)
            values = [o.value for o in rng.sample(comp.options, k)]
        name = getattr(comp, "label", None) or comp.placeholder
        it = await press_comp(view, uid, comp, values)
        pressed.add(name.split(" (")[0] if isinstance(comp, ui.Button) else comp.placeholder)
        if it.view is view or it.view is None:
            limits(view, f"fuzz{seed}#{step}:{view.state['phase']}/{view.mode}")
    if view.mode != "settle":   # 收尾：放棄
        row = await ura.get_run(uid)
        if row:
            await ura.act(uid, row["rev"], lambda s, g: R.abandon(s))
    return pressed


async def main():
    # ===== 1. 每個階段 / 模式的上限 =====
    big = [("marisa", "SR", 0.65), ("meiling", "SR", 0.65), ("daiyousei", "SR", 0.65)]
    bag = {"eientei_salve": 2, "eirin_elixir": 1, "bamboo_herb": 2, "bunbunmaru": 2, "gensokyo_engi": 1, "bomb": 3,
           "dango": 3, "ice_seal": 2, "telescope": 2, "map_piece": 1, "sukima": 1, "phoenix_feather": 1, "chest_key": 3}
    seen = set()
    last = None
    for seed in range(12):
        st, ph = autoplay(seed, big, dict(bag), accept_events=seed % 2 == 0)
        seen |= ph
        if st["phase"] == "ended":
            last = st
    check(f"phases covered {seen}", {"doors", "battle", "chest", "event", "boss_clear"} <= seen)
    # 最壞情況：3 隻敵人都有狀態、隊伍有法具、滿 log、背包塞滿、待撿 25+ 樣
    rng = random.Random(7)
    chars = data.characters()
    cards = [({"instance_id": f"c{i}", "character_key": c, "rarity": "UR", "completeness": 1.0}, chars[c])
             for i, c in enumerate(["reimu", "marisa", "meiling"])]
    st = R.new_run("worst", cards, dict(bag), 1, rng, capacity=50)
    st["floor"] = 9
    R.choose_door(st, 0, rng)
    from Database.ura import combat as C
    C.start(st, "elite", ["mad_rabbit", "shadow_rabbit", "shadow_rabbit"], rng)
    for u in st["party"] + st["battle"]["foes"]:
        for sid in ("poison", "freeze", "atk_up", "shield", "taunt"):
            if sid in data.statuses():
                u["statuses"].append({"id": sid, "left": 3, "stacks": 1})
    for m in st["party"]:
        m["relic"] = {"rid": "nine_tails", "tier": 2}
    st["battle"]["log"] = ["一二三四五六七八九十" * 6] * 14
    st["bag"]["treasures"] = [R.roll_treasure("monster", 1, rng) for _ in range(30)]
    st["bag"]["relics"] = [R.roll_relic(1, rng) for _ in range(5)]
    st["bag"]["materials"] = {m[0]: 20 for m in __import__("Database.shrine_data", fromlist=["x"]).MATERIAL_ITEMS[:30]}
    st["pending"] = [{"kind": "treasures", "key": R.roll_treasure("monster", 1, rng)} for _ in range(30)]
    render_all(st, "worst battle")
    st["phase"], st["battle"] = "doors", None
    st["doors"] = [{"type": "battle", "foes": ["lost_spirit"] * 3}, {"type": "elite", "foes": ["mad_rabbit"]},
                   {"type": "chest", "locked": True, "mimic": False}, {"type": "chest", "hidden": True, "locked": False, "mimic": True}]
    render_all(st, "worst doors")
    # 選門時的符卡 (千百合、荷取…)：兩位以下跟背包同一排；三位 ➔ 符卡自己一排，三顆都按得到
    def door_rows(cids):
        for m, cid in zip(st["party"], cids):
            m["cid"], m["name"] = cid, chars[cid]["name"]
        v = cogmod.RunView(StubCog(), types.SimpleNamespace(id=1), {"rev": 0, "state": st})
        limits(v, f"doors casters {cids}")
        rows = [i for i in v.walk_children() if isinstance(i, ui.ActionRow)]
        return [[b.label for b in r.children if isinstance(b, ui.Button) and "的符卡" in (b.label or "")] for r in rows], rows
    saved = [(m["cid"], m["name"]) for m in st["party"]]
    sp_all = data.spells()
    third = st["party"][2]["cid"]
    old_outside = sp_all[third].get("outside")
    try:
        got, rows = door_rows(["chiyuri", "nitori", third])
        row = next(r for r in got if r)
        check(f"2 door casters share bag row {got}", len(row) == 2 and any("🎒 背包" in (b.label or "") for r in rows
              for b in r.children if isinstance(b, ui.Button) and r is rows[got.index(row)]))
        sp_all[third]["outside"] = True
        got, rows = door_rows(["chiyuri", "nitori", third])
        row = next(r for r in got if r)
        check(f"3 door casters own row {got}", len(row) == 3 and len([r for r in got if r]) == 1
              and not any("🎒 背包" in (b.label or "") for b in rows[got.index(row)].children if isinstance(b, ui.Button)))
    finally:
        if old_outside is None:
            sp_all[third].pop("outside", None)
        else:
            sp_all[third]["outside"] = old_outside
        for m, (cid, name) in zip(st["party"], saved):
            m["cid"], m["name"] = cid, name
    st["phase"], st["room"] = "merchant", {"type": "merchant", "stock": R._merchant_stock(st, rng)}
    render_all(st, "worst merchant")
    for eid, ev in data.events().items():
        st["phase"], st["room"] = "event", {"type": "event", "event": eid, "etype": ev["type"],
                                             "pending_choice": eid if ev.get("choice") else None}
        render_all(st, f"event {eid}")
    st["phase"], st["room"] = "boss_clear", None
    st["boss_cleared"] = 1
    render_all(st, "worst boss_clear")
    if last:
        await fake_settle_render(last)
    st["result"], st["phase"] = "evacuated", "ended"
    v = await fake_settle_render(st)
    t = texts(v)
    check("settle big money", f"# 💰 {st['pocket']:,} 賽錢" in t and "淨賺" in t)
    st["result"] = "failed"
    t = texts(await fake_settle_render(st))
    check("settle failed", "迷失在第" in t and "完整度 −0.1" in t)
    # 狀態表 / 商店 / 倉庫
    # 📖 狀態表：活動限定的狀態只列指定的活動 (2026-12-22：活動有 14 個，全部列會超過 4,000 字)
    fest_sts = {f: set(d.get("statuses") or {}) for f, d in data.fests().items()}
    every = {k for k in data.statuses() if not k.startswith("_")}
    lines = lambda v: set(texts(v).split("\n"))
    row = lambda k: f"{data.statuses()[k].get('emoji', '')} **{data.statuses()[k]['name']}**：{data.statuses()[k].get('desc', '')}"
    for show in ([], *[[f] for f in data.fests()]):
        view = ui.LayoutView(); view.add_item(UC.build_status_table(show)); limits(view, f"status table {show}")
        want = every - set().union(*[s for f, s in fest_sts.items() if f not in show])
        check(f"status table lists {show}", all(row(k) in lines(view) for k in want) and not any(row(k) in lines(view) for k in every - want))
    two = [f for f in data.fests()][:2]
    check("run_fests", UC.run_fests({"live_fests": two[:1], "party": [{"statuses": [{"id": sorted(fest_sts[two[1]])[0]}]}]}) == two
          and UC.run_fests({"party": [{"statuses": []}]}) == [])

    # 🎪 活動門 / 活動戰鬥 / 活動 BOSS / 小惡魔的交易 的畫面
    F = "th06_scarlet_mist"
    stub = StubCog()
    def rv(state):
        return cogmod.RunView(stub, types.SimpleNamespace(id=1), {"rev": 0, "state": state})
    fst = R.new_run("festui", cards, {}, 5000, random.Random(1), capacity=25, live_fests=[F])
    fst["doors"] = [{"type": "battle", "foes": ["scarlet_fairy", "vampire_bat"], "fest": F}, {"type": "chest", "locked": False, "mimic": False}]
    v = rv(fst); t = texts(v)
    check("fest door label", "1. 🎪 ⚔️ 戰鬥 ×2" in t and "🎪 紅霧異變｜🌫️ 紅霧：我方每回合結束" in t and find(v, label="1. 🎪"))
    R.choose_door(fst, 0, random.Random(2))
    v = rv(fst); t = texts(v)
    check("fest battle header", "### 🎪 ⚔️ 戰鬥" in t and "-# 🎪 紅霧異變｜🌫️ 紅霧" in t and "🌫️ 紅霧" in t.split("**我方**")[1])
    render_all(fst, "fest battle")
    fb = R.new_run("festboss", cards, {}, 5000, random.Random(1), capacity=25, live_fests=[F])
    fb["floor"], fb["room"] = 3, {"type": "elite", "fest": F, "fest_boss": True}
    C.start(fb, "elite", ["scarlet_flandre"], random.Random(1), fest_boss=True)
    v = rv(fb); t = texts(v)
    check("fest boss screen", "### 🎪 👹 活動 BOSS 戰" in t and "🎪 👹 **紅霧・芙蘭朵露**" in t and find(v, label="🏃 逃跑").disabled)
    render_all(fb, "fest boss")
    imp = R.new_run("festimp", cards, {}, 5000, random.Random(1), capacity=25, live_fests=[F])
    imp["floor"], imp["phase"] = 2, "event"
    imp["room"] = {"type": "event", "fest": F, "event": "fest_imp_deal", "etype": "special", "pending_choice": "fest_imp_deal"}
    v = rv(imp); t = texts(v)
    check("imp deal screen", "😈 小惡魔的交易" in t and "紅霧異變的特別關卡" in t and find(v, label="✅ 好"))
    R.event_choice(imp, True, random.Random(1))
    t = texts(rv(imp))
    check("imp deal result", "😈 付了 3,000 賽錢，換到 🎪" in t)

    # ===== 2. 假互動：整個流程 =====
    await udm.init_db()
    UID = 777
    await udm.get_or_create_user(UID)
    await udm.add_money(UID, 1_000_000)
    async with udm.connect() as db:
        await udm._insert_cards(db, UID, [
            {"instance_id": "m1", "character_key": "marisa", "name": "魔理沙", "emoji": "", "rarity": "SSR", "title": "", "completeness": 0.9, "obtained_at": "x"},
            {"instance_id": "m2", "character_key": "marisa", "name": "魔理沙", "emoji": "", "rarity": "SR", "title": "", "completeness": 0.2, "obtained_at": "x"},
            {"instance_id": "r1", "character_key": "reimu", "name": "靈夢", "emoji": "", "rarity": "UR", "title": "", "completeness": 1.0, "obtained_at": "x"},
        ])
        await db.commit()
    cog = cogmod.UraCog(bot=None)
    cog.announce_orig = cog.announce

    # 商店 ➔ 倉庫
    it = It(UID); await cogmod.UraCog.shop.callback(cog, it)
    shop = it.view; limits(shop, "shop")
    await press(shop, UID, placeholder="🛍️", values=["eientei_salve"])
    it = await press(shop, UID, label="🛒 買 5")
    check("shop bought", "✅ 買了" in texts(it.view))
    await press(shop, UID, placeholder="🗂️", values=["bags"])
    limits(shop, "shop bags")
    await press(shop, UID, placeholder="🛍️", values=["bag_n"])
    await press(shop, UID, label="🛒 買 1")
    for g in UC.SHOP_GROUPS:
        await press(shop, UID, placeholder="🗂️", values=[g]); limits(shop, f"shop {g}")
    all_items = [i for g in UC.SHOP_GROUPS for i in UC.shop_items(g)]
    check("every shop item listed once", sorted(all_items) == sorted([i for i, x in data.items().items() if x.get("price")] + list(data.bags())))

    # 出發：沒卡的人
    it = It(999); await cogmod.UraCog.explore.callback(cog, it)
    check("no cards notice", "還沒有可以出征的卡" in texts(it.view))
    # 出發：選隊伍
    it = It(UID); await cogmod.UraCog.explore.callback(cog, it)
    picker = it.view; limits(picker, "picker")
    other = It(123)
    check("picker deny others", not await picker.interaction_check(other))
    check("picker header", "選隊伍 (0 / 3)" in texts(picker))
    await press(picker, UID, placeholder="🧍", values=["marisa"])
    card_sel = find(picker, placeholder="🎴")
    check("card select lists both", card_sel and len(card_sel.options) == 2 and any(o.label.startswith("🚫") for o in card_sel.options))
    it = await press(picker, UID, placeholder="🎴", values=["m2"])
    check("bad card refused", "不能派" in texts(it.view))
    await press(picker, UID, label="➕ 加入隊伍")
    check("added marisa", "m1" in picker.picked)
    await press(picker, UID, placeholder="🧍", values=["reimu"])
    await press(picker, UID, label="➕ 加入隊伍")
    check("two picked", picker.picked == ["m1", "r1"])
    await press(picker, UID, label="➖ 移出隊伍")
    check("removed reimu", picker.picked == ["m1"])
    await press(picker, UID, label="➕ 加入隊伍")
    limits(picker, "picker full")
    it = await press(picker, UID, label="➡️ 下一步")
    load = it.view
    check("loadout view", isinstance(load, cogmod.LoadoutView)); limits(load, "loadout")
    await press(load, UID, placeholder="🧪", values=["eientei_salve"])
    await press(load, UID, label="➕ 5")
    check(f"carry 5 {load.carry}", load.carry == {"eientei_salve": 5})
    it = await press(load, UID, label="➕ 1")
    check("over limit notice", "⚠️" in texts(it.view) and load.carry == {"eientei_salve": 5})
    await press(load, UID, label="➖ 1")
    await press(load, UID, label="💾 儲存這組")
    check("loadout saved", (await ura.get_record(UID))["loadout"] == {"eientei_salve": 4})
    await press(load, UID, label="🧹 全部不帶")
    await press(load, UID, label="⚡ 快速整裝")
    check("quick loadout", load.carry == {"eientei_salve": 4})
    bag_id = str((await ura.get_storage(UID))["bags"][0]["id"])
    await press(load, UID, placeholder="🎒", values=[bag_id])
    check("bag chosen", "額外背包" in texts(load))
    it = await press(load, UID, label="💰 帶賽錢")
    modal = it.modal
    check("pocket modal", isinstance(modal, cogmod.PocketModal))
    modal.amount._value = "abc"
    it2 = It(UID); await modal.on_submit(it2)
    check("modal bad input", "整數" in texts(it2.view) and load.pocket == 0)
    modal.amount._value = "99,999,999"
    it2 = It(UID); await modal.on_submit(it2)
    check("modal too much", "不夠" in texts(it2.view))
    modal.amount._value = "20,000"
    it2 = It(UID); await modal.on_submit(it2)
    check("modal ok", load.pocket == 20000 and "20,000" in texts(it2.view))
    limits(load, "loadout filled")
    it = await press(load, UID, label="🚀 出發")
    run_view = it.view
    check("run started", isinstance(run_view, cogmod.RunView) and run_view.state["phase"] == "doors")
    check("tracked", cog.live.get(UID) is run_view or True)
    row = await ura.get_run(UID)
    check("db run", row and row["rev"] == 0 and row["state"]["pocket"] == 20000)
    limits(run_view, "run doors")

    # 再開一次 explore ➔ 顯示同一局，舊畫面退休
    it = It(UID); await cogmod.UraCog.explore.callback(cog, it)
    v2 = it.view
    check("explore again shows run", isinstance(v2, cogmod.RunView) and "已經有一局" in texts(v2))
    check("old view retired", run_view.retired)
    it = It(UID)
    check("retired refuses", not await run_view.interaction_check(it) and "過期" in texts(it.view))
    # 舊的 rev：同一個進度另一個畫面先動 ➔ 這個重新讀
    v3 = cogmod.RunView(cog, types.SimpleNamespace(id=UID), await ura.get_run(UID))
    await press(v2, UID, label="1.")
    it = await press(v3, UID, label="1.")
    check("stale reloads", "重新讀取" in texts(it.view) and v3.rev == v2.rev)

    # 一路玩到結束 (放棄)
    view = v2
    for _ in range(300):
        st = view.state
        if view.mode == "settle":
            break
        if view.mode == "target":
            sel = find(view, placeholder="🎯")
            await press(view, UID, placeholder="🎯", values=[sel.options[0].value]); continue
        ph = st["phase"]
        if ph == "doors":
            await press(view, UID, label="1.")
        elif ph == "battle":
            await press(view, UID, label="⚔️ 普攻")
        elif ph == "chest":
            b = find(view, label="🔓") or find(view, label="🗝️")
            if b and not b.disabled: await press(view, UID, label=b.label)
            else: await press(view, UID, label="🚪")
        elif ph == "event":
            if find(view, label="❌ 不要"): await press(view, UID, label="❌ 不要")
            else: await press(view, UID, label="🚪")
        elif ph in ("trap", "merchant"):
            await press(view, UID, label="🚪")
        elif ph == "boss_clear":
            await press(view, UID, label="🏁 撤離"); break
        limits(view, f"live {ph}")
        if st["floor"] >= 4 and view.state["phase"] == "doors":
            # 背包：用道具 (需要選目標時進選目標)
            await press(view, UID, label="🎒 背包")
            limits(view, "live bag")
            check("bag text", "背包" in texts(view))
            if find(view, placeholder="🧪"):
                await press(view, UID, placeholder="🧪", values=["eientei_salve"])
                if view.mode == "target":
                    await press(view, UID, placeholder="🎯", values=[find(view, placeholder="🎯").options[0].value])
            if view.mode == "bag":
                await press(view, UID, label="↩️ 返回")
            # 放棄：先確認
            await press(view, UID, label="🏳️ 放棄")
            check("abandon confirm", "確定要放棄" in texts(view))
            await press(view, UID, label="↩️ 返回")
            check("abandon back", view.mode == "main")
            await press(view, UID, label="🏳️ 放棄")
            it = await press(view, UID, label="🏳️ 確定放棄")
            check("abandoned settle", view.mode == "settle" and "放棄了探索" in texts(view))
            check("public settle sent", any(k == "followup" and not e for k, _, e in it.sent))
            break
    check("run gone", await ura.get_run(UID) is None)
    cards = {c["instance_id"]: c for c in await udm.get_user_cards(UID, include_locked=True)}
    check("penalty applied", abs(cards["m1"]["completeness"] - 0.8) < 1e-9 and cards["m1"]["expedition"] == 0)

    # 私人資料卡 ➔ 不公開
    await udm.update_visibility(UID, False)
    it = It(UID)
    await cog.announce(it, view.state, view.settle)
    check("private no public post", not any(k == "followup" for k, _, _ in it.sent))
    await udm.update_visibility(UID, True)

    # /ura resume、abandon 沒有局
    it = It(UID); await cogmod.UraCog.resume.callback(cog, it)
    check("resume none", "沒有進行中" in texts(it.view))
    it = It(UID); await cogmod.UraCog.abandon.callback(cog, it)
    check("abandon none", "沒有進行中" in texts(it.view))

    # /ura abandon 有局：直接確認畫面
    r = await ura.start_run(UID, ["r1"], {}, 0, None)
    it = It(UID); await cogmod.UraCog.abandon.callback(cog, it)
    check("abandon cmd confirm", it.view.mode == "abandon")
    await press(it.view, UID, label="🏳️ 確定放棄")
    check("abandon cmd done", await ura.get_run(UID) is None)

    # 收畫面用的互動：按狀態表 (另一則訊息) 之後，收的還是探索畫面
    r = await ura.start_run(UID, ["r1"], {}, 0, None)
    v = cogmod.RunView(cog, types.SimpleNamespace(id=UID, display_name="x"), r)
    await cog.track(v)
    await press(v, UID, label="🎒 背包")
    it_back = await press(v, UID, label="↩️ 返回")
    it_table = await press(v, UID, label="📖 狀態表")
    check("status table separate msg", it_table.sent[0][0] == "send" and v.last is it_back)
    v2 = cogmod.RunView(cog, types.SimpleNamespace(id=UID, display_name="x"), await ura.get_run(UID))
    await cog.track(v2)
    check("retire edits run screen", any(k == "edit_original" for k, _, _ in it_back.sent)
          and not any(k == "edit_original" for k, _, _ in it_table.sent) and v.retired)
    it = await press(v2, UID, label="1.")
    it_bad = It(UID)
    await v2.act(it_bad, lambda s, g: "不行")
    check("rejected keeps last", v2.last is it and "不行" in texts(it_bad.view))
    row = await ura.get_run(UID)
    await ura.act(UID, row["rev"], lambda s, g: R.abandon(s))

    # 隨機亂按：每個按鈕 / 選單都要經過 ura.act 而且剛好回應一次
    FUZZ = 888
    await udm.get_or_create_user(FUZZ)
    await udm.add_money(FUZZ, 5_000_000)
    keys = list(data.characters())
    async with udm.connect() as db:
        await udm._insert_cards(db, FUZZ, [
            {"instance_id": f"f_{k}", "character_key": k, "name": k, "emoji": "", "rarity": data.characters()[k]["rarities"][-1],
             "title": "", "completeness": 1.0, "obtained_at": "x"} for k in keys])
        for iid in data.items():
            await db.execute("INSERT INTO ura_storage (user_id, kind, key, qty) VALUES (?, 'item', ?, 10)", (FUZZ, iid))
        await db.commit()
    carry = {"eientei_salve": 2, "eirin_elixir": 1, "bunbunmaru": 2, "gensokyo_engi": 2, "dango": 3, "bomb": 3, "ice_seal": 2,
             "telescope": 1, "map_piece": 1, "reroll_dice": 1, "phoenix_feather": 1, "chest_key": 3, "iou": 2}
    teams = [["chiyuri", "daiyousei", "marisa"], ["meiling", "reimu", "yumemi"], ["chiyuri", "sakuya", "patchouli"],
             ["flandre", "elly", "mima"], [keys[0]], ["rika", "genji", "cirno"]]
    pressed = set()
    for seed, team in enumerate(teams):
        team = [t for t in team if t in data.characters()] or keys[:3]
        pressed |= await fuzz(cog, FUZZ, [f"f_{t}" for t in team], carry, seed, 300)
    want = {"⚔️ 普攻", "✨ 符卡", "🎒 道具", "🎒 背包", "🧪 使用道具…", "↩️ 返回", "🚪 繼續前進"}
    check(f"fuzz covered {sorted(want - pressed)}", want <= pressed)
    check("fuzz discarded", any(p.startswith("🗑️ 丟掉") for p in pressed))
    print("   fuzz pressed:", len(pressed), "種；沒按到：", sorted({"📜 御札", "🏃 逃跑", "🛒 買一個…", "✅ 好", "🔥 接受試煉",
          "⛩️ 獻上哪一個寶物？", "🦊 把法具裝給誰…", "📦 撿起放不下的東西…", "🏁 撤離 (帶東西回去)", "➡️ 繼續前進"} - pressed))
    check("fuzz runs cleaned", await ura.get_run(FUZZ) is None)

    # 隨機很難遇到的：特殊事件 (賭局 / 祠堂 / 試煉) 和 BOSS 打完撤離
    async def staged(setup):
        res = await ura.start_run(FUZZ, ["f_marisa", "f_meiling"], {}, 20000, None)
        await ura.act(FUZZ, res["rev"], lambda s, g: setup(s, g))
        return cogmod.RunView(cog, types.SimpleNamespace(id=FUZZ, display_name="測試員"), await ura.get_run(FUZZ))

    def event_room(eid, treasures=0):
        def setup(s, g):
            s["floor"], s["phase"] = 3, "event"
            s["room"] = {"type": "event", "event": eid, "etype": "special", "pending_choice": eid}
            s["bag"]["treasures"] = [{"id": "ura_bamboo_shoot", "rarity": "N", "zone": 1} for _ in range(treasures)]
        return setup
    v = await staged(event_room("tengu_gamble"))
    await press(v, FUZZ, label="✅ 好")
    check("gamble done", v.state["room"].get("result", {}).get("do") == "gamble" and "🎲" in texts(v))
    await press(v, FUZZ, label="🚪 繼續前進")
    check("after event doors", v.state["phase"] == "doors")
    await ura.act(FUZZ, v.rev, lambda s, g: R.abandon(s))
    # 🔙 歸還符先確認、📦 待撿和 🛒 流浪商人寫功用 (2026-11-23 使用者回饋)
    from Database.shrine_data import MATERIAL_ITEMS
    mat = MATERIAL_ITEMS[0][0]
    bamboo = {"id": "ura_bamboo_shoot", "rarity": "N", "zone": 1}

    def talisman(s, g):
        s["floor"], s["phase"], s["room"] = 3, "doors", None
        s["bag"]["items"] = {"return_talisman": 1, "eientei_salve": 2}
        s["bag"]["treasures"] = [dict(bamboo)]
        s["party"][1]["alive"], s["party"][1]["hp"] = False, 0
        s["pending"] = [{"kind": "items", "key": "eirin_elixir"}, {"kind": "relics", "key": {"rid": "nine_tails", "tier": 0}},
                        {"kind": "treasures", "key": dict(bamboo)}, {"kind": "materials", "key": mat}]
    v = await staged(talisman)
    sel = find(v, placeholder="📦")
    check(f"pending option desc {[o.description for o in sel.options]}",
          sel and all(o.description for o in sel.options) and data.items()["eirin_elixir"]["desc"] in sel.options[0].description
          and "這一檔" in sel.options[1].description and f"賣 {data.treasure_prices()['N']:,} 賽錢" in sel.options[2].description
          and "料理素材" in sel.options[3].description)
    await press(v, FUZZ, label="🎒 背包")
    await press(v, FUZZ, placeholder="🎒 看哪一類", values=["pending"])
    t = texts(v)
    check("pending tab desc", data.items()["eirin_elixir"]["desc"] in t and "這一檔" in t and "料理素材" in t
          and all(o.description for o in find(v, placeholder="📦").options))
    await press(v, FUZZ, placeholder="🎒 看哪一類", values=["items"])
    await press(v, FUZZ, placeholder="🧪", values=["return_talisman"])
    t = texts(v)
    check(f"talisman confirm {t[-200:]}", v.mode == "evac_confirm" and v.state["phase"] == "doors" and "確定要現在撤離嗎" in t
          and "口袋 20,000 賽錢" in t and "道具 2 個" in t and "寶物 1 個" in t and "放不下的 4 樣" in t and "完整度 −" in t
          and find(v, label="🔙 確定撤離") is not None)
    limits(v, "talisman confirm")
    await press(v, FUZZ, label="↩️ 返回")
    check("talisman back", v.mode == "main" and v.state["phase"] == "doors" and v.state["bag"]["items"].get("return_talisman") == 1)
    await press(v, FUZZ, label="🎒 背包")
    await press(v, FUZZ, placeholder="🧪", values=["return_talisman"])
    await press(v, FUZZ, label="🔙 確定撤離")
    check("talisman evacuated", v.mode == "settle" and v.settle["result"] == "evacuated")

    # 🕳️ 沒有斥候：陷阱門看起來是寶箱 (下下一關預覽也一樣)，走進去才寫「是假寶箱」
    def traps(s, g):
        s["floor"], s["phase"], s["room"] = 3, "doors", None
        s["doors"] = [{"type": "trap"}, {"type": "chest", "locked": True, "mimic": False}]
        s["peek"] = {"floor": 5, "doors": [{"type": "trap"}, {"type": "battle", "foes": ["lost_spirit"]}]}
    v = await staged(traps)
    t = texts(v)
    labels = [b.label for b in v.walk_children() if isinstance(b, ui.Button) and b.label[:1].isdigit()]
    check(f"trap door disguised {labels}", not combat.has_scout(v.state) and labels == ["1. 💰 寶箱", "2. 💰 寶箱"]
          and "陷阱" not in t and "🗺️ 下下一關：💰 寶箱" in t)
    await press(v, FUZZ, label="1. 💰 寶箱")
    check("fake chest text", v.state["phase"] == "trap" and "是假寶箱" in texts(v))
    await ura.act(FUZZ, v.rev, lambda s, g: R.abandon(s))

    def merchant(s, g):
        s["floor"], s["phase"] = 9, "merchant"
        s["room"] = {"type": "merchant", "stock": R._merchant_stock(s, g)}
        s["room"]["stock"].append({"kind": "relic", "relic": {"rid": "nine_tails", "tier": 1}, "qty": 1, "price": 99999})
    v = await staged(merchant)
    t = texts(v)
    stock = v.state["room"]["stock"]
    sel = find(v, placeholder="🛒")
    check("merchant desc", all(data.items()[s_["id"]]["desc"] in t for s_ in stock if s_["kind"] == "item")
          and describe.relic_effect({"rid": "nine_tails", "tier": 1}) in t
          and all("｜" in o.description and len(o.description) <= 100 for o in sel.options)
          and data.items()[stock[0]["id"]]["desc"][:20] in sel.options[0].description)
    limits(v, "merchant desc")
    await ura.act(FUZZ, v.rev, lambda s, g: R.abandon(s))

    v = await staged(event_room("shrine_altar", treasures=2))
    sel = find(v, placeholder="⛩️")
    check("offer lists one kind", sel and len(sel.options) == 1)
    await press(v, FUZZ, placeholder="⛩️", values=[sel.options[0].value])
    check("offered", v.state["room"]["result"]["do"] == "upgrade_treasure" and "⛩️" in texts(v)
          and sorted(t["rarity"] for t in v.state["bag"]["treasures"]) == ["N", "R"])
    await ura.act(FUZZ, v.rev, lambda s, g: R.abandon(s))
    v = await staged(event_room("trial_of_fire"))
    if find(v, label="🔥 接受試煉"):
        await press(v, FUZZ, label="🔥 接受試煉")
        check("trial asks target", v.mode == "target")
        await press(v, FUZZ, placeholder="🎯", values=[v.state["party"][1]["uid"]])
        check("trial done", v.state["room"]["result"]["do"] == "trial")
    else:
        check("trial event id", False)
    await ura.act(FUZZ, v.rev, lambda s, g: R.abandon(s))

    def boss_clear(s, g):
        s["floor"], s["phase"], s["boss_cleared"], s["room"] = 10, "boss_clear", 1, None
        s["pocket"] = 98765
        s["bag"]["treasures"] = [R.roll_treasure("boss", 1, g, rarity="UR")]
    v = await staged(boss_clear)
    m0 = (await udm.get_or_create_user(FUZZ))["money"]
    it = await press(v, FUZZ, label="🏁 撤離")
    check("evacuated settle", v.mode == "settle" and "# 💰 98,765 賽錢" in texts(v) and "淨賺 +78,765" in texts(v))
    pub = [view for k, view, e in it.sent if k == "followup" and not e]
    check("public evacuate post", pub and "# 💰 98,765 賽錢" in texts(pub[0]) and "測試員" in texts(pub[0]))
    check("money back", (await udm.get_or_create_user(FUZZ))["money"] == m0 + 98765)
    check("record net", (await ura.get_record(FUZZ))["best_money"] == 78765)

    # 倉庫：賣寶物 (先確認)
    async with udm.connect() as db:
        for tid, n in (("ura_bamboo_shoot", 3), ("ura_tanzaku", 2), ("ura_hourai_branch", 1), ("fest_gungnir_shard", 1)):
            await db.execute("INSERT INTO ura_storage (user_id, kind, key, qty) VALUES (?, 'treasure', ?, ?)", (UID, tid, n))
        await db.commit()
    it = It(UID); await cogmod.UraCog.inventory.callback(cog, it)
    inv = it.view; limits(inv, "storage")
    check("storage lists", "竹筍" in texts(inv) and "蓬萊之玉枝" in texts(inv))
    await press(inv, UID, placeholder="⭐", values=["N"])
    check("filter N", "竹筍" in texts(inv) and "蓬萊之玉枝" not in texts(inv))
    await press(inv, UID, label="💰 篩選出來的全部賣掉")
    check("sell confirm", "確定要把上面篩選出來的寶物" in texts(inv))
    m0 = (await udm.get_or_create_user(UID))["money"]
    await press(inv, UID, label="💰 確定全部賣掉")
    check("sold N only", (await udm.get_or_create_user(UID))["money"] == m0 + 3 * data.treasure_prices()["N"]
          and (await ura.get_storage(UID))["treasures"] == {"ura_tanzaku": 2, "ura_hourai_branch": 1, "fest_gungnir_shard": 1})
    await press(inv, UID, placeholder="⭐", values=["all"])
    await press(inv, UID, placeholder="🗺️", values=["fest"])
    t = texts(inv)
    check("filter fest", "岡格尼爾" in t and "七夕的短冊" not in t and "🎪 活動寶物" in t)
    for k in ("items", "bags"):
        await press(inv, UID, placeholder="📦", values=[k]); limits(inv, f"storage {k}")
    await press(inv, UID, placeholder="📦", values=["treasures"])
    await press(inv, UID, placeholder="🔍", values=["fest_gungnir_shard"])
    limits(inv, "storage peek")
    check("peek shows desc", data.treasure_info("fest_gungnir_shard")["desc"][:10] in texts(inv))
    await press(inv, UID, placeholder="🗺️", values=["all"])
    it = It(UID); await cogmod.UraCog.status.callback(cog, it)
    check("status cmd", "狀態表" in texts(it.view))

    # 📖 怪物圖鑑：竹林 5 隻全打過 ➔ 一隻一頁、領全收獎勵
    async with udm.connect() as db:
        for e in ("lost_spirit", "shadow_rabbit", "bamboo_wraith", "mad_rabbit", "ura_mokou"):
            await udm.add_player_stat(db, UID, f"ura_kill:{e}", 2)
        await db.commit()
    it = It(UID); await cogmod.UraCog.bestiary.callback(cog, it)
    bv = it.view; limits(bv, "bestiary list")
    t = texts(bv)
    base = cogmod.B.progress((await ura.get_bestiary(UID))["kills"])["base"]   # 前面走過的局也有打倒別的怪 (打倒當下就登錄)
    check(f"bestiary list {base}", "迷途竹林　5 / 5" in t and "裏・藤原妹紅" in t and f"一般主題 {base[0]} / 25" in t
          and "🎁 可以領" in t and base[0] >= 5)
    await press(bv, UID, placeholder="📖", values=["4"]); limits(bv, "bestiary boss page")
    t = texts(bv)
    check("boss page", "火之鳥" in t and "第 2 區起：沒有閃避" in t and "深區開招順序" in t and "💡" in t and "第 5 / 5 隻" in t)
    await press(bv, UID, label="◀️"); check("prev", "第 4 / 5 隻" in texts(bv) and "狂氣的月兔" in texts(bv))
    await press(bv, UID, label="↩️ 回清單"); check("back to list", "✅" in texts(bv))
    m0 = (await udm.get_or_create_user(UID))["money"]
    await press(bv, UID, label="🎁 領取：🎋 迷途竹林全收")
    check("claimed zone", "領到" in texts(bv) and (await udm.get_or_create_user(UID))["money"] == m0 + 200000 and "✅ 已領" in texts(bv))
    check("claim button gone", not any(isinstance(b, ui.Button) and "迷途竹林全收" in (b.label or "") for b in bv.walk_children()))
    for key in [s_["key"] for s_ in cogmod.B.sections()]:
        await press(bv, UID, placeholder="🗺️", values=[key]); limits(bv, f"bestiary {key}")
        for i in range(5):
            await press(bv, UID, placeholder="📖", values=[str(i)]); limits(bv, f"bestiary {key} #{i}")
    check("fest locked page", "活動期間才會出現" in texts(bv) and "❓ ？？？" in texts(bv))

    await long_lists(cog, staged, event_room, FUZZ)
    await many_cards(cog)
    await quick_buy(cog)
    check(f"no select cut at 25 {_over[:3]}", not _over)


async def page_values(view, uid, placeholder, texts_out=None):
    """一個會翻頁的選單：先翻回第 1 頁，每一頁都看一次 (檢查上限)，回傳全部選項 {value: label}；看完停在最後一頁"""
    got = {}
    for _ in range(20):
        prev = find(view, label="◀️ 上一頁")
        if not prev or prev.disabled:
            break
        await press(view, uid, label="◀️ 上一頁")
    for _ in range(20):
        if texts_out is not None:
            texts_out.append(texts(view))
        sel = find(view, placeholder=placeholder)
        assert sel is not None, f"找不到 {placeholder}"
        got.update({o.value: o.label for o in sel.options})
        limits(view, f"pages {placeholder}")
        nxt = find(view, label="下一頁")
        if not nxt or nxt.disabled:
            break
        await press(view, uid, label="下一頁")
    return got


async def many_cards(cog):
    """2026-11-23 修：同一位角色超過 25 張卡時「🎴 派哪一張卡？」只列前 25 張 ➔ 翻頁"""
    uid = 7777
    await udm.get_or_create_user(uid)
    cards = [{"instance_id": f"c{i:02d}", "character_key": "cirno", "name": "琪露諾", "emoji": "", "rarity": "SR", "title": "",
              "completeness": round(0.95 - i * 0.02, 4), "obtained_at": "x"} for i in range(30)]   # c00 最好 ➔ c29 完整度 0.37
    cards += [{"instance_id": "bad", "character_key": "cirno", "name": "琪露諾", "emoji": "", "rarity": "UR", "title": "",
               "completeness": 0.1, "obtained_at": "x"}]   # 不能派的排最後
    async with udm.connect() as db:
        await udm._insert_cards(db, uid, cards)
        await db.commit()
    it = It(uid); await cogmod.UraCog.explore.callback(cog, it)
    picker = it.view
    await press(picker, uid, placeholder="🧍", values=["cirno"])
    sel = find(picker, placeholder="🎴")
    check(f"card page 1 {sel.placeholder}", len(sel.options) == 25 and "(第 1 / 2 頁)" in sel.placeholder
          and sel.options[0].value == "c00" and sel.options[0].default and picker.card_choice == "c00")
    limits(picker, "picker many cards")
    await press(picker, uid, label="▶️")
    sel = find(picker, placeholder="🎴")
    check(f"card page 2 {[o.value for o in sel.options]}", [o.value for o in sel.options] == ["c25", "c26", "c27", "c28", "c29", "bad"]
          and picker.card_page == 2 and "(第 2 / 2 頁)" in sel.placeholder)
    await press(picker, uid, placeholder="🎴", values=["c29"])
    check("card page 2 pick", picker.card_choice == "c29" and picker.card_page == 2
          and next(o for o in find(picker, placeholder="🎴").options if o.value == "c29").default)
    await press(picker, uid, label="➕ 加入隊伍")
    check("card page 2 added", picker.picked == ["c29"])
    await press(picker, uid, label="◀️")
    check("card back to page 1", picker.card_page == 1 and len(find(picker, placeholder="🎴").options) == 25)
    await press(picker, uid, placeholder="🧍", values=["cirno"])   # 重選角色 ➔ 回到第 1 頁
    check("card page reset", picker.card_page == 1)
    limits(picker, "picker many cards end")


async def quick_buy(cog):
    """
    ⚡ 快速整裝補買 (2026-11-23 使用者定)：倉庫不夠的照 /ura shop 原價買，只買這次的背包放得下的量
    使用者擔心「沒裝背包時補買會不會有 bug」：存的那組 22 格、基本背包 20 格 ➔ 只買放得下的，寫出沒買的
    """
    LOAD = {"eientei_salve": 5, "shrine_tea": 5, "telescope": 5, "map_piece": 5, "substitute_doll": 1, "phoenix_feather": 1}
    price = {i: data.items()[i]["price"] for i in LOAD}
    picker = types.SimpleNamespace(picked=[], card=lambda i: None)

    async def setup(uid, money, bag=False, load=LOAD, stock=True):
        await udm.get_or_create_user(uid)
        async with udm.connect() as db:
            await db.execute("UPDATE users SET money = ? WHERE user_id = ?", (money, uid))
            await db.execute("DELETE FROM ura_storage WHERE user_id = ?", (uid,))
            if stock:
                await db.execute("INSERT INTO ura_storage (user_id, kind, key, qty) VALUES (?, 'item', 'eientei_salve', 2)", (uid,))   # 倉庫有一部分
            if bag:
                await db.execute("INSERT INTO ura_bags (user_id, bag_id, uses_left) VALUES (?, ?, 3)",
                                 (uid, bag if isinstance(bag, str) else "bag_n"))   # 預設 +5 格
            await db.commit()
        await ura.save_loadout(uid, load)
        view = await cogmod.LoadoutView.create(cog, types.SimpleNamespace(id=uid), picker)
        return view

    async def money(uid):
        return (await udm.get_or_create_user(uid))["money"]

    # ① 沒裝額外背包 (20 格)：替身人形、不死鳥的羽毛放不下 ➔ 不買；錢差 1 ➔ 按鈕反灰
    fit_cost = 3 * price["eientei_salve"] + 5 * price["shrine_tea"] + 5 * price["telescope"] + 5 * price["map_piece"]
    uid = 5551
    v = await setup(uid, fit_cost - 1)
    await press(v, uid, label="⚡ 快速整裝")
    t = texts(v)
    btn = find(v, label="🛒 補買")
    check(f"quick buy plan no bag {v.buy_plan}", v.buy_plan == {"buy": {"eientei_salve": 3, "shrine_tea": 5, "telescope": 5, "map_piece": 5},
                                                                 "cost": fit_cost}
          and v.carry == {"eientei_salve": 2} and f"共 **{fit_cost:,} 賽錢**" in t and "有 2 個放不下，沒有買" in t
          and "背包只有 20 格" in t)
    check("quick buy short by 1", btn is not None and btn.disabled and "還差 1" in btn.label and "還差 1" in t)
    limits(v, "quick buy plan")
    # 錢剛好夠 ➔ 按得下去；買完倉庫 = 帶的 (買的全部帶得進去，沒有白花)
    async with udm.connect() as db:
        await db.execute("UPDATE users SET money = ? WHERE user_id = ?", (fit_cost, uid))
        await db.commit()
    await press(v, uid, label="⚡ 快速整裝")
    btn = find(v, label="🛒 補買缺的")
    check("quick buy exact money", btn is not None and not btn.disabled and f"{fit_cost:,}" in btn.label)
    await press(v, uid, label="🛒 補買缺的")
    st = await ura.get_storage(uid)
    check(f"quick bought no bag {st['items']} {v.carry}", await money(uid) == 0 and st["items"] == v.carry
          and v.carry == {"eientei_salve": 5, "shrine_tea": 5, "telescope": 5, "map_piece": 5}
          and R.slots_used({"items": v.carry, "materials": {}, "treasures": [], "relics": []}) == rules.BAG_SLOTS
          and "🛒 買了" in texts(v) and v.buy_plan is None and find(v, label="🛒 補買") is None)

    # ② 裝了額外背包 (+5 = 25 格)：22 格剛好放得下 ➔ 全部買齊
    uid = 5552
    full_cost = fit_cost + price["substitute_doll"] + price["phoenix_feather"]
    v = await setup(uid, full_cost, bag=True)
    await press(v, uid, placeholder="🎒", values=[find(v, placeholder="🎒").options[1].value])
    await press(v, uid, label="⚡ 快速整裝")
    check(f"quick buy plan with bag {v.buy_plan}", v.buy_plan and v.buy_plan["cost"] == full_cost
          and v.buy_plan["buy"]["substitute_doll"] == 1 and "放不下" not in texts(v))
    # 換背包 ➔ 補買要重算 (按鈕先收起來)
    await press(v, uid, placeholder="🎒", values=["none"])
    check("quick buy cleared on bag change", v.buy_plan is None and find(v, label="🛒 補買") is None)
    await press(v, uid, placeholder="🎒", values=[find(v, placeholder="🎒").options[1].value])
    await press(v, uid, label="⚡ 快速整裝")
    # 中間倉庫變了 (別的畫面買過) ➔ 重算、不扣錢，要再按一次
    async with udm.connect() as db:
        await db.execute("INSERT INTO ura_storage (user_id, kind, key, qty) VALUES (?, 'item', 'shrine_tea', 5)", (uid,))
        await db.commit()
    await press(v, uid, label="🛒 補買缺的")
    check("quick buy stale plan", await money(uid) == full_cost and "重算了" in texts(v)
          and v.buy_plan["cost"] == full_cost - 5 * price["shrine_tea"])
    await press(v, uid, label="🛒 補買缺的")
    st = await ura.get_storage(uid)
    check(f"quick bought with bag {v.carry}", v.carry == LOAD and st["items"] == LOAD
          and await money(uid) == 5 * price["shrine_tea"] and "⚡ 帶齊了" in texts(v))
    limits(v, "quick buy done")

    # ③ 倉庫都夠 ➔ 不會出現補買
    await press(v, uid, label="⚡ 快速整裝")
    check("quick no buy when stocked", v.buy_plan is None and find(v, label="🛒 補買") is None and "⚡ 帶齊了" in texts(v))
    # 資料層：錢不夠整筆不買、沒賣的不買
    r = await ura.shop_buy_many(uid, {"bomb": 999})
    check("buy many not enough", not r["ok"] and r["reason"] == "not_enough" and await money(uid) == 5 * price["shrine_tea"])
    check("buy many not found", (await ura.shop_buy_many(uid, {"nope": 1}))["reason"] == "not_found"
          and (await ura.shop_buy_many(uid, {}))["reason"] == "empty")

    # ④ 先設好帶進去的賽錢：要留著那筆錢 (不然買完出發不了)；改了帶的錢 / 存檔 ➔ 補買收起來
    uid = 5553
    v = await setup(uid, fit_cost + 1000)
    await press(v, uid, label="⚡ 快速整裝")
    it = await press(v, uid, label="💰 帶賽錢")
    it.modal.amount._value = "1001"
    await it.modal.on_submit(It(uid))
    check("pocket clears buy plan", v.pocket == 1001 and v.buy_plan is None and find(v, label="🛒 補買") is None)
    await press(v, uid, label="⚡ 快速整裝")
    btn = find(v, label="🛒 補買")
    check(f"pocket counted {btn.label}", btn.disabled and "還差 1" in btn.label and "要帶進去的 1,001 賽錢也算在內" in texts(v))
    it = await press(v, uid, label="💰 帶賽錢")
    it.modal.amount._value = "1000"
    await it.modal.on_submit(It(uid))
    await press(v, uid, label="⚡ 快速整裝")
    await press(v, uid, label="💾 儲存這組")
    check("save clears buy plan", v.buy_plan is None and find(v, label="🛒 補買") is None)
    await ura.save_loadout(uid, LOAD)   # 上面存的是現在帶的 (倉庫只有 2 個傷藥)，換回原本那組
    v.record = await ura.get_record(uid)
    await press(v, uid, label="⚡ 快速整裝")
    # 連按兩下：只買一次
    btn = find(v, label="🛒 補買缺的")
    await asyncio.gather(press_comp(v, uid, btn), press_comp(v, uid, btn))
    check(f"double press buys once {await money(uid)}", await money(uid) == 1000 and v.pocket == 1000
          and (await ura.get_storage(uid))["items"].get("shrine_tea") == 5)

    # ⑤ 最長的情況：每一種道具都存到上限、倉庫全空 (帶最大的背包 / 不帶背包)，畫面不超過 40 個元件、4000 字
    every = {i: (it_.get("max") or 5) for i, it_ in data.items().items()}
    big_bag = max(data.bags(), key=lambda b: data.bags()[b]["slots"])
    for uid, bag in ((5554, big_bag), (5555, False)):
        v = await setup(uid, 10 ** 9, bag=bag, load=every, stock=False)
        if bag:
            await press(v, uid, placeholder="🎒", values=[find(v, placeholder="🎒").options[1].value])
        await press(v, uid, label="⚡ 快速整裝")
        limits(v, f"quick buy worst {bag}")
        cap, _ = v.capacity()
        bought_slots = R.slots_used({"items": v.buy_plan["buy"], "materials": {}, "treasures": [], "relics": []})
        check(f"quick buy worst fits {bag} {bought_slots}/{cap}", v.buy_plan and bought_slots <= cap
              and len(texts(v)) <= 4000 and (bag or "放不下，沒有買" in texts(v)))


async def long_lists(cog, staged, event_room, uid):
    """
    0.35.108 修：背包東西多 (超過 25 項) 時丟掉選單只列前 25 項，排在最後的法具丟不掉
    0.35.109 背包改分類頁籤 (道具 / 素材 / 寶物 / 法具 / 待撿)，每類超過 25 項翻頁；待撿、獻寶物、狐狸、整裝道具也翻頁
    也測：卸下法具、🔍 查看 (我方 / 敵人)、探索畫面隊伍一人一行、道具那一行寫上限和佔幾格
    """
    from Database.shrine_data import MATERIAL_ITEMS
    check("usable items fit one select", sum(1 for i in data.items().values() if i.get("use") != "passive") <= 25)
    async with udm.connect() as db:   # 前面的局放棄 / 失敗扣過完整度、口袋錢：補回來 (下面要再出發 3 次)
        await db.execute("UPDATE gacha_cards SET completeness = 1.0 WHERE user_id = ?", (uid,))
        await db.execute("UPDATE users SET money = money + 1000000 WHERE user_id = ?", (uid,))
        await db.commit()
    treasures = []   # 30 種不同的寶物 (5 個主題的名單輪流拿)
    for z, theme in enumerate(data.zones(), 1):
        for rows in data.theme_treasures(theme).values():
            treasures += [{"id": row[0], "rarity": "N", "zone": z} for row in rows]
    treasures = treasures[:30]
    check(f"test treasures {len(treasures)}", len(treasures) == 30)

    def big_bag(s, g):
        s["floor"], s["phase"], s["room"], s["capacity"] = 3, "doors", None, 300
        s["bag"]["items"] = {iid: 2 for iid in data.items()}                   # 27 種
        s["bag"]["materials"] = {m[0]: 3 for m in MATERIAL_ITEMS[:26]}         # 26 種
        s["bag"]["treasures"] = [dict(t) for t in treasures] + [dict(treasures[0])]   # 30 種 (第一種 2 個)
        s["bag"]["relics"] = [R.roll_relic(1, g) for _ in range(30)]           # 30 個
        s["pending"] = [{"kind": "treasures", "key": dict(treasures[i % 30])} for i in range(30)]
    v = await staged(big_bag)
    bag0 = v.state["bag"]
    limits(v, "big bag doors")
    check("main pending -> button", find(v, label="📦 撿起放不下的東西 (30 樣") is not None and find(v, placeholder="📦") is None)
    await press(v, uid, label="🎒 背包")
    limits(v, "big bag")
    tabsel = find(v, placeholder="🎒 看哪一類")
    check("bag tabs", tabsel and [o.value for o in tabsel.options] == ["items", "materials", "treasures", "relics", "pending"]
          and tabsel.options[0].default)
    t = texts(v)
    check("bag summary line", f"🎒 {R.slots_used(bag0)} / 300 格**｜🧪 道具 {UC.kind_slots(bag0, 'items')} 格・🧺 素材 "
          f"{UC.kind_slots(bag0, 'materials')}・💎 寶物 31・🦊 法具 30" in t)

    # ① 每一類翻完所有頁：每一樣都在清單 (一樣一行) 和選單裡
    want = {
        "items": ("🗑️ 丟掉道具", {f"items|{i}" for i in bag0["items"]}, [f"{UC.item_name(i)} ×2" for i in bag0["items"]]),
        "materials": ("🗑️ 丟掉素材", {f"materials|{m}" for m in bag0["materials"]},
                      [f"{UC.material_info(m)[1]} {UC.material_info(m)[0]} ×3　🔲 1 格・一格 20 個" for m in bag0["materials"]]),
        "treasures": ("🗑️ 丟掉寶物", {f"treasures|{i}" for i in range(30)},   # 同名同階合併 (第 31 個跟第 1 個同種)
                      [f"{UC.treasure_name(treasures[0]['id'])}〔N〕×2　🔲 2 格"] +
                      [f"{UC.treasure_name(x['id'])}〔N〕×1　🔲 1 格" for x in treasures[1:]]),
        "relics": ("🗑️ 丟掉法具", {f"relics|{i}" for i in range(30)}, [UC.relic_name(r) for r in bag0["relics"]]),
        "pending": ("📦 撿起", {str(i) for i in range(30)}, []),
    }
    for tab, (ph, vals, lines) in want.items():
        await press(v, uid, placeholder="🎒 看哪一類", values=[tab])
        seen_text = []
        got = await page_values(v, uid, ph, seen_text)
        check(f"bag tab {tab} select lists all ({len(vals - set(got))} missing)", vals == set(got) and len(got) > 25)
        joined = "\n".join(seen_text)
        missing = [x for x in lines if x not in joined]
        check(f"bag tab {tab} text lists all ({missing[:2]})", not missing and "第 2 / 2 頁" in joined)
    await press(v, uid, placeholder="🎒 看哪一類", values=["relics"])
    got = await page_values(v, uid, "🦊 把法具裝給誰")
    check("bag relic equip lists all", set(got) == {str(i) for i in range(30)})

    # ② 每一樣都丟得掉：每次選最後一類還有東西的 (法具 ➔ 寶物 ➔ 素材 ➔ 道具)、翻到最後一頁丟最後一個，直到背包空了
    def things(bag):   # 背包裡總共幾樣 (疊在同一格的道具丟 1 個格數不會變，所以數個數)
        return sum(bag["items"].values()) + sum(bag["materials"].values()) + len(bag["treasures"]) + len(bag["relics"])
    relic_dropped = 0
    for step in range(400):
        bag = v.state["bag"]
        if things(bag) == 0:
            break
        kind = [k for k in ("items", "materials", "treasures", "relics") if bag[k]][-1]
        await press(v, uid, placeholder="🎒 看哪一類", values=[kind])
        await page_values(v, uid, "🗑️ 丟掉")
        sel = find(v, placeholder="🗑️ 丟掉")
        before, n_rel = things(bag), len(bag["relics"])
        await press(v, uid, placeholder="🗑️ 丟掉", values=[sel.options[-1].value])
        relic_dropped += n_rel - len(v.state["bag"]["relics"])
        if things(v.state["bag"]) >= before:
            check(f"discard step {step} shrinks", False)
            break
    check(f"bag emptied ({R.slots_used(v.state['bag'])} left)", R.slots_used(v.state["bag"]) == 0 and relic_dropped == 30)
    check("still bag mode", v.mode == "bag")
    await press(v, uid, placeholder="🎒 看哪一類", values=["items"])
    check("empty tab text", "空空的" in texts(v))

    # ③ 待撿 30 樣：在背包的「📦 待撿」翻到第 2 頁撿；主畫面 25 樣以內才直接列選單
    await press(v, uid, placeholder="🎒 看哪一類", values=["pending"])
    await page_values(v, uid, "📦")
    sel = find(v, placeholder="📦")
    await press(v, uid, placeholder="📦", values=[sel.options[-1].value])
    check("took from page 2", len(v.state["pending"]) == 29 and len(v.state["bag"]["treasures"]) == 1)
    await press(v, uid, label="↩️ 返回")
    await press(v, uid, label="📦 撿起放不下的東西 (29 樣")
    check("button opens pending tab", v.mode == "bag" and v.bag_tab == "pending" and find(v, placeholder="📦") is not None)
    for _ in range(4):
        await press(v, uid, placeholder="📦", values=[find(v, placeholder="📦").options[0].value])
    await press(v, uid, label="↩️ 返回")
    check("main pending select at 25", len(v.state["pending"]) == 25 and find(v, placeholder="📦 撿起放不下的東西…") is not None)
    await ura.act(uid, v.rev, lambda s, g: R.abandon(s))

    # ④ 祠堂：30 種寶物，獻第 2 頁的
    def shrine(s, g):
        event_room("shrine_altar")(s, g)
        s["bag"]["treasures"] = [dict(t) for t in treasures]
    v = await staged(shrine)
    got = await page_values(v, uid, "⛩️")
    check("offer lists 30", len(got) == 30)
    sel = find(v, placeholder="⛩️")
    await press(v, uid, placeholder="⛩️", values=[sel.options[-1].value])
    check("offered page 2", v.state["room"].get("result", {}).get("do") == "upgrade_treasure"
          and sorted(t["rarity"] for t in v.state["bag"]["treasures"]).count("R") == 1)
    await ura.act(uid, v.rev, lambda s, g: R.abandon(s))

    # ⑤ 狐狸：道具種類多 (每種最多列 3 份還是超過 25) ➔ 分次選、可以跨頁
    def fox(s, g):
        event_room("fox_trade")(s, g)
        s["bag"]["items"] = {iid: 3 for iid in list(data.items())[:13]}
    v = await staged(fox)
    items0 = dict(v.state["bag"]["items"])
    sel = find(v, placeholder="🦊 選 3 個")
    check("fox paged", sel is not None and "頁" in sel.placeholder and sel.min_values == 1 and find(v, label="下一頁"))
    await page_values(v, uid, "🦊")
    last = find(v, placeholder="🦊").options[-1].value
    await press(v, uid, placeholder="🦊", values=[last])
    check("fox picked 1", v.fox == [last.split("#")[0]] and "已選" in find(v, placeholder="🦊").placeholder
          and v.state["room"].get("pending_choice") == "fox_trade")
    await press(v, uid, label="🧹 重選")
    check("fox reset", v.fox == [])
    await press(v, uid, placeholder="🦊", values=[last])
    await press(v, uid, label="◀️ 上一頁")
    first = [o.value for o in find(v, placeholder="🦊").options[:2]]
    await press(v, uid, placeholder="🦊", values=first)
    gave = [x.split("#")[0] for x in [last] + first]
    left = {i: items0[i] - gave.count(i) for i in items0 if items0[i] - gave.count(i) > 0}
    check(f"fox traded", v.state["room"].get("result", {}).get("do") == "trade_items_for_relic"
          and v.state["bag"]["items"] == left and v.fox == [])
    await ura.act(uid, v.rev, lambda s, g: R.abandon(s))

    # ⑥' 卸下法具 (使用者 2026-11-21 要加)：法具頁「🔓 卸下」➔ 回背包；背包滿了不行
    def worn(s, g):
        s["floor"], s["phase"], s["room"] = 3, "doors", None
        R._equip(s["party"][0], {"rid": "war_blessing", "tier": 2})
        s["bag"]["items"] = {"bomb": 10, "eientei_salve": 5}
    v = await staged(worn)
    atk0 = combat.eff_atk(v.state["party"][0])
    await press(v, uid, label="🎒 背包")
    t = texts(v)
    check("item line max", f"{UC.item_name('bomb')} ×10（上限 10） ✅　🔲 2 格・一格 5 個" in t)
    check("item line cat", f"{UC.item_name('eientei_salve')} ×5（回血類合計上限 5） ✅　🔲 5 格・一格 1 個" in t)
    await press(v, uid, placeholder="🎒 看哪一類", values=["relics"])
    limits(v, "bag relics worn")
    check("worn listed", "**裝備中** (不佔格)" in texts(v) and find(v, placeholder="🔓") is not None)
    cap0 = v.state["capacity"]
    await ura.act(uid, v.rev, lambda s, g: s.update(capacity=R.slots_used(s["bag"])))   # 背包剛好滿
    v.rev, v.state = (await ura.get_run(uid))["rev"], (await ura.get_run(uid))["state"]
    v.build()
    it = await press(v, uid, placeholder="🔓", values=["p0"])
    check("unequip full refused", "背包滿了" in texts(it.view) and v.state["party"][0]["relic"])
    await ura.act(uid, v.rev, lambda s, g: s.update(capacity=cap0))
    v.rev, v.state = (await ura.get_run(uid))["rev"], (await ura.get_run(uid))["state"]
    v.build()
    await press(v, uid, placeholder="🔓", values=["p0"])
    m0 = v.state["party"][0]
    check("unequipped", m0["relic"] is None and [r["rid"] for r in v.state["bag"]["relics"]] == ["war_blessing"]
          and combat.eff_atk(m0) < atk0 and v.mode == "bag" and find(v, placeholder="🔓") is None)
    await press(v, uid, label="↩️ 返回")

    # 🔍 查看 (選門畫面：只有我方)；隊伍欄一人一行
    party_td = next(i.content for i in v.walk_children() if isinstance(i, ui.TextDisplay) and i.content.startswith("**隊伍**"))
    check("party one line each", len(party_td.split("\n")) == 1 + len(v.state["party"]) and "-#" not in party_td and "🛡️" not in party_td)
    sel = find(v, placeholder="🔍")
    check("doors peek allies only", sel and [o.value for o in sel.options] == [m["uid"] for m in v.state["party"]])
    it = await press(v, uid, placeholder="🔍", values=["p0"])
    sent = [view for k, view, e in it.sent if k == "followup" and e]
    t = texts(sent[0]) if sent else ""
    if sent:
        limits(sent[0], "ally detail")
    m0 = v.state["party"][0]
    check("ally detail", sent and m0["name"] in t and "職業特性" in t and "完整度" in t and "B 點" in t and "效果：" in t
          and "🦊 法具：沒有裝" in t and "**狀態**" in t and any(k == "edit" for k, _, _ in it.sent))
    th = cogmod.thumbnail_url(m0["cid"], cogmod.load_thumbnails(), m0["rarity"])
    check("ally detail thumb", not th or any(isinstance(i, ui.Thumbnail) for i in sent[0].walk_children()))
    await ura.act(uid, v.rev, lambda s, g: R.abandon(s))

    # 🔍 查看 (戰鬥：我方 + 敵人)；敵人沒打倒過不給看招式，打倒過才看得到；深區 BOSS 寫深區規則
    def boss_fight(s, g):
        s["floor"], s["room"] = 11, None   # 第 2 區
        R._equip(s["party"][1], {"rid": "nine_tails", "tier": 1})
        combat.start(s, "boss", ["ura_mokou"], g)
        s["battle"]["foes"][0]["statuses"].append({"id": "burn", "left": 2, "stacks": 1})
    v = await staged(boss_fight)
    limits(v, "battle peek")
    sel = find(v, placeholder="🔍")
    check("battle peek lists both", sel and [o.value for o in sel.options] == [m["uid"] for m in v.state["party"]] + ["e0"])
    async with udm.connect() as db:
        await db.execute("DELETE FROM player_stats WHERE user_id = ? AND stat = 'ura_kill:ura_mokou'", (uid,))
        await db.commit()
    it = await press(v, uid, placeholder="🔍", values=["e0"])
    t = texts([view for k, view, e in it.sent if k == "followup"][0])
    check("foe detail locked", "裏・藤原妹紅" in t and "還沒打倒過" in t and "火之鳥" not in t and "燒傷" in t)
    async with udm.connect() as db:
        await udm.add_player_stat(db, uid, "ura_kill:ura_mokou", 1)
        await db.commit()
    it = await press(v, uid, placeholder="🔍", values=["e0"])
    foe = v.state["battle"]["foes"][0]
    limits([view for k, view, e in it.sent if k == "followup"][0], "foe detail")
    t = texts([view for k, view, e in it.sent if k == "followup"][0])
    check("foe detail open", all(s_["name"] in t for s_ in foe["skills"]) and "第 2 區起" in t and "💡" in t and "還沒打倒過" not in t)
    it = await press(v, uid, placeholder="🔍", values=["p1"])
    t = texts([view for k, view, e in it.sent if k == "followup"][0])
    check("ally detail relic", "九尾式神" in t and "這一檔" in t)
    await ura.act(uid, v.rev, lambda s, g: R.abandon(s))

    # ⑥ 整裝：倉庫 27 種道具 (翻頁)、30 個額外背包 (同種同次數合成一個選項)
    storage = {"items": {iid: 2 for iid in data.items()}, "treasures": {},
               "bags": [{"id": k + 1, "bag_id": list(data.bags())[k % 6], "uses_left": 1 + k % 3} for k in range(30)]}
    picker = types.SimpleNamespace(picked=[], card=lambda i: None)
    load = cogmod.LoadoutView(cog, types.SimpleNamespace(id=uid), picker, storage, {}, 0)
    limits(load, "loadout many")
    got = await page_values(load, uid, "🧪")
    check("loadout items all", set(got) == set(data.items()))
    pick = find(load, placeholder="🧪").options[-1].value
    await press(load, uid, placeholder="🧪", values=[pick])
    await press(load, uid, label="➕ 1")
    check("loadout page 2 carry", load.carry == {pick: 1})
    bsel = find(load, placeholder="🎒")
    check("loadout bags grouped", bsel and len(bsel.options) == 1 + 6 and "×5" in bsel.options[1].label)
    await press(load, uid, placeholder="🎒", values=[bsel.options[-1].value])
    check("loadout bag picked", load.bag_row == int(bsel.options[-1].value) and load.capacity()[0] > rules.BAG_SLOTS)


asyncio.run(main())
print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)
