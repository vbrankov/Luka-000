"""Enemy NPC logic for the police-styled game."""
from dataclasses import dataclass


@dataclass
class Enemy:
    name: str
    resistance: float = 0.5  # 0-1, higher means harder to arrest
    health: int = 100
    stunned: bool = False
    stun_timer: float = 0.0
    handcuffed: bool = False
    baton_hits: int = 0

    def stun(self, duration: float = 3.0) -> None:
        self.stunned = True
        self.stun_timer = max(self.stun_timer, duration)

    def cuff(self) -> None:
        self.handcuffed = True

    def update(self, dt: float) -> None:
        if self.stunned:
            self.stun_timer -= dt
            if self.stun_timer <= 0:
                self.stunned = False
                self.stun_timer = 0.0

    def apply_baton_hit(self, threshold: int = 3) -> bool:
        """Apply a baton hit. Returns True if the baton hits reached the threshold
        and the enemy should be considered subdued/arrested.
        """
        self.baton_hits += 1
        if self.baton_hits >= threshold:
            # consider subdued
            self.handcuffed = True
            return True
        return False

    def is_arrestable(self) -> bool:
        # If handcuffed already, consider arrestable
        return self.handcuffed or self.stunned
