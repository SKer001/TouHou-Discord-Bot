"""
🎪 活動狀態 (進行中 / 排程 / 結束) 與當下規則 get_rules；經濟系統每個部分都會用到

從 Database/Economy_DB_Manager.py 拆出來的；外面一律照舊從 Database.Economy_DB_Manager 匯入 (入口)，不要直接匯入這裡。
"""
import json
from datetime import datetime, timedelta, timezone

from Database.User_DB_Manager import connect, _load_inventory
from Database.events import load_events, game_rules, event_item_ids
from Database.economy.common import _dt, _get_meta, _set_meta
from Database import event_rotation as _rot   # 用模組屬性呼叫：熱重載 (Utils/reloader.py) 不管順序都拿到新的

# =========================================================
# 🎪 活動狀態 (economy_meta 的 event:<id> = {"status", "started_at", "ends_at"} (+ 選填 "run")，/admin-event 寫的「手動紀錄」)
#   🗓️ 這一刻誰在進行一律問 Database/event_rotation.resolve (讀的 users/core._event_runs 也是)：
#   - 每週輪換開始前 (Utils/config.EVENT_ROTATION_START)：沒有紀錄 + auto_start ➔ 進行中；過了 ends_at ➔ 自動結束並清空活動道具
#   - 輪換開始後：每週一換一個活動 (狀態存在 economy_meta 的 event_rotation，不寫 event:<id>)；手動紀錄優先，
#     道具在活動不再「拿著道具」(holding) 時才清 (下週同一個活動、被手動活動暫停的都不清)
#   status: active (started_at 是之後的時間 = ⏳ 排好還沒開始) / ended / cancelled (排程被取消)；/admin-event start 見 plan_event_schedule
# =========================================================
def event_phase(event: dict, state: dict | None, now: datetime) -> str:
    """(輪換之前的規則 / 手動紀錄) 活動現在的階段；見 Database/event_rotation.event_phase"""
    return _rot.event_phase(event, state, now)


async def _event_state(db, event_id: str):
    raw = await _get_meta(db, f"event:{event_id}")
    return json.loads(raw) if raw else None


async def _event_states(db, events: dict) -> dict:
    return {eid: await _event_state(db, eid) for eid in events}


async def _rotation_state(db) -> dict | None:
    raw = await _get_meta(db, _rot.META_KEY)
    return json.loads(raw) if raw else None


async def _clear_event_items(db, item_ids: set[str]) -> int:
    """從所有玩家的神社倉庫移除活動道具，回傳受影響的玩家數"""
    changed = 0
    async with db.execute("SELECT user_id, inventory FROM users") as cursor:
        rows = await cursor.fetchall()
    for row in rows:
        inv = _load_inventory(row["inventory"])
        if any(i in inv for i in item_ids):
            for i in item_ids:
                inv.pop(i, None)
            await db.execute("UPDATE users SET inventory = ? WHERE user_id = ?", (json.dumps(inv, ensure_ascii=False), row["user_id"]))
            changed += 1
    return changed


async def _end_event(db, event: dict, now: datetime) -> int:
    changed = await _clear_event_items(db, event_item_ids(event))
    st = await _event_state(db, event["id"]) or {}
    await _set_meta(db, f"event:{event['id']}", json.dumps({**st, "status": "ended", "ended_at": now.isoformat()}))
    return changed


async def _settle(db, now: datetime) -> dict:
    """
    (要在交易裡呼叫) 把活動推到 now：resolve 的結果 + 寫回
    - 輪換開始前：過了結束時間的手動紀錄 ➔ 結束並清空道具 (跟以前一樣)
    - 輪換開始後：過了結束時間的手動紀錄標成 ended；不再拿著道具的活動清道具；event_rotation 有變才寫
    """
    events = load_events()
    states = await _event_states(db, events)
    expired = [eid for eid, st in states.items()
               if st is not None and st.get("status") == "active" and st.get("ends_at") and now >= _dt(st["ends_at"])]
    if not _rot.rotation_on(now):
        for eid in expired:
            await _end_event(db, events[eid], now)
            states[eid] = await _event_state(db, eid)
        return _rot.resolve(events, states, None, now)
    rot = await _rotation_state(db)
    res = _rot.resolve(events, states, rot, now)
    for eid in expired:
        await _set_meta(db, f"event:{eid}", json.dumps({**states[eid], "status": "ended", "ended_at": now.isoformat()}))
    new_rot = dict(res["rot"])
    for eid in sorted(set(new_rot.get("holding") or []) - set(res["holding"])):
        if eid in events:
            await _clear_event_items(db, event_item_ids(events[eid]))
    new_rot["holding"] = res["holding"]
    if new_rot != rot:
        await _set_meta(db, _rot.META_KEY, json.dumps(new_rot, ensure_ascii=False))
    res["rot"] = new_rot
    return res


