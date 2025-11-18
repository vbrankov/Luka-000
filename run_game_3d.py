"""Simple 3D demo using Ursina for a controllable character and a Policeman NPC.

Controls:
- WASD / mouse look: move
- E: interact (attempt arrest if close)
- Left mouse: use taser (if charged and close)
- H: heal yourself (debug)
- Esc: quit

Run: `pip install -r requirements.txt` then `python run_game_3d.py`
"""
from ursina import *
import os
try:
    from PIL import Image, ImageDraw
except Exception:
    Image = None
from ursina.prefabs.first_person_controller import FirstPersonController
from game.policeman import Policeman
from game.enemy import Enemy
import sys
import math


def _safe_model(name: str, fallback: str = 'cube') -> str:
    """Return a model name that exists, or a fallback if loading fails."""
    try:
        load_model(name)
        return name
    except Exception:
        return fallback

# module-level game objects (set in main)
player = None
npc_entity = None
policeman = None
enemy = None
info = None
status = None
handcuffs_visuals = []
map_panel = None
player_dot = None
enemy_dot = None
car_entities = []
car_dots = []
equipped = None  # 'taser' or 'handcuffs' or None
taser_view = None
baton_view = None
handcuffs_view = None


def create_scene():
    # Use generated ground texture if available
    ground_tex = globals().get('ground_texture', 'white_cube')
    ground = Entity(model='plane', collider='box', scale=Vec3(50, 1, 50), texture=ground_tex, texture_scale=(50, 50), color=color.white)
    # add several simple buildings around the scene for depth
    btex = globals().get('building_texture', None)
    for i, pos in enumerate([(-12, 1, -8), (10, 1, -10), (14, 1, 6), (-14, 1, 8), (0,1,-14)]):
        if btex:
            Entity(model='cube', texture=btex, scale=(3, 2 + (i % 2), 3), position=pos, collider='box')
        else:
            Entity(model='cube', color=color.light_gray, scale=(3, 2 + (i % 2), 3), position=pos, collider='box')
    # simple environment objects
    # textured buildings (use same ground texture as placeholder)
    btex = globals().get('building_texture', None)
    if btex:
        Entity(model='cube', texture=btex, scale=(2, 2, 2), position=(6, 1, 4), collider='box')
        Entity(model='cube', texture=btex, scale=(2, 4, 1), position=(-6, 2, -3), collider='box')
    else:
        Entity(model='cube', color=color.dark_gray, scale=(2, 2, 2), position=(6, 1, 4), collider='box')
        Entity(model='cube', color=color.dark_gray, scale=(2, 4, 1), position=(-6, 2, -3), collider='box')


def distance(a: Vec3, b: Vec3) -> float:
    return (a - b).length()


