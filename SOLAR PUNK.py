"""
╔══════════════════════════════════════════════════╗
║         SOLARPUNK: SEEDS OF TOMORROW            ║
║   A top-down eco-builder / explorer in Pygame   ║
╚══════════════════════════════════════════════════╝

Controls:
  WASD / Arrow Keys  — Move player
  E                  — Interact / Plant seed / Talk to NPC
  1-4                — Select tile type to place
  SPACE              — Harvest energy from solar panels
  ESC                — Quit

Install:  pip install pygame
Run:      python solarpunk_game.py
"""

import pygame
import sys
import math
import random
from dataclasses import dataclass
from typing import Optional

# ── Palette ────────────────────────────────────────────────────────────────────
SKY         = (170, 220, 170)
GRASS       = ( 90, 170,  80)
GRASS_DARK  = ( 60, 130,  55)
SOIL        = (140, 100,  60)
SOIL_DARK   = (100,  70,  40)
WATER       = ( 70, 170, 205)
WATER_LIGHT = (130, 205, 225)
STONE       = (160, 155, 145)
PATH        = (210, 190, 150)
SAND        = (220, 200, 140)

LEAF_GREEN  = ( 50, 200,  80)
LEAF_DARK   = ( 30, 140,  50)
FLOWER_Y    = (255, 220,  60)
FLOWER_R    = (230,  80,  80)
FLOWER_P    = (200, 100, 220)
SOLAR_GOLD  = (255, 200,  30)
SOLAR_DARK  = (180, 130,  10)
PANEL_BLUE  = ( 60, 100, 200)

PLAYER_SKIN = (240, 200, 150)
PLAYER_COAT = ( 70, 160,  90)
PLAYER_HAT  = ( 50, 120,  60)

NPC_PALETTES = [
    ((230,160,120), ( 80, 60,160), ( 60, 40,120)),
    ((200,170,140), (180, 80, 60), (140, 50, 40)),
    ((250,210,170), ( 60,130,160), ( 40, 90,120)),
    ((220,180,130), (160,120, 50), (120, 90, 30)),
    ((180,140,110), ( 80,150, 80), ( 50,110, 50)),
    ((240,190,150), (120, 60,140), ( 90, 40,110)),
]

UI_ACCENT   = (120, 220,  80)
UI_TEXT     = (240, 255, 220)
WHITE       = (255, 255, 255)
BLACK       = (  0,   0,   0)

# ── Constants ──────────────────────────────────────────────────────────────────
TILE  = 48
COLS  = 80
ROWS  = 60
W     = 1280
H     = 720
FPS   = 60

T_GRASS = 0
T_SOIL  = 1
T_WATER = 2
T_PATH  = 3
T_STONE = 4
T_SAND  = 5

O_NONE   = 0
O_SEED   = 1
O_SPROUT = 2
O_PLANT  = 3
O_FLOWER = 4
O_SOLAR  = 5
O_TREE   = 6

WALKABLE = {T_GRASS, T_PATH, T_SOIL, T_SAND}

NPC_NAMES = ["Mira","Cael","Saya","Finn","Zola","Rook","Lysa","Oren","Bex","Thorn","Rue","Dax"]
NPC_LINES = [
    ["The solar grids hum beautifully today!", "Plant more seeds, friend!", "Every flower feeds the city."],
    ["I heard the eastern forest is thriving.", "We built this village tile by tile.", "Can you feel the sun's energy?"],
    ["My garden grew three new flowers today!", "Water is life — protect the rivers.", "Solar panels never sleep."],
    ["The old paths lead to hidden groves.", "I trade seeds for energy crystals.", "Nature always finds a way."],
    ["We are the stewards of this land.", "Build wisely, friend.", "Even stone has its place here."],
    ["The bees have returned to the east meadow!", "More solar means more power for all.", "Plant, harvest, repeat."],
    ["I dream of a city wrapped in vines.", "Every seed is a promise to the future.", "Walk the paths gently."],
    ["The river sings louder after the rains.", "Have you explored the stone hills yet?", "Share your harvest!"],
    ["Solarpunk is not a dream — it is practice.", "We tend this land together.", "Rest by the river sometime."],
    ["The wind carries seeds to new places.", "One flower at a time, friend.", "Have you seen the northern grove?"],
    ["Energy flows where intention goes.", "I built my solar panel last spring.", "The soil is rich here."],
    ["All roads lead back to the garden.", "Walk slowly, notice everything.", "Try planting near the river."],
]

