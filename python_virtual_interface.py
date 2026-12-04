import os
import sys
import json
import math
import copy
import time
import random
import pygame
import serial
import serial.tools.list_ports

# =========================================================================
# 1. ИНИЦИАЛИЗАЦИЯ PYGAME И ОКНА
# =========================================================================
pygame.init()
pygame.font.init()

SCR_W, SCR_H = 1000, 628
TOPBAR_H = 28
screen = pygame.display.set_mode((SCR_W, SCR_H), pygame.NOFRAME)
pygame.display.set_caption("REM // EUROBOT 2027")

try:
    icon = pygame.image.load("logo.jpeg")
    pygame.display.set_icon(icon)
except Exception:
    pass

engine_cvars = {
    "r_antialiasing": True,
    "r_hd_supersample": True,
    "r_shadows": True,
    "cl_showfps": True,
    "sv_maxspeed": 1.0,
    "speed_mode": 2,       # 1 = медленно (0.45), 2 = норма (1.0), 3 = быстро (1.6)
    "fps_max": 0,
    "snap_slots": True,
    "lang": "ru",          # "ru" или "en"
    "score_panel": False,  # Панель подсчета баллов (вкл/выкл отдельной командой)
}

SPEED_MODE_MAP = {1: 0.45, 2: 1.0, 3: 1.65}

# =========================================================================
# 2. СЛОВАРЬ ЛОКАЛИЗАЦИИ (RU / EN)
# =========================================================================
LOCALE = {
    "ru": {
        "app_title": "REM // EUROBOT 2027",
        "nav_home": "ГЛАВНАЯ",
        "nav_play": "МАТЧ",
        "nav_robot": "РОБОТ",
        "nav_field": "ПОЛЕ",
        "nav_mcu": "МК",
        "nav_cc": "КЦ",
        "nav_manager": "СБОРКИ",
        "nav_settings": "ОПЦИИ",
        "home_header": "ГЛАВНЫЙ ЭКРАН",
        "home_sub": "EUROBOT 2027 • СИМУЛЯТОР И УПРАВЛЕНИЕ",
        "status_title": "СТАТУС СИСТЕМЫ",
        "lbl_chassis": "ШАССИ:",
        "lbl_motors": "МОТОРЫ:",
        "lbl_field": "ПОЛЕ:",
        "lbl_arduino": "ARDUINO:",
        "lbl_disconnected": "ОТКЛЮЧЕН",
        "lbl_cc_cmds": "КОМАНД КЦ:",
        "lbl_speed_mode": "СКОРОСТЬ:",
        "lbl_controls": "УПРАВЛЕНИЕ:",
        "ctrl_move": "Движение / Поворот",
        "ctrl_crab": "Крабовый ход",
        "ctrl_motors": "Моторы +/-",
        "ctrl_acts": "Актуаторы +/-",
        "ctrl_rec": "Зап.",
        "ctrl_play": "Повт.",
        "btn_launch": "ЗАПУСТИТЬ",
        "play_header": "ВЫБОР РОБОТА И ПОЛЯ",
        "btn_selected": "ВЫБРАНО",
        "btn_select": "ВЫБРАТЬ",
        "settings_header": "НАСТРОЙКИ",
        "set_snap": "Магнитные слоты в конструкторе",
        "set_shadows": "Тени объектов на поле",
        "set_aa": "Сглаживание спрайтов",
        "set_hd": "Повышенная четкость рендера",
        "set_fps": "Показывать телеметрию и FPS",
        "set_speed": "Передача скорости (1 / 2 / 3)",
        "set_lang": "Язык интерфейса (RU / EN)",
        "set_score": "Панель подсчёта баллов в матче",
        "cc_header": "КОМАНДНЫЙ ЦЕНТР",
        "cc_sub": "ЗАПИСЬ ВСЕХ ДЕЙСТВИЙ, ТАЙМЕРА И БАЛЛОВ ЧЕРЕЗ ';'",
        "cc_sessions": "СЕССИИ:",
        "cc_cur_sess": "ТЕКУЩАЯ СЕССИЯ",
        "cc_copy": "КОПИРОВАТЬ",
        "cc_paste": "ВСТАВИТЬ (CTRL+V)",
        "cc_save": "СОХРАНИТЬ ФАЙЛ",
        "cc_exec": "▶ ВЫПОЛНИТЬ КОМАНДЫ",
        "hud_move": "ДВИЖЕНИЕ",
        "hud_crab": "КРАБ ([ / ])",
        "hud_motors": "МОТОРЫ (+/-)",
        "hud_acts": "АКТУАТОРЫ",
        "hud_rec": "ЗАПИСЬ",
        "hud_play": "ПОВТОР [P]",
        "hud_upload": "НА ARDUINO [U]",
        "hud_timer": "ТАЙМЕР",
        "hud_score": "БАЛЛЫ",
        "hud_throne": "Старт",
        "hud_menu": "Меню",
        "hud_console": "Консоль",
        "loading_txt": "ЗАГРУЗКА ПОЛЯ...",
    },
    "en": {
        "app_title": "REM // EUROBOT 2027",
        "nav_home": "HOME",
        "nav_play": "MATCH",
        "nav_robot": "ROBOT",
        "nav_field": "FIELD",
        "nav_mcu": "MCU",
        "nav_cc": "CMD",
        "nav_manager": "BUILDS",
        "nav_settings": "OPTIONS",
        "home_header": "MAIN SCREEN",
        "home_sub": "EUROBOT 2027 • SIMULATOR & CONTROL",
        "status_title": "SYSTEM STATUS",
        "lbl_chassis": "CHASSIS:",
        "lbl_motors": "MOTORS:",
        "lbl_field": "FIELD:",
        "lbl_arduino": "ARDUINO:",
        "lbl_disconnected": "OFFLINE",
        "lbl_cc_cmds": "CMD LOG:",
        "lbl_speed_mode": "SPEED GEAR:",
        "lbl_controls": "CONTROLS:",
        "ctrl_move": "Drive / Turn",
        "ctrl_crab": "Crab Strafe",
        "ctrl_motors": "Motors +/-",
        "ctrl_acts": "Actuators +/-",
        "ctrl_rec": "Rec",
        "ctrl_play": "Play",
        "btn_launch": "LAUNCH",
        "play_header": "SELECT ROBOT & FIELD",
        "btn_selected": "ACTIVE",
        "btn_select": "SELECT",
        "settings_header": "SETTINGS",
        "set_snap": "Magnetic snap slots in builder",
        "set_shadows": "Object shadows on field",
        "set_aa": "Sprite anti-aliasing",
        "set_hd": "High-res supersampling",
        "set_fps": "Show telemetry and FPS",
        "set_speed": "Speed Gear (1 / 2 / 3)",
        "set_lang": "Interface Language (RU / EN)",
        "set_score": "Match Score Counter Panel",
        "cc_header": "COMMAND CENTER",
        "cc_sub": "ALL ACTIONS, TIMER & SCORE LOGGED WITH ';'",
        "cc_sessions": "SESSIONS:",
        "cc_cur_sess": "CURRENT SESSION",
        "cc_copy": "COPY",
        "cc_paste": "PASTE (CTRL+V)",
        "cc_save": "SAVE FILE",
        "cc_exec": "▶ RUN COMMANDS",
        "hud_move": "DRIVE",
        "hud_crab": "CRAB ([ / ])",
        "hud_motors": "MOTORS (+/-)",
        "hud_acts": "ACTUATORS",
        "hud_rec": "REC",
        "hud_play": "PLAY [P]",
        "hud_upload": "TO ARDUINO [U]",
        "hud_timer": "TIMER",
        "hud_score": "SCORE",
        "hud_throne": "Spawn",
        "hud_menu": "Menu",
        "hud_console": "Console",
        "loading_txt": "LOADING FIELD...",
    }
}


def tr(key):
    lang = engine_cvars.get("lang", "ru")
    return LOCALE.get(lang, LOCALE["ru"]).get(key, key)


def apply_speed_mode(mode_int):
    mode_clamped = max(1, min(3, int(mode_int)))
    engine_cvars["speed_mode"] = mode_clamped
    engine_cvars["sv_maxspeed"] = SPEED_MODE_MAP[mode_clamped]


apply_speed_mode(2)

# =========================================================================
# 3. ПАЛИТРА И ОПТИМИЗИРОВАННЫЙ ФОН (МИНИМАЛИЗМ)
# =========================================================================
UI_BG_DARK       = (11, 13, 17)
UI_PANEL_BG      = (18, 21, 28)
UI_PANEL_CARD    = (24, 28, 38)
UI_BORDER_DIM    = (42, 48, 62)
UI_ACCENT_ORANGE = (255, 85, 0)
UI_ACCENT_GOLD   = (255, 136, 0)
UI_ACCENT_CYAN   = (0, 229, 255)
UI_ACCENT_LIME   = (57, 255, 20)
UI_TEXT_MAIN     = (242, 245, 250)
UI_TEXT_MUTED    = (140, 152, 172)