def main():
    app = Ursina()

    # disable development overlay and editor labels
    application.development_mode = False

    window.title = "Policeman 3D Demo"
    window.borderless = False
    window.fullscreen = False

    # generate textures (if pillow available) and expose them
    def generate_textures():
        assets_dir = os.path.join(os.path.dirname(__file__), 'assets')
        os.makedirs(assets_dir, exist_ok=True)
        ground_path = os.path.join(assets_dir, 'ground.png')
        minimap_path = os.path.join(assets_dir, 'minimap.png')
        building_path = os.path.join(assets_dir, 'building.png')

        if Image is None:
            return None

        # ground: simple checker/grass-like texture
        if not os.path.exists(ground_path):
            size = 512
            img = Image.new('RGB', (size, size), (80, 140, 70))
            draw = ImageDraw.Draw(img)
            # draw subtle grid
            for x in range(0, size, 32):
                color = (90, 150, 80) if (x // 32) % 2 == 0 else (70, 130, 60)
                draw.line([(x, 0), (x, size)], fill=color)
            for y in range(0, size, 32):
                color = (90, 150, 80) if (y // 32) % 2 == 0 else (70, 130, 60)
                draw.line([(0, y), (size, y)], fill=color)
            img.save(ground_path)

        # minimap: stylized top-down with road (opaque background to avoid 'black hole')
        if not os.path.exists(minimap_path):
            m = Image.new('RGB', (256, 256), (40, 40, 40))
            d = ImageDraw.Draw(m)
            # draw main road (center horizontal)
            d.rectangle([(0,120),(256,136)], fill=(70,70,70))
            # draw cross road (center vertical)
            d.rectangle([(120,0),(136,256)], fill=(70,70,70))
            # add green parks
            d.ellipse([(10,10),(60,60)], fill=(40,120,40))
            d.ellipse([(196,196),(246,246)], fill=(40,120,40))
            # draw some small building blocks
            d.rectangle([(30,140),(70,180)], fill=(120,120,120))
            d.rectangle([(180,30),(220,70)], fill=(120,120,120))
            m.save(minimap_path)

        if not os.path.exists(building_path):
            b = Image.new('RGB', (128,128), (120,120,120))
            bd = ImageDraw.Draw(b)
            for i in range(0,128,8):
                bd.line([(i,0),(i,128)], fill=(100,100,100))
            b.save(building_path)

        return {
            'ground': ground_path,
            'minimap': minimap_path,
            'building': building_path,
        }

    tex_paths = generate_textures()
    if tex_paths:
        try:
            globals()['ground_texture'] = load_texture(tex_paths['ground'])
            globals()['minimap_texture'] = load_texture(tex_paths['minimap'])
            globals()['building_texture'] = load_texture(tex_paths['building'])
        except Exception:
            pass

    create_scene()

    # sky + sun visual
    try:
        Sky()
    except Exception:
        pass
    # sun as a distant glowing sphere for visual warmth
    sun = Entity(model='sphere', scale=8, color=color.rgb(255, 240, 160), position=(30, 30, -30), collider=None)
    sun.disable()  # disable interaction

    player = FirstPersonController(model='cube', origin_y=-.5, collider='box')
    player.speed = 5

    # Simple Policeman NPC (logic)
    policeman = Policeman(name='Officer K.', badge_number='3D-01', rank='Officer')

    # Create an enemy logic object (state) and a visual parent entity
    enemy = Enemy(name='Suspect', resistance=0.6, health=100)
    # place NPC away from scene obstacles and lift above ground so legs don't clip
    npc_entity = Entity(position=(0, 1.0, 5), collider='box')

    # Build a more detailed humanoid from primitives
    head = Entity(parent=npc_entity, model='sphere', scale=0.45, position=(0, 1.7, 0), color=color.rgb(240, 200, 180))
    eye_l = Entity(parent=head, model='cube', scale=0.08, position=(-0.12, 0.05, 0.38), color=color.black)
    eye_r = Entity(parent=head, model='cube', scale=0.08, position=(0.12, 0.05, 0.38), color=color.black)
    neck = Entity(parent=npc_entity, model='cube', scale=(0.18, 0.12, 0.18), position=(0, 1.45, 0), color=color.rgb(220,190,160))
    body = Entity(parent=npc_entity, model='cube', scale=(0.9, 1.1, 0.45), position=(0, 0.7, 0), color=color.rgb(60,120,200))
    body.name = 'npc_body'
    left_arm = Entity(parent=npc_entity, model='cube', scale=(0.18, 0.9, 0.18), position=(-0.65, 0.9, 0), rotation=(0,0,10), color=color.rgb(60,120,200))
    right_arm = Entity(parent=npc_entity, model='cube', scale=(0.18, 0.9, 0.18), position=(0.65, 0.9, 0), rotation=(0,0,-10), color=color.rgb(60,120,200))
    left_leg = Entity(parent=npc_entity, model='cube', scale=(0.28, 1.0, 0.28), position=(-0.22, -0.6, 0), color=color.rgb(30,30,30))
    right_leg = Entity(parent=npc_entity, model='cube', scale=(0.28, 1.0, 0.28), position=(0.22, -0.6, 0), color=color.rgb(30,30,30))
    # small hands
    left_hand = Entity(parent=left_arm, model='cube', scale=(0.12,0.12,0.12), position=(0,-0.55,0), color=color.rgb(240,200,180))
    right_hand = Entity(parent=right_arm, model='cube', scale=(0.12,0.12,0.12), position=(0,-0.55,0), color=color.rgb(240,200,180))
    # store for idle animation
    npc_entity._idle_t = 0.0

    # Pre-create handcuff visuals (small thin rings simulated with flattened cylinders)
    left_cuff = Entity(parent=npc_entity, model='cube', scale=(0.12, 0.02, 0.12), rotation=(90,0,0), position=(-0.6, 0.6, 0.15), color=color.gold, enabled=False)
    right_cuff = Entity(parent=npc_entity, model='cube', scale=(0.12, 0.02, 0.12), rotation=(90,0,0), position=(0.6, 0.6, 0.15), color=color.gold, enabled=False)
    handcuffs_visuals = [left_cuff, right_cuff]

    # Mini-map UI (top-right). Map shows player and enemy as small dots.
    # Map area covers +/-25 world units in X and Z (matches ground scale)
    map_panel = Entity(parent=camera.ui, model='quad', color=color.rgba(10,10,10,180), scale=(0.25, 0.18), position=(0.6, 0.78))
    # apply generated minimap texture if available
    try:
        mtex = globals().get('minimap_texture', None)
        if mtex:
            map_panel.texture = mtex
            map_panel.color = color.white
    except Exception:
        pass
    # parent dots to the map_panel so positions are local to the panel

    player_dot = Entity(parent=map_panel, model='quad', color=color.green, scale=(0.02, 0.02), position=(0,0, -0.01))
    enemy_dot = Entity(parent=map_panel, model='quad', color=color.red, scale=(0.02, 0.02), position=(0.05,0, -0.01))

    # spawn a few simple moving cars in the world and corresponding minimap dots
    car_entities = []
    car_dots = []
    car_positions = [(-10, 0.2, -6), (8, 0.2, -2), (-4, 0.2, 10)]
    for i, pos in enumerate(car_positions):
        car = Entity(model='cube', scale=(0.8,0.3,1.4), color=color.yellow, position=pos, collider='box')
        # attach simple movement data
        car._move_dir = Vec3(1 if i % 2 == 0 else -1, 0, 0)
        car._speed = 2.0 + (i * 0.4)
        car_entities.append(car)
        # minimap dot for car
        cd = Entity(parent=map_panel, model='quad', color=color.yellow, scale=(0.02,0.01), position=(0,0,-0.01))
        car_dots.append(cd)

    # start with taser equipped by default
    equipped = 'taser'

    # Create composite viewmodels for weapons attached to the camera (first-person)
    def make_baton(parent=camera):
        h = Entity(parent=parent, model='cube', scale=(0.05,0.05,1.0), position=(0.45,-0.25,1), color=color.rgb(80,50,30))
        tip = Entity(parent=h, model='cube', scale=(0.06,0.06,0.15), position=(0.0,0,0.55), color=color.rgb(140,110,80))
        return h

    def make_taser(parent=camera):
        t = Entity(parent=parent, model='cube', scale=(0.18,0.09,0.3), position=(0.4,-0.28,1), color=color.rgb(40,40,40))
        prong_l = Entity(parent=t, model='cube', scale=(0.02,0.02,0.06), position=(-0.055,0,0.18), color=color.yellow)
        prong_r = Entity(parent=t, model='cube', scale=(0.02,0.02,0.06), position=(0.055,0,0.18), color=color.yellow)
        return t

    def make_handcuffs(parent=camera):
        h = Entity(parent=parent, model='cube', scale=(0.12,0.06,0.12), position=(0.45,-0.25,1), color=color.gold)
        # suggest chain link
        chain = Entity(parent=h, model='cube', scale=(0.04,0.02,0.18), position=(0,0,0.0), color=color.gold)
        return h

    taser_view = make_taser()
    baton_view = make_baton()
    baton_view.enabled = False
    handcuffs_view = make_handcuffs()
    handcuffs_view.enabled = False


    info = Text(text='Welcome — move with WASD, E to interact, left mouse to taser', position=window.top_left, origin=(0,0), background=True)
    status = Text(text='', position=window.top_right, origin=(1,0), background=True)

    status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}"

    # expose objects to module-level handlers
    globals().update({
        'player': player,
        'npc_entity': npc_entity,
        'policeman': policeman,
        'enemy': enemy,
        'info': info,
        'status': status,
        'handcuffs_visuals': handcuffs_visuals,
        'map_panel': map_panel,
        'player_dot': player_dot,
        'enemy_dot': enemy_dot,
        'car_entities': car_entities,
        'car_dots': car_dots,
        'equipped': equipped,
        'taser_view': taser_view,
        'baton_view': baton_view,
        'handcuffs_view': handcuffs_view,
    })

    # input/on_mouse_down/update are module-level functions (defined below)

    app.run()


def input(key):
    global player, npc_entity, policeman, enemy, info, status
    global equipped
    # Quit
    if key == 'escape':
        application.quit()

    # Interact/attempt arrest
    if key == 'e':
        if player is None or npc_entity is None:
            return
        if distance(player.position, npc_entity.position) < 3:
            # attempt arrest using enemy resistance
            success = policeman.attempt_arrest(suspect_resistance=enemy.resistance)
            if success:
                info.text = 'Arrest succeeded!'
                # auto-cuff on arrest if possible (consume one set if available)
                if policeman.handcuffs > 0 and not enemy.handcuffed:
                    policeman.handcuffs = max(0, policeman.handcuffs - 1)
                enemy.cuff()
                npc_entity.color = color.lime
            else:
                info.text = 'Arrest failed.'
                npc_entity.color = color.orange
            status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}  Cuffs:{policeman.handcuffs}"
        else:
            info.text = 'No one nearby to interact.'

    # Handcuff manually (R) when suspect stunned
    if key == 'r':
        if player is None or npc_entity is None:
            return
        if distance(player.position, npc_entity.position) < 3:
            if policeman.handcuffs and enemy.stunned and not enemy.handcuffed:
                enemy.cuff()
                # consume one set of handcuffs
                policeman.handcuffs = max(0, policeman.handcuffs - 1)
                info.text = 'Handcuffed suspect.'
                npc_entity.color = color.lime
                status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}  Cuffs:{policeman.handcuffs}"
            else:
                info.text = 'Cannot handcuff: need taser stun or already cuffed.'

    # Heal debug
    if key == 'h':
        policeman.heal(10)
        info.text = 'Healed 10 HP'
        status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}"

    # Equip slots: 1 = taser, 2 = handcuffs
    if key == '1':
        equipped = 'taser'
        info.text = 'Equipped: Taser'
        status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}  Cuffs:{policeman.handcuffs}  Equip:Taser"
    if key == '2':
        equipped = 'handcuffs'
        info.text = 'Equipped: Handcuffs'
        status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}  Cuffs:{policeman.handcuffs}  Equip:Handcuffs"
    if key == '3':
        equipped = 'baton'
        info.text = 'Equipped: Baton'
        status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}  Cuffs:{policeman.handcuffs}  Equip:Baton"

    # Handle mouse button events: Ursina reports 'left mouse down'
    if key == 'left mouse down':
        handle_left_click()
    # update viewmodels when equipping
    try:
        taser_view.enabled = (equipped == 'taser')
        baton_view.enabled = (equipped == 'baton')
        handcuffs_view.enabled = (equipped == 'handcuffs')
    except NameError:
        pass


