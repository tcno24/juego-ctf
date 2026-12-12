
# =============================================================================
# main.py ── CTF TPS para el navegador (pygbag)
# -----------------------------------------------------------------------------
# Este archivo junta en uno solo los 4 archivos de la carpeta CTF_TPS_2.0:
#
#   CTF_TPS.py            → función main() al final del archivo
#                           (muestra el menú y luego lanza el modo elegido)
#   C_menu.py             → sección "MENÚ"  (run_menu)
#   ctf_tps_base.py       → sección "JUEGO" (modo "clasico")
#   CTF_TPS_CN_SENTRYS.py → es igual al base + la clase Sentry (modo "automata")
#
# Las reglas, los números y los textos son los mismos que en tu código.
# Cada cambio hecho para que funcione en el navegador está marcado con:  # WEB:
# =============================================================================

import asyncio          # WEB: pygbag necesita ciclos asíncronos (await asyncio.sleep(0))
from pathlib import Path
from pygame import *
from random import choice
import math


# ─── Directorio base ──────────────────────────────────────────────────────────
# WEB: en el navegador a veces no existe __file__; entonces usamos la carpeta actual.
try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:
    BASE_DIR = Path(".")

# ─── Resolución del juego ─────────────────────────────────────────────────────
# WEB: ya no hay ventana que cambie de tamaño. Dibujamos directo en un lienzo de
# 1920x1080 y la página web lo agranda o achica para que quepa en la pantalla.
# Por eso se quitaron best_window_size(), update_viewport(), _mouse_to_virtual()
# y el smoothscale de cada cuadro (en el navegador eran lentos e innecesarios).
BASE_WIDTH = 1920
BASE_HEIGHT = 1080
BASE_SIZE = (BASE_WIDTH, BASE_HEIGHT)
FPS = 60

pantalla = None  # WEB: la única superficie de dibujo (antes: screen + window)


# ─── Fuentes ──────────────────────────────────────────────────────────────────
_fuentes = {}


def get_font(nombre, tam, negrita=False):
    """WEB: crea cada fuente una sola vez y la reutiliza.
    Tu código creaba font.SysFont(...) en cada cuadro; en el navegador eso
    hace muy lento el juego. El resultado en pantalla es el mismo."""
    clave = (nombre, tam, negrita)
    if clave not in _fuentes:
        _fuentes[clave] = font.SysFont(nombre, tam, bold=negrita)
    return _fuentes[clave]


# ══════════════════════════════════════════════════════════════════════════════
#  MENÚ  (viene de C_menu.py)
# ══════════════════════════════════════════════════════════════════════════════

MENU_BG_IMAGE = "menu_fondo.png"

# ─── Paleta de colores ────────────────────────────────────────────────────────
C_TITLE        = (255, 220,  50)
C_SUBTITLE     = (210, 210, 210)
C_MODE_LABEL   = (180, 200, 255)
C_BTN_IDLE     = ( 20,  40,  85, 200)
C_BTN_HOVER    = ( 55, 100, 190, 235)
C_BTN_BORDER   = (100, 160, 255)
C_BTN_TXT      = (255, 255, 255)
C_BTN_TXT_HOV  = (255, 255, 180)

# ─── Estados del menú ─────────────────────────────────────────────────────────
S_MODE  = "mode"
S_LEVEL = "level"

# ─── Velocidad del fundido ────────────────────────────────────────────────────
FADE_SPEED = 15