async def _active_events(db, now: datetime) -> list[dict]:
    """進行中的活動 (要在交易裡呼叫：過期的活動會在這裡結束並清空道具、每週輪換會在這裡換；排好還沒到開始時間的不算)"""
    events = load_events()
    res = await _settle(db, now)
    return [events[eid] for eid, info in res["events"].items() if info["phase"] == "running"]


async def _resolve_readonly(now: datetime) -> tuple[dict, dict, dict | None, dict]:
    """(唯讀) load_events、手動紀錄、event_rotation、resolve 的結果"""
    events = load_events()
    async with connect() as db:
        states = await _event_states(db, events)
        rot = await _rotation_state(db)
    return events, states, rot, _rot.resolve(events, states, rot, now)


async def get_events_overview(now: datetime | None = None) -> list[dict]:
    """
    /event info、通知用：每個活動 + 狀態
    [{"event", "status" (active / paused / ended / upcoming), "started_at", "ends_at", "scheduled", "next_at", "rotation"}]
    - upcoming = 沒開過、排好了還沒開始 (scheduled)、排程被取消、或輪換還沒輪到 (next_at = 猜的下次開始)
    - paused = 這週輪到、但手動開的活動正在進行 (結束後接回)
    - 輪換開始後，排進輪換的活動不會是 ended (會再輪到)；"rotation": True = 這週輪到的
    """
    now = now or datetime.now(timezone.utc)
    async with connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        try:
            res = await _settle(db, now)
            states = await _event_states(db, load_events())
            await db.commit()
        except BaseException:
            await db.rollback()
            raise
    out = []
    for eid, ev in load_events().items():
        info = res["events"].get(eid)
        if info is None:
            continue
        st = states.get(eid) or {}
        phase = info["phase"]
        if phase == "running":
            status = "active"
        elif phase == "paused":
            status = "paused"
        elif res["on"] and info["next_at"]:
            status = "upcoming"
        else:
            status = "ended" if st.get("status") == "ended" else "upcoming"
        live = phase in ("running", "paused", "scheduled")
        out.append({"event": ev, "status": status,
                    "started_at": info["started_at"] if live else st.get("started_at"),
                    "ends_at": info["ends_at"] if live else st.get("ends_at"),
                    "scheduled": phase == "scheduled", "next_at": info["next_at"] if not live else None,
                    "rotation": info["source"] == "rotation"})
    return out


def plan_event_schedule(events: dict, states: dict, selected: list[str], start: datetime, days: int | None,
                        now: datetime, rot: dict | None = None) -> list[dict]:
    """
    /admin-event start 會做的事 (2026-11-22 使用者定案；2026-12-10 加每週輪換)，只算不寫：
    - 勾到的活動：沒在進行 / 排好還沒開始 / 暫停中 ➔ "start" (start 開始、days 天後結束，days 0 / None = 一直持續；
      開的是這週輪到的活動、而且在這週內開始 ➔ "run" 沿用這週那一輪，任務不會重算)
      本來就在進行中 ➔ "extend" (不重開，只把結束時間改成 start + days；任務進度、活動道具都保留；
      輪換中的活動 ➔ 改成手動紀錄、沿用這週那一輪 ("rotation": True))
    - 沒勾到、這週輪到的活動 (輪換中，或延長成手動的) ➔ "pause"：手動的活動進行時暫停，結束後接回 (道具、任務照舊；不寫輪換狀態)
    - 沒勾到、手動開的、進行中 ➔ 在 start 結束："end_now" (start 是現在，馬上結束並清活動道具) / "end_at" (到 start 那一刻才結束；
      本來就更早結束的照舊)
    - 沒勾到、排好還沒開始 ➔ "cancel" (取消排程)
    回傳 [{"event", "action", "started_at", "ends_at", ...}] (時間是 datetime 或 None)
    """
    ends = start + timedelta(days=days) if days else None
    res = _rot.resolve(events, states, rot, now)
    week = res["week"]
    plan = []
    for eid, ev in events.items():
        info = res["events"][eid]
        phase = info["phase"]
        current_start = _dt(info["started_at"]) if info["started_at"] else None
        current_end = _dt(info["ends_at"]) if info["ends_at"] else None
        this_week = _rot.is_rotation_event(res, eid)
        if eid in selected:
            if phase == "running":
                plan.append({"event": ev, "action": "extend", "started_at": current_start, "ends_at": ends,
                             "rotation": info["source"] == "rotation", "run": info["run"]})
            else:
                run = _rot.event_run_id(eid, week.isoformat()) if this_week and start < week + _rot.WEEK else None
                plan.append({"event": ev, "action": "start", "started_at": start, "ends_at": ends, "run": run})
        elif phase == "running" and this_week:
            plan.append({"event": ev, "action": "pause", "started_at": current_start, "ends_at": current_end,
                         "pause_at": max(start, now), "manual": info["source"] == "manual"})
        elif phase == "running":
            if start <= now:
                plan.append({"event": ev, "action": "end_now", "started_at": current_start, "ends_at": now})
            else:
                end_at = min(current_end, start) if current_end else start
                plan.append({"event": ev, "action": "end_at", "started_at": current_start, "ends_at": end_at})
        elif phase == "scheduled":
            plan.append({"event": ev, "action": "cancel", "started_at": current_start, "ends_at": None})
    return plan


