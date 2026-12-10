"""
🔔 主動通知的畫面 (Components V2)：/notify 設定面板、私訊內容；只負責畫面，不碰資料庫
"""
from datetime import datetime

import discord
from discord import ui

from Database.notify_data import NOTIFY_TYPES
from Utils.numbers import fmt_money   # 持有金額一萬以上縮寫 (1.5M)

DM_MAX_NOTICES = 12      # 一則私訊最多列幾則 (其餘併成「還有 N 則」，避免超過 40 個元件)


def _ts(dt, style: str = "R") -> str:
    return f"<t:{int(dt.timestamp())}:{style}>"


def notice_text(notice: dict) -> str:
    """一則通知的文字 (依種類)"""
    kind, d = notice["kind"], notice["data"]
    info = NOTIFY_TYPES.get(kind, {"name": kind, "emoji": "🔔"})
    head = f"### {info['emoji']} {info['name']}\n"
    if kind == "shrine_box_full":
        body = f"賽錢箱存滿了 `{fmt_money(d['box'])} / {fmt_money(d['box_max'])}`，不回收就不會再累積。\n用 `/shrine collect` 回收。"
    elif kind == "guest_leaving":
        body = (f"{d['emoji']} **{d['name']}** 心情剩 `{d['mood']}%`，{_ts(d['leave_at'])} 就要離開了。\n"
                f"用 `/shrine manage` 招待客人。")
    elif kind == "youkai_max":
        body = f"神社的妖怪滿 `{d['youkai']}` 隻了，效率 −{d['penalty']:.0%}。\n用 `/shrine manage` 治退妖怪。"
    elif kind == "stamina_full":
        body = f"體力回滿了 `{d['stamina']} / {d['max']}`，再放著就浪費了。\n可以用 `/shrine explore` 去採集。"
    elif kind == "market_sold":
        body = (f"{d['emoji']} **{d['name']}** [{d['rarity']}] 以 `{d['price']:,}` 賽錢賣出了，"
                f"賽錢已經入帳。")
    elif kind == "market_expired":
        body = (f"{d['emoji']} **{d['name']}** [{d['rarity']}] 上架 7 天沒有賣出，已經退回你的卡冊。\n"
                f"可以用 `/market sell` 重新上架。")
    elif kind == "event_start" and d.get("week"):   # 🗓️ 每週一輪換：這週的活動開始 + 上週的結束併成一則
        head = f"### 🗓️ 本週活動：{d['emoji']} {d['name']}\n"
        until = datetime.fromisoformat(d["ends_at"]) if d.get("ends_at") else None
        body = (f"{d['emoji']} **{d['name']}** 開始了" + (f"，到 {_ts(until, 'f')}" if until else "")
                + "！限定地點、料理與客人登場，活動任務是新的一輪。")
        ended = [f"{e['emoji']} **{e['name']}**" for e in d.get("ended") or []]
        if ended:
            body += f"\n上週的 {'、'.join(ended)} 結束了，活動道具已經清除。"
        body += "\n用 `/event info` 看活動內容、`/event quest` 看活動任務。"
    elif kind == "event_start":
        body = f"{d['emoji']} **{d['name']}** 開始了！限定地點、料理與客人登場。\n用 `/event info` 看活動內容、`/event quest` 看活動任務。"
    elif kind == "event_end":
        body = f"{d['emoji']} **{d['name']}** 結束了，活動道具已經清除。\n感謝參與！"
    elif kind == "title_unlocked":
        body = (f"恭喜獲得稱號 **[{d['rarity']}] {d['name']}**！（{d['condition']}）\n"
                f"-# *{d['desc']}*\n用 `/profile` 的「🏷️ 修改稱號」戴上。")
        if d.get("namecard"):   # 💕 推角稱號：同時永久拿到那位角色的名片
            body += f"\n🖼️ 還獲得了 **{d['namecard']}** 的角色名片！用 `/profile` 的「🖼️ 修改名片」換上。"
    elif kind == "event_quest_reminder":
        body = (f"{d['emoji']} **{d['name']}** 這一輪任務 {_ts(d['ends_at'])} 就要結束了，你還有 `{d['count']}` 項完成的任務沒有領獎勵。\n"
                f"用 `/event quest` 領取，這一輪結束後沒領的就沒了。")
    else:
        body = info.get("desc", "")
    return head + body


def build_notice_dm(notices: list[dict]) -> ui.Container:
    """背景通知的私訊 (同一位玩家這一輪的通知併成一則)"""
    container = ui.Container(accent_color=discord.Color.gold())
    container.add_item(ui.TextDisplay("## 🔔 博麗神社的通知"))
    shown = notices[:DM_MAX_NOTICES]
    for n in shown:
        container.add_item(ui.TextDisplay(notice_text(n)))
    if len(notices) > len(shown):
        container.add_item(ui.TextDisplay(f"-# …還有 {len(notices) - len(shown)} 則通知"))
    container.add_item(ui.Separator())
    container.add_item(ui.TextDisplay("-# 可以用 `/notify` 關掉這類通知"))
    return container


def build_notify_settings(settings: dict, buttons: dict, result: str | None = None) -> ui.Container:
    """
    /notify 設定面板：每種通知一行 (Section + 右側開關按鈕)
    settings = {種類: 開啟?}；buttons = {種類: ui.Button} (由 View 建好、綁好 callback)
    """
    container = ui.Container(accent_color=discord.Color.gold())
    on = sum(settings.values())
    dm_kinds = sum(1 for i in NOTIFY_TYPES.values() if i["dm"])
    # 每種通知 3 個元件 (Section + 文字 + 按鈕)；為了塞得下更多種類 (40 個元件上限)，提示寫在標題裡、不放分隔線
    #    (0.34.000：10 種 + 外框 + 標題 + 全部開關那排 = 35 個)
    text = (f"## 🔔 通知設定\n機器人會在這些事情發生時私訊你。目前開啟 `{on} / {dm_kinds}` 種。\n"
            "-# 私訊要能收到，伺服器的「私人訊息」設定要開著。")
    if result:
        text = f"{result}\n" + text
    container.add_item(ui.TextDisplay(text))
    for kind, info in NOTIFY_TYPES.items():
        line = f"**{info['emoji']} {info['name']}**\n-# {info['desc']}"
        container.add_item(ui.Section(ui.TextDisplay(line), accessory=buttons[kind]))
    return container