def _rounded_rect(surface, color, rect, radius, width=0):
    """Dibuja un rectángulo con esquinas redondeadas (igual que en C_menu.py)."""
    x, y, w, h = rect
    radius = min(radius, w // 2, h // 2)

    if width == 0:
        draw.rect(surface, color, (x + radius, y,          w - 2 * radius, h))
        draw.rect(surface, color, (x,          y + radius, w,              h - 2 * radius))
        draw.circle(surface, color, (x + radius,         y + radius),          radius)
        draw.circle(surface, color, (x + w - radius - 1, y + radius),          radius)
        draw.circle(surface, color, (x + radius,         y + h - radius - 1),  radius)
        draw.circle(surface, color, (x + w - radius - 1, y + h - radius - 1),  radius)
    else:
        draw.line(surface, color, (x + radius, y),          (x + w - radius, y),          width)
        draw.line(surface, color, (x + radius, y + h - 1),  (x + w - radius, y + h - 1),  width)
        draw.line(surface, color, (x,          y + radius),  (x,          y + h - radius), width)
        draw.line(surface, color, (x + w - 1,  y + radius),  (x + w - 1,  y + h - radius), width)
        draw.arc(surface, color, (x,                  y,                  radius * 2, radius * 2), 1.5708, 3.1416, width)
        draw.arc(surface, color, (x + w - radius * 2, y,                  radius * 2, radius * 2), 0,      1.5708, width)
        draw.arc(surface, color, (x,                  y + h - radius * 2, radius * 2, radius * 2), 3.1416, 4.7124, width)
        draw.arc(surface, color, (x + w - radius * 2, y + h - radius * 2, radius * 2, radius * 2), 4.7124, 6.2832, width)


class _Button:
    """Botón con panel semitransparente y esquinas redondeadas."""

    def __init__(self, cx, cy, w, h, label):
        self._base_rect = Rect(cx - w // 2, cy - h // 2, w, h)
        self.label   = label
        self.hovered = False

    def update(self, virtual_mouse):
        self.hovered = self._base_rect.collidepoint(virtual_mouse)

    def clicked(self, virtual_mouse):
        return self._base_rect.collidepoint(virtual_mouse)

    def draw(self, surface):
        rect      = self._base_rect.inflate(14, 10) if self.hovered else self._base_rect
        bg_color  = C_BTN_HOVER   if self.hovered else C_BTN_IDLE
        txt_color = C_BTN_TXT_HOV if self.hovered else C_BTN_TXT
        border_w  = 3             if self.hovered else 2

        panel = Surface(rect.size, SRCALPHA)
        _rounded_rect(panel, bg_color, panel.get_rect(), 14)
        surface.blit(panel, rect.topleft)

        _rounded_rect(surface, C_BTN_BORDER, rect, 14, width=border_w)

        txt_surf = get_font("Arial", 42, True).render(self.label, True, txt_color)
        surface.blit(txt_surf, txt_surf.get_rect(center=rect.center))


def _draw_text_centered(surface, text, fnt, color, y, shadow=True):
    cx = BASE_WIDTH // 2
    if shadow:
        sh_surf = fnt.render(text, True, (0, 0, 0))
        surface.blit(sh_surf, sh_surf.get_rect(center=(cx + 3, y + 3)))
    surf = fnt.render(text, True, color)
    surface.blit(surf, surf.get_rect(center=(cx, y)))


def _draw_panel(surface, rect):
    panel = Surface(rect.size, SRCALPHA)
    panel.fill((8, 12, 30, 175))
    _rounded_rect(panel, (70, 100, 180, 160), panel.get_rect(), 20, width=2)
    surface.blit(panel, rect.topleft)


def _load_background():
    """Carga MENU_BG_IMAGE si existe. Si no, genera un degradado azul oscuro."""
    bg_path = BASE_DIR / MENU_BG_IMAGE
    if bg_path.exists():
        try:
            return transform.scale(image.load(str(bg_path)).convert(), BASE_SIZE)
        except error:
            pass

    surf = Surface(BASE_SIZE)
    for y in range(BASE_HEIGHT):
        t = y / BASE_HEIGHT
        r = int(8  + 18 * t)
        g = int(12 + 22 * t)
        b = int(35 + 55 * t)
        draw.line(surf, (r, g, b), (0, y), (BASE_WIDTH, y))
    return surf


async def run_menu():  # WEB: ahora es "async def"
    """Devuelve ("clasico", 1), ("automata", 1) o None si se cerró."""
    win = pantalla      # WEB: dibujamos directo en la pantalla
    clk = time.Clock()
    bg  = _load_background()
    overlay = Surface(BASE_SIZE)   # WEB: el fundido negro se crea una sola vez
    overlay.fill((0, 0, 0))

    font_title = get_font("Arial", 92, True)
    font_sub   = get_font("Arial", 48)
    font_mode  = get_font("Arial", 36)

    cx = BASE_WIDTH // 2

    btn_clasico  = _Button(cx - 230, 580, 360, 90, "Clasico")
    btn_automata = _Button(cx + 230, 580, 360, 90, "Automata")

    btn_nivel1 = _Button(cx, 510, 360, 90, "Nivel 1")
    btn_volver = _Button(cx, 660, 280, 68, "<- Volver")

    panel_mode  = Rect(cx - 460, 170, 920, 520)
    panel_level = Rect(cx - 390, 170, 780, 570)

    state         = S_MODE
    selected_mode = None
    fade_alpha    = 255
    fade_dir      = -1
    next_state    = None

    while True:
        clk.tick(FPS)

        vm = mouse.get_pos()  # WEB: la pantalla ya mide 1920x1080, no hay que convertir

        if fade_dir != 1:
            if state == S_MODE:
                btn_clasico.update(vm)
                btn_automata.update(vm)
            elif state == S_LEVEL:
                btn_nivel1.update(vm)
                btn_volver.update(vm)

        for ev in event.get():

            if ev.type == QUIT:
                quit()
                return None

            if ev.type == MOUSEBUTTONDOWN and ev.button == 1 and fade_dir == 0:

                if state == S_MODE:
                    if btn_clasico.clicked(vm):
                        selected_mode = "clasico"
                        fade_dir   = 1
                        next_state = S_LEVEL
                    elif btn_automata.clicked(vm):
                        selected_mode = "automata"
                        fade_dir   = 1
                        next_state = S_LEVEL

                elif state == S_LEVEL:
                    if btn_nivel1.clicked(vm):
                        fade_dir   = 1
                        next_state = "launch"
                    elif btn_volver.clicked(vm):
                        fade_dir   = 1
                        next_state = S_MODE

        if fade_dir == -1:
            fade_alpha = max(0, fade_alpha - FADE_SPEED)
            if fade_alpha == 0:
                fade_dir = 0

        elif fade_dir == 1:
            fade_alpha = min(255, fade_alpha + FADE_SPEED)
            if fade_alpha == 255:
                if next_state == "launch":
                    return (selected_mode, 1)
                state      = next_state
                next_state = None
                fade_dir   = -1

        win.blit(bg, (0, 0))

        if state == S_MODE:
            _draw_panel(win, panel_mode)
            _draw_text_centered(win, "(Titulo)",       font_title, C_TITLE,    305)
            _draw_text_centered(win, "Modo de juego:", font_sub,   C_SUBTITLE, 445)
            btn_clasico.draw(win)
            btn_automata.draw(win)

        elif state == S_LEVEL:
            _draw_panel(win, panel_level)
            mode_label = "Clasico" if selected_mode == "clasico" else "Automata"
            _draw_text_centered(win, "Nivel",               font_title, C_TITLE,      295)
            _draw_text_centered(win, "Modo: " + mode_label, font_mode,  C_MODE_LABEL, 415)
            btn_nivel1.draw(win)
            btn_volver.draw(win)

        if fade_alpha > 0:
            overlay.set_alpha(fade_alpha)
            win.blit(overlay, (0, 0))

        display.flip()
        await asyncio.sleep(0)  # WEB: deja que el navegador dibuje y lea el teclado


# ══════════════════════════════════════════════════════════════════════════════
#  JUEGO  (viene de ctf_tps_base.py y CTF_TPS_CN_SENTRYS.py)
# ══════════════════════════════════════════════════════════════════════════════

BLU = "blu"
RED = "red"

RESPAWN_POINTS = {
    BLU: [(45, 45), (45, 950)],
    RED: [(1810, 45), (1810, 950)],
}

TEAM_DATA = {
    BLU: {
        "player_image": "personaje azul pacman.png",
        "dead_image": "derribopacman.png",
        "hit_images": [
            "personaje azul pacman.png",
            "personaje azul pacmanbala1.png",
            "personaje azul pacmanbala2.png",
        ],
        "flag_images": ["robo pacman.png", "robo pacmanbala1.png", "robo pacmanbala2.png"],
        "bullet_image": "una bala pacman.png",
        "sentry_image": "torreta azul pacman.png",
        "health_fill": (0, 0, 255),
        "health_back": (255, 0, 0),
    },
    RED: {
        "player_image": "personaje rojo XD.png",
        "dead_image": "derriboXD.png",
        "hit_images": [
            "personaje rojo XD.png",
            "personaje rojo xdbala1.png",
            "personaje rojo XDbala2.png",
        ],
        "flag_images": ["robo XD.png", "robobala1 XD.png", "robobala2 XD.png"],
        "bullet_image": "una bala XD.png",
        "sentry_image": "torreta roja XD.png",
        "health_fill": (255, 0, 0),
        "health_back": (0, 0, 255),
    },
}

MOVE_KEYS = {
    BLU: {"left": K_a, "right": K_d, "up": K_w, "down": K_s},
    RED: {"left": K_LEFT, "right": K_RIGHT, "up": K_UP, "down": K_DOWN},
}

DIRECTION_VECTORS = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
    "upleft": (-1, -1),
    "upright": (1, -1),
    "downleft": (-1, 1),
    "downright": (1, 1),
}

DIRECTION_ANGLES = {
    "right": 0,
    "down": 270,
    "left": 180,
    "up": 90,
    "upleft": 135,
    "upright": 45,
    "downleft": 225,
    "downright": 315,
}


def asset_path(file_name):
    return str(BASE_DIR / file_name)


def load_scaled(file_name, size):
    return transform.scale(image.load(asset_path(file_name)).convert_alpha(), size)


def present_frame():
    # WEB: antes escalaba "window" a la ventana; ahora solo mostramos el cuadro.
    display.flip()


class SilentSound:
    def play(self, *args, **kwargs):
        return None

    def stop(self):
        return None

    def set_volume(self, *args, **kwargs):
        return None


class GameSprite(sprite.Sprite):
    def __init__(self, player_image, player_x, player_y, player_speed, size, salud=1):
        super().__init__()
        self.image = load_scaled(player_image, size)
        self.speed = player_speed
        self.rect = self.image.get_rect(topleft=(player_x, player_y))
        self.salud = salud
        self.max_salud = salud

    def reset(self):
        window.blit(self.image, self.rect)


class Player(GameSprite):
    def __init__(self, player_x, player_y, player_speed, size, salud, team):
        data = TEAM_DATA[team]
        super().__init__(data["player_image"], player_x, player_y, player_speed, size, salud)

        self.team = team
        self.pos_x = float(player_x)
        self.pos_y = float(player_y)
        self.direction = "right"
        self.last_shot = 0
        self.cooldown = 150

        self.mag_size = 6
        self.ammo = self.mag_size
        self.reloading = False
        self.reload_time = 1600
        self.reload_start = 0

        self.dead = False
        self.death_time = 0
        self.respawn_delay = 2000
        self.invulnerable = False
        self.invuln_start = 0
        self.invuln_time = 2000
        self.carrying_flag = False

        self.normal_mag = self.mag_size
        self.normal_cooldown = self.cooldown
        self.health_fill = data["health_fill"]
        self.health_back = data["health_back"]

        flag_size = (size[0] + 10, size[1] + 10)
        dead_size = (size[0] + 20, size[1] + 20)
        self.sprite_sets = {
            "normal": [load_scaled(file_name, size) for file_name in data["hit_images"]],
            "flag": [load_scaled(file_name, flag_size) for file_name in data["flag_images"]],
        }
        self.dead_image = load_scaled(data["dead_image"], dead_size)
        self.base_image = self.sprite_sets["normal"][0]
        self.image = self.base_image
        self.collision_rect = Rect(player_x, player_y, size[0], size[1])
        self.rect = self.image.get_rect(center=self.collision_rect.center)

    def update_movement(self, key_map):
        if self.dead:
            return

        keys = key.get_pressed()
        dx = 0
        dy = 0

        if keys[key_map["left"]]:
            dx -= self.speed
        if keys[key_map["right"]]:
            dx += self.speed
        if keys[key_map["up"]]:
            dy -= self.speed
        if keys[key_map["down"]]:
            dy += self.speed

        if dx == 0 and dy == 0:
            return

        if dx != 0 and dy != 0:
            dx *= 0.707
            dy *= 0.707

        self.direction = self.get_direction(dx, dy)
        self.move_on_axis(dx, 0)
        self.move_on_axis(0, dy)
        self.update_visual_rect()

    def get_direction(self, dx, dy):
        horizontal = ""
        vertical = ""

        if dy < 0:
            vertical = "up"
        elif dy > 0:
            vertical = "down"

        if dx < 0:
            horizontal = "left"
        elif dx > 0:
            horizontal = "right"

        return vertical + horizontal or self.direction

    def move_on_axis(self, dx, dy):
        if dx:
            self.pos_x += dx
            self.pos_x = max(0, min(BASE_WIDTH - self.collision_rect.width, self.pos_x))
            self.collision_rect.x = int(self.pos_x)
            self.collide_walls_x(dx)

        if dy:
            self.pos_y += dy
            self.pos_y = max(0, min(BASE_HEIGHT - self.collision_rect.height, self.pos_y))
            self.collision_rect.y = int(self.pos_y)
            self.collide_walls_y(dy)

    def collide_walls_x(self, dx):
        for wall_sprite in walls:
            if self.collision_rect.colliderect(wall_sprite.rect):
                if dx > 0:
                    self.collision_rect.right = wall_sprite.rect.left
                elif dx < 0:
                    self.collision_rect.left = wall_sprite.rect.right
                self.pos_x = float(self.collision_rect.x)

    def collide_walls_y(self, dy):
        for wall_sprite in walls:
            if self.collision_rect.colliderect(wall_sprite.rect):
                if dy > 0:
                    self.collision_rect.bottom = wall_sprite.rect.top
                elif dy < 0:
                    self.collision_rect.top = wall_sprite.rect.bottom
                self.pos_y = float(self.collision_rect.y)

    def sync_position(self):
        self.collision_rect.clamp_ip(Rect(0, 0, BASE_WIDTH, BASE_HEIGHT))
        self.pos_x = float(self.collision_rect.x)
        self.pos_y = float(self.collision_rect.y)
        self.update_visual_rect()

    def update_visual_rect(self):
        self.rect = self.image.get_rect(center=self.collision_rect.center)

    def update_rotation(self):
        angle = DIRECTION_ANGLES.get(self.direction, 0)
        self.image = transform.rotate(self.base_image, angle)
        self.update_visual_rect()

    def reload(self):
        if self.dead:
            return
        if not self.reloading and self.ammo < self.mag_size:
            self.reloading = True
            self.reload_start = time.get_ticks()
            sound_reload_start.play()
            sound_reload_loop.play(-1)

    def update_reload(self):
        if not self.reloading:
            return

        current_time = time.get_ticks()
        if current_time - self.reload_start >= self.reload_time:
            self.ammo = self.mag_size
            self.reloading = False
            sound_reload_loop.stop()
            sound_reload_end.play()

    def update_respawn(self):
        if not self.dead:
            return

        current_time = time.get_ticks()
        if current_time - self.death_time < self.respawn_delay:
            return

        self.dead = False
        self.salud = self.max_salud
        self.ammo = self.mag_size
        self.carrying_flag = False
        self.update_health_sprite()

        self.invulnerable = True
        self.invuln_start = time.get_ticks()

        spawn_x, spawn_y = choice(RESPAWN_POINTS[self.team])
        self.collision_rect.topleft = (spawn_x, spawn_y)
        self.pos_x = float(self.collision_rect.x)
        self.pos_y = float(self.collision_rect.y)
        self.update_visual_rect()

        self.collide_walls_x(1)
        self.collide_walls_y(1)
        self.update_visual_rect()

    def update_invulnerability(self):
        if self.invulnerable and time.get_ticks() - self.invuln_start >= self.invuln_time:
            self.invulnerable = False

    def update_health_sprite(self):
        if self.dead:
            return

        health_index = min(max(self.max_salud - self.salud, 0), 2)
        sprite_key = "flag" if self.carrying_flag else "normal"
        self.base_image = self.sprite_sets[sprite_key][health_index]
        self.image = self.base_image
        self.update_visual_rect()

    def pick_flag(self):
        self.carrying_flag = True
        self.mag_size = 4
        self.cooldown = 300
        self.ammo = min(self.ammo, self.mag_size)
        self.update_health_sprite()

    def release_flag(self):
        self.carrying_flag = False
        self.mag_size = self.normal_mag
        self.cooldown = self.normal_cooldown
        self.update_health_sprite()

    def fire(self, bullets_group):
        if self.dead or self.ammo <= 0 or self.reloading:
            return

        now = time.get_ticks()
        if now - self.last_shot < self.cooldown:
            return

        dx, dy = DIRECTION_VECTORS[self.direction]
        length = math.hypot(dx, dy)
        dx /= length
        dy /= length

        bullets_group.add(Bullet(
            TEAM_DATA[self.team]["bullet_image"],
            self.collision_rect.centerx,
            self.collision_rect.centery,
            dx,
            dy,
            self.team,
        ))

        self.ammo -= 1
        self.last_shot = now
        sound_shoot.play()

    def draw_health(self):
        bar_width = max(60, self.collision_rect.width)
        bar_height = 5
        x = self.collision_rect.x
        y = self.collision_rect.y - 10
        draw.rect(window, self.health_back, (x, y, bar_width, bar_height))
        draw.rect(window, self.health_fill, (x, y, bar_width * (self.salud / self.max_salud), bar_height))

    def draw_ammo(self):
        font_ammo = get_font(None, 22)  # WEB: fuente reutilizada
        ammo_text = ("o ") * self.ammo
        empty_text = ("x ") * (self.mag_size - self.ammo)
        text = font_ammo.render(ammo_text + empty_text, True, (255, 255, 255))
        window.blit(text, (self.collision_rect.x, self.collision_rect.y - 30))

    def take_damage(self):
        if self.dead or self.invulnerable:
            return

        self.salud -= 1
        sound_hit.play()

        if self.salud <= 0:
            self.salud = 0
            self.dead = True
            self.death_time = time.get_ticks()
            self.base_image = self.dead_image
            self.image = self.dead_image
            self.update_visual_rect()
            self.reloading = False
            sound_reload_loop.stop()
            sound_death.play()
        else:
            self.update_health_sprite()


class Bullet(GameSprite):
    def __init__(self, bullet_image, bullet_x, bullet_y, dx, dy, team):
        super().__init__(bullet_image, bullet_x, bullet_y, 15, (20, 10), 1)
        self.pos_x = float(bullet_x)
        self.pos_y = float(bullet_y)
        self.dx = dx
        self.dy = dy
        self.team = team

    def update(self):
        self.pos_x += self.dx * self.speed
        self.pos_y += self.dy * self.speed
        self.rect.x = int(self.pos_x)
        self.rect.y = int(self.pos_y)

        if (
            self.rect.right < 0
            or self.rect.left > BASE_WIDTH
            or self.rect.bottom < 0
            or self.rect.top > BASE_HEIGHT
        ):
            self.kill()
            return

        if sprite.spritecollide(self, walls, False):
            sound_hit.play()
            self.kill()


class Wall(sprite.Sprite):
    def __init__(self, color, wall_x, wall_y, wall_width, wall_height):
        super().__init__()
        self.image = Surface((wall_width, wall_height))
        self.image.fill(color)
        self.rect = self.image.get_rect(topleft=(wall_x, wall_y))


class Flag(sprite.Sprite):
    def __init__(self, image_path, x, y):
        super().__init__()
        self.image = load_scaled(image_path, (60, 60))
        self.rect = self.image.get_rect(topleft=(x, y))
        self.start_pos = (x, y)
        self.carrier = None
        self.visible = True
        self.original_image = self.image

    def reset(self):
        self.rect.topleft = self.start_pos
        self.carrier = None
        self.visible = True
        self.image = self.original_image


# ─── Torretas (viene de CTF_TPS_CN_SENTRYS.py, solo en modo "automata") ───────
class Sentry(sprite.Sprite):
    def __init__(self, x, y, team):
        super().__init__()
        self.team = team
        self.image = load_scaled(TEAM_DATA[team]["sentry_image"], (125, 80))
        self.rect = self.image.get_rect(center=(x, y))
        self.base_image = self.image
        self.range = 450
        self.cooldown = 300
        self.last_shot = 0

    def find_target(self, players_group):
        for player_sprite in players_group:
            if player_sprite.dead or player_sprite.team == self.team:
                continue

            dx = player_sprite.collision_rect.centerx - self.rect.centerx
            dy = player_sprite.collision_rect.centery - self.rect.centery

            if dx * dx + dy * dy <= self.range * self.range and self.has_line_of_sight(player_sprite):
                return player_sprite

        return None

    def shoot(self, target, bullets_group):
        now = time.get_ticks()
        if now - self.last_shot < self.cooldown:
            return

        dx = target.collision_rect.centerx - self.rect.centerx
        dy = target.collision_rect.centery - self.rect.centery
        distance = math.hypot(dx, dy)
        if distance == 0:
            return

        dx /= distance
        dy /= distance

        offset = 100
        spawn_x = self.rect.centerx + dx * offset
        spawn_y = self.rect.centery + dy * offset
        bullets_group.add(Bullet(TEAM_DATA[self.team]["bullet_image"], spawn_x, spawn_y, dx, dy, self.team))
        self.last_shot = now
        sound_shoot.play()

    def update(self, players_group, bullets_group):
        target = self.find_target(players_group)
        if not target:
            return

        self.rotate_to_target(target)
        self.shoot(target, bullets_group)

    def has_line_of_sight(self, target):
        start_x, start_y = self.rect.center
        end_x, end_y = target.collision_rect.center
        steps = 20

        for i in range(steps + 1):
            t = i / steps
            x = start_x + (end_x - start_x) * t
            y = start_y + (end_y - start_y) * t

            for wall_sprite in walls:
                if wall_sprite.rect.collidepoint(x, y):
                    return False

        return True

    def rotate_to_target(self, target):
        dx = target.collision_rect.centerx - self.rect.centerx
        dy = target.collision_rect.centery - self.rect.centery
        angle = -math.degrees(math.atan2(dy, dx))
        center = self.rect.center
        self.image = transform.rotate(self.base_image, angle)
        self.rect = self.image.get_rect(center=center)


def load_sound(file_name, volume):
    try:
        loaded_sound = mixer.Sound(asset_path(file_name))
        loaded_sound.set_volume(volume)
        return loaded_sound
    except error:
        return SilentSound()


def start_music():
    try:
        mixer.music.load(asset_path("Musica_fondo.ogg"))  # WEB: .mp3 → .ogg
        mixer.music.set_volume(1.0)
        mixer.music.play(-1)
    except error:
        pass


def create_walls():
    gray = (25, 25, 25)
    wall_data = [
        (0, 0, 1920, 10),
        (0, 1070, 1920, 10),
        (0, 0, 10, 1080),
        (1910, 0, 10, 1080),
        (210, 440, 96, 10),
        (210, 630, 96, 10),
        (210, 340, 10, 110),
        (210, 630, 10, 110),
        (1615, 440, 96, 10),
        (1615, 630, 96, 10),
        (1700, 340, 10, 110),
        (1700, 630, 10, 110),
        (1410, 260, 135, 10),
        (1540, 260, 10, 145),
        (1360, 381, 10, 320),
        (1150, 535, 215, 10),
        (1410, 810, 135, 10),
        (1540, 670, 10, 150),
        (375, 260, 135, 10),
        (373, 260, 10, 145),
        (550, 381, 10, 320),
        (550, 535, 215, 10),
        (375, 810, 135, 10),
        (373, 670, 10, 145),
        (756, 240, 10, 200),
        (756, 640, 10, 200),
        (1150, 240, 10, 200),
        (1150, 640, 10, 200),
        (900, 0, 10, 215),
        (1010, 0, 10, 215),
        (900, 460, 10, 160),
        (1010, 460, 10, 160),
        (900, 865, 10, 215),
        (1010, 865, 10, 215),
        (150, 0, 10, 175),
        (110, 170, 160, 10),
        (610, 70, 10, 130),
        (610, 105, 145, 10),
        (1760, 0, 10, 175),
        (1653, 170, 160, 10),
        (1300, 70, 10, 130),
        (1160, 105, 145, 10),
        (150, 905, 10, 175),
        (110, 900, 160, 10),
        (610, 875, 10, 130),
        (610, 960, 145, 10),
        (1760, 905, 10, 175),
        (1653, 905, 160, 10),
        (1300, 875, 10, 130),
        (1160, 960, 145, 10),
    ]

    wall_group = sprite.Group()
    for x, y, width, height in wall_data:
        wall_group.add(Wall(gray, x, y, width, height))
    return wall_group


def setup_game():
    global window
    global sound_reload_start
    global sound_reload_loop
    global sound_reload_end
    global sound_hit
    global sound_capture
    global sound_shoot
    global sound_death

    # WEB: init() y display.set_mode() ya se hicieron una sola vez en main().
    window = pantalla

    start_music()
    # WEB: todos los sonidos pasaron de .wav a .ogg (pygbag no acepta wav ni mp3)
    sound_reload_start = load_sound("M_takeoutammo.ogg", 1.0)
    sound_reload_loop = load_sound("M_reload.ogg", 0.7)
    sound_reload_end = load_sound("M_putinammo.ogg", 0.7)
    sound_hit = load_sound("M_hitsound.ogg", 0.9)
    sound_capture = load_sound("M_capture.ogg", 1.0)
    sound_shoot = load_sound("M_shot.ogg", 1.0)
    sound_death = load_sound("M_death.ogg", 1.0)


def create_players():
    player_blu = Player(45, 45, 6.5, (60, 60), 3, BLU)
    player_red = Player(1810, 45, 6.5, (60, 60), 3, RED)
    player_group = sprite.Group(player_blu, player_red)
    return player_blu, player_red, player_group


def create_flags():
    blu_flag = Flag("bandra azul pacman.png", 75, 505)
    red_flag = Flag("bandra roja XD.png", 1780, 505)
    return blu_flag, red_flag, sprite.Group(blu_flag, red_flag)


def create_sentries():
    return sprite.Group(
        Sentry(430, 95, BLU),
        Sentry(430, 985, BLU),
        Sentry(1500, 95, RED),
        Sentry(1500, 985, RED),
    )


def handle_flag_pickups(player_blu, player_red, blu_flag, red_flag):
    if not blu_flag.carrier and player_red.collision_rect.colliderect(blu_flag.rect):
        blu_flag.carrier = player_red
        blu_flag.visible = False
        player_red.pick_flag()

    if not red_flag.carrier and player_blu.collision_rect.colliderect(red_flag.rect):
        red_flag.carrier = player_blu
        red_flag.visible = False
        player_blu.pick_flag()

    if blu_flag.carrier:
        blu_flag.rect.center = blu_flag.carrier.collision_rect.center

    if red_flag.carrier:
        red_flag.rect.center = red_flag.carrier.collision_rect.center


def handle_bullet_hits(bullets_group, players_group):
    for bullet in bullets_group.copy():
        for player_sprite in players_group:
            if bullet.team == player_sprite.team or player_sprite.dead:
                continue

            if bullet.rect.colliderect(player_sprite.collision_rect):
                player_sprite.take_damage()
                bullet.kill()
                break


def handle_flag_drops(player_blu, player_red, blu_flag, red_flag):
    if player_blu.dead and red_flag.carrier == player_blu:
        red_flag.reset()
        player_blu.release_flag()

    if player_red.dead and blu_flag.carrier == player_red:
        blu_flag.reset()
        player_red.release_flag()


def handle_scores(player_blu, player_red, blu_flag, red_flag, scores):
    base_blue = Rect(75, 505, 80, 80)
    base_red = Rect(1780, 505, 80, 80)

    if red_flag.carrier == player_blu and base_blue.colliderect(player_blu.collision_rect):
        scores[BLU] += 1
        red_flag.reset()
        player_blu.release_flag()
        sound_capture.play()

    if blu_flag.carrier == player_red and base_red.colliderect(player_red.collision_rect):
        scores[RED] += 1
        blu_flag.reset()
        player_red.release_flag()
        sound_capture.play()


def draw_scene(background, wall_group, flag_group, bullets_group, sentry_group, player_group, scores):
    window.fill((255, 255, 255))
    window.blit(background, (0, 0))
    wall_group.draw(window)

    for flag_sprite in flag_group:
        if flag_sprite.visible:
            window.blit(flag_sprite.image, flag_sprite.rect)

    bullets_group.draw(window)
    sentry_group.draw(window)  # en modo "clasico" el grupo está vacío (no dibuja nada)

    for player_sprite in player_group:
        player_sprite.draw_ammo()
        player_sprite.reset()
        player_sprite.draw_health()

    font_score = get_font(None, 46)  # WEB: fuente reutilizada
    blu_text = font_score.render(f":V {scores[BLU]}", True, TEAM_DATA[BLU]["health_fill"])
    red_text = font_score.render(f"XD {scores[RED]}", True, TEAM_DATA[RED]["health_fill"])
    window.blit(blu_text, (820, 24))
    window.blit(red_text, (1030, 24))


async def game_main(con_torretas):  # WEB: "async def"; une los dos main() en uno
    global walls

    setup_game()
    clock = time.Clock()
    background = transform.scale(image.load(asset_path("fondo sprite - copia (2).png")).convert(), BASE_SIZE)

    player_blu, player_red, players_group = create_players()
    blu_flag, red_flag, flags_group = create_flags()
    # Modo "automata" = CTF_TPS_CN_SENTRYS.py (con torretas); "clasico" = ctf_tps_base.py
    sentries_group = create_sentries() if con_torretas else sprite.Group()
    walls = create_walls()
    bullets = sprite.Group()

    scores = {BLU: 0, RED: 0}
    win_score = 2
    finished = False
    winner_text = ""
    running = True

    while running:
        clock.tick(FPS)

        for game_event in event.get():
            if game_event.type == QUIT:
                running = False
            elif game_event.type == KEYDOWN and not finished:
                if game_event.key == K_SPACE:
                    player_blu.fire(bullets)
                elif game_event.key in (K_KP_ENTER, K_RETURN):
                    player_red.fire(bullets)
                elif game_event.key == K_r:
                    player_blu.reload()
                elif game_event.key in (K_KP_PLUS, K_p):
                    player_red.reload()

        if not finished:
            for player_sprite in players_group:
                player_sprite.update_respawn()
                player_sprite.update_invulnerability()
                player_sprite.update_movement(MOVE_KEYS[player_sprite.team])
                player_sprite.update_health_sprite()
                player_sprite.update_rotation()
                player_sprite.update_reload()

            handle_flag_pickups(player_blu, player_red, blu_flag, red_flag)
            bullets.update()
            handle_bullet_hits(bullets, players_group)
            sprite.groupcollide(bullets, sentries_group, True, False)
            handle_flag_drops(player_blu, player_red, blu_flag, red_flag)
            handle_scores(player_blu, player_red, blu_flag, red_flag, scores)
            sentries_group.update(players_group, bullets)

            if scores[BLU] >= win_score:
                finished = True
                winner_text = "Equipo :V gana la partida!"
            elif scores[RED] >= win_score:
                finished = True
                winner_text = "Equipo XD gana la partida!"

        draw_scene(background, walls, flags_group, bullets, sentries_group, players_group, scores)

        if finished:
            font_win = get_font(None, 80)  # WEB: fuente reutilizada
            text = font_win.render(winner_text, True, (200, 0, 255))
            text_rect = text.get_rect(center=(BASE_WIDTH // 2, BASE_HEIGHT // 2))
            window.blit(text, text_rect)

        present_frame()
        await asyncio.sleep(0)  # WEB: deja que el navegador dibuje y lea el teclado

    quit()


window = None
walls = sprite.Group()
sound_reload_start = SilentSound()
sound_reload_loop = SilentSound()
sound_reload_end = SilentSound()
sound_hit = SilentSound()
sound_capture = SilentSound()
sound_shoot = SilentSound()
sound_death = SilentSound()


# ══════════════════════════════════════════════════════════════════════════════
#  INICIO  (viene de CTF_TPS.py)
# ══════════════════════════════════════════════════════════════════════════════

GAME_MODES = {
    "clasico": False,   # ctf_tps_base.py       → sin torretas
    "automata": True,   # CTF_TPS_CN_SENTRYS.py → con torretas
}


async def main():
    global pantalla

    # WEB: init() y set_mode() se hacen una sola vez aquí
    # (en tu código se hacían en el menú y otra vez al empezar el juego).
    init()
    try:
        mixer.init()
    except error:
        pass
    pantalla = display.set_mode(BASE_SIZE)
    display.set_caption("CTF TPS 2.0")

    result = await run_menu()

    if result is None:
        return

    selected_mode, selected_level = result

    if selected_mode not in GAME_MODES:
        print(f"[ERROR] Modo de juego desconocido: '{selected_mode}'")
        return

    await game_main(GAME_MODES[selected_mode])


asyncio.run(main())