async def preview_event_schedule(event_ids: list[str], start: datetime | None = None, days: int | None = None,
                                 now: datetime | None = None) -> list[dict]:
    """確認畫面用：plan_event_schedule 的結果 (唯讀)"""
    now = now or datetime.now(timezone.utc)
    events, states, rot, _ = await _resolve_readonly(now)
    return plan_event_schedule(events, states, event_ids, start or now, days, now, rot)


async def admin_schedule_events(event_ids: list[str], start: datetime | None = None, days: int | None = None,
                                now: datetime | None = None) -> list[dict] | None:
    """
    【管理員】/admin-event start：照 plan_event_schedule 開始 / 延長 / 暫停 / 結束 / 取消，同一個交易
    回傳實際的計畫 (end_now 多一個 "cleared" = 清了幾位玩家的活動道具)；有找不到的活動 ➔ None (什麼都不改)
    """
    now = now or datetime.now(timezone.utc)
    start = start or now
    events = load_events()
    if not event_ids or any(eid not in events for eid in event_ids):
        return None
    iso = lambda t: t.isoformat() if t else None
    async with connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        try:
            await _settle(db, now)   # 先把已經過了結束時間的活動結束掉、輪換推到這週
            states = await _event_states(db, events)
            plan = plan_event_schedule(events, states, event_ids, start, days, now, await _rotation_state(db))
            for p in plan:
                eid, st = p["event"]["id"], states.get(p["event"]["id"]) or {}
                if p["action"] == "start":
                    value = {"status": "active", "started_at": iso(start), "ends_at": iso(p["ends_at"])}
                    if p.get("run"):
                        value["run"] = p["run"]
                elif p["action"] == "extend" and p.get("rotation"):   # 輪換中的 ➔ 手動紀錄，沿用這週那一輪
                    value = {"status": "active", "started_at": iso(p["started_at"]), "ends_at": iso(p["ends_at"]), "run": p["run"]}
                elif p["action"] in ("extend", "end_at"):   # started_at 照舊 (auto_start 沒紀錄的維持 None ➔ 任務那一輪不變)
                    value = {**st, "status": "active", "started_at": st.get("started_at"), "ends_at": iso(p["ends_at"])}
                elif p["action"] == "pause":
                    if not p["manual"]:   # 輪換中的：手動的活動開始時自動暫停，不用寫
                        continue
                    # 延長成手動的這週輪到的活動：手動紀錄在 start 結束 (不清道具，接回輪換)
                    value = ({**st, "status": "ended", "ended_at": now.isoformat()} if start <= now
                             else {**st, "ends_at": iso(min(_dt(st["ends_at"]), start) if st.get("ends_at") else start)})
                elif p["action"] == "cancel":
                    value = {**st, "status": "cancelled", "cancelled_at": now.isoformat()}
                else:   # end_now
                    p["cleared"] = await _end_event(db, p["event"], now)
                    continue
                await _set_meta(db, f"event:{eid}", json.dumps(value))
            await db.commit()
        except BaseException:
            await db.rollback()
            raise
    return plan


