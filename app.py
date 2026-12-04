"""Streamlit interface for the Pokémon GO PvP team advisor."""

from html import escape
import json
from pathlib import Path

import streamlit as st

from recommender import TYPE_NAMES, defense_step, matchup, suggest_teams, unprotected_weaknesses
from refresh_data import LEAGUES

SNAPSHOT = Path(__file__).parent / "data" / "leagues.json"
TYPE_COLORS = dict(zip(TYPE_NAMES, (
    "#a5a2a0", "#df806f", "#76a7cf", "#e1bd59", "#8cb992", "#9bc9cb",
    "#c08073", "#b995be", "#c5a581", "#a7b4d4", "#db92a9", "#a7b67b",
    "#b6a484", "#9d8db5", "#9589c8", "#8c8283", "#a0abb1", "#d8a7c1",
), strict=True))
PIXEL_MARK = (
    "..####..", ".######.", "########", "###aa###",
    "###aa###", "########", ".######.", "..####..",
)
RULES = {"1500": "CP 1500 以下", "2500": "CP 2500 以下", "10000": "CP 無上限"}


def type_labels(types):
    return "、".join(TYPE_NAMES[kind] for kind in types) or "無"


def member_label(member):
    return f"{member['name_zh']} · {member['name']} · #{member['rank']}"


def move_label(name):
    translation = snapshot["move_names_zh"].get(name)
    return f"{translation}（{name}）" if translation else name


def team_rows(team):
    return [
        {
            "寶可夢": member["name_zh"], "英文": member["name"], "排名": member["rank"],
            "屬性": type_labels(member["types"]), "模擬分數": member["score"],
            "一般招式": move_label(member["fast"]),
            "特殊招式": " ／ ".join(move_label(name) for name in member["charged"]),
        }
        for member in team
    ]


def show_team(team, locked, opponents, show_details=False):
    locked_ids = {member["id"] for member in locked}
    cards = []
    for slot, member in enumerate(team, 1):
        role = "你選的" if member["id"] in locked_ids else "推薦隊員"
        chips = "".join(
            f'<span class="type-chip"><i style="--type:{TYPE_COLORS[kind]}"></i>{TYPE_NAMES[kind]}</span>'
            for kind in member["types"]
        )
        cards.append(
            f'<article class="party-card"><p class="slot"><span>{role}</span>'
            f'<span class="slot-id">{slot:02d}</span></p>'
            f'<p class="name">{escape(member["name_zh"])}</p>'
            f'<p class="english">{escape(member["name"])}</p>'
            f'<div class="type-list">{chips}</div></article>'
        )
    st.markdown(f'<div class="team-grid">{"".join(cards)}</div>', unsafe_allow_html=True)

    for member in locked:
        coverage = {}
        for other in team:
            covered = [
                kind for kind in TYPE_NAMES
                if defense_step(kind, member["types"]) > 0
                and defense_step(kind, other["types"]) < 0
            ]
            if covered:
                coverage[other["name_zh"]] = type_labels(covered)
        if coverage:
            reasons = "、".join(f"{name}能扛{types}系招式" for name, types in coverage.items())
            st.write(f"**怎麼互補？** {member['name_zh']}怕的屬性，{reasons}。")
        else:
            st.write(f"這組目前沒有隊友能抵抗{member['name_zh']}的弱點。")

    weaknesses = unprotected_weaknesses(team)
    if weaknesses:
        st.caption(f"這隊要留意：{type_labels(weaknesses)}系招式。")

    if opponents:
        st.markdown("**遇到這些對手，先看誰？**")
        for opponent in opponents:
            effective = []
            safer = []
            for member in team:
                outgoing, incoming = matchup(member, opponent)
                if outgoing > 0:
                    effective.append(member["name_zh"])
                    if incoming <= 0:
                        safer.append(member["name_zh"])
            if safer:
                advice = f"可優先考慮{'、'.join(safer)}"
            elif effective:
                advice = f"{'、'.join(effective)}有剋制招，但也怕對方的招式"
            else:
                advice = "這隊沒有剋制牠的建議招式"
            st.write(f"**{opponent['name_zh']}** · {advice}")
        st.caption("以對手的建議配招做屬性比較。")

    if show_details:
        st.dataframe(team_rows(team), hide_index=True, use_container_width=True)


@st.cache_data(show_spinner=False)
def league_recommendations(members, locked_ids, preferred, opponent_ids):
    by_id = {member["id"]: member for member in members}
    return suggest_teams(
        members, [by_id[key] for key in locked_ids], preferred,
        [by_id[key] for key in opponent_ids],
    )


