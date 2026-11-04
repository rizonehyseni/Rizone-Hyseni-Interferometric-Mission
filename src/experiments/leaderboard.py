"""Rezultatet e leaderboard-it zyrtar të SpOC 3 për secilën instancë.

Vlerat janë nga optimize.esa.int (faqja e çdo instance), me shenjë të kthyer:
ESA shfaq fitness-in negativ, ne përdorim score = -fitness.
"""

LEADERBOARD = {
    "tiny-observatory-in-dro": {
        "tristan": 0.143,
        "fcmaes": 0.143,
        "Team HRI": 0.143,
        "theEs": 0.143,
        "ArgotecR&D": 0.143,
        "Spacekangaroos": 0.143,
        "jesus.garciaarm": 0.143,
    },
    "large-observatory-in-dro": {
        "fcmaes": 1.923,
        "Team HRI": 1.922,
        "Spacekangaroos": 1.920,
        "theEs": 1.915,
        "ArgotecR&D": 1.911,
        "tristan": 1.738,
        "jesus.garciaarm": 0.932,
    },
    "large-observatory-in-halo": {
        "ArgotecR&D": 1.596,
        "Team HRI": 1.595,
        "fcmaes": 1.570,
        "theEs": 1.568,
        "Spacekangaroos": 1.563,
    },
}


def rank(instance: str, score: float) -> int:
    """Vendi që do të zinte `score` në leaderboard (barazimet ndajnë vendin).

    Leaderboard-i shfaq 3 shifra dhjetore, ndaj krahasohet score-i i rrumbullakuar.
    """
    shown = round(score, 3)
    return 1 + sum(other > shown for other in LEADERBOARD[instance].values())