async def get_event_phase(event_id: str, now: datetime | None = None) -> str | None:
    """活動現在的階段 (running / scheduled / paused / off)；找不到活動 ➔ None"""
    now = now or datetime.now(timezone.utc)
    events, _, _, res = await _resolve_readonly(now)
    if event_id not in events:
        return None
    return res["events"][event_id]["phase"]


async def get_rotation_status(now: datetime | None = None) -> dict:
    """
    (唯讀) 每週輪換現在的樣子：{"on", "start" (輪換開始的週一，沒填 = None), "week", "event" (這週輪到的), "stopped",
     "next": [(週一, 活動 id)] 之後幾週 (照現在的順序猜), "order": 輪換順序 [活動 id]}
    """
    now = now or datetime.now(timezone.utc)
    events, _, _, res = await _resolve_readonly(now)
    nexts = sorted((datetime.fromisoformat(i["next_at"]), eid) for eid, i in res["events"].items()
                   if i["next_at"] and eid != res["rotation_event"])
    return {"on": res["on"], "start": _rot.rotation_start(), "week": res["week"], "event": res["rotation_event"],
            "stopped": res["stopped"], "next": nexts, "order": _rot.rotation_order(events)}


async def admin_start_event(event_id: str, days: int | None = None, now: datetime | None = None) -> bool:
    """【管理員】開始活動；days=None 不設結束時間 (測試用；/admin-event start 改用 admin_schedule_events)"""
    now = now or datetime.now(timezone.utc)
    if event_id not in load_events():
        return False
    ends = (now + timedelta(days=days)).isoformat() if days else None
    async with connect() as db:
        await _set_meta(db, f"event:{event_id}", json.dumps({"status": "active", "started_at": now.isoformat(), "ends_at": ends}))
        await db.commit()
    return True


async def admin_end_event(event_id: str, now: datetime | None = None) -> int | None:
    """
    【管理員】結束活動並清空所有玩家的活動道具；回傳受影響的玩家數 (找不到活動回傳 None)
    排好了還沒開始的活動 ➔ 只取消排程 (沒有活動道具要清，回傳 0)
    輪換開始後，這週輪到的活動 (含暫停中) ➔ event_rotation 記 stopped：這週剩下的時間不開，下週一照輪換
    """
    now = now or datetime.now(timezone.utc)
    ev = load_events().get(event_id)
    if ev is None:
        return None
    async with connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        try:
            res = await _settle(db, now)
            st = await _event_state(db, event_id)
            if res["events"][event_id]["phase"] == "scheduled":
                await _set_meta(db, f"event:{event_id}", json.dumps({**st, "status": "cancelled", "cancelled_at": now.isoformat()}))
                changed = 0
            elif not res["on"]:
                changed = await _end_event(db, ev, now)
            else:
                if st is not None and st.get("status") == "active":
                    await _set_meta(db, f"event:{event_id}", json.dumps({**st, "status": "ended", "ended_at": now.isoformat()}))
                rot = dict(res["rot"])
                if _rot.is_rotation_event(res, event_id):
                    rot["stopped"] = True
                changed = await _clear_event_items(db, event_item_ids(ev))
                rot["holding"] = [h for h in rot.get("holding", []) if h != event_id]
                await _set_meta(db, _rot.META_KEY, json.dumps(rot, ensure_ascii=False))
            await db.commit()
        except BaseException:
            await db.rollback()
            raise
    return changed


async def get_rules(now: datetime | None = None) -> dict:
    """這一刻的遊戲規則 (含進行中的活動)，給畫面顯示用"""
    now = now or datetime.now(timezone.utc)
    async with connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        try:
            rules = game_rules(await _active_events(db, now))
            await db.commit()
        except BaseException:
            await db.rollback()
            raise
    _remember_fee_mods(rules)
    return rules


# 活動的手續費倍率 (modifiers.market_fee / transfer_fee)：畫面顯示用的同步快取，每次 get_rules 更新；
# 真正扣款 (buy_listing / transfer_money) 會在交易裡重新算，不靠這個快取
_FEE_MODS = {"market_fee": 1.0, "transfer_fee": 1.0}


def _remember_fee_mods(rules: dict):
    for k in _FEE_MODS:
        _FEE_MODS[k] = rules["modifiers"].get(k, 1.0)
