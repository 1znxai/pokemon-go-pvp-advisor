"""Streamlit entry point for the Great League team advisor."""

from itertools import combinations
import json
from pathlib import Path

import streamlit as st

from recommender import TYPE_NAMES, recommend, unprotected_weaknesses

SNAPSHOT = Path(__file__).parent / "data" / "great_league.json"
SOURCE = "https://pvpoke.com/rankings/all/1500/overall/"


def type_labels(types):
    return "、".join(TYPE_NAMES[kind] for kind in types) or "無"


def move_lines(member):
    return f"{member['fast']} ／ {'、'.join(member['charged']) or '無'}"


def member_label(member):
    return f"#{member['rank']} {member['name']} · {type_labels(member['types'])}"


@st.cache_data
def example_teams(pokemon):
    teams = []
    for first, second in combinations(pokemon[:12], 2):
        if first["dex"] == second["dex"]:
            continue
        result = recommend([first, second], pokemon[:100])[0]
        team = [first, second, result.member]
        teams.append((len(result.remaining), sum(member["rank"] for member in team), team))
    teams.sort(key=lambda entry: entry[:2])

    examples = []
    used_species = set()
    for _, _, team in teams:
        dex_numbers = {member["dex"] for member in team}
        if not dex_numbers.intersection(used_species):
            examples.append(team)
            used_species.update(dex_numbers)
        if len(examples) == 3:
            break
    return examples


st.set_page_config(page_title="超級聯盟組隊助手", layout="wide")
snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
pokemon = snapshot["pokemon"]
by_id = {member["id"]: member for member in pokemon}

st.title("超級聯盟組隊助手")
st.caption(
    f"公開超級聯盟 · CP 1500 · {len(pokemon):,} 筆型態 · 資料擷取 {snapshot['date']} · "
    f"[PvPoke Overall]({SOURCE})"
)
rankings_tab, builder_tab, examples_tab = st.tabs(["排名與配招", "隊伍補強", "陣容範例"])

with rankings_tab:
    search_column, type_column = st.columns([2, 1])
    query = search_column.text_input("搜尋英文名稱或圖鑑編號").strip().casefold()
    selected_type = type_column.selectbox(
        "屬性", [None, *TYPE_NAMES],
        format_func=lambda kind: TYPE_NAMES[kind] if kind else "全部",
    )
    matches = [
        member for member in pokemon
        if (query in member["name"].casefold() or query == str(member["dex"]))
        and (selected_type is None or selected_type in member["types"])
    ]
    if matches:
        st.dataframe([
            {
                "排名": member["rank"], "寶可夢": member["name"],
                "屬性": type_labels(member["types"]), "模擬分數": member["score"],
                "普通招式": member["fast"], "蓄力招式": "、".join(member["charged"]),
            }
            for member in matches
        ], hide_index=True, use_container_width=True)
    else:
        st.info("沒有符合條件的寶可夢。")

with builder_tab:
    first_column, second_column = st.columns(2)
    first_id = first_column.selectbox(
        "第一位隊員", list(by_id), format_func=lambda key: member_label(by_id[key])
    )
    first = by_id[first_id]
    second_id = second_column.selectbox(
        "第二位隊員", [key for key in by_id if by_id[key]["dex"] != first["dex"]],
        format_func=lambda key: member_label(by_id[key]),
    )
    second = by_id[second_id]
    pair = [first, second]
    st.markdown(f"**兩位隊員的共同弱點**　{type_labels(unprotected_weaknesses(pair))}")
    candidate_limit = st.selectbox("候選範圍", [100, 250, len(pokemon)],
                                   format_func=lambda count: f"排名前 {count:,} 筆")
    results = recommend(pair, pokemon[:candidate_limit])[:10]
    st.dataframe([
        {
            "推薦隊員": item.member["name"], "聯盟排名": item.member["rank"],
            "屬性": type_labels(item.member["types"]),
            "補到的弱點": type_labels(item.covers),
            "三人共同弱點（無隊員抵抗）": type_labels(item.remaining),
            "建議配招": move_lines(item.member),
        }
        for item in results
    ], hide_index=True, use_container_width=True)
    st.caption("排序優先補足共同弱點，其次避免新共同弱點，最後看聯盟排名。屬性覆蓋用於選隊參考。")

with examples_tab:
    st.caption("從排名靠前的個體組合產生，優先選擇無人抵抗的共同弱點較少的陣容。")
    for number, team in enumerate(example_teams(pokemon), start=1):
        with st.expander(f"隊伍 {number} · " + " ／ ".join(member["name"] for member in team),
                         expanded=number == 1):
            st.markdown(f"**共同弱點（無隊員抵抗）**　{type_labels(unprotected_weaknesses(team))}")
            for member in team:
                st.markdown(f"**{member_label(member)}**　{move_lines(member)}")
