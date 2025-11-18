"""game package for police-styled roles.

Use absolute imports so the package can be imported when running top-level
scripts (avoids "attempted relative import with no known parent package").
"""

from game.policeman import Policeman
from game.enemy import Enemy

__all__ = ["Policeman", "Enemy"]