# ── Helpers ────────────────────────────────────────────────────────────────────
def lerp(a, b, t): return a + (b - a) * t
def clamp(v, lo, hi): return max(lo, min(hi, v))
def dist(ax, ay, bx, by): return math.hypot(ax - bx, ay - by)
def cc(v): return clamp(int(v), 0, 255)


# ── World ──────────────────────────────────────────────────────────────────────
@dataclass
class Cell:
    tile:   int   = T_GRASS
    obj:    int   = O_NONE
    growth: float = 0.0
    energy: float = 0.0
    color_variant: int = 0


class World:
    def __init__(self):
        self.grid = [[Cell() for _ in range(COLS)] for _ in range(ROWS)]
        self.ox = random.uniform(0, 999)
        self.oy = random.uniform(0, 999)
        self._generate()

    def _noise(self, c, r):
        x, y = c + self.ox, r + self.oy
        return (math.sin(x * 0.18 + y * 0.14) * 0.40 +
                math.sin(x * 0.07 - y * 0.11) * 0.35 +
                math.sin((x + y) * 0.09) * 0.25 +
                math.sin(x * 0.31)        * 0.15 +
                math.sin(y * 0.27)        * 0.15)

    def _generate(self):
        # Base terrain
        for r in range(ROWS):
            for c in range(COLS):
                cell = self.grid[r][c]
                cell.color_variant = random.randint(0, 20)
                n = self._noise(c, r)
                if   n < -0.38: cell.tile = T_WATER
                elif n < -0.20: cell.tile = T_SAND
                elif n < -0.05: cell.tile = T_SOIL
                elif n >  0.45: cell.tile = T_STONE
                else:           cell.tile = T_GRASS

        # Rivers (2 winding)
        for _ in range(2):
            rc = random.randint(6, COLS - 7)
            for r in range(ROWS):
                for dc in range(-1, 2):
                    cc2 = clamp(rc + dc, 0, COLS - 1)
                    self.grid[r][cc2].tile = T_WATER
                rc = clamp(rc + random.randint(-2, 2), 4, COLS - 5)

        # Roads (3 winding)
        for _ in range(3):
            pc = random.randint(5, COLS - 6)
            for r in range(ROWS):
                for dc in range(-1, 2):
                    cc2 = clamp(pc + dc, 0, COLS - 1)
                    if self.grid[r][cc2].tile != T_WATER:
                        self.grid[r][cc2].tile = T_PATH
                pc = clamp(pc + random.randint(-1, 1), 5, COLS - 6)

        # Village clusters (6)
        for _ in range(6):
            vr = random.randint(5, ROWS - 6)
            vc = random.randint(5, COLS - 6)
            for dr in range(-4, 5):
                for dc in range(-4, 5):
                    rr, cc2 = vr + dr, vc + dc
                    if 0 <= rr < ROWS and 0 <= cc2 < COLS:
                        cell = self.grid[rr][cc2]
                        if cell.tile == T_WATER:
                            continue
                        if abs(dr) <= 1 and abs(dc) <= 1:
                            cell.tile = T_PATH
                        elif cell.tile == T_GRASS:
                            cell.tile = T_SOIL

        # Trees (150)
        for _ in range(150):
            r, c = random.randint(1, ROWS-2), random.randint(1, COLS-2)
            cell = self.grid[r][c]
            if cell.tile == T_GRASS and cell.obj == O_NONE:
                cell.obj = O_TREE

        # Solar panels (30)
        for _ in range(30):
            r, c = random.randint(1, ROWS-2), random.randint(1, COLS-2)
            cell = self.grid[r][c]
            if cell.tile in (T_GRASS, T_SOIL) and cell.obj == O_NONE:
                cell.obj = O_SOLAR
                cell.energy = random.uniform(0.2, 1.0)

        # Flowers (80)
        for _ in range(80):
            r, c = random.randint(1, ROWS-2), random.randint(1, COLS-2)
            cell = self.grid[r][c]
            if cell.tile in (T_GRASS, T_SOIL) and cell.obj == O_NONE:
                cell.obj = O_FLOWER
                cell.color_variant = random.randint(0, 20)

    def update(self, dt):
        for r in range(ROWS):
            for c in range(COLS):
                cell = self.grid[r][c]
                if cell.obj in (O_SEED, O_SPROUT, O_PLANT):
                    cell.growth = min(1.0, cell.growth + dt * 0.06)
                    if   cell.growth >= 1.00: cell.obj = O_FLOWER
                    elif cell.growth >= 0.66: cell.obj = O_PLANT
                    elif cell.growth >= 0.33: cell.obj = O_SPROUT
                if cell.obj == O_SOLAR:
                    cell.energy = min(1.0, cell.energy + dt * 0.04)

    def get(self, r, c):
        if 0 <= r < ROWS and 0 <= c < COLS:
            return self.grid[r][c]
        return None

    def walkable(self, r, c):
        cell = self.get(r, c)
        return cell is not None and cell.tile in WALKABLE


