# 開發紀錄 (CHANGELOG)

## 版本號規則：`X.XX.XXX`
| 位置 | 意義 | 例子 |
|---|---|---|
| 第一個數字 | **大版本**：新功能、新活動。開發階段為 `0` | 神社經營、市場上線 |
| 第二個數字 | **功能改動**：新 UI、規則調整、系統重構；進位時最後一段歸零 | 卡冊改疊卡、抽卡改價 |
| 最後三碼 | **瑣碎的 commit**：修正、文件、卡面、資料更新 | 新增某角色卡面 |

- 版本號寫在 `Utils/version.py`，開機時印在主控台與 log 頻道。
- **每次 commit 都要更新版本號，並在這份文件最上面補一筆**：做了什麼、遇到什麼問題、怎麼解決。
- 0.22.000 以前是依 git 歷史回推的版本號 (commit 雜湊附在後面)。
- **`1.00.000` 起為正式上線版本** (在那之前都是開發階段)。
- 0.38 以前的紀錄在 `docs/changelog/` (照第二段版本號分檔：`0.38.md`、`0.37.md` … `0.22.md`；0.21 以前合成 `early.md`)。

---

## 1.04.007 — 2026-12-10：記下 TH10.5～TH19 三個待定事項的決定 (統整)
- 使用者「都照建議」：TH20 錦上京延後 (萌娘百科補齊再做)；古明地覺的「想起」保留 (唯一的新機制)；經濟數值 (寅丸星 / 三花 / 女苑的賽錢加成、娜茲玲 / 高嶺 / 布都的寶箱門) 照草案做，模擬一局多帶出多少錢寫進數值表。
- 寫進 `docs/dev/new-characters.md` 第 5 節「TH10.5～TH19」與 `TODO.md`。只改文件。全部測試通過。不上 `online`。

## 1.04.006 — 2026-12-10：TH10.5～TH19 共 76 位的設計定了 (統整，使用者授權)、卡面字型補 11 個異體字
- **使用者**：「繼續建置 直接平行建置 做到TH20 不是非常重要的事都可以不用叫我 名字 稱號都可以交給你」。卡池、名單、階級、稱號、圖鑑、職業與符卡草案由統整定；數值和新機制還是一代一張數值表給使用者確認。
- 9 組子代理平行寫設計草案，統整審核後寫進各代 `docs/dev/characters/thxx.md` 最下面「🎴 設計」，總覽在 `docs/dev/new-characters.md` 第 5 節「TH10.5～TH19」：
  - .5 作併進前一代的卡池 (衣玖、天子 ➔ 風神錄卡池；文花帖DS、妖精大戰爭 ➔ 星蓮船…)；新卡池 th11～th19 共 9 個，都會標未公開。
  - 職業：76 位 ⚔️18 / 🛡️16 / 💚13 / 🔍13 / 🧭16，加上現有 57 位攻擊手比例從 33% 降到 28%。
  - 新機制只有 1 條 (古明地覺的「想起」)；其他都用現有效果 + 只要資料的新狀態、18 個合奏。
  - 統整改的：emoji 撞到 5 組、合奏拿掉 2 個、菫子的能力用名片版。
- 卡面字型 `tools/card_art/card.py` 的 `GLYPH_FALLBACK` 補 11 個 (污 擊 俱 彥 德 妒 蔥 沉 貓 剝 萊)；現有的橙「凶兆的黑貓」「迷途之家的化貓」、妹紅「蓬萊的人之形」原本會缺字，這次一起修好。
- TH20 錦上京 (7 位)：再查萌娘百科，符卡名、外貌、性格還是空的，沒有設計，等使用者決定。
- 驗證玩法 session 的 1.04.005 (裏世界符卡 / 狀態可以每一代一個檔)：全部測試通過，主資料夾已同步。
- 文件 + 一個字型對照表。全部測試通過。不上 `online`。

## 1.04.005 — 2026-12-10：🌀 裏世界符卡 / 狀態可以每一代一個檔 (TH10.5～TH20 平行建檔準備) (筆電，玩法 session)
- 使用者要一路建到 TH20 (TH10.5～TH20 共 83 位)，統整要平行建：為了不互相衝突，裏世界的符卡、狀態除了 `Database/ura/data/spells.json` / `statuses.json`，**也讀 `data/spells/*.json`、`data/statuses/*.json`** (例 `spells/th11.json`)。
- `Database/ura/data.py`：`split_files(name)` = 主檔 + 資料夾裡照檔名排 (th10 < th105 < th11 < … < th123 < th13 < th20)，讀的順序固定；`_load_split` 合在一起，**同一個 id 出現兩次 ➔ `ValueError` 寫出是哪兩個檔**；`_` 開頭的 key 是說明。活動檔的狀態照舊併在後面 (帶 `fest`)。資料格式沒改，現在還沒有任何每一代的檔案 (行為完全一樣)。
- 查過：測試、`tools/ura_roster.py`、`tools/ura_sim/` 都是透過 `data.spells()` / `data.statuses()` 讀，沒有直接開 `spells.json` / `statuses.json` 的，不用改。
- 文件：`docs/dev/new-characters.md` (要改的檔案表)、`docs/dev/structure.md`、`docs/dev/database.md`。
- 測試：新的 `tests/test_ura_data_split.py` (17 項：真的資料沒有重複、主檔在前、照檔名排、`_` 說明不讀、跨代重複 / 跟主檔重複 / 狀態重複都報錯、不是物件報錯、沒有資料夾跟原本一樣、活動狀態照舊併進來)。

## 1.04.004 — 2026-12-10：驗證每週輪換 1.04.002～1.04.003、妖妖夢卡面暫停 (統整)
- 驗證玩法 session 的 1.04.000～1.04.003 (春雪異變活動檔、拿掉 keep_others、每週輪換)：全部測試通過；`SHOW_UNRELEASED=0` 看不到春雪異變；輪換開關關著時 `/event info` 跟雲端一樣 (紅霧「進行中、沒有結束時間」)，資料庫沒有寫進輪換資料。
- 使用者「卡面先不用」：妖妖夢卡面暫停，卡面 session 做好的構想、設定、拆好的 `hd_card.py` 留在本機沒推。
- `TODO.md` 的「下一步建議」換成現在的狀況 (繼續建角色 / 妖妖夢先上線 / 實機試玩)。
- 只改文件。全部測試通過。不上 `online`。

## 1.04.003 — 2026-12-10：🗓️ 每週輪換照建檔回報定案修改 (還沒開) (筆電，玩法 session)
- 使用者看了 1.04.002 的建檔回報 (統整問 7 題)，「都照建議」：
  - 開關 `EVENT_ROTATION_START_DEFAULT` 照舊關著，妖妖夢 + 春雪上線那次才填下一個週一；上線那週紅霧照舊跑到下一個週一。
  - **開關日期不是週一 ➔ 當作沒填、印警告** (原本往前對齊到那週的週一，填錯的話一推上去輪換就開始、紅霧道具馬上清)。`event_rotation.rotation_start()` 也一樣擋。
  - **通知**：週日提醒改成「這一輪任務 X 就要結束了」(這一輪結束後沒領的就沒了)；`/notify` 說明改「每一輪提醒一次」；**每週一換活動時，上週的「活動結束」+ 這週的「活動開始」併成一則「🗓️ 本週活動：X」** (`Notify_DB_Manager.merge_week_notices`，算 `event_start`，寫開到哪天、上週哪個活動結束了；手動開的活動照舊分開發)。
  - **簽到任務 7 ➔ 5 次** (紅霧「異變調查」、春雪「尋找消失的春天」)：每週一歸零，一週剛好 7 天、一天都不能漏太嚴格。說明改成「異變期間到神社報到 5 天」。
  - 紅霧 `duration_days` 7 (顯示用)、建檔時定的其他規則照用。
- 文件：`docs/gameplay/cogs.md`、`Events/README.md` (次數要一週做得完)、`docs/dev/new-characters.md` (定案 7 題、上線步驟)、`TODO.md`。開機後要同步指令那行 TODO 留著。
- 測試：`tests/test_event_rotation.py` 99 項 (加：不是週一 = 沒填、週一合併通知與文字、手動開始的文字不變、提醒文字)；`test_event_quests` 簽到 5 次。

## 1.04.002 — 2026-12-10：🗓️ 活動每週輪換 (還沒開；等妖妖夢 + 春雪一起上線) (筆電，玩法 session)
- 使用者 2026-12-10 定案 (統整問了 9 題，「都照建議」)：台灣時間每週一 00:00 開始、下週一 00:00 結束，一次一個活動，照代數輪 (紅霧 ➔ 春雪 ➔ …，最後回到紅霧)；新活動公開後從下一個週一加入；每週是新的一輪任務 (獎勵可以再領)，稱號跨週累積；下週還是同一個活動不清道具；卡池跟著輪、保底照舊累積；春雪改 7 天。
- 新的 `Database/event_rotation.py`：「這一刻誰在進行」的唯一算法 (純計算)。寫的 (`event_state._settle` / `_active_events`) 跟讀的 (`users/core._event_runs`、任務、通知、畫面) 都問 `resolve()`，測試逐一檢查兩邊一樣。
- **開關**：`Utils/config.EVENT_ROTATION_START_DEFAULT` (`.env` 的 `EVENT_ROTATION_START` 可蓋過) = 輪換從哪個週一開始；**現在是 None = 照舊** (紅霧 `auto_start` 一直進行，跟 online 一樣)。上線那次填下一個週一：上線那週紅霧照舊 (那一輪 `th06_scarlet_mist:auto`、已領的照舊不能再領、週日會提醒沒領的)，週一換春雪。
- **資料只加不改**：輪換狀態只存 `economy_meta` 的 `event_rotation` (新 key)，不寫 `event:<id>` ➔ 本機用雲端資料跑 main、再交回舊版 online，紅霧照舊不會被結束、道具不會被清。手動紀錄可以多一個 `run` 欄位 (舊版不認得也沒關係)。
- `/admin-event` 留給特殊情況、手動優先：沒勾到「這週輪到的活動」➔ ⏸️ 暫停 (道具、任務照舊，手動的結束後同一週接回同一輪)；勾到 ➔ 延長 (沿用這週那一輪；延長到下週的話下週的活動等它結束才開)；`end` 這週輪到的 ➔ 這週不再開，下週一照輪換。活動檔可以寫 `"rotation": false` 不排進輪換。
- 畫面：`/event info` 輪換說明、「⏳ MM/DD 輪到」、「⏸️ 暫停中」；`/event quest`「這一輪任務 X 結束 (每週一換新的一輪)」；教學書 🎪 活動補「🗓️ 每週輪換」(輪換沒排日期時不顯示)；`/admin-event start` 說明改了 (要同步指令)。
- 通知：輪換出去的活動也發「活動結束」(key 用上一輪)；暫停 / 接回、同一個活動接著下一週不發。快結束提醒照舊 (每一輪一次 = 每週日)，沒改。
- 兩個活動檔 `duration_days` 改 7。文件：`docs/gameplay/cogs.md`、`Events/README.md`、`docs/gameplay/ura.md`、`docs/dev/database.md`、`docs/dev/structure.md`、`docs/dev/new-characters.md`、`TODO.md`。
- 測試：新的 `tests/test_event_rotation.py` (93 項：週一邊界、只有紅霧、紅霧 ➔ 春雪、週中公開新活動、停機好幾週、手動暫停 / 延長 / 停掉、舊版程式讀同一份資料、通知、提醒、卡池、裏世界、畫面、教學書)；`tests/run_all.py` 讓其他測試照「輪換前」的規則跑。

## 1.04.001 — 2026-12-10：拿掉 /admin-event start 的「其他進行中的活動照舊」、開活動方式改成待定 (筆電，玩法 session)
- 使用者 2026-12-10 把開活動的方式改成「每週一換一個活動，照代數輪」(設計中)，1.04.000 加的 `keep_others` 選項先不要 ➔ 拿掉 (`Admin-event.py`、`event_state.plan_event_schedule`、`test_event_schedule` 回到 1.03.005 的樣子)。這個 commit 推的時候更正才送到，所以 1.04.000 已經在 main 上；不改寫歷史，用這個版本拿掉。
- 文件 (`new-characters.md`、`cogs.md`、`Events/README.md`、`TODO.md`)：開活動的方式寫「待定 (使用者 2026-12-10 改成每週輪換，設計中)」。`duration_days` 照 14、活動不開。
- 1.04.000 的其他內容 (春雪異變活動檔、活動跟著卡池未公開、我方被凍住、數值) 都照舊。全部測試通過。不上 `online`。