def on_mouse_down():
    # route to centralized handler so input() and mouse events share logic
    handle_left_click()


def handle_left_click():
    global player, npc_entity, policeman, enemy, info, status, equipped
    if player is None or npc_entity is None:
        return
    if distance(player.position, npc_entity.position) < 3:
        if equipped == 'taser':
            res = policeman.use_taser(suspect_resistance=enemy.resistance)
            if res is None:
                info.text = 'No taser charges left.'
            else:
                # show a short taser beam between player and NPC
                beam_len = max(0.5, distance(player.position, npc_entity.position))
                beam = Entity(model='cube', color=color.yellow, scale=(0.06, 0.06, beam_len), position=(player.position + npc_entity.position) / 2)
                beam.look_at(npc_entity.position)
                invoke(destroy, beam, delay=0.12)
                if res == 'taser_hit':
                    info.text = 'Taser hit! Suspect stunned.'
                    enemy.stun(4.0)
                    spark = Entity(model='sphere', color=color.yellow, scale=0.18, position=npc_entity.world_position + Vec3(0,0.9,0))
                    invoke(destroy, spark, delay=0.45)
                else:
                    info.text = 'Taser missed.'
        elif equipped == 'handcuffs':
            if enemy.stunned and not enemy.handcuffed and policeman.handcuffs > 0:
                enemy.cuff()
                policeman.handcuffs = max(0, policeman.handcuffs - 1)
                info.text = 'Handcuffed suspect.'
            else:
                info.text = 'Cannot handcuff: need taser stun or already cuffed.'
        elif equipped == 'baton':
            hit_subdued = enemy.apply_baton_hit(threshold=3)
            flash = Entity(model='sphere', color=color.orange, scale=0.15, position=npc_entity.world_position + Vec3(0,0.9,0))
            invoke(destroy, flash, delay=0.18)
            if hit_subdued:
                info.text = 'Baton subdued the suspect. Cuffed.'
                enemy.cuff()
                for cuff in handcuffs_visuals:
                    cuff.enabled = True
                # tint NPC
                for child in npc_entity.children:
                    if hasattr(child, 'color'):
                        child.color = color.lime
            else:
                info.text = f'Baton hit ({enemy.baton_hits}/3)'
        else:
            info.text = 'No tool equipped.'
        status.text = f"HP:{policeman.health}  Stamina:{policeman.stamina}  Taser:{policeman.taser_charges}  Cuffs:{policeman.handcuffs}  Equip:{equipped}"
    else:
        info.text = 'No target in range.'


