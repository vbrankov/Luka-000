# Police-Styled Game — Policeman Role

This small package provides a `Policeman` class (in `game/policeman.py`) as the first role for a police-styled game.

Quick start

From your workspace root run:

```powershell
python run_game.py
```

Run tests:

```powershell
python -m unittest discover -s tests
```

Files added:
- `game/policeman.py` — the `Policeman` role implementation
- `run_game.py` — small demo runner
- `tests/test_policeman.py` — basic unit tests
- `run_game_gui.py` — a pygame-based graphical demo (buttons and visual stats)
- `requirements.txt` — dependencies for the GUI demo

GUI demo

Install dependencies and run the GUI demo:

```powershell
pip install -r requirements.txt
python run_game_gui.py
```

3D demo (Ursina)

Install dependencies and run the 3D demo:

```powershell
pip install -r requirements.txt
python run_game_3d.py
```

Controls:
- `WASD` + mouse: move/look
- `E`: interact / attempt arrest when close to the NPC
- Left mouse: use taser when close
- `H`: heal (debug)
- `Esc`: quit