## 1.04.000 — 2026-12-10：❄️ 春雪異變活動檔 (不開)、活動跟著卡池未公開、我方被凍住、/admin-event start「其他進行中的活動照舊」(筆電，玩法 session)
- 統整 session 派工 (四輪設計使用者都「都照建議」)；數值表 + 模擬給使用者看過「都照建議」。定案寫在 `docs/dev/new-characters.md` 第 5 節「❄️ 春雪異變」。
- **活動檔 `Events/th07_spring_snow.json`** (`auto_start: false`，**沒有開**；`duration_days: 14`；`gacha.pool {"from": "th07"}`)：🔪 白玉樓的廚房 (5 素材)、3 道活動料理、👻 白玉樓的幽靈 / 🎻 騷靈、13 個任務 (照紅霧：小 5 萬 + 300、大 10 萬 + 500)、3 個活動稱號 (4 / 8 / 13)、地點 / 客人 / 踏破 / 食譜 / 怪物全收稱號；文字全部照統整的文字稿。`event_dish_bonus` 1.2、`order_event_chance` 0.5。
- **裏世界** (數值照紅霧那批排)：環境 🌨️ 春雪 (我方 ATK −10%，⚔️ 攻擊手另外掛「⚔️ 不畏春寒」+10% 抵銷；錢 ×1.5)；🧚 冬之妖精 (雪球凍住 1 回合，冷卻 3)、⛄ 會走路的雪人、👻 偷春度的亡靈、🐈‍⬛ 迷途之家的貓老大 (精英)、🌸 春雪・西行妖 (活動 BOSS)；寶物 5 個；法具 🌸 春度的加護 (閃避)、🌀 紫的隙間 (御札，一隻敵人這回合不能行動，**BOSS 也有效**)；事件 便當 / 暴風雪 (全隊扣 15%) / 藍的帳本。
- **🙈 活動跟著卡池未公開** (`Database/events.py` `is_unreleased` / `load_events`)：活動開的一般卡池還是 `"released": False`，或活動檔寫 `"released": false` ➔ 沒開 `SHOW_UNRELEASED` 時整個活動不存在 (/admin-event、/event、稱號、圖鑑、裏世界、客人、Item.db 的道具都看不到)；卡池公開就自動出現，不用再改第二個開關。
- **❄️ 我方被凍住** (`Database/ura/combat.py`)：跳過回合的狀態 (`skip_turn`) 讓那位隊友不能動 (`can_act`)；還沒動的人全被凍住 ➔ 我方這回合整個跳過 (那回合不能用道具 / 御札 / 逃跑)。以前沒有敵人會讓我方跳過回合。
- **`/admin-event start` 加 `keep_others`「其他進行中的活動照舊」** (`plan_event_schedule(..., keep_others)` 的 `keep`；畫面列「⏸️ 照舊」)：原本只勾春雪會讓紅霧馬上結束、兩個都勾紅霧也會變成 14 天，做不到「紅霧不限時 + 春雪 14 天」。**⚠️ 改了指令參數，開機後要同步指令**。
- **模擬** (`tools/ura_sim/fest/`)：14 天 (一天 1 局、走活動門) 裏世界 5 個任務全做完 42～81%，卡在活動 BOSS (61～85%)，使用者接受 (不改次數、不改出現率)；春雪比紅霧稍微簡單 (紅霧扣血、春雪降 ATK)，西行妖前幾區比芙蘭好打、深區差不多；紫的隙間對活動 BOSS 強隊第 7 區 12% ➔ 62%～85% (紅霧的吸血鬼的契約 95%)；1 人隊在第 5 區被 3 隻冬之妖精連續凍住很慘 (使用者接受)。
  - 坑：第一版自動玩家背包滿了不會丟東西，活動寶物一局只帶得出 0.1～0.2 個；改成騰位置撿之後 0.7～1.1 個 (真人會這樣做)。
- 測試：`test_unreleased` 開 / 關兩種環境檢查活動跟著藏 (load_events、裏世界、稱號、客人、Item.db)；`test_ura_engine` 雪球凍住、凍住的隊友不能動、全被凍住跳過一回合、春雪環境 (攻擊手抵銷)、紫的隙間對 BOSS、怪物圖鑑多一區；`test_event_schedule` 的 `keep_others` (照舊不動、排好的也不取消、畫面)；道具數、客人稱號數、踏破統計跟著改。全部測試通過。不上 `online`。

## 1.03.005 — 2026-12-07：❄️ 春雪異變第 4 輪 裏世界活動關卡、四輪設計完成 (統整)
- 8 題使用者「都照建議」，寫進 `docs/dev/new-characters.md` 第 5 節「❄️ 春雪異變」(避開現有的冥界主題區)：
  - 環境「🌨️ 春雪」：我方 ATK −10% (⚔️ 攻擊手不受影響)、錢 ×1.5。
  - 小怪 🧚 冬之妖精、⛄ 會走路的雪人、👻 偷春度的亡靈；精英 🐈‍⬛ 迷途之家的貓老大；BOSS 🌸 春雪・西行妖。
  - 寶物 5 個 (LR 🌸 幻想鄉的春天)、法具「🌸 春度的加護」「🌀 紫的隙間」、事件 3 個。數字暫定，建檔時模擬。
- 四輪問完。道具說明、台詞、任務 / 稱號說明等文字統整寫好 (共用筆記 `th07-春雪異變文字稿.md`)；活動客人改叫「👻 白玉樓的幽靈」，避開裏世界小怪「冥界的幽靈」。
- 交給玩法 session 建檔 (活動檔放 main、不開)，數值表給使用者看過才推。
- 只改文件。全部測試通過。不上 `online`。

## 1.03.004 — 2026-12-03：❄️ 春雪異變第 3 輪 任務、活動稱號 (統整)
- 4 題使用者「都照建議」，寫進 `docs/dev/new-characters.md` 第 5 節「❄️ 春雪異變」：
  - 13 個任務的類型、次數、獎勵跟紅霧異變一一對應 (共 90 萬賽錢、4,900 經驗)，名字配合春雪異變；裏世界精英、BOSS 那兩個任務的名字第 4 輪定。
  - 春雪異變只有 14 天：玩法 session 建檔時用模擬確認一般玩家做得完，做不完再問使用者。
  - 活動稱號：R「春雪中的參拜者」4 個、SSR「春雪異變的解決者」8 個、UR「把春天帶回來的人」13 個。
  - 其他自動稱號、任務說明由統整寫，建檔時給使用者看。
- 只改文件。全部測試通過。不上 `online`。

## 1.03.003 — 2026-12-03：❄️ 春雪異變第 2 輪 地點、素材、料理、客人 (統整)
- 7 題使用者「都照建議」，寫進 `docs/dev/new-characters.md` 第 5 節「❄️ 春雪異變」：
  - 一般地點已經有「🏯 冥界・白玉樓」，活動地點改成「🔪 白玉樓的廚房」(照紅魔館廚房的做法)，主題「冬天賴著不走，春天被偷到冥界」。
  - 5 種活動素材：✨ 春度、🌨️ 春雪、🌿 艾草、🐠 鯛魚、🎋 竹筍。
  - 3 道活動料理：🍱 幽幽子大人的春筍鯛魚飯、🍶 冥界雪見酒、🍡 春度草餅 (要用一般地點的白玉粉)。
  - 2 種活動客人：👻 冥界的幽靈 (最愛鯛魚飯)、🎻 騷靈 (最愛雪見酒)。
  - 不加碼一般地點、體力料理、雜貨店；道具說明、台詞、採集事件由統整寫，建檔時給使用者看。
- 只改文件。全部測試通過。不上 `online`。

## 1.03.002 — 2026-12-03：❄️ 春雪異變第一輪大方向、妖妖夢卡面開工 (統整)
- 使用者下一步選「春雪異變」(開妖妖夢卡池的活動)。第一輪 8 題「都照建議」，寫進 `docs/dev/new-characters.md` 第 5 節「❄️ 春雪異變」：
  - 規模照紅霧異變：1 個活動地點 (5 種素材)、3 道料理、2 種客人、13 個任務、3 個活動稱號、裏世界活動關卡。
  - 表定 14 天、不自動開，妖妖夢上線時用 `/admin-event start` 開；紅霧異變照舊不限時，兩個活動同時進行。
  - 開妖妖夢卡池 (`gacha.pool.from: th07`)，不加機率提升、不改階級機率；「活動的階級機率會套用到所有卡池」這次不處理。
  - 舞台：冥界的白玉樓。經濟數字照紅霧 (活動料理 ×1.2、點餐 50%、任務 5 萬 / 10 萬 + 300 / 500 經驗)。
  - 上線順序：活動問完 ➔ 玩法建檔 (放 main、不開) ➔ 卡面、名片做完 ➔ 公開妖妖夢 ➔ 使用者說可以才上 `online`。
- 卡面 session 開工：妖妖夢 11 位 33 張 + 萃香 3 張；名片主題之後另外問。
- `TODO.md`、`docs/handbook/sessions.md` 跟著更新。只改文件。全部測試通過。不上 `online`。

## 1.03.001 — 2026-12-03：TH10.5～TH20 共 83 位角色的萌娘百科資料、驗證風神錄 1.03.000 (統整)
- **使用者**：趁現在把 TH11 到 TH20 的角色資料找好，先存著 (不做設計)。
- Sonnet 子代理用內建瀏覽器查萌娘百科，統整抽查名字 (愛塔妮緹拉爾瓦、坂田合歡、戎瓔花跟頁面標題一致)。
- 新增 `docs/dev/characters/` 11 份，格式跟 `th08.md` 一樣，`.5` 作併進前一代：
  - `th105.md` 緋想天 2 位、`th11.md` 地靈殿 8、`th12.md` 星蓮船 7 + 文花帖DS 1 + 妖精大戰爭 3、`th13.md` 神靈廟 7 + 心綺樓 1、`th14.md` 輝針城 8 + 深秘錄 2。
  - `th15.md` 紺珠傳 7 + 憑依華 2、`th16.md` 天空璋 7、`th17.md` 鬼形獸 7 + 剛欲異聞 1、`th18.md` 虹龍洞 8、`th19.md` 獸王園 5、`th20.md` 錦上京 7。
  - 光之三妖精、茨木華扇、綿月豐姬原本出自漫畫 / 小說，收在第一次在遊戲登場的那一作。
  - 萌娘百科的獸王園、錦上京角色頁本身還沒寫完 (錦上京的外貌、符卡是空的)，檔案開頭有註明，真的要做時再重查。
- 踩到的坑：10 個子代理同時快速換頁、又在頁面內 `fetch`，觸發萌娘百科的 Cloudflare 機器人驗證，神靈廟、紺珠傳、獸王園三組沒讀到；改成一次一個子代理、只用 `navigate`、每頁間隔 20 秒，補查全部讀到。查法寫進 `docs/dev/new-characters.md` 第 4 節。
- **只有查到的事實**，要做哪一代再一輪一輪問使用者。`docs/README.md`、`docs/dev/structure.md`、`docs/dev/new-characters.md` 第 5 節、`TODO.md` 第 3 節都更新了。
- 驗證玩法 session 的 1.03.000 (風神錄 8 位 + 萃香)：全部測試通過；`SHOW_UNRELEASED=0` 時看不到風神錄卡池和萃香；TODO 記上完成，選門畫面兩顆符卡按鈕還沒在 Discord 實際點過。
- 只改文件。全部測試通過。不上 `online`。

## 1.03.000 — 2026-12-03：🍁 TH10 風神錄 8 位 + 萃香、風神錄卡池、裏世界符卡、兩組合奏與三個新機制 (筆電，玩法 session)
- 統整 session 派工；定案資料在 `docs/dev/new-characters.md` 第 5 節。數值表 (emoji、圖鑑簡介、數值、11 條建檔時定的規則、模擬結果) 使用者「都照建議」，模擬後改了 4 個數字 (下面)。
- **角色檔** (還沒公開)：`Characters/TH10/` 8 個 秋靜葉 🍁、秋穰子 🍠、鍵山雛 🎀、河城荷取 🥒、犬走椛 🐺、東風谷早苗 🌬️、八坂神奈子 🗻、洩矢諏訪子 🐸；萃香 🍶 放 `Characters/TH07/suika.json` (併入妖妖夢卡池，妖妖夢 12 位)。種族、能力照萌娘百科資訊框 (`docs/dev/characters/th10.md`、`th075.md`)。
- **卡池** 「🍁 風神錄卡池」`th10` (`event_only`、`"released": False`)；分類 `TH10` (🍁 東方風神錄 (TH10) / Mountain of Faith)；`th07` 的說明加「+ TH07.5 萃香」。
- **稱號** (名稱類統整定)：`pool_th10_chars` SR「妖怪之山的登頂者」、`pool_th10_cards` UR「守矢神社宴會的上賓」；歐氣 SSR「守矢神社的幸運兒」、UR「紅葉雨裡的閃光」、LR「引發奇蹟的手氣」。
- **裏世界**：輔助 秋靜葉 / 秋穰子 / 早苗、守護者 雛、嚮導 荷取、斥候 椛、攻擊手 神奈子 / 諏訪子 / 萃香 (加完 攻擊 19 / 守護 9 / 輔助 10 / 斥候 10 / 嚮導 9)。9 招符卡照設計表，**模擬後改 4 個**：雛基礎 HP 132 ➔ 144、荷取光學迷彩〔1・1・2〕➔〔1・1・1〕次、早苗 / 秋穰子回血〔15・20・25%〕➔〔20・22・25%〕、椛的千里眼改成「選門時多看下下一關的門」。
- **合奏** (`rules.ENSEMBLES`)：🍂 秋之姊妹 (秋靜葉、秋穰子)、⛩️ 守矢一家 (早苗、神奈子、諏訪子)，都 × 1.2；守矢一家連傷害倍率、B 點都放大 (B 點四捨五入)。
- **新機制**：
  - 符卡效果 `drop_mult` (秋穰子：這場戰鬥的料理素材 × 1.5；不疊取高的；`run._after_battle_step` 多出來的照這區素材表抽，小數照機率)、`b_point` (神奈子：B 點 +)、`cleanse_all` 的 `others` (雛：只收其他隊友的壞狀態)。
  - 👀 **千里眼** `clairvoyance` (隊伍身上、步數型、flag `peek_next`)：`run._set_doors` 選門時順便產生下下一關的門 (`run["peek"]`，跟道具「🗺️ 地圖碎片」同一套)，N 關 = 接下來 N 次選門。原本設計是提燈 (斥候效果)，但椛自己就是斥候，活著時重複 ➔ 使用者同意改。
  - 戰鬥外放符卡 `run.cast_outside` 改成通用的 (千百合照舊重抽門，其他的照戰鬥中的效果跑)；荷取的光學迷彩選門時也能放，選門畫面最多兩顆符卡按鈕 (`Cogs/load-ura/views/run.py`)。
- 新狀態：🍂 落葉 `fallen_leaves`、🎀 厄運之輪 `misfortune_wheel`、🐍 祟 `tatari` (BOSS 扣血一半)、🍶 醉意 `drunk` (整場、疊 3 層)、👀 千里眼 `clairvoyance`。
- **說明文字**：符卡效果的數字顯示到小數兩位 (`describe.num2`，萃香的 1.35；角色 ATK / DEF 照舊 `num` 一位，不然卡片詳情的數值會跟著變)；料理素材倍率、B 點、只收其他隊友、新狀態的作用。`python tools/ura_roster.py` 重產 `docs/gameplay/ura_roster.md` (57 位)。
- **模擬** (`tools/ura_sim/th10/`：`th10_sim.py`、`th10_var.py`、`th10_var2.py`；自動玩家 `tools/ura_sim/spells.py` 把秋穰子、早苗算全隊補師，選門時會放荷取的光學迷彩)：
  - 攻擊手在範圍內 (UR 強隊第 7 區 芙蘭 72%、神奈子 86%、諏訪子 86%、萃香 89%)。
  - ⛩️ 守矢一家：UR 隊第 7 區 關掉合奏 6% ➔ 照設計 50%；強的是早苗的回血、ATK + (合奏不放大傷害結果一樣)，總強度在頂尖隊範圍內，照設計。
  - 光學迷彩：常識度不是問題 (常識度歸零結束的局不到 4%)；強的是繞過的戰鬥不扣血、不用道具 (UR 每次 2 個時一局繞過 31 場，改成 1 個 21 場)。
  - 神奈子的 B 點不會讓符卡放太多 (這招花 15、最多回 6)；萃香的醉意效果小；秋靜葉、雛的反彈、諏訪子的祟測不出來 (自動玩家用不好)。
  - 坑：選門時放的符卡不經過 `battle_action`，第一版模擬沒數到荷取放了幾次 ➔ 另外數 `cast_outside`，也記一局怎麼結束 (常識度歸零 / 全隊倒下)。