class EmberParticleSystem:
    def __init__(self, width, height, count=42):
        self.w = width
        self.h = height
        self.sprites = {}
        for col in [(255, 85, 0), (255, 136, 0), UI_ACCENT_CYAN]:
            self.sprites[col] = []
            for sz in (1, 2):
                s = pygame.Surface((sz * 4, sz * 4), pygame.SRCALPHA)
                pygame.draw.circle(s, (*col, 55), (sz * 2, sz * 2), sz * 2)
                pygame.draw.circle(s, (*col, 210), (sz * 2, sz * 2), sz)
                self.sprites[col].append(s)

        self.glow_surf = pygame.Surface((self.w, 100), pygame.SRCALPHA)
        for row in range(100):
            t = row / 100.0
            a = int((t ** 2.1) * 38)
            pygame.draw.line(self.glow_surf, (255, 85, 0, a), (0, row), (self.w, row))

        self.particles = [self._spawn(random_y=True) for _ in range(count)]

    def _spawn(self, random_y=False):
        col = UI_ACCENT_CYAN if random.random() < 0.15 else random.choice([(255, 85, 0), (255, 136, 0)])
        return {
            "x": random.uniform(0, self.w),
            "y": random.uniform(TOPBAR_H, self.h) if random_y else random.uniform(self.h - 6, self.h + 24),
            "vx": random.uniform(-10.0, 10.0),
            "vy": random.uniform(-22.0, -64.0),
            "sz_idx": random.randint(0, 1),
            "alpha": random.uniform(130, 230),
            "phase": random.uniform(0, math.tau),
            "color": col,
        }

    def update_and_draw(self, surf, dt):
        surf.blit(self.glow_surf, (0, self.h - 100))
        now_s = pygame.time.get_ticks() * 0.004
        for i, p in enumerate(self.particles):
            p["x"] += (p["vx"] + math.sin(now_s + p["phase"]) * 6.0) * dt
            p["y"] += p["vy"] * dt
            ratio = max(0.0, min(1.0, (p["y"] - TOPBAR_H) / max(1, self.h - TOPBAR_H)))
            cur_a = int(p["alpha"] * ratio)
            if p["y"] < TOPBAR_H - 6 or cur_a <= 6:
                self.particles[i] = self._spawn(random_y=False)
                continue
            sp = self.sprites[p["color"]][p["sz_idx"]]
            sp.set_alpha(cur_a)
            surf.blit(sp, (int(p["x"] - sp.get_width() // 2), int(p["y"] - sp.get_height() // 2)))


def build_carbon_background(w, h):
    surf = pygame.Surface((w, h))
    surf.fill(UI_BG_DARK)
    for y in range(0, h, 4):
        for x in range((y // 4) % 2 * 2, w, 4):
            surf.set_at((x, y), (15, 18, 24))
    return surf


carbon_bg = build_carbon_background(SCR_W, SCR_H)
ember_fx = EmberParticleSystem(SCR_W, SCR_H, count=42)


def draw_esports_card(surface, rect, hovered=False, active=False, accent=UI_ACCENT_ORANGE, shimmer_phase=0.0, glow_shadow=False):
    if (hovered or active) and glow_shadow:
        bloom_pad = 6 if active else 4
        bloom_s = pygame.Surface((rect.w + bloom_pad * 2, rect.h + bloom_pad * 2), pygame.SRCALPHA)
        b_alpha = 42 if active else 22
        pygame.draw.rect(bloom_s, (*accent, b_alpha), (0, 0, bloom_s.get_width(), bloom_s.get_height()), border_radius=10)
        surface.blit(bloom_s, (rect.x - bloom_pad, rect.y - bloom_pad))

    card_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    bg_alpha = 238 if (hovered or active) else 212
    base_col = (26, 31, 42, bg_alpha) if hovered else (18, 21, 28, bg_alpha)
    pygame.draw.rect(card_s, base_col, (0, 0, rect.w, rect.h), border_radius=8)
    surface.blit(card_s, rect.topleft)

    border_col = accent if active else ((130, 148, 175) if hovered else UI_BORDER_DIM)
    pygame.draw.rect(surface, border_col, rect, 2 if active else 1, border_radius=8)

    if active:
        pygame.draw.rect(surface, accent, (rect.x, rect.y + 7, 3, max(4, rect.h - 14)), border_radius=2)


def draw_keycap_badge(surface, x, y, key_text, font_k, accent=UI_ACCENT_CYAN):
    tw, th = font_k.size(key_text)
    kw = max(22, tw + 12)
    kh = th + 6
    kr = pygame.Rect(x, y, kw, kh)
    pygame.draw.rect(surface, (12, 15, 21), kr.move(0, 2), border_radius=4)
    pygame.draw.rect(surface, (28, 34, 46), kr, border_radius=4)
    pygame.draw.rect(surface, accent, kr, 1, border_radius=4)
    txt_s = font_k.render(key_text, True, (255, 255, 255))
    surface.blit(txt_s, txt_s.get_rect(center=kr.center))
    return kw


def draw_status_badge(surface, x, y, w, h, label, value_str, dot_color, border_accent):
    br = pygame.Rect(x, y, w, h)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (22, 26, 36, 225), (0, 0, w, h), border_radius=6)
    surface.blit(s, (x, y))
    pygame.draw.rect(surface, border_accent, br, 1, border_radius=6)

    dot_pos = (x + 13, y + h // 2)
    pygame.draw.circle(surface, dot_color, dot_pos, 4)

    f_lbl = pygame.font.SysFont("arial", 12, bold=True)
    f_val = pygame.font.SysFont("consolas", 12, bold=True)
    surface.blit(f_lbl.render(label, True, UI_TEXT_MUTED), (x + 25, y + (h - 14) // 2))
    v_s = f_val.render(value_str, True, UI_TEXT_MAIN)
    surface.blit(v_s, (br.right - v_s.get_width() - 10, y + (h - 14) // 2))


# =========================================================================
# 4. ПРОТОКОЛ MODBUS ASCII
# =========================================================================
class ModbusAsciiProtocol:
    @staticmethod
    def calc_lrc(payload_ascii: str) -> str:
        total = sum(ord(ch) for ch in payload_ascii) & 0xFF
        lrc = ((~total) + 1) & 0xFF
        return f"{lrc:02X}"

    @classmethod
    def build_motor_frame(cls, slave_addr: int, motor_idx: int, speed_signed: int, line_ending="\r\n") -> str:
        addr_hex = f"{max(1, min(247, slave_addr)):02X}"
        func_hex = f"{max(1, min(99, motor_idx)):02X}"
        sign = "+" if speed_signed >= 0 else "-"
        spd_val = max(0, min(255, abs(int(speed_signed))))
        body = f"{addr_hex}{func_hex}{sign}{spd_val:02X}"
        return f":{body}{cls.calc_lrc(body)}{line_ending}"

    @classmethod
    def build_actuator_frame(cls, slave_addr: int, act_idx: int, direction: int, speed_val: int = 200, line_ending="\r\n") -> str:
        addr_hex = f"{max(1, min(247, slave_addr)):02X}"
        func_hex = f"{10 + max(1, min(9, act_idx)):02X}"
        sign = "+" if direction >= 0 else "-"
        spd_val = 0 if direction == 0 else max(0, min(255, abs(int(speed_val))))
        body = f"{addr_hex}{func_hex}{sign}{spd_val:02X}"
        return f":{body}{cls.calc_lrc(body)}{line_ending}"

    @classmethod
    def build_stop_all_frame(cls, slave_addr: int, line_ending="\r\n") -> str:
        addr_hex = f"{max(1, min(247, slave_addr)):02X}"
        body = f"{addr_hex}21+00"
        return f":{body}{cls.calc_lrc(body)}{line_ending}"


# =========================================================================
# 5. ИГРОВОЕ ПОЛЕ EUROBOT 2027 (3000x2000 мм)
# =========================================================================
MATERIALS = {
    "eurobot2027": {"name": "Eurobot 2027", "color": (72, 128, 66)},
    "sand":        {"name": "Песок",        "color": (214, 186, 130)},
    "brick":       {"name": "Кирпич",       "color": (168, 68, 56)},
    "metal":       {"name": "Металл",       "color": (125, 136, 150)},
    "steel":       {"name": "Сталь",        "color": (188, 198, 212)},
    "stone_box":   {"name": "Камень ID13",  "color": (196, 166, 122)},
}

FIELD_W, FIELD_H = 1000, 600


def draw_aruco_marker(surf, rect, marker_id=13):
    pygame.draw.rect(surf, (248, 248, 248), rect)
    pygame.draw.rect(surf, (18, 20, 24), rect, 1)
    inner = rect.inflate(-max(2, rect.w // 4), -max(2, rect.h // 4))
    pygame.draw.rect(surf, (18, 20, 24), inner)
    if inner.w >= 6:
        cell_w = inner.w // 3
        cell_h = inner.h // 3
        bits = [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)] if marker_id == 13 else [(1, 0), (0, 1), (2, 1), (1, 2)]
        for bx, by in bits:
            pygame.draw.rect(surf, (248, 248, 248), (inner.x + bx * cell_w, inner.y + by * cell_h, cell_w, cell_h))


def draw_eurobot_2027_field(surf, w, h):
    sx = w / 3000.0
    sy = h / 2000.0

    def X(mm):
        return int(round(mm * sx))

    def Y(mm):
        return int(round(mm * sy))

    def R(x_mm, y_mm, w_mm, h_mm):
        return pygame.Rect(X(x_mm), Y(y_mm), max(1, X(w_mm)), max(1, Y(h_mm)))

    COL_GRASS        = (68, 126, 62)
    COL_GRASS_ALT    = (60, 114, 54)
    COL_TEAM_BLUE    = (0, 91, 140)
    COL_TEAM_YELLOW  = (247, 181, 0)
    COL_COURT_BLUE   = (112, 142, 174)
    COL_COURT_YELL   = (186, 168, 118)
    COL_THRONE_STONE = (134, 138, 144)
    COL_MOAT_WATER   = (26, 116, 198)
    COL_MOAT_SHORE   = (176, 136, 86)
    COL_STABLE_WOOD  = (164, 98, 48)
    COL_RAMPART_WALL = (158, 162, 168)
    COL_TOWER        = (184, 188, 194)
    COL_BORDER_RAL   = (181, 176, 161)

    surf.fill(COL_GRASS)
    font_grid = pygame.font.SysFont("consolas", max(8, Y(32)))
    for gx_mm in range(0, 3001, 100):
        px = X(gx_mm)
        is_major = (gx_mm % 500 == 0)
        col_l = (92, 152, 84) if is_major else COL_GRASS_ALT
        pygame.draw.line(surf, col_l, (px, 0), (px, h), 1)
        if is_major and 0 < gx_mm < 3000:
            lbl_x = font_grid.render(str(gx_mm), True, (220, 235, 220))
            surf.blit(lbl_x, (px + 2, Y(28)))

    for gy_mm in range(0, 2001, 100):
        py = Y(gy_mm)
        is_major = (gy_mm % 500 == 0)
        col_l = (92, 152, 84) if is_major else COL_GRASS_ALT
        pygame.draw.line(surf, col_l, (0, py), (w, py), 1)
        if is_major and 0 < gy_mm < 2000:
            lbl_y = font_grid.render(str(gy_mm), True, (220, 235, 220))
            surf.blit(lbl_y, (X(30), py + 2))

    pygame.draw.line(surf, (235, 240, 245), (X(1500), 0), (X(1500), h), 1)

    left_moat_pts = [
        (X(460), Y(200)), (X(820), Y(260)), (X(1060), Y(560)),
        (X(1110), Y(1000)), (X(1060), Y(1440)), (X(820), Y(1740)),
        (X(460), Y(1800)), (X(460), Y(1580)), (X(790), Y(1340)),
        (X(860), Y(1000)), (X(790), Y(660)), (X(460), Y(420))
    ]
    right_moat_pts = [(w - px, py) for (px, py) in left_moat_pts]
    pygame.draw.polygon(surf, COL_MOAT_SHORE, [(px + X(22), py) for px, py in left_moat_pts])
    pygame.draw.polygon(surf, COL_MOAT_SHORE, [(px - X(22), py) for px, py in right_moat_pts])
    pygame.draw.polygon(surf, COL_MOAT_WATER, left_moat_pts)
    pygame.draw.polygon(surf, COL_MOAT_WATER, right_moat_pts)

    for moat_x_mm in (1025, 1825):
        mr = R(moat_x_mm, 820, 150, 360)
        pygame.draw.rect(surf, COL_MOAT_WATER, mr, border_radius=4)
        pygame.draw.rect(surf, (160, 220, 255), mr, 2, border_radius=4)

    left_courtyard = [
        (X(0), Y(260)), (X(580), Y(260)), (X(840), Y(620)),
        (X(840), Y(1380)), (X(580), Y(1740)), (X(0), Y(1740))
    ]
    right_courtyard = [(w - px, py) for (px, py) in left_courtyard]
    pygame.draw.polygon(surf, COL_COURT_BLUE, left_courtyard)
    pygame.draw.polygon(surf, COL_COURT_YELL, right_courtyard)

    for cy_mm in range(320, 1700, 120):
        pygame.draw.line(surf, (92, 118, 146), (X(20), Y(cy_mm)), (X(740), Y(cy_mm)), 1)
        pygame.draw.line(surf, (158, 142, 96), (w - X(740), Y(cy_mm)), (w - X(20), Y(cy_mm)), 1)

    throne_blue = R(0, 750, 500, 500)
    throne_yellow = R(2500, 750, 500, 500)
    pygame.draw.rect(surf, COL_THRONE_STONE, throne_blue)
    pygame.draw.rect(surf, COL_TEAM_BLUE, throne_blue, max(3, X(24)))
    pygame.draw.rect(surf, COL_THRONE_STONE, throne_yellow)
    pygame.draw.rect(surf, COL_TEAM_YELLOW, throne_yellow, max(3, X(24)))

    stables_spec = [
        (R(0, 0, 450, 250), COL_TEAM_BLUE),
        (R(0, 1750, 450, 250), COL_TEAM_BLUE),
        (R(2550, 0, 450, 250), COL_TEAM_YELLOW),
        (R(2550, 1750, 450, 250), COL_TEAM_YELLOW),
    ]
    for st_rect, team_c in stables_spec:
        pygame.draw.rect(surf, COL_STABLE_WOOD, st_rect)
        pygame.draw.rect(surf, team_c, st_rect, max(2, X(16)))

    def draw_rotated_rampart_wall(cx_mm, cy_mm, ang_deg, team_c):
        ww = max(4, X(150))
        wh = max(8, Y(400))
        w_surf = pygame.Surface((ww, wh), pygame.SRCALPHA)
        pygame.draw.rect(w_surf, COL_RAMPART_WALL, (0, 0, ww, wh), border_radius=2)
        pygame.draw.rect(w_surf, team_c, (0, 0, ww, wh), 2, border_radius=2)
        rot_w = pygame.transform.rotate(w_surf, ang_deg)
        surf.blit(rot_w, rot_w.get_rect(center=(X(cx_mm), Y(cy_mm))))

    left_towers_mm = [
        (240, 280), (600, 360), (840, 680),
        (840, 1320), (600, 1640), (240, 1720),
    ]
    right_towers_mm = [(3000 - tx, ty) for (tx, ty) in left_towers_mm]

    for i in range(5):
        x1, y1 = left_towers_mm[i]
        x2, y2 = left_towers_mm[i + 1]
        ang = -math.degrees(math.atan2(y2 - y1, x2 - x1)) + 90.0
        draw_rotated_rampart_wall((x1 + x2) * 0.5, (y1 + y2) * 0.5, ang, COL_TEAM_BLUE)

        rx1, ry1 = right_towers_mm[i]
        rx2, ry2 = right_towers_mm[i + 1]
        rang = -math.degrees(math.atan2(ry2 - ry1, rx2 - rx1)) + 90.0
        draw_rotated_rampart_wall((rx1 + rx2) * 0.5, (ry1 + ry2) * 0.5, rang, COL_TEAM_YELLOW)

    tower_rad = max(5, X(100))
    for tx_mm, ty_mm in left_towers_mm:
        pygame.draw.circle(surf, COL_TOWER, (X(tx_mm), Y(ty_mm)), tower_rad)
        pygame.draw.circle(surf, COL_TEAM_BLUE, (X(tx_mm), Y(ty_mm)), tower_rad, 2)
    for tx_mm, ty_mm in right_towers_mm:
        pygame.draw.circle(surf, COL_TOWER, (X(tx_mm), Y(ty_mm)), tower_rad)
        pygame.draw.circle(surf, COL_TEAM_YELLOW, (X(tx_mm), Y(ty_mm)), tower_rad, 2)

    nav_top = [
        (X(220), Y(210)), (X(660), Y(210)), (X(1180), Y(580)),
        (X(1820), Y(580)), (X(2340), Y(210)), (X(2780), Y(210))
    ]
    nav_bot = [(px, h - py) for (px, py) in nav_top]
    pygame.draw.lines(surf, (15, 18, 22), False, nav_top, max(4, Y(40)))
    pygame.draw.lines(surf, (245, 245, 245), False, nav_top, max(2, Y(18)))
    pygame.draw.lines(surf, (15, 18, 22), False, nav_bot, max(4, Y(40)))
    pygame.draw.lines(surf, (245, 245, 245), False, nav_bot, max(2, Y(18)))

    for ax_mm, ay_mm in [(420, 520), (420, 1480), (2580, 520), (2580, 1480)]:
        draw_aruco_marker(surf, R(ax_mm - 55, ay_mm - 55, 110, 110), marker_id=42)

    quarry_centers_mm = [
        (720, 75), (1140, 75), (1860, 75), (2280, 75),
        (720, 1925), (1140, 1925), (1860, 1925), (2280, 1925),
        (1500, 620), (1500, 1380),
    ]
    for qx_mm, qy_mm in quarry_centers_mm:
        qr = R(qx_mm - 175, qy_mm - 65, 350, 130)
        pygame.draw.rect(surf, (235, 235, 235), qr, 1)

    emblem_rect = R(1230, 810, 540, 380)
    pygame.draw.rect(surf, (36, 28, 24), emblem_rect, border_radius=8)
    pygame.draw.rect(surf, (247, 181, 0), emblem_rect, 2, border_radius=8)

    cx_e, cy_e = emblem_rect.center
    pygame.draw.polygon(surf, (255, 85, 0), [
        (cx_e, cy_e - Y(155)), (cx_e - X(65), cy_e - Y(30)),
        (cx_e - X(25), cy_e + Y(20)), (cx_e + X(25), cy_e + Y(20)),
        (cx_e + X(65), cy_e - Y(30))
    ])
    pygame.draw.polygon(surf, (255, 200, 40), [
        (cx_e, cy_e - Y(120)), (cx_e - X(35), cy_e - Y(25)), (cx_e + X(35), cy_e - Y(25))
    ])
    pygame.draw.polygon(surf, (130, 136, 145), [
        (cx_e - X(85), cy_e + Y(90)), (cx_e - X(55), cy_e + Y(25)),
        (cx_e + X(55), cy_e + Y(25)), (cx_e + X(85), cy_e + Y(90))
    ])
    pygame.draw.line(surf, (225, 235, 248), (cx_e, cy_e - Y(135)), (cx_e, cy_e + Y(45)), max(2, X(14)))
    pygame.draw.line(surf, (247, 181, 0), (cx_e - X(45), cy_e - Y(85)), (cx_e + X(45), cy_e - Y(85)), max(2, Y(16)))

    f_sub = pygame.font.SysFont("georgia", max(8, Y(42)), italic=True)
    f_main = pygame.font.SysFont("georgia", max(11, Y(86)), bold=True)
    t_sub = f_sub.render("The legend of", True, (245, 225, 175))
    t_main = f_main.render("CAMELOT", True, (255, 255, 255))
    surf.blit(t_sub, t_sub.get_rect(center=(cx_e, emblem_rect.top + Y(42))))
    surf.blit(t_main, t_main.get_rect(center=(cx_e, emblem_rect.bottom - Y(46))))
    pygame.draw.rect(surf, COL_BORDER_RAL, (0, 0, w, h), max(3, X(22)))


def generate_material_floor_surface(mat_key, w, h):
    surf = pygame.Surface((w, h))
    if mat_key == "eurobot2027":
        draw_eurobot_2027_field(surf, w, h)
        return surf
    base = MATERIALS.get(mat_key, MATERIALS["metal"])["color"]
    surf.fill(base)
    rng = random.Random(42)
    if mat_key == "sand":
        for _ in range(3600):
            px, py = rng.randint(0, w - 1), rng.randint(0, h - 1)
            delta = rng.randint(-16, 16)
            surf.set_at((px, py), tuple(max(0, min(255, c + delta)) for c in base))
    elif mat_key == "brick":
        bw, bh = 50, 25
        for row, y in enumerate(range(0, h, bh)):
            off = (bw // 2) if row % 2 else 0
            pygame.draw.line(surf, (110, 105, 100), (0, y), (w, y), 2)
            for x in range(-bw, w + bw, bw):
                bx = x + off
                pygame.draw.rect(surf, base, (bx + 2, y + 2, bw - 4, bh - 4))
    else:
        surf.fill((26, 30, 38))
        for gx in range(0, w, 100):
            pygame.draw.line(surf, (42, 48, 60), (gx, 0), (gx, h), 1)
        for gy in range(0, h, 100):
            pygame.draw.line(surf, (42, 48, 60), (0, gy), (w, gy), 1)
    return surf


floor_cache = {}
def get_floor_surface(mat_key):
    if mat_key not in floor_cache:
        floor_cache[mat_key] = generate_material_floor_surface(mat_key, FIELD_W, FIELD_H)
    return floor_cache[mat_key]


# =========================================================================
# 6. ФИЗИКА РОБОТА (С ИСПРАВЛЕННЫМ КРАБОВЫМ ХОДОМ БЕЗ ЗАКРУЧИВАНИЯ)
# =========================================================================
class ZeroDriftRobotPhysics:
    def __init__(self):
        self.vx = 0.0
        self.vy = 0.0
        self.omega = 0.0
        self.wheel_spin_phases = {}
        self.wheel_loads = {}

    def reset(self):
        self.vx = 0.0
        self.vy = 0.0
        self.omega = 0.0
        self.wheel_spin_phases.clear()
        self.wheel_loads.clear()

    def step(self, pos_vec, theta_rad, motors_cfg, motor_target_omega, dt, field_objects, crab_override_dir=0.0):
        """
        crab_override_dir:
          +1.0 -> чистый крабовый ход влево
          -1.0 -> чистый крабовый ход вправо
           0.0 -> обычный расчет по моторам
        """
        if dt <= 0.0 or not motors_cfg:
            self.vx = self.vy = self.omega = 0.0
            return pos_vec, theta_rad

        sum_vx_loc = 0.0
        sum_vy_loc = 0.0
        sum_omega = 0.0
        active_wheels = 0
        total_wheels = len(motors_cfg)
        omni_count = sum(1 for m in motors_cfg if m.get("wheel", "omni") == "omni")

        for m in motors_cfg:
            m_id = m["id"]
            w_mot = float(motor_target_omega.get(m_id, 0.0))
            r_wheel = float(m.get("radius", 22.0))
            alpha_rad = math.radians(-float(m.get("angle", 0.0)))
            w_type = m.get("wheel", "omni")

            prev_ph = self.wheel_spin_phases.get(m_id, 0.0)
            self.wheel_spin_phases[m_id] = (prev_ph + w_mot * dt * 1.4) % math.tau
            self.wheel_loads[m_id] = min(1.0, abs(w_mot) / 13.5)

            if abs(w_mot) < 1e-4:
                continue

            active_wheels += 1
            v_rim = w_mot * r_wheel * 0.72
            ux_loc = math.cos(alpha_rad)
            uy_loc = math.sin(alpha_rad)

            fx_loc = v_rim * ux_loc
            fy_loc = v_rim * uy_loc

            if w_type == "standard":
                fy_loc *= 0.12

            sum_vx_loc += fx_loc
            sum_vy_loc += fy_loc

            x_loc = float(m["x"])
            y_loc = -float(m["y"])
            r_sq = max(900.0, x_loc * x_loc + y_loc * y_loc)
            tau_wheel = (x_loc * fy_loc - y_loc * fx_loc) / r_sq
            sum_omega += tau_wheel

        if active_wheels == 0 and abs(crab_override_dir) < 1e-4:
            self.vx = 0.0
            self.vy = 0.0
            self.omega = 0.0
            return pos_vec, theta_rad

        scale_factor = 1.0 / max(1.0, total_wheels * 0.52)
        v_loc_x = sum_vx_loc * scale_factor
        v_loc_y = sum_vy_loc * scale_factor
        omega_now = sum_omega * (1.25 / max(1.0, total_wheels * 0.45))

        # ИСПРАВЛЕНИЕ КРАБОВОГО ХОДА:
        # Если активирован крабовый ход и на роботе есть omni-колёса, подавляем паразитное вращение
        # и формируем чистый поперечный вектор скорости v_loc_y.
        if abs(crab_override_dir) > 1e-4:
            if omni_count >= 2:
                avg_w = sum(abs(float(motor_target_omega.get(m["id"], 0.0))) for m in motors_cfg) / max(1, total_wheels)
                avg_r = sum(float(m.get("radius", 22.0)) for m in motors_cfg) / max(1, total_wheels)
                crab_speed = avg_w * avg_r * 0.72 * (omni_count / float(total_wheels))
                v_loc_x = 0.0
                v_loc_y = crab_override_dir * crab_speed
                omega_now = 0.0
            else:
                v_loc_y = 0.0
                omega_now = 0.0
        elif all(m.get("wheel", "omni") == "standard" and m.get("angle", 0) == 0 for m in motors_cfg):
            v_loc_y = 0.0

        cos_t = math.cos(theta_rad)
        sin_t = math.sin(theta_rad)
        vx_world = v_loc_x * cos_t - v_loc_y * sin_t
        vy_world = v_loc_x * sin_t + v_loc_y * cos_t

        self.vx = vx_world
        self.vy = vy_world
        self.omega = omega_now

        dx_scr = vx_world * dt
        dy_scr = -vy_world * dt
        new_theta = (theta_rad + omega_now * dt) % math.tau

        final_pos = pygame.math.Vector2(pos_vec.x, pos_vec.y)
        for axis in ("x", "y"):
            test_p = pygame.math.Vector2(final_pos.x, final_pos.y)
            if axis == "x":
                test_p.x += dx_scr
            else:
                test_p.y += dy_scr

            hitbox = pygame.Rect(0, 0, 68, 68)
            hitbox.center = (round(test_p.x), round(test_p.y))
            blocked = False
            for obj in field_objects:
                if hitbox.colliderect(obj["rect"]):
                    if obj["type"] == "wall":
                        blocked = True
                    elif obj["type"] == "box":
                        push_x = round(dx_scr) if axis == "x" else 0
                        push_y = round(dy_scr) if axis == "y" else 0
                        moved_box = obj["rect"].move(push_x, push_y)
                        moved_box.clamp_ip(pygame.Rect(10, 10, FIELD_W - 20, FIELD_H - 20))
                        if not any(moved_box.colliderect(other["rect"]) for other in field_objects if other is not obj):
                            obj["rect"] = moved_box
                        else:
                            blocked = True
            if not blocked:
                final_pos = test_p

        final_pos.x = max(44, min(FIELD_W - 44, final_pos.x))
        final_pos.y = max(44, min(FIELD_H - 44, final_pos.y))
        return final_pos, new_theta


robot_physics = ZeroDriftRobotPhysics()


def find_safe_spawn_position(field_objs, preferred_pos=(85, 300)):
    hitbox_size = 74
    cx, cy = preferred_pos
    for radius in range(0, 460, 20):
        steps = 1 if radius == 0 else max(8, int(2 * math.pi * radius / 20))
        for s in range(steps):
            ang = 2.0 * math.pi * s / steps
            tx = int(cx + math.cos(ang) * radius)
            ty = int(cy + math.sin(ang) * radius)
            if not (55 <= tx <= FIELD_W - 55 and 55 <= ty <= FIELD_H - 55):
                continue
            test_rect = pygame.Rect(0, 0, hitbox_size, hitbox_size)
            test_rect.center = (tx, ty)
            if not any(test_rect.colliderect(o["rect"]) for o in field_objs):
                return pygame.math.Vector2(tx, ty)
    return pygame.math.Vector2(85, 300)


# =========================================================================
# 7. ЖУРНАЛ КОНСОЛЬНЫХ КОМАНД СЕССИЙ (КЦ)
# =========================================================================
class CommandSessionRecorder:
    def __init__(self):
        self.sessions = []
        self.current_header = f"========= {time.strftime('%Y-%m-%d %H:%M:%S')} ========="
        self.current_commands = ["open_window"]
        self.active_drive_cmd = None
        self.active_drive_start_ms = 0
        self.save_callback = None

    def load_sessions(self, stored_list):
        self.sessions = list(stored_list) if stored_list else []
        self.sessions.insert(0, {
            "header": self.current_header,
            "commands": self.current_commands,
        })

    def record(self, cmd_str: str):
        cmd_clean = cmd_str.strip().rstrip(";")
        if not cmd_clean:
            return
        self.current_commands.append(cmd_clean)
        if self.save_callback:
            self.save_callback()

    def track_drive_state(self, action_key, now_ms):
        if action_key == self.active_drive_cmd:
            return
        if self.active_drive_cmd is not None:
            dur = max(20, now_ms - self.active_drive_start_ms)
            self.record(f"drive {self.active_drive_cmd} {dur}ms")
        self.active_drive_cmd = action_key
        self.active_drive_start_ms = now_ms

    def format_session_script(self, session_dict):
        header = session_dict.get("header", self.current_header)
        cmds = session_dict.get("commands", [])
        joined = "; ".join(cmds) + (";" if cmds else "")
        return f"{header}\n{joined}"

    @staticmethod
    def parse_script_text(raw_text: str):
        lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
        header = f"========= {time.strftime('%Y-%m-%d %H:%M:%S')} (IMPORT) ========="
        body_parts = []
        for ln in lines:
            if ln.startswith("===") and ln.endswith("==="):
                header = ln
            else:
                body_parts.append(ln)
        full_body = " ".join(body_parts)
        cmds = [c.strip() for c in full_body.split(";") if c.strip()]
        return {"header": header, "commands": cmds}


cmd_recorder = CommandSessionRecorder()


# =========================================================================
# 8. ТАЙМЕР МАТЧА И СИСТЕМА ПОДСЧЁТА БАЛЛОВ
# =========================================================================
class MatchTimerAndScore:
    def __init__(self, duration_sec=100.0):
        self.duration_sec = duration_sec
        self.remaining_sec = duration_sec
        self.running = False
        self.score = 0

    def start(self, log_cmd=True):
        if not self.running:
            self.running = True
            if log_cmd:
                cmd_recorder.record("timer_start")

    def pause(self, log_cmd=True):
        if self.running:
            self.running = False
            if log_cmd:
                cmd_recorder.record("timer_pause")

    def toggle(self, log_cmd=True):
        if self.running:
            self.pause(log_cmd)
        else:
            self.start(log_cmd)

    def reset(self, log_cmd=True):
        self.running = False
        self.remaining_sec = self.duration_sec
        if log_cmd:
            cmd_recorder.record("timer_reset")

    def add_score(self, delta: int, log_cmd=True):
        self.score = max(0, self.score + int(delta))
        if log_cmd:
            sign = "+" if delta >= 0 else ""
            cmd_recorder.record(f"score_add {sign}{int(delta)}")

    def reset_score(self, log_cmd=True):
        self.score = 0
        if log_cmd:
            cmd_recorder.record("score_reset")

    def update(self, dt):
        if self.running:
            self.remaining_sec = max(0.0, self.remaining_sec - dt)
            if self.remaining_sec <= 0.0:
                self.running = False
                cmd_recorder.record("timer_finished")


match_tracker = MatchTimerAndScore(100.0)


# =========================================================================
# 9. КОНСОЛЬ РАЗРАБОТЧИКА
# =========================================================================
class DeveloperConsole:
    def __init__(self):
        self.is_open = False
        self.input_text = ""
        self.logs = [
            "REM Engine // Eurobot 2027 Command Console.",
            "Команды: speed_mode 1/2/3 | lang ru/en | score_panel 0/1 | score_add 10 | timer_start",
        ]
        self.font = pygame.font.SysFont("consolas", 15, bold=True)

    def log(self, msg):
        self.logs.append(str(msg))
        if len(self.logs) > 14:
            self.logs.pop(0)

    def handle_event(self, event, ctx):
        if event.type != pygame.KEYDOWN:
            return False
        if event.unicode == "=" or event.key == pygame.K_EQUALS:
            self.is_open = not self.is_open
            cmd_recorder.record("toggle_console")
            return True
        if not self.is_open:
            return False
        if event.key == pygame.K_RETURN:
            cmd = self.input_text.strip()
            self.input_text = ""
            if cmd:
                self.execute(cmd, ctx)
        elif event.key == pygame.K_BACKSPACE:
            self.input_text = self.input_text[:-1]
        elif event.unicode and event.unicode.isprintable():
            self.input_text += event.unicode
        return True

    def execute(self, raw_cmd, ctx):
        self.log(f"] {raw_cmd}")
        cmd_recorder.record(raw_cmd)
        parts = raw_cmd.split()
        if not parts:
            return
        cmd = parts[0].lower()
        if cmd == "help":
            self.log("speed_mode 1..3 | lang ru/en | score_panel 0/1 | score_add N | timer_start/pause/reset")
            return
        if cmd == "clear":
            self.logs.clear()
            return
        if cmd == "respawn":
            ctx["respawn"]()
            return
        if cmd == "speed_mode" and len(parts) > 1:
            try:
                apply_speed_mode(int(parts[1]))
                self.log(f"speed_mode = {engine_cvars['speed_mode']} (x{engine_cvars['sv_maxspeed']})")
            except ValueError:
                self.log("Введите 1, 2 или 3")
            return
        if cmd == "lang" and len(parts) > 1:
            lv = parts[1].lower()
            if lv in ("ru", "en"):
                engine_cvars["lang"] = lv
                self.log(f"lang = {lv}")
            return
        if cmd == "score_panel" and len(parts) > 1:
            engine_cvars["score_panel"] = (parts[1] == "1")
            self.log(f"score_panel = {int(engine_cvars['score_panel'])}")
            return
        if cmd == "score_add" and len(parts) > 1:
            try:
                match_tracker.add_score(int(parts[1]), log_cmd=False)
                self.log(f"score = {match_tracker.score}")
            except ValueError:
                pass
            return
        if cmd == "score_reset":
            match_tracker.reset_score(log_cmd=False)
            self.log("score = 0")
            return
        if cmd == "timer_start":
            match_tracker.start(log_cmd=False)
            return
        if cmd == "timer_pause":
            match_tracker.pause(log_cmd=False)
            return
        if cmd == "timer_reset":
            match_tracker.reset(log_cmd=False)
            return
        if cmd == "snap_slots" and len(parts) > 1:
            engine_cvars["snap_slots"] = (parts[1] == "1")
            return
        if cmd == "sv_maxspeed" and len(parts) > 1:
            try:
                engine_cvars["sv_maxspeed"] = max(0.2, min(4.0, float(parts[1])))
            except ValueError:
                pass
            return
        self.log(f"Неизвестная команда: '{cmd}'.")

    def draw(self, surface, fps_val, telemetry_str):
        if not self.is_open:
            return
        panel = pygame.Surface((SCR_W, 290), pygame.SRCALPHA)
        panel.fill((11, 13, 17, 244))
        pygame.draw.line(panel, UI_ACCENT_ORANGE, (0, 288), (SCR_W, 288), 2)
        surface.blit(panel, (0, TOPBAR_H))
        surface.blit(self.font.render("REM // CONSOLE", True, UI_ACCENT_ORANGE), (14, TOPBAR_H + 8))
        for idx, line in enumerate(self.logs):
            surface.blit(self.font.render(line, True, UI_TEXT_MAIN), (14, TOPBAR_H + 30 + idx * 16))
        pygame.draw.rect(surface, (24, 28, 38), (12, TOPBAR_H + 258, SCR_W - 24, 24), border_radius=4)
        surface.blit(self.font.render(f"> {self.input_text}_", True, (255, 255, 255)), (18, TOPBAR_H + 261))


dev_console = DeveloperConsole()


# =========================================================================
# 10. ЗАСТАВКА И SERIAL
# =========================================================================
def play_intro():
    clock_intro = pygame.time.Clock()
    font_brand = pygame.font.SysFont("impact", 72)
    t0 = pygame.time.get_ticks()
    while pygame.time.get_ticks() - t0 < 500:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
        el = pygame.time.get_ticks() - t0
        screen.fill(UI_BG_DARK)
        txt = font_brand.render("REM // EUROBOT 2027", True, UI_ACCENT_ORANGE)
        alpha = int(255 * min(1.0, el / 140.0)) if el < 360 else int(255 * max(0.0, (500 - el) / 140.0))
        txt.set_alpha(alpha)
        screen.blit(txt, txt.get_rect(center=(SCR_W // 2, SCR_H // 2)))
        pygame.display.flip()
        clock_intro.tick(60)


play_intro()


def scan_serial_ports():
    return [p.device for p in serial.tools.list_ports.comports()]


available_ports = scan_serial_ports()
selected_com_port = available_ports[0] if available_ports else ""
SerialObj = None

clock = pygame.time.Clock()
font_title = pygame.font.SysFont("arial", 21, bold=True)
font_card  = pygame.font.SysFont("arial", 15, bold=True)
font_btn   = pygame.font.SysFont("arial", 25, bold=True)
font_hud   = pygame.font.SysFont("arial", 13, bold=True)
font_mono  = pygame.font.SysFont("consolas", 13, bold=True)


# =========================================================================
# 11. ОТРИСОВКА РОБОТА
# =========================================================================
def make_wheel_surface(m_x, m_y, w_type="omni", spin_phase=0.0, w=48, h=44, ss=2):
    sw, sh = w * ss, h * ss
    surf = pygame.Surface((sw, sh), pygame.SRCALPHA)
    wheel_y = 0 if m_y < 0 else sh - 17 * ss
    motor_y = 17 * ss if m_y < 0 else 4 * ss

    pygame.draw.rect(surf, (238, 190, 24), (5 * ss, motor_y, (w - 10) * ss, 20 * ss), border_radius=3 * ss)
    pygame.draw.rect(surf, (150, 110, 10), (5 * ss, motor_y, (w - 10) * ss, 20 * ss), 2 * ss, border_radius=3 * ss)
    pygame.draw.rect(surf, (175, 185, 200), (sw // 2 - 4 * ss, 2 * ss, 8 * ss, sh - 4 * ss), border_radius=2 * ss)

    if w_type == "omni":
        pygame.draw.rect(surf, (145, 160, 178), (0, wheel_y, sw, 17 * ss), border_radius=3 * ss)
        pygame.draw.rect(surf, (85, 98, 115), (0, wheel_y, sw, 17 * ss), max(1, ss), border_radius=3 * ss)
        diag = 1 if (m_x * m_y) >= 0 else -1
        step_px = 9 * ss
        phase_shift = int(((spin_phase / math.tau) * step_px) % step_px)
        for base_rx in range(-step_px, sw + step_px, step_px):
            rx = base_rx + phase_shift
            if diag > 0:
                pts = [(rx, wheel_y + 15 * ss), (rx + 5 * ss, wheel_y + 2 * ss),
                       (rx + 9 * ss, wheel_y + 2 * ss), (rx + 4 * ss, wheel_y + 15 * ss)]
            else:
                pts = [(rx, wheel_y + 2 * ss), (rx + 5 * ss, wheel_y + 15 * ss),
                       (rx + 9 * ss, wheel_y + 15 * ss), (rx + 4 * ss, wheel_y + 2 * ss)]
            pygame.draw.polygon(surf, (22, 26, 32), pts)
    else:
        pygame.draw.rect(surf, (34, 38, 46), (0, wheel_y, sw, 17 * ss), border_radius=3 * ss)
        pygame.draw.rect(surf, (95, 105, 120), (0, wheel_y, sw, 17 * ss), max(1, ss), border_radius=3 * ss)
        step_px = 8 * ss
        phase_shift = int(((spin_phase / math.tau) * step_px) % step_px)
        for base_rx in range(-step_px, sw + step_px, step_px):
            rx = base_rx + phase_shift
            pygame.draw.rect(surf, (68, 76, 90), (rx, wheel_y + 2 * ss, 4 * ss, 13 * ss))
    return surf


def render_robot_config_surface(cfg, scale=1.0, spin_phases=None, motor_loads=None):
    ss = 2 if engine_cvars["r_hd_supersample"] else 1
    base_size = 196
    surf = pygame.Surface((base_size * ss, base_size * ss), pygame.SRCALPHA)
    cx, cy = (base_size * ss) // 2, (base_size * ss) // 2
    shape = cfg.get("shape", "square")
    font_m = pygame.font.SysFont("arial", 11 * ss, bold=True)

    if shape == "square":
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (145, 172, 200, 235), (cx - 38 * ss, cy - 38 * ss, 76 * ss, 76 * ss), border_radius=8 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), 3 * ss, border_radius=12 * ss)
        pygame.draw.rect(surf, UI_ACCENT_ORANGE, (cx + 35 * ss, cy - 11 * ss, 10 * ss, 22 * ss), border_radius=3 * ss)
    elif shape == "circle":
        pygame.draw.circle(surf, (195, 218, 240, 235), (cx, cy), 56 * ss)
        pygame.draw.circle(surf, (150, 178, 205, 235), (cx, cy), 42 * ss)
        pygame.draw.circle(surf, (95, 125, 155), (cx, cy), 56 * ss, 3 * ss)
        pygame.draw.polygon(surf, UI_ACCENT_ORANGE, [(cx + 50 * ss, cy), (cx + 35 * ss, cy - 9 * ss), (cx + 35 * ss, cy + 9 * ss)])
    else:
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (145, 172, 200, 235), (cx - 50 * ss, cy - 30 * ss, 100 * ss, 60 * ss), border_radius=8 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), 3 * ss, border_radius=12 * ss)
        pygame.draw.polygon(surf, UI_ACCENT_ORANGE, [(cx + 58 * ss, cy), (cx + 43 * ss, cy - 9 * ss), (cx + 43 * ss, cy + 9 * ss)])

    pygame.draw.rect(surf, (38, 46, 58), (cx - 18 * ss, cy - 14 * ss, 30 * ss, 28 * ss), border_radius=4 * ss)
    pygame.draw.circle(surf, UI_ACCENT_CYAN, (cx - 8 * ss, cy - 6 * ss), 3 * ss)

    for m in cfg.get("motors", []):
        m_id = m["id"]
        ph = spin_phases.get(m_id, 0.0) if spin_phases else 0.0
        load_v = motor_loads.get(m_id, 0.0) if motor_loads else 0.0
        w_type = m.get("wheel", "omni")
        w_surf = make_wheel_surface(m["x"], m["y"], w_type=w_type, spin_phase=ph, ss=ss)
        ang_deg = m.get("angle", 0)
        if ang_deg != 0:
            w_surf = pygame.transform.rotate(w_surf, ang_deg)
        m_rect = w_surf.get_rect(center=(cx + m["x"] * ss, cy + m["y"] * ss))
        surf.blit(w_surf, m_rect)

        pygame.draw.circle(surf, (18, 22, 30), m_rect.center, 11 * ss)
        ring_c = UI_ACCENT_ORANGE if load_v > 0.1 else (UI_ACCENT_CYAN if w_type == "omni" else (240, 195, 20))
        pygame.draw.circle(surf, ring_c, m_rect.center, 11 * ss, max(1, ss))
        num_txt = font_m.render(f"M{m_id}", True, (255, 255, 255))
        surf.blit(num_txt, num_txt.get_rect(center=m_rect.center))

    final_w = max(1, int(base_size * scale))
    final_h = max(1, int(base_size * scale))
    if engine_cvars["r_antialiasing"] or ss > 1:
        surf = pygame.transform.smoothscale(surf, (final_w, final_h))
    else:
        surf = pygame.transform.scale(surf, (final_w, final_h))
    return surf


# =========================================================================
# 12. ПУЛЬТ УПРАВЛЕНИЯ
# =========================================================================
def build_fixed_remote_buttons(robot_cfg):
    num_motors = max(2, min(5, len(robot_cfg.get("motors", []))))
    fwd_keys = ["1", "2", "3", "4", "5"]
    rev_keys = ["q", "w", "e", "r", "t"]

    buttons = [
        {"x": 58,  "y": 44,  "key": "up",    "label": "▲",  "kind": "drive", "action": "fwd"},
        {"x": 24,  "y": 78,  "key": "left",  "label": "◄",  "kind": "drive", "action": "tank_left"},
        {"x": 92,  "y": 78,  "key": "right", "label": "►",  "kind": "drive", "action": "tank_right"},
        {"x": 58,  "y": 112, "key": "down",  "label": "▼",  "kind": "drive", "action": "rev"},
        {"x": 38,  "y": 156, "key": "[",     "label": "◄C", "kind": "drive", "action": "crab_left"},
        {"x": 78,  "y": 156, "key": "]",     "label": "C►", "kind": "drive", "action": "crab_right"},
    ]

    for i in range(num_motors):
        bx = 142 + i * 32
        fk = fwd_keys[i]
        rk = rev_keys[i]
        buttons.append({"x": bx, "y": 44, "key": fk, "label": fk.upper(), "kind": "motor", "motor_idx": i, "dir": 1})
        buttons.append({"x": bx, "y": 80, "key": rk, "label": rk.upper(), "kind": "motor", "motor_idx": i, "dir": -1})

    act_fwd = ["0", "9", "8"]
    act_rev = ["p", "o", "i"]
    for a_i in range(3):
        ax = 142 + a_i * 36
        buttons.append({"x": ax, "y": 126, "key": act_fwd[a_i], "label": act_fwd[a_i].upper(), "kind": "actuator", "act_idx": a_i + 1, "dir": 1})
        buttons.append({"x": ax, "y": 162, "key": act_rev[a_i], "label": act_rev[a_i].upper(), "kind": "actuator", "act_idx": a_i + 1, "dir": -1})

    return buttons


# =========================================================================
# 13. КОНФИГУРАЦИИ И ПАРАМЕТРЫ
# =========================================================================
CONFIG_FILE = "emulator_configs.json"

DEFAULT_20_PARAMS = [
    {"key": "baud_rate",        "name": "01. Скорость UART (бод)",          "val": 115200, "options": [9600, 19200, 38400, 57600, 115200]},
    {"key": "modbus_addr",      "name": "02. Адрес Modbus Slave (HEX)",     "val": 1,      "min": 1, "max": 32, "step": 1},
    {"key": "pwm_freq",         "name": "03. Частота ШИМ L298N (Гц)",       "val": 490,    "options": [490, 980, 3921, 31372]},
    {"key": "base_speed_pwm",   "name": "04. Базовая скорость (0..255)",    "val": 210,    "min": 50, "max": 255, "step": 5},
    {"key": "turn_speed_pwm",   "name": "05. Скорость разворота (0..255)",  "val": 180,    "min": 50, "max": 255, "step": 5},
    {"key": "deadzone_pwm",     "name": "06. Мёртвая зона ШИМ моторов",     "val": 35,     "min": 0, "max": 100, "step": 5},
    {"key": "accel_ramp_ms",    "name": "07. Плавный разгон (мс)",          "val": 120,    "min": 0, "max": 1000, "step": 20},
    {"key": "packet_delay_ms",  "name": "08. Интервал пакетов (мс)",        "val": 40,     "min": 10, "max": 250, "step": 5},
    {"key": "cmd_timeout_ms",   "name": "09. Таймаут автостопа МК (мс)",    "val": 350,    "min": 100, "max": 2000, "step": 50},
    {"key": "lrc_check_en",     "name": "10. Проверка LRC на Arduino",      "val": 1,      "options": [0, 1]},
    {"key": "line_ending",      "name": "11. Конец кадра",                  "val": "CRLF", "options": ["CRLF", "LF"]},
    {"key": "inv_m1",           "name": "12. Инверсия мотора M1 (0/1)",     "val": 0,      "options": [0, 1]},
    {"key": "inv_m2",           "name": "13. Инверсия мотора M2 (0/1)",     "val": 0,      "options": [0, 1]},
    {"key": "inv_m3",           "name": "14. Инверсия мотора M3 (0/1)",     "val": 0,      "options": [0, 1]},
    {"key": "inv_m4",           "name": "15. Инверсия мотора M4 (0/1)",     "val": 0,      "options": [0, 1]},
    {"key": "trim_left_pct",    "name": "16. Баланс левого борта (%)",      "val": 100,    "min": 70, "max": 130, "step": 2},
    {"key": "trim_right_pct",   "name": "17. Баланс правого борта (%)",     "val": 100,    "min": 70, "max": 130, "step": 2},
    {"key": "radio_ce_pin",     "name": "18. Пин радиомодуля CE (nRF24)",   "val": 9,      "min": 2, "max": 53, "step": 1},
    {"key": "radio_csn_pin",    "name": "19. Пин радиомодуля CSN (nRF24)",  "val": 10,     "min": 2, "max": 53, "step": 1},
    {"key": "watchdog_en",      "name": "20. Аппаратный Watchdog МК (0/1)", "val": 1,      "options": [0, 1]},
]

DEFAULT_MCU_BLOCKS = [
    {"id": "M1_L298N", "title": "Драйвер 1: Мотор M1 (ПЛ)", "x": 24,  "y": 24,  "pins": {"ENA": 5,  "IN1": 22, "IN2": 23}},
    {"id": "M2_L298N", "title": "Драйвер 1: Мотор M2 (ПП)", "x": 350, "y": 24,  "pins": {"ENB": 6,  "IN3": 24, "IN4": 25}},
    {"id": "M3_L298N", "title": "Драйвер 2: Мотор M3 (ЗЛ)", "x": 24,  "y": 152, "pins": {"ENA": 9,  "IN1": 26, "IN2": 27}},
    {"id": "M4_L298N", "title": "Драйвер 2: Мотор M4 (ЗП)", "x": 350, "y": 152, "pins": {"ENB": 10, "IN3": 28, "IN4": 29}},
    {"id": "ACT_DRV",  "title": "Актуаторы (0/9/8 - P/O/I)", "x": 24,  "y": 280, "pins": {"ACT1": 3, "ACT2": 4,  "ACT3": 7}},
    {"id": "RADIO_RF", "title": "Радиомодуль Arduino (RF)",  "x": 350, "y": 280, "pins": {"CE": 9,   "CSN": 10, "IRQ": 2}},
]


def create_eurobot_2027_stones():
    quarry_centers_mm = [
        (720, 75), (1140, 75), (1860, 75), (2280, 75),
        (720, 1925), (1140, 1925), (1860, 1925), (2280, 1925),
        (1500, 620), (1500, 1380),
    ]
    objs = []
    for qx_mm, qy_mm in quarry_centers_mm:
        cx_px = int(round(qx_mm * (FIELD_W / 3000.0)))
        cy_px = int(round(qy_mm * (FIELD_H / 2000.0)))
        for off_x in (-34, 0, 34):
            objs.append({
                "x": cx_px + off_x - 14,
                "y": cy_px - 10,
                "w": 28,
                "h": 20,
                "type": "box",
                "mat": "stone_box",
                "aruco_id": 13,
            })
    return objs


DEFAULT_DATA = {
    "robots": [
        {"name": "Eurobot 4WD Omni", "shape": "rect",
         "motors": [
             {"id": 1, "x": 36, "y": -44, "wheel": "omni", "angle": 0, "radius": 22},
             {"id": 2, "x": 36, "y": 44,  "wheel": "omni", "angle": 0, "radius": 22},
             {"id": 3, "x": -36, "y": -44, "wheel": "omni", "angle": 0, "radius": 22},
             {"id": 4, "x": -36, "y": 44,  "wheel": "omni", "angle": 0, "radius": 22},
         ]},
        {"name": "Гибрид (Пер.Omni / Зад.Std)", "shape": "rect",
         "motors": [
             {"id": 1, "x": 36, "y": -44, "wheel": "omni",     "angle": 0, "radius": 22},
             {"id": 2, "x": 36, "y": 44,  "wheel": "omni",     "angle": 0, "radius": 22},
             {"id": 3, "x": -36, "y": -44, "wheel": "standard", "angle": 0, "radius": 22},
             {"id": 4, "x": -36, "y": 44,  "wheel": "standard", "angle": 0, "radius": 22},
         ]},
        {"name": "Eurobot 2WD Standard", "shape": "square",
         "motors": [
             {"id": 1, "x": 0, "y": -44, "wheel": "standard", "angle": 0, "radius": 22},
             {"id": 2, "x": 0, "y": 44,  "wheel": "standard", "angle": 0, "radius": 22},
         ]},
    ],
    "fields": [
        {"name": "Eurobot 2027 (Camelot)", "floor_mat": "eurobot2027", "objects": create_eurobot_2027_stones()},
        {"name": "Тренировочный полигон", "floor_mat": "metal",
         "objects": [
             {"x": 240, "y": 140, "w": 40, "h": 260, "type": "wall", "mat": "brick"},
             {"x": 720, "y": 180, "w": 40, "h": 260, "type": "wall", "mat": "brick"},
             {"x": 460, "y": 260, "w": 44, "h": 44, "type": "box", "mat": "stone_box", "aruco_id": 13},
         ]}
    ],
    "mcu_configs": [],
    "mcu_params": copy.deepcopy(DEFAULT_20_PARAMS),
    "mcu_blocks": copy.deepcopy(DEFAULT_MCU_BLOCKS),
    "command_sessions": [],
}


def load_all_configs():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                robots = data.get("robots") or copy.deepcopy(DEFAULT_DATA["robots"])
                fields = data.get("fields") or copy.deepcopy(DEFAULT_DATA["fields"])
                mcu_configs = data.get("mcu_configs") or []
                mcu_params = data.get("mcu_params") or copy.deepcopy(DEFAULT_20_PARAMS)
                mcu_blocks = data.get("mcu_blocks") or copy.deepcopy(DEFAULT_MCU_BLOCKS)
                cmd_sessions = data.get("command_sessions") or []
                if not any(fld.get("floor_mat") == "eurobot2027" for fld in fields):
                    fields.insert(0, copy.deepcopy(DEFAULT_DATA["fields"][0]))
                for r in robots:
                    for m in r.get("motors", []):
                        if m.get("wheel") not in ("omni", "standard"):
                            m["wheel"] = "omni"
                        m.setdefault("radius", 22)
                return robots, fields, mcu_configs, mcu_params, mcu_blocks, cmd_sessions
        except Exception:
            pass
    return (copy.deepcopy(DEFAULT_DATA["robots"]),
            copy.deepcopy(DEFAULT_DATA["fields"]),
            [],
            copy.deepcopy(DEFAULT_DATA["mcu_params"]),
            copy.deepcopy(DEFAULT_DATA["mcu_blocks"]),
            [])


def save_all_configs():
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "robots": saved_robots,
                "fields": saved_fields,
                "mcu_configs": saved_mcu_configs,
                "mcu_params": mcu_params,
                "mcu_blocks": mcu_blocks,
                "command_sessions": cmd_recorder.sessions[:40],
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        dev_console.log(f"Ошибка сохранения: {e}")


saved_robots, saved_fields, saved_mcu_configs, mcu_params, mcu_blocks, loaded_sessions = load_all_configs()
cmd_recorder.load_sessions(loaded_sessions)
cmd_recorder.save_callback = save_all_configs

active_robot_idx = 0
active_field_idx = 0
active_mcu_cfg_idx = 0

MOTOR_SNAP_SLOTS = [
    (-36, -44), (0, -46), (36, -44),
    (-36, 44),  (0, 46),  (36, 44),
    (-36, -36), (36, -36), (-36, 36), (36, 36),
    (-48, 0),   (48, 0)
]


def snap_to_motor_slot(raw_x, raw_y, snap_radius=18):
    best_slot = None
    best_dist = snap_radius
    for sx, sy in MOTOR_SNAP_SLOTS:
        d = math.hypot(raw_x - sx, raw_y - sy)
        if d <= best_dist:
            best_dist = d
            best_slot = (sx, sy)
    if best_slot is not None:
        return best_slot
    return (round(raw_x / 6) * 6, round(raw_y / 6) * 6)


# =========================================================================
# 14. СОСТОЯНИЕ И ИСПОЛНИТЕЛЬ КОМАНД КЦ
# =========================================================================
programm_run = True
game_state = "MENU"
menu_tab = "HOME"
tab_switch_ms = pygame.time.get_ticks()
mcu_subtab = "PINS"

nav_indicator_y = float(TOPBAR_H + 12)
card_hover_scales = {}
launch_flash_ms = 0

draft_robot = copy.deepcopy(saved_robots[0])
selected_draft_motor = None
drag_motor_idx = None

draft_field = copy.deepcopy(saved_fields[0])
selected_field_obj = None
drag_field_obj = None

drag_mcu_block_idx = None
drag_mcu_offset = (0, 0)
selected_pin_target = None
generated_mcu_txt = ""
params_scroll_idx = 0
upload_status_log = ["Готов к работе."]

selected_session_idx = 0
cc_editor_text = cmd_recorder.format_session_script(cmd_recorder.sessions[0])
cc_playback_queue = []
cc_active_drive_until_ms = 0
cc_active_drive_action = None

is_recording_demo = False
is_playing_demo = False
demo_record_start_ms = 0
demo_play_start_ms = 0
recorded_demo_events = []
demo_play_cursor = 0

toast_text = ""
toast_timer = 0
load_start_ticks = 0
LOADING_DURATION_MS = 650

robot_pos = pygame.math.Vector2(85, 300)
robot_theta = 0.0
live_field_objects = []
esc_press = 0
last_key_time = 0
mouse_was_pressed = False

dragging_window = False
win_drag_offset = (0, 0)


def get_clipboard_text():
    try:
        pygame.scrap.init()
        raw = pygame.scrap.get(pygame.SCRAP_TEXT)
        if raw:
            return raw.decode("utf-8", errors="ignore").replace("\x00", "")
    except Exception:
        pass
    try:
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        txt = r.clipboard_get()
        r.destroy()
        return txt
    except Exception:
        return ""


def set_clipboard_text(text_val):
    try:
        pygame.scrap.init()
        pygame.scrap.put(pygame.SCRAP_TEXT, text_val.encode("utf-8"))
    except Exception:
        pass
    try:
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        r.clipboard_clear()
        r.clipboard_append(text_val)
        r.update()
        r.destroy()
    except Exception:
        pass


def start_executing_cc_script(script_text: str):
    global cc_playback_queue, cc_active_drive_until_ms, cc_active_drive_action
    parsed = CommandSessionRecorder.parse_script_text(script_text)
    cmds = parsed["commands"]
    if not cmds:
        show_toast("Список команд пуст!")
        return
    cc_playback_queue = list(cmds)
    cc_active_drive_until_ms = 0
    cc_active_drive_action = None
    show_toast(f"Выполнение ({len(cmds)} команд)...")


def step_cc_command_executor(now_ms):
    global cc_playback_queue, cc_active_drive_until_ms, cc_active_drive_action
    global game_state, menu_tab, tab_switch_ms, mcu_subtab, active_robot_idx, active_field_idx, load_start_ticks

    if cc_active_drive_action is not None:
        if now_ms < cc_active_drive_until_ms:
            return cc_active_drive_action
        cc_active_drive_action = None

    while cc_playback_queue:
        raw_c = cc_playback_queue.pop(0)
        parts = raw_c.split()
        if not parts:
            continue
        op = parts[0].lower()

        if op in ("open_window", "toggle_console", "timer_finished"):
            continue
        elif op == "tab" and len(parts) > 1:
            menu_tab = parts[1].upper()
            game_state = "MENU"
            tab_switch_ms = now_ms
            return None
        elif op == "mcu_subtab" and len(parts) > 1:
            menu_tab = "MCU"
            game_state = "MENU"
            mcu_subtab = parts[1].upper()
            return None
        elif op == "speed_mode" and len(parts) > 1:
            try:
                apply_speed_mode(int(parts[1]))
            except ValueError:
                pass
        elif op == "lang" and len(parts) > 1:
            lv = parts[1].lower()
            if lv in ("ru", "en"):
                engine_cvars["lang"] = lv
        elif op == "score_panel" and len(parts) > 1:
            engine_cvars["score_panel"] = (parts[1] == "1")
        elif op == "score_add" and len(parts) > 1:
            try:
                match_tracker.add_score(int(parts[1]), log_cmd=False)
            except ValueError:
                pass
        elif op == "score_reset":
            match_tracker.reset_score(log_cmd=False)
        elif op == "timer_start":
            match_tracker.start(log_cmd=False)
        elif op == "timer_pause":
            match_tracker.pause(log_cmd=False)
        elif op == "timer_reset":
            match_tracker.reset(log_cmd=False)
        elif op == "select_robot" and len(parts) > 1:
            idx = int(parts[1])
            if 0 <= idx < len(saved_robots):
                active_robot_idx = idx
        elif op == "select_field" and len(parts) > 1:
            idx = int(parts[1])
            if 0 <= idx < len(saved_fields):
                active_field_idx = idx
        elif op == "launch_match":
            game_state = "LOADING"
            load_start_ticks = now_ms
            return None
        elif op == "respawn":
            respawn_robot_safely()
        elif op == "exit_match":
            game_state = "MENU"
            menu_tab = "HOME"
        elif op == "drive" and len(parts) >= 2:
            act = parts[1]
            dur_ms = 500
            if len(parts) >= 3 and parts[2].endswith("ms"):
                try:
                    dur_ms = max(60, min(15000, int(parts[2][:-2])))
                except ValueError:
                    dur_ms = 500
            if game_state != "GAME":
                cur_fld = saved_fields[active_field_idx]
                live_field_objects[:] = [
                    {"rect": pygame.Rect(o["x"], o["y"], o["w"], o["h"]),
                     "type": o["type"], "mat": o.get("mat", "stone_box"), "aruco_id": o.get("aruco_id", 13)}
                    for o in cur_fld.get("objects", [])
                ]
                respawn_robot_safely()
                game_state = "GAME"
            cc_active_drive_action = act
            cc_active_drive_until_ms = now_ms + dur_ms
            return act
        elif op == "generate_txt":
            generate_arduino_config_text()
        elif op == "upload_arduino":
            upload_demo_to_real_robot()

    return None


def get_param_val(key, default=0):
    for p in mcu_params:
        if p["key"] == key:
            return p["val"]
    return default


def sync_radio_pins_with_params():
    for blk in mcu_blocks:
        if blk["id"] == "RADIO_RF":
            for p in mcu_params:
                if p["key"] == "radio_ce_pin":
                    p["val"] = blk["pins"].get("CE", p["val"])
                elif p["key"] == "radio_csn_pin":
                    p["val"] = blk["pins"].get("CSN", p["val"])


def generate_arduino_config_text():
    sync_radio_pins_with_params()
    cur_r = saved_robots[active_robot_idx]
    cur_f = saved_fields[active_field_idx]
    lines = [
        "# ========================================================",
        "# REM // EUROBOT 2027 ARDUINO CONFIGURATION",
        f"# DATE: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"# FIELD: {cur_f['name']}",
        f"# ROBOT: {cur_r['name']} | WHEELS: {len(cur_r['motors'])}",
        "# ========================================================",
        "",
        "[L298N_AND_RADIO_PINS]",
    ]
    for blk in mcu_blocks:
        pin_pairs = ", ".join(f"{k}=D{v}" for k, v in blk["pins"].items())
        lines.append(f"{blk['id']}: {pin_pairs}")

    lines.append("")
    lines.append("[MCU_20_PARAMETERS]")
    for p in mcu_params:
        lines.append(f"{p['key']} = {p['val']}")

    lines.append("")
    lines.append(f"[DEMO_ROUTE_FRAMES_COUNT={len(recorded_demo_events)}]")
    for step in recorded_demo_events[:200]:
        frames_joined = " | ".join(fr.strip() for fr in step["frames"])
        lines.append(f"T={step['t_ms']}ms -> {frames_joined}")

    return "\n".join(lines)


def send_frames_to_serial(frames_list):
    global SerialObj
    if SerialObj is None or not SerialObj.is_open:
        return False
    try:
        for fr in frames_list:
            SerialObj.write(fr.encode("ascii"))
        return True
    except Exception:
        return False


def upload_demo_to_real_robot():
    global SerialObj
    if not recorded_demo_events:
        show_toast("Нет записи! Нажмите [R]")
        upload_status_log.append("ОШИБКА: Список кадров маршрута пуст.")
        return
    if SerialObj is None or not SerialObj.is_open:
        show_toast("Arduino не подключен!")
        upload_status_log.append(f"ОШИБКА: Порт {selected_com_port or 'НЕ ВЫБРАН'} закрыт.")
        return

    addr = int(get_param_val("modbus_addr", 1))
    delay_s = max(0.01, int(get_param_val("packet_delay_ms", 40)) / 1000.0)
    le = "\r\n" if get_param_val("line_ending", "CRLF") == "CRLF" else "\n"

    upload_status_log.append(f"Передача ({len(recorded_demo_events)} шагов) на {selected_com_port}...")
    try:
        for step in recorded_demo_events:
            for fr in step["frames"]:
                SerialObj.write((fr.strip() + le).encode("ascii"))
            time.sleep(delay_s)
        SerialObj.write(ModbusAsciiProtocol.build_stop_all_frame(addr, le).encode("ascii"))
        upload_status_log.append("УСПЕХ: Маршрут выполнен!")
        show_toast("Маршрут выполнен на Arduino!")
    except Exception as e:
        upload_status_log.append(f"Сбой Serial: {e}")


def show_toast(msg):
    global toast_text, toast_timer
    toast_text = msg
    toast_timer = pygame.time.get_ticks()


def respawn_robot_safely():
    global robot_pos, robot_theta
    robot_physics.reset()
    cur_fld = saved_fields[active_field_idx]
    if cur_fld.get("floor_mat") == "eurobot2027":
        robot_pos = find_safe_spawn_position(live_field_objects, (85, 300))
    else:
        robot_pos = find_safe_spawn_position(live_field_objects, (FIELD_W // 2, FIELD_H // 2))
    robot_theta = 0.0


def draw_tinkercad_grid(surface, rect):
    pygame.draw.rect(surface, (16, 20, 27), rect, border_radius=8)
    for gx in range(rect.left, rect.right, 20):
        col = (34, 44, 58) if (gx - rect.left) % 100 == 0 else (24, 30, 40)
        pygame.draw.line(surface, col, (gx, rect.top), (gx, rect.bottom), 1)
    for gy in range(rect.top, rect.bottom, 20):
        col = (34, 44, 58) if (gy - rect.top) % 100 == 0 else (24, 30, 40)
        pygame.draw.line(surface, col, (rect.left, gy), (rect.right, gy), 1)
    pygame.draw.rect(surface, UI_BORDER_DIM, rect, 1, border_radius=8)


def draw_custom_window_topbar(surface, fps_val, telemetry_str, mouse_pos, mouse_clicked):
    global dragging_window, win_drag_offset, programm_run
    bar_r = pygame.Rect(0, 0, SCR_W, TOPBAR_H)
    pygame.draw.rect(surface, UI_BG_DARK, bar_r)

    for x_i in range(0, SCR_W, 4):
        t = x_i / float(SCR_W)
        r = int(UI_ACCENT_ORANGE[0] * (1 - t) + UI_ACCENT_CYAN[0] * t)
        g = int(UI_ACCENT_ORANGE[1] * (1 - t) + UI_ACCENT_CYAN[1] * t)
        b = int(UI_ACCENT_ORANGE[2] * (1 - t) + UI_ACCENT_CYAN[2] * t)
        pygame.draw.line(surface, (r, g, b), (x_i, TOPBAR_H - 1), (min(SCR_W, x_i + 4), TOPBAR_H - 1), 1)

    pygame.draw.circle(surface, UI_ACCENT_ORANGE, (14, TOPBAR_H // 2), 4)
    title_s = pygame.font.SysFont("arial", 12, bold=True).render(tr("app_title"), True, UI_TEXT_MAIN)
    surface.blit(title_s, (26, 7))

    if engine_cvars["cl_showfps"]:
        t_s = pygame.font.SysFont("consolas", 12, bold=True).render(f"FPS:{int(fps_val)} | {telemetry_str}", True, UI_ACCENT_CYAN)
        surface.blit(t_s, (SCR_W - t_s.get_width() - 74, 7))

    btn_min = pygame.Rect(SCR_W - 62, 3, 26, 22)
    btn_cls = pygame.Rect(SCR_W - 32, 3, 26, 22)
    hov_min = btn_min.collidepoint(mouse_pos)
    hov_cls = btn_cls.collidepoint(mouse_pos)

    pygame.draw.rect(surface, (36, 42, 54) if hov_min else (20, 24, 32), btn_min, border_radius=4)
    pygame.draw.rect(surface, (210, 45, 45) if hov_cls else (20, 24, 32), btn_cls, border_radius=4)
    f_ctrl = pygame.font.SysFont("arial", 12, bold=True)
    surface.blit(f_ctrl.render("—", True, UI_TEXT_MAIN), (btn_min.x + 7, btn_min.y + 3))
    surface.blit(f_ctrl.render("✕", True, UI_TEXT_MAIN), (btn_cls.x + 8, btn_cls.y + 3))

    if hov_min and mouse_clicked:
        pygame.display.iconify()
    elif hov_cls and mouse_clicked:
        cmd_recorder.record("close_window")
        programm_run = False
    elif bar_r.collidepoint(mouse_pos) and mouse_clicked and not hov_min and not hov_cls:
        dragging_window = True
        win_drag_offset = mouse_pos


# =========================================================================
# 15. ГЛАВНЫЙ ЦИКЛ ПРИЛОЖЕНИЯ
# =========================================================================
while programm_run:
    dt = clock.tick(engine_cvars["fps_max"]) / 1000.0
    dt_clamped = min(0.05, dt) if dt > 0 else 0.016
    now_ms = pygame.time.get_ticks()
    shimmer_t = now_ms * 0.00085

    mouse_pos = pygame.mouse.get_pos()
    mouse_state = pygame.mouse.get_pressed()
    mouse_left = mouse_state[0]
    mouse_clicked = mouse_left and not mouse_was_pressed
    mouse_was_pressed = mouse_left
    window_active = pygame.key.get_focused()
    keys_pressed = pygame.key.get_pressed()

    if not mouse_left:
        dragging_window = False
    elif dragging_window and sys.platform.startswith("win"):
        try:
            import ctypes
            class POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            pt = POINT()
            ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.SetWindowPos(hwnd, 0, pt.x - win_drag_offset[0], pt.y - win_drag_offset[1], 0, 0, 0x0001)
        except Exception:
            pass

    px_shift = ((mouse_pos[0] / SCR_W) - 0.5) * -5.0
    ctx = {"respawn": respawn_robot_safely, "robot": draft_robot}

    cc_forced_drive = step_cc_command_executor(now_ms)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            cmd_recorder.record("quit_app")
            programm_run = False
            continue
        if dev_console.handle_event(event, ctx):
            continue
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            drag_motor_idx = None
            drag_field_obj = None
            drag_mcu_block_idx = None
        elif event.type == pygame.MOUSEWHEEL:
            if game_state == "MENU" and menu_tab == "MCU" and mcu_subtab == "PARAMS":
                params_scroll_idx = max(0, min(len(mcu_params) - 8, params_scroll_idx - event.y))
        elif event.type == pygame.KEYDOWN:
            # Быстрое переключение 1, 2, 3 скорости через F1 / F2 / F3
            if event.key in (pygame.K_F1, pygame.K_F2, pygame.K_F3):
                m_num = 1 if event.key == pygame.K_F1 else (2 if event.key == pygame.K_F2 else 3)
                apply_speed_mode(m_num)
                cmd_recorder.record(f"speed_mode {m_num}")
                show_toast(f"{tr('lbl_speed_mode')} {m_num} (x{engine_cvars['sv_maxspeed']})")

            if game_state == "MENU" and menu_tab == "CC" and not dev_console.is_open:
                if (event.mod & pygame.KMOD_CTRL) and event.key == pygame.K_v:
                    pasted = get_clipboard_text()
                    if pasted:
                        cc_editor_text = pasted
                        show_toast("Вставлено (Ctrl+V)")
                    continue
                elif event.key == pygame.K_BACKSPACE:
                    cc_editor_text = cc_editor_text[:-1]
                    continue
                elif event.key == pygame.K_RETURN:
                    cc_editor_text += "\n"
                    continue
                elif event.unicode and event.unicode.isprintable():
                    cc_editor_text += event.unicode
                    continue

            if selected_pin_target is not None:
                b_idx, p_key = selected_pin_target
                cur_val = mcu_blocks[b_idx]["pins"][p_key]
                if event.key in (pygame.K_UP, pygame.K_RIGHT):
                    mcu_blocks[b_idx]["pins"][p_key] = min(53, cur_val + 1)
                    sync_radio_pins_with_params()
                    cmd_recorder.record(f"set_pin {mcu_blocks[b_idx]['id']}.{p_key} D{mcu_blocks[b_idx]['pins'][p_key]}")
                elif event.key in (pygame.K_DOWN, pygame.K_LEFT):
                    mcu_blocks[b_idx]["pins"][p_key] = max(0, cur_val - 1)
                    sync_radio_pins_with_params()
                    cmd_recorder.record(f"set_pin {mcu_blocks[b_idx]['id']}.{p_key} D{mcu_blocks[b_idx]['pins'][p_key]}")
                elif event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                    selected_pin_target = None
                elif event.unicode.isdigit():
                    new_v = int(str(cur_val)[-1:] + event.unicode)
                    if new_v <= 53:
                        mcu_blocks[b_idx]["pins"][p_key] = new_v
                        sync_radio_pins_with_params()
                        cmd_recorder.record(f"set_pin {mcu_blocks[b_idx]['id']}.{p_key} D{new_v}")
                continue

            if game_state == "GAME" and not dev_console.is_open:
                if event.key == pygame.K_r:
                    is_recording_demo = not is_recording_demo
                    is_playing_demo = False
                    cmd_recorder.record("demo_rec_start" if is_recording_demo else "demo_rec_stop")
                    if is_recording_demo:
                        recorded_demo_events.clear()
                        demo_record_start_ms = now_ms
                        show_toast("Запись: СТАРТ")
                    else:
                        show_toast(f"Запись остановлена ({len(recorded_demo_events)})")
                elif event.key == pygame.K_p:
                    if recorded_demo_events:
                        is_recording_demo = False
                        is_playing_demo = not is_playing_demo
                        demo_play_start_ms = now_ms
                        demo_play_cursor = 0
                        cmd_recorder.record("demo_play_toggle")
                    else:
                        show_toast("Сначала запишите маршрут [R]")
                elif event.key == pygame.K_u:
                    cmd_recorder.record("upload_arduino")
                    upload_demo_to_real_robot()
                elif event.key == pygame.K_t:
                    match_tracker.toggle(log_cmd=True)
                elif event.key == pygame.K_b:
                    engine_cvars["score_panel"] = not engine_cvars["score_panel"]
                    cmd_recorder.record(f"score_panel {int(engine_cvars['score_panel'])}")

            if event.key == pygame.K_ESCAPE:
                if now_ms - last_key_time < 500:
                    esc_press += 1
                    if esc_press >= 2:
                        cmd_recorder.record("double_esc_exit")
                        programm_run = False
                else:
                    esc_press = 1
                last_key_time = now_ms

    # =====================================================================
    # ГЛАВНОЕ МЕНЮ
    # =====================================================================
    if game_state == "MENU":
        screen.blit(carbon_bg, (0, 0))
        ember_fx.update_and_draw(screen, dt_clamped)

        nav_w = 80
        nav_panel = pygame.Surface((nav_w, SCR_H - TOPBAR_H), pygame.SRCALPHA)
        nav_panel.fill((14, 16, 22, 238))
        screen.blit(nav_panel, (0, TOPBAR_H))
        pygame.draw.line(screen, UI_BORDER_DIM, (nav_w, TOPBAR_H), (nav_w, SCR_H), 1)

        nav_buttons = [
            {"id": "HOME",      "y": TOPBAR_H + 10,  "hint": tr("nav_home")},
            {"id": "PLAY",      "y": TOPBAR_H + 82,  "hint": tr("nav_play")},
            {"id": "CFG_ROBOT", "y": TOPBAR_H + 154, "hint": tr("nav_robot")},
            {"id": "CFG_FIELD", "y": TOPBAR_H + 226, "hint": tr("nav_field")},
            {"id": "MCU",       "y": TOPBAR_H + 298, "hint": tr("nav_mcu")},
            {"id": "CC",        "y": TOPBAR_H + 370, "hint": tr("nav_cc")},
            {"id": "MANAGER",   "y": TOPBAR_H + 442, "hint": tr("nav_manager")},
            {"id": "SETTINGS",  "y": TOPBAR_H + 518, "hint": tr("nav_settings")},
        ]

        target_nav_y = next((nb["y"] for nb in nav_buttons if nb["id"] == menu_tab), TOPBAR_H + 10)
        nav_indicator_y += (target_nav_y - nav_indicator_y) * min(1.0, dt_clamped * 18.0)

        pygame.draw.rect(screen, UI_ACCENT_ORANGE, (0, int(nav_indicator_y) + 5, 4, 42), border_radius=2)

        for nb in nav_buttons:
            base_nb = pygame.Rect(10, nb["y"], 60, 50)
            is_act = (menu_tab == nb["id"])
            is_hov = base_nb.collidepoint(mouse_pos)

            if is_hov and mouse_clicked and not dev_console.is_open:
                if menu_tab != nb["id"]:
                    menu_tab = nb["id"]
                    tab_switch_ms = now_ms
                    cmd_recorder.record(f"tab {menu_tab}")
                    if menu_tab == "CC":
                        selected_session_idx = 0
                        cc_editor_text = cmd_recorder.format_session_script(cmd_recorder.sessions[0])
                drag_motor_idx = None
                drag_field_obj = None
                selected_pin_target = None

            if is_act or is_hov:
                draw_esports_card(
                    screen, base_nb, hovered=is_hov, active=is_act,
                    accent=UI_ACCENT_ORANGE, shimmer_phase=shimmer_t, glow_shadow=True
                )

            cx, cy = base_nb.center
            c_ico = (255, 255, 255) if is_act else (UI_ACCENT_CYAN if is_hov else UI_TEXT_MUTED)
            if nb["id"] == "HOME":
                pygame.draw.polygon(screen, c_ico, [(cx, cy - 12), (cx - 12, cy), (cx + 12, cy)], 2)
                pygame.draw.rect(screen, c_ico, (cx - 8, cy, 16, 11), 2)
            elif nb["id"] == "PLAY":
                pygame.draw.circle(screen, c_ico, (cx, cy), 14, 2)
                pygame.draw.polygon(screen, c_ico, [(cx - 4, cy - 6), (cx - 4, cy + 6), (cx + 7, cy)])
            elif nb["id"] == "CFG_ROBOT":
                pygame.draw.rect(screen, c_ico, (cx - 10, cy - 6, 20, 14), 2, border_radius=3)
                pygame.draw.line(screen, c_ico, (cx, cy - 6), (cx, cy - 13), 2)
                pygame.draw.circle(screen, c_ico, (cx - 4, cy), 2)
                pygame.draw.circle(screen, c_ico, (cx + 4, cy), 2)
            elif nb["id"] == "CFG_FIELD":
                pygame.draw.rect(screen, c_ico, (cx - 11, cy - 11, 22, 22), 2)
                pygame.draw.line(screen, c_ico, (cx - 11, cy), (cx + 11, cy), 1)
                pygame.draw.line(screen, c_ico, (cx, cy - 11), (cx, cy + 11), 1)
            elif nb["id"] == "MCU":
                pygame.draw.rect(screen, c_ico, (cx - 9, cy - 9, 18, 18), 2, border_radius=2)
                for p_off in (-5, 0, 5):
                    pygame.draw.line(screen, c_ico, (cx - 13, cy + p_off), (cx - 9, cy + p_off), 2)
                    pygame.draw.line(screen, c_ico, (cx + 9, cy + p_off), (cx + 13, cy + p_off), 2)
            elif nb["id"] == "CC":
                pygame.draw.rect(screen, c_ico, (cx - 11, cy - 9, 22, 18), 2, border_radius=3)
                pygame.draw.line(screen, c_ico, (cx - 6, cy - 3), (cx - 2, cy), 2)
                pygame.draw.line(screen, c_ico, (cx - 2, cy), (cx - 6, cy + 3), 2)
                pygame.draw.line(screen, c_ico, (cx + 1, cy + 3), (cx + 6, cy + 3), 2)
            elif nb["id"] == "MANAGER":
                for ox in (-10, -2, 6):
                    pygame.draw.rect(screen, c_ico, (cx + ox, cy - 9, 4, 18), 2)
            elif nb["id"] == "SETTINGS":
                pygame.draw.circle(screen, c_ico, (cx, cy), 9, 3)
                pygame.draw.circle(screen, c_ico, (cx, cy), 3)

            lbl = pygame.font.SysFont("arial", 9, bold=True).render(nb["hint"], True, c_ico)
            screen.blit(lbl, lbl.get_rect(center=(cx, nb["y"] + 57)))

        work_x = int(nav_w + 20 + px_shift * 0.4)
        base_y = TOPBAR_H + 14
        can_interact = not dev_console.is_open

        # -----------------------------------------------------------------
        # HOME (ГЛАВНЫЙ ЭКРАН — МИНИМАЛИЗМ)
        # -----------------------------------------------------------------
        if menu_tab == "HOME":
            screen.blit(font_title.render(tr("home_header"), True, UI_TEXT_MAIN), (work_x, base_y))
            screen.blit(font_hud.render(tr("home_sub"), True, UI_ACCENT_CYAN), (work_x, base_y + 26))

            view_area = pygame.Rect(work_x, base_y + 56, 558, 486)
            draw_esports_card(screen, view_area, hovered=view_area.collidepoint(mouse_pos), active=True, accent=UI_ACCENT_CYAN, glow_shadow=True)

            cur_r = saved_robots[active_robot_idx]
            demo_spin = {m["id"]: (now_ms * 0.004) for m in cur_r["motors"]}
            demo_load = {m["id"]: (0.45 + 0.45 * math.sin(now_ms * 0.003 + i)) for i, m in enumerate(cur_r["motors"])}
            r_showcase = render_robot_config_surface(cur_r, 1.95, spin_phases=demo_spin, motor_loads=demo_load)
            screen.blit(r_showcase, r_showcase.get_rect(center=view_area.center))

            cx_v, cy_v = view_area.center
            pygame.draw.line(screen, UI_ACCENT_ORANGE, (cx_v + 125, cy_v), (cx_v + 185, cy_v), 2)
            pygame.draw.polygon(screen, UI_ACCENT_ORANGE, [(cx_v + 190, cy_v), (cx_v + 181, cy_v - 4), (cx_v + 181, cy_v + 4)])
            screen.blit(font_hud.render("+X", True, UI_ACCENT_ORANGE), (cx_v + 148, cy_v - 18))

            pygame.draw.line(screen, UI_ACCENT_CYAN, (cx_v, cy_v - 135), (cx_v, cy_v - 188), 2)
            pygame.draw.polygon(screen, UI_ACCENT_CYAN, [(cx_v, cy_v - 193), (cx_v - 4, cy_v - 184), (cx_v + 4, cy_v - 184)])
            screen.blit(font_hud.render("+Y", True, UI_ACCENT_CYAN), (cx_v + 8, cy_v - 175))

            stat_box = pygame.Rect(work_x + 572, base_y + 56, 304, 412)
            draw_esports_card(screen, stat_box, hovered=stat_box.collidepoint(mouse_pos))
            screen.blit(font_card.render(tr("status_title"), True, UI_ACCENT_ORANGE), (stat_box.x + 16, stat_box.y + 14))

            bx_in = stat_box.x + 14
            bw_in = stat_box.w - 28
            draw_status_badge(screen, bx_in, stat_box.y + 42, bw_in, 28, tr("lbl_chassis"), cur_r["name"][:18], UI_ACCENT_CYAN, UI_BORDER_DIM)
            draw_status_badge(screen, bx_in, stat_box.y + 74, bw_in, 28, tr("lbl_motors"), f"{len(cur_r['motors'])}", UI_ACCENT_LIME, UI_BORDER_DIM)
            cur_f = saved_fields[active_field_idx]
            draw_status_badge(screen, bx_in, stat_box.y + 106, bw_in, 28, tr("lbl_field"), cur_f["name"][:17], UI_ACCENT_ORANGE, UI_BORDER_DIM)

            arduino_ok = bool(SerialObj and SerialObj.is_open)
            com_txt = selected_com_port if arduino_ok else tr("lbl_disconnected")
            draw_status_badge(
                screen, bx_in, stat_box.y + 138, bw_in, 28,
                tr("lbl_arduino"), com_txt,
                UI_ACCENT_LIME if arduino_ok else (255, 65, 65),
                UI_ACCENT_LIME if arduino_ok else (140, 45, 50)
            )
            draw_status_badge(
                screen, bx_in, stat_box.y + 170, bw_in, 28,
                tr("lbl_speed_mode"), f"{engine_cvars['speed_mode']} (x{engine_cvars['sv_maxspeed']})",
                UI_ACCENT_GOLD, UI_BORDER_DIM
            )
            draw_status_badge(
                screen, bx_in, stat_box.y + 202, bw_in, 28,
                tr("lbl_cc_cmds"), f"{len(cmd_recorder.current_commands)}",
                UI_ACCENT_CYAN, UI_BORDER_DIM
            )

            screen.blit(font_hud.render(tr("lbl_controls"), True, UI_ACCENT_ORANGE), (bx_in, stat_box.y + 240))
            f_kc = pygame.font.SysFont("consolas", 11, bold=True)

            y_k1 = stat_box.y + 262
            w_k = draw_keycap_badge(screen, bx_in, y_k1, "▲ ▼ ◄ ►", f_kc, UI_ACCENT_ORANGE)
            screen.blit(font_hud.render(tr("ctrl_move"), True, UI_TEXT_MAIN), (bx_in + w_k + 8, y_k1 + 3))

            y_k2 = stat_box.y + 290
            w1 = draw_keycap_badge(screen, bx_in, y_k2, "[", f_kc, UI_ACCENT_CYAN)
            w2 = draw_keycap_badge(screen, bx_in + w1 + 4, y_k2, "]", f_kc, UI_ACCENT_CYAN)
            screen.blit(font_hud.render(tr("ctrl_crab"), True, UI_ACCENT_CYAN), (bx_in + w1 + w2 + 12, y_k2 + 3))

            y_k3 = stat_box.y + 318
            w3 = draw_keycap_badge(screen, bx_in, y_k3, "1..5", f_kc, UI_ACCENT_ORANGE)
            w4 = draw_keycap_badge(screen, bx_in + w3 + 4, y_k3, "Q..T", f_kc, UI_ACCENT_ORANGE)
            screen.blit(font_hud.render(tr("ctrl_motors"), True, UI_TEXT_MAIN), (bx_in + w3 + w4 + 12, y_k3 + 3))

            y_k4 = stat_box.y + 346
            w5 = draw_keycap_badge(screen, bx_in, y_k4, "0,9,8", f_kc, UI_ACCENT_CYAN)
            w6 = draw_keycap_badge(screen, bx_in + w5 + 4, y_k4, "P,O,I", f_kc, UI_ACCENT_CYAN)
            screen.blit(font_hud.render(tr("ctrl_acts"), True, UI_TEXT_MAIN), (bx_in + w5 + w6 + 12, y_k4 + 3))

            y_k5 = stat_box.y + 374
            cx_k = bx_in
            for k_ch, k_desc in [("R", tr("ctrl_rec")), ("P", tr("ctrl_play")), ("F1-3", "Spd")]:
                wk = draw_keycap_badge(screen, cx_k, y_k5, k_ch, f_kc, UI_ACCENT_LIME)
                cx_k += wk + 4
                d_s = font_hud.render(k_desc, True, UI_ACCENT_LIME)
                screen.blit(d_s, (cx_k, y_k5 + 3))
                cx_k += d_s.get_width() + 8

        # -----------------------------------------------------------------
        # PLAY
        # -----------------------------------------------------------------
        elif menu_tab == "PLAY":
            screen.blit(font_title.render(tr("play_header"), True, UI_TEXT_MAIN), (work_x, base_y))
            card_w, card_h = 168, 240
            for i, r_cfg in enumerate(saved_robots[:5]):
                cx = work_x + i * (card_w + 14)
                cy = base_y + 54
                c_rect = pygame.Rect(cx, cy, card_w, card_h)
                is_hov = c_rect.collidepoint(mouse_pos)
                is_sel = (active_robot_idx == i)

                if is_hov and mouse_clicked and can_interact:
                    active_robot_idx = i
                    cmd_recorder.record(f"select_robot {i}")

                draw_esports_card(screen, c_rect, hovered=is_hov, active=is_sel, accent=UI_ACCENT_ORANGE, glow_shadow=True)
                r_img = render_robot_config_surface(r_cfg, 0.80)
                screen.blit(r_img, r_img.get_rect(center=(c_rect.centerx, c_rect.y + 84)))
                t_name = font_card.render(r_cfg["name"][:18], True, UI_TEXT_MAIN)
                screen.blit(t_name, t_name.get_rect(center=(c_rect.centerx, c_rect.y + 172)))

                badge_r = pygame.Rect(c_rect.centerx - 48, c_rect.y + 196, 96, 26)
                pygame.draw.rect(screen, UI_ACCENT_ORANGE if is_sel else (34, 40, 52), badge_r, border_radius=4)
                b_txt = font_hud.render(tr("btn_selected") if is_sel else tr("btn_select"), True, (255, 255, 255))
                screen.blit(b_txt, b_txt.get_rect(center=badge_r.center))

        # -----------------------------------------------------------------
        # CFG_ROBOT
        # -----------------------------------------------------------------
        elif menu_tab == "CFG_ROBOT":
            screen.blit(font_title.render("КОНСТРУКТОР РОБОТА", True, UI_TEXT_MAIN), (work_x, base_y))
            left_panel = pygame.Rect(work_x, base_y + 42, 220, 526)
            draw_esports_card(screen, left_panel)

            screen.blit(font_card.render("МОТОРЫ (ДО 5 ШТ.)", True, UI_ACCENT_ORANGE), (left_panel.x + 14, left_panel.y + 14))
            btn_add_motor = pygame.Rect(left_panel.x + 14, left_panel.y + 40, 192, 36)
            pygame.draw.rect(screen, (38, 46, 62), btn_add_motor, border_radius=6)
            pygame.draw.rect(screen, UI_ACCENT_CYAN, btn_add_motor, 1, border_radius=6)
            screen.blit(font_card.render("+ ДОБАВИТЬ МОТОР", True, UI_TEXT_MAIN), (btn_add_motor.x + 24, btn_add_motor.y + 8))
            if btn_add_motor.collidepoint(mouse_pos) and mouse_clicked and can_interact and len(draft_robot["motors"]) < 5:
                used = {m["id"] for m in draft_robot["motors"]}
                new_id = next(i for i in range(1, 99) if i not in used)
                slot_x, slot_y = MOTOR_SNAP_SLOTS[(new_id - 1) % len(MOTOR_SNAP_SLOTS)] if engine_cvars["snap_slots"] else (0, 0)
                draft_robot["motors"].append({"id": new_id, "x": slot_x, "y": slot_y, "wheel": "omni", "angle": 0, "radius": 22})
                selected_draft_motor = len(draft_robot["motors"]) - 1
                cmd_recorder.record(f"robot_add_motor M{new_id}")

            btn_snap = pygame.Rect(left_panel.x + 14, left_panel.y + 86, 192, 36)
            snap_on = engine_cvars["snap_slots"]
            pygame.draw.rect(screen, UI_ACCENT_ORANGE if snap_on else (38, 46, 62), btn_snap, border_radius=6)
            screen.blit(font_card.render(f"СЛОТЫ: {'ВКЛ' if snap_on else 'ВЫКЛ'}", True, (255, 255, 255)), (btn_snap.x + 48, btn_snap.y + 8))
            if btn_snap.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                engine_cvars["snap_slots"] = not snap_on
                cmd_recorder.record(f"snap_slots {int(engine_cvars['snap_slots'])}")

            if selected_draft_motor is not None and 0 <= selected_draft_motor < len(draft_robot["motors"]):
                cur_m = draft_robot["motors"][selected_draft_motor]
                w_t = cur_m.get("wheel", "omni")
                screen.blit(font_card.render(f"МОТОР M{cur_m['id']} ({cur_m['x']}, {cur_m['y']})", True, UI_ACCENT_CYAN), (left_panel.x + 14, left_panel.y + 142))

                btn_wtype = pygame.Rect(left_panel.x + 14, left_panel.y + 170, 192, 40)
                pygame.draw.rect(screen, (32, 85, 110) if w_t == "omni" else (70, 58, 35), btn_wtype, border_radius=6)
                pygame.draw.rect(screen, UI_ACCENT_CYAN if w_t == "omni" else (240, 195, 20), btn_wtype, 1, border_radius=6)
                w_lbl = "ТИП: OMNI (РОЛИКИ)" if w_t == "omni" else "ТИП: STANDARD"
                screen.blit(font_hud.render(w_lbl, True, (255, 255, 255)), (btn_wtype.x + 18, btn_wtype.y + 12))
                if btn_wtype.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cur_m["wheel"] = "standard" if w_t == "omni" else "omni"
                    cmd_recorder.record(f"motor_wheel M{cur_m['id']} {cur_m['wheel']}")

                btn_ang = pygame.Rect(left_panel.x + 14, left_panel.y + 218, 192, 36)
                pygame.draw.rect(screen, (38, 46, 62), btn_ang, border_radius=6)
                screen.blit(font_hud.render(f"Угол α: {cur_m.get('angle', 0)}° (+45°)", True, UI_TEXT_MAIN), (btn_ang.x + 26, btn_ang.y + 10))
                if btn_ang.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cur_m["angle"] = (cur_m.get("angle", 0) + 45) % 360
                    cmd_recorder.record(f"motor_angle M{cur_m['id']} {cur_m['angle']}")

                btn_del_m = pygame.Rect(left_panel.x + 14, left_panel.y + 264, 192, 36)
                pygame.draw.rect(screen, (180, 45, 45), btn_del_m, border_radius=6)
                screen.blit(font_card.render("УДАЛИТЬ МОТОР", True, (255, 255, 255)), (btn_del_m.x + 34, btn_del_m.y + 8))
                if btn_del_m.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    del_id = cur_m["id"]
                    draft_robot["motors"].pop(selected_draft_motor)
                    selected_draft_motor = None
                    drag_motor_idx = None
                    cmd_recorder.record(f"robot_del_motor M{del_id}")

            workplane = pygame.Rect(work_x + 232, base_y + 42, 424, 526)
            draw_tinkercad_grid(screen, workplane)
            wp_center = workplane.center
            r_preview = render_robot_config_surface(draft_robot, 1.8)
            screen.blit(r_preview, r_preview.get_rect(center=wp_center))

            if engine_cvars["snap_slots"]:
                for sx, sy in MOTOR_SNAP_SLOTS:
                    px = wp_center[0] + int(sx * 1.8)
                    py = wp_center[1] + int(sy * 1.8)
                    pygame.draw.circle(screen, UI_ACCENT_CYAN, (px, py), 4, 1)

            for idx_m, m in enumerate(draft_robot["motors"]):
                mx = wp_center[0] + int(m["x"] * 1.8)
                my = wp_center[1] + int(m["y"] * 1.8)
                m_box = pygame.Rect(mx - 26, my - 26, 52, 52)
                if selected_draft_motor == idx_m:
                    pygame.draw.rect(screen, UI_ACCENT_ORANGE, m_box, 2, border_radius=6)
                if m_box.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    selected_draft_motor = idx_m
                    drag_motor_idx = idx_m
            if drag_motor_idx is not None and 0 <= drag_motor_idx < len(draft_robot["motors"]) and mouse_left and can_interact:
                raw_x = (mouse_pos[0] - wp_center[0]) / 1.8
                raw_y = (mouse_pos[1] - wp_center[1]) / 1.8
                if engine_cvars["snap_slots"]:
                    snapped_x, snapped_y = snap_to_motor_slot(raw_x, raw_y)
                else:
                    snapped_x = round(raw_x / 6) * 6
                    snapped_y = round(raw_y / 6) * 6
                draft_robot["motors"][drag_motor_idx]["x"] = snapped_x
                draft_robot["motors"][drag_motor_idx]["y"] = snapped_y

            right_panel = pygame.Rect(work_x + 668, base_y + 42, 218, 526)
            draw_esports_card(screen, right_panel)
            screen.blit(font_card.render("ФОРМА КОРПУСА:", True, UI_TEXT_MAIN), (right_panel.x + 15, right_panel.y + 14))
            for s_i, (s_code, s_lbl) in enumerate([("square", "КВАДРАТ"), ("circle", "КРУГ"), ("rect", "ПРЯМОУГ.")]):
                s_card = pygame.Rect(right_panel.x + 15, right_panel.y + 48 + s_i * 92, 188, 80)
                is_sh = (draft_robot["shape"] == s_code)
                draw_esports_card(screen, s_card, hovered=s_card.collidepoint(mouse_pos), active=is_sh, accent=UI_ACCENT_ORANGE)
                screen.blit(font_card.render(s_lbl, True, (255, 255, 255)), (s_card.x + 16, s_card.y + 30))
                if s_card.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    draft_robot["shape"] = s_code
                    cmd_recorder.record(f"robot_shape {s_code}")

            btn_save_r = pygame.Rect(right_panel.x + 15, right_panel.bottom - 60, 188, 46)
            pygame.draw.rect(screen, UI_ACCENT_ORANGE, btn_save_r, border_radius=6)
            screen.blit(font_card.render("СОХРАНИТЬ ШАССИ", True, (255, 255, 255)), (btn_save_r.x + 24, btn_save_r.y + 13))
            if btn_save_r.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                new_cfg = copy.deepcopy(draft_robot)
                new_cfg["name"] = f"Робот #{len(saved_robots) + 1} ({len(new_cfg['motors'])}W)"
                saved_robots.append(new_cfg)
                active_robot_idx = len(saved_robots) - 1
                cmd_recorder.record(f"save_robot {active_robot_idx}")
                save_all_configs()
                show_toast(f"Сохранено: {new_cfg['name']}")

        # -----------------------------------------------------------------
        # CFG_FIELD
        # -----------------------------------------------------------------
        elif menu_tab == "CFG_FIELD":
            screen.blit(font_title.render("РЕДАКТОР ПОЛЯ // EUROBOT 2027", True, UI_TEXT_MAIN), (work_x, base_y))
            l_fld = pygame.Rect(work_x, base_y + 42, 215, 526)
            draw_esports_card(screen, l_fld)

            btn_eb27 = pygame.Rect(l_fld.x + 14, l_fld.y + 14, 187, 38)
            pygame.draw.rect(screen, UI_ACCENT_ORANGE, btn_eb27, border_radius=6)
            screen.blit(font_card.render("СБРОС EUROBOT 2027", True, (255, 255, 255)), (btn_eb27.x + 14, btn_eb27.y + 9))
            if btn_eb27.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_field["name"] = "Eurobot 2027 (Camelot)"
                draft_field["floor_mat"] = "eurobot2027"
                draft_field["objects"] = create_eurobot_2027_stones()
                selected_field_obj = None
                cmd_recorder.record("field_reset_eurobot2027")

            btn_add_wall = pygame.Rect(l_fld.x + 14, l_fld.y + 62, 90, 36)
            btn_add_box = pygame.Rect(l_fld.x + 111, l_fld.y + 62, 90, 36)
            pygame.draw.rect(screen, (168, 68, 56), btn_add_wall, border_radius=6)
            pygame.draw.rect(screen, (196, 166, 122), btn_add_box, border_radius=6)
            screen.blit(font_hud.render("+ СТЕНА", True, (255, 255, 255)), (btn_add_wall.x + 14, btn_add_wall.y + 10))
            screen.blit(font_hud.render("+ КАМЕНЬ", True, (20, 22, 26)), (btn_add_box.x + 12, btn_add_box.y + 10))
            if btn_add_wall.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_field["objects"].append({"x": 460, "y": 280, "w": 60, "h": 24, "type": "wall", "mat": "brick"})
                selected_field_obj = len(draft_field["objects"]) - 1
                cmd_recorder.record("field_add_wall")
            if btn_add_box.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_field["objects"].append({"x": 480, "y": 290, "w": 28, "h": 20, "type": "box", "mat": "stone_box", "aruco_id": 13})
                selected_field_obj = len(draft_field["objects"]) - 1
                cmd_recorder.record("field_add_stone")

            if selected_field_obj is not None and 0 <= selected_field_obj < len(draft_field["objects"]):
                fo = draft_field["objects"][selected_field_obj]
                btn_rot = pygame.Rect(l_fld.x + 14, l_fld.y + 128, 187, 34)
                btn_del_o = pygame.Rect(l_fld.x + 14, l_fld.y + 168, 187, 34)
                pygame.draw.rect(screen, (38, 46, 62), btn_rot, border_radius=6)
                pygame.draw.rect(screen, (180, 45, 45), btn_del_o, border_radius=6)
                screen.blit(font_hud.render("ПОВЕРНУТЬ 90°", True, (255, 255, 255)), (btn_rot.x + 42, btn_rot.y + 9))
                screen.blit(font_hud.render("УДАЛИТЬ ОБЪЕКТ", True, (255, 255, 255)), (btn_del_o.x + 36, btn_del_o.y + 9))
                if btn_rot.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    fo["w"], fo["h"] = fo["h"], fo["w"]
                    cmd_recorder.record("field_rotate_obj")
                if btn_del_o.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    draft_field["objects"].pop(selected_field_obj)
                    selected_field_obj = None
                    drag_field_obj = None
                    cmd_recorder.record("field_del_obj")

            btn_save_fld = pygame.Rect(l_fld.x + 14, l_fld.bottom - 58, 187, 44)
            pygame.draw.rect(screen, UI_ACCENT_ORANGE, btn_save_fld, border_radius=6)
            screen.blit(font_card.render("СОХРАНИТЬ ПОЛЕ", True, (255, 255, 255)), (btn_save_fld.x + 24, btn_save_fld.y + 12))
            if btn_save_fld.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                new_fld = copy.deepcopy(draft_field)
                new_fld["name"] = f"Поле #{len(saved_fields) + 1}"
                saved_fields.append(new_fld)
                active_field_idx = len(saved_fields) - 1
                cmd_recorder.record(f"save_field {active_field_idx}")
                save_all_configs()
                show_toast(f"Сохранено: {new_fld['name']}")

            map_rect = pygame.Rect(work_x + 230, base_y + 70, 650, 390)
            fm_key = draft_field.get("floor_mat", "eurobot2027")
            fm_preview = pygame.transform.smoothscale(get_floor_surface(fm_key), (map_rect.w, map_rect.h))
            screen.blit(fm_preview, map_rect.topleft)
            pygame.draw.rect(screen, UI_ACCENT_CYAN, map_rect, 1, border_radius=4)
            for f_i, obj in enumerate(draft_field["objects"]):
                ox = map_rect.x + int(obj["x"] * 0.65)
                oy = map_rect.y + int(obj["y"] * 0.65)
                ow = max(4, int(obj["w"] * 0.65))
                oh = max(4, int(obj["h"] * 0.65))
                o_r = pygame.Rect(ox, oy, ow, oh)
                m_col = MATERIALS.get(obj.get("mat", "stone_box"), MATERIALS["stone_box"])["color"]
                pygame.draw.rect(screen, m_col, o_r, border_radius=2)
                if obj.get("mat") == "stone_box":
                    draw_aruco_marker(screen, o_r.inflate(-4, -4), 13)
                if selected_field_obj == f_i:
                    pygame.draw.rect(screen, UI_ACCENT_ORANGE, o_r, 2, border_radius=2)
                if o_r.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    selected_field_obj = f_i
                    drag_field_obj = f_i
            if drag_field_obj is not None and 0 <= drag_field_obj < len(draft_field["objects"]) and mouse_left and can_interact:
                nx = round(int((mouse_pos[0] - map_rect.x) / 0.65) / 5) * 5
                ny = round(int((mouse_pos[1] - map_rect.y) / 0.65) / 5) * 5
                draft_field["objects"][drag_field_obj]["x"] = max(0, min(960, nx))
                draft_field["objects"][drag_field_obj]["y"] = max(0, min(570, ny))

        # -----------------------------------------------------------------
        # MCU
        # -----------------------------------------------------------------
        elif menu_tab == "MCU":
            screen.blit(font_title.render("МК // ARDUINO И ПИНЫ", True, UI_TEXT_MAIN), (work_x, base_y))

            subtabs = [
                ("PINS",   "1. ПИНЫ L298N И РАДИО"),
                ("GEN",    "2. ГЕНЕРАЦИЯ .TXT"),
                ("UPLOAD", "3. COM-ПОРТ И ЗАЛИВКА"),
                ("PARAMS", "4. 20 ПАРАМЕТРОВ МК"),
            ]
            for st_i, (st_id, st_lbl) in enumerate(subtabs):
                sr = pygame.Rect(work_x + st_i * 222, base_y + 34, 214, 34)
                is_st = (mcu_subtab == st_id)
                draw_esports_card(screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_st, accent=UI_ACCENT_ORANGE)
                t_st = font_hud.render(st_lbl, True, (255, 255, 255) if is_st else UI_TEXT_MUTED)
                screen.blit(t_st, t_st.get_rect(center=sr.center))
                if sr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    mcu_subtab = st_id
                    selected_pin_target = None
                    cmd_recorder.record(f"mcu_subtab {st_id}")
                    if st_id == "GEN":
                        generated_mcu_txt = generate_arduino_config_text()

            if mcu_subtab == "PINS":
                canvas_r = pygame.Rect(work_x, base_y + 80, 630, 488)
                draw_tinkercad_grid(screen, canvas_r)

                rob_center = (canvas_r.centerx, canvas_r.centery)
                r_img = render_robot_config_surface(saved_robots[active_robot_idx], 1.35)
                screen.blit(r_img, r_img.get_rect(center=rob_center))

                for b_i, blk in enumerate(mcu_blocks):
                    bx = canvas_r.x + blk["x"]
                    by = canvas_r.y + blk["y"]
                    bw, bh = 252, 110
                    b_rect = pygame.Rect(bx, by, bw, bh)
                    is_radio = (blk["id"] == "RADIO_RF")

                    pygame.draw.line(screen, UI_ACCENT_CYAN if is_radio else UI_ACCENT_ORANGE, b_rect.center, rob_center, 2)
                    draw_esports_card(screen, b_rect, hovered=b_rect.collidepoint(mouse_pos), active=is_radio, accent=UI_ACCENT_CYAN)

                    hdr_r = pygame.Rect(bx, by, bw, 26)
                    screen.blit(font_hud.render(blk["title"], True, UI_ACCENT_CYAN if is_radio else UI_ACCENT_ORANGE), (bx + 10, by + 6))

                    if hdr_r.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        drag_mcu_block_idx = b_i
                        drag_mcu_offset = (mouse_pos[0] - bx, mouse_pos[1] - by)

                    for p_i, (p_name, p_val) in enumerate(blk["pins"].items()):
                        pr = pygame.Rect(bx + 8 + p_i * 79, by + 34, 73, 64)
                        is_sel_pin = (selected_pin_target == (b_i, p_name))
                        pygame.draw.rect(screen, UI_ACCENT_ORANGE if is_sel_pin else (32, 38, 50), pr, border_radius=6)
                        pygame.draw.rect(screen, UI_ACCENT_CYAN if is_sel_pin else UI_BORDER_DIM, pr, 1, border_radius=6)
                        screen.blit(font_hud.render(p_name, True, UI_TEXT_MUTED), (pr.x + 8, pr.y + 6))
                        screen.blit(font_card.render(f"D{p_val}", True, (255, 255, 255)), (pr.x + 14, pr.y + 32))
                        if pr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                            selected_pin_target = (b_i, p_name)

                if drag_mcu_block_idx is not None and mouse_left and can_interact:
                    mcu_blocks[drag_mcu_block_idx]["x"] = max(8, min(canvas_r.w - 260, mouse_pos[0] - canvas_r.x - drag_mcu_offset[0]))
                    mcu_blocks[drag_mcu_block_idx]["y"] = max(8, min(canvas_r.h - 118, mouse_pos[1] - canvas_r.y - drag_mcu_offset[1]))

                side_p = pygame.Rect(work_x + 644, base_y + 80, 242, 488)
                draw_esports_card(screen, side_p)
                screen.blit(font_card.render("НАСТРОЙКА ПИНОВ:", True, UI_ACCENT_ORANGE), (side_p.x + 14, side_p.y + 16))
                if selected_pin_target is not None:
                    bi, pn = selected_pin_target
                    pv = mcu_blocks[bi]["pins"][pn]
                    screen.blit(font_card.render(f"ПИН {pn} = D{pv}", True, UI_ACCENT_LIME), (side_p.x + 14, side_p.y + 60))
                    b_plus = pygame.Rect(side_p.x + 14, side_p.y + 96, 100, 36)
                    b_minus = pygame.Rect(side_p.x + 126, side_p.y + 96, 100, 36)
                    pygame.draw.rect(screen, (38, 46, 62), b_plus, border_radius=6)
                    pygame.draw.rect(screen, (38, 46, 62), b_minus, border_radius=6)
                    screen.blit(font_card.render("+1", True, (255, 255, 255)), (b_plus.x + 40, b_plus.y + 8))
                    screen.blit(font_card.render("-1", True, (255, 255, 255)), (b_minus.x + 42, b_minus.y + 8))
                    if b_plus.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        mcu_blocks[bi]["pins"][pn] = min(53, pv + 1)
                        sync_radio_pins_with_params()
                        cmd_recorder.record(f"set_pin {mcu_blocks[bi]['id']}.{pn} D{mcu_blocks[bi]['pins'][pn]}")
                    if b_minus.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        mcu_blocks[bi]["pins"][pn] = max(0, pv - 1)
                        sync_radio_pins_with_params()
                        cmd_recorder.record(f"set_pin {mcu_blocks[bi]['id']}.{pn} D{mcu_blocks[bi]['pins'][pn]}")

                btn_save_pins = pygame.Rect(side_p.x + 14, side_p.bottom - 58, 214, 44)
                pygame.draw.rect(screen, UI_ACCENT_ORANGE, btn_save_pins, border_radius=6)
                screen.blit(font_card.render("СОХРАНИТЬ РАСПИНОВКУ", True, (255, 255, 255)), (btn_save_pins.x + 14, btn_save_pins.y + 12))
                if btn_save_pins.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    sync_radio_pins_with_params()
                    cmd_recorder.record("save_pins")
                    save_all_configs()
                    show_toast("Распиновка сохранена!")

            elif mcu_subtab == "GEN":
                if not generated_mcu_txt:
                    generated_mcu_txt = generate_arduino_config_text()
                txt_box = pygame.Rect(work_x, base_y + 80, 610, 488)
                draw_esports_card(screen, txt_box)
                for l_i, line in enumerate(generated_mcu_txt.splitlines()[:25]):
                    col_l = UI_ACCENT_CYAN if line.startswith("#") else (UI_ACCENT_ORANGE if line.startswith("[") else UI_TEXT_MAIN)
                    screen.blit(font_mono.render(line[:76], True, col_l), (txt_box.x + 12, txt_box.y + 10 + l_i * 18))

                gen_side = pygame.Rect(work_x + 624, base_y + 80, 262, 488)
                draw_esports_card(screen, gen_side)
                cur_f = saved_fields[active_field_idx]
                cur_r = saved_robots[active_robot_idx]
                b_export_txt = pygame.Rect(gen_side.x + 14, gen_side.y + 24, 234, 44)
                pygame.draw.rect(screen, UI_ACCENT_ORANGE, b_export_txt, border_radius=6)
                screen.blit(font_card.render("СОХРАНИТЬ В .TXT", True, (255, 255, 255)), (b_export_txt.x + 48, b_export_txt.y + 12))
                if b_export_txt.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    generated_mcu_txt = generate_arduino_config_text()
                    fname = f"arduino_cfg_{cur_f.get('floor_mat', 'field')}_{len(saved_mcu_configs)+1}.txt"
                    with open(fname, "w", encoding="utf-8") as tf:
                        tf.write(generated_mcu_txt)
                    saved_mcu_configs.append({
                        "name": fname,
                        "field_name": cur_f["name"],
                        "robot_name": cur_r["name"],
                        "text": generated_mcu_txt,
                        "demo": copy.deepcopy(recorded_demo_events),
                    })
                    active_mcu_cfg_idx = len(saved_mcu_configs) - 1
                    cmd_recorder.record(f"export_txt {fname}")
                    save_all_configs()
                    show_toast(f"Создан файл: {fname}")

            elif mcu_subtab == "UPLOAD":
                up_left = pygame.Rect(work_x, base_y + 80, 420, 488)
                draw_esports_card(screen, up_left)
                screen.blit(font_card.render("COM-ПОРТ ARDUINO:", True, UI_ACCENT_ORANGE), (up_left.x + 16, up_left.y + 16))

                btn_scan = pygame.Rect(up_left.x + 16, up_left.y + 48, 190, 36)
                pygame.draw.rect(screen, (38, 46, 62), btn_scan, border_radius=6)
                screen.blit(font_hud.render("СКАНИРОВАТЬ ПОРТЫ", True, (255, 255, 255)), (btn_scan.x + 24, btn_scan.y + 10))
                if btn_scan.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    available_ports = scan_serial_ports()
                    if available_ports and not selected_com_port:
                        selected_com_port = available_ports[0]
                    cmd_recorder.record("scan_com_ports")

                for p_i, p_dev in enumerate(available_ports[:4]):
                    pr = pygame.Rect(up_left.x + 16 + p_i * 96, up_left.y + 96, 88, 36)
                    is_p = (selected_com_port == p_dev)
                    pygame.draw.rect(screen, UI_ACCENT_ORANGE if is_p else (38, 46, 62), pr, border_radius=6)
                    screen.blit(font_card.render(p_dev, True, (255, 255, 255)), (pr.x + 16, pr.y + 8))
                    if pr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        selected_com_port = p_dev
                        cmd_recorder.record(f"select_com {p_dev}")

                is_open = bool(SerialObj and SerialObj.is_open)
                btn_conn = pygame.Rect(up_left.x + 16, up_left.y + 148, 388, 42)
                pygame.draw.rect(screen, (180, 45, 45) if is_open else (32, 130, 85), btn_conn, border_radius=6)
                conn_lbl = f"ОТКЛЮЧИТЬ {selected_com_port}" if is_open else f"ПОДКЛЮЧИТЬ {selected_com_port or 'COM'}"
                screen.blit(font_card.render(conn_lbl, True, (255, 255, 255)), (btn_conn.x + 95, btn_conn.y + 11))
                if btn_conn.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    if is_open:
                        SerialObj.close()
                        SerialObj = None
                        cmd_recorder.record("disconnect_com")
                    elif selected_com_port:
                        try:
                            baud = int(get_param_val("baud_rate", 115200))
                            SerialObj = serial.Serial(selected_com_port, baudrate=baud, timeout=0.05)
                            cmd_recorder.record(f"connect_com {selected_com_port}")
                            show_toast(f"Подключено: {selected_com_port}")
                        except Exception as e:
                            upload_status_log.append(f"Ошибка: {e}")

                btn_run_real = pygame.Rect(up_left.x + 16, up_left.y + 216, 388, 54)
                pygame.draw.rect(screen, UI_ACCENT_ORANGE, btn_run_real, border_radius=6)
                screen.blit(font_card.render(f"ПРОЕХАТЬ ПО ЗАПИСИ ({len(recorded_demo_events)})", True, (255, 255, 255)), (btn_run_real.x + 68, btn_run_real.y + 18))
                if btn_run_real.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cmd_recorder.record("upload_arduino")
                    upload_demo_to_real_robot()

                up_right = pygame.Rect(work_x + 436, base_y + 80, 450, 488)
                draw_esports_card(screen, up_right)
                for lg_i, lg_line in enumerate(upload_status_log[-20:]):
                    screen.blit(font_mono.render(lg_line[:56], True, UI_TEXT_MAIN), (up_right.x + 14, up_right.y + 20 + lg_i * 20))

            elif mcu_subtab == "PARAMS":
                p_area = pygame.Rect(work_x, base_y + 80, 886, 488)
                draw_esports_card(screen, p_area)
                for row_i in range(8):
                    idx_p = params_scroll_idx + row_i
                    if idx_p >= len(mcu_params):
                        break
                    param = mcu_params[idx_p]
                    rr = pygame.Rect(p_area.x + 16, p_area.y + 24 + row_i * 54, 854, 44)
                    pygame.draw.rect(screen, (28, 33, 44), rr, border_radius=6)
                    screen.blit(font_card.render(param["name"], True, UI_TEXT_MAIN), (rr.x + 14, rr.y + 12))

                    b_dec = pygame.Rect(rr.right - 220, rr.y + 7, 42, 30)
                    val_r = pygame.Rect(rr.right - 170, rr.y + 7, 110, 30)
                    b_inc = pygame.Rect(rr.right - 52, rr.y + 7, 42, 30)

                    pygame.draw.rect(screen, (180, 50, 50), b_dec, border_radius=5)
                    pygame.draw.rect(screen, (14, 17, 24), val_r, border_radius=5)
                    pygame.draw.rect(screen, UI_ACCENT_ORANGE, b_inc, border_radius=5)

                    screen.blit(font_card.render("-", True, (255, 255, 255)), (b_dec.x + 17, b_dec.y + 5))
                    v_txt = font_card.render(str(param["val"]), True, UI_ACCENT_CYAN)
                    screen.blit(v_txt, v_txt.get_rect(center=val_r.center))
                    screen.blit(font_card.render("+", True, (255, 255, 255)), (b_inc.x + 16, b_inc.y + 5))

                    if b_dec.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        if "options" in param:
                            opts = param["options"]
                            ci = opts.index(param["val"]) if param["val"] in opts else 0
                            param["val"] = opts[(ci - 1) % len(opts)]
                        else:
                            param["val"] = max(param["min"], param["val"] - param["step"])
                        cmd_recorder.record(f"set_param {param['key']} {param['val']}")
                        save_all_configs()
                    if b_inc.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        if "options" in param:
                            opts = param["options"]
                            ci = opts.index(param["val"]) if param["val"] in opts else 0
                            param["val"] = opts[(ci + 1) % len(opts)]
                        else:
                            param["val"] = min(param["max"], param["val"] + param["step"])
                        cmd_recorder.record(f"set_param {param['key']} {param['val']}")
                        save_all_configs()

        # -----------------------------------------------------------------
        # CC // КОМАНДНЫЙ ЦЕНТР
        # -----------------------------------------------------------------
        elif menu_tab == "CC":
            screen.blit(font_title.render(tr("cc_header"), True, UI_TEXT_MAIN), (work_x, base_y))
            screen.blit(font_hud.render(tr("cc_sub"), True, UI_ACCENT_CYAN), (work_x, base_y + 24))

            sess_list_r = pygame.Rect(work_x, base_y + 52, 275, 516)
            draw_esports_card(screen, sess_list_r)
            screen.blit(font_card.render(tr("cc_sessions"), True, UI_ACCENT_ORANGE), (sess_list_r.x + 14, sess_list_r.y + 14))

            for s_i, sess in enumerate(cmd_recorder.sessions[:8]):
                sr = pygame.Rect(sess_list_r.x + 12, sess_list_r.y + 44 + s_i * 56, 251, 48)
                is_sel_s = (selected_session_idx == s_i)
                draw_esports_card(screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_sel_s, accent=UI_ACCENT_CYAN)
                hdr_clean = sess.get("header", "").replace("=", "").strip()
                tag_lbl = tr("cc_cur_sess") if s_i == 0 else f"#{s_i}"
                screen.blit(font_hud.render(f"{tag_lbl} ({len(sess.get('commands', []))})", True, UI_ACCENT_ORANGE if s_i == 0 else UI_ACCENT_CYAN), (sr.x + 12, sr.y + 6))
                screen.blit(font_mono.render(hdr_clean[:26], True, UI_TEXT_MAIN), (sr.x + 12, sr.y + 24))
                if sr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    selected_session_idx = s_i
                    cc_editor_text = cmd_recorder.format_session_script(sess)

            ed_panel = pygame.Rect(work_x + 288, base_y + 52, 598, 516)
            draw_esports_card(screen, ed_panel, active=True, accent=UI_ACCENT_ORANGE)

            code_box = pygame.Rect(ed_panel.x + 14, ed_panel.y + 14, ed_panel.w - 28, 390)
            pygame.draw.rect(screen, (11, 13, 18), code_box, border_radius=6)
            pygame.draw.rect(screen, UI_BORDER_DIM, code_box, 1, border_radius=6)

            display_lines = []
            for raw_ln in cc_editor_text.splitlines():
                if len(raw_ln) <= 68:
                    display_lines.append(raw_ln)
                else:
                    for chunk_i in range(0, len(raw_ln), 68):
                        display_lines.append(raw_ln[chunk_i:chunk_i + 68])

            for dl_i, dl_str in enumerate(display_lines[:19]):
                c_txt = UI_ACCENT_ORANGE if dl_str.startswith("===") else UI_ACCENT_LIME
                screen.blit(font_mono.render(dl_str, True, c_txt), (code_box.x + 10, code_box.y + 10 + dl_i * 19))

            b_copy = pygame.Rect(ed_panel.x + 14, ed_panel.bottom - 96, 184, 38)
            b_paste = pygame.Rect(ed_panel.x + 206, ed_panel.bottom - 96, 184, 38)
            b_save_new = pygame.Rect(ed_panel.x + 398, ed_panel.bottom - 96, 186, 38)

            pygame.draw.rect(screen, (38, 46, 62), b_copy, border_radius=6)
            pygame.draw.rect(screen, UI_ACCENT_CYAN, b_copy, 1, border_radius=6)
            screen.blit(font_hud.render(tr("cc_copy"), True, (255, 255, 255)), (b_copy.x + 44, b_copy.y + 11))

            pygame.draw.rect(screen, (38, 46, 62), b_paste, border_radius=6)
            pygame.draw.rect(screen, UI_ACCENT_CYAN, b_paste, 1, border_radius=6)
            screen.blit(font_hud.render(tr("cc_paste"), True, (255, 255, 255)), (b_paste.x + 26, b_paste.y + 11))

            pygame.draw.rect(screen, (32, 110, 80), b_save_new, border_radius=6)
            screen.blit(font_hud.render(tr("cc_save"), True, (255, 255, 255)), (b_save_new.x + 34, b_save_new.y + 11))

            b_exec = pygame.Rect(ed_panel.x + 14, ed_panel.bottom - 50, ed_panel.w - 28, 38)
            pygame.draw.rect(screen, UI_ACCENT_ORANGE, b_exec, border_radius=6)
            exec_t = font_card.render(tr("cc_exec"), True, (255, 255, 255))
            screen.blit(exec_t, exec_t.get_rect(center=b_exec.center))

            if b_copy.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                set_clipboard_text(cc_editor_text)
                show_toast("Скопировано!")
            if b_paste.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                pasted = get_clipboard_text()
                if pasted:
                    cc_editor_text = pasted
            if b_save_new.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                parsed_new = CommandSessionRecorder.parse_script_text(cc_editor_text)
                cmd_recorder.sessions.insert(1, parsed_new)
                selected_session_idx = 1
                save_all_configs()
                show_toast("Сохранено!")
            if b_exec.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                start_executing_cc_script(cc_editor_text)

        # -----------------------------------------------------------------
        # MANAGER
        # -----------------------------------------------------------------
        elif menu_tab == "MANAGER":
            screen.blit(font_title.render("СБОРКИ", True, UI_TEXT_MAIN), (work_x, base_y))
            cols = [
                ("1. ПОЛЕ", saved_fields, "field"),
                ("2. РОБОТ", saved_robots, "robot"),
                ("3. КОНФИГ (.TXT)", saved_mcu_configs if saved_mcu_configs else [{"name": "По умолчанию"}], "mcu"),
            ]
            col_w = 280
            for c_i, (c_title, items_list, c_type) in enumerate(cols):
                cx = work_x + c_i * (col_w + 20)
                screen.blit(font_card.render(c_title, True, UI_ACCENT_CYAN), (cx, base_y + 42))
                for it_i, item in enumerate(items_list[:5]):
                    iy = base_y + 76 + it_i * 88
                    b_rect = pygame.Rect(cx, iy, col_w, 76)
                    if c_type == "field":
                        is_sel = (active_field_idx == it_i)
                    elif c_type == "robot":
                        is_sel = (active_robot_idx == it_i)
                    else:
                        is_sel = (active_mcu_cfg_idx == it_i)
                    draw_esports_card(screen, b_rect, hovered=b_rect.collidepoint(mouse_pos), active=is_sel, accent=UI_ACCENT_ORANGE)
                    screen.blit(font_card.render(item["name"][:26], True, UI_TEXT_MAIN), (cx + 15, iy + 27))
                    if b_rect.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        if c_type == "field":
                            active_field_idx = it_i
                            cmd_recorder.record(f"select_field {it_i}")
                        elif c_type == "robot":
                            active_robot_idx = it_i
                            cmd_recorder.record(f"select_robot {it_i}")
                        elif c_type == "mcu" and saved_mcu_configs:
                            active_mcu_cfg_idx = it_i
                            cmd_recorder.record(f"select_mcu_cfg {it_i}")
                            if "demo" in saved_mcu_configs[it_i]:
                                recorded_demo_events = copy.deepcopy(saved_mcu_configs[it_i]["demo"])

        # -----------------------------------------------------------------
        # SETTINGS (С РЕГУЛИРОВКОЙ 1/2/3 СКОРОСТИ, ЯЗЫКОМ RU/EN И БАЛЛАМИ)
        # -----------------------------------------------------------------
        elif menu_tab == "SETTINGS":
            screen.blit(font_title.render(tr("settings_header"), True, UI_TEXT_MAIN), (work_x, base_y))

            # 1. Переключатель 1, 2, 3 скорости
            r_spd = pygame.Rect(work_x, base_y + 48, 720, 52)
            draw_esports_card(screen, r_spd, hovered=r_spd.collidepoint(mouse_pos), active=True, accent=UI_ACCENT_ORANGE)
            screen.blit(font_card.render(tr("set_speed"), True, UI_TEXT_MAIN), (r_spd.x + 18, r_spd.y + 16))
            for sm in (1, 2, 3):
                sb = pygame.Rect(r_spd.right - 180 + (sm - 1) * 56, r_spd.y + 10, 48, 32)
                is_sm = (engine_cvars["speed_mode"] == sm)
                pygame.draw.rect(screen, UI_ACCENT_ORANGE if is_sm else (30, 36, 48), sb, border_radius=5)
                st_t = font_card.render(str(sm), True, (255, 255, 255))
                screen.blit(st_t, st_t.get_rect(center=sb.center))
                if sb.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    apply_speed_mode(sm)
                    cmd_recorder.record(f"speed_mode {sm}")

            # 2. Переключатель языка RU / EN
            r_lng = pygame.Rect(work_x, base_y + 110, 720, 52)
            draw_esports_card(screen, r_lng, hovered=r_lng.collidepoint(mouse_pos), active=True, accent=UI_ACCENT_CYAN)
            screen.blit(font_card.render(tr("set_lang"), True, UI_TEXT_MAIN), (r_lng.x + 18, r_lng.y + 16))
            for l_i, l_code in enumerate(("ru", "en")):
                lb = pygame.Rect(r_lng.right - 132 + l_i * 60, r_lng.y + 10, 52, 32)
                is_l = (engine_cvars["lang"] == l_code)
                pygame.draw.rect(screen, UI_ACCENT_CYAN if is_l else (30, 36, 48), lb, border_radius=5)
                lt_t = font_card.render(l_code.upper(), True, (11, 13, 17) if is_l else (255, 255, 255))
                screen.blit(lt_t, lt_t.get_rect(center=lb.center))
                if lb.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    engine_cvars["lang"] = l_code
                    cmd_recorder.record(f"lang {l_code}")

            # 3. Остальные чекбоксы (включая панель баллов)
            toggles = [
                ("score_panel", tr("set_score"), f"score_panel"),
                ("snap_slots", tr("set_snap"), "snap_slots"),
                ("r_shadows", tr("set_shadows"), "set_cvar r_shadows"),
                ("r_antialiasing", tr("set_aa"), "set_cvar r_antialiasing"),
                ("cl_showfps", tr("set_fps"), "set_cvar cl_showfps"),
            ]
            for idx_t, (cvar_key, label_txt, cmd_prefix) in enumerate(toggles):
                row_r = pygame.Rect(work_x, base_y + 172 + idx_t * 60, 720, 50)
                val = engine_cvars[cvar_key]
                draw_esports_card(screen, row_r, hovered=row_r.collidepoint(mouse_pos), active=val, accent=UI_ACCENT_ORANGE)
                screen.blit(font_card.render(label_txt, True, UI_TEXT_MAIN), (row_r.x + 18, row_r.y + 15))
                chk = pygame.Rect(row_r.right - 46, row_r.y + 11, 28, 28)
                pygame.draw.rect(screen, UI_ACCENT_ORANGE if val else (20, 25, 32), chk, border_radius=5)
                if row_r.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    engine_cvars[cvar_key] = not engine_cvars[cvar_key]
                    cmd_recorder.record(f"{cmd_prefix} {int(engine_cvars[cvar_key])}")

        # -----------------------------------------------------------------
        # КНОПКА ЗАПУСКА
        # -----------------------------------------------------------------
        if menu_tab in ("HOME", "PLAY", "MANAGER"):
            btn_go = pygame.Rect(SCR_W - 246, SCR_H - 82, 224, 64)
            hov_go = btn_go.collidepoint(mouse_pos)
            pygame.draw.rect(screen, UI_ACCENT_GOLD if hov_go else UI_ACCENT_ORANGE, btn_go, border_radius=8)
            pygame.draw.rect(screen, (255, 215, 110) if hov_go else (255, 150, 50), btn_go, 2, border_radius=8)
            g_t = font_btn.render(tr("btn_launch"), True, (255, 255, 255))
            screen.blit(g_t, g_t.get_rect(center=btn_go.center))

            if hov_go and mouse_clicked and can_interact:
                cmd_recorder.record("launch_match")
                game_state = "LOADING"
                load_start_ticks = now_ms

        if toast_text and now_ms - toast_timer < 2200:
            t_surf = font_card.render(toast_text, True, (255, 255, 255))
            t_bg = pygame.Rect(SCR_W // 2 - 190, SCR_H - 44, 380, 32)
            pygame.draw.rect(screen, UI_ACCENT_ORANGE, t_bg, border_radius=6)
            screen.blit(t_surf, t_surf.get_rect(center=t_bg.center))

    # =====================================================================
    # ЭКРАН ЗАГРУЗКИ
    # =====================================================================
    elif game_state == "LOADING":
        screen.blit(carbon_bg, (0, 0))
        elapsed = now_ms - load_start_ticks
        progress = min(1.0, elapsed / LOADING_DURATION_MS)
        r_cfg = saved_robots[active_robot_idx]
        big_r = render_robot_config_surface(r_cfg, 1.8)
        screen.blit(big_r, big_r.get_rect(center=(SCR_W // 2, SCR_H // 2 - 60)))
        load_txt = font_title.render(tr("loading_txt"), True, UI_TEXT_MAIN)
        screen.blit(load_txt, load_txt.get_rect(center=(SCR_W // 2, SCR_H // 2 + 80)))
        bar_w, bar_h = 460, 22
        bar_x, bar_y = (SCR_W - bar_w) // 2, SCR_H // 2 + 120
        pygame.draw.rect(screen, UI_PANEL_BG, (bar_x, bar_y, bar_w, bar_h), border_radius=4)
        fill_w = int((bar_w - 6) * progress)
        if fill_w > 0:
            pygame.draw.rect(screen, UI_ACCENT_ORANGE, (bar_x + 3, bar_y + 3, fill_w, bar_h - 6), border_radius=3)
        if elapsed >= LOADING_DURATION_MS:
            cur_fld = saved_fields[active_field_idx]
            live_field_objects = [
                {"rect": pygame.Rect(o["x"], o["y"], o["w"], o["h"]),
                 "type": o["type"],
                 "mat": o.get("mat", "stone_box"),
                 "aruco_id": o.get("aruco_id", 13)}
                for o in cur_fld.get("objects", [])
            ]
            respawn_robot_safely()
            game_state = "GAME"

    # =====================================================================
    # ПОЛИГОН (С ТАЙМЕРОМ, СИСТЕМОЙ БАЛЛОВ И КРАБОВЫМ ХОДОМ)
    # =====================================================================
    elif game_state == "GAME":
        match_tracker.update(dt_clamped)
        cur_robot_cfg = saved_robots[active_robot_idx]
        cur_field_cfg = saved_fields[active_field_idx]
        floor_mat_key = cur_field_cfg.get("floor_mat", "eurobot2027")

        screen.blit(get_floor_surface(floor_mat_key), (0, TOPBAR_H))
        for obj in live_field_objects:
            m_col = MATERIALS.get(obj.get("mat", "stone_box"), MATERIALS["stone_box"])["color"]
            draw_o = obj["rect"].move(0, TOPBAR_H)
            if engine_cvars["r_shadows"]:
                pygame.draw.rect(screen, (15, 18, 24), draw_o.move(3, 3), border_radius=3)
            pygame.draw.rect(screen, m_col, draw_o, border_radius=3)
            pygame.draw.rect(screen, (40, 32, 22), draw_o, 1, border_radius=3)
            if obj.get("mat") == "stone_box":
                ar_mini = pygame.Rect(0, 0, 12, 12)
                ar_mini.center = draw_o.center
                draw_aruco_marker(screen, ar_mini, obj.get("aruco_id", 13))

        num_m = max(2, min(5, len(cur_robot_cfg["motors"])))
        pad_w = 270 + max(0, num_m - 3) * 30
        hud_pad = pygame.Rect(SCR_W - pad_w - 12, SCR_H - 198, pad_w, 186)
        remote_buttons = build_fixed_remote_buttons(cur_robot_cfg)
        active_buttons_now = []

        if window_active and not dev_console.is_open:
            if keys_pressed[pygame.K_m]:
                cmd_recorder.track_drive_state(None, now_ms)
                cmd_recorder.record("exit_match")
                game_state = "MENU"
                is_recording_demo = False
                is_playing_demo = False
            if keys_pressed[pygame.K_z]:
                cmd_recorder.record("respawn")
                respawn_robot_safely()

        for btn in remote_buttons:
            bx = hud_pad.x + btn["x"]
            by = hud_pad.y + btn["y"]
            b_r = pygame.Rect(bx - 15, by - 15, 30, 30)
            key_down = False
            if window_active and not dev_console.is_open:
                try:
                    k_code = pygame.key.key_code(btn["key"])
                    key_down = bool(keys_pressed[k_code])
                except Exception:
                    key_down = False
            mouse_down_btn = mouse_left and b_r.collidepoint(mouse_pos)
            forced_cc = (cc_forced_drive is not None and btn.get("action") == cc_forced_drive)
            if key_down or mouse_down_btn or forced_cc:
                active_buttons_now.append(btn)

        max_omega_mot = 13.5 * engine_cvars["sv_maxspeed"]
        motors_list = cur_robot_cfg["motors"]
        motor_target_omega = {m["id"]: 0.0 for m in motors_list}
        actuator_state = {1: 0, 2: 0, 3: 0}

        drive_label_for_log = None
        crab_override_dir = 0.0

        if is_playing_demo and recorded_demo_events:
            el_play = now_ms - demo_play_start_ms
            while demo_play_cursor + 1 < len(recorded_demo_events) and recorded_demo_events[demo_play_cursor + 1]["t_ms"] <= el_play:
                demo_play_cursor += 1
            step_data = recorded_demo_events[demo_play_cursor]
            for m_id_str, p_val in step_data["motors"].items():
                m_id_int = int(m_id_str)
                if m_id_int in motor_target_omega:
                    motor_target_omega[m_id_int] = (p_val / 255.0) * max_omega_mot
            for a_id_str, a_dir in step_data["acts"].items():
                actuator_state[int(a_id_str)] = a_dir
            if el_play > recorded_demo_events[-1]["t_ms"] + 200:
                is_playing_demo = False
        else:
            for btn in active_buttons_now:
                kind = btn["kind"]
                if kind == "drive":
                    act = btn["action"]
                    drive_label_for_log = act
                    if act == "fwd":
                        for m in motors_list:
                            motor_target_omega[m["id"]] += max_omega_mot
                    elif act == "rev":
                        for m in motors_list:
                            motor_target_omega[m["id"]] -= max_omega_mot
                    elif act == "tank_left":
                        for m in motors_list:
                            motor_target_omega[m["id"]] += (-max_omega_mot if m["y"] < 0 else max_omega_mot)
                    elif act == "tank_right":
                        for m in motors_list:
                            motor_target_omega[m["id"]] += (max_omega_mot if m["y"] < 0 else -max_omega_mot)
                    elif act == "crab_left":
                        crab_override_dir = 1.0
                        for m in motors_list:
                            diag = -1.0 if (m["x"] * m["y"]) >= 0 else 1.0
                            motor_target_omega[m["id"]] += max_omega_mot * diag
                    elif act == "crab_right":
                        crab_override_dir = -1.0
                        for m in motors_list:
                            diag = 1.0 if (m["x"] * m["y"]) >= 0 else -1.0
                            motor_target_omega[m["id"]] += max_omega_mot * diag
                elif kind == "motor":
                    m_idx = btn["motor_idx"]
                    if 0 <= m_idx < len(motors_list):
                        m_id = motors_list[m_idx]["id"]
                        motor_target_omega[m_id] += max_omega_mot * btn["dir"]
                        drive_label_for_log = f"m{m_id}_{'fwd' if btn['dir'] > 0 else 'rev'}"
                elif kind == "actuator":
                    actuator_state[btn["act_idx"]] = btn["dir"]
                    drive_label_for_log = f"act{btn['act_idx']}_{'fwd' if btn['dir'] > 0 else 'rev'}"

        if cc_forced_drive is None:
            cmd_recorder.track_drive_state(drive_label_for_log, now_ms)

        robot_pos, robot_theta = robot_physics.step(
            robot_pos, robot_theta, motors_list, motor_target_omega, dt_clamped, live_field_objects,
            crab_override_dir=crab_override_dir
        )
        robot_angle_deg = math.degrees(robot_theta)

        slave_addr = int(get_param_val("modbus_addr", 1))
        base_pwm = int(get_param_val("base_speed_pwm", 210))
        le = "\r\n" if get_param_val("line_ending", "CRLF") == "CRLF" else "\n"

        modbus_frames_now = []
        motors_pwm_snapshot = {}
        for idx_m, m in enumerate(motors_list):
            norm_p = max(-1.0, min(1.0, motor_target_omega[m["id"]] / max(0.1, max_omega_mot)))
            pwm_signed = int(round(norm_p * base_pwm))
            if get_param_val(f"inv_m{idx_m+1}", 0) == 1:
                pwm_signed = -pwm_signed
            motors_pwm_snapshot[str(m["id"])] = pwm_signed
            modbus_frames_now.append(ModbusAsciiProtocol.build_motor_frame(slave_addr, idx_m + 1, pwm_signed, le))

        for a_id, a_dir in actuator_state.items():
            modbus_frames_now.append(ModbusAsciiProtocol.build_actuator_frame(slave_addr, a_id, a_dir, base_pwm, le))

        if is_recording_demo:
            t_rel = now_ms - demo_record_start_ms
            if not recorded_demo_events or (t_rel - recorded_demo_events[-1]["t_ms"] >= int(get_param_val("packet_delay_ms", 40))):
                recorded_demo_events.append({
                    "t_ms": t_rel,
                    "motors": motors_pwm_snapshot,
                    "acts": {str(k): v for k, v in actuator_state.items()},
                    "frames": modbus_frames_now,
                })

        if SerialObj is not None and SerialObj.is_open:
            send_frames_to_serial(modbus_frames_now)

        r_base_surf = render_robot_config_surface(
            cur_robot_cfg, 0.85,
            spin_phases=robot_physics.wheel_spin_phases,
            motor_loads=robot_physics.wheel_loads
        )
        if engine_cvars["r_antialiasing"]:
            r_rot_surf = pygame.transform.rotozoom(r_base_surf, robot_angle_deg, 1.0)
        else:
            r_rot_surf = pygame.transform.rotate(r_base_surf, robot_angle_deg)
        draw_rx, draw_ry = round(robot_pos.x), round(robot_pos.y) + TOPBAR_H
        if engine_cvars["r_shadows"]:
            sh_surf = pygame.Surface((82, 82), pygame.SRCALPHA)
            pygame.draw.circle(sh_surf, (10, 12, 16, 110), (41, 41), 36)
            screen.blit(sh_surf, sh_surf.get_rect(center=(draw_rx + 4, draw_ry + 5)))
        screen.blit(r_rot_surf, r_rot_surf.get_rect(center=(draw_rx, draw_ry)))

        # --- ПАНЕЛЬ ТАЙМЕРА И СЧЁТА БАЛЛОВ В ВЕРХНЕМ ПРАВОМ УГЛУ ---
        timer_box = pygame.Rect(SCR_W - 240, TOPBAR_H + 8, 228, 38)
        draw_esports_card(screen, timer_box, active=match_tracker.running, accent=UI_ACCENT_ORANGE)
        t_col = UI_ACCENT_LIME if match_tracker.running else (UI_ACCENT_ORANGE if match_tracker.remaining_sec <= 15 else UI_TEXT_MAIN)
        screen.blit(font_mono.render(f"{tr('hud_timer')}: {match_tracker.remaining_sec:05.1f}s", True, t_col), (timer_box.x + 10, timer_box.y + 11))

        b_t_play = pygame.Rect(timer_box.right - 74, timer_box.y + 6, 32, 26)
        b_t_rst = pygame.Rect(timer_box.right - 38, timer_box.y + 6, 30, 26)
        pygame.draw.rect(screen, (32, 130, 85) if not match_tracker.running else (180, 110, 30), b_t_play, border_radius=4)
        pygame.draw.rect(screen, (45, 52, 68), b_t_rst, border_radius=4)
        screen.blit(font_hud.render("||" if match_tracker.running else "▶", True, (255, 255, 255)), (b_t_play.x + 11, b_t_play.y + 5))
        screen.blit(font_hud.render("↺", True, (255, 255, 255)), (b_t_rst.x + 9, b_t_rst.y + 5))

        if b_t_play.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            match_tracker.toggle(log_cmd=True)
        if b_t_rst.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            match_tracker.reset(log_cmd=True)

        # Модуль подсчёта баллов (отображается когда включен отдельной командой score_panel 1 или [B])
        if engine_cvars["score_panel"]:
            sc_box = pygame.Rect(SCR_W - 240, TOPBAR_H + 52, 228, 42)
            draw_esports_card(screen, sc_box, active=True, accent=UI_ACCENT_CYAN)
            screen.blit(font_card.render(f"{tr('hud_score')}: {match_tracker.score}", True, UI_ACCENT_CYAN), (sc_box.x + 10, sc_box.y + 11))

            b_m5 = pygame.Rect(sc_box.right - 108, sc_box.y + 7, 32, 28)
            b_p5 = pygame.Rect(sc_box.right - 72, sc_box.y + 7, 32, 28)
            b_p10 = pygame.Rect(sc_box.right - 36, sc_box.y + 7, 30, 28)
            for br_s, lbl_s, col_s, d_val in [
                (b_m5, "-5", (165, 45, 45), -5),
                (b_p5, "+5", (34, 120, 75), 5),
                (b_p10, "+10", UI_ACCENT_ORANGE, 10),
            ]:
                pygame.draw.rect(screen, col_s, br_s, border_radius=4)
                ts = font_hud.render(lbl_s, True, (255, 255, 255))
                screen.blit(ts, ts.get_rect(center=br_s.center))
                if br_s.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
                    match_tracker.add_score(d_val, log_cmd=True)

        # --- ПУЛЬТ ---
        draw_esports_card(screen, hud_pad, hovered=hud_pad.collidepoint(mouse_pos))
        screen.blit(font_hud.render(tr("hud_move"), True, UI_TEXT_MUTED), (hud_pad.x + 24, hud_pad.y + 8))
        screen.blit(font_hud.render(tr("hud_crab"), True, UI_ACCENT_CYAN), (hud_pad.x + 24, hud_pad.y + 130))
        screen.blit(font_hud.render(tr("hud_motors"), True, UI_ACCENT_ORANGE), (hud_pad.x + 132, hud_pad.y + 8))
        screen.blit(font_hud.render(tr("hud_acts"), True, UI_ACCENT_CYAN), (hud_pad.x + 132, hud_pad.y + 100))

        for btn in remote_buttons:
            bx = hud_pad.x + btn["x"]
            by = hud_pad.y + btn["y"]
            b_r = pygame.Rect(bx - 14, by - 14, 28, 28)
            is_act_b = btn in active_buttons_now
            draw_r = b_r.move(0, 2) if is_act_b else b_r
            is_crab = btn.get("action", "").startswith("crab")
            base_c = (28, 56, 74) if (btn["kind"] == "actuator" or is_crab) else (34, 40, 52)
            pygame.draw.rect(screen, UI_ACCENT_ORANGE if is_act_b else base_c, draw_r, border_radius=6)
            pygame.draw.rect(screen, UI_ACCENT_CYAN if is_act_b else UI_BORDER_DIM, draw_r, 1, border_radius=6)
            t_b = font_hud.render(btn["label"], True, (255, 255, 255))
            screen.blit(t_b, t_b.get_rect(center=draw_r.center))

        rec_panel = pygame.Rect(12, SCR_H - 52, 540, 40)
        draw_esports_card(screen, rec_panel)

        b_rec = pygame.Rect(rec_panel.x + 8, rec_panel.y + 5, 150, 30)
        b_play = pygame.Rect(rec_panel.x + 166, rec_panel.y + 5, 150, 30)
        b_up = pygame.Rect(rec_panel.x + 324, rec_panel.y + 5, 206, 30)

        pygame.draw.rect(screen, (210, 45, 45) if is_recording_demo else (38, 46, 62), b_rec, border_radius=5)
        pygame.draw.rect(screen, (32, 145, 95) if is_playing_demo else (38, 46, 62), b_play, border_radius=5)
        pygame.draw.rect(screen, UI_ACCENT_ORANGE, b_up, border_radius=5)

        rec_lbl = f"● REC ({len(recorded_demo_events)}) [R]" if is_recording_demo else f"{tr('hud_rec')} ({len(recorded_demo_events)}) [R]"
        screen.blit(font_hud.render(rec_lbl, True, (255, 255, 255)), (b_rec.x + 12, b_rec.y + 7))
        screen.blit(font_hud.render(tr("hud_play"), True, (255, 255, 255)), (b_play.x + 36, b_play.y + 7))
        screen.blit(font_hud.render(tr("hud_upload"), True, (255, 255, 255)), (b_up.x + 36, b_up.y + 7))

        if b_rec.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            is_recording_demo = not is_recording_demo
            is_playing_demo = False
            cmd_recorder.record("demo_rec_start" if is_recording_demo else "demo_rec_stop")
            if is_recording_demo:
                recorded_demo_events.clear()
                demo_record_start_ms = now_ms
        if b_play.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open and recorded_demo_events:
            is_recording_demo = False
            is_playing_demo = not is_playing_demo
            demo_play_start_ms = now_ms
            demo_play_cursor = 0
            cmd_recorder.record("demo_play_toggle")
        if b_up.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            cmd_recorder.record("upload_arduino")
            upload_demo_to_real_robot()

        top_hud = font_hud.render(
            f"{cur_robot_cfg['name']} | Spd:{engine_cvars['speed_mode']} [F1-3] | [Z] {tr('hud_throne')} | [B] {tr('hud_score')} | [M] {tr('hud_menu')} | [=] {tr('hud_console')}",
            True, UI_TEXT_MAIN)
        pygame.draw.rect(screen, (14, 17, 24), (10, TOPBAR_H + 8, top_hud.get_width() + 16, 24), border_radius=5)
        screen.blit(top_hud, (18, TOPBAR_H + 12))

        if toast_text and now_ms - toast_timer < 2200:
            t_surf = font_card.render(toast_text, True, (255, 255, 255))
            t_bg = pygame.Rect(SCR_W // 2 - 190, TOPBAR_H + 40, 380, 30)
            pygame.draw.rect(screen, UI_ACCENT_ORANGE, t_bg, border_radius=6)
            screen.blit(t_surf, t_surf.get_rect(center=t_bg.center))

    telemetry = f"X:{int(robot_pos.x*3)}mm Y:{int(robot_pos.y*3.33)}mm | θ:{int(math.degrees(robot_theta))%360}°"
    dev_console.draw(screen, clock.get_fps(), telemetry)
    draw_custom_window_topbar(screen, clock.get_fps(), telemetry, mouse_pos, mouse_left)
    pygame.display.flip()

cmd_recorder.track_drive_state(None, pygame.time.get_ticks())
save_all_configs()
pygame.quit()
if SerialObj is not None and SerialObj.is_open:
    SerialObj.close()