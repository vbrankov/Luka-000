"""Pygame-based GUI demo for the `Policeman` role.

Run: `python run_game_gui.py` (after installing pygame).
"""
import sys
import random
import pygame
from game import Policeman


class Button:
    def __init__(self, rect, text, callback, font, bg=(70, 130, 180)):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.callback = callback
        self.font = font
        self.bg = bg

    def draw(self, surf):
        pygame.draw.rect(surf, self.bg, self.rect)
        txt = self.font.render(self.text, True, (255, 255, 255))
        txt_rect = txt.get_rect(center=self.rect.center)
        surf.blit(txt, txt_rect)

    def handle_event(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.rect.collidepoint(ev.pos):
                self.callback()


def draw_label(surf, font, label, value, pos):
    txt = font.render(f"{label}: {value}", True, (240, 240, 240))
    surf.blit(txt, pos)


def main():
    pygame.init()
    size = (800, 480)
    screen = pygame.display.set_mode(size)
    pygame.display.set_caption("Policeman GUI Demo")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 20)
    big_font = pygame.font.SysFont(None, 26)

    officer = Policeman(name="Alex Rivera", badge_number="A-472", rank="Sergeant")

    messages = ["Welcome — use the buttons to act."]

    def push_msg(m):
        messages.insert(0, m)
        if len(messages) > 6:
            messages.pop()

    def do_patrol():
        res = officer.patrol("Downtown")
        push_msg(res)

    def do_observe():
        stealth = round(random.uniform(0.0, 0.8), 2)
        noticed = officer.observe(stealth=stealth)
        push_msg(f"Observed (stealth={stealth}): {'noticed' if noticed else 'missed'}")

    def do_arrest():
        success = officer.attempt_arrest(suspect_resistance=random.uniform(0.0, 0.8))
        push_msg(f"Arrest {'succeeded' if success else 'failed'}")
        if success:
            push_msg("Suspect in cuffs — good work.")

    def do_taser():
        result = officer.use_taser(suspect_resistance=random.uniform(0.0, 0.8))
        if result is None:
            push_msg("No taser charges left")
        else:
            push_msg(f"Taser result: {result}")

    def do_heal():
        officer.heal(15)
        push_msg("Healed 15 HP")

    def do_backup():
        push_msg(officer.call_for_backup())

    buttons = []
    btn_w, btn_h = 120, 36
    start_x = 20
    for i, (label, cb) in enumerate([
        ("Patrol", do_patrol),
        ("Observe", do_observe),
        ("Arrest", do_arrest),
        ("Taser", do_taser),
        ("Heal", do_heal),
        ("Backup", do_backup),
    ]):
        rect = (start_x, 20 + i * (btn_h + 10), btn_w, btn_h)
        buttons.append(Button(rect, label, cb, font))

    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            for b in buttons:
                b.handle_event(ev)

        screen.fill((30, 30, 40))

        # Draw policeman (simple rectangle) and stats
        p_x, p_y = 200, 80
        p_w, p_h = 120, 160
        color = (40, 120, 200)
        if officer.health <= 0:
            color = (80, 80, 80)
        pygame.draw.rect(screen, color, (p_x, p_y, p_w, p_h), border_radius=8)
        name_txt = big_font.render(f"{officer.rank} {officer.name}", True, (255, 255, 255))
        screen.blit(name_txt, (p_x + 8, p_y + 8))

        # Stats block
        stats_x = p_x + p_w + 20
        draw_label(screen, font, "Health", officer.health, (stats_x, p_y))
        draw_label(screen, font, "Stamina", officer.stamina, (stats_x, p_y + 22))
        draw_label(screen, font, "Accuracy", f"{officer.accuracy:.2f}", (stats_x, p_y + 44))
        draw_label(screen, font, "Arrest Skill", f"{officer.arrest_skill:.2f}", (stats_x, p_y + 66))
        draw_label(screen, font, "Taser Charges", officer.taser_charges, (stats_x, p_y + 88))

        # Buttons
        for b in buttons:
            b.draw(screen)

        # Message area
        msg_x, msg_y = 20, 300
        pygame.draw.rect(screen, (20, 20, 28), (msg_x - 8, msg_y - 8, 760, 140))
        for i, m in enumerate(messages):
            txt = font.render(m, True, (220, 220, 220))
            screen.blit(txt, (msg_x, msg_y + i * 22))

        # Footer
        footer = font.render("Click buttons to act. Close window to quit.", True, (160, 160, 160))
        screen.blit(footer, (20, 460))

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Error running GUI demo:", e)
        sys.exit(1)