- 測試：寫死的 48 位改 57 位、妖妖夢 11 ➔ 12 位 (含萃香)、卡池清單加 th10、`test_titles` 加風神錄的卡和稱號名稱；`test_ura_engine` 新機制 (秋之姊妹 / 守矢合奏、素材 × 1.5 的數量、雛的反彈與只收其他隊友、荷取選門時放 / 光學迷彩繞過一場、千百合照舊重抽門、千里眼兩次選門都多看一關 / 看到的門就是下一關的門、早苗 ATK +、神奈子 B 點 (合奏四捨五入)、祟 BOSS 減半、醉意疊 3 層 / 戰鬥結束消失、定案數字、說明文字)。全部測試通過。不上 `online`。

## 1.02.003 — 2026-12-03：TH10 風神錄與萃香的裏世界職業與符卡定案 (統整)
- 4 題使用者「都照建議」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - 職業：輔助 3 (秋靜葉、秋穰子、早苗)、守護者 1 (鍵山雛)、斥候 1 (犬走椛)、嚮導 1 (河城荷取)、攻擊手 3 (神奈子、諏訪子、萃香)。
  - 9 招符卡的效果、B 點、冷卻 (數值暫定)。秋穰子的「素材掉落 × 1.5」是經濟數值，使用者同意。
  - 兩組合奏：🍂 秋之姊妹、⛩️ 守矢一家 (同隊時符卡數字 × 1.2，用騷靈三姊妹那套機制)。
  - 新機制只有 2 個小的：素材掉落倍率、符卡給 B 點。其他沿用現有狀態或只加資料。
- 風神錄 8 位 + 萃香交給玩法 session 一次建檔，數值表給使用者看過才推送。
- 只改文件。全部測試通過。不上 `online`。

## 1.02.002 — 2026-12-03：驗證花映塚 1.02.000、TODO 更新 (統整)
- 驗證玩法 session 推的 1.02.000 (TH09 花映塚 5 位)：
  - 全部 11,309 項測試通過。
  - 開關關著時只看得到舊作、紅魔鄉卡池，裏世界角色 24 位；開關打開 48 位。
- `TODO.md`：花映塚改成已推送。
- 只改文件。不上 `online`。

## 1.02.001 — 2026-12-03：風神錄與萃香的稱號、名稱類改由統整自己定 (統整)
- **使用者**：名稱方面，有問題再問，沒問題可以直接定。寫進 `docs/handbook/workflow.md` 2.1：卡牌稱號、卡池收集 / 歐氣稱號由統整照慣例擬好、檢查完就推送，結果告訴使用者；拿不準才問。數值、職業與符卡照樣要問。
- **TH10 風神錄 24 個卡牌稱號** (`docs/dev/new-characters.md` 第 5 節)：
  - 秋靜葉：寂寞與終焉的象徵 / 令人感傷的紅雨 / 紛亂落葉的紅葉神
  - 秋穰子：豐裕與收成的象徵 / 飄有甜味的神明 / 五穀豐穰的豐收神
  - 鍵山雛：秘神流雛 / 流轉萬厄的關鍵 / 厄運之輪的厄神
  - 河城荷取：超妖怪彈頭 / 水棲的技師 / 光學迷彩的河童
  - 犬走椛：下位哨戒天狗 / 山上的千里眼 / 狂犬斷噬的白狼天狗
  - 早苗：被祭拜的風之人 / 奇蹟的現人神 / 喚起八坂神風的風祝
  - 神奈子：山坡與湖水的化身 / 獨立不撓的神明 / 信仰之山的風神
  - 諏訪子：土著神的頂點 / 兩棲類的神明 / 統御祟神的洩矢大人
- **TH10 卡池稱號**：角色到齊「妖怪之山的登頂者」、全卡收集「守矢神社宴會的上賓」、歐氣「守矢神社的幸運兒 / 紅葉雨裡的閃光 / 引發奇蹟的手氣」。
- **萃香**：小小的百鬼夜行 / 奔放不羈的古豪 / 百萬鬼夜行之主。萃夢想的官方稱號有 14 個字，所以最低階改用之後各作最常用的稱號。
- 都在 9 字內、沒重複。`tools/card_art/card.py` 的 `GLYPH_FALLBACK` 補上「歷→歴、戶→戸、鄉→郷、徵→徴、虛→虚」。卡面字型缺這幾個字，妖妖夢妖夢的「半分虛幻的庭師」也會用到。
- `TODO.md` 第 3 節改成一代一行的進度表。只改文件和卡面工具的替換表。全部 11,276 項測試通過。不上 `online`。

## 1.02.000 — 2026-12-03：🌻 TH09 花映塚 5 位角色、花映塚卡池、裏世界符卡與兩個新機制 (筆電，玩法 session)
- 統整 session 派工；定案資料在 `docs/dev/new-characters.md` 第 5 節。數值表 (emoji、圖鑑簡介、數值、7 條建檔時定的規則、模擬結果) 使用者「都照建議」，數字都沒改。
- **角色檔** `Characters/TH09/` 5 個 (還沒公開)：射命丸文 📷、梅蒂欣·梅蘭可莉 🧪、風見幽香 🌻 (花映塚版 `yuuka`)、小野塚小町 🛶、四季映姬·夜摩仙那度 ⚖️。圖鑑稱號 = 花映塚的官方稱號；種族、能力照萌娘百科資訊框 (`docs/dev/characters/th09.md`)。uuid 照 TH07 / TH08 的做法。
- **卡池** 「🌻 花映塚卡池」`th09` (`event_only`、`"released": False`)；分類 `TH09` (🌻 東方花映塚 (TH09) / Phantasmagoria of Flower View)。
- **稱號** (使用者「都好」)：`pool_th09_chars` SR「六十年一度的賞花客」、`pool_th09_cards` UR「太陽花田的貴客」；歐氣 SSR「三途河的幸運兒」、UR「百花繚亂裡的閃光」、LR「閻魔也判不出的好運」。
- **裏世界**：職業 攻擊手 文 / 映姬、守護者 幽香 (第一位 LR 守護者)、斥候 梅蒂欣、嚮導 小町 (加完 攻擊 16 / 守護 8 / 輔助 7 / 斥候 9 / 嚮導 8)；5 招符卡照設計表。
- **新機制**：
  - 🛶 **縮短距離** `shorten_distance` (步數型、隊伍身上，`mods.floor_sanity_pct` −0.25)：`run._enter_floor` 扣常識度時 × 0.75，跟嚮導的 −30% 相乘；逃跑、事件回常識度不算。
  - ⚖️ **有罪加成** (`damage` / `damage_all` 的 `guilty`)：目標身上有壞狀態 ➔ 傷害再 ×；`rules.GUILTY_SKIP` (狂暴) 不算；全體招先看誰有罪。
  - 新狀態：📸 取材 `scoop` (整場、受到的傷害 +)、☠️ 鈴蘭之毒 `lily_poison` (扣最大 HP、BOSS 一半)、🌻 太陽花田 `sunflower_field` (減傷 + 反擊 ATK × 減傷的兩倍)。狀態的值可以寫 `"value*2"` (`status._resolve`)。
- **說明文字** (`describe.py`)：新狀態的作用、步數型狀態寫「N 關」、有罪加成、太陽花田的反擊倍率 (數字 × 2 每檔算好)。`python tools/ura_roster.py` 重產 `docs/gameplay/ura_roster.md` (48 位)。
- **模擬** (`tools/ura_sim/th09/`：`th09_sim.py` 全部 + 拿掉某招比較、`th09_yuuka.py` 幽香 LR 拆解；共用 `th08_sim.py` 的 `job()`)：
  - 文、映姬、梅蒂欣、小町在同職業範圍內 (UR 強隊第 7 區 文 84%、映姬 84%，芙蘭 78%)；彼岸主題下花映塚的角色高 7～14 點。
  - **幽香 LR**：「神綺 LR / 幽香 LR / 大妖精 SR」第 10 區 26%，第一隊打得過第 10 區 (以前最多 2%)；強的是 LR 守護者的數值本身 (整招不放反而 53%)。**使用者決定保留** 146 / 16.5 / 19.5；調低的比較數字寫在 `new-characters.md`。
  - ⚠️ 測不出來：有罪加成一局只觸發 0.04 次；太陽花田、鈴蘭之毒、縮短距離拿掉結果一樣 (自動玩家放了吃掉 B 點)。
- 測試：寫死的 43 位改 48 位、卡池清單加 th09、`test_titles` 加花映塚的卡和稱號名稱；`test_ura_engine` 新機制 (取材 +15%、鈴蘭之毒一般 / BOSS 一半、太陽花田減傷 + 反擊 0.8、縮短距離有 / 沒嚮導兩關 × 0.75 第三關照扣、有罪 × 1.5 而狂暴不算、說明文字)。全部測試通過。不上 `online`。

## 1.01.000 — 2026-11-30：🌕 TH08 永夜抄 8 位角色、永夜抄卡池、裏世界符卡與四個新機制 (筆電，玩法 session)
- 統整 session 派工；定案資料在 `docs/dev/new-characters.md` 第 5 節。數值表 (emoji、圖鑑簡介、數值、6 條建檔時定的規則、模擬結果) 使用者 2026-11-30「都照建議」。
- **角色檔** `Characters/TH08/` 8 個 (還沒公開，`.env` 設 `SHOW_UNRELEASED=1` 才看得到)：莉格露 🐛、米斯蒂婭 🐦、上白澤慧音 📚、因幡帝 🍀、鈴仙 🐇、八意永琳 🏹、蓬萊山輝夜 🎋、藤原妹紅 🔥。圖鑑稱號 = 永夜抄的官方稱號；種族、能力照萌娘百科資訊框原文 (`docs/dev/characters/th08.md`)。uuid 照 TH07 的做法 (`uuid5(NAMESPACE_URL, "touhou-bot/th08/<id>")` 前 18 碼)。
- **卡池** 「🌕 永夜抄卡池」`th08` (`event_only`、`"released": False`)；分類 `TH08` (🌕 東方永夜抄 (TH08) / Imperishable Night)。
- **稱號** (使用者「都好」)：`pool_th08_chars` SR「永夜的試膽者」、`pool_th08_cards` UR「永遠亭賞月會的上賓」；歐氣 SSR「永遠亭的幸運兒」、UR「滿月下的閃光」、LR「地上兔也羨慕的手氣」。
- **裏世界**：職業 攻擊手 輝夜 / 妹紅、守護者 慧音、輔助 永琳、斥候 莉格露 / 鈴仙、嚮導 米斯蒂婭 / 因幡帝 (加完 攻擊 14 / 守護 7 / 輔助 7 / 斥候 8 / 嚮導 7)；8 招符卡照第三輪，**只改永琳的回血 20 / 25 / 30% ➔ 25 / 28 / 30%** (模擬：SSR 一般隊第 5 區 8% ➔ 22%，LR 不變)。
- **新機制** (`Database/ura/combat.py`、`statuses.json`)：
  - 🦉 **夜盲** `night_blind`：攻擊方的打空機率 (`mods.miss_pct`)，只算普攻、單體招；全體招照樣打中；對 BOSS 照樣有效。
  - 🌀 **波長錯亂** `wave_confusion` (flag `confuse`)：這次行動改成普攻一隻同伴 (不放招、BOSS 招式輪替不跳)；沒有同伴就照常行動。BOSS 機率減半用符卡效果的 `boss_chance: 0.5` (不能用 `boss_half`：1 回合減半 = 0 = 無效)。
  - 💊 **蓬萊之藥** / 🔥 **不死鳥** (`on_down` 的 `revive`，共用)：倒下時以 `hp_pct` 的 HP 撐住 / 復活 (0 = 1 HP)；**一位角色一場戰鬥只能被救一次** (`battle["saved"]`；妹紅每次放符卡都會重給，沒這條一場能復活好幾次)；先看狀態再看替身人形。永琳用新的 `to: "lowest"` 給「血最少、還沒被救過、身上沒有這類狀態」的隊友。
  - ⏳ **延長** (`extend`)：我方好狀態、敵人壞狀態的回合數 +1，只算 duration = rounds 的；`rules.EXTEND_SKIP_FLAGS` (跳過行動的控場、無敵) 不延長。
  - 其他：`to: "team"` (因幡帝的 🍀 四葉草給隊伍，次數照檔次 1・2・3)、`cleanse_all` + `if` (慧音只有最高階 UR 白澤才淨化)、`chance` 可以用 `$` 參數。
- **修 bug (TH07 起就有)**：敵人的普攻、單體招 (`attack_one`) 呼叫 `deal()` 時沒傳 `single=True`，閃避只在單體攻擊才擲，所以 🐈 橙的 💨 疾風對敵人的攻擊完全沒作用 (測試只直接呼叫 `deal(single=True)`，沒走敵方回合，所以沒抓到)。夜盲要用同一個判斷，一起修了；現在疾風、夜盲都算。模擬裡橙隊修前修後一樣。
- **說明文字** (`describe.py`)：新狀態的作用、次數型狀態寫了次數就標「N 次」、機率可以每檔不同、「BOSS 機率減半」、延長 / 淨化 (只有某幾檔才有的效果，沒有的檔不顯示)。`python tools/ura_roster.py` 重產 `docs/gameplay/ura_roster.md` (43 位) 並同步角色檔的符卡說明。
- **模擬** (`tools/ura_sim/th08/`：`th08_sim.py` 全部、`th08_var.py` 永琳的方案、`th08_ablate.py` 拿掉某招 / 某段比較；自動玩家 `tools/ura_sim/spells.py` 把永琳算全隊補師)：
  - 輝夜、妹紅、慧音在同職業範圍內 (UR 強隊第 7 區 芙蘭 78%、輝夜 76%、妹紅 86%；慧音 SR 70%，美鈴 82%、夢子 67%)；復活不會太強 (不死鳥一局只救 0.2～0.6 次)。
  - 永琳兩極：LR 在沒有守護者的頂尖隊第 8 區 50% (雪與舞 / 大妖精 SR 都 2%)，使用者決定先不削。
  - ⚠️ 測不出來：莉格露、鈴仙、米斯蒂婭、因幡帝、慧音的符卡和輝夜的延長，「整招不放」結果一樣甚至更好 (自動玩家有危險就放，吃掉 B 點)；數字照設計表，鈴仙實際玩過再看。
  - 坑：第一版「延長觸發幾次」算的是輝夜放符卡的次數 (沒有可延長的也算)，改成只算真的延長到的。