def update():
    # called every frame by Ursina
    global enemy, npc_entity, car_entities, car_dots
    if enemy is None or npc_entity is None:
        return
    enemy.update(time.dt)

    # enable/disable handcuff visuals if present
    try:
        if enemy.handcuffed:
            for cuff in handcuffs_visuals:
                cuff.enabled = True
        else:
            for cuff in handcuffs_visuals:
                cuff.enabled = False
    except NameError:
        pass

    # color state
    if enemy.handcuffed:
        for child in npc_entity.children:
            if child is not None and hasattr(child, 'color'):
                child.color = child.color.tint(-0.2)
    elif enemy.stunned:
        for child in npc_entity.children:
            if child is not None and hasattr(child, 'color'):
                child.color = color.violet
    else:
        # reset to default clothing/skin colors when active
        for child in npc_entity.children:
            if child is not None and hasattr(child, 'color'):
                if child.name == 'npc_body' or getattr(child, 'model', None) == 'cube':
                    child.color = color.rgb(60,120,200) if child.name == 'npc_body' else color.dark_gray
                elif getattr(child, 'model', None) == 'sphere':
                    child.color = color.rgb(240,200,180)

    # simple idle animation for NPC: bob head and slight sway
    try:
        if hasattr(npc_entity, '_idle_t'):
            npc_entity._idle_t += time.dt
            t = npc_entity._idle_t
            head = next((c for c in npc_entity.children if getattr(c, 'model', None) == 'sphere'), None)
            if head:
                head.y = 1.7 + math.sin(t * 2.0) * 0.04
                head.rotation_z = math.sin(t * 1.8) * 6
            # slight body sway
            body = next((c for c in npc_entity.children if getattr(c, 'name', None) == 'npc_body'), None)
            if body:
                body.rotation_z = math.sin(t * 0.9) * 3
    except Exception:
        pass

    # update minimap dots if present
    try:
        map_extent = 25.0
        px = clamp(player.x / map_extent, -1, 1) * 0.5
        pz = clamp(player.z / map_extent, -1, 1) * 0.5
        ex = clamp(npc_entity.x / map_extent, -1, 1) * 0.5
        ez = clamp(npc_entity.z / map_extent, -1, 1) * 0.5
        player_dot.position = map_panel.position + Vec3(px * (map_panel.scale.x/2), pz * (map_panel.scale.y/2), 0)
        enemy_dot.position = map_panel.position + Vec3(ex * (map_panel.scale.x/2), ez * (map_panel.scale.y/2), 0)
    except Exception:
        pass

    # update cars: simple movement and minimap dots
    try:
        for i, car in enumerate(car_entities):
            move = car._move_dir * (car._speed * time.dt)
            car.position += move
            # wrap-around in X
            if car.x > map_extent:
                car.x = -map_extent
            if car.x < -map_extent:
                car.x = map_extent
            # update minimap dot
            try:
                cx = clamp(car.x / map_extent, -1, 1) * 0.5
                cz = clamp(car.z / map_extent, -1, 1) * 0.5
                car_dots[i].position = map_panel.position + Vec3(cx * (map_panel.scale.x/2), cz * (map_panel.scale.y/2), 0)
            except Exception:
                pass
    except Exception:
        pass



if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('Error starting 3D demo:', e)
        sys.exit(1)
