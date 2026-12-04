# Pokémon GO Team Advisor

用繁體中文查聯盟排名與配招。指定想用的隊員、希望隊伍具備的屬性，或可能遇到的對手，工具會推薦三人隊並解釋屬性補位。

| 聯盟 | CP 限制 |
| --- | --- |
| 超級聯盟 | 1500 |
| 高級聯盟 | 2500 |
| 大師聯盟 | 無上限 |

## 啟動

需要 Python 3.10 以上。以下為 macOS 和 Linux 的安裝方式。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## 展示流程

1. 選擇聯盟，再搜尋「噴火龍」或 `Charizard` 查看排名和配招。
2. 在「組隊」選噴火龍，查看推薦隊伍和隊友怎麼互補。
3. 在「進階選項」選水、火或指定對手，觀察推薦結果如何改變。配招和備選隊伍可在結果下方展開。

## 推薦方法

- 每隊由三種不同的寶可夢組成。偏好屬性都必須出現在隊員身上，雙屬性可同時滿足兩項偏好。
- 候選包含聯盟排名前 36 筆，以及按偏好屬性或對手招式補進的候選。系統評估候選組合並顯示最多三組。
- 指定對手時，優先讓每位對手都有可使出剋制招式的隊員，再偏好同時不弱於對手建議配招的隊員。
- 隊伍排序考慮共同弱點、指定隊員的抗性補位、全隊弱點、聯盟排名和屬性覆蓋。共同弱點是指至少兩位隊員弱於該攻擊屬性，且隊上沒有人抵抗。雙屬性按 Pokémon GO 的倍率合計。
- 對手分析使用資料快照中的建議配招。評估只使用屬性相剋，適合篩選隊伍。實戰中的盾牌、能量、換人和個體 IV 都會影響結果。

## 資料來源與更新

- [PvPoke](https://github.com/pvpoke/pvpoke) 提供各聯盟的模擬排名、寶可夢屬性與配招。授權見 [PvPoke-LICENSE.txt](data/PvPoke-LICENSE.txt)。
- [PokeAPI](https://github.com/PokeAPI/pokeapi) 提供繁體中文物種與招式名稱。屬性變體會加上繁體中文屬性，例如「氣象球（火）」。型態後綴由本專題補上，英文名稱可用來核對。
- [data/leagues.json](data/leagues.json) 儲存資料版本日期、實際擷取日期與來源版本，應用程式可離線使用。PvPoke 使用 `10000` 作為大師聯盟的資料鍵，遊戲規則為 CP 無上限。
- 執行 `python refresh_data.py` 更新資料。可用 `--ref <commit>` 與 `--names-ref <commit>` 固定來源版本。若使用歷史版本，可再指定 `--as-of YYYY-MM-DD`。

Pokémon 與 Pokémon GO 為相關權利人所有。本專題為非官方的課程作品。