- 測試：寫死的 35 位改 43 位 (`test_ura_engine`、`test_pools`、`test_character`、`test_inventory`)，卡池清單加 th08 (`test_admin_gacha`)，`test_titles` 加永夜抄的卡 (幻想鄉緣起要連永夜抄也收齊) 和稱號名稱；`test_ura_engine` 新機制 (橙的疾風閃得掉敵人的普攻、夜盲打空 / 全體招必中、波長錯亂互打 / 單獨照常 / BOSS 25%、撐住 1 HP 一場一次、不死鳥先於替身人形、兩個都有用大的、下一場可以再救、延長只算回合型和排除項、慧音 UR 才淨化、因幡帝 3 次四葉草、莉格露 5 下 + DEF 弱化、說明文字)。全部測試通過。不上 `online`。

## 1.00.026 — 2026-11-30：TH09 花映塚卡池稱號定案 (統整)
- 5 個卡池稱號，使用者「都好」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - 角色到齊 (SR)「六十年一度的賞花客」、全卡收集 (UR)「太陽花田的貴客」。
  - 歐氣：SSR「三途河的幸運兒」、UR「百花繚亂裡的閃光」、LR「閻魔也判不出的好運」。
- 花映塚的設計四輪都定了，等玩法 session 推完永夜抄再建檔。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.025 — 2026-11-30：TH09 花映塚裏世界職業與符卡定案 (統整)
- 4 題使用者「都照建議」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - 職業：攻擊手 2 (射命丸文、映姬)、守護者 1 (風見幽香，第一位 LR 守護者)、斥候 1 (梅蒂欣)、嚮導 1 (小町)。
  - 5 招符卡的效果、B 點、冷卻 (數值暫定)。
  - 2 個新機制：🛶 縮短距離、⚖️ 有罪加成。3 個新狀態只加資料：📸 取材、☠️ 鈴蘭之毒、🌻 太陽花田。
- 建檔等玩法 session 推完永夜抄再接著做。下一輪：花映塚的卡池稱號。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.024 — 2026-11-30：TH09 花映塚卡牌稱號定案 (統整)
- 花映塚 5 位、15 個卡牌稱號，使用者「都好」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - 射命丸文：傳統的幻想記者 / 最接近村落的天狗 / 幻想風靡的鴉天狗
  - 梅蒂欣：小小的甜蜜毒藥 / 無名之丘的人偶 / 憂鬱之毒的鈴蘭
  - 風見幽香：四季的鮮花之主 / 太陽花田的主人 / 花鳥風月的大妖怪
  - 小町：三途河的引航人 / 江戶子氣質的死神 / 彼岸歸航的擺渡人
  - 四季映姬：樂園的最高裁判長 / 幻想鄉的閻魔大人 / 是非黑白的最終審判
- 卡面字型缺「戶」「鄉」，卡面上換「戸」「郷」(妖妖夢八雲紫的「幻想鄉的妖怪賢者」也一樣)。
- 下一輪：花映塚的裏世界職業與符卡。只改文件。全部測試通過。不上 `online`。

## 1.00.023 — 2026-11-30：TH08 永夜抄卡池稱號定案 (統整)
- 第四輪 grill，5 個卡池稱號使用者「都好」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - 角色到齊 (SR)「永夜的試膽者」、全卡收集 (UR)「永遠亭賞月會的上賓」。
  - 歐氣：SSR「永遠亭的幸運兒」、UR「滿月下的閃光」、LR「地上兔也羨慕的手氣」。
- 已傳給玩法 session，換掉它本機的暫定稱號。永夜抄的設計四輪都定了，剩數值表 (遊戲設計建檔跑模擬後給使用者看)。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.022 — 2026-11-30：TH08 永夜抄裏世界職業與符卡定案 (統整)
- 第三輪 grill，4 題使用者「都照建議」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - 職業：攻擊手 2 (輝夜、妹紅)、守護者 1 (慧音)、輔助 1 (永琳)、斥候 2 (莉格露、鈴仙)、嚮導 2 (米斯蒂婭、因幡帝)。
  - 8 招符卡的效果、B 點、冷卻 (數值暫定)。
  - 4 個新機制：🦉 夜盲 (攻擊方打空)、🌀 波長錯亂 (改打自己同伴)、倒下時撐住 / 復活 (永琳、妹紅共用)、⏳ 延長狀態。
- 數值照妖妖夢的流程：遊戲設計建檔、跑模擬，數值表給使用者看過才推送。卡池收集 / 歐氣稱號下一輪問。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.021 — 2026-11-30：TH08 永夜抄卡牌稱號定案 (統整)
- 第二輪 grill：永夜抄 8 位、24 個卡牌稱號，使用者「都好」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - 莉格露：暗中蠢動的光蟲 / 發光的蟲群 / 地上流星的螢火
  - 米斯蒂婭：夜雀妖怪 / 歌唱的夜雀 / 午夜的合唱指揮
  - 慧音：知識與歷史的半獸 / 一本正經的歷史家 / 創造歷史的白澤
  - 因幡帝：地上兔 / 幸運的白兔 / 遠古的騙術師
  - 鈴仙：狂氣的月兔 / 狂氣的赤瞳 / 幻朧月睨的月兔
  - 永琳：月之頭腦 / 對症下藥的月之民 / 製作禁藥的月之賢者
  - 輝夜：永遠和須臾的罪人 / 永遠的公主 / 永夜歸返的月之公主
  - 妹紅：蓬萊的人之形 / 紅之自警隊 / 鳳翼天翔的不死鳥
- 檢查過：每個都在 9 字內、不跟現有 105 個稱號重複。卡面字型只缺「歷」，卡面上換「歴」。
- 下一輪：永夜抄的裏世界職業與符卡。只改文件。全部測試通過。不上 `online`。

## 1.00.020 — 2026-11-30：TH07.5～TH10 第一輪定案：卡池、名單、階級 (統整)
- 第一輪 5 題，使用者「都照建議」。寫進 `docs/dev/new-characters.md` 第 5 節：
  - **萃香併入妖妖夢卡池**，階級 SSR～LR。妖妖夢的 LR 會變 4 位，使用者同意超過「一代 2～3 位」的原則。
  - **新卡池** (只在活動時開，做完之前標成未公開)：🌕 永夜抄卡池、🌻 花映塚卡池、🍁 風神錄卡池。
  - **名單 22 位全收**：
    - 慧音一位角色，最高階用白澤形態。
    - 秋姊妹兩張獨立的卡。
    - 犬走椛收進來。
    - 射命丸文放花映塚卡池。
    - 風見幽香做花映塚版，舊作版先不做。
    - 四季映姬照萌娘百科標題「四季映姬·夜摩仙那度」。
  - **階級**：永夜抄 LR 3 位 (永琳、輝夜、妹紅)、花映塚 2 位 (風見幽香、映姬)、風神錄 2 位 (神奈子、諏訪子)，其他照道中 / 前段 / 中後段的比例。
  - **接下來**：卡牌稱號、裏世界一代一代問 (永夜抄 ➔ 花映塚 ➔ 風神錄；萃香跟著妖妖夢)，每代問完就建檔推送 (未公開)。
- `TODO.md` 第 3 節、`docs/dev/characters/*.md` 的開頭說明一起更新。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.019 — 2026-11-30：TH07.5～TH10 共 22 位角色的萌娘百科資料 (統整)
- **使用者**：卡面、名片、春雪異變先不用，直接繼續建角色資料到 TH10，一樣參考萌娘百科；子代理可以隨意用。
- 3 個 Sonnet 子代理用內建瀏覽器分組查萌娘百科 (萃夢想＋花映塚 / 永夜抄 / 風神錄)，22 位全部讀到內文；統整抽查名字。
- 新資料夾 `docs/dev/characters/`，一代一份：`th075.md` (1 位)、`th08.md` (8)、`th09.md` (5)、`th10.md` (8)。
  - 每份有關卡 / 登場流程、角色一覽表。
  - 每位角色有：日文名、首次登場、種族、能力、各作品的官方稱號、主題曲、代表符卡、外觀 (畫卡面用)、人物關係、個性。容易搞錯的地方另外標註。
- 抽查時發現：四季映姬的萌娘百科標題是「四季映姬·夜摩仙那度」(搜「亞瑪撒那度」會轉到這頁)，照慣例用標題，兩種譯名都記下來。
- **只有查到的事實**，卡池、名單、階級、卡牌稱號、裏世界都還沒設計，要先一輪一輪問使用者。
- `docs/README.md`、`docs/dev/structure.md`、`docs/dev/new-characters.md` 第 5 節、`TODO.md` 第 3 節都連到新資料夾。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.018 — 2026-11-30：新的工作方式：Sonnet 查資料、Workflow 與子 session 完全開放 (統整)
- **使用者**：主 session 是 Opus；之後找資料用 Sonnet，比較省 token；不重要的雜事也可以給 Sonnet；Workflow 跟開子 session 完全開放；跟其他 session 也說一下。
- 寫進 `docs/handbook/workflow.md` 第 9 節，新增 9.1 (原本的外掛 skill 規則改成 9.2)：
  - 主 session (Opus) 負責設計、遊戲程式、判斷、溝通、推送前的最後檢查。
  - Sonnet 子代理負責查程式碼、讀文件、查萌娘百科、看 log、比對資料，以及排版、錯字、搬檔案、跑測試這類雜事。
  - 重要的 (遊戲程式、數值設計、審查、交接 / 上線) 留給 Opus，拿不準就當重要。
  - Workflow 和子 session 不用先問，紅線照樣守；子代理做的東西主 session 看過才推送。
- `CLAUDE.md` 文件樹那一列改成「AI 模型分工、Workflow / 子 session、外掛 skill」。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.017 — 2026-11-26：規則：資料格式只加不改 (統整)
- **使用者**：之後要注意，跑本地測試時會不會動到線上需要讀的資料格式。
- 起因：本機測試用的是雲端的真實資料，跑的卻是 `main` 比較新的程式；關機交回後，雲端的舊版 (`online`) 要讀得懂這份資料。
- 寫進 `docs/handbook/workflow.md` 第 6 節、`ARCHITECTURE.md` 4.1 與第 8 節檢查清單、`docs/dev/deploy.md` 4.1：
  - **只能加**：新資料表、新欄位、新的道具 / 稱號種類。舊版會忽略。
  - **不能改**：改欄位名稱、刪欄位、改 JSON 欄位格式、改 ID、改數字的意思。這種改動上 `online` 之前不要用本機跑真實資料，CHANGELOG 要標「⚠️ 資料格式跟 online 不相容」，`TODO.md` 也要寫。
- 檢查過：目前 `online` (1.00.007) 到 `main` 之間，沒有任何資料格式的改動 (動到的只有 `Admin-sys.py`、`Utils/auto_handoff.py`、`Utils/console.py`、`Utils/version.py`)，本機測試是安全的。
- 只改文件。全部測試通過。不上 `online`。

## 1.00.016 — 2026-11-26：TODO 記下下次上 online 要帶的東西 (統整)
- **使用者**：雲端那側的改動等下次修 bug 一起上 `online`。
- `TODO.md` 第 0 節記下：下次上 `online` 要帶上雲端 `/shutdown` 改成重新啟動、`TOUHOU_CLOUD=1` (1.00.015)。在那之前雲端被 `/shutdown` 會停著不回來，補救方法是本機 `python Main.py` 再 `/shutdown` 一次。
- 只改文件。全部測試 11,212 項通過。不上 `online`。

## 1.00.015 — 2026-11-26：☁️ 本機開機自動跟雲端交接、關機自動交回 (統整)
- **使用者**：本機要跑就交接資料並關掉雲端，本機打 `/shutdown` 就交回資料並開雲端。一輪 6 題，使用者「都照建議」。
- **本機 `python Main.py`** (`Utils/auto_handoff.py`)：開機先 ssh 看雲端的模式再決定：
  - `cloud` ➔ take (雲端停、拿最新資料)，成功才連 Discord。
  - 資料本來就在這台 (上次直接按視窗 ✕、沒交回) ➔ 沿用本機那份，不重新下載。原本手動 take 會用雲端舊的那份蓋掉本機比較新的。
  - 資料在別台、交接失敗、`.env` 沒有 GCP 設定、找不到 gcloud ➔ 不啟動 (同一個 Token 不能兩邊同時在線)。
  - `.env` 加 `SKIP_HANDOFF=1` 跳過交接 (雲端壞了才用；`push-env` 不會傳上雲端)。
- **本機關機**：Discord `/shutdown`、主控台 `shutdown`、Ctrl+C、程式出錯結束 ➔ `Main.py` 的 `finally` 自動 release (上傳、雲端開機、本機放回測試資料)。`/shutdown` 的訊息會說明要交回雲端。
- **雲端** (`touhou-bot.service`：`TOUHOU_CLOUD=1`、`Restart=always`)：不做交接；`/shutdown` = 重新啟動，約 15 秒後回來。**這部分要更新 `online` 才會生效**，這一版沒上 online。
- **`deploy/handoff.py` 的保險** (手動跑也擋)：
  - `last_take.json` 多記 `done`：資料真的放進 `Database/` 才是 true。
  - 拿著資料時 `take` 會擋 (要重新下載加 `--force`)；take 沒做完時 `release` 會擋，不然會把測試資料傳上去蓋掉雲端那份。
  - gcloud 不在 PATH 也找得到 (Windows 預設安裝位置)。
