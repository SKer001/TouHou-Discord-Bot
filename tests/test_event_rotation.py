"""🗓️ 活動每週輪換 (2026-12-10 使用者定案)：台灣時間週一 00:00 換、照代數輪、新活動下週一加入、每週新的一輪任務、
同一個活動不清道具、卡池跟著輪、手動 (/admin-event) 優先、跟舊版程式 (online) 共用資料不出事"""
import asyncio, copy, importlib, json, os, shutil, sqlite3, sys, tempfile, types
from datetime import datetime, timedelta, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 專案根目錄
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 測試預設看得到未公開卡池 (Utils/config.py)
os.environ["EVENT_ROTATION_START"] = "off"       # 一開始不輪換，下面再一段一段打開
import discord
from discord.ext import commands
from Database import User_DB_Manager as udm, Item_DB_Manager as idm

tmp = tempfile.mkdtemp()
shutil.copy(idm.DB_PATH, os.path.join(tmp, "Item.db")); idm.DB_PATH = os.path.join(tmp, "Item.db")
from Database import Economy_DB_Manager as econ, Quest_DB_Manager as qdm, Notify_DB_Manager as ndm, events
from Database import event_rotation as rot_mod
from Utils import config

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

TW = rot_mod.TW
W0 = datetime(2026, 12, 21, tzinfo=TW).astimezone(timezone.utc)   # 2026-12-21 是週一 ➔ 輪換第一週
WEEK, DAY, H, S = timedelta(days=7), timedelta(days=1), timedelta(hours=1), timedelta(seconds=1)
U = 4242

# 假活動：a = 紅霧異變 (auto_start、th06)、b = 春雪異變 (th07)、c = 不排進輪換的測試活動、d / e = 之後才公開的活動 (th08 / th09)
REAL = events.load_events()
# 真的活動檔：輪換順序照代數 紅霧 ➔ 春雪 ➔ 永夜 ➔ 花映 ➔ … ➔ 獸王 ➔ 紅霧 (2026-12-22 起 TH06～TH19 共 14 個)
ORDER = rot_mod.rotation_order(REAL)
check(f"real rotation order {ORDER}", ORDER == sorted(REAL) and ORDER[:3] == ["th06_scarlet_mist", "th07_spring_snow", "th08_endless_night"]
      and [e[:4] for e in ORDER] == [f"th{n:02d}" for n in range(6, 6 + len(ORDER))])
check("real rotation wraps", all(rot_mod.next_after(ORDER, a, list(REAL)) == b for a, b in zip(ORDER, ORDER[1:] + ORDER[:1])))
A_EV = dict(copy.deepcopy(REAL["th06_scarlet_mist"]), id="a")
B_EV = dict(copy.deepcopy(REAL["th07_spring_snow"]), id="b")
C_EV = {"id": "c", "name": "測試祭", "emoji": "🎉", "description": "", "items": [], "rotation": False}
D_EV = {"id": "d", "name": "測試永夜", "emoji": "🌕", "description": "", "items": [], "gacha": {"pool": {"from": "th08"}}}
E_EV = {"id": "e", "name": "測試花映", "emoji": "🌻", "description": "", "items": [], "gacha": {"pool": {"from": "th09"}}}
FAKE = {}
fake_load = lambda: copy.deepcopy(FAKE)
events.load_events = fake_load   # udm._event_runs 執行時才 import
econ.load_events = fake_load
A_ITEM = sorted(events.event_item_ids(A_EV))[0]
B_ITEM = sorted(events.event_item_ids(B_EV))[0]
QUEST = "kitchen_explore"   # 紅霧異變：紅魔館的廚房採集 10 次
QSTAT = {"explore:scarlet_kitchen": 10}


def set_events(*evs):
    FAKE.clear()
    FAKE.update({e["id"]: e for e in evs})


def set_start(day: str | None):
    config.EVENT_ROTATION_START = day


