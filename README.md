# Pokémon GO 超級聯盟組隊助手

搜尋公開超級聯盟強度排名與配招，挑兩隻想用的寶可夢，再依屬性搭配找第三位隊員。

## 啟動

需要 Python 3.10 以上。下列範例適用於 macOS 和 Linux。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## 展示流程

1. 在「排名與配招」搜尋英文名稱或圖鑑編號，或用屬性篩選。
2. 在「隊伍補強」選擇兩個不同圖鑑編號的隊員，查看第三位候選與補強理由。
3. 打開「陣容範例」，比較三支依排名與屬性覆蓋產生的隊伍。

## 推薦方法

- 先找出兩位隊員都弱於的攻擊屬性。雙屬性的相性相乘，包含 Pokémon GO 的免疫折算。
- 候選必須與現有隊員的圖鑑編號不同。優先找能抵抗較多共同弱點的候選，其次找引入較少新共同弱點的候選，最後依原始排名排序。
- 「無隊員抵抗的共同弱點」指至少兩位隊員弱於該攻擊屬性，而且隊上沒有隊員抵抗它。
- 陣容範例從前 12 名尋找雙人組合，第三位從前 100 筆中挑選，再依未覆蓋的共同弱點數、隊員排名總和選出不重複的陣容。三位隊員的顯示順序僅供閱讀。
- 排名分數是 PvPoke 的模擬指標。隊伍推薦是本專題的屬性規則，尚未納入招式打點、盾牌、站位、個體 IV 或實戰勝率。

## 資料來源與更新

本專題隨附一份 2026-11-23 擷取的資料快照，包含 1,156 筆型態，可離線使用。來源為 [PvPoke 超級聯盟 Overall](https://pvpoke.com/rankings/all/1500/overall/) 與 [PvPoke 公開程式庫](https://github.com/pvpoke/pvpoke)。排序沿用來源資料順序。授權附於 [PvPoke-LICENSE.txt](data/PvPoke-LICENSE.txt)。

需要更新時執行 `python refresh_data.py`，工具會從同一 PvPoke Git ref 下載排名、寶可夢和招式資料。可加 `--ref <commit>` 採用指定版本。

Pokémon 與 Pokémon GO 為相關權利人所有。本專題為非官方的課程作品。