- **實測** (用正式機器人跑完一輪)：本機開機 ➔ 雲端停、資料下載、本機上線 (約 50 秒) ➔ 使用者在 Discord 打 `/shutdown` ➔ 資料交回、雲端開回來 (約 50 秒) ➔ 本機放回測試資料。
- **踩到的坑**：第一次實測 `Main.py` 有語法錯誤 (改檔腳本把字串裡的 `\n` 變成真的換行)，但測試全過，因為沒有測試會載入 `Main.py`。`tests/test_auto_handoff.py` 現在會編譯 `Main.py` 和 `deploy/*.py`。
- 文件：`CLAUDE.md` 紅線 4、`docs/dev/deploy.md` 新增 4.1 節、`docs/handbook/workflow.md`、`docs/dev/structure.md`、`TODO.md`。
- 新增 `tests/test_auto_handoff.py` (52 項)。全部測試 11,212 項通過。

## 1.00.014 — 2026-11-26：☁️ 雲端上線 (統整)
- **使用者**：「先來搞 online」。使用者自己開 Google Cloud 專案、綁計費、裝 CLI、登入；統整照 `docs/dev/deploy.md` 第 3 節建資源、安裝、交上資料。
- 建好的：e2-micro VM (Debian 12、30 GB 標準硬碟、us-west1-b)、私人儲存桶 (禁止公開、備份 30 天自動刪)、只能存取這個儲存桶的服務帳戶。專案 ID 和儲存桶名稱只寫在 `.env` (`GCP_PROJECT` / `GCP_BUCKET`)，不寫進公開的 repo。
- 雲端現在跑 `online` **1.00.007**：19 個模組全部載入、同步 20 個斜線指令、記憶體約 430 / 969 MB。玩家資料是筆電那份 (使用者確認桌機沒開、筆電最新；3 位玩家、912 張卡)。
- 上線前：
  - 玩家資料先備份到 `Database/backups/pre-cloud-20261126/` (不進 git)。
  - 用這份資料的複本、`SHOW_UNRELEASED=0` 跑 botcli，確認紅霧異變進行中、紅魔鄉卡池抽得到。
- 踩到的坑 (寫進 `docs/dev/deploy.md`)：
  - Windows PowerShell 直接打 `gcloud` 會被執行原則擋下 (`gcloud.ps1`)，要打 `gcloud.cmd`。
  - 專案 ID 不是專案名稱。
  - 第一次 `gcloud compute ssh` 的金鑰提示要在使用者自己的終端機回答。
- 外部 IP：Google 免費方案說明寫著免費方案的 VM 不收外部 IP 費用；過幾天還是看一下帳單。
- `TODO.md`、`docs/handbook/workflow.md`、`docs/handbook/sessions.md` 改成「已上線」。**本機要用正式 Token 跑機器人前一定先 `take`，用完 `release`。**
- 只改文件。全部測試 11,159 項通過。這一版不上 `online` (雲端照樣跑 1.00.007)。

## 1.00.013 — 2026-11-26：CHANGELOG 排序修好、加上檢查排序的測試 (統整)
- **起因** (玩法 session 發現)：1.00.008～010 三筆排在 1.00.000 下面，不在最上面。
  - 統整編版本號的工具找「`## 0.`」當插入點，版本進到 1.00 之後就插錯位置。工具改成插在最上面那筆版本紀錄前面。
- 三筆搬回 1.00.011 和 1.00.007 中間，內容一字沒改。
- 新增 `tests/test_changelog.py`：檢查版本紀錄由新到舊、不重複，最上面那筆跟 `Utils/version.py` 一樣。舊的順序會被它擋下。
- 全部測試 11,159 項通過。不上 `online`。

## 1.00.012 — 2026-11-26：補上 1.00.011 漏掉的版本號與這份紀錄 (筆電，玩法 session)
- 1.00.011 的 commit 只推了 `docs/gameplay/ura.md`：改 CHANGELOG 的腳本找不到插入位置先失敗了，後面的 commit / push 照樣執行，`Utils/version.py` 還停在 1.00.010。不改寫已推送的歷史，用這一版補上版本號和下面那筆紀錄。
- 坑：同一個指令裡「改檔腳本」跟「git commit / push」要用 `&&` 串起來，腳本失敗就不會推。

## 1.00.011 — 2026-11-26：docs：裏世界經驗值補上模擬的數字 (筆電，玩法 session)
- 統整更正 TODO.md 0.2 節時發現：`docs/gameplay/ura.md`「經驗值」的例子寫第 1 區完整打完約 390 EXP，模擬是約 330。390 是 2026-11-20 設計時的試算，留著並標明；另外加一行模擬的一局中位數 (第 1 / 3 / 5 區約 330 / 1,100 / 2,000)，註明比試算少的原因 (自動玩家優先選寶箱 / 事件門，戰鬥比較少)。只改文件。

## 1.00.010 — 2026-11-26：TODO 的經驗值來源補上裏世界 (統整)
- **使用者**：請統整更正 (玩法 session 發現的)。`TODO.md` 0.2 節寫「經驗值只有簽到和活動任務兩個來源」，是 11/19 裏世界上線前寫的，漏了裏世界。
- 改成四個來源：每日簽到、活動任務、🌀 裏世界 (每關 10、打倒或勸走 5 / 30 / 200 / 100，× (1 + (區 − 1) / 10)，失敗或放棄 50%)、📖 怪物圖鑑一次性獎勵 (500 / 750 / 300)。數字都對過 `Database/ura/rules.py`。
- 補上模擬的一局經驗：第 1 區打完約 330、第 3 區約 1,100、第 5 區約 2,000 (約簽到 2 / 7 / 13 天)。裏世界是目前最主要的經驗來源。
- 「新玩法定經驗獎勵時再一起看」改成：曲線要不要調，等實機觀察過再一起看 (使用者 11/19「不改曲線」的決定不變)。
- 只改文件。全部測試 11,134 項通過。不上 `online`。

## 1.00.009 — 2026-11-24：TODO 補上 TH07 的進度 (統整)
- `TODO.md` 還寫著 TH07「遊戲設計建角色檔、跑模擬中」，改成實際的進度：角色、卡池、符卡、卡池稱號在 0.40.000 就建好了 (未公開)。
- 剩下的拆成四項：名片、卡面 33 張 (先拆 `hd_card.py`)、春雪異變、公開。
- 「下一步建議」補一句：0.36.000 之後還沒在 Discord 上實際玩過，雲端上線前最好先玩一輪。
- 只改文件。全部測試 11,134 項通過。不上 `online`。

## 1.00.008 — 2026-11-24：`online` 改成只在修 bug / 新活動時更新 (統整)
- **使用者**：「我的理想是 online 分支是穩定運行的版本，所以要盡可能不要一直 git，等修 bug 或是新活動再推」。
- 寫進 `CLAUDE.md` 紅線 3、`docs/handbook/workflow.md` 第 3、6 節、`docs/dev/deploy.md`：
  - 平常照常推 `main`，**不要每次推完就同步 `online`**。
  - 只有修 bug、新活動 (或新卡池) 要開放，而且使用者說可以，才 `python deploy/handoff.py deploy`。
  - 上線前要跑完全部測試，再用 `SHOW_UNRELEASED=0` 跑一次 botcli；中間會一起帶上去的 commit 先列給使用者看。
- `TODO.md` 第 0 節記下 `online` 目前的版本 (1.00.007)，之後每次上線都要更新。
- `docs/dev/deploy.md` 改掉一句舊說明：`push-env` 從 1.00.000 起會自動濾掉 `SHOW_UNRELEASED`，不用手動拿掉。
- 只改文件。全部測試 11,134 項通過。**這一版不上 `online`**。

## 1.00.007 — 2026-11-24：拆檔後補上漏改的文件 (統整)
- `docs/dev/database.md`：開頭加「入口 ➔ 實作在哪裡」一段 (`Database/users/` 四個檔、`Database/economy/` 六個檔各放什麼)，各小節補上函式 / 資料表實際所在的子模組 (逐一對照程式確認)；原本的內容沒刪沒改。
- `ARCHITECTURE.md`：`RARITY_ORDER` 改寫成定義在 `Cogs/load-gacha/logic/rules.py` (入口 `gacha.py` 也拿得到)；`SCHEMA_STATEMENTS` 補上實際在 `Database/users/schema.py`。
- `docs/gameplay/ura.md`：`box_rows()` 改成在 `Cogs/load-ura/views/common.py`；`docs/gameplay/cogs.md`：`LUCKY_WITHIN` / `roll_pool_cards` 補上定義在 `logic/rules.py`。
- 只改文件，沒動程式；全部測試照舊通過。

## 1.00.006 — 2026-11-24：拆檔收尾：只重載同資料夾別的 Cog 時不動拆出去的規則 / 畫面 (統整)
- 檢查員發現拆檔後唯一的行為差異：`reload Admin-gacha` 會把同資料夾的 `logic/`、`views/` 重新執行，入口 `gacha.py` 卻不會 ➔ 入口手上是舊的類別、子模組是新的 (新舊混用)。
- `Utils/reloader.py` 加 `VIEW_OWNER`：`logic/`、`views/` 只跟著擁有它們的入口 (`gacha`、`ura`) 重載；重載同資料夾別的 Cog 時只重載 `Components/`，跟拆開前一樣。`test_console` 加 1 項。
- `README.md` 的專案結構補上 `load-market`、`load-ura`、`Database/users/`、`economy/`、`ura/`。
- 拆檔總結 (1.00.001～1.00.005)：4 個大檔案從 1,442～1,730 行變成入口 44～414 行；搬過去的程式跟原本逐一比對相同 (只有兩個路徑常數與一行函式內匯入是必要調整)；舊的 import 全部照舊能用。全部測試 11,134 項通過。
- 還超過 700 行的：`Database/ura/run.py` 1,089、`ura_components.py` 893、`title_data.py` 841 (大部分是稱號資料)、`shrine.py` 824、`ura/combat.py` 738；`tools/card_art/layered/hd_card.py` 1,849 (角色卡面設定，TH07 卡面開工前再拆成一角色一檔)。

## 1.00.005 — 2026-11-24：拆大檔案後的獨立檢查、補上沒跟到的文件 (統整)
- **檢查 1.00.001～004 (程式一行沒改)**：四個原始大檔每個頂層函式 / 類別 / 常數的語法樹跟拆開前逐一比對，只有三處不同，都是搬位置必要的：`Database/users/schema.py` 的 `DB_DIR` 與 `Cogs/load-gacha/logic/rules.py` 的 `BASE_DIR` 多往上一層 (值照舊)、`CardActionConfirmView.view_inventory` 多一行函式內匯入 (兩個畫面檔互相要對方)。原檔 import 區以外的每一行都還在，只有兩行說明文字跟著改寫 (經濟入口說明的「改這裡的常數」、`DB_DIR` 上面那行註解)。
- **相容**：原始檔的每個頂層名字 (含底線開頭的與 import 進來的，共 148 / 99 / 45 / 116 個) 從舊入口都拿得到，而且跟子模組是同一個物件；測試裡 7 種對入口賦值的寫法 (`DB_PATH`、`STARTING_MONEY`、`get_user_cards`、`get_rules`、`load_events`、`GUEST_SPAWN`、`_select`) 實際跑過都會傳到子模組。原始檔沒有 `global`，也沒有工具用路徑讀這四個檔。
- **重載**：真的建一個 bot 跑 `reload_all` / `reload_one`：20 個子模組 (加兩個套件的 `__init__`) 都會重載、子模組先入口後、重載後所有函式 / 類別都是新物件，入口、子模組、執行中的 Cog 互相對得上，`DB_PATH` 留在沙盒。照 `Main.py` 的方式載入是 19 個模組，`views/`、`logic/` 沒有被當成 Cog (`SHOW_UNRELEASED` 開 / 關都一樣)。
- ⚠️ **留給之後決定**：只重載 `Admin-gacha` 時，同資料夾的 `logic/`、`views/` 會跟著重載但入口 `gacha.py` 不會 ➔ 入口手上是舊的類別與舊的 `GACHA_POOL` (拆開前這個動作不會動到 gacha 的程式)。指令照常能用；要完全換新就重載 `gacha` 或全部重載。
- **文件**：`docs/dev/testing.md` 的測試總數改成 11,133；`TODO.md`、`docs/gameplay/cogs.md` 補上拆開後的位置；`ARCHITECTURE.md`「View 之間只能單向引用」補上函式內匯入那個例外。
- **測試**：`python tests/run_all.py` 11133 項全過；沒設 `SHOW_UNRELEASED` 的環境單跑 `tests/test_unreleased.py` 59 項全過。