async def fresh_db():
    path = tempfile.mkdtemp()
    udm.DB_PATH = os.path.join(path, "Users.db")
    await udm.init_db()
    await udm.get_or_create_user(U)


def rows(q, args=()):
    con = sqlite3.connect(udm.DB_PATH); r = con.execute(q, args).fetchall(); con.close(); return r

def sql(q, args=()):
    con = sqlite3.connect(udm.DB_PATH); con.execute(q, args); con.commit(); con.close()

def meta(key):
    r = rows("SELECT value FROM economy_meta WHERE key = ?", (key,))
    return json.loads(r[0][0]) if r and r[0][0] else None

def inv():
    return json.loads(rows("SELECT inventory FROM users WHERE user_id = ?", (U,))[0][0] or "{}")

def give(items):
    sql("UPDATE users SET inventory = ? WHERE user_id = ?", (json.dumps({**inv(), **items}), U))

def money():
    return rows("SELECT money FROM users WHERE user_id = ?", (U,))[0][0]


async def active(now):
    async with udm.connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        out = await econ._active_events(db, now)
        await db.commit()
    return sorted(e["id"] for e in out)


async def runs(now):
    async with udm.connect() as db:
        return await udm._event_runs(db, now)


async def stat(now, stats):
    async with udm.connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        await udm.add_quest_stats(db, U, now, stats)
        await db.commit()


async def agree(name, now):
    """寫的 (_active_events) 跟讀的 (_event_runs) 一定要一樣"""
    r = await runs(now)
    a = await active(now)
    check(f"{name}: active == runs {a} {sorted(r)}", [e for e in a if FAKE[e].get("quests")] == sorted(r))
    return a, r


def old_code_phase(eid, now):
    """舊版程式 (online) 讀同一份資料會怎麼看 (沒有 event_rotation 的概念)"""
    return rot_mod.event_phase(FAKE[eid], meta(f"event:{eid}"), now)


def iso(t):
    return t.isoformat()


