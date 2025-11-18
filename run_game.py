"""Small demo that shows the `Policeman` in action."""
from game import Policeman
import random


def main():
    officer = Policeman(name="Alex Rivera", badge_number="A-472", rank="Sergeant")

    print(officer.patrol("Central Park"))

    # Simulate encountering a suspect with a stealth rating
    suspect_stealth = 0.3
    noticed = officer.observe(stealth=suspect_stealth)
    print(f"Noticed suspect? {noticed}")

    if noticed:
        # decide to attempt arrest
        success = officer.attempt_arrest(suspect_resistance=0.45)
        print(f"Arrest attempt success: {success}")
        if not success and officer.taser_charges > 0:
            taser_result = officer.use_taser(suspect_resistance=0.45)
            print(f"Used taser: {taser_result}")
            # try again
            success = officer.attempt_arrest(suspect_resistance=0.45)
            print(f"Second arrest attempt success: {success}")
    else:
        print("No action needed.")

    print("Final policeman state:", officer.to_dict())


if __name__ == "__main__":
    main()