## 1.00.004 — 2026-11-24：抽卡 Cog 拆成 `Cogs/load-gacha/logic/` (規則) + `views/` (畫面) (統整)
- **只搬位置、不改行為**：`Cogs/load-gacha/gacha.py` (1730 行) 只留 `GachaCardSys` 指令與 `setup` (414 行)。規則拆到 `logic/`：`rules.py` (卡池資料 `GACHA_POOL` / `THUMBNAILS`、⛩️ 祈願規則、⚗️ 合成 / 🔮 融合規則、📊 機率表的資料計算 `resolve_pool` / `rate_sheet_data` / `open_note`)、`detail.py` (🔍 `card_detail_info`)；畫面拆到 `views/`：`synthesis.py` (`CardActionConfirmView`、`SynthesisPickerView`、`find_synthesis_groups`)、`inventory.py` (`InventoryView`、`AlbumView`、`send_character_page`、疊卡 / 收集進度小工具)、`result.py` (`GachaResultView`、`send_rate_sheet`、`EventPoolPickerView`、`GachaHistoryView`)。
- **`gacha.py` 當入口**：跟 `ura.py` 同一套 (`_PARTS` + `_EntryModule`)，原本的 import 整段留著、再把每個子模組的名字全部轉出來 ➔ `Admin-gacha.py`、市場、教學書、19 個用 `importlib.import_module("Cogs.load-gacha.gacha")` 的檔案一行都不用改。拆之前先把模組的 118 個名字與常數值存下來，拆完比對：一個都沒少、值都一樣 (`BASE_DIR` 在 `logic/rules.py` 多退一層，值照舊是 `Cogs/load-gacha`)。
- ⚠️ **改入口屬性**：grep 過 Cogs / Database / Utils / tools / tests / deploy，沒有人直接對 gacha 模組賦值；測試改的是 `gacha.econ.get_rules` (改到的是經濟模組本身) 和 `random.choices` (全域的 random)，拆開後照舊生效。入口的 `__setattr__` 還是會一起改到有這個名字的子模組 (保險)，`test_console.py` 用 `gacha.DRAW_COST = 7 ➔ draw_cost(10) == 70` 驗證。
- ⚠️ **踩到的坑**：卡冊要開合成選卡 (`InventoryView` ➔ `SynthesisPickerView`)，合成結果又要開卡冊 (`CardActionConfirmView.view_inventory` ➔ `InventoryView`)，兩個檔互相要對方 ➔ 匯入方向定成 synthesis ➔ inventory ➔ result，`view_inventory` 裡多一行函式內的 `from .inventory import …` (唯一動到函式內容的地方)。`GACHA_POOL`、`THUMBNAILS`、`RARITY_ORDER` 只在 `rules.py` 定義一次，其他子模組都從那裡匯入 (同一個物件)。
- **`/admin-sys reload`**：`Utils/reloader.py` 的單一重載與全部重載都加上 `Cogs.*.logic.*`；`VIEW_ORDER` 列出 `Cogs.load-gacha.logic` (`rules`、`detail`) 與 `Cogs.load-gacha.views` (`synthesis`、`inventory`、`result`)，順序是 Components ➔ logic ➔ views ➔ 入口 (`reload_extension`)，所以「改了 Characters/ 之後 reload 抽卡模組會重讀卡池」照舊。只重載 `Admin-gacha` 時同資料夾的 logic / views 也會跟著重載、但入口 `gacha.py` 不會 (要換新就重載 gacha 或全部重載)。
- **測試**：`python tests/run_all.py` 11133 項全過 (`test_console.py` +14：順序、資料夾裡每個檔都有列、`reload all` / 單一重載後入口與子模組一致、入口賦值會傳到子模組)；botcli 走過 `/card gacha` 十連 ➔ 繼續十連 ➔ 📊 機率表 ➔ 🎒 查看卡庫、活動限定卡池、`/card inventory` ➔ 一疊 ➔ 單卡詳情 ➔ 📖 角色圖鑑 ➔ 🔒 放進收藏冊、`/card album`、`/card synthesis` 手動 (確認 ➔ 繼續合成 / 查看卡庫) 與 ⚡ 自動合成全部、`/card fusion` (確認 ➔ 查看卡庫)、`/admin-gacha give` / `view`、`/card history` ➔ 機率表、`/card help`，錯誤 0 個。

## 1.00.003 — 2026-11-24：裏世界 Cog 的畫面拆到 `Cogs/load-ura/views/` (統整)
- **只搬位置、不改行為**：`Cogs/load-ura/ura.py` (1442 行) 只留 `UraCog` 指令與 `setup` (163 行)；畫面拆到 `views/`：`common.py` (逾時 / 提示文字 / 每頁幾個、`_btn` / `_select` / `box_rows` / `_opt`)、`run.py` (`RunView` 進行中的一局)、`setup.py` (`PartyPickerView`、`PocketModal`、`LoadoutView`)、`shop_storage.py` (`ShopView`、`StorageView`)、`bestiary.py` (`BestiaryView`)。用腳本照行號從 git 裡的原檔切，切完比對過：原檔第 25 行以後每一行程式與註解都還在、順序一樣，各檔只多了開頭的說明與自己用到的 import。**沒有循環匯入**：`common` ➔ `run` ➔ `setup` (整裝按出發會開 `RunView`)，`shop_storage`、`bestiary` 只用 `common`；`RunView` 要用 Cog (`track` / `forget` / `announce`) 是建構子傳進來的 `self.cog`，views 不 import `ura.py`。
- **`ura.py` 當入口**：跟 `User_DB_Manager.py` 同一套 (`_PARTS` + `_EntryModule`)，把每個子模組的名字全部轉出來，原本的 import 也留著 ➔ `tests/test_ura_ui.py` (`cogmod.RunView` / `LoadoutView` / `B` / `load_thumbnails`…) 和教學書 (`importlib.import_module("Cogs.load-ura.ura").VIEW_TIMEOUT` / `STORAGE_PER_PAGE`) 一行都不用改。
- ⚠️ **改入口屬性**：全專案對這個模組賦值的只有 `tests/test_ura_ui.py` 的 `cogmod._select = 會記錄的版本` (檢查沒有選單被截成 25 個)。只 re-export 的話這個檢查會**默默失效** (測試照樣全過)，所以入口的 `__setattr__` 會一起改到有這個名字的子模組；測試在賦值後多一行 assert 確認 5 個子模組都換到了。
- ⚠️ **踩到的坑**：`views/setup.py` 在 `ura.py` 裡不能用 `setup` 這個名字匯入 (會蓋掉 Cog 的 `async def setup`，模組載不起來) ➔ 匯入時取別名 `_v_setup`。`views/` 是子資料夾，`Main.py` / botcli / `scan_extensions` 只掃第一層，不會被當成 Cog (botcli 還是 19 個模組)。
- **`/admin-sys reload`**：`reload_extension` 只重跑 `ura.py`，views 子模組還是舊的 ➔ `Utils/reloader.py` 的單一重載與全部重載都加上 `Cogs.*.views.*`；新的 `VIEW_ORDER` 讓它們排在全部 Components 後面、照依賴順序 (照字母排的話 `bestiary` 會比 `common` 先，拿到舊的小工具)。`test_console.py` +10 項 (順序、資料夾裡每個檔都有列、`reload all` / `reload ura` 後類別是新的而且入口 / 子模組 / 執行中的 Cog 互相對得上)。
- **測試**：`python tests/run_all.py` 11119 項全過；botcli 走過 `/ura explore` 選隊伍 ➔ 整裝 (挑道具、💾 儲存、⚡ 快速整裝、💰 帶賽錢) ➔ 出發 ➔ 選門 ➔ 普攻選目標打一回合 ➔ 📖 狀態表、背包、`resume` / `abandon` (確定放棄 ➔ 結算 + 公開訊息)、`/ura shop` 買東西、`/ura inventory` 換頁、`/ura bestiary` 換區 / 看一隻 / 回清單、`/ura status`，錯誤 0 個。文件：`docs/dev/structure.md`、`ARCHITECTURE.md` (Cog 太大時拆 `views/` 的寫法)。

## 1.00.002 — 2026-11-24：玩家資料庫資料層拆成 `Database/users/` 套件 (統整)
- **只搬位置、不改行為**：`Database/User_DB_Manager.py` (1620 行) 拆成 `Database/users/`：`schema.py` (🧱 資料表結構與初始化、`DB_PATH`、`connect`、`_ensure_user`)、`core.py` (👤 玩家資料、💰 貨幣經驗、📅 每日簽到、🎒 背包道具、🏆 排行榜與隱私、⚡ 體力)、`titles.py` (🏷️ 稱號、🖼️ 角色名片)、`cards.py` (🎴 抽卡：卡牌與統計、🛠️ 管理員卡冊操作)。
  - 用腳本照行號切：88 個函式 / 類別 / 常數的語法樹跟拆開前逐一相同 (只有下面的 `DB_DIR` 例外)，原檔每一行程式與註解都還在；各檔開頭只多了自己用到的 import。
  - 照原本的大標題切會循環匯入 (簽到 / 體力要記統計、稱號要讀玩家資料、體力要 `tw_day`)，所以大家都會用到的三小段放進 `core.py`：`TW` / `tw_day` (原本在抽卡那段)、📊 玩家統計與 🎪 活動任務計數 (原本夾在稱號那段)。依賴順序 schema ➔ core ➔ titles ➔ cards，沒有往回匯入。
- **舊檔名留著當入口**：跟 1.00.001 的 `Economy_DB_Manager.py` 同一套做法：入口把每個子模組的名字 (含底線開頭的、`json` / `aiosqlite` / `card_cache` 這類匯入進來的) 全部轉出來，引用它的 Cog、其他資料層、工具、測試一行都沒改。
- **改入口屬性照舊生效**：全專案對這個模組賦值的只有三種：`udm.DB_PATH = 沙盒` (32 個測試檔 + botcli；重載時 `Utils/reloader.py` 也會寫回去)、`udm.STARTING_MONEY = 1000` (4 個測試)、`udm.get_user_cards = fake` (`test_card_cache.py`)。入口的模組類別帶 `__setattr__`，賦值會一起改到 `schema.DB_PATH` 這類「本來就有這個名字」的子模組，`connect()` 讀到的就是沙盒路徑。
- ⚠️ **踩到的坑**：`DB_DIR = os.path.dirname(os.path.abspath(__file__))` 搬進 `Database/users/schema.py` 後會變成 `Database/users/` ➔ 正式環境會悄悄開一個空的 `Database/users/Users.db`，而測試與 botcli 全都會改 `DB_PATH`，所以完全測不出來。改成往上一層 (整個拆分唯一改到的一行程式)，新的 `test_users_split.py` 會查預設路徑還是 `Database/Users.db`。
- **`/admin-sys reload`**：`Utils/reloader.py` 原本只認 `Database.User_DB_Manager` 這個名字排最前面，子模組會掉到後面 ➔ 入口重載時轉出舊函式。`PACKAGE_ORDER` 加上 users 這一組，整組 (子模組照依賴順序、入口最後) 排在所有資料層之前。
- **測試**：新的 `test_users_split.py` 26 項 (預設路徑、入口轉出所有名字、改 `DB_PATH` / `STARTING_MONEY` / 函式會傳到子模組並真的被用到、還原)、`test_console.py` +11 (重載順序、子模組都有登記、全部重載後各檔拿到同一份新函式、`DB_PATH` 還在沙盒、資料庫照常能用)；`python tests/run_all.py` 共 11,108 項全過。botcli 走過 `/profile` (簽到、修改稱號)、`/daily`、神社 (回收、採集)、`/leaderboard`、`/card gacha` / `inventory` / `album` / `history`、`/admin-gacha give` / `view`、`/admin-user reset_daily`、`/trade`，以及 `/admin-sys reload` 全部重載後再簽到、抽卡，錯誤 0 個。

## 1.00.001 — 2026-11-24：經濟系統資料層拆成 `Database/economy/` 套件 (統整)
- **只搬位置、不改行為**：`Database/Economy_DB_Manager.py` (1523 行) 照原本的大標題拆成 `Database/economy/`：`common.py` (神社經營的數值常數、`_dt` / `modifier` / `economy_meta` 小工具)、`event_state.py` (🎪 活動狀態、`get_rules`、手續費倍率快取)、`shrine.py` (⛩️ 神社經營)、`gather.py` (🏮 打工、🗺️ 採集 / 🍳 料理 / 🏪 雜貨店 / 🍵 招待、🧺 快速採集)、`market_value.py` (💹 浮動市值)、`market.py` (♻️ 分解、🏪 市場、💸 轉帳)。依賴只有一個方向 (common ➔ event_state ➔ shrine ➔ gather；event_state ➔ market_value ➔ market)，沒有循環 import。
  - 用腳本照行號切：124 個函式 / 常數的語法樹跟拆開前逐一相同，原檔每一行程式與註解都還在；各檔開頭只多了自己用到的 import。
- **舊檔名留著當入口**：`Economy_DB_Manager.py` 把每個子模組的名字 (含 `_active_events` 這類底線開頭的、`load_events` / `apply_current_names` 這類匯入進來的) 全部轉出來，Cog、其他資料層、教學書的 `importlib.import_module("Database.Economy_DB_Manager")`、測試一行都不用改。
- **改入口屬性照舊生效**：測試會寫 `econ.get_rules = fake`、`econ.load_events = fake`、`econ.GUEST_SPAWN = […]` (共 12 處)；只是轉出名字的話改不到函式真正在用的那一份。入口把自己的模組類別換成帶 `__setattr__` 的子類別：對入口賦值時，「本來就有這個名字」的子模組一起改。新增子模組要加進入口的 `_PARTS`。
  - ⚠️ 踩到的坑：`importlib.reload(入口)` 會重設入口的 `__name__` / `__spec__` / `__file__`，一開始這些也被轉給子模組 ➔ 重載後子模組的名字全變成入口的。雙底線的名字現在不轉；`test_console.py` 有檢查。
- **`/admin-sys reload`**：原本照字母排，入口 (大寫 E) 會排在子模組前面、`gather` 也會排在 `shrine` 前面 ➔ 重載後拿到舊函式。`Utils/reloader.py` 新增 `PACKAGE_ORDER`：子模組照依賴順序先重載、入口最後，整組排在入口原本的位置 (還是在 Notify / Quest / Ura 之前)。
- **測試**：`test_economy.py` +16 (入口轉出所有名字、改常數 / 函式 / 匯入的名字會傳到子模組並真的被用到、還原、共用的手續費快取只有一份)、`test_console.py` +9 (重載順序、子模組都有登記、全部重載後各檔拿到的是同一份新函式)；`python tests/run_all.py` 共 11,071 項全過。botcli 走過神社主畫面 / 清掃 / 治退 / 回收、採集、打工、料理、快速採集、雜貨店、招待、市值、分解、上架、下架、市場購買、轉帳，錯誤 0 個。

## 1.00.000 — 2026-11-24：🎉 正式版：專案整理、文件分類成手冊、未公開卡池開關 (統整)
- **使用者**：整理各角色做的事與筆記做成手冊；不含 TH07 的版本同步到 `online`，版本 1.00.000；專案要有條有序、不要深度綁定 Claude。
- **文件分類**：`docs/` 分成 `handbook/` (工作手冊)、`gameplay/` (玩法規則)、`dev/` (開發)、`art/` (卡面)、`changelog/` (舊紀錄)，總目錄 `docs/README.md`；程式、測試、文件裡的引用 (33 個檔案) 都改成新路徑。
- **手冊**：
  - `docs/handbook/workflow.md`：溝通、先問再做、推送、版本號、分工 (統整 / 卡面 / 名片 / 玩法)、工作守則。
  - `docs/handbook/sessions.md`：每個角色做過什麼、踩過的坑、專案外 6 份筆記的去向、交接清單。
  - `docs/dev/structure.md` (專案結構，對照實際檔案更新)、`docs/dev/components-v2.md` (畫面寫法)。
