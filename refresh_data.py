"""Build the three Open League snapshots with Traditional Chinese names."""

import argparse
import csv
from io import StringIO
import re
from datetime import date, datetime
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from recommender import TYPE_NAMES

BASE = "https://raw.githubusercontent.com/pvpoke/pvpoke"
LEAGUES = {"1500": "超級聯盟", "2500": "高級聯盟", "10000": "大師聯盟"}
FILES = {
    **{f"rankings-{cp}": f"rankings/all/overall/rankings-{cp}.json" for cp in LEAGUES},
    "pokemon": "gamemaster/pokemon.json",
    "moves": "gamemaster/moves.json",
}
DESTINATION = Path(__file__).parent / "data" / "leagues.json"

FORM_NAMES = {
    "Alolan": "阿羅拉", "Galarian": "伽勒爾", "Hisuian": "洗翠", "Shadow": "暗影",
    "Altered": "別種形態", "Origin": "起源形態", "Armored": "裝甲",
    "Average": "普通尺寸", "Small": "小尺寸", "Large": "大尺寸", "Super": "特大尺寸",
    "10% Forme": "10%形態", "50% Forme": "50%形態", "Complete Forme": "完全體形態",
    "Aqua": "水瀾種", "Blaze": "火熾種", "Combat": "鬥戰種",
    "Aria": "歌聲形態", "Baile": "熱辣熱辣風格", "Pom-Pom": "啪滋啪滋風格",
    "Pa'u": "呼拉呼拉風格", "Sensu": "輕盈輕盈風格",
    "Black": "暗黑", "White": "焰白", "Blade": "刀劍形態", "Shield": "盾牌形態",
    "Burn": "火灶面具", "Chill": "礎石面具", "Douse": "水井面具",
    "Busted": "現形的樣子", "Dawn Wings": "拂曉之翼", "Dusk Mane": "黃昏之鬃",
    "Crowned Shield": "盾之王", "Crowned Sword": "劍之王", "Hero": "百戰勇者",
    "Core": "核心", "Defense": "防禦形態", "Speed": "速度形態",
    "Curly": "上弓姿勢", "Droopy": "下垂姿勢", "Stretchy": "平挺姿勢",
    "Dusk": "黃昏的樣子", "Midday": "白晝的樣子", "Midnight": "黑夜的樣子",
    "Fan": "旋轉", "Frost": "結冰", "Heat": "加熱", "Mow": "切割", "Wash": "清洗",
    "Female": "雌性", "Male": "雄性", "Full Belly": "滿腹花紋",
    "Incarnate": "化身形態", "Therian": "靈獸形態", "Land": "陸上形態", "Sky": "天空形態",
    "Ordinary": "平常形態", "Resolute": "覺悟形態", "Overcast": "陰天形態",
    "Plant": "草木蓑衣", "Sandy": "砂土蓑衣", "Trash": "垃圾蓑衣",
    "Rainy": "雨水的樣子", "Snowy": "雪雲的樣子", "Sunny": "太陽的樣子",
    "Rapid Strike": "連擊流", "Single Strike": "一擊流", "Shock": "基礎形態",
    "Standard": "普通模式", "Sunshine": "晴天形態", "Unbound": "解放形態",
}


def chinese_name(name, dex, translations):
    forms = re.findall(r"\(([^)]+)\)", name)
    return translations[dex] + "".join(f"（{FORM_NAMES.get(form, form)}）" for form in forms)


MOVE_VARIANTS = {
    "Burn": "火", "Chill": "冰", "Douse": "水", "Normal": "一般", "Shock": "電",
}


def move_names_zh(source, names):
    def normalized(name):
        return re.sub(r"[^a-z0-9]", "", name.lower())

    rows = list(csv.DictReader(StringIO(source)))
    chinese = {row["move_id"]: row["name"] for row in rows if row["local_language_id"] == "4"}
    by_english = {
        normalized(row["name"]): chinese[row["move_id"]]
        for row in rows
        if row["local_language_id"] == "9" and row["move_id"] in chinese
    }
    translations = {}
    for name in sorted(names):
        base, separator, variant = name.partition(" (")
        label = by_english.get(normalized(name))
        if label is None and separator:
            label = by_english.get(normalized(base))
            form = variant.removesuffix(")")
            kind = TYPE_NAMES.get(form.lower()) or MOVE_VARIANTS.get(form)
            label = f"{label}（{kind}）" if label and kind else None
        if label:
            translations[name] = label
    return translations


