"""Team recommendations for the three open GO Battle League formats."""

from functools import lru_cache
from itertools import combinations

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


@lru_cache(maxsize=None)
def defense_profile(types):
    return tuple(defense_step(attack, types) for attack in TYPE_NAMES)


@lru_cache(maxsize=None)
def attack_coverage(move_types):
    return frozenset(
        kind for kind in TYPE_NAMES
        if any(defense_step(move, (kind,)) > 0 for move in move_types)
    )


def matchup(member, opponent):
    """Return offensive and incoming effectiveness, using the listed moves."""
    outgoing = max(defense_step(move, opponent["types"]) for move in member["move_types"])
    incoming = max(defense_step(move, member["types"]) for move in opponent["move_types"])
    return outgoing, incoming


def suggest_teams(pokemon, locked=(), preferred=(), opponents=(), limit=3):
    """Search combinations of ranked candidates and report the best teams."""
    selected = {member["dex"] for member in locked}
    eligible = [member for member in pokemon if member["dex"] not in selected]
    candidate_lists = [eligible[:36]]
    for kind in preferred:
        candidate_lists.append([member for member in eligible if kind in member["types"]][:10])
    for opponent in opponents:
        candidate_lists.append(sorted(eligible, key=lambda member: (
            matchup(member, opponent)[1] > 0,
            -matchup(member, opponent)[0],
            member["rank"],
        ))[:10])
    pool = {member["id"]: member for group in candidate_lists for member in group}

    profiles = {
        member["id"]: (
            defense_profile(tuple(member["types"])),
            attack_coverage(tuple(member["move_types"])),
            [matchup(member, opponent) for opponent in opponents],
        )
        for member in [*locked, *pool.values()]
    }

    wanted = set(preferred)
    locked_defenses = [profiles[member["id"]][0] for member in locked]
    ranked = []
    for additions in combinations(pool.values(), 3 - len(locked)):
        team = (*locked, *additions)
        if len({member["dex"] for member in team}) != 3:
            continue
        types = {kind for member in team for kind in member["types"]}
        if not wanted.issubset(types):
            continue
        defenses, attacks, matchups = zip(*(profiles[member["id"]] for member in team))
        team_defenses = tuple(zip(*defenses))
        weak = sum(min(steps) >= 0 and sum(step > 0 for step in steps) >= 2
                   for steps in team_defenses)
        uncovered = sum(min(steps) > 0 for steps in team_defenses)
        locked_gaps = sum(
            min(steps) >= 0 and any(profile[index] > 0 for profile in locked_defenses)
            for index, steps in enumerate(team_defenses)
        )
        no_attack = sum(not any(outgoing > 0 for outgoing, _ in match)
                        for match in zip(*matchups))
        no_answer = sum(not any(outgoing > 0 and incoming <= 0 for outgoing, incoming in match)
                        for match in zip(*matchups))
        key = (
            no_attack, no_answer, weak, locked_gaps, uncovered,
            sum(member["rank"] for member in team),
            -len(frozenset.union(*attacks)), -len(types),
        )
        ranked.append((key, team))

    distinct = set()
    results = []
    for _, team in sorted(ranked, key=lambda item: item[0]):
        species = frozenset(member["dex"] for member in team)
        if species not in distinct:
            results.append(team)
            distinct.add(species)
        if len(results) == limit:
            break
    return results