- **`CLAUDE.md` 從 2 萬字縮成一頁**：只留繁體中文規則、5 條紅線、文件樹；其他都在手冊。文件裡的暫存路徑、對話代號、專屬工具名稱都拿掉，稱呼改成角色名。
- **CHANGELOG 存檔**：這份只留 0.39 起，更早的照第二段版本號搬到 `docs/changelog/` (18 份)；切前切後版本標題與內容逐字相同。
- **未公開卡池開關**：`Utils/gacha_pools.py` 完整定義改叫 `ALL_GACHA_POOLS`，`th07` 標 `"released": False`；`.env` 的 `SHOW_UNRELEASED` 沒開時妖妖夢整個不存在 (卡池、圖鑑、稱號、名片、裏世界、「幻想鄉緣起」的判定)。測試、botcli、`tools/ura_roster.py`、模擬工具預設打開；新增 `tests/test_unreleased.py` (59 項，關 / 開各跑一次)。之後要公開只要刪掉那個 `released`。
  - 這樣 `online` 跟 main 永遠是同一份程式，不用另外維護一份刪掉 TH07 的版本。
  - `deploy/handoff.py push-env` 上傳 `.env` 時自動濾掉 `SHOW_UNRELEASED`，開發旗標不會跑到正式機器人。⚠️ `take` 之後在本機用正式 Token 跑時，要先把 `.env` 的這一行拿掉。
- **清掉的東西 (使用者同意)**：根目錄 `JSON.json`、`override.txt`、`requirements.compiled`；已合併的分支 `ura-skill-desc`、`claude/gacha-rates-a49710` 與它的 worktree；`.gitignore` 兩行過時設定。TH07 模擬腳本收進 `tools/ura_sim/th07/`。
- 全部測試 11,046 項通過。下一階段：拆 4 個大檔案，先列拆法給使用者看。

## 0.40.001 — 2026-11-24：fix：圖鑑「卡牌階級」下面的卡池狀態看活動有沒有開 (筆電，玩法 session)
- 統整 session 用 botcli 看幽幽子的角色頁時發現 (使用者同意小修)：`build_character_container` 只看 `gacha.enabled`，妖妖夢 (`th07`，event_only、現在沒有活動) 也寫「🎴 可在 `/card gacha` 祈願中獲得」，其實抽不到。
- 新的 `character_components.pool_state_text(char, folder, rules)`：一般卡池 (舊作) 照舊；event_only 卡池開著 ➔「🎪 紅霧異變期間開放：`/card gacha` 選「🎪 活動限定卡池」」(活動名稱從 `rules["gacha_event_pools"]` 的 `events` 來，好幾個活動開同一個卡池會全部列出)；沒開 ➔「🎪 只在活動期間開放 (目前沒有開)」；讀不到活動規則 ➔「🎪 只在活動期間開放：…」；沒開抽卡 / 不在任何卡池 ➔「🚫 目前不在卡池中」。
- `/character` 開圖鑑時讀一次活動規則 (`econ.get_rules()`，讀失敗就當作不知道)；卡冊單卡的「📖 角色圖鑑」(`gacha.send_character_page`) 也一樣，兩邊都傳角色所在的資料夾 (決定卡池)。
- 測試：`test_character` 加 9 項 (舊作、紅魔鄉開著、紅魔鄉沒開、妖妖夢沒開、讀不到規則、不在卡池；`/character` 畫面的舊作 / 紅魔鄉 / 妖妖夢)，`test_card_detail` 的 📖 角色圖鑑頁也檢查這一行。

## 0.40.000 — 2026-11-24：🌸 TH07 妖妖夢 11 位角色、妖妖夢卡池、裏世界符卡與三個新機制 (筆電，玩法 session)
- 統整 session 派工 (TH07 第二件)；定案資料在 `docs/new-characters.md` 第 5 節。數值表 (含 emoji、圖鑑簡介、模擬結果) 使用者 2026-11-24「都好」，兩題照建議改。
- **角色檔** `Characters/TH07/` 11 個：莉莉霍瓦特 🌷、蕾蒂 ☃️、橙 🐈、愛麗絲·瑪格特羅依德 🪆 (`alice_th07`，新角色)、露娜薩 🎻、梅露蘭 🎺、莉莉卡 🎹、魂魄妖夢 ✂️、西行寺幽幽子 🦋、八雲藍 🦊、八雲紫 ☂️。圖鑑稱號 = 妖妖夢的官方稱號 (最低階卡牌稱號)，種族 / 能力 / 簡介照萌娘百科 (橙怕水、紫冬眠、莉莉卡「現實中不存在的幻想之音」用內建瀏覽器對過原文)。
- **卡池** `Utils/gacha_pools.py` 加「🌸 妖妖夢卡池」`th07` (`event_only`，春雪異變才開，活動之後再設計)；分類 `Utils/character_data.py` 加 `TH07` (🌸 東方妖妖夢 (TH07) / Perfect Cherry Blossom)。卡池和角色檔一起加，「幻想鄉緣起」不會拿不到。
- **稱號** (`Database/title_data.py`，使用者「都好」)：卡池收集 `pool_th07_chars` SR「幽明結界的越境者」、`pool_th07_cards` UR「白玉樓賞花會的上賓」；歐氣 `LUCK_POOL_TEXT["th07"]` SSR「白玉樓的幸運兒」、UR「櫻吹雪裡的閃光」、LR「機率境界的操縱者」。推角稱號自動多 11 個。稱號分組 25 ➔ 27 組，分組選單會翻頁 (共用選單本來就支援)。
- **裏世界** (`Database/ura/`)：
  - 職業：攻擊手 妖夢 / 幽幽子 / 藍、守護者 蕾蒂 / 愛麗絲、輔助 莉莉 / 梅露蘭、斥候 橙 / 露娜薩、嚮導 莉莉卡 / 紫；`base_stats` 都在職業數值 ±10% 內。
  - 11 招符卡 (`spells.json`)。新狀態 🎎 人偶替身 `doll_guard` (受到的傷害 −value)、🌸 春之祝福 `spring_blessing` (莉莉的 ATK +10%；另開一個是因為同名狀態會被後放的蓋掉，梅露蘭 +30% 會被蓋成 +10%)。
  - 新機制：👻 **半靈追擊** (`damage` 的 `pursuit`：打倒目標 ➔ 再打另一隻 ATK × 1.0，沒有別隻不打)；🦋 **死蝶給敵人用** (`dot_max_hp_pct` 的 `boss_mult: 0.5`，BOSS 每回合 2.5%；跟我方一樣最多扣到剩 1 HP)；🎻 **騷靈合奏** (`rules.ENSEMBLES` + spells.json `ensemble`：三姊妹都在隊上而且活著 ➔ 三檔不同的數字 × 1.2，莉莉卡固定的賽錢 × 1.2 不放大)。莉莉卡的賽錢 × 1.2 跟小惡魔 × 1.3 不疊、取高的 (本來的 `spell_money` max)。
  - 說明文字 (`describe.py`)：半靈追擊、合奏 (列出放大哪些數字)、固定下數的連打「連打 3 下」、人偶替身 / 春之祝福 / 死蝶的作用。`python tools/ura_roster.py` 重產 `docs/ura_roster.md` (35 位) 並同步角色檔的符卡說明。
- **跟第三輪原案不一樣的地方** (數值表給使用者看過)：
  - 藍 0.55 / 0.65 / 0.75 ➔ **0.6 / 0.7 / 0.8**：引擎的「4～6 下」是越多越少 (平均 4.67 下不是 5 下)，改完平均合計 2.8 / 3.27 / 3.73 ≈ 原本想要的數字；說明文字也只顯示到小數一位。
  - **坑：我方放的「2 回合」攻擊類增益只蓋到 1 次我方行動** (一回合只有一人能動，放符卡那回合已經用掉) ➔ 莉莉的春之祝福、露娜薩的 DEF 弱化改 **3 回合**；防守類 (嘲諷、減傷、ATK 弱化、疾風、死蝶) 照算敵方回合，不動。寫進 `docs/ura.md`。
  - 莉莉回血 10 / 13 / 16% ➔ **15 / 20 / 25%** (模擬：原案第 5 區 2%，雪與舞 30%；改完 23%)。
- **模擬** (`tools/ura_sim/spells.py` 自動玩家，重裝，每格 200 局；腳本與結果在統整的筆記資料夾 `th07-sim/`)：
  - 新角色大多落在同職業範圍裡：妖夢 SR 第 5 區 86% (魔理沙 82%)；UR 第 7 區 妖夢 80% / 幽幽子 86% / 藍 84% (芙蘭 72%、神綺 94%)；LR 第 6 區 幽幽子 72% / 藍 70% (神綺 84%)；守護者同一檔 蕾蒂 84%、愛麗絲 SSR 75% (美鈴 89%、夢子 68%)；斥候第 4 區 橙 100% / 露娜薩 98% (露米婭 94%)；嚮導 紫 UR 第 7 區 64% (靈夢 66%)。
  - 全體攻擊隊換主攻 第 5 區：幽幽子 SSR 65% / 藍 SSR 74% (琪露諾 38%、神綺 77%)；紫 22% (嚮導 ATK 低，不能當主攻)。
  - 冥界整局 第 7 區 (強隊)：妖夢 65% / 幽幽子 68% / 藍 70% (芙蘭 52%)；冥界照舊最難，這次沒動。
  - 騷靈三姊妹整隊很弱 (第 3 區 1%)，合奏救不起來，算收集向。
  - ⚠️ 自動玩家只在敵人 2 隻以上才放全體 / 連打招 (幽幽子、藍、紫、橙一局只放 2～6 次)，這類符卡的倍率模擬量不出來；改成「只剩一隻 BOSS 也放」反而更差 (B 點用完，補師沒得用)。
  - 坑：第一次跑模擬時同一個工作行程沿用了上一組的主題 / 數值修改 ➔ 改成每組一個新行程 (`max_tasks_per_child=1`) 重跑。
- 模擬工具 `tools/ura_sim/spells.py`：莉莉算全隊補師、嚮導的回常識度招 (莉莉卡每場都放賺錢) 會放、`--theme netherworld` 整局固定主題、`--aoe-solo`。
- 測試：寫死的 24 位改 35 位 (`test_ura_engine`、`test_pools`、`test_character`、`test_inventory`)，卡池清單加 th07 (`test_admin_gacha`、`test_pity`：/card history 的機率表選單照舊只列抽得到的)，`test_titles` 加妖妖夢的卡 (幻想鄉緣起要連妖妖夢也收齊) 和分組翻頁；`test_ura_engine` 新機制 (半靈追擊有 / 沒打倒 / 沒有別隻、死蝶 BOSS 減半 / 扣到剩 1、合奏三人活著才算 / 不放大賽錢、莉莉卡跟小惡魔取高、人偶替身減傷、莉莉 + 梅露蘭相加、3 回合 = 2 次我方行動)。
- 文件：`docs/new-characters.md` 第 5 節 (進度、最後的數字、模擬、建檔時發現的坑)、`docs/ura.md` (35 位職業表、TH07 符卡表、N 回合的規則)。

## 0.39.007 — 2026-11-24：TH07 裏世界職業與符卡定案 (統整)
- 第三輪 grill，使用者回「都好」，全部照建議。寫進 `docs/new-characters.md` 第 5 節：
  - 11 位的職業：攻擊手 3、守護者 2、輔助 2、斥候 2、嚮導 2。
  - 每位的符卡名稱、效果〔低・中・高〕、B 點 / 冷卻。
- 三個新機制要做：
  - 妖夢打倒敵人時半靈追擊。
  - 死蝶也能給敵人用，對 BOSS 扣的量減半。
  - 騷靈三姊妹三位同隊時，符卡效果 × 1.2。
- 莉莉卡讓這場戰鬥的賽錢 × 1.2，跟小惡魔的 × 1.3 不疊加，同一場取高的。
- 數值都是暫定。遊戲設計跑模擬之後，數值表給使用者看過才建檔推送。卡池收集 / 歐氣稱號也要在推送前定好。
- `TODO.md` 第 3 節更新進度。

## 0.39.006 — 2026-11-24：新文件 docs/new-characters.md (加一代角色照這份做)、TH07 卡牌稱號定案 (統整)
- **使用者**：「做的時候順便紀錄，下次不用每次都找程式碼跟資料庫」。
- **新增 `docs/new-characters.md`**：
  - 流程與分工：哪幾步要 grill、哪個 session 做什麼。
  - 要改的檔案：用假角色跑全部測試查的，每個檔案寫了沒改會怎樣。也列了不用改的地方，以及兩個坑：空卡池讓全收集拿不到、活動的 `rarity_weights` 會套到所有卡池。
  - 慣例：名字照萌娘百科、id、卡池、階級範圍比例。卡牌稱號是低 = 官方、中 = 其他作品、高 = 符卡或能力，9 字以內。
  - 查萌娘百科的方法。
  - TH07 11 位的資料：id 建議、關卡、種族、能力、各作品的官方稱號、33 張卡牌稱號。
- **TH07 第二輪定案**：33 張卡牌稱號 (使用者 2026-11-24)。愛麗絲的名字照萌娘百科是「瑪格特羅依德」，第一輪寫成「洛依德」，已更正。
- `CLAUDE.md` 文件樹加一列；`TODO.md` 第 3 節改成指向新文件，進度打勾。
- 順手修文件裡過時的地方：`README.md` 的 `GACHA_POOLS` 位置改成 `Utils/gacha_pools.py`，`docs/database.md` 的角色檔格式補上 `ura_class`、`base_stats` 不再是 0。