# ── Camera ─────────────────────────────────────────────────────────────────────
class Camera:
    def __init__(self):
        self.x = self.y = 0.0

    def update(self, px, py, dt):
        tx = clamp(px - W//2, 0, COLS*TILE - W)
        ty = clamp(py - H//2, 0, ROWS*TILE - H)
        self.x = lerp(self.x, tx, min(1.0, dt * 8))
        self.y = lerp(self.y, ty, min(1.0, dt * 8))

    def w2s(self, wx, wy):
        return wx - int(self.x), wy - int(self.y)


# ── NPC ────────────────────────────────────────────────────────────────────────
class NPC:
    SPEED     = 50.0
    TALK_DIST = TILE * 1.8

    def __init__(self, world: World, idx: int):
        for _ in range(300):
            r = random.randint(2, ROWS-3)
            c = random.randint(2, COLS-3)
            if world.walkable(r, c):
                self.px = float(c * TILE + TILE//2)
                self.py = float(r * TILE + TILE//2)
                break
        else:
            self.px = float(COLS//2 * TILE)
            self.py = float(ROWS//2 * TILE)

        ni = idx % len(NPC_NAMES)
        self.name     = NPC_NAMES[ni]
        self.dialogues = NPC_LINES[ni % len(NPC_LINES)]
        self.dial_idx = 0
        skin, coat, hat = NPC_PALETTES[idx % len(NPC_PALETTES)]
        self.skin_col = skin
        self.coat_col = coat
        self.hat_col  = hat

        self.target_px   = self.px
        self.target_py   = self.py
        self.wander_t    = random.uniform(1, 4)
        self.facing      = "down"
        self.anim_t      = 0.0
        self.moving      = False
        self.talking     = False
        self.talk_timer  = 0.0
        self.current_line = ""

    def update(self, world: World, dt):
        if self.talking:
            self.talk_timer -= dt
            if self.talk_timer <= 0:
                self.talking = False
            return

        self.wander_t -= dt
        if self.wander_t <= 0:
            self.wander_t = random.uniform(2, 6)
            tr = clamp(int(self.py//TILE) + random.randint(-6,6), 1, ROWS-2)
            tc = clamp(int(self.px//TILE) + random.randint(-6,6), 1, COLS-2)
            if world.walkable(tr, tc):
                self.target_px = tc * TILE + TILE//2
                self.target_py = tr * TILE + TILE//2

        ddx = self.target_px - self.px
        ddy = self.target_py - self.py
        d   = math.hypot(ddx, ddy)
        self.moving = d > 4
        if self.moving:
            self.anim_t += dt
            step = self.SPEED * dt
            nx = self.px + (ddx/d)*step
            ny = self.py + (ddy/d)*step
            nr, nc = int(ny//TILE), int(nx//TILE)
            if world.walkable(nr, nc):
                self.px, self.py = nx, ny
            else:
                self.target_px, self.target_py = self.px, self.py
                self.wander_t = 0
            self.facing = ("right" if ddx>0 else "left") if abs(ddx)>abs(ddy) \
                     else ("down"  if ddy>0 else "up")

    def talk(self):
        self.talking      = True
        self.talk_timer   = 3.5
        self.current_line = self.dialogues[self.dial_idx % len(self.dialogues)]
        self.dial_idx    += 1
        return f"{self.name}: \"{self.current_line}\""


# ── Particles ───────────────────────────────────────────────────────────────────
class Particles:
    def __init__(self): self.pool = []

    def emit(self, x, y, color, count=8, speed=60):
        for _ in range(count):
            a = random.uniform(0, math.pi*2)
            s = random.uniform(speed*0.4, speed)
            self.pool.append({"x":x,"y":y,"vx":math.cos(a)*s,
                               "vy":math.sin(a)*s-random.uniform(20,60),
                               "color":color,"size":random.randint(3,7),"life":1.0})

    def update(self, dt):
        for p in self.pool:
            p["x"]+=p["vx"]*dt; p["y"]+=p["vy"]*dt
            p["vy"]+=80*dt;      p["life"]-=dt*1.5
        self.pool=[p for p in self.pool if p["life"]>0]


# ── Player ──────────────────────────────────────────────────────────────────────
class Player:
    SPEED = 200.0

    def __init__(self, world: World):
        sr, sc = ROWS//2, COLS//2
        sr2, sc2 = sr, sc
        found = False
        for radius in range(max(ROWS, COLS)):
            for dr in range(-radius, radius+1):
                for dc in range(-radius, radius+1):
                    if abs(dr) != radius and abs(dc) != radius: continue
                    rr, rc = sr+dr, sc+dc
                    if 0 <= rr < ROWS and 0 <= rc < COLS and world.walkable(rr, rc):
                        sr2, sc2 = rr, rc; found = True; break
                if found: break
            if found: break

        self.px       = float(sc2 * TILE + TILE//2)
        self.py       = float(sr2 * TILE + TILE//2)
        self.facing   = "down"
        self.anim_t   = 0.0
        self.moving   = False
        self.energy   = 20.0
        self.seeds    = 15
        self.selected = 1

    def move(self, keys, world: World, dt):
        dx = dy = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= 1; self.facing = "left"
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1; self.facing = "right"
        if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= 1; self.facing = "up"
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += 1; self.facing = "down"
        if dx and dy: dx *= 0.707; dy *= 0.707
        self.moving = bool(dx or dy)
        if self.moving: self.anim_t += dt

        def blocked(x, y):
            r, c = int(y//TILE), int(x//TILE)
            cell = world.get(r, c)
            return cell is None or cell.tile not in WALKABLE

        nx = self.px + dx * self.SPEED * dt
        ny = self.py + dy * self.SPEED * dt
        if not blocked(nx, self.py): self.px = nx
        if not blocked(self.px, ny): self.py = ny
        self.px = clamp(self.px, TILE, (COLS-1)*TILE)
        self.py = clamp(self.py, TILE, (ROWS-1)*TILE)

    def interact(self, world: World, particles: Particles, npcs: list):
        # NPC talk
        for npc in npcs:
            if dist(self.px, self.py, npc.px, npc.py) < NPC.TALK_DIST:
                return npc.talk()

        r, c = int(self.py//TILE), int(self.px//TILE)
        cell = world.get(r, c)
        if not cell: return None
        sx, sy = c*TILE+TILE//2, r*TILE+TILE//2

        if self.selected == 1:
            if cell.tile in (T_GRASS,T_SOIL,T_SAND) and cell.obj==O_NONE and self.seeds>0:
                cell.obj=O_SEED; cell.growth=0.0
                if cell.tile==T_GRASS: cell.tile=T_SOIL
                self.seeds-=1; particles.emit(sx,sy,LEAF_GREEN,10)
                return "Seed planted! 🌱"
        elif self.selected == 2:
            if cell.tile in (T_GRASS,T_SOIL) and cell.obj==O_NONE and self.energy>=10:
                cell.obj=O_SOLAR; cell.energy=0.0
                self.energy-=10; particles.emit(sx,sy,SOLAR_GOLD,12)
                return "Solar panel placed! ☀"
        elif self.selected == 3:
            if cell.tile in (T_GRASS,T_SOIL,T_SAND) and cell.obj==O_NONE:
                cell.tile=T_PATH; particles.emit(sx,sy,PATH,6)
                return "Path laid!"
        elif self.selected == 4:
            if cell.obj==O_FLOWER:
                particles.emit(sx,sy,FLOWER_Y,15)
                self.seeds+=2; cell.obj=O_NONE
                return "Harvested flower! +2 seeds 🌼"
            elif cell.obj!=O_NONE:
                cell.obj=O_NONE; cell.growth=0.0
                return "Cleared!"
        return None

    def harvest_solar(self, world: World, particles: Particles):
        total = 0.0
        for r in range(ROWS):
            for c in range(COLS):
                cell = world.grid[r][c]
                if cell.obj==O_SOLAR and cell.energy>0:
                    total+=cell.energy*20
                    particles.emit(c*TILE+TILE//2, r*TILE+TILE//2, SOLAR_GOLD, 5)
                    cell.energy=0.0
        self.energy=min(self.energy+total, 300.0)
        return f"Harvested {int(total)} energy! ⚡" if total>0 else None


# ── Renderer ───────────────────────────────────────────────────────────────────
class Renderer:
    def __init__(self, screen, world: World):
        self.screen = screen
        self.world  = world
        self.font_big   = pygame.font.SysFont("monospace", 24, bold=True)
        self.font_med   = pygame.font.SysFont("monospace", 16)
        self.font_small = pygame.font.SysFont("monospace", 13)
        self._anim = 0.0
        # Pre-render minimap surface
        self._mm_surf = pygame.Surface((160, 120))
        self._mm_dirty = True

    def update(self, dt):
        self._anim += dt

    def draw_tile(self, cell: Cell, sx, sy):
        t, v = cell.tile, cell.color_variant
        if t == T_GRASS:
            col = (cc(GRASS[0]-v), cc(GRASS[1]+v//2), cc(GRASS[2]-v//2))
            pygame.draw.rect(self.screen, col, (sx,sy,TILE,TILE))
            for i in range(3):
                pygame.draw.circle(self.screen, GRASS_DARK,
                    (sx+(v*3+i*14)%TILE, sy+(v*2+i*11)%TILE), 2)
        elif t == T_SOIL:
            pygame.draw.rect(self.screen,
                (cc(SOIL[0]+v//2),cc(SOIL[1]-v//3),cc(SOIL[2]-v//4)), (sx,sy,TILE,TILE))
        elif t == T_WATER:
            wave = math.sin(self._anim*2+(sx+sy)*0.02)*5
            pygame.draw.rect(self.screen, WATER, (sx,sy,TILE,TILE))
            pygame.draw.rect(self.screen, WATER_LIGHT, (sx+4,sy+int(6+wave),TILE-8,4))
        elif t == T_PATH:
            pygame.draw.rect(self.screen, PATH, (sx,sy,TILE,TILE))
            pygame.draw.rect(self.screen, (190,170,130), (sx+2,sy+2,TILE-4,TILE-4), 1)
        elif t == T_STONE:
            pygame.draw.rect(self.screen, STONE, (sx,sy,TILE,TILE))
            pygame.draw.rect(self.screen, (130,125,115), (sx+6,sy+6,18,14))
            pygame.draw.rect(self.screen, (130,125,115), (sx+28,sy+20,14,18))
        elif t == T_SAND:
            pygame.draw.rect(self.screen,
                (cc(SAND[0]+v//3),cc(SAND[1]+v//4),cc(SAND[2]-v//3)), (sx,sy,TILE,TILE))

    def draw_object(self, cell: Cell, sx, sy):
        o  = cell.obj
        cx = sx + TILE//2
        cy = sy + TILE//2

        if o == O_SEED:
            pygame.draw.circle(self.screen, SOIL_DARK, (cx, cy+10), 4)
            pygame.draw.circle(self.screen, (200,180,100), (cx, cy+10), 2)

        elif o == O_SPROUT:
            h = int(12 * cell.growth / 0.65)
            pygame.draw.line(self.screen, LEAF_DARK, (cx,cy+14),(cx,cy+14-h), 2)
            pygame.draw.ellipse(self.screen, LEAF_GREEN, (cx-6,cy+8-h,12,7))

        elif o == O_PLANT:
            pygame.draw.line(self.screen, LEAF_DARK, (cx,cy+14),(cx,cy-2), 2)
            for i,(ddx,ddy) in enumerate([(-8,4),(8,4),(-6,-4),(6,-4)]):
                col = LEAF_GREEN if i%2==0 else LEAF_DARK
                pygame.draw.ellipse(self.screen, col, (cx+ddx-7,cy+ddy-4,14,8))

        elif o == O_FLOWER:
            pygame.draw.line(self.screen, LEAF_DARK, (cx,cy+14),(cx,cy-4), 2)
            pygame.draw.ellipse(self.screen, LEAF_GREEN, (cx-10,cy+2,12,7))
            pygame.draw.ellipse(self.screen, LEAF_GREEN, (cx,cy+2,12,7))
            fc = [FLOWER_Y, FLOWER_R, FLOWER_P][cell.color_variant % 3]
            sway = math.sin(self._anim*2+sx*0.1)*2
            for ang in range(0,360,60):
                rad = math.radians(ang)
                pygame.draw.circle(self.screen, fc,
                    (cx+int(math.cos(rad)*6+sway), cy-6+int(math.sin(rad)*6)), 4)
            pygame.draw.circle(self.screen, SOLAR_GOLD, (cx,cy-6), 4)

        elif o == O_TREE:
            pygame.draw.rect(self.screen, (100,70,40), (cx-4,cy+4,8,14))
            sway = math.sin(self._anim*1.2+sx*0.08)*2
            for i,(r2,yoff) in enumerate([(18,0),(14,-10),(10,-18)]):
                shade = (cc(LEAF_GREEN[0]-i*10),cc(LEAF_GREEN[1]-i*8),cc(LEAF_GREEN[2]-i*5))
                pygame.draw.circle(self.screen, shade, (cx+int(sway),cy+yoff), r2)

        elif o == O_SOLAR:
            pygame.draw.rect(self.screen, STONE, (cx-2,cy+4,4,16))
            glow = abs(math.sin(self._anim*1.5))*20
            pc = (cc(PANEL_BLUE[0]+glow),cc(PANEL_BLUE[1]+glow),PANEL_BLUE[2])
            pygame.draw.rect(self.screen, pc,       (cx-14,cy-12,28,16))
            pygame.draw.rect(self.screen, SOLAR_GOLD,(cx-14,cy-12,28,16), 2)
            for i in range(1,4):
                pygame.draw.line(self.screen,SOLAR_DARK,(cx-14+i*7,cy-12),(cx-14+i*7,cy+4))
            bw = int(26*cell.energy)
            pygame.draw.rect(self.screen,(40,40,40),(cx-13,cy+8,26,5))
            pygame.draw.rect(self.screen,SOLAR_GOLD,(cx-13,cy+8,bw,5))

    def _draw_char(self, cx, cy, facing, anim_t, moving,
                   skin, coat, hat, name=None, talking=False, line=""):
        bob = int(math.sin(anim_t*12)*2) if moving else 0
        # Shadow
        shad = pygame.Surface((28,8), pygame.SRCALPHA)
        shad.fill((0,0,0,50))
        self.screen.blit(shad, (cx-14, cy+36+bob))
        # Body
        pygame.draw.rect(self.screen, coat, (cx-12,cy+20+bob,24,22))
        # Head
        pygame.draw.circle(self.screen, skin, (cx,cy+16+bob), 9)
        # Hat
        pygame.draw.rect(self.screen, hat, (cx-10,cy+7+bob,20,6))
        pygame.draw.rect(self.screen, hat, (cx-8, cy+3+bob,16,6))
        # Eye
        ex = cx-3 if facing=="left" else cx+3 if facing=="right" else cx
        pygame.draw.circle(self.screen, BLACK, (ex,cy+15+bob), 2)
        # Arms
        arm = int(math.sin(anim_t*12)*5) if moving else 0
        pygame.draw.line(self.screen, coat, (cx-12,cy+22+bob),(cx-18,cy+30+bob+arm), 4)
        pygame.draw.line(self.screen, coat, (cx+12,cy+22+bob),(cx+18,cy+30+bob-arm), 4)
        # Legs
        leg = int(math.sin(anim_t*12)*6) if moving else 0
        pygame.draw.line(self.screen, hat,  (cx-5,cy+42+bob),(cx-7,cy+50+bob+leg), 4)
        pygame.draw.line(self.screen, hat,  (cx+5,cy+42+bob),(cx+7,cy+50+bob-leg), 4)
        # Name tag
        if name:
            nt = self.font_small.render(name, True, WHITE)
            nw = nt.get_width()
            ns = pygame.Surface((nw+8,16), pygame.SRCALPHA)
            ns.fill((0,0,0,130))
            self.screen.blit(ns, (cx-nw//2-4, cy-14+bob))
            self.screen.blit(nt, (cx-nw//2,   cy-12+bob))
        # Speech bubble
        if talking and line:
            words = line.split()
            lines, cur = [], ""
            for w in words:
                if len(cur)+len(w)+1 > 24: lines.append(cur.strip()); cur = w+" "
                else: cur += w+" "
            if cur.strip(): lines.append(cur.strip())
            lh = 16
            bw2 = max((len(l) for l in lines), default=4)*8+14
            bh2 = len(lines)*lh+10
            bx = cx - bw2//2
            by = cy - bh2 - 22 + bob
            bub = pygame.Surface((bw2,bh2), pygame.SRCALPHA)
            bub.fill((240,255,220,220))
            pygame.draw.rect(bub, (80,160,80), (0,0,bw2,bh2), 2)
            self.screen.blit(bub, (bx,by))
            pygame.draw.polygon(self.screen, (240,255,220),
                [(cx-4,by+bh2),(cx+4,by+bh2),(cx,by+bh2+8)])
            for i,l in enumerate(lines):
                lt = self.font_small.render(l, True, (20,60,20))
                self.screen.blit(lt, (bx+7, by+5+i*lh))

    def draw_player(self, px, py, facing, anim_t, moving):
        sx, sy = px, py - TILE//2
        self._draw_char(sx, sy, facing, anim_t, moving,
                        PLAYER_SKIN, PLAYER_COAT, PLAYER_HAT)

    def draw_npc(self, npc, cam: Camera):
        sx, sy = cam.w2s(int(npc.px), int(npc.py) - TILE//2)
        self._draw_char(sx, sy, npc.facing, npc.anim_t, npc.moving,
                        npc.skin_col, npc.coat_col, npc.hat_col,
                        name=npc.name, talking=npc.talking,
                        line=npc.current_line if npc.talking else "")

    def draw_particles(self, pool):
        for p in pool:
            a = int(255*p["life"])
            s = pygame.Surface((p["size"]*2,p["size"]*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p["color"],a), (p["size"],p["size"]), p["size"])
            self.screen.blit(s, (int(p["x"]-p["size"]),int(p["y"]-p["size"])))

    def draw_minimap(self, player_px, player_py):
        mm_w, mm_h = 160, 120
        mm_x, mm_y = W - mm_w - 10, H - mm_h - 10
        if self._mm_dirty:
            self._mm_surf.fill((10,20,10))
            cw = mm_w / COLS
            ch = mm_h / ROWS
            TCOLS = {T_WATER:(50,130,190), T_GRASS:(55,120,50),
                     T_PATH:(150,130,90), T_STONE:(110,105,100),
                     T_SAND:(170,150,90), T_SOIL:(110,80,45)}
            for r in range(ROWS):
                for c in range(COLS):
                    tile = self.world.grid[r][c].tile
                    col = TCOLS.get(tile, (60,100,55))
                    pygame.draw.rect(self._mm_surf, col,
                        (int(c*cw), int(r*ch), max(1,int(cw)+1), max(1,int(ch)+1)))
            self._mm_dirty = False
        self.screen.blit(self._mm_surf, (mm_x, mm_y))
        # Player dot
        pdx = int(player_px / (COLS*TILE) * mm_w)
        pdy = int(player_py / (ROWS*TILE) * mm_h)
        pygame.draw.circle(self.screen, (255,80,80), (mm_x+pdx, mm_y+pdy), 3)
        pygame.draw.rect(self.screen, UI_ACCENT, (mm_x, mm_y, mm_w, mm_h), 2)
        label = self.font_small.render("MAP", True, UI_ACCENT)
        self.screen.blit(label, (mm_x+4, mm_y+2))

    def draw_ui(self, energy, selected, seeds, tooltip_text, npc_nearby):
        # Energy bar
        bar = pygame.Surface((265,36), pygame.SRCALPHA)
        bar.fill((20,40,20,190))
        self.screen.blit(bar, (10,10))
        pygame.draw.rect(self.screen, UI_ACCENT, (10,10,265,36), 2)
        self.screen.blit(self.font_med.render("☀ ENERGY", True, SOLAR_GOLD),(16,16))
        fill = int(230 * min(energy/300.0, 1.0))
        pygame.draw.rect(self.screen,(40,60,40),(95,18,170,20))
        pygame.draw.rect(self.screen, SOLAR_GOLD if energy>30 else FLOWER_R,(95,18,fill,20))
        self.screen.blit(self.font_med.render(f"{int(energy)}", True, UI_TEXT),(228,18))

        # Seeds
        ss = pygame.Surface((155,34), pygame.SRCALPHA)
        ss.fill((20,40,20,190))
        self.screen.blit(ss,(10,52))
        pygame.draw.rect(self.screen, LEAF_GREEN,(10,52,155,34),2)
        self.screen.blit(self.font_med.render(f"Seeds: {seeds}", True, UI_TEXT),(16,60))

        # NPC nearby hint
        if npc_nearby:
            hint = self.font_med.render("[ E ] Talk to villager", True, SOLAR_GOLD)
            hs = pygame.Surface((hint.get_width()+12,26), pygame.SRCALPHA)
            hs.fill((20,40,20,200))
            self.screen.blit(hs,(10,92))
            self.screen.blit(hint,(16,95))

        # Hotbar
        items=[("1","Seed",LEAF_GREEN),("2","Solar",SOLAR_GOLD),("3","Path",PATH),("4","Clear",STONE)]
        hx = W//2 - len(items)*38
        hy = H - 68
        for i,(key,name,col) in enumerate(items):
            bx2 = hx + i*76
            sel = (i+1)==selected
            bg = pygame.Surface((72,52),pygame.SRCALPHA)
            bg.fill((60,120,40,230) if sel else (25,50,25,210))
            self.screen.blit(bg,(bx2,hy))
            pygame.draw.rect(self.screen, UI_ACCENT if sel else (55,95,55),(bx2,hy,72,52),2 if sel else 1)
            self.screen.blit(self.font_med.render(f"[{key}]",True,col),(bx2+6,hy+6))
            self.screen.blit(self.font_small.render(name,True,UI_TEXT),(bx2+6,hy+28))

        # Tooltip
        if tooltip_text:
            tp = self.font_med.render(tooltip_text, True, UI_TEXT)
            tw = tp.get_width()+16
            ts = pygame.Surface((tw,30),pygame.SRCALPHA)
            ts.fill((20,40,20,210))
            self.screen.blit(ts,(W//2-tw//2, H-118))
            self.screen.blit(tp,(W//2-tw//2+8, H-113))

        # Title
        title = self.font_big.render("SOLARPUNK: Seeds of Tomorrow", True,(75,175,75))
        self.screen.blit(title,(W-title.get_width()-12,10))

        # Controls hint bottom-left
        hints = ["WASD:Move  E:Interact  SPACE:Harvest  1-4:Select"]
        for i, h in enumerate(hints):
            ht = self.font_small.render(h, True, (150,220,130))
            self.screen.blit(ht, (10, H - 22 + i*16))


# ── Tooltip ─────────────────────────────────────────────────────────────────────
class Tooltip:
    def __init__(self): self.text=""; self.timer=0.0
    def set(self, t): self.text=t; self.timer=3.0
    def update(self, dt): self.timer=max(0,self.timer-dt)
    def get(self): return self.text if self.timer>0 else ""


# ── Main ────────────────────────────────────────────────────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Solarpunk: Seeds of Tomorrow")
    clock = pygame.time.Clock()

    world     = World()
    camera    = Camera()
    renderer  = Renderer(screen, world)
    particles = Particles()
    player    = Player(world)
    tooltip   = Tooltip()
    npcs      = [NPC(world, i) for i in range(12)]

    camera.x = clamp(player.px - W//2, 0, COLS*TILE - W)
    camera.y = clamp(player.py - H//2, 0, ROWS*TILE - H)

    running = True
    while running:
        dt = min(clock.tick(FPS)/1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT: running=False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: running=False
                elif event.key == pygame.K_e:
                    msg = player.interact(world, particles, npcs)
                    if msg: tooltip.set(msg)
                elif event.key == pygame.K_SPACE:
                    msg = player.harvest_solar(world, particles)
                    if msg: tooltip.set(msg)
                elif event.key == pygame.K_1: player.selected=1
                elif event.key == pygame.K_2: player.selected=2
                elif event.key == pygame.K_3: player.selected=3
                elif event.key == pygame.K_4: player.selected=4

        keys = pygame.key.get_pressed()
        player.move(keys, world, dt)
        camera.update(int(player.px), int(player.py), dt)
        world.update(dt)
        particles.update(dt)
        renderer.update(dt)
        tooltip.update(dt)
        for npc in npcs: npc.update(world, dt)
        player.energy = min(player.energy + dt*0.4, 300.0)

        # ── Draw ───────────────────────────────────────────────────────────────
        screen.fill(SKY)

        cam_c0 = max(0, int(camera.x//TILE))
        cam_r0 = max(0, int(camera.y//TILE))
        cam_c1 = min(COLS, cam_c0 + W//TILE + 2)
        cam_r1 = min(ROWS, cam_r0 + H//TILE + 2)

        for r in range(cam_r0, cam_r1):
            for c in range(cam_c0, cam_c1):
                cell = world.grid[r][c]
                sx, sy = camera.w2s(c*TILE, r*TILE)
                renderer.draw_tile(cell, sx, sy)
                if cell.obj != O_NONE:
                    renderer.draw_object(cell, sx, sy)

        renderer.draw_particles(particles.pool)

        # NPCs
        for npc in npcs:
            nsx, nsy = camera.w2s(int(npc.px), int(npc.py))
            if -TILE*2 < nsx < W+TILE*2 and -TILE*2 < nsy < H+TILE*2:
                renderer.draw_npc(npc, camera)

        # Player
        psx, psy = camera.w2s(int(player.px), int(player.py))
        renderer.draw_player(psx, psy, player.facing,
                             player.anim_t if player.moving else 0,
                             player.moving)

        # Tile highlight
        r2, c2 = int(player.py//TILE), int(player.px//TILE)
        hsx, hsy = camera.w2s(c2*TILE, r2*TILE)
        hl = pygame.Surface((TILE,TILE), pygame.SRCALPHA)
        hl.fill((255,255,200,35))
        screen.blit(hl, (hsx,hsy))
        pygame.draw.rect(screen, (200,255,150), (hsx,hsy,TILE,TILE), 2)

        npc_nearby = any(dist(player.px,player.py,n.px,n.py) < NPC.TALK_DIST for n in npcs)
        renderer.draw_ui(player.energy, player.selected, player.seeds,
                         tooltip.get(), npc_nearby)
        renderer.draw_minimap(player.px, player.py)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()