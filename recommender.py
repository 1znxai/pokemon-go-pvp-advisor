"""Type coverage for Open Great League teams."""

from dataclasses import dataclass

TYPE_NAMES = dict(zip(
    "normal fire water electric grass ice fighting poison ground flying psychic bug rock ghost dragon dark steel fairy".split(),
    "一般 火 水 電 草 冰 格鬥 毒 地面 飛行 超能力 蟲 岩石 幽靈 龍 惡 鋼 妖精".split(),
    strict=True,
))

# Each attacking type maps to its super-effective, resisted, and immune targets.
TYPE_CHART = {
    "normal": ("", "rock steel", "ghost"),
    "fire": ("grass ice bug steel", "fire water rock dragon", ""),
    "water": ("fire ground rock", "water grass dragon", ""),
    "electric": ("water flying", "electric grass dragon", "ground"),
    "grass": ("water ground rock", "fire grass poison flying bug dragon steel", ""),
    "ice": ("grass ground flying dragon", "fire water ice steel", ""),
    "fighting": ("normal ice rock dark steel", "poison flying psychic bug fairy", "ghost"),
    "poison": ("grass fairy", "poison ground rock ghost", "steel"),
    "ground": ("fire electric poison rock steel", "grass bug", "flying"),
    "flying": ("grass fighting bug", "electric rock steel", ""),
    "psychic": ("fighting poison", "psychic steel", "dark"),
    "bug": ("grass psychic dark", "fire fighting poison flying ghost steel fairy", ""),
    "rock": ("fire ice flying bug", "fighting ground steel", ""),
    "ghost": ("psychic ghost", "dark", "normal"),
    "dragon": ("dragon", "steel", "fairy"),
    "dark": ("psychic ghost", "fighting dark fairy", ""),
    "steel": ("ice rock fairy", "fire water electric steel", ""),
    "fairy": ("fighting dragon dark", "fire poison steel", ""),
}

TYPE_STEPS = {
    attack: {target: step for group, step in zip(groups, (1, -1, -2), strict=True)
             for target in group.split()}
    for attack, groups in TYPE_CHART.items()
}


def defense_step(attack, defender_types):
    """Return the exponent of 1.6 for a GO type matchup."""
    return sum(TYPE_STEPS[attack].get(kind, 0) for kind in defender_types)


def unprotected_weaknesses(team):
    return tuple(
        attack for attack in TYPE_NAMES
        if (steps := [defense_step(attack, member["types"]) for member in team])
        and all(step >= 0 for step in steps)
        and sum(step > 0 for step in steps) >= 2
    )


@dataclass(frozen=True)
class Recommendation:
    member: dict
    covers: tuple
    remaining: tuple
    introduced: tuple


def recommend(pair, candidates):
    if len(pair) != 2 or pair[0]["dex"] == pair[1]["dex"]:
        raise ValueError("Choose two different Pokédex species.")

    selected = {member["dex"] for member in pair}
    shared = unprotected_weaknesses(pair)
    results = []
    for member in candidates:
        if member["dex"] in selected:
            continue
        remaining = unprotected_weaknesses([*pair, member])
        results.append(Recommendation(
            member=member,
            covers=tuple(kind for kind in shared if kind not in remaining),
            remaining=remaining,
            introduced=tuple(kind for kind in remaining if kind not in shared),
        ))
    return sorted(results, key=lambda item: (
        -len(item.covers), len(item.introduced), item.member["rank"]
    ))
