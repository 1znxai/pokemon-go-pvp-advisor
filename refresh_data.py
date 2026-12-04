"""Build the local Great League snapshot from PvPoke's public repository."""

import argparse
from datetime import datetime
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from recommender import TYPE_NAMES

BASE = "https://raw.githubusercontent.com/pvpoke/pvpoke"
FILES = {
    "rankings": "rankings/all/overall/rankings-1500.json",
    "pokemon": "gamemaster/pokemon.json",
    "moves": "gamemaster/moves.json",
}
DESTINATION = Path(__file__).parent / "data" / "great_league.json"


def build_snapshot(rankings, pokemon, moves):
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
        rows.append({
            "id": species_id,
            "name": row["speciesName"],
            "dex": species["dex"],
            "rank": rank,
            "score": row["score"],
            "types": types,
            "fast": by_move[moveset[0]]["name"],
            "charged": [by_move[move]["name"] for move in moveset[1:] if move != "none"],
        })
    if not rows:
        raise ValueError("Empty rankings")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="master", help="PvPoke Git ref")
    parser.add_argument("--source-dir", type=Path,
                        help="Directory with rankings.json, pokemon.json and moves.json")
    args = parser.parse_args()
    urls = {name: f"{BASE}/{args.ref}/src/data/{path}" for name, path in FILES.items()}
    source_data = {}
    for name, url in urls.items():
        if args.source_dir:
            source_data[name] = json.loads((args.source_dir / f"{name}.json").read_text())
        else:
            with urlopen(url, timeout=30) as response:
                source_data[name] = json.load(response)

    rows = build_snapshot(**source_data)
    snapshot = {
        "date": datetime.now(ZoneInfo("Asia/Taipei")).date().isoformat(),
        "sources": urls,
        "pokemon": rows,
    }
    with NamedTemporaryFile("w", encoding="utf-8", dir=DESTINATION.parent,
                            delete=False) as file:
        staged = Path(file.name)
        json.dump(snapshot, file, ensure_ascii=False, separators=(",", ":"))
        file.write("\n")
    staged.replace(DESTINATION)
    print(f"Saved {len(rows)} ranked forms to {DESTINATION}")


if __name__ == "__main__":
    main()