def build_snapshot(rankings, pokemon, moves, translations):
    by_species = {row["speciesId"]: row for row in pokemon}
    by_move = {row["moveId"]: row for row in moves}
    rows = []
    used_ids = set()
    for rank, row in enumerate(rankings, start=1):
        species_id = row["speciesId"]
        if species_id in used_ids:
            raise ValueError(f"Duplicate ranked form: {species_id}")
        used_ids.add(species_id)
        species = by_species.get(species_id)
        if species is None and species_id.endswith("_shadow"):
            species = by_species[species_id.removesuffix("_shadow")]
        types = [kind for kind in species["types"] if kind != "none"]
        if not types or any(kind not in TYPE_NAMES for kind in types):
            raise ValueError(f"Unknown types for {species_id}: {types}")

        moveset = row["moveset"]
        if not moveset:
            raise ValueError(f"Missing moveset for {species_id}")
        charged = [by_move[move] for move in moveset[1:] if move != "none"]
        fast = by_move[moveset[0]]
        rows.append({
            "id": species_id,
            "name": row["speciesName"],
            "name_zh": chinese_name(row["speciesName"], species["dex"], translations),
            "dex": species["dex"],
            "rank": rank,
            "score": row["score"],
            "types": types,
            "fast": fast["name"],
            "charged": [move["name"] for move in charged],
            "move_types": list(dict.fromkeys(move["type"] for move in [fast, *charged])),
        })
    if not rows:
        raise ValueError("Empty rankings")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="master", help="PvPoke Git ref")
    parser.add_argument("--names-ref", default="master", help="PokeAPI Git ref")
    parser.add_argument("--source-dir", type=Path, help="Read source files from a local directory")
    parser.add_argument("--as-of", type=date.fromisoformat,
                        help="Taipei date represented by the selected source revisions")
    args = parser.parse_args()
    urls = {f"{name}.json": f"{BASE}/{args.ref}/src/data/{path}" for name, path in FILES.items()}
    names_file = "pokemon_species_names.csv"
    move_names_file = "move_names.csv"
    for filename in (names_file, move_names_file):
        urls[filename] = (
            f"https://raw.githubusercontent.com/PokeAPI/pokeapi/{args.names_ref}/data/v2/csv/{filename}"
        )
    source_data = {}
    for name, url in urls.items():
        if args.source_dir:
            source_data[name] = (args.source_dir / name).read_text(encoding="utf-8")
        else:
            with urlopen(url, timeout=30) as response:
                source_data[name] = response.read().decode("utf-8")

    translations = {
        int(row["pokemon_species_id"]): row["name"]
        for row in csv.DictReader(StringIO(source_data[names_file]))
        if row["local_language_id"] == "4"
    }
    pokemon = json.loads(source_data["pokemon.json"])
    moves = json.loads(source_data["moves.json"])
    retrieved = datetime.now(ZoneInfo("Asia/Taipei")).date()
    leagues = {
        cp: build_snapshot(json.loads(source_data[f"rankings-{cp}.json"]),
                           pokemon, moves, translations)
        for cp in LEAGUES
    }
    used_moves = {
        name for rows in leagues.values() for row in rows for name in (row["fast"], *row["charged"])
    }
    localized_moves = move_names_zh(source_data[move_names_file], used_moves)
    untranslated = used_moves - localized_moves.keys()
    if untranslated:
        print("Moves displayed in English until translated:", ", ".join(sorted(untranslated)))
    snapshot = {
        "date": retrieved.isoformat(),
        "version_date": (args.as_of or retrieved).isoformat(),
        "sources": urls,
        "leagues": leagues,
        "move_names_zh": localized_moves,
    }
    with NamedTemporaryFile("w", encoding="utf-8", dir=DESTINATION.parent,
                            delete=False) as file:
        staged = Path(file.name)
        json.dump(snapshot, file, ensure_ascii=False, separators=(",", ":"))
        file.write("\n")
    staged.replace(DESTINATION)
    print({LEAGUES[cp]: len(rows) for cp, rows in snapshot["leagues"].items()})


if __name__ == "__main__":
    main()
