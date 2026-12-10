"""
🗓️ 活動每週輪換 (2026-12-10 使用者定案)：「這一刻哪個活動在進行」的唯一算法 (純計算，不碰資料庫、不 import discord)

讀的 (users/core._event_runs、經濟、任務、通知、畫面) 和寫的 (economy/event_state._active_events) 都走 resolve()，答案一定一樣。

規則
- Utils/config.EVENT_ROTATION_START 之前 (沒填 = 一直是之前)：照舊 ➔ auto_start 的活動沒有紀錄 = 進行中、沒有結束時間；
  /admin-event 寫的 event:<id> 紀錄照舊。填了日期的話，auto_start 的活動顯示「到那個週一結束」(任務快結束提醒也會照這個發)
- 輪換開始之後：
  - 台灣時間每週一 00:00 開始、下週一 00:00 結束，一次一個活動 (這週輪到的 = event_rotation 的 "event")
  - 順序照代數 (活動卡池 gacha.pool.from 在 ALL_GACHA_POOLS 的順序，沒有卡池的排最後，同一代照 id)，最後一個跑完回到第一個；
    活動檔 "rotation": false = 不排進輪換 (只能 /admin-event 手動開)。未公開的活動 load_events 已經濾掉了
  - 下一週 = 上一週輪到的活動的下一個 (中間停機好幾週也只往下走一個)；第一週 = 輪換前在跑的 auto_start 活動的下一個
  - 新活動：第一次被看到 (seen) 之後的下一個週一才排得到；這週已經排好的不會變
  - 每週是新的一輪任務：一輪 = 「活動 id:那個週一 (UTC iso)」；同一週停掉又接回還是同一輪 (不會重複領)
  - 道具：活動不再「拿著道具」(holding) 的那一刻才清 ➔ 下週還是同一個活動不清、被手動活動暫停的不清
  - 手動 (/admin-event) 的 event:<id> 紀錄照舊而且優先：手動的活動進行中 ➔ 這週輪到的活動「暫停」(道具、任務照舊)，
    手動的結束後接回；/admin-event end 這週輪到的活動 ➔ "stopped"，這週剩下的時間不開，下週一照輪換
- 輪換狀態只存在 economy_meta 的 event_rotation (新的 key)，不寫進 event:<id> ➔ 舊版程式 (online) 讀同一份資料照舊：
  {"week": 這週一 (UTC iso), "event": 這週輪到的活動 id 或 None, "stopped": bool,
   "holding": [道具還留著的活動], "seen": {活動 id: 第一次看到的時間 ("" = 輪換一開始就有)}}
- 手動紀錄可以多一個 "run" (任務那一輪)：延長 / 手動開「這週輪到的活動」時沿用這週那一輪 (舊版程式不認得，會用 started_at)
"""
from datetime import datetime, timedelta, timezone

from Utils import config as _config
from Utils.gacha_pools import ALL_GACHA_POOLS

TW = timezone(timedelta(hours=8))
WEEK = timedelta(days=7)
META_KEY = "event_rotation"


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _iso(t: datetime | None) -> str | None:
    return t.isoformat() if t else None