async def main():
    # ================= 純計算 =================
    check("week start monday 00:00 TW", rot_mod.week_start(W0) == W0 and W0.astimezone(TW).weekday() == 0)
    check("sunday 23:59:59 TW = last week", rot_mod.week_start(W0 - S) == W0 - WEEK)
    check("monday 00:00 TW = sunday 16:00 UTC", W0.hour == 16 and W0.astimezone(TW).hour == 0)
    check("midweek", rot_mod.week_start(W0 + 3 * DAY + 5 * H) == W0)
    set_events(A_EV, B_EV, C_EV)
    check("order by generation, rotation false skipped", rot_mod.rotation_order(FAKE) == ["a", "b"])
    set_start("2026-12-21")
    check("start = monday 00:00 TW", rot_mod.rotation_start() == W0)
    set_start("2026-12-23")   # 週三 ➔ 當作沒填 (2026-12-10 定案)
    check("non-monday start = off", rot_mod.rotation_start() is None and not rot_mod.rotation_on(W0 + 9 * WEEK))
    set_start(None)
    check("no start", rot_mod.rotation_start() is None and not rot_mod.rotation_on(W0 + 9 * WEEK))
    check("config parse", config._parse_rotation_start("off", "2026-12-21") is None
          and config._parse_rotation_start(None, "2026-12-21") == "2026-12-21"
          and config._parse_rotation_start("2027-1-5x", None) is None
          and config._parse_rotation_start("2026-12-23", None) is None
          and config._parse_rotation_start(" 2026-12-28 ", None) == "2026-12-28")

    # ================= 1. 現在的 main / online：只有紅霧 (th07 還沒公開) =================
    await fresh_db()
    set_events(A_EV)
    set_start(None)
    T = W0 - 3 * DAY
    a, r = await agree("off: a auto", T)
    check("off: a running auto run, no end", a == ["a"] and r["a"]["run"] == "a:auto" and r["a"]["ends_at"] is None)
    check("off: nothing written", meta("event_rotation") is None and meta("event:a") is None)
    await stat(T, QSTAT)
    c = await qdm.claim_quest(U, "a", QUEST, now=T)
    check("off: claim in auto run", c["ok"])
    give({A_ITEM: 5})

    # 上線那次 commit 填了開始的週一 ➔ 那之前照舊，只是顯示到那個週一結束 (快結束提醒照這個發)
    set_start("2026-12-21")
    a, r = await agree("before start", W0 - H)
    check("before start: still auto run, ends at start", a == ["a"] and r["a"]["run"] == "a:auto" and r["a"]["ends_at"] == iso(W0))
    check("before start: nothing written", meta("event_rotation") is None and meta("event:a") is None)
    check("before start: claimed stays", (await qdm.claim_quest(U, "a", QUEST, now=W0 - H))["reason"] == "claimed")
    await stat(W0 - 2 * H, {"explore:scarlet_kitchen": 3})
    sql("INSERT INTO event_quest_stats (user_id, run, stat, value) VALUES (?, 'a:auto', 'serve_favorite', 99)", (U,))
    rem = await qdm.pending_reminders(W0 - 2 * H)
    check(f"before start: reminder 24h before {rem}", [x["run"] for x in rem] == ["a:auto"])

    # 第一個週一：只有紅霧 ➔ 紅霧繼續 (新的一輪)，道具不清
    a, r = await agree("W0 only a", W0)
    rot = meta("event_rotation")
    check(f"W0: a new run {sorted(r)}", a == ["a"] and r["a"]["run"] == f"a:{iso(W0)}" and r["a"]["ends_at"] == iso(W0 + WEEK))
    check(f"W0: rotation written {rot}", rot["week"] == iso(W0) and rot["event"] == "a" and rot["holding"] == ["a"])
    check("W0: items kept (same event)", inv().get(A_ITEM) == 5)
    check("W0: old code still sees a running, no record", meta("event:a") is None and old_code_phase("a", W0 + 3 * DAY) == "running")
    board = await qdm.get_quest_board(U, now=W0 + H)
    check("W0: board fresh round", board[0]["run"] == f"a:{iso(W0)}" and board[0]["claimed"] == 0 and board[0]["rotation"])
    await stat(W0 + H, QSTAT)
    m = money()
    c = await qdm.claim_quest(U, "a", QUEST, now=W0 + H)
    check("W0: claim again (new week)", c["ok"] and money() > m and c["claimed_all_runs"] == 1)   # 稱號：同一個任務兩週只算一種
    check("W0: claim twice no", (await qdm.claim_quest(U, "a", QUEST, now=W0 + 2 * H))["reason"] == "claimed")
    # 週日 23:59:59 還是這一輪；週一 00:00 換下一輪
    r = await runs(W0 + WEEK - S)
    check("W0 last second", r["a"]["run"] == f"a:{iso(W0)}")
    a, r = await agree("W1", W0 + WEEK)
    check("W1: a again, new run, items kept", r["a"]["run"] == f"a:{iso(W0 + WEEK)}" and inv().get(A_ITEM) == 5)
    check("W1: claim again", (await stat(W0 + WEEK + H, QSTAT)) is None
          and (await qdm.claim_quest(U, "a", QUEST, now=W0 + WEEK + H))["ok"])
    # 通知：同一個活動接著下一週 ➔ 不發活動開始 / 結束
    ov = await econ.get_events_overview(W0 + WEEK + H)
    ch, _ = ndm.check_events({"a": "active|auto"}, ov)
    check(f"same event next week no notice {ch}", ch == [])
    # 快結束提醒：每週一次 (key = 那一輪)
    await stat(W0 + WEEK + 2 * H, {"serve_favorite": 99})   # 完成、沒領
    rem = await qdm.pending_reminders(W0 + 2 * WEEK - 2 * H)
    check(f"weekly reminder {rem}", [x["run"] for x in rem] == [f"a:{iso(W0 + WEEK)}"])

    # ================= 2. 妖妖夢 + 春雪一起上線：a ➔ b ➔ a …，c 不排 =================
    await fresh_db()
    set_events(A_EV, B_EV, C_EV)
    set_start("2026-12-21")
    give({A_ITEM: 4, B_ITEM: 2})
    check("launch week: a auto", (await agree("launch week", W0 - 2 * DAY))[0] == ["a"])
    pools = (await econ.get_rules(W0 - 2 * DAY))["gacha_event_pools"]
    check(f"launch week: th06 pool only {list(pools)}", list(pools) == ["th06"])
    ndm_state = ndm.check_events({}, await econ.get_events_overview(W0 - DAY))[1]
    a, r = await agree("W0 a+b", W0 + 5 * 60 * S)
    check(f"W0: b (next after a) {sorted(r)}", a == ["b"] and r["b"]["run"] == f"b:{iso(W0)}")
    check("W0: a items cleared, b items kept", A_ITEM not in inv() and inv().get(B_ITEM) == 2)
    pools = (await econ.get_rules(W0 + H))["gacha_event_pools"]
    check(f"W0: th07 pool only {list(pools)}", list(pools) == ["th07"])
    ov = await econ.get_events_overview(W0 + H)
    ch, ndm_state = ndm.check_events(ndm_state, ov)
    check(f"W0: notices {ch}", sorted((k, key) for k, _, key in ch) == [("event_end", "a:auto"), ("event_start", f"b:{iso(W0)}")])
    # 每週一換活動：上週的結束 + 這週的開始併成一則「本週活動」(2026-12-10 定案)
    merged = ndm.merge_week_notices(ch, ov)
    check(f"W0: merged into one {[(k, key) for k, _, key, _ in merged]}",
          [(k, key) for k, _, key, _ in merged] == [("event_start", f"b:{iso(W0)}")]
          and merged[0][3]["week"] and merged[0][3]["ends_at"] == iso(W0 + WEEK)
          and [e["name"] for e in merged[0][3]["ended"]] == [A_EV["name"]])
    nc = importlib.import_module("Cogs.load-general.Components.notify_components")
    txt = nc.notice_text({"kind": "event_start", "data": {"name": B_EV["name"], "emoji": "❄️", "event_id": "b", **merged[0][3]}})
    check(f"W0: week text {txt!r}", "本週活動" in txt and B_EV["name"] in txt and A_EV["name"] in txt
          and "結束了，活動道具已經清除" in txt and f"<t:{int((W0 + WEEK).timestamp())}:f>" in txt)
    plain = nc.notice_text({"kind": "event_start", "data": {"name": "X", "emoji": "🎪", "event_id": "x"}})
    check("manual start text unchanged", "本週活動" not in plain and "開始了！" in plain)
    check("end alone not merged", ndm.merge_week_notices([("event_end", A_EV, "a:auto")], ov)
          == [("event_end", A_EV, "a:auto", {})])
    rtxt = nc.notice_text({"kind": "event_quest_reminder", "data": {"name": "X", "emoji": "🎪", "event_id": "x", "count": 2,
                                                                    "ends_at": W0}})
    from Database import notify_data
    check(f"reminder text per round {rtxt!r}", "這一輪任務" in rtxt and "這一輪結束後沒領的就沒了" in rtxt
          and "每一輪提醒一次" in notify_data.NOTIFY_TYPES["event_quest_reminder"]["desc"])
    ovd = {o["event"]["id"]: o for o in ov}
    check(f"W0: overview {ovd['a']['status']} {ovd['a']['next_at']}", ovd["a"]["status"] == "upcoming" and ovd["a"]["next_at"] == iso(W0 + WEEK)
          and ovd["b"]["status"] == "active" and ovd["b"]["rotation"] and ovd["c"]["status"] == "upcoming" and not ovd["c"]["next_at"])
    check("W0: still no event records", all(meta(f"event:{e}") is None for e in "abc"))
    # 裏世界活動關卡跟著輪
    from Database import Ura_DB_Manager as uradm
    async with udm.connect() as db:
        fests = await uradm._live_fests(db, W0 + H)
    check(f"W0: ura fest b {fests}", fests == ["b"])
    # 週中公開新活動 d (th08) ➔ 這週不變，下週一才排得到 (照代數排在 b 後面)
    set_events(A_EV, B_EV, C_EV, D_EV)
    a, _ = await agree("W0 d released", W0 + 2 * DAY)
    check("W0: d seen, week unchanged", a == ["b"] and meta("event_rotation")["seen"]["d"] == iso(W0 + 2 * DAY))
    give({B_ITEM: 3})
    a, r = await agree("W1", W0 + WEEK)
    check(f"W1: d (after b) {a}", a == ["d"] and r == {} and B_ITEM not in inv())
    a, r = await agree("W2", W0 + 2 * WEEK)
    check("W2: wrap to a", a == ["a"] and r["a"]["run"] == f"a:{iso(W0 + 2 * WEEK)}")
    # 還沒確定這週之前就公開的 e (th09)：這週排不到，下週才排
    set_events(A_EV, B_EV, C_EV, D_EV, E_EV)
    a, _ = await agree("W3 e released at monday", W0 + 3 * WEEK)
    check(f"W3: e not yet {a}", a == ["b"])
    # 停機好幾個週一：只往下走一個
    a, _ = await agree("W7 after downtime", W0 + 7 * WEEK + 3 * H)
    check(f"downtime: next one only {a}", a == ["d"])
    a, _ = await agree("W8", W0 + 8 * WEEK)
    check(f"W8: e joins {a}", a == ["e"])

    # 2b. 上線前紅霧被 /admin-event 改過 (有手動紀錄，延長到週三) ➔ 第一週還是輪到春雪，但等紅霧的手動紀錄結束才開
    await fresh_db()
    set_events(A_EV, B_EV)
    set_start("2026-12-21")
    await econ.admin_schedule_events(["a"], None, 9, W0 - 6 * DAY)   # 紅霧延長到 W0 + 3 天
    check("2b: a manual record", meta("event:a")["started_at"] is None and meta("event:a")["ends_at"] == iso(W0 + 3 * DAY))
    a, r = await agree("2b W0", W0 + H)
    check(f"2b: a manual keeps running, b waits {a}", a == ["a"] and r["a"]["run"] == "a:auto"
          and meta("event_rotation")["event"] == "b" and await econ.get_event_phase("b", W0 + H) == "paused")
    a, r = await agree("2b after a", W0 + 3 * DAY + H)
    check(f"2b: then b same week {sorted(r)}", a == ["b"] and r["b"]["run"] == f"b:{iso(W0)}")

    # ================= 3. 手動 (/admin-event) 跟輪換一起用 =================
    await fresh_db()
    set_events(A_EV, B_EV, C_EV)
    set_start("2026-12-21")
    WX = W0 + WEEK   # 輪到 a 的那週 (W0 = b)
    await agree("W0", W0)
    await agree("WX", WX)
    give({A_ITEM: 6})
    await stat(WX + H, {"explore:scarlet_kitchen": 4})
    # 臨時開測試活動 c 一天 ➔ a 暫停 (不清道具、不計數)，c 結束後接回同一輪
    plan = await econ.admin_schedule_events(["c"], None, 1, WX + 2 * H)
    acts = {p["event"]["id"]: p["action"] for p in plan}
    check(f"manual c: plan {acts}", acts == {"c": "start", "a": "pause"} and meta("event:a") is None)
    a, r = await agree("c running", WX + 3 * H)
    check(f"c running, a paused {a}", a == ["c"] and "a" not in r and await econ.get_event_phase("a", WX + 3 * H) == "paused")
    check("paused keeps items", inv().get(A_ITEM) == 6)
    pools = (await econ.get_rules(WX + 3 * H))["gacha_event_pools"]
    check("paused: th06 pool closed", "th06" not in pools)
    a, r = await agree("c ended", WX + DAY + 3 * H)
    check(f"after c: a back same run {sorted(r)}", a == ["a"] and r["a"]["run"] == f"a:{iso(WX)}" and meta("event:c")["status"] == "ended")
    board = await qdm.get_quest_board(U, now=WX + DAY + 4 * H)
    check("after c: progress kept", {q["id"]: q["cur"] for q in board[0]["quests"]}[QUEST] == 4 and inv().get(A_ITEM) == 6)
    # 臨時延長 a 到下週三 ➔ 手動紀錄沿用這週那一輪；下週輪到的 b 等 a 結束才開
    plan = await econ.admin_schedule_events(["a"], None, 7, WX + 2 * DAY)
    p = plan[0]
    check(f"extend a: {p['action']}", p["action"] == "extend" and p["rotation"] and meta("event:a")["run"] == f"a:{iso(WX)}")
    a, r = await agree("next monday, a extended", WX + WEEK + H)
    check(f"extended a still running same run {sorted(r)}", a == ["a"] and r["a"]["run"] == f"a:{iso(WX)}"
          and await econ.get_event_phase("b", WX + WEEK + H) == "paused")
    give({B_ITEM: 1})
    a, r = await agree("a extension over", WX + 9 * DAY + H)
    check(f"then b (rest of the week) {sorted(r)}", a == ["b"] and r["b"]["run"] == f"b:{iso(WX + WEEK)}" and r["b"]["ends_at"] == iso(WX + 2 * WEEK))
    check("a items cleared after extension", A_ITEM not in inv() and inv().get(B_ITEM) == 1)
    # /admin-event end 這週輪到的 b ➔ 這週不再開，下週一照輪換 (a)
    n = await econ.admin_end_event("b", WX + 10 * DAY)
    rot = meta("event_rotation")
    check(f"end rotation event {n} {rot}", n == 1 and rot["stopped"] and B_ITEM not in inv() and meta("event:b") is None)
    a, _ = await agree("stopped rest of week", WX + 12 * DAY)
    check("stopped: nothing this week", a == [] and await econ.get_event_phase("b", WX + 12 * DAY) == "off")
    a, r = await agree("next week after stop", WX + 2 * WEEK)
    check(f"next monday back to rotation {a}", a == ["a"] and not meta("event_rotation")["stopped"])
    # 手動 (end_now) 結束輪換中的活動 ≠ 暫停：手動開 c、a 沒勾 ➔ 暫停；c 是一直持續 ➔ a 這週都不回來，下週 b 也等
    await econ.admin_schedule_events(["c"], None, None, WX + 2 * WEEK + H)
    a, _ = await agree("c forever", WX + 3 * WEEK + H)
    check(f"c forever blocks rotation {a}", a == ["c"] and await econ.get_event_phase("b", WX + 3 * WEEK + H) == "paused")
    n = await econ.admin_end_event("c", WX + 3 * WEEK + 2 * H)
    a, _ = await agree("c ended manually", WX + 3 * WEEK + 3 * H)
    check(f"rotation resumes after manual end {a}", a == ["b"])

    # ================= 4. 畫面 (用現在的時間：輪換從兩週前開始) =================
    set_start(rot_mod.week_start(datetime.now(timezone.utc) - 2 * WEEK).astimezone(TW).strftime("%Y-%m-%d"))   # 兩週前的週一
    await fresh_db()
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    await bot.load_extension("Cogs.load-general.Admin-event")
    amod = sys.modules["Cogs.load-general.Admin-event"]
    amod.load_events = fake_load
    cog = bot.get_cog("EventAdmin")
    cmds = {c.name: c for c in cog.walk_app_commands()}
    status = await econ.get_rotation_status()
    cur = status["event"]
    check(f"rotation status {status['event']} {status['next']}", status["on"] and cur in ("a", "b") and status["order"] == ["a", "b"]
          and status["next"] and status["next"][0][1] != cur)
    it = Interaction(); await cmds["start"].callback(cog, it, None, 1)
    view = it.view
    opts = {o.value: o for o in view.select.options}
    check("start screen rotation header", "平常每週一自動輪換" in texts(view) and opts[cur].description == "🟢 進行中")
    view.select._values = ["c"]
    await view.on_select(Interaction())
    t = texts(view)
    check(f"start screen pause line {t}", "⏸️ 暫停" in t and "手動開的活動結束後接回" in t and "馬上結束" not in t)
    it = Interaction(); await cmds["end"].callback(cog, it, cur)
    check("end confirm rotation text", "這週剩下的時間不會再開活動" in texts(it.view))
    # /event info
    sc = importlib.import_module("Cogs.load-general.Components.shrine_components")
    ov = await econ.get_events_overview()
    box = sc.build_event_container(ov, {}, {}, status)
    t = "\n".join(i.content for i in box.walk_children() if isinstance(i, discord.ui.TextDisplay))
    check(f"event info rotation {t[:300]}", "每週一 00:00 (台灣時間) 換一個" in t and "輪到" in t and "🟢 進行中" in t)
    # 教學書
    gc = importlib.import_module("Cogs.load-general.Components.guide_components")
    ctx = await gc.current_context()
    body = "\n".join(gc.body_text(ch, ctx) for ch in gc.load_book("event")["chapters"])
    check("guide rotation", "🗓️ 每週輪換" in body and "台灣時間每週一 00:00 開始" in body and "每週一是新的一輪" in body)
    set_start(None)
    ctx = await gc.current_context()
    body = "\n".join(gc.body_text(ch, ctx) for ch in gc.load_book("event")["chapters"])
    check("guide no rotation", "每週輪換" not in body and "同一個活動之後再開一次時" in body)
    # 任務畫面：輪換中的一輪
    qc = importlib.import_module("Cogs.load-general.Components.quest_components")
    board = {"event": A_EV, "ends_at": iso(W0 + WEEK), "rotation": True, "done": 0, "claimed": 0, "total": 0,
             "titles": [], "claimed_all_runs": 0}
    t = "\n".join(i.content for i in qc.build_quest_container(board, [], {}, {}).walk_children() if isinstance(i, discord.ui.TextDisplay))
    check("quest board rotation text", "這一輪任務" in t and "每週一換新的一輪" in t)
    board["rotation"] = False
    t = "\n".join(i.content for i in qc.build_quest_container(board, [], {}, {}).walk_children() if isinstance(i, discord.ui.TextDisplay))
    check("quest board manual text", "⏳ 活動" in t and "這一輪任務" not in t)


class Resp:
    def __init__(s, it): s.it = it; s.done = False
    def is_done(s): return s.done
    async def defer(s, **kw): s.done = True
    async def send_message(s, content=None, **kw): assert content is None; s.done = True; s.it.view = kw.get("view"); s.it.kw = kw
    async def edit_message(s, content=None, **kw): assert content is None; s.done = True; s.it.view = kw.get("view")
class Followup:
    def __init__(s, it): s.it = it
    async def send(s, content=None, **kw): assert content is None; s.it.view = kw.get("view")
class Interaction:
    def __init__(s, uid=403895664666214400):
        s.user = types.SimpleNamespace(id=uid, display_name="admin"); s.response = Resp(s); s.followup = Followup(s)
        s.view = None; s.kw = {}; s.data = {}; s.type = discord.InteractionType.application_command
def texts(v): return "\n".join(i.content for i in v.walk_children() if isinstance(i, discord.ui.TextDisplay))


asyncio.run(main())
print(f"passed {ok}, failed {fail}")
