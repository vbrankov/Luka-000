"""Policeman role implementation for the police-styled game.

This module provides a `Policeman` class representing one playable NPC/role.
"""
from dataclasses import dataclass, field
import random
from typing import Dict, Optional


@dataclass
class Policeman:
    name: str
    badge_number: str
    rank: str = "Officer"
    health: int = 100
    stamina: int = 100
    accuracy: float = 0.7  # base chance to spot/shoot accurately (0-1)
    arrest_skill: float = 0.65  # base chance to successfully arrest
    taser_charges: int = 1
    # number of handcuff sets carried (int allows re-usable counts)
    handcuffs: int = 1
    inventory: Dict[str, int] = field(default_factory=dict)

    def patrol(self, area: str = "Downtown") -> str:
        """Perform a patrol action.

        Reduces stamina slightly and returns an observation string.
        """
        self.stamina = max(0, self.stamina - 5)
        chance = min(0.95, self.accuracy + (self.stamina / 500))
        notice = "nothing unusual"
        if random.random() < chance:
            notice = "suspicious activity spotted"
        return f"{self.name} patrols {area}: {notice}. Stamina={self.stamina}"

    def observe(self, stealth: float = 0.5) -> bool:
        """Observe a target. Return True if the policeman notices the target.

        `stealth` is target's stealth level between 0 (easy to spot) and 1 (very stealthy).
        """
        effective = self.accuracy * (self.stamina / 100)
        roll = random.random()
        noticed = roll < (effective * (1 - stealth))
        return noticed

    def attempt_arrest(self, suspect_resistance: float = 0.4) -> bool:
        """Attempt to arrest a suspect.

        `suspect_resistance` is 0-1 where higher means harder to arrest.
        Returns True for successful arrest, False otherwise.
        Side effects: reduces stamina.
        """
        self.stamina = max(0, self.stamina - 10)
        base = self.arrest_skill * (self.stamina / 100)
        chance = max(0.05, base * (1 - suspect_resistance))
        success = random.random() < chance
        return success

    def use_taser(self, suspect_resistance: float = 0.4) -> Optional[str]:
        """Use the taser if available. Returns outcome string or None if no charges."""
        if self.taser_charges <= 0:
            return None
        self.taser_charges -= 1
        hit_chance = 0.8 * (1 - suspect_resistance)
        if random.random() < hit_chance:
            return "taser_hit"
        return "taser_miss"

    def call_for_backup(self) -> str:
        """Call for backup — returns a simple acknowledgement string."""
        return f"{self.name} calls for backup. Backup en route."

    def take_damage(self, amount: int) -> None:
        """Apply damage to the policeman."""
        self.health = max(0, self.health - int(amount))

    def heal(self, amount: int) -> None:
        """Heal the policeman up to a maximum of 100."""
        self.health = min(100, self.health + int(amount))

    def to_dict(self) -> Dict:
        """Serialize to a dictionary."""
        return {
            "name": self.name,
            "badge_number": self.badge_number,
            "rank": self.rank,
            "health": self.health,
            "stamina": self.stamina,
            "accuracy": self.accuracy,
            "arrest_skill": self.arrest_skill,
            "taser_charges": self.taser_charges,
            "handcuffs": int(self.handcuffs),
            "inventory": dict(self.inventory),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Policeman":
        """Create a Policeman instance from a dictionary."""
        return cls(
            name=data.get("name", "Unknown"),
            badge_number=data.get("badge_number", "0000"),
            rank=data.get("rank", "Officer"),
            health=int(data.get("health", 100)),
            stamina=int(data.get("stamina", 100)),
            accuracy=float(data.get("accuracy", 0.7)),
            arrest_skill=float(data.get("arrest_skill", 0.65)),
            taser_charges=int(data.get("taser_charges", 1)),
            handcuffs=int(data.get("handcuffs", 1)),
            inventory=dict(data.get("inventory", {})),
        )