st.set_page_config(page_title="Pokémon GO Team Advisor", layout="centered")
snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))

styles = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{styles}</style>", unsafe_allow_html=True)
pixel_classes = {"#": "lit", "a": "accent"}
pixels = "".join(
    f'<span class="{pixel_classes.get(pixel, "")}"></span>' for pixel in "".join(PIXEL_MARK)
)
st.markdown(
    '<header class="console-title">'
    f'<div class="pixel-mark" aria-hidden="true">{pixels}</div>'
    '<div><h1>Pokémon GO</h1><p>Team Advisor</p></div>'
    '</header>',
    unsafe_allow_html=True,
)
cp = st.radio("聯盟", list(LEAGUES), format_func=LEAGUES.get, horizontal=True)
pokemon = snapshot["leagues"][cp]
by_id = {member["id"]: member for member in pokemon}
source = f"https://pvpoke.com/rankings/all/{cp}/overall/"
version_date = snapshot.get("version_date", snapshot["date"])
st.caption(f"{RULES[cp]} · 資料版本 {version_date} · [PvPoke 資料來源]({source})")
builder_tab, rankings_tab = st.tabs(["組隊", "查排名"])

with builder_tab:
    favorite = st.selectbox(
        "你想用哪隻寶可夢？", list(by_id), index=None,
        format_func=lambda key: member_label(by_id[key]),
        placeholder="輸入名稱，例如噴火龍", key=f"favorite-{cp}",
    )
    with st.expander("進階選項"):
        partner = st.selectbox(
            "還有一隻一定要用？",
            [key for key in by_id if favorite is None or by_id[key]["dex"] != by_id[favorite]["dex"]],
            index=None, format_func=lambda key: member_label(by_id[key]),
            placeholder="可留空", key=f"partner-{cp}",
        )
        preferred = st.multiselect(
            "想加入哪種屬性？", list(TYPE_NAMES), max_selections=2,
            format_func=TYPE_NAMES.get, placeholder="例如水、火", key=f"types-{cp}",
        )
        opponent_ids = st.multiselect(
            "想針對哪些對手？", list(by_id), max_selections=3,
            format_func=lambda key: member_label(by_id[key]),
            placeholder="可選最多三隻", key=f"opponents-{cp}",
        )

    selection = (tuple(key for key in (favorite, partner) if key is not None),
                 tuple(preferred), tuple(opponent_ids))
    result_key = f"confirmed-team-{cp}"
    if st.button("▶  確認組隊", type="primary", use_container_width=True):
        st.session_state[result_key] = selection

    locked_ids, confirmed_types, confirmed_opponents = st.session_state.get(result_key, ((), (), ()))
    locked = [by_id[key] for key in locked_ids]
    opponents = [by_id[key] for key in confirmed_opponents]
    if selection != (locked_ids, confirmed_types, confirmed_opponents):
        st.caption("設定已更改，按「確認組隊」更新下方陣容。")
    if len({member["dex"] for member in opponents}) != len(opponents):
        st.warning("請選擇不同種類的對手。")
    else:
        results = league_recommendations(pokemon, locked_ids, confirmed_types, confirmed_opponents)
        if results:
            st.subheader("推薦隊伍" if locked or confirmed_types or opponents else "試試這隊")
            show_team(results[0], locked, opponents)
            with st.expander("查看配招和其他選擇"):
                st.markdown("**這隊的建議配招**")
                st.dataframe(team_rows(results[0]), hide_index=True, use_container_width=True)
                for number, team in enumerate(results[1:], 2):
                    st.markdown(f"**備選隊伍 {number - 1}**")
                    show_team(team, locked, opponents, show_details=True)
        else:
            st.info("目前找不到符合條件的隊伍，試試少選一個屬性。")

with rankings_tab:
    search_column, type_column = st.columns([2, 1])
    query = search_column.text_input("搜尋中文、英文或圖鑑編號").strip().casefold()
    selected_type = type_column.selectbox(
        "屬性", [None, *TYPE_NAMES],
        format_func=lambda kind: TYPE_NAMES[kind] if kind else "全部",
    )
    matches = [
        member for member in pokemon
        if (query in member["name_zh"].casefold() or query in member["name"].casefold()
            or query == str(member["dex"]))
        and (selected_type is None or selected_type in member["types"])
    ]
    if matches:
        st.dataframe(team_rows(matches), hide_index=True, use_container_width=True)
    else:
        st.info("沒有符合條件的寶可夢。")