## 0.39.005 — 2026-11-24：🎪 活動限定卡池可以同時開好幾個 (筆電，玩法 session)
- TH07 派工第一件 (統整 session 轉達，使用者「都好」)：之後的春雪異變會開妖妖夢卡池，但紅霧異變不限時一直開著；原本 `game_rules` 只有一個 `gacha_event_pool`，後面的活動會蓋掉前面的 ➔ 兩個活動一起開時紅魔鄉卡池抽不到。
- `events.game_rules` 的 `gacha_event_pool` (單一) ➔ **`gacha_event_pools` `{卡池 key: 卡池}`**，每個進行中、有寫 `gacha.pool` 的活動各一個。卡池內容抽成 `events.event_pool(ev)` (game_rules、任務文字、`/admin-event` 共用)，多一個 `events` 欄位 = 開這個卡池的活動；兩個活動 `from` 同一個卡池 ➔ 只開一個，兩個活動都列進去。舊欄位整個拿掉 (不留相容)，讀它的地方全部改。
- 抽卡 (`gacha.py`)：`event_pools(rules)` 讀卡池；`resolve_pool("event")` 剛好一個 ➔ 那個，一個都沒有或好幾個 ➔ None。`execute_gacha` 選「🎪 活動限定卡池」時：一個 ➔ 直接抽 (跟以前一樣)；**好幾個 ➔ 先跳 `EventPoolPickerView` 選單** (卡池名稱 + 說明、價格，只有祈願的人能選，選了才扣錢；連點擋掉、賽錢不足選單留著可以再選、180 秒逾時換成提示)；`execute_gacha` 改成回傳有沒有抽 (選單用來判斷要不要停)。
- 結果畫面的「繼續祈願」改記**實際的卡池 key** (`th06` / `event_<id>`，原本記 `"event"`)：好幾個卡池時不用每次重選，活動結束了就抽不到 (不會跳到別的活動卡池、不扣錢)。舊畫面記著 `"event"` 的按鈕遇到好幾個卡池會跳選單。📊 機率表收到 `"event"` 又有好幾個卡池 ➔ 提示用 `/card history` 選。
- `/card history` 列出全部進行中的活動卡池 (機率表選單也是)；教學書抽卡章「🟢 現在的活動限定卡池」列全部，多一行說明「好幾個活動同時進行時先跳選單問要抽哪個，保底和任務各算各的」。
- 活動任務：`draw_gacha(quest_events=…)`，`gacha_event_pool` 只記給**開這個卡池的活動**；`from` 開的一般卡池 (紅魔鄉) 現在也算那個活動的 `gacha_event_pool` (原本只算 `event_<id>`，任務文字還會提示「還沒有活動限定卡池」)。任務文字改成「在「<卡池名>」祈願 N 抽」。`gacha_pool:<卡池>` 照舊記給全部進行中的活動。
- `/admin-event`：`pool_close_text()` 統一「卡池也會跟著關」的提示，`characters` 卡池也會提 (原本只提 `from`)；別的還在進行 (而且不會結束) 的活動也開同一個卡池時不提。`/admin-event end` 讀當下規則算出這種卡池。
- 文件：`events.game_rules` 說明表、`Events/README.md` (卡池兩行、任務 `gacha_event_pool`)、`docs/cogs.md` 補一條。
- 測試：新的 `tests/test_event_pools_multi.py` (34 項：兩個假活動同時進行 (一個 `from: th06`、一個 `characters`，只在測試裡換掉 `load_events`，不放進 `Events/`) ➔ 跳選單不扣錢、別人選不了、連點只抽一次、兩個卡池都抽得到、保底各記各的、任務各算各的、賽錢不足、逾時、舊按鈕、機率表、history、教學書、`/admin-event` 提示；只剩一個活動 ➔ 直接抽、結束的卡池按繼續祈願抽不到也不扣錢)。改 `test_event_slots` (兩個活動都開、同一個 `from` 只開一個)、`test_pools`、`test_pity`、`test_event_schedule`、`test_event_quests` (紅霧異變的 `gacha_event_pool` 任務文字) 跟著新欄位。
- 還沒處理 (回報統整)：`gacha.rate_up` / `rarity_weights` 還是所有進行中的活動合在一起套用到每個卡池 (春雪異變的機率調整也會影響紅魔鄉卡池)。

## 0.39.004 — 2026-11-24：TODO.md 記下 TH07 妖妖夢第一輪定案 (統整)
- `TODO.md` 第 3 節：妖妖夢卡池只在活動期間開放、活動卡池要能同時開好幾個 (派給遊戲設計 session)、做的順序 (角色檔 ➔ 卡面 / 名片 ➔ 春雪異變)、11 位名單 (騷靈三姊妹 3 張、愛麗絲另開 `alice_th07`)、33 張卡的階級範圍、還沒定的項目，以及加一代角色要動的地方。
- **怎麼查到要動哪裡**：在統整 worktree 放一位假角色 + 妖妖夢卡池跑全部測試，壞掉的是裏世界符卡 (單卡詳情、裏世界引擎直接 KeyError)、卡池稱號、寫死的 24 位角色；查完已還原。另外發現**空卡池**會讓「幻想鄉緣起」(所有卡池全收集) 永遠拿不到，所以卡池要跟角色檔一起加。
- 第 0 節「下一步建議」的 TH07 改成進行中。

## 0.39.003 — 2026-11-24：docs：TODO.md 進度更新到 0.39.002 (筆電，統整 session)
- `TODO.md` 第 0 節進度更新到 0.39.002：抽卡 (自動合成、單卡詳情)、前期經濟定案 (起步 5 萬、🏮 人里打工、裏世界 BOSS 報酬照區域縮放方案 B、目標「第 1 天出征、第 2～3 天第一張 UR」)、裏世界 0.37.006～0.37.008 的調整、哪些還沒在正式機器人上試過；下一步建議第 1 項改成實機試玩新玩家流程。
- 0.1 玩法表補 `/shrine job`、自動合成、`/ura bestiary`、教學書；0.2 賽錢來源補起步金 5 萬、人里打工、裏世界 (BOSS 縮放)、裏世界商店花費、一般玩家一天的收入。
- 坑：統整 session 的 worktree 放在 Temp 資料夾，關機重開後被系統清掉 1,001 個檔案 (大多是圖片)。都是 git 追蹤的檔案、沒有未推的內容，`git checkout -- .` 還原。

## 0.39.002 — 2026-11-23：👹 裏世界 BOSS 報酬照區域縮放 (第 1 區少、越深越多) (筆電，玩法 session)
- 前期經濟調整第 2、3 題：模擬幾組倍率給使用者選，使用者「全部照建議」= 方案 B、前期目標改成「第 1 天就能出征、第 2～3 天抽到第一張 UR」、這次只動 BOSS (一般戰鬥、寶箱不動)。
- 模擬 (`week_sim.py`，一般玩家：起步 50,000、神社一天 2 次、簽到、人里打工 2 萬、裏世界第 1 區 3 局、有錢就抽)：
  - BOSS 一隻平均 (賽錢 + 寶物賣價) 第 1 / 3 / 5 / 8 區：現狀 2.8 萬 / 3.0 萬 / 3.1 萬 / 3.4 萬 ➔ B 0.9 萬 / 2.1 萬 / 3.1 萬 / 4.1 萬；第 1 區一整局中位約 4.1 萬 ➔ 2.2 萬。
  - **神社才是主要收入** (一天 2 次 9～15 萬)：不管 BOSS 怎麼調，第一張 UR 都在第 2～3 天；神社砍到一天 2 萬、最重的方案也要第 5 天 ➔ 「一週」只靠 BOSS 達不到，使用者同意改目標。第 1 天就能出征約 9 成。
- `rules.BOSS_MONEY_SCALE = (0.3, 0.175)`：區域 BOSS 賽錢 × (0.3 + 0.175 × (區 − 1)) ➔ 第 1 區 3,000～4,500、第 5 區 10,000～15,000 (原本)、第 9 區 17,000～25,500，之後照樣變多。`rules.BOSS_TREASURES_EARLY`：寶物第 1 區 1～2 個、第 2 區 2～3、第 3 區 2～4，第 4 區起照原本 3～5。`run.foe_loot` 用 `rules.boss_money_mult` / `boss_treasure_range`；🎪 活動 BOSS、寶箱怪不縮放。
- 教學書裏世界那本「🎒 背包與戰利品」的 BOSS 那行改成逐區列出 (從常數算)；`tests/test_guide.py ura` 過。`docs/ura.md` 補一段 (含模擬結論和新目標)。
- 測試：`test_ura_engine.py` 第 1 / 3 / 5 / 9 區 BOSS 各掉 300 次，賽錢都在範圍裡、寶物個數最少 / 最多剛好是範圍兩端、法具一定 1 個；活動 BOSS 照舊 10,000～15,000。

---

## 0.39.001 — 2026-11-23：🏮 人里打工、新手起步 50,000 (筆電，玩法 session)
- 統整 session 跟使用者 grill 定案 (人里打工「照修正版」、前期經濟第 1 題「都好」)。裏世界 BOSS 報酬照區域縮放還在等使用者選數值，這次沒動。
- 🏮 **人里打工** (`/shrine job`，神社主畫面「🗺️ 採集」旁邊多一顆「🏮 人里打工」)：花 `JOB_STAMINA = 100` 體力 ➔ `JOB_REWARD = 10,000` 賽錢 (固定，不吃神社效率)，**每天最多 `JOB_DAILY_LIMIT = 2` 次** (台灣時間 00:00 重置，跟體力道具同一套 `tw_day`)。
  - 資料層 `Economy_DB_Manager.do_job`：一個交易 (`BEGIN IMMEDIATE`) 結算體力 ➔ 檢查今天次數和體力 ➔ 扣體力、加錢、次數 +1、`player_stats` 記 `job`；失敗什麼都不改 (reason `daily_limit` / `stamina`)。users 新欄位 `job_day` / `job_used` (init_db 自動補)。
  - 活動倍率預留位 `modifiers.job_reward` (`events.MODIFIER_KEYS`、`shrine_components.MODIFIER_NAMES`「人里打工的工錢」)。
  - 畫面 (mode `job`，`build_job_container`)：體力、今天還能打幾次；按鈕「🏮 花 100 體力 ➔ 10,000 賽錢 (今天還能 N 次)」，打完或體力不夠反灰並寫原因；「⚡ 恢復體力」(共用 `Utils/stamina_modal.py`)、「🏠 返回神社」。
  - 教學書神社那本「🧺 採集與體力」補一段 (數字從常數讀)，`/shrine job` 寫進那章的 commands；`docs/cogs.md` 補一條。
- 💰 **新玩家起步 1,000 ➔ 50,000** (`User_DB_Manager.STARTING_MONEY`，10 抽)：`_ensure_user` 建立玩家時直接寫入 (舊的 Users.db 欄位預設還是 1000，SQLite 改不了欄位預設)；已經有資料的玩家不補。
- 測試：新的 `tests/test_job.py` (體力剛好 100 / 99、第 3 次被擋、台灣時間 23:59 ➔ 00:00 換日、活動倍率、一起送 3 次只成功 2 次、體力只夠 1 次時一起送 2 次只成功 1 次、從滿的掉下來開始計時、神社畫面按鈕 / 反灰 / 原因、`/shrine job`)。`test_economy.py` 查新玩家 50,000 (舊資料表預設 1000 也一樣)；原本照起步 1,000 算的測試改用 `udm.STARTING_MONEY` 或在測試裡設回 1,000 (`test_pity` / `test_v2` / `test_leaderboard`)；`test_help.py` 神社子指令 6 ➔ 7。

---
## 0.39.000 — 2026-11-23：🔍 單卡詳情改版 (角色資料、這張卡的實力、特殊能力、價值、狀態、📖 角色圖鑑) (筆電，抽卡 session)
- 統整 session 轉來，grill 5 題都照建議 (使用者回「都好」)。使用者原話：「看卡冊的詳細資料也要使用類似characters那樣的詳細資料 目前能看的只有這些」；舊版只有角色名稱、稀有度、專屬稱號、完整度品相、ID、獲得時間。
- **單卡詳情分段** (`gacha_components.build_card_detail_container(card, user_name, thumbnails, info)`)：
  - 卡片：角色、階級、這張卡的稱號、完整度品相。
  - 📜 角色資料：角色稱號、種族、能力、簡介 (讀 `Characters/`)。簡介超過 `DETAIL_DESC_MAX = 300` 字截斷，結尾寫「…完整介紹看📖 角色圖鑑」。
  - ⚔️ 這張卡的實力：HP / ATK / DEF、職業，用 `Database/ura/combat.make_member` 算，跟裏世界出征一模一樣；能不能出征看 `rules.MIN_COMPLETENESS`。
  - ✨ 這張卡的特殊能力：只寫這個階級那一檔 (I / II / III)。效果用 `describe.spell_text`，B 點和冷卻用出征時的值 (完整度 > 0.8 冷卻比平常短，會寫出來)。
  - 💹 價值：分解能拿多少 (`econ.card_value(市值, 完整度, 活動分解倍率)`，跟 `/market decompose` 一樣)。
  - 🗂️ 卡牌資訊：ID、取得時間、狀態。狀態是 🔒 收藏中 / 🌀 出征中 / ⚗️ 同角色同階級還有幾張能一起合成 / 🔮 完美卡幾張、能不能融合 其中一種。
- **📖 角色圖鑑按鈕**：另開一則 ephemeral 的 `/character` 角色頁 (`send_character_page()`)。用 `importlib` 在按的時候取 `character_components.build_character_container`，Cog 之間不互相 import；收集進度是按的人自己的。
- **三個地方一起換新版**：卡冊單卡、收藏冊單卡、管理員看別人卡冊。管理員那個本來就是同一個 `InventoryView`，看得到出征中的卡。
- 程式：`gacha.card_detail_info(card, owner_id)` 在選卡的 callback 裡先算好 (要讀市值和卡冊)，畫面 `build()` 照舊是同步的。SP 類型名稱 (⚔️ 傷害…) 跟角色頁同一份 `SP_TYPE_NAMES`。
- 文件：教學書抽卡那本第 2 章 (`guide/card.py` 的 `_album`) 的「🔍 單卡詳情」；`docs/cogs.md` 卡冊那段。
- 測試：新的 `tests/test_card_detail.py`。
  - 24 位角色 × 每個階級 × 5 種完整度全部畫一次 (含按鈕列 ≤ 40 元件、≤ 4000 字)；HP / ATK / DEF、能不能出征、B 點、冷卻、效果都跟 `make_member` 算的一樣。
  - 角色資料、只寫這一檔的特殊能力、價值、不能出征、簡介截斷。
  - 四種狀態 (出征中那張不算在可以一起合成的張數裡)。
  - 卡冊本人 / 管理員 / 收藏冊三個畫面的按鈕；📖 開出 ephemeral 角色頁、原本的畫面不變；找不到角色時的提示。
  - 標題保留「🎴 卡牌鑑定詳情：」、狀態保留「🔒 收藏中」的寫法 (`test_inventory.py` / `test_album.py` 照舊過)。全部測試 10,885 項過 (`python tests/run_all.py`)。