def week_start(now: datetime) -> datetime:
    """now 那一週的週一 00:00 (台灣時間)，回傳 UTC (週日 16:00 UTC)"""
    local = now.astimezone(TW)
    monday = (local - timedelta(days=local.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return monday.astimezone(timezone.utc)


def rotation_start() -> datetime | None:
    """輪換從哪個週一 00:00 (台灣時間) 開始 (Utils/config.EVENT_ROTATION_START)；沒填、不是週一 = None"""
    raw = _config.EVENT_ROTATION_START
    if not raw:
        return None
    day = datetime.strptime(raw, "%Y-%m-%d").replace(hour=12, tzinfo=TW)
    if day.weekday() != 0:   # 設定檔那邊已經擋掉；直接改 config 的值 (測試) 也一樣當作沒填
        return None
    return week_start(day)


def rotation_on(now: datetime) -> bool:
    start = rotation_start()
    return start is not None and now >= start


def event_run_id(event_id: str, started_at: str | None) -> str:
    return f"{event_id}:{started_at or 'auto'}"


def record_run(event_id: str, state: dict) -> str:
    """手動紀錄的任務那一輪：有 "run" 用它，沒有 = 「活動 id:開始時間」(沒有開始時間 = auto)"""
    return state.get("run") or event_run_id(event_id, state.get("started_at"))


def event_phase(event: dict, state: dict | None, now: datetime) -> str:
    """
    (輪換之前的規則 / 手動紀錄) 活動現在的階段，只看資料：
    "running" 進行中 / "scheduled" 排好了還沒到開始時間 / "off" 沒在進行 (沒開過、已結束、取消、過了結束時間)
    沒有紀錄 + auto_start = 進行中 (started_at 是 None，任務那一輪 = 「活動 id:auto」)
    """
    if state is None:
        return "running" if event.get("auto_start") else "off"
    if state.get("status") != "active":
        return "off"
    if state.get("ends_at") and now >= _dt(state["ends_at"]):
        return "off"
    if state.get("started_at") and now < _dt(state["started_at"]):
        return "scheduled"
    return "running"


def order_key(event: dict) -> tuple:
    src = ((event.get("gacha") or {}).get("pool") or {}).get("from")
    keys = list(ALL_GACHA_POOLS)
    return (keys.index(src) if src in keys else len(keys), event["id"])


def rotation_order(events: dict) -> list[str]:
    """輪換的順序 (照代數)；"rotation": false 的不排"""
    return [eid for eid, ev in sorted(events.items(), key=lambda kv: order_key(kv[1])) if ev.get("rotation", True)]


def next_after(order: list[str], prev: str | None, eligible: list[str]) -> str | None:
    """順序裡 prev 的下一個排得到的活動 (繞回開頭)；prev 不在順序裡 (被拿掉了 / 第一週沒有) ➔ 第一個排得到的"""
    if not eligible:
        return None
    if prev not in order:
        return eligible[0]
    i = order.index(prev)
    for eid in order[i + 1:] + order[:i + 1]:
        if eid in eligible:
            return eid
    return None


def _initial_holding(events: dict, states: dict) -> list[str]:
    """輪換開始前「可能拿著道具」的活動：auto_start 沒紀錄的 + 紀錄還是 active 的 (含已過結束時間、還沒結算的)"""
    return sorted(eid for eid, ev in events.items()
                  if (states.get(eid) is None and ev.get("auto_start")) or (states.get(eid) or {}).get("status") == "active")


def advance(events: dict, states: dict, rot: dict | None, now: datetime) -> dict:
    """輪換狀態推到 now 這一週 (只算不寫)：這週輪到誰、新看到的活動記 seen"""
    order = rotation_order(events)
    week = week_start(now)
    if rot is None:   # 第一次輪換：輪換前在跑的活動 (auto_start 沒紀錄 / 紀錄還是 active) 的下一個 (都沒有 ➔ 第一個)
        holding = _initial_holding(events, states)
        legacy = [eid for eid in order if eid in holding]
        return {"week": _iso(week), "event": next_after(order, legacy[-1] if legacy else None, order),
                "stopped": False, "holding": holding, "seen": {eid: "" for eid in order}}
    seen = dict(rot.get("seen") or {})
    for eid in order:
        seen.setdefault(eid, _iso(now))
    if rot.get("week") == _iso(week):
        return {**rot, "seen": seen}
    eligible = [eid for eid in order if not seen[eid] or _dt(seen[eid]) < week]   # 這週一之前就看到的才排得到
    return {**rot, "week": _iso(week), "event": next_after(order, rot.get("event"), eligible), "stopped": False, "seen": seen}


def _predict(order: list[str], current: str | None, week: datetime) -> dict:
    """之後幾週會輪到誰 (照現在的順序猜，手動的不算)：{活動 id: 下次開始的週一}"""
    out, prev = {}, current
    for k in range(1, len(order) + 1):
        prev = next_after(order, prev, order)
        if prev is not None and prev not in out:
            out[prev] = week + k * WEEK
    return out


def resolve(events: dict, states: dict, rot: dict | None, now: datetime) -> dict:
    """
    這一刻每個活動的狀態 (只算不寫)。states = {活動 id: event:<id> 紀錄或 None}，rot = event_rotation 或 None
    回傳 {"on": 輪換開始了沒, "week": 這週一 (datetime，沒輪換 = None), "rotation_event": 這週輪到的, "stopped": bool,
          "rot": 要寫回的 event_rotation (沒輪換 = None), "holding": 現在拿著道具的活動 [id],
          "events": {活動 id: {"phase": running / scheduled / paused / off, "source": manual / rotation / auto / None,
                              "started_at", "ends_at" (iso 或 None), "run" (任務那一輪，running 才有), "next_at" (猜的下次開始)}}}
    """
    out = {}
    if not rotation_on(now):
        start = rotation_start()
        for eid, ev in events.items():
            st = states.get(eid)
            phase = event_phase(ev, st, now)
            info = {"phase": phase, "source": None, "started_at": None, "ends_at": None, "run": None, "next_at": None}
            if st is not None:
                info.update(source="manual", started_at=st.get("started_at"), ends_at=st.get("ends_at"))
            elif phase == "running":   # auto_start 沒紀錄；輪換開始日填了 ➔ 顯示到那天結束
                info.update(source="auto", ends_at=_iso(start))
            if phase == "running":
                info["run"] = record_run(eid, st or {})
            out[eid] = info
        return {"on": False, "week": None, "rotation_event": None, "stopped": False, "rot": None,
                "holding": sorted(e for e, i in out.items() if i["phase"] == "running"), "events": out}

    rot2 = advance(events, states, rot, now)
    week = _dt(rot2["week"])
    current, stopped = rot2.get("event"), bool(rot2.get("stopped"))
    manual = {eid: event_phase(ev, states[eid], now) for eid, ev in events.items() if states.get(eid) is not None}
    manual = {eid: ph for eid, ph in manual.items() if ph in ("running", "scheduled")}
    manual_running = any(ph == "running" for ph in manual.values())
    predict = _predict(rotation_order(events), current, week)
    for eid, ev in events.items():
        info = {"phase": "off", "source": None, "started_at": None, "ends_at": None, "run": None,
                "next_at": _iso(predict.get(eid))}
        if eid in manual:
            st = states[eid]
            info.update(phase=manual[eid], source="manual", started_at=st.get("started_at"), ends_at=st.get("ends_at"))
            if manual[eid] == "running":
                info["run"] = record_run(eid, st)
        elif eid == current and not stopped:
            info.update(source="rotation", started_at=_iso(week), ends_at=_iso(week + WEEK),
                        phase="paused" if manual_running else "running")
            if info["phase"] == "running":
                info["run"] = event_run_id(eid, _iso(week))
        out[eid] = info
    holding = sorted(eid for eid, i in out.items() if i["phase"] in ("running", "paused"))
    return {"on": True, "week": week, "rotation_event": current, "stopped": stopped, "rot": rot2,
            "holding": holding, "events": out}


def is_rotation_event(resolved: dict, event_id: str) -> bool:
    """這週輪到的活動 (輪換開始之後)"""
    return resolved["on"] and resolved["rotation_event"] == event_id
