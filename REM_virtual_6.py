import copy
import datetime
import json
import math
import os
import queue
import random
import sys
import threading
import time
import pygame

try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except Exception:
    HAS_SERIAL = False

try:
    import tkinter as tk
    from tkinter import scrolledtext
    HAS_TK = True
except Exception:
    HAS_TK = False


# =========================================================================
# 1. ГЛОБАЛЬНЫЕ КОНСТАНТЫ, ПАЛИТРА CS2/FACEIT И CVARS ДВИЖКА
# =========================================================================
CANVAS_W, CANVAS_H = 1280, 720

C_BG_DARK     = (10, 13, 19)
C_SIDEBAR     = (8, 11, 16)
C_PANEL       = (19, 24, 34)
C_PANEL_LIGHT = (28, 36, 49)
C_BORDER      = (45, 58, 78)

C_GREEN       = (46, 204, 113)
C_GREEN_DARK  = (20, 102, 54)
C_GREEN_GLOW  = (118, 252, 174)
C_BLUE        = (52, 152, 219)
C_BLUE_DARK   = (22, 74, 114)
C_CYAN        = (0, 218, 255)
C_GOLD        = (241, 196, 15)
C_ORANGE      = (230, 126, 34)
C_RED         = (231, 76, 60)
C_RED_DARK    = (118, 26, 32)
C_TEXT        = (240, 245, 252)
C_TEXT_DIM    = (145, 160, 182)

engine_cvars = {
    # Графика и рендер (r_*)
    "r_mode_3d": False,
    "r_third_person": False,
    "r_antialiasing": True,
    "r_hd_supersample": True,
    "r_pbr_lighting": True,
    "r_draw_shadows": True,
    "r_shadows": True,
    "r_fog": True,
    "r_fog_density": 0.0012,
    "r_fov": 540.0,
    "r_fullbright": False,
    "r_showfps": True,
    "cl_showfps": True,
    "r_particle_density": 1.0,
    "r_wireframe": False,
    "r_draw_vectors": False,
    "r_draw_hitboxes": False,
    "r_bloom": True,
    "r_vsync": False,
    "r_gamma": 1.0,
    "r_aspect_ratio": 1.77,
    "r_lod_bias": 0.0,
    "r_anisotropy": 8,
    "r_skybox_brightness": 1.0,
    "r_spark_intensity": 1.2,
    "r_ui_scale": 1.0,
    "r_hud_alpha": 225,
    "r_minimap": False,
    "r_trail_length": 0,
    "r_camera_shake": 0.0,
    "r_ambient_occlusion": True,
    "r_specular_power": 1.0,
    "r_wheel_rollers": True,
    "r_grid_snap_draw": True,
    "r_neon_glow": True,
    "r_shimmer_speed": 0.42,
    "r_shimmer_alpha": 26,
    "r_debug_overlay": False,
    "r_vsync_mode": 0,

    # Физика (phys_*, sv_*)
    "phys_friction": 0.86,
    "phys_inertia": 0.24,
    "sv_gravity": 9.81,
    "sv_accelerate": 12.0,
    "sv_maxspeed": 1.0,
    "phys_base_speed": 185.0,
    "phys_gear1_ratio": 0.48,
    "phys_gear2_ratio": 0.78,
    "phys_gear3_ratio": 1.12,
    "phys_wheel_grip": 0.92,
    "phys_angular_damping": 0.84,
    "phys_torque_scale": 1.0,
    "phys_wall_slide": True,
    "phys_wall_bounce": 0.05,
    "phys_box_mass": 1.2,
    "phys_box_friction": 0.80,
    "phys_motor_response": 0.14,
    "phys_slip_threshold": 0.20,
    "phys_substeps": 2,
    "phys_noclip": False,
    "phys_air_resistance": 0.02,
    "phys_chassis_mass": 2.4,
    "phys_chassis_density": 1.0,
    "phys_motor_mass": 0.55,
    "phys_actuator_mass": 0.70,
    "phys_min_velocity": 0.5,
    "phys_max_angular": 240.0,
    "phys_claw_range": 62.0,
    "phys_claw_strength": 1.0,
    "sv_airaccelerate": 4.0,
    "sv_stopspeed": 80.0,
    "sv_cheats": True,
    "sv_timescale": 1.0,
    "sv_pause": False,
    "sv_autobunnyhop": False,
    "sv_infinite_power": True,
    "sv_tickrate": 64,

    # Клиент и система (cl_*, ui_*, snd_*, net_*)
    "fps_max": 0,
    "snap_slots": True,
    "cl_interp": 0.015,
    "cl_cmdrate": 64,
    "cl_updaterate": 64,
    "cl_mouse_sens": 1.0,
    "cl_auto_respawn": False,
    "cl_console_alpha": 238,
    "cl_console_lines": 15,
    "cl_hud_telemetry": True,
    "cl_showpos": True,
    "cl_demo_auto_save": True,
    "cl_serial_baud": 9600,
    "cl_serial_enabled": True,
    "ui_shimmer_enabled": True,
    "ui_sparks_count": 320,
    "ui_toast_duration": 2400,
    "snd_volume": 0.8,
    "snd_motor_pitch": 1.0,
    "net_graph": False,
    "host_framerate": 0,
}

CONFIG_FILE = "rem_emulator_configs.json"
DEMOS_DIR = "demos"
CONSOLE_HISTORY_FILE = "console_history.txt"
CONSOLE_LOG_EXPORT = "console_log.txt"
CONSOLE_MACRO_EXPORT = "console_macro.txt"
os.makedirs(DEMOS_DIR, exist_ok=True)


# =========================================================================
# 2. БЕЗОПАСНАЯ СИСТЕМА ЧАСТИЦ (БОЛЬШЕ ИСКР СНИЗУ + ИСКРЫ/ДЫМ/СЛЕДЫ КОЛЁС)
# =========================================================================
class SafeParticleSystem:
    """Система частиц: фон с кучей искр снизу + искры/дым от буксующих колёс + следы на 2 сек."""

    def __init__(self, count=320):
        self.bg_sparks = []
        self.impact_sparks = []
        self.smoke_puffs = []
        self.skid_marks = []  # [x, y, ang_deg, born_time_sec, is_rubber]
        for _ in range(max(0, count)):
            self.bg_sparks.append(self._make_bg_spark(0, CANVAS_W, 0, CANVAS_H, initial=True))

    @staticmethod
    def _safe_uniform(a, b):
        if a == b:
            return float(a)
        lo, hi = (a, b) if a < b else (b, a)
        return random.uniform(lo, hi)

    def _make_bg_spark(self, x0, x1, y0, y1, initial=False):
        spawn_top = max(y0, y1 - 110)
        y_pos = self._safe_uniform(y0, y1) if initial else self._safe_uniform(spawn_top, y1)
        return [
            self._safe_uniform(x0, x1),
            y_pos,
            random.uniform(-24.0, 24.0),
            random.uniform(-95.0, -25.0),
            random.uniform(1.4, 3.2),
            random.uniform(0.45, 1.0),
            random.choice([C_GREEN, C_GREEN_GLOW, C_CYAN, C_BLUE, C_GOLD]),
        ]

    def update_and_draw_bg(self, surface, rect, dt):
        if rect is None or rect.width <= 2 or rect.height <= 2:
            return
        x_min, x_max = rect.left, rect.right
        y_min, y_max = rect.top, rect.bottom

        target_cnt = int(engine_cvars.get("ui_sparks_count", 320) * engine_cvars.get("r_particle_density", 1.0))
        while len(self.bg_sparks) < target_cnt:
            self.bg_sparks.append(self._make_bg_spark(x_min, x_max, y_min, y_max, initial=False))
        if len(self.bg_sparks) > target_cnt:
            del self.bg_sparks[target_cnt:]

        for sp in self.bg_sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[5] -= dt * 0.42
            if sp[1] < y_min or sp[0] < x_min or sp[0] > x_max or sp[5] <= 0.05:
                spawn_top = max(y_min, y_max - 85)
                sp[0] = self._safe_uniform(x_min, x_max)
                sp[1] = self._safe_uniform(spawn_top, y_max)
                sp[2] = random.uniform(-26.0, 26.0)
                sp[3] = random.uniform(-110.0, -30.0)
                sp[5] = random.uniform(0.65, 1.0)

            alpha = int(235 * max(0.0, min(1.0, sp[5])))
            rad = max(1, int(sp[4]))
            dot = pygame.Surface((rad * 2 + 2, rad * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(dot, (*sp[6], alpha), (rad + 1, rad + 1), rad)
            surface.blit(dot, (int(sp[0]) - rad, int(sp[1]) - rad))

    def emit_impact(self, x, y, count=10, color=C_GOLD):
        """Мелкие яркие искры при трении о стену или пробуксовке."""
        scaled_cnt = max(1, int(count * engine_cvars.get("r_spark_intensity", 1.2)))
        for _ in range(scaled_cnt):
            ang = random.uniform(0.0, math.pi * 2.0)
            spd = random.uniform(45.0, 175.0)
            rad = random.choice([1, 2, 2])
            self.impact_sparks.append([
                float(x) + random.uniform(-4.0, 4.0),
                float(y) + random.uniform(-4.0, 4.0),
                math.cos(ang) * spd,
                math.sin(ang) * spd,
                random.uniform(0.18, 0.45),
                random.choice([color, C_ORANGE, (255, 240, 175)]),
                rad,
            ])

    def emit_wheel_burnout(self, x, y, angle_deg, is_rubber=True):
        """Дым из-под колёс, искры и след на полу на 2 секунды при упоре в стену и газе."""
        now_s = time.time()
        # Добавляем след от колеса (живёт ровно 2.0 секунды)
        if not self.skid_marks or math.hypot(self.skid_marks[-1][0] - x, self.skid_marks[-1][1] - y) > 4.5 or (now_s - self.skid_marks[-1][3]) > 0.08:
            self.skid_marks.append([float(x), float(y), float(angle_deg), now_s, bool(is_rubber)])
            if len(self.skid_marks) > 260:
                self.skid_marks.pop(0)

        # Дым из-под колёс
        for _ in range(2):
            ang = random.uniform(0.0, math.pi * 2.0)
            spd = random.uniform(12.0, 48.0)
            self.smoke_puffs.append([
                float(x) + random.uniform(-5.0, 5.0),
                float(y) + random.uniform(-5.0, 5.0),
                math.cos(ang) * spd,
                math.sin(ang) * spd,
                random.uniform(5.0, 9.0),
                random.uniform(0.45, 0.85),
            ])

        # Искры из-под колёс
        self.emit_impact(x, y, count=3, color=C_GOLD if is_rubber else C_CYAN)

    def draw_skid_marks_2d(self, surface):
        """Отрисовка следов от пробуксовки на 2D-поле (исчезают через 2.0 секунды)."""
        now_s = time.time()
        alive = []
        for sm in self.skid_marks:
            age = now_s - sm[3]
            if age < 2.0:
                alive.append(sm)
                alpha = int(165 * (1.0 - age / 2.0))
                col = (18, 20, 24, alpha) if sm[4] else (90, 105, 120, alpha)
                mark_s = pygame.Surface((18, 8), pygame.SRCALPHA)
                pygame.draw.rect(mark_s, col, (0, 0, 18, 8), border_radius=2)
                rot_m = pygame.transform.rotate(mark_s, sm[2])
                surface.blit(rot_m, rot_m.get_rect(center=(int(sm[0]), int(sm[1]))))
        self.skid_marks = alive

    def update_and_draw_impacts(self, surface, dt):
        # Дым
        alive_smoke = []
        for sm in self.smoke_puffs:
            sm[0] += sm[2] * dt
            sm[1] += sm[3] * dt
            sm[4] += 18.0 * dt
            sm[5] -= dt
            if sm[5] > 0.0:
                alive_smoke.append(sm)
                alpha = int(125 * min(1.0, sm[5] / 0.5))
                rad = max(2, int(sm[4]))
                s = pygame.Surface((rad * 2 + 2, rad * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (185, 192, 204, alpha), (rad + 1, rad + 1), rad)
                surface.blit(s, (int(sm[0]) - rad, int(sm[1]) - rad))
        self.smoke_puffs = alive_smoke

        # Искры
        alive = []
        for sp in self.impact_sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[2] *= 0.88
            sp[3] *= 0.88
            sp[4] -= dt
            if sp[4] > 0.0:
                alive.append(sp)
                alpha = int(245 * min(1.0, sp[4] / 0.28))
                rad = sp[6]
                sz = rad * 2 + 2
                s = pygame.Surface((sz, sz), pygame.SRCALPHA)
                pygame.draw.circle(s, (*sp[5], alpha), (rad + 1, rad + 1), rad)
                surface.blit(s, (int(sp[0]) - rad - 1, int(sp[1]) - rad - 1))
        self.impact_sparks = alive


# =========================================================================
# 3. МАТЕРИАЛЫ И ГРАФИКА КАРТ УРОВНЯ CS2 + EUROBOT 2025 / 2026 / 2027
# =========================================================================
class PBRMaterial:
    def __init__(self, name, albedo, metallic=0.0, roughness=0.5, specular_power=32.0):
        self.name = name
        self.albedo = albedo
        self.metallic = metallic
        self.roughness = roughness
        self.specular_power = specular_power


MATERIALS = {
    "sand":      PBRMaterial("Песок",       (212, 184, 128), 0.0,  0.92, 8.0),
    "brick":     PBRMaterial("Кирпич",      (168, 66, 54),   0.0,  0.78, 16.0),
    "metal":     PBRMaterial("Металл",      (118, 130, 145), 0.82, 0.35, 48.0),
    "steel":     PBRMaterial("Сталь",       (184, 196, 212), 0.95, 0.18, 96.0),
    "rubber":    PBRMaterial("Резина",      (36, 40, 48),    0.0,  0.88, 12.0),
    "brass":     PBRMaterial("Латунь",      (240, 195, 20),  0.90, 0.25, 64.0),
    "chassis":   PBRMaterial("Алюминий",    (185, 208, 232), 0.75, 0.30, 54.0),
    "beacon":    PBRMaterial("Индикатор",   (46, 204, 113),  0.20, 0.20, 72.0),
    "roller":    PBRMaterial("Ролик",       (42, 48, 58),    0.45, 0.55, 24.0),
    "zone":      PBRMaterial("Зона REM",    (46, 204, 113),  0.10, 0.40, 32.0),
    "zone_blue": PBRMaterial("Синяя зона",  (41, 128, 185),  0.10, 0.40, 32.0),
    "zone_gold": PBRMaterial("Жёлтая зона", (241, 196, 15),  0.10, 0.40, 32.0),
    "mars":      PBRMaterial("Марс грунт",  (206, 94, 72),   0.0,  0.85, 12.0),
    "grass":     PBRMaterial("Трава/Камень",(64, 122, 54),   0.0,  0.85, 10.0),
    "winter":    PBRMaterial("Снег/Грунт",  (154, 114, 78),  0.0,  0.85, 14.0),
    "wood":      PBRMaterial("Дерево/Башня",(168, 142, 96),  0.05, 0.75, 18.0),
    "barrel":    PBRMaterial("Бочонок",     (102, 116, 134), 0.75, 0.35, 44.0),
}


class LevelRendererCS2:
    """Процедурные текстуры пола, стен, кубиков и круглых бочонков с кэшированием."""

    def __init__(self):
        self.floor_cache = {}
        self.wall_cache = {}

    def get_floor(self, mat_key):
        if mat_key not in self.floor_cache:
            self.floor_cache[mat_key] = self._generate_floor(mat_key, CANVAS_W, CANVAS_H)
        return self.floor_cache[mat_key]

    def get_wall_texture(self, mat_key, w, h, shape="rect"):
        key = (mat_key, int(w), int(h), shape)
        if key not in self.wall_cache:
            self.wall_cache[key] = self._generate_wall_block(mat_key, max(4, int(w)), max(4, int(h)), shape)
        return self.wall_cache[key]

    @staticmethod
    def _generate_floor(mat_key, w, h):
        surf = pygame.Surface((w, h))
        mat = MATERIALS.get(mat_key, MATERIALS["metal"])
        base = mat.albedo
        surf.fill(base)
        rng = random.Random(101)

        if mat_key == "winter":
            # Поле Eurobot 2026 (Winter): снежные края, коричневый центр и линии навигации
            pygame.draw.rect(surf, (226, 232, 240), (0, 0, w, h))
            pygame.draw.rect(surf, (154, 104, 66), (160, 120, w - 320, h - 220), border_radius=45)
            pygame.draw.rect(surf, (28, 32, 38), (110, 80, w - 220, h - 160), 4, border_radius=24)
            pygame.draw.line(surf, (28, 32, 38), (110, h // 2), (w - 110, h // 2), 4)
        elif mat_key == "mars":
            # Поле Eurobot 2025 (Mars): терракотовый пол, центральный круг и белые/чёрные трассы
            surf.fill((206, 94, 72))
            pygame.draw.circle(surf, (84, 76, 118), (w // 2, h // 2), 110)
            pygame.draw.circle(surf, (185, 195, 210), (w // 2, h // 2), 110, 6)
            pygame.draw.lines(surf, (240, 244, 248), False, [(160, 140), (420, 140), (470, 580)], 6)
            pygame.draw.lines(surf, (240, 244, 248), False, [(w - 160, 140), (w - 420, 140), (w - 470, 580)], 6)
            pygame.draw.lines(surf, (24, 28, 34), False, [(160, 140), (420, 140), (470, 580)], 2)
            pygame.draw.lines(surf, (24, 28, 34), False, [(w - 160, 140), (w - 420, 140), (w - 470, 580)], 2)
        elif mat_key == "grass":
            # Поле Eurobot 2027 (Camelot): зелёная трава, две изогнутые реки и центральный мост
            surf.fill((68, 126, 56))
            pygame.draw.arc(surf, (32, 108, 188), (160, -140, 380, h + 280), -math.pi * 0.45, math.pi * 0.45, 58)
            pygame.draw.arc(surf, (32, 108, 188), (w - 540, -140, 380, h + 280), math.pi * 0.55, math.pi * 1.45, 58)
            # Деревянные мосты
            pygame.draw.rect(surf, (142, 92, 48), (440, h // 2 - 48, 120, 96), border_radius=6)
            pygame.draw.rect(surf, (142, 92, 48), (w - 560, h // 2 - 48, 120, 96), border_radius=6)
            pygame.draw.line(surf, (240, 244, 248), (110, 145), (w - 110, 145), 5)
            pygame.draw.line(surf, (240, 244, 248), (110, h - 145), (w - 110, h - 145), 5)
        elif mat_key == "sand":
            for _ in range(5500):
                px, py = rng.randint(0, w - 1), rng.randint(0, h - 1)
                d = rng.randint(-18, 18)
                surf.set_at((px, py), tuple(max(0, min(255, c + d)) for c in base))
        elif mat_key == "brick":
            bw, bh = 52, 26
            for row, y in enumerate(range(0, h, bh)):
                off = (bw // 2) if row % 2 else 0
                pygame.draw.line(surf, (105, 98, 92), (0, y), (w, y), 2)
                for x in range(-bw, w + bw, bw):
                    bx = x + off
                    sh = rng.randint(-16, 16)
                    col = tuple(max(0, min(255, c + sh)) for c in base)
                    pygame.draw.rect(surf, col, (bx + 2, y + 2, bw - 4, bh - 4))
                    pygame.draw.line(surf, (105, 98, 92), (bx, y), (bx, y + bh), 2)
        elif mat_key == "steel":
            for gx in range(0, w, 96):
                pygame.draw.line(surf, (150, 162, 178), (gx, 0), (gx, h), 2)
            for gy in range(0, h, 96):
                pygame.draw.line(surf, (150, 162, 178), (0, gy), (w, gy), 2)
        else:
            surf.fill((26, 32, 42))
            for gx in range(0, w, 96):
                pygame.draw.line(surf, (36, 44, 56), (gx, 0), (gx, h), 1)
            for gy in range(0, h, 96):
                pygame.draw.line(surf, (36, 44, 56), (0, gy), (w, gy), 1)
        return surf

    @staticmethod
    def _generate_wall_block(mat_key, w, h, shape="rect"):
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        mat = MATERIALS.get(mat_key, MATERIALS["brick"])
        base = mat.albedo

        if shape == "circle":
            # Круглый бочонок (вид сверху в 2D)
            rad = min(w, h) // 2
            cx, cy = w // 2, h // 2
            pygame.draw.circle(surf, base, (cx, cy), rad)
            inner_col = tuple(min(255, c + 32) for c in base)
            rim_col = tuple(max(0, c - 45) for c in base)
            pygame.draw.circle(surf, inner_col, (cx, cy), max(2, int(rad * 0.72)))
            pygame.draw.circle(surf, rim_col, (cx, cy), rad, 2)
            return surf

        surf.fill(base)
        hi_col = tuple(min(255, c + 38) for c in base)
        lo_col = tuple(max(0, c - 48) for c in base)
        pygame.draw.line(surf, hi_col, (0, 0), (w - 1, 0), 2)
        pygame.draw.line(surf, hi_col, (0, 0), (0, h - 1), 2)
        pygame.draw.line(surf, lo_col, (0, h - 1), (w - 1, h - 1), 2)
        pygame.draw.line(surf, lo_col, (w - 1, 0), (w - 1, h - 1), 2)
        return surf


level_gfx = LevelRendererCS2()


# =========================================================================
# 4. ФИЗИКА РОБОТА (ОБЫЧНАЯ РЕЗИНА + ОМНИ + МАССА КОМПОНЕНТОВ + ПЕРЕДАЧИ)
# =========================================================================
class RobotPhysicsBody:
    """
    Физика твёрдого тела:
    - Поддерживает 2 типа колёс: 'omni' (ролики 45°, свободный боковой снос) и 'rubber' (обычная резина с высоким боковым сцеплением для обычной тележки).
    - Вес робота складывается из веса корпуса + веса каждого мотора (учитывая тип колеса) + веса каждого актуатора.
    - Скорость зависит от общей массы и выбранной передачи (настраивается в консоли).
    - При упоре в стену и нажатии газа срабатывает пробуксовка: искры, дым и следы на 2 секунды.
    """

    def __init__(self, robot_cfg):
        self.cfg = robot_cfg
        self.pos = pygame.math.Vector2(CANVAS_W // 2, CANVAS_H // 2)
        self.vx = 0.0
        self.vy = 0.0
        self.vel = pygame.math.Vector2(0.0, 0.0)
        self.angle = 0.0
        self.angular_vel = 0.0
        self.wheel_radius = 20.0
        self.wheel_spin_rates = {}
        self.wheel_spin_phases = {}
        self.slippage_ratio = 0.0
        self.last_torque = 0.0
        self.last_thrust = pygame.math.Vector2(0.0, 0.0)
        self.recalculate_mass_properties()

    def recalculate_mass_properties(self):
        motors = self.cfg.get("motors", [])
        acts = self.cfg.get("actuators", [])
        chassis_m = float(self.cfg.get("chassis_mass", engine_cvars.get("phys_chassis_mass", 2.4)))
        m_default = float(engine_cvars.get("phys_motor_mass", 0.55))
        a_default = float(engine_cvars.get("phys_actuator_mass", 0.70))

        motors_mass = 0.0
        for m in motors:
            w_extra = 0.15 if m.get("wheel") == "rubber" else 0.10
            motors_mass += float(m.get("mass", m_default)) + w_extra

        acts_mass = sum(float(a.get("mass", a_default)) for a in acts)
        self.mass = max(1.0, chassis_m + motors_mass + acts_mass)
        r_gyr = 46.0
        self.moment_of_inertia = self.mass * (r_gyr ** 2)

    def reset(self, spawn_pos):
        self.pos = pygame.math.Vector2(spawn_pos)
        self.vx = 0.0
        self.vy = 0.0
        self.vel = pygame.math.Vector2(0.0, 0.0)
        self.angle = 0.0
        self.angular_vel = 0.0
        self.slippage_ratio = 0.0
        self.last_torque = 0.0
        self.last_thrust.update(0.0, 0.0)
        self.wheel_spin_rates.clear()
        self.recalculate_mass_properties()

    def _wheel_thrust_vector(self, m):
        ang_deg = float(m.get("angle", 0.0))
        ang_rad = math.radians(ang_deg)
        if abs(ang_deg) > 1.0:
            perp_ang = ang_rad - math.pi * 0.5
            return math.cos(perp_ang), math.sin(perp_ang)
        return math.cos(ang_rad), math.sin(ang_rad)

    def step(self, dt, motor_commands, field_objects, grabbed_box, particle_sys):
        if dt <= 0.0:
            return
        dt = min(0.05, dt)
        self.recalculate_mass_properties()

        motors = self.cfg.get("motors", [])
        n_motors = len(motors)
        if n_motors == 0:
            self.vx *= 0.8
            self.vy *= 0.8
            self.vel.update(self.vx, self.vy)
            self.angular_vel *= 0.8
            return

        fwd_world = pygame.math.Vector2(1.0, 0.0).rotate(-self.angle)
        right_world = pygame.math.Vector2(0.0, 1.0).rotate(-self.angle)
        v_local_x = self.vx * fwd_world.x + self.vy * fwd_world.y
        v_local_y = self.vx * right_world.x + self.vy * right_world.y

        force_local_x = 0.0
        force_local_y = 0.0
        torque_z = 0.0

        grip = float(engine_cvars.get("phys_wheel_grip", 0.92))
        accel_gain = float(engine_cvars.get("sv_accelerate", 12.0))
        torque_scale = float(engine_cvars.get("phys_torque_scale", 1.0))
        target_wheel_speed_sum = 0.0

        active_motors = [m for m in motors if abs(motor_commands.get(m["id"], 0.0)) > 1e-4]
        active_count = len(active_motors)
        thrust_div = 1.0 if active_count <= 1 else max(1.8, n_motors * 0.52)

        for m in motors:
            mid = m["id"]
            cmd = float(motor_commands.get(mid, 0.0))
            rx, ry = float(m["x"]), float(m["y"])
            is_rubber = (m.get("wheel", "omni") == "rubber")

            cur_omega = cmd / self.wheel_radius
            self.wheel_spin_rates[mid] = cur_omega
            self.wheel_spin_phases[mid] = (self.wheel_spin_phases.get(mid, 0.0) + cur_omega * dt) % (math.pi * 200.0)
            target_wheel_speed_sum += abs(cmd)

            tx, ty = self._wheel_thrust_vector(m)
            lx, ly = -ty, tx

            # У резины выше продольный зацеп и намного выше боковое сопротивление (не скользит боком)
            long_grip = grip * (1.08 if is_rubber else 0.96)
            lat_grip = grip * (0.94 if is_rubber else 0.14)

            if abs(cmd) > 1e-4:
                fx = tx * (cmd / thrust_div) * long_grip
                fy = ty * (cmd / thrust_div) * long_grip
                force_local_x += fx
                force_local_y += fy
                torque_z += (rx * fy - ry * fx) * torque_scale
            else:
                v_wheel_long = v_local_x * tx + v_local_y * ty
                drag_f = -v_wheel_long * (0.58 if is_rubber else 0.36) * long_grip
                dfx = tx * drag_f
                dfy = ty * drag_f
                force_local_x += dfx
                force_local_y += dfy
                torque_z += (rx * dfy - ry * dfx) * torque_scale

            # Поперечное трение (резина держит курс, омни-колесо свободно скользит по роликам)
            v_lat = v_local_x * lx + v_local_y * ly
            lat_drag = -v_lat * lat_grip
            force_local_x += lx * lat_drag
            force_local_y += ly * lat_drag

        self.last_thrust.update(force_local_x, force_local_y)
        self.last_torque = torque_z

        # Влияние массы на ускорение и максимальную скорость (тяжёлый робот едет медленнее)
        inertia_factor = max(0.05, float(engine_cvars.get("phys_inertia", 0.24)))
        mass_ratio = 4.2 / self.mass
        speed_mass_cap = max(0.32, min(1.25, math.sqrt(mass_ratio)))
        response_rate = min(1.0, (accel_gain * mass_ratio / (inertia_factor * 8.0)) * dt)

        friction = max(0.50, min(0.99, float(engine_cvars.get("phys_friction", 0.86))))
        ang_damp = max(0.50, min(0.99, float(engine_cvars.get("phys_angular_damping", 0.84))))

        if active_count > 0:
            v_local_x += (force_local_x * speed_mass_cap - v_local_x) * response_rate
            v_local_y += (force_local_y * speed_mass_cap - v_local_y) * response_rate
        else:
            stop_decay = math.pow(1.0 - friction, dt * 16.0)
            v_local_x *= stop_decay
            v_local_y *= stop_decay

        target_ang_vel = -(torque_z / (26.0 * (self.mass / 4.2)))
        max_ang = float(engine_cvars.get("phys_max_angular", 240.0))
        target_ang_vel = max(-max_ang, min(max_ang, target_ang_vel))

        if active_count > 0:
            self.angular_vel += (target_ang_vel - self.angular_vel) * min(1.0, response_rate * 1.15)
        else:
            self.angular_vel *= math.pow(1.0 - ang_damp, dt * 16.0)

        if abs(v_local_x) < 0.8 and active_count == 0:
            v_local_x = 0.0
        if abs(v_local_y) < 0.8 and active_count == 0:
            v_local_y = 0.0
        if abs(self.angular_vel) < 0.8 and active_count == 0:
            self.angular_vel = 0.0

        world_vel = fwd_world * v_local_x + right_world * v_local_y
        self.vx = world_vel.x
        self.vy = world_vel.y
        self.vel.update(self.vx, self.vy)

        self.angle = (self.angle + self.angular_vel * dt) % 360.0

        desired_disp = pygame.math.Vector2(self.vx * dt, self.vy * dt)
        actual_disp = pygame.math.Vector2(0.0, 0.0)
        hit_wall_or_obstacle = False
        metal_friction_pts = []

        if engine_cvars.get("phys_noclip", False):
            self.pos += desired_disp
            return

        # Раздельное разрешение коллизий по осям X и Y
        for axis in ("x", "y"):
            test_pos = pygame.math.Vector2(self.pos.x, self.pos.y)
            if axis == "x":
                test_pos.x += desired_disp.x
            else:
                test_pos.y += desired_disp.y

            hitbox = pygame.Rect(0, 0, 92, 92)
            hitbox.center = (round(test_pos.x), round(test_pos.y))
            blocked = False

            for obj in field_objects:
                if obj["type"] == "zone" or obj is grabbed_box:
                    continue
                if hitbox.colliderect(obj["rect"]):
                    is_metal_obj = obj.get("mat") in ("metal", "steel", "brass", "barrel")
                    clip = hitbox.clip(obj["rect"])
                    if obj["type"] == "wall":
                        blocked = True
                        hit_wall_or_obstacle = True
                        if is_metal_obj:
                            metal_friction_pts.append(clip.center)
                    elif obj["type"] in ("box", "barrel"):
                        px = round(desired_disp.x) if axis == "x" else 0
                        py = round(desired_disp.y) if axis == "y" else 0
                        moved = obj["rect"].move(px, py)
                        moved.clamp_ip(pygame.Rect(0, 0, CANVAS_W, CANVAS_H))
                        if not any(moved.colliderect(o["rect"]) for o in field_objects if o is not obj and o["type"] != "zone"):
                            obj["rect"] = moved
                            if is_metal_obj:
                                metal_friction_pts.append(clip.center)
                        else:
                            blocked = True
                            hit_wall_or_obstacle = True
                            if is_metal_obj:
                                metal_friction_pts.append(clip.center)

            if not blocked:
                if axis == "x":
                    actual_disp.x = test_pos.x - self.pos.x
                    self.pos.x = test_pos.x
                else:
                    actual_disp.y = test_pos.y - self.pos.y
                    self.pos.y = test_pos.y
            else:
                if axis == "x":
                    self.vx = 0.0
                    self.vel.x = 0.0
                else:
                    self.vy = 0.0
                    self.vel.y = 0.0

        # Границы арены
        if self.pos.x <= 53.0 or self.pos.x >= float(CANVAS_W - 53):
            hit_wall_or_obstacle = True
            metal_friction_pts.append((max(6.0, min(float(CANVAS_W - 6), self.pos.x + (-46.0 if self.pos.x <= 53.0 else 46.0))), self.pos.y))
            self.vx = 0.0
            self.vel.x = 0.0
        if self.pos.y <= 53.0 or self.pos.y >= float(CANVAS_H - 53):
            hit_wall_or_obstacle = True
            metal_friction_pts.append((self.pos.x, max(6.0, min(float(CANVAS_H - 6), self.pos.y + (-46.0 if self.pos.y <= 53.0 else 46.0)))))
            self.vy = 0.0
            self.vel.y = 0.0

        self.pos.x = max(52.0, min(float(CANVAS_W - 52), self.pos.x))
        self.pos.y = max(52.0, min(float(CANVAS_H - 52), self.pos.y))

        actual_speed = actual_disp.length() / dt
        avg_wheel_lin = (target_wheel_speed_sum / max(1, n_motors))
        if avg_wheel_lin > 20.0:
            self.slippage_ratio = max(0.0, min(1.0, (avg_wheel_lin - actual_speed) / avg_wheel_lin))
        else:
            self.slippage_ratio = 0.0

        # Если робот упёрся в стену и газует — дым, искры из-под колёс и следы на 2 секунды
        if hit_wall_or_obstacle and active_count > 0 and avg_wheel_lin > 25.0:
            for m in active_motors:
                w_offset = pygame.math.Vector2(m["x"], m["y"]).rotate(-self.angle)
                wx = self.pos.x + w_offset.x
                wy = self.pos.y + w_offset.y
                particle_sys.emit_wheel_burnout(wx, wy, self.angle + m.get("angle", 0), is_rubber=(m.get("wheel") == "rubber"))

        if metal_friction_pts and (avg_wheel_lin > 35.0 or abs(self.angular_vel) > 15.0):
            pt = metal_friction_pts[0]
            particle_sys.emit_impact(pt[0], pt[1], count=4, color=C_GOLD)


# =========================================================================
# 5. 3D-МЕШИ, ПРОСТЫЕ КУБИКИ/БОЧОНКИ, АДЕКВАТНЫЙ 3D ВИД И SPECTATOR CAMERA
# =========================================================================
class SpectatorCamera:
    """Свободная камера (No-Clip Spectator Mode) по клавише H в 3D режиме — полёт отдельно от робота."""

    def __init__(self):
        self.active = False
        self.returning = False
        self.pos = pygame.math.Vector2(CANVAS_W // 2, CANVAS_H // 2)
        self.height = 55.0
        self.yaw = 0.0
        self.pitch = 0.0

    def toggle(self, robot_pos, robot_angle):
        if not self.active:
            self.active = True
            self.returning = False
            self.pos = pygame.math.Vector2(robot_pos.x, robot_pos.y)
            self.height = 68.0
            self.yaw = -robot_angle
            self.pitch = -18.0
            pygame.mouse.get_rel()
        else:
            self.returning = True

    def update(self, dt, keys, robot_pos, robot_angle):
        if not self.active:
            return
        if self.returning:
            self.pos = self.pos.lerp(robot_pos, min(1.0, dt * 8.5))
            self.height += (46.0 - self.height) * min(1.0, dt * 8.5)
            target_yaw = -robot_angle
            diff_y = (target_yaw - self.yaw + 180.0) % 360.0 - 180.0
            self.yaw += diff_y * min(1.0, dt * 8.5)
            self.pitch *= max(0.0, 1.0 - dt * 8.5)
            if self.pos.distance_to(robot_pos) < 8.0 and abs(self.height - 46.0) < 3.0:
                self.active = False
                self.returning = False
            return

        mx, my = pygame.mouse.get_rel()
        if pygame.mouse.get_pressed()[0] or pygame.mouse.get_pressed()[2]:
            self.yaw = (self.yaw + mx * 0.25) % 360.0
            self.pitch = max(-180.0, min(180.0, self.pitch - my * 0.45))

        rad = math.radians(self.yaw)
        fwd = pygame.math.Vector2(math.cos(rad), math.sin(rad))
        right = pygame.math.Vector2(-fwd.y, fwd.x)
        spd = 360.0 * dt

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            self.pos += fwd * spd
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            self.pos -= fwd * spd
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.pos += right * spd
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.pos -= right * spd
        if keys[pygame.K_SPACE]:
            self.height = min(380.0, self.height + 240.0 * dt)
        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            self.height = max(18.0, self.height - 240.0 * dt)


class Mesh3D:
    def __init__(self, vertices, faces, material):
        self.vertices = vertices
        self.faces = faces
        self.material = material

    def transformed(self, tx=0.0, ty=0.0, tz=0.0, yaw_deg=0.0, pitch_deg=0.0):
        ry = math.radians(yaw_deg)
        rp = math.radians(pitch_deg)
        cy, sy = math.cos(ry), math.sin(ry)
        cp, sp = math.cos(rp), math.sin(rp)
        out = []
        for vx, vy, vz in self.vertices:
            y1 = vy * cp - vz * sp
            z1 = vy * sp + vz * cp
            x2 = vx * cy - z1 * sy
            z2 = vx * sy + z1 * cy
            out.append((x2 + tx, y1 + ty, z2 + tz))
        return Mesh3D(out, self.faces, self.material)


class MeshFactory:
    @staticmethod
    def create_box(cx, cy, cz, sx, sy, sz, material, yaw_deg=0.0, pitch_deg=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        verts = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3),
            (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2),
        ]
        return Mesh3D(verts, faces, material).transformed(cx, cy, cz, yaw_deg, pitch_deg)

    @staticmethod
    def create_cylinder(cx, cy, cz, radius, height, segments, material, axis="y", yaw_deg=0.0, pitch_deg=0.0, spin_rad=0.0):
        verts, faces = [], []
        hh = height * 0.5
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments + spin_rad
            ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
            if axis == "y":
                verts.append((ca, -hh, sa))
                verts.append((ca, hh, sa))
            elif axis == "x":
                verts.append((-hh, ca, sa))
                verts.append((hh, ca, sa))
            else:
                verts.append((ca, sa, -hh))
                verts.append((ca, sa, hh))

        if axis == "y":
            faces.append(tuple(i * 2 for i in range(segments)))
            faces.append(tuple(i * 2 + 1 for i in reversed(range(segments))))
            for i in range(segments):
                ni = (i + 1) % segments
                faces.append((i * 2, i * 2 + 1, ni * 2 + 1, ni * 2))
        else:
            faces.append(tuple(i * 2 for i in reversed(range(segments))))
            faces.append(tuple(i * 2 + 1 for i in range(segments)))
            for i in range(segments):
                ni = (i + 1) % segments
                faces.append((i * 2, ni * 2, ni * 2 + 1, i * 2 + 1))

        return Mesh3D(verts, faces, material).transformed(cx, cy, cz, yaw_deg, pitch_deg)

    @staticmethod
    def build_rem_meshes(r_cfg, spin_phases=None, bounce_y=0.0, beacon_pulse=1.0):
        """
        Чёткая 3D-геометрия робота:
        - Детали строятся строгими ярусами по высоте Y, чтобы блоки не проваливались друг в друга и не врезались в колёса.
        - Поддержка колёс 'omni' (жёлтые с роликами 45°) и 'rubber' (чёрные резиновые шины с протектором).
        """
        if spin_phases is None:
            spin_phases = {}
        meshes = []
        sh = r_cfg.get("shape", "rect")

        # 1. Платформа (y = 0, толщина 10 -> верхняя грань строго y = -5)
        if sh == "circle":
            meshes.append(MeshFactory.create_cylinder(0, bounce_y, 0, 62, 10, 24, MATERIALS["chassis"], axis="y"))
        else:
            w = 146.0 if sh == "rect" else 108.0
            d = 84.0 if sh == "rect" else 108.0
            qw, qd = w * 0.5, d * 0.5
            for sx in (-1, 1):
                for sz in (-1, 1):
                    meshes.append(MeshFactory.create_box(sx * qw * 0.5, bounce_y, sz * qd * 0.5, qw, 10, qd, MATERIALS["chassis"]))

        # 2. Контроллер и зелёный маяк строго НА поверхности платформы (y = -10, высота 10 -> низ y = -5)
        meshes.append(MeshFactory.create_box(-12, -10 + bounce_y, 0, 34, 10, 26, MATERIALS["metal"]))
        beacon_mat = PBRMaterial(
            "BeaconLive",
            (
                int(min(255, 46 * beacon_pulse)),
                int(min(255, 204 * beacon_pulse)),
                int(min(255, 113 * beacon_pulse)),
            ),
            0.2, 0.2, 72.0
        )
        meshes.append(MeshFactory.create_box(38, -9 + bounce_y, 0, 12, 8, 22, beacon_mat))

        # 3. Актуаторы (вынесены к передней кромке, не пересекаются с колёсами)
        for act in r_cfg.get("actuators", []):
            ax, az = act["x"], act["y"]
            meshes.append(MeshFactory.create_box(ax, -8 + bounce_y, az - 14, 24, 6, 6, MATERIALS["steel"]))
            meshes.append(MeshFactory.create_box(ax, -8 + bounce_y, az + 14, 24, 6, 6, MATERIALS["steel"]))

        # 4. Моторы и колёса (вынесены наружу от борта платформы)
        for m in r_cfg.get("motors", []):
            mx, mz = m["x"], m["y"]
            ang = m.get("angle", 0)
            w_type = m.get("wheel", "omni")
            spin = spin_phases.get(m["id"], 0.0)
            rad_a = math.radians(ang)

            side_sign = -1.0 if mz < 0 else 1.0
            axis_x = -math.sin(rad_a) * side_sign
            axis_z = math.cos(rad_a) * side_sign

            # Редуктор мотора крепится сбоку от шасси
            motor_x = mx - axis_x * 6.0
            motor_z = mz - axis_z * 6.0
            m_mat = MATERIALS["brass"] if w_type == "omni" else MATERIALS["steel"]
            meshes.append(MeshFactory.create_box(motor_x, 6 + bounce_y * 0.4, motor_z, 24, 13, 15, m_mat, ang))

            # Вал
            shaft_x = mx + axis_x * 6.0
            shaft_z = mz + axis_z * 6.0
            meshes.append(MeshFactory.create_cylinder(shaft_x, 6, shaft_z, 4, 12, 10, MATERIALS["steel"], axis="z", yaw_deg=ang, spin_rad=spin))

            # Само колесо вынесено наружу на +16, чтобы не врезаться в платформу
            wheel_x = mx + axis_x * 16.0
            wheel_z = mz + axis_z * 16.0
            if w_type == "rubber":
                meshes.append(MeshFactory.create_cylinder(wheel_x, 6, wheel_z, 20, 15, 18, MATERIALS["rubber"], axis="z", yaw_deg=ang, spin_rad=spin))
                meshes.append(MeshFactory.create_cylinder(wheel_x + axis_x * 2.0, 6, wheel_z + axis_z * 2.0, 10, 16, 12, MATERIALS["steel"], axis="z", yaw_deg=ang, spin_rad=spin))
            else:
                meshes.append(MeshFactory.create_cylinder(wheel_x, 6, wheel_z, 20, 14, 16, MATERIALS["brass"], axis="z", yaw_deg=ang, spin_rad=spin))
                if engine_cvars.get("r_wheel_rollers", True):
                    diag_sign = 1.0 if ((mx >= 0 and mz < 0) or (mx < 0 and mz >= 0)) else -1.0
                    num_rollers = 8
                    for r_i in range(num_rollers):
                        ra = 2.0 * math.pi * r_i / num_rollers + spin
                        local_x = math.cos(ra) * 21.2
                        local_y = math.sin(ra) * 21.2
                        rx = wheel_x + local_x * math.cos(rad_a)
                        ry = 6.0 + local_y
                        rz = wheel_z + local_x * math.sin(rad_a)
                        roller = MeshFactory.create_cylinder(
                            0, 0, 0,
                            radius=3.0, height=11.0, segments=8,
                            material=MATERIALS["roller"],
                            axis="x",
                            yaw_deg=ang + 45.0 * diag_sign,
                            pitch_deg=45.0 * diag_sign,
                        )
                        meshes.append(roller.transformed(rx, ry, rz))

        return meshes

    @staticmethod
    def build_remote_3d_meshes(rem_cfg):
        """3D-модель пульта управления для экрана загрузки (вращается справа)."""
        meshes = [
            MeshFactory.create_box(0, 0, 0, 130, 14, 74, MATERIALS["rubber"]),
            MeshFactory.create_box(0, -8, 0, 122, 4, 66, MATERIALS["metal"]),
            MeshFactory.create_cylinder(-36, -14, 6, 12, 10, 14, MATERIALS["steel"], axis="y"),
            MeshFactory.create_cylinder(-36, -21, 6, 16, 4, 14, MATERIALS["beacon"], axis="y"),
        ]
        btns = rem_cfg.get("buttons", [])[:6]
        for idx, _ in enumerate(btns):
            bx = 10 + (idx % 3) * 18
            bz = -14 + (idx // 3) * 22
            meshes.append(MeshFactory.create_box(bx, -12, bz, 12, 6, 12, MATERIALS["brass"]))
        return meshes

    @staticmethod
    def build_field_3d_meshes(fld_cfg):
        """3D-миниатюра поля (кубы + бочонки + стены) для экрана загрузки по центру."""
        meshes = [
            MeshFactory.create_box(0, 6, 0, 192, 6, 108, MATERIALS.get(fld_cfg.get("floor_mat", "metal"), MATERIALS["metal"])),
        ]
        sx, sz = 192.0 / CANVAS_W, 108.0 / CANVAS_H
        for obj in fld_cfg.get("objects", []):
            if obj["type"] == "zone":
                continue
            ox = (obj["x"] + obj["w"] * 0.5 - CANVAS_W * 0.5) * sx
            oz = (obj["y"] + obj["h"] * 0.5 - CANVAS_H * 0.5) * sz
            ow = max(4.0, obj["w"] * sx)
            od = max(4.0, obj["h"] * sz)
            oh = 12.0 if obj["type"] == "wall" else 8.0
            mat = MATERIALS.get(obj.get("mat", "brick"), MATERIALS["brick"])
            if obj.get("shape") == "circle" or obj["type"] == "barrel":
                meshes.append(MeshFactory.create_cylinder(ox, -oh * 0.5 + 3, oz, ow * 0.5, oh, 12, mat, axis="y"))
            else:
                meshes.append(MeshFactory.create_box(ox, -oh * 0.5 + 3, oz, ow, oh, od, mat))
        return meshes


class AuroraRenderer3D:
    def __init__(self):
        self.light_dir = self._norm((0.35, -0.75, -0.55))
        self.ambient = 0.48
        self.fog_color = (16, 22, 32)

    @staticmethod
    def _norm(v):
        vx, vy, vz = v
        ln = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
        return (vx / ln, vy / ln, vz / ln)

    def shade_pbr(self, normal, view_dir, material, distance=0.0, ao_factor=1.0):
        if engine_cvars.get("r_fullbright", False):
            return material.albedo
        if not engine_cvars["r_pbr_lighting"]:
            return tuple(int(c * ao_factor) for c in material.albedo)
        nx, ny, nz = normal
        lx, ly, lz = self.light_dir
        vx, vy, vz = view_dir
        ndotl = max(0.0, nx * lx + ny * ly + nz * lz)
        hx, hy, hz = self._norm((lx + vx, ly + vy, lz + vz))
        ndoth = max(0.0, nx * hx + ny * hy + nz * hz)
        spec_strength = (1.0 - material.roughness * 0.85) * (0.35 + 0.65 * material.metallic)
        spec_pow = material.specular_power * engine_cvars.get("r_specular_power", 1.0)
        spec = (ndoth ** max(1.0, spec_pow)) * spec_strength * 180.0
        diff = (self.ambient + (1.0 - self.ambient) * ndotl * (1.0 - material.metallic * 0.25)) * ao_factor
        ar, ag, ab = material.albedo
        r = ar * diff + spec * (0.4 + 0.6 * material.metallic)
        g = ag * diff + spec * (0.4 + 0.6 * material.metallic)
        b = ab * diff + spec * (0.4 + 0.6 * material.metallic)
        if engine_cvars["r_fog"] and distance > 60.0:
            fog_f = 1.0 - math.exp(-((distance - 60.0) * engine_cvars["r_fog_density"]) ** 2)
            fog_f = max(0.0, min(0.82, fog_f))
            fr, fg, fb = self.fog_color
            r = r * (1.0 - fog_f) + fr * fog_f
            g = g * (1.0 - fog_f) + fg * fog_f
            b = b * (1.0 - fog_f) + fb * fog_f
        return (int(max(0, min(255, r))), int(max(0, min(255, g))), int(max(0, min(255, b))))

    def render_showcase(self, surface, center_xy, meshes, rx, ry, zoom=1.85):
        cx_scr, cy_scr = center_xy
        cos_x, sin_x = math.cos(rx), math.sin(rx)
        cos_y, sin_y = math.cos(ry), math.sin(ry)
        cam_dist = 480.0
        render_polys = []

        for mesh in meshes:
            rot_v, proj_v = [], []
            for vx, vy, vz in mesh.vertices:
                x1 = vx * cos_y + vz * sin_y
                z1 = -vx * sin_y + vz * cos_y
                y2 = vy * cos_x - z1 * sin_x
                z2 = vy * sin_x + z1 * cos_x
                rot_v.append((x1, y2, z2))
                scale = cam_dist / (cam_dist + z2)
                proj_v.append((cx_scr + x1 * scale * zoom, cy_scr + y2 * scale * zoom))

            for f_idx in mesh.faces:
                if len(f_idx) < 3:
                    continue
                i0, i1, i2 = f_idx[:3]
                x0, y0, z0 = rot_v[i0]
                x1, y1, z1 = rot_v[i1]
                x2, y2, z2 = rot_v[i2]
                ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
                vx, vy, vz = x2 - x0, y2 - y0, z2 - z0
                normal = self._norm((uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx))
                nnx, nny, nnz = normal

                face_pts = [rot_v[i] for i in f_idx]
                n_pts = len(face_pts)
                cx_f = sum(px for px, _, _ in face_pts) / n_pts
                cy_f = sum(py for _, py, _ in face_pts) / n_pts
                cz_f = sum(pz for _, _, pz in face_pts) / n_pts

                to_cam = self._norm((-cx_f, -cy_f, -cam_dist - cz_f))
                if (nnx * to_cam[0] + nny * to_cam[1] + nnz * to_cam[2]) <= -0.02:
                    continue

                dist_sq = cx_f * cx_f + cy_f * cy_f + (cz_f + cam_dist) ** 2
                col = self.shade_pbr(normal, to_cam, mesh.material, distance=0.0)
                render_polys.append((dist_sq, [proj_v[i] for i in f_idx], col))

        render_polys.sort(reverse=True)
        wire = engine_cvars.get("r_wireframe", False)
        for _, pts, col in render_polys:
            if not wire:
                pygame.draw.polygon(surface, col, pts)
            if wire:
                pygame.draw.polygon(surface, C_GREEN_GLOW, pts, 1)
            elif engine_cvars["r_antialiasing"]:
                pygame.draw.aalines(surface, (28, 34, 42), True, pts)
            else:
                pygame.draw.polygon(surface, (28, 34, 42), pts, 1)

    def _project_3d_point(self, wx, wy_height, wz, cam_pos, cam_h, fwd_x, fwd_y, right_x, right_y, w, h, horizon, fov_scale):
        dx, dy = wx - cam_pos.x, wz - cam_pos.y
        cz = dx * fwd_x + dy * fwd_y
        cx = dx * right_x + dy * right_y
        if cz < 18.0:
            return None
        sx = w * 0.5 + (cx / cz) * fov_scale
        sy = horizon - ((wy_height - cam_h) / cz) * fov_scale
        return (sx, sy, cz)

    def render_3d_world(self, surface, robot_body, field_objs, floor_mat_key, spectator_cam):
        """
        Улучшенный, чёткий 3D-рендер без влипания в текстуры:
        - Увеличен отступ ближней плоскости (near_z = 38px), чтобы стены и кубы не растягивались на весь экран при упоре.
        - Все препятствия (стены, кубики, круглые бочонки) рисуются объёмными 3D-призмами с верхней крышкой и чёткими контурами граней.
        - Робот всегда виден целиком (в режиме обычной 3D-камеры камера расположена чуть позади и выше робота).
        """
        w, h = surface.get_size()
        floor_mat = MATERIALS.get(floor_mat_key, MATERIALS["metal"])

        if spectator_cam.active:
            cam_pos = spectator_cam.pos
            cam_h = spectator_cam.height
            rad_ang = math.radians(spectator_cam.yaw)
            horizon = int(h // 2 + spectator_cam.pitch)
        else:
            # Адекватная 3D-камера с обзором капота/робота без влипания в стены
            rad_ang = math.radians(-robot_body.angle)
            back_dist = 155.0 if engine_cvars["r_third_person"] else 92.0
            cam_pos = robot_body.pos - pygame.math.Vector2(math.cos(rad_ang), math.sin(rad_ang)) * back_dist
            cam_h = 84.0 if engine_cvars["r_third_person"] else 62.0
            horizon = h // 2 + (36 if engine_cvars["r_third_person"] else 24)

        horizon = max(45, min(h - 45, horizon))
        fwd_x, fwd_y = math.cos(rad_ang), math.sin(rad_ang)
        right_x, right_y = -fwd_y, fwd_x
        fov_scale = engine_cvars["r_fov"]

        # Небо и пол
        pygame.draw.rect(surface, (14, 20, 30), (0, 0, w, horizon))
        strips = 28
        for s_i in range(strips):
            t0 = s_i / strips
            t1 = (s_i + 1) / strips
            y0 = int(horizon + (h - horizon) * (t0 ** 1.35))
            y1 = int(horizon + (h - horizon) * (t1 ** 1.35)) + 1
            dist_est = (1.0 - t0) * 950.0
            col = self.shade_pbr((0.0, -1.0, 0.0), (0.0, -0.4, -0.9), floor_mat, distance=dist_est)
            pygame.draw.rect(surface, col, (0, y0, w, max(1, y1 - y0)))

        # Сетка плитки пола
        tile_sz = 120
        gx0 = int((cam_pos.x - 960) // tile_sz) * tile_sz
        gy0 = int((cam_pos.y - 960) // tile_sz) * tile_sz
        for gx in range(gx0, gx0 + 1920, tile_sz):
            for gy in range(gy0, gy0 + 1920, tile_sz):
                if ((gx // tile_sz) + (gy // tile_sz)) % 2 != 0:
                    continue
                corners = [(gx, gy), (gx + tile_sz, gy), (gx + tile_sz, gy + tile_sz), (gx, gy + tile_sz)]
                proj = []
                valid = True
                avg_z = 0.0
                for px, py in corners:
                    dx, dy = px - cam_pos.x, py - cam_pos.y
                    cz = dx * fwd_x + dy * fwd_y
                    cx = dx * right_x + dy * right_y
                    if cz < 32.0:
                        valid = False
                        break
                    avg_z += cz
                    proj.append((w // 2 + (cx / cz) * fov_scale, horizon + (cam_h / cz) * fov_scale))
                if valid and len(proj) == 4:
                    avg_z *= 0.25
                    t_col = self.shade_pbr((0.0, -1.0, 0.0), (0.0, -0.4, -0.9), floor_mat, distance=avg_z, ao_factor=0.90)
                    pygame.draw.polygon(surface, t_col, proj)

        # Объёмные 3D-объекты (бортики, стены, простые кубы и круглые бочонки)
        prism_list = []
        # 4 борта полигона
        border_boxes = [
            (pygame.Rect(-20, -20, CANVAS_W + 40, 20), 68, MATERIALS["steel"], "rect"),
            (pygame.Rect(-20, CANVAS_H, CANVAS_W + 40, 20), 68, MATERIALS["steel"], "rect"),
            (pygame.Rect(-20, 0, 20, CANVAS_H), 68, MATERIALS["steel"], "rect"),
            (pygame.Rect(CANVAS_W, 0, 20, CANVAS_H), 68, MATERIALS["steel"], "rect"),
        ]
        for br, bh, bmat, bsh in border_boxes:
            prism_list.append((br, bh, bmat, bsh))

        for obj in field_objs:
            if obj["type"] == "zone":
                continue
            r = obj["rect"]
            mat = MATERIALS.get(obj.get("mat", "brick"), MATERIALS["brick"])
            wh = 64 if obj["type"] == "wall" else 42
            sh = "circle" if (obj.get("shape") == "circle" or obj["type"] == "barrel") else "rect"
            prism_list.append((r, wh, mat, sh))

        # Сортируем объекты от дальних к ближним по центру
        prism_list.sort(key=lambda item: math.hypot(item[0].centerx - cam_pos.x, item[0].centery - cam_pos.y), reverse=True)

        near_z = 36.0
        for r, wall_h, mat, sh in prism_list:
            if sh == "circle":
                # Круглый 3D-бочонок (12-гранный цилиндр)
                rad = min(r.w, r.h) * 0.5
                cx_o, cy_o = r.centerx, r.centery
                segs = 12
                ring_pts = [
                    (cx_o + math.cos(2 * math.pi * i / segs) * rad, cy_o + math.sin(2 * math.pi * i / segs) * rad)
                    for i in range(segs)
                ]
            else:
                # Обычный куб/параллелепипед
                ring_pts = [(r.left, r.top), (r.right, r.top), (r.right, r.bottom), (r.left, r.bottom)]

            top_poly = []
            all_valid = True
            avg_dist = 0.0
            n_v = len(ring_pts)

            for i in range(n_v):
                x1, y1 = ring_pts[i]
                x2, y2 = ring_pts[(i + 1) % n_v]
                dx1, dy1 = x1 - cam_pos.x, y1 - cam_pos.y
                dx2, dy2 = x2 - cam_pos.x, y2 - cam_pos.y
                z1 = dx1 * fwd_x + dy1 * fwd_y
                xc1 = dx1 * right_x + dy1 * right_y
                z2 = dx2 * fwd_x + dy2 * fwd_y
                xc2 = dx2 * right_x + dy2 * right_y

                if z1 < near_z and z2 < near_z:
                    all_valid = False
                    continue
                if z1 < near_z:
                    t = (near_z - z1) / (z2 - z1) if z2 != z1 else 0.0
                    xc1 += t * (xc2 - xc1)
                    z1 = near_z
                elif z2 < near_z:
                    t = (near_z - z2) / (z1 - z2) if z1 != z2 else 0.0
                    xc2 += t * (xc1 - xc2)
                    z2 = near_z

                sx1 = w // 2 + (xc1 / z1) * fov_scale
                sx2 = w // 2 + (xc2 / z2) * fov_scale
                bot1 = horizon + (cam_h / z1) * fov_scale
                top1 = horizon - ((wall_h - cam_h) / z1) * fov_scale
                bot2 = horizon + (cam_h / z2) * fov_scale
                top2 = horizon - ((wall_h - cam_h) / z2) * fov_scale

                nx_f, ny_f = self._norm((y2 - y1, -(x2 - x1)))
                side_col = self.shade_pbr((nx_f, 0.0, ny_f), (-fwd_x, -0.2, -fwd_y), mat, distance=(z1 + z2) * 0.5, ao_factor=0.95)
                face_poly = [(sx1, top1), (sx2, top2), (sx2, bot2), (sx1, bot1)]
                pygame.draw.polygon(surface, side_col, face_poly)
                pygame.draw.aalines(surface, (18, 22, 30), True, face_poly)

                if z1 >= near_z:
                    top_poly.append((sx1, top1))
                    avg_dist += z1

            # Верхняя крышка куба/бочонка (чтобы сверху выглядел как понятный 3D-объект)
            if all_valid and len(top_poly) >= 3:
                top_col = self.shade_pbr((0.0, -1.0, 0.0), (-fwd_x, -0.5, -fwd_y), mat, distance=avg_dist / len(top_poly), ao_factor=1.12)
                pygame.draw.polygon(surface, top_col, top_poly)
                pygame.draw.aalines(surface, (24, 30, 40), True, top_poly)

        # Отрисовка 3D-робота на полигоне
        dx_r = robot_body.pos.x - cam_pos.x
        dy_r = robot_body.pos.y - cam_pos.y
        rz = dx_r * fwd_x + dy_r * fwd_y
        rx_c = dx_r * right_x + dy_r * right_y
        if rz > 25.0:
            scr_x = int(w // 2 + (rx_c / rz) * fov_scale)
            scr_y = int(horizon + ((cam_h - 14.0) / rz) * fov_scale)
            zoom_3d = max(0.35, min(2.4, fov_scale / rz))
            r_meshes = MeshFactory.build_rem_meshes(robot_body.cfg, spin_phases=robot_body.wheel_spin_phases)
            rel_yaw = math.radians(-robot_body.angle) - rad_ang + math.pi * 0.5
            self.render_showcase(surface, (scr_x, scr_y), r_meshes, 0.36, rel_yaw, zoom=zoom_3d)


aurora_3d = AuroraRenderer3D()


# =========================================================================
# 6. ПО-МОТОРНАЯ ЗАПИСЬ И ВОСПРОИЗВЕДЕНИЕ ДЕМОК
# =========================================================================
MOTOR_FORWARD_CODES = {1: "a", 2: "c", 3: "e", 4: "g", 5: "i", 6: "k", 7: "m", 8: "o"}
MOTOR_REVERSE_CODES = {1: "b", 2: "d", 3: "f", 4: "h", 5: "j", 6: "l", 7: "n", 8: "p"}


def encode_motor_step(motor_power, actuator_states):
    m_tokens = []
    for mid in sorted(motor_power.keys()):
        pwr = motor_power[mid]
        if pwr > 0.05:
            m_tokens.append(MOTOR_FORWARD_CODES.get(mid, f"M{mid}+"))
        elif pwr < -0.05:
            m_tokens.append(MOTOR_REVERSE_CODES.get(mid, f"M{mid}-"))
        else:
            m_tokens.append("0")

    a_tokens = []
    for aid in sorted(actuator_states.keys()):
        st = actuator_states[aid]
        prefix = "G" if aid == 1 else ("L" if aid == 2 else f"A{aid}_")
        a_tokens.append(f"{prefix}{1 if st > 0 else (2 if st < 0 else 0)}")

    return f"{' '.join(m_tokens)} | {' '.join(a_tokens) if a_tokens else 'NO_ACT'}"


class DemoRecorder:
    def __init__(self):
        self.is_recording = False
        self.start_t = 0.0
        self.frames = []
        self.txt_lines = []
        self.robot_idx = 0
        self.remote_idx = 0
        self.field_idx = 0

    def start(self, r_idx, rem_idx, fld_idx, r_name, f_name):
        self.is_recording = True
        self.start_t = time.time()
        self.frames = []
        self.robot_idx = r_idx
        self.remote_idx = rem_idx
        self.field_idx = fld_idx
        self.txt_lines = [
            "# REM MOTOR ENCODING v2.0 (PHYSICS + VECTORS)",
            f"# DATE: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
            f"# ROBOT: {r_name} | FIELD: {f_name}",
            "-" * 78,
        ]

    def record_frame(self, body, motor_power, actuator_states, active_keys):
        if not self.is_recording:
            return
        t_rel = round(time.time() - self.start_t, 3)
        code_str = encode_motor_step(motor_power, actuator_states)
        self.txt_lines.append(f"t={t_rel:07.3f} | {code_str}")
        self.frames.append({
            "t": t_rel,
            "x": round(body.pos.x, 2),
            "y": round(body.pos.y, 2),
            "vx": round(body.vx, 2),
            "vy": round(body.vy, 2),
            "a": round(body.angle, 2),
            "act": copy.deepcopy(actuator_states),
            "keys": list(active_keys),
        })

    def stop_and_save(self):
        if not self.is_recording:
            return None
        self.is_recording = False
        if not self.frames:
            return None
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = f"demo_{ts}"
        txt_path = os.path.join(DEMOS_DIR, f"{base_name}.txt")
        json_path = os.path.join(DEMOS_DIR, f"{base_name}.json")

        with open(txt_path, "w", encoding="utf-8") as ft:
            ft.write("\n".join(self.txt_lines) + "\n")

        payload = {
            "name": base_name,
            "created_at": datetime.datetime.now().strftime("%d.%m.%Y %H:%M"),
            "duration": self.frames[-1]["t"],
            "robot_idx": self.robot_idx,
            "remote_idx": self.remote_idx,
            "field_idx": self.field_idx,
            "txt_file": f"{base_name}.txt",
            "frames": self.frames,
        }
        with open(json_path, "w", encoding="utf-8") as fj:
            json.dump(payload, fj, ensure_ascii=False, indent=2)
        self.frames.clear()
        return base_name


def list_saved_demos():
    items = []
    if not os.path.exists(DEMOS_DIR):
        return items
    for fn in sorted(os.listdir(DEMOS_DIR), reverse=True):
        if fn.endswith(".json"):
            p = os.path.join(DEMOS_DIR, fn)
            try:
                with open(p, "r", encoding="utf-8") as f:
                    d = json.load(f)
                d["_json_path"] = p
                d["_txt_path"] = os.path.join(DEMOS_DIR, d.get("txt_file", fn.replace(".json", ".txt")))
                items.append(d)
            except Exception:
                pass
    return items


def interpolate_demo_frame(frames, t_cur):
    if not frames:
        return None
    if t_cur <= frames[0]["t"]:
        return frames[0]
    if t_cur >= frames[-1]["t"]:
        return frames[-1]

    lo, hi = 0, len(frames) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if frames[mid]["t"] <= t_cur:
            lo = mid
        else:
            hi = mid

    f0, f1 = frames[lo], frames[hi]
    dt_f = (f1["t"] - f0["t"]) or 1e-5
    alpha = max(0.0, min(1.0, (t_cur - f0["t"]) / dt_f))
    da = (f1["a"] - f0["a"] + 180.0) % 360.0 - 180.0
    ang = (f0["a"] + da * alpha) % 360.0

    return {
        "t": t_cur,
        "x": f0["x"] + (f1["x"] - f0["x"]) * alpha,
        "y": f0["y"] + (f1["y"] - f0["y"]) * alpha,
        "vx": f0.get("vx", 0.0) + (f1.get("vx", 0.0) - f0.get("vx", 0.0)) * alpha,
        "vy": f0.get("vy", 0.0) + (f1.get("vy", 0.0) - f0.get("vy", 0.0)) * alpha,
        "a": ang,
        "act": f0.get("act", {}),
        "keys": f0.get("keys", []),
    }


# =========================================================================
# 7. КОНФИГУРАЦИИ РОБОТОВ (ОБЫЧНАЯ + ОМНИ ТЕЛЕЖКИ) И КАРТЫ EUROBOT 2025-2027
# =========================================================================
def build_all_fields():
    return [
        # --- КАРТЫ EUROBOT 2025, 2026, 2027 (ПО ПРИСЛАННЫМ СХЕМАМ) ---
        {
            "name": "01. Eurobot 2026: Winter Arena",
            "floor_mat": "winter",
            "fav": True,
            "objects": [
                # Задняя сцена-подставка с перегородками (из схемы с белкой)
                {"x": 380, "y": 24, "w": 520, "h": 74, "type": "wall", "mat": "steel"},
                {"x": 490, "y": 98, "w": 24, "h": 46, "type": "wall", "mat": "metal"},
                {"x": 628, "y": 98, "w": 24, "h": 46, "type": "wall", "mat": "metal"},
                {"x": 766, "y": 98, "w": 24, "h": 46, "type": "wall", "mat": "metal"},
                # Стартовые зоны в углах
                {"x": 30, "y": 30, "w": 150, "h": 140, "type": "zone", "mat": "zone_gold"},
                {"x": 1100, "y": 30, "w": 150, "h": 140, "type": "zone", "mat": "zone_blue"},
                # Передвижные кубики (желтые и синие блоки на разметке)
                {"x": 160, "y": 230, "w": 44, "h": 44, "type": "box", "mat": "brass"},
                {"x": 160, "y": 430, "w": 44, "h": 44, "type": "box", "mat": "zone_blue"},
                {"x": 1076, "y": 230, "w": 44, "h": 44, "type": "box", "mat": "zone_blue"},
                {"x": 1076, "y": 430, "w": 44, "h": 44, "type": "box", "mat": "brass"},
                {"x": 480, "y": 338, "w": 44, "h": 44, "type": "box", "mat": "brass"},
                {"x": 756, "y": 338, "w": 44, "h": 44, "type": "box", "mat": "zone_blue"},
                {"x": 480, "y": 580, "w": 44, "h": 44, "type": "box", "mat": "zone_blue"},
                {"x": 756, "y": 580, "w": 44, "h": 44, "type": "box", "mat": "brass"},
            ],
        },
        {
            "name": "02. Eurobot 2025: Mars Colony",
            "floor_mat": "mars",
            "fav": True,
            "objects": [
                # Центральный круглый подиум
                {"x": 580, "y": 300, "w": 120, "h": 120, "type": "wall", "mat": "metal", "shape": "circle"},
                # 6 стартовых/финишных зон по левому и правому бортам
                {"x": 24, "y": 60, "w": 130, "h": 130, "type": "zone", "mat": "zone_blue"},
                {"x": 24, "y": 295, "w": 130, "h": 130, "type": "zone", "mat": "zone_gold"},
                {"x": 24, "y": 530, "w": 130, "h": 130, "type": "zone", "mat": "zone_blue"},
                {"x": 1126, "y": 60, "w": 130, "h": 130, "type": "zone", "mat": "zone_gold"},
                {"x": 1126, "y": 295, "w": 130, "h": 130, "type": "zone", "mat": "zone_blue"},
                {"x": 1126, "y": 530, "w": 130, "h": 130, "type": "zone", "mat": "zone_gold"},
                # Ведра/горшки заменены на круглые передвижные бочонки по периметру
                {"x": 170, "y": 220, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 170, "y": 456, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 1066, "y": 220, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 1066, "y": 456, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 440, "y": 636, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 796, "y": 636, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                # Зелёные растения в центре заменены на передвижные кубики
                {"x": 420, "y": 210, "w": 40, "h": 40, "type": "box", "mat": "zone"},
                {"x": 820, "y": 210, "w": 40, "h": 40, "type": "box", "mat": "zone"},
                {"x": 420, "y": 470, "w": 40, "h": 40, "type": "box", "mat": "zone"},
                {"x": 820, "y": 470, "w": 40, "h": 40, "type": "box", "mat": "zone"},
                {"x": 620, "y": 150, "w": 40, "h": 40, "type": "box", "mat": "zone"},
                {"x": 620, "y": 530, "w": 40, "h": 40, "type": "box", "mat": "zone"},
            ],
        },
        {
            "name": "03. Eurobot 2027: Camelot Castle",
            "floor_mat": "grass",
            "fav": True,
            "objects": [
                # Две центральные стены-башни у мостов (как на схеме Camelot)
                {"x": 575, "y": 140, "w": 54, "h": 145, "type": "wall", "mat": "wood"},
                {"x": 651, "y": 435, "w": 54, "h": 145, "type": "wall", "mat": "wood"},
                # Подставки-башни вдоль верхнего и нижнего бортов
                {"x": 320, "y": 16, "w": 90, "h": 44, "type": "wall", "mat": "wood"},
                {"x": 870, "y": 16, "w": 90, "h": 44, "type": "wall", "mat": "wood"},
                {"x": 320, "y": 660, "w": 90, "h": 44, "type": "wall", "mat": "wood"},
                {"x": 870, "y": 660, "w": 90, "h": 44, "type": "wall", "mat": "wood"},
                # Крепости команд слева и справа
                {"x": 30, "y": 210, "w": 170, "h": 300, "type": "zone", "mat": "zone_gold"},
                {"x": 1080, "y": 210, "w": 170, "h": 300, "type": "zone", "mat": "zone_blue"},
                # Передвижные кубики и бочонки у мостов и рек
                {"x": 360, "y": 220, "w": 44, "h": 44, "type": "box", "mat": "brass"},
                {"x": 360, "y": 456, "w": 44, "h": 44, "type": "box", "mat": "brass"},
                {"x": 876, "y": 220, "w": 44, "h": 44, "type": "box", "mat": "zone_blue"},
                {"x": 876, "y": 456, "w": 44, "h": 44, "type": "box", "mat": "zone_blue"},
                {"x": 270, "y": 130, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 270, "y": 546, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 966, "y": 130, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
                {"x": 966, "y": 546, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
            ],
        },
        # --- ОСТАЛЬНЫЕ ПОЛИГОНЫ ---
        {"name": "04. Металлический ангар", "floor_mat": "metal", "fav": False, "objects": []},
        {"name": "05. Кирпичный полигон", "floor_mat": "sand", "fav": False,
         "objects": [
             {"x": 240, "y": 150, "w": 44, "h": 340, "type": "wall", "mat": "brick"},
             {"x": 960, "y": 180, "w": 44, "h": 340, "type": "wall", "mat": "brick"},
             {"x": 540, "y": 290, "w": 46, "h": 46, "type": "box", "mat": "steel"},
             {"x": 640, "y": 350, "w": 46, "h": 46, "type": "barrel", "mat": "barrel", "shape": "circle"},
             {"x": 1060, "y": 280, "w": 110, "h": 110, "type": "zone", "mat": "zone"},
         ]},
        {"name": "06. Слалом-арена REM", "floor_mat": "steel", "fav": False,
         "objects": [
             {"x": 320, "y": 140, "w": 48, "h": 48, "type": "wall", "mat": "steel"},
             {"x": 320, "y": 340, "w": 48, "h": 48, "type": "wall", "mat": "steel"},
             {"x": 320, "y": 540, "w": 48, "h": 48, "type": "wall", "mat": "steel"},
             {"x": 620, "y": 230, "w": 48, "h": 48, "type": "wall", "mat": "brick"},
             {"x": 620, "y": 430, "w": 48, "h": 48, "type": "wall", "mat": "brick"},
             {"x": 920, "y": 140, "w": 48, "h": 48, "type": "wall", "mat": "steel"},
             {"x": 920, "y": 340, "w": 48, "h": 48, "type": "wall", "mat": "steel"},
             {"x": 920, "y": 540, "w": 48, "h": 48, "type": "wall", "mat": "steel"},
         ]},
        {"name": "07. Лабиринт инженера", "floor_mat": "metal", "fav": False,
         "objects": [
             {"x": 220, "y": 0, "w": 36, "h": 470, "type": "wall", "mat": "brick"},
             {"x": 450, "y": 230, "w": 36, "h": 490, "type": "wall", "mat": "brick"},
             {"x": 680, "y": 0, "w": 36, "h": 470, "type": "wall", "mat": "steel"},
             {"x": 910, "y": 230, "w": 36, "h": 490, "type": "wall", "mat": "steel"},
         ]},
        {"name": "08. Склад грузов (Захват)", "floor_mat": "steel", "fav": False,
         "objects": [
             {"x": 260, "y": 160, "w": 44, "h": 44, "type": "box", "mat": "brass"},
             {"x": 260, "y": 320, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"},
             {"x": 260, "y": 480, "w": 44, "h": 44, "type": "box", "mat": "brass"},
             {"x": 620, "y": 140, "w": 36, "h": 440, "type": "wall", "mat": "metal"},
             {"x": 980, "y": 140, "w": 140, "h": 140, "type": "zone", "mat": "zone"},
             {"x": 980, "y": 420, "w": 140, "h": 140, "type": "zone", "mat": "zone"},
         ]},
        {"name": "09. Узкий мост", "floor_mat": "sand", "fav": False,
         "objects": [
             {"x": 380, "y": 0, "w": 520, "h": 240, "type": "wall", "mat": "brick"},
             {"x": 380, "y": 480, "w": 520, "h": 240, "type": "wall", "mat": "brick"},
             {"x": 615, "y": 340, "w": 42, "h": 42, "type": "box", "mat": "metal"},
         ]},
        {"name": "10. Финальный кубок REM", "floor_mat": "steel", "fav": False,
         "objects": [
             {"x": 220, "y": 140, "w": 36, "h": 180, "type": "wall", "mat": "brick"},
             {"x": 220, "y": 400, "w": 36, "h": 180, "type": "wall", "mat": "brick"},
             {"x": 1024, "y": 140, "w": 36, "h": 180, "type": "wall", "mat": "brick"},
             {"x": 1024, "y": 400, "w": 36, "h": 180, "type": "wall", "mat": "brick"},
             {"x": 500, "y": 240, "w": 46, "h": 46, "type": "box", "mat": "brass"},
             {"x": 734, "y": 240, "w": 46, "h": 46, "type": "barrel", "mat": "barrel", "shape": "circle"},
             {"x": 585, "y": 305, "w": 110, "h": 110, "type": "zone", "mat": "zone"},
         ]},
    ]


DEFAULT_DATA = {
    "robots": [
        {
            "name": "REM Classic 4WD (Резина)",
            "shape": "rect",
            "chassis_mass": 2.4,
            "fav": True,
            "motors": [
                {"id": 1, "x": 36, "y": -44, "wheel": "rubber", "angle": 0, "mass": 0.55},
                {"id": 2, "x": 36, "y": 44, "wheel": "rubber", "angle": 0, "mass": 0.55},
                {"id": 3, "x": -36, "y": -44, "wheel": "rubber", "angle": 0, "mass": 0.55},
                {"id": 4, "x": -36, "y": 44, "wheel": "rubber", "angle": 0, "mass": 0.55},
            ],
            "actuators": [{"id": 1, "x": 66, "y": 0, "kind": "claw", "name": "Захват A1", "mass": 0.70}],
        },
        {
            "name": "REM Omni X-Drive",
            "shape": "circle",
            "chassis_mass": 2.2,
            "fav": True,
            "motors": [
                {"id": 1, "x": 36, "y": -36, "wheel": "omni", "angle": 45, "mass": 0.55},
                {"id": 2, "x": 36, "y": 36, "wheel": "omni", "angle": -45, "mass": 0.55},
                {"id": 3, "x": -36, "y": -36, "wheel": "omni", "angle": -45, "mass": 0.55},
                {"id": 4, "x": -36, "y": 36, "wheel": "omni", "angle": 45, "mass": 0.55},
            ],
            "actuators": [{"id": 1, "x": 62, "y": 0, "kind": "claw", "name": "Захват A1", "mass": 0.70}],
        },
        {
            "name": "REM Scout 2WD (Резина)",
            "shape": "square",
            "chassis_mass": 1.8,
            "fav": False,
            "motors": [
                {"id": 1, "x": 0, "y": -46, "wheel": "rubber", "angle": 0, "mass": 0.50},
                {"id": 2, "x": 0, "y": 46, "wheel": "rubber", "angle": 0, "mass": 0.50},
            ],
            "actuators": [],
        },
    ],
    "remotes": [
        {
            "name": "Адаптивный 123456 / QWERTY",
            "fav": True,
            "buttons": [
                {"x": 46, "y": 36, "key": "1", "label": "1", "target": "motor", "motor_id": 1, "dir": 1},
                {"x": 46, "y": 84, "key": "q", "label": "Q", "target": "motor", "motor_id": 1, "dir": -1},
                {"x": 100, "y": 36, "key": "2", "label": "2", "target": "motor", "motor_id": 2, "dir": 1},
                {"x": 100, "y": 84, "key": "w", "label": "W", "target": "motor", "motor_id": 2, "dir": -1},
                {"x": 154, "y": 36, "key": "3", "label": "3", "target": "motor", "motor_id": 3, "dir": 1},
                {"x": 154, "y": 84, "key": "e", "label": "E", "target": "motor", "motor_id": 3, "dir": -1},
                {"x": 208, "y": 36, "key": "4", "label": "4", "target": "motor", "motor_id": 4, "dir": 1},
                {"x": 208, "y": 84, "key": "r", "label": "R", "target": "motor", "motor_id": 4, "dir": -1},
                {"x": 262, "y": 36, "key": "5", "label": "5", "target": "motor", "motor_id": 5, "dir": 1},
                {"x": 262, "y": 84, "key": "t", "label": "T", "target": "motor", "motor_id": 5, "dir": -1},
                {"x": 316, "y": 36, "key": "6", "label": "6", "target": "motor", "motor_id": 6, "dir": 1},
                {"x": 316, "y": 84, "key": "y", "label": "Y", "target": "motor", "motor_id": 6, "dir": -1},
            ],
        },
    ],
    "fields": build_all_fields(),
}


def load_all_configs():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                robots = data.get("robots") or copy.deepcopy(DEFAULT_DATA["robots"])
                remotes = data.get("remotes") or copy.deepcopy(DEFAULT_DATA["remotes"])
                fields = data.get("fields") or copy.deepcopy(DEFAULT_DATA["fields"])
                for r in robots:
                    r.setdefault("actuators", [])
                    r.setdefault("fav", False)
                    r.setdefault("chassis_mass", 2.4)
                    for m in r.get("motors", []):
                        m.setdefault("wheel", "omni")
                        m.setdefault("mass", 0.55)
                    for a in r.get("actuators", []):
                        a.setdefault("mass", 0.70)
                for rem in remotes:
                    rem.setdefault("fav", False)
                    for b in rem.get("buttons", []):
                        b.setdefault("target", "motor")
                for fl in fields:
                    fl.setdefault("fav", False)
                # Добавляем карты Eurobot 2025/2026/2027, если их ещё нет в сохранённом файле
                existing_names = {fl["name"] for fl in fields}
                for df in build_all_fields()[:3]:
                    if df["name"] not in existing_names:
                        fields.insert(0, df)
                return robots, remotes, fields
        except Exception:
            pass
    return (
        copy.deepcopy(DEFAULT_DATA["robots"]),
        copy.deepcopy(DEFAULT_DATA["remotes"]),
        copy.deepcopy(DEFAULT_DATA["fields"]),
    )


def save_all_configs():
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {"robots": saved_robots, "remotes": saved_remotes, "fields": saved_fields},
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception as e:
        dev_console.log(f"Ошибка сохранения: {e}", "ERR")


saved_robots, saved_remotes, saved_fields = load_all_configs()
active_robot_idx = 0
active_remote_idx = 0
active_field_idx = 0


# =========================================================================
# 8. КОНСОЛЬ CS2 + ПОЛНАЯ ЗАПИСЬ ДЕЙСТВИЙ И МАКРОСОВ (ЭКСПОРТ / ИМПОРТ)
# =========================================================================
tk_command_queue = queue.Queue()
tk_response_queue = queue.Queue()

STATIC_COMMANDS = [
    "help", "help sys", "help phys", "help gfx", "help build", "help cfg", "help demo",
    "clear", "respawn", "noclip", "kill", "quit", "exit", "fullscreen", "export", "export_macro",
    "status", "version", "echo", "alias", "bind", "unbind", "unbindall", "exec", "find", "cvarlist", "cmdlist",
    "build export", "build import", "build info", "build reset", "build rename", "build shape",
    "motor_add", "motor_del", "motor_pos", "motor_angle", "motor_list", "motor_clear", "motor_wheel", "motor_mass",
    "actuator_add", "actuator_del", "actuator_list", "actuator_clear", "actuator_mass", "chassis_mass",
    "drive", "turn", "gear_1", "gear_2", "gear_3", "set_speed", "set_gears",
    "ui_tab", "cfg_save", "cfg_load", "cfg_list", "cfg_clear", "cfg_select",
    "demo_start", "demo_stop", "demo_play", "demo_list", "demo_del",
    "workshop_open", "tk_console",
]

ALL_CONSOLE_COMMANDS = sorted(set(STATIC_COMMANDS + list(engine_cvars.keys())))


class DeveloperConsole:
    def __init__(self):
        self.is_open = False
        self.input_text = ""
        self.logs = []
        self.recorded_commands = []  # Чистые консольные команды всех действий для экспорта и повтора
        self.macro_queue = []        # Очередь воспроизведения макросов [cmd_str, ...]
        self.active_drive_macro = None  # {"fwd": float, "turn": float, "until": float}
        self.scroll_offset = 0
        self.history = self._load_history()
        self.hist_idx = len(self.history)
        self.aliases = {}
        self.custom_binds = {}
        self.font = pygame.font.SysFont("consolas", 15, bold=True)
        self.tk_thread = None
        self.tk_running = False
        self.log("REM Virtual Engine // CS2 Console (200+ cmds). Введите 'help'.", "SYS")

    def _load_history(self):
        if os.path.exists(CONSOLE_HISTORY_FILE):
            try:
                with open(CONSOLE_HISTORY_FILE, "r", encoding="utf-8") as f:
                    return [line.strip() for line in f if line.strip()][-150:]
            except Exception:
                pass
        return []

    def _save_history(self):
        try:
            with open(CONSOLE_HISTORY_FILE, "w", encoding="utf-8") as f:
                f.write("\n".join(self.history[-150:]) + "\n")
        except Exception:
            pass

    def log(self, msg, level="OK", cmd_equiv=None):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        formatted = f"[{ts}] [{level}] {msg}"
        if cmd_equiv:
            self.recorded_commands.append(cmd_equiv)
            formatted = f"[{ts}] [{level}] {msg}  // cmd: {cmd_equiv}"
        self.logs.append((formatted, level))
        if len(self.logs) > 600:
            self.logs.pop(0)
        if self.scroll_offset > 0:
            self.scroll_offset += 1
        tk_response_queue.put((formatted, level))

    def export_macro_script(self):
        script_str = "; ".join(self.recorded_commands)
        try:
            with open(CONSOLE_MACRO_EXPORT, "w", encoding="utf-8") as f:
                for c in self.recorded_commands:
                    f.write(c + "\n")
            self.log(f"Сценарий действий ({len(self.recorded_commands)} команд) сохранён в {CONSOLE_MACRO_EXPORT}", "OK")
            if script_str:
                self.log(f"Команда для вставки: {script_str[:220]}", "SYS")
                try:
                    pygame.scrap.init()
                    pygame.scrap.put(pygame.SCRAP_TEXT, script_str.encode("utf-8"))
                    self.log("Весь сценарий скопирован в буфер обмена (Ctrl+V в консоль).", "SYS")
                except Exception:
                    pass
        except Exception as e:
            self.log(f"Ошибка экспорта сценария: {e}", "ERR")

    def start_tk_console(self):
        if not HAS_TK:
            self.log("Tkinter недоступен в текущей сборке Python.", "ERR")
            return
        if self.tk_running and self.tk_thread and self.tk_thread.is_alive():
            self.log("Выносная консоль CS2 уже запущена.", "WARN")
            return
        self.tk_running = True
        self.tk_thread = threading.Thread(target=self._tk_console_thread, daemon=True)
        self.tk_thread.start()
        self.log("Выносная консоль CS2 открыта в отдельном окне.", "SYS")

    def _tk_console_thread(self):
        try:
            root = tk.Tk()
            root.title("ROBOT EMULATOR MODIFICATED // DEV CONSOLE")
            w, h = 1080, 640
            sw = root.winfo_screenwidth()
            sh = root.winfo_screenheight()
            root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
            root.configure(bg="#050505")
            try:
                root.attributes("-alpha", 0.94)
            except Exception:
                pass

            header = tk.Frame(root, bg="#0D1117", height=38, highlightthickness=1, highlightbackground="#2ECC71")
            header.pack(fill="x", side="top")

            tk.Label(
                header,
                text="  ROBOT EMULATOR MODIFICATED // CS2 DEV CONSOLE (МАКРОСЫ И ТЕЛЕМЕТРИЯ)",
                bg="#0D1117",
                fg="#2ECC71",
                font=("Consolas", 11, "bold"),
            ).pack(side="left", pady=6)

            def on_close():
                self.tk_running = False
                root.destroy()

            def on_export_macro():
                tk_command_queue.put("export_macro")

            def on_export_build():
                tk_command_queue.put("build export")

            def on_export_log():
                tk_command_queue.put("export")

            def on_clear():
                txt.configure(state="normal")
                txt.delete("1.0", "end")
                txt.configure(state="disabled")
                tk_command_queue.put("clear")

            tk.Button(header, text=" X ", command=on_close, bg="#781C22", fg="#FFFFFF", font=("Consolas", 10, "bold"), relief="flat", padx=8).pack(side="right", padx=6, pady=4)
            tk.Button(header, text=" ЭКСПОРТ КОМАНД ", command=on_export_macro, bg="#8E44AD", fg="#FFFFFF", font=("Consolas", 10, "bold"), relief="flat", padx=8).pack(side="right", padx=4, pady=4)
            tk.Button(header, text=" BUILD EXPORT ", command=on_export_build, bg="#1E6B3A", fg="#FFFFFF", font=("Consolas", 10, "bold"), relief="flat", padx=8).pack(side="right", padx=4, pady=4)
            tk.Button(header, text=" ЛОГ В TXT ", command=on_export_log, bg="#18527C", fg="#FFFFFF", font=("Consolas", 10, "bold"), relief="flat", padx=8).pack(side="right", padx=4, pady=4)
            tk.Button(header, text=" ОЧИСТИТЬ ", command=on_clear, bg="#1C2430", fg="#D0D0D0", font=("Consolas", 10, "bold"), relief="flat", padx=8).pack(side="right", padx=4, pady=4)

            txt = scrolledtext.ScrolledText(root, bg="#050505", fg="#D0D0D0", insertbackground="#2ECC71", font=("Consolas", 11), relief="flat", bd=0, wrap="word")
            txt.pack(fill="both", expand=True, padx=12, pady=(8, 6))
            txt.tag_config("OK", foreground="#2ECC71")
            txt.tag_config("ERR", foreground="#E74C3C")
            txt.tag_config("WARN", foreground="#F1C40F")
            txt.tag_config("SYS", foreground="#3498DB")
            txt.tag_config("DEFAULT", foreground="#D0D0D0")

            for line_str, lvl in list(self.logs):
                txt.insert("end", line_str + "\n", lvl if lvl in ("OK", "ERR", "WARN", "SYS") else "DEFAULT")
            txt.see("end")
            txt.configure(state="disabled")

            in_frame = tk.Frame(root, bg="#111111", highlightthickness=1, highlightbackground="#2ECC71")
            in_frame.pack(fill="x", side="bottom", padx=12, pady=(0, 12))

            tk.Label(in_frame, text=" > ", bg="#111111", fg="#2ECC71", font=("Consolas", 13, "bold")).pack(side="left")
            entry = tk.Entry(in_frame, bg="#111111", fg="#FFFFFF", insertbackground="#2ECC71", font=("Consolas", 12, "bold"), relief="flat", bd=0)
            entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
            entry.focus_set()

            local_hist_pos = [len(self.history)]

            def send_cmd(_ev=None):
                cmd = entry.get().strip()
                entry.delete(0, "end")
                if cmd:
                    tk_command_queue.put(cmd)
                    local_hist_pos[0] = len(self.history) + 1

            def hist_up(_ev=None):
                if not self.history:
                    return "break"
                local_hist_pos[0] = max(0, local_hist_pos[0] - 1)
                entry.delete(0, "end")
                entry.insert(0, self.history[local_hist_pos[0]])
                return "break"

            def hist_down(_ev=None):
                if not self.history:
                    return "break"
                local_hist_pos[0] = min(len(self.history), local_hist_pos[0] + 1)
                entry.delete(0, "end")
                if local_hist_pos[0] < len(self.history):
                    entry.insert(0, self.history[local_hist_pos[0]])
                return "break"

            def tab_complete(_ev=None):
                cur = entry.get().strip()
                if not cur:
                    return "break"
                matches = [c for c in ALL_CONSOLE_COMMANDS if c.startswith(cur)]
                if len(matches) == 1:
                    entry.delete(0, "end")
                    entry.insert(0, matches[0] + " ")
                elif len(matches) > 1:
                    tk_response_queue.put((f"[AUTOCOMPLETE] {', '.join(matches[:20])}", "SYS"))
                return "break"

            entry.bind("<Return>", send_cmd)
            entry.bind("<Up>", hist_up)
            entry.bind("<Down>", hist_down)
            entry.bind("<Tab>", tab_complete)
            root.protocol("WM_DELETE_WINDOW", on_close)

            def poll_responses():
                if not self.tk_running:
                    return
                try:
                    has_new = False
                    at_bottom = txt.yview()[1] >= 0.98
                    while True:
                        line_str, lvl = tk_response_queue.get_nowait()
                        txt.configure(state="normal")
                        txt.insert("end", line_str + "\n", lvl if lvl in ("OK", "ERR", "WARN", "SYS") else "DEFAULT")
                        txt.configure(state="disabled")
                        has_new = True
                    if has_new and at_bottom:
                        txt.see("end")
                except queue.Empty:
                    pass
                root.after(40, poll_responses)

            root.after(40, poll_responses)
            root.mainloop()
        except Exception as e:
            self.tk_running = False
            self.log(f"Ошибка потока Tk-консоли: {e}", "ERR")

    def process_queued_commands(self, ctx):
        while True:
            try:
                cmd = tk_command_queue.get_nowait()
                self.execute(cmd, ctx)
            except queue.Empty:
                break

        # Выполнение отложенной очереди макросов (например, drive forward 1.5; turn left 0.8)
        now = time.time()
        if self.active_drive_macro and now >= self.active_drive_macro["until"]:
            self.active_drive_macro = None

        while self.macro_queue and self.active_drive_macro is None:
            nxt = self.macro_queue.pop(0)
            self.execute(nxt, ctx, _depth=1)

    def handle_event(self, event, ctx):
        if event.type == pygame.MOUSEWHEEL and self.is_open:
            max_scroll = max(0, len(self.logs) - int(engine_cvars.get("cl_console_lines", 15)))
            self.scroll_offset = max(0, min(max_scroll, self.scroll_offset + event.y * 3))
            return True

        if event.type != pygame.KEYDOWN:
            return False

        if event.unicode in ("=", "`", "~", "ё", "Ё") or event.key == pygame.K_EQUALS:
            self.is_open = not self.is_open
            self.scroll_offset = 0
            return True

        if not self.is_open:
            return False

        if event.key == pygame.K_RETURN:
            cmd = self.input_text.strip()
            self.input_text = ""
            self.scroll_offset = 0
            if cmd:
                self.execute(cmd, ctx)
        elif event.key == pygame.K_PAGEUP:
            max_scroll = max(0, len(self.logs) - 15)
            self.scroll_offset = min(max_scroll, self.scroll_offset + 5)
        elif event.key == pygame.K_PAGEDOWN:
            self.scroll_offset = max(0, self.scroll_offset - 5)
        elif event.key == pygame.K_UP:
            if self.history:
                self.hist_idx = max(0, self.hist_idx - 1)
                self.input_text = self.history[self.hist_idx]
        elif event.key == pygame.K_DOWN:
            if self.history:
                self.hist_idx = min(len(self.history), self.hist_idx + 1)
                self.input_text = self.history[self.hist_idx] if self.hist_idx < len(self.history) else ""
        elif event.key == pygame.K_TAB:
            cur = self.input_text.strip()
            matches = [c for c in ALL_CONSOLE_COMMANDS if c.startswith(cur)]
            if len(matches) == 1:
                self.input_text = matches[0] + " "
            elif len(matches) > 1:
                self.log(f"Варианты: {', '.join(matches[:18])}", "SYS")
        elif event.key == pygame.K_BACKSPACE:
            mods = pygame.key.get_mods()
            if mods & pygame.KMOD_CTRL:
                s = self.input_text.rstrip()
                idx_sp = s.rfind(" ")
                self.input_text = s[:idx_sp + 1] if idx_sp != -1 else ""
            else:
                self.input_text = self.input_text[:-1]
        elif event.unicode and event.unicode.isprintable():
            self.input_text += event.unicode
        return True

    def generate_build_export_string(self, robot, remote):
        cmds = [
            f'build rename "{robot.get("name", "REM Custom")}"',
            f"build shape {robot.get('shape', 'rect')}",
            f"chassis_mass {robot.get('chassis_mass', 2.4)}",
            "motor_clear",
            "actuator_clear",
        ]
        for m in robot.get("motors", []):
            cmds.append(f"motor_add {m['id']} {m['x']} {m['y']} {m.get('angle', 0)} {m.get('wheel', 'omni')} {m.get('mass', 0.55)}")
        for a in robot.get("actuators", []):
            cmds.append(f"actuator_add {a['id']} {a['x']} {a['y']} {a.get('mass', 0.70)}")
        for b in remote.get("buttons", []):
            if b.get("target", "motor") == "motor":
                sign = "+" if b.get("dir", 1) > 0 else "-"
                cmds.append(f"bind {b['key']} motor{b['motor_id']}{sign}")
            else:
                sign = "+" if b.get("dir", 1) > 0 else "-"
                cmds.append(f"bind {b['key']} act{b['motor_id']}{sign}")
        return "; ".join(cmds)

    def execute(self, raw_cmd, ctx, _depth=0):
        if _depth > 10:
            self.log("Превышена глубина вложенности команд.", "ERR")
            return

        if _depth == 0:
            self.log(f"> {raw_cmd}", "SYS")
            if not self.history or self.history[-1] != raw_cmd:
                self.history.append(raw_cmd)
                self._save_history()
            self.hist_idx = len(self.history)

        # Пакетное выполнение команд (включая макросы с таймингами drive/turn)
        if ";" in raw_cmd and not raw_cmd.lower().startswith("build import"):
            sub_cmds = [s.strip() for s in raw_cmd.split(";") if s.strip()]
            self.macro_queue = sub_cmds + self.macro_queue
            return

        parts = raw_cmd.split()
        if not parts:
            return
        cmd = parts[0].lower()

        if cmd in self.aliases:
            self.execute(self.aliases[cmd], ctx, _depth + 1)
            return

        robot = ctx["robot"]
        remote = ctx["remote"]

        match cmd:
            case "help" | "?":
                lines = [
                    "========================================================================",
                    "  REM VIRTUAL ENGINE // CS2 CONSOLE (МАКРОСЫ, ПЕРЕДАЧИ, ВЕС, СБОРКА)",
                    "========================================================================",
                    "  Скорость и передачи: set_speed <px/s> | set_gears <g1> <g2> <g3> | gear_1/2/3",
                    "  Вес компонентов: chassis_mass <кг> | motor_mass <id> <кг> | actuator_mass <id> <кг>",
                    "  Колёса и моторы: motor_wheel <id> <omni|rubber> | motor_add <id> <x> <y> [ang] [wheel] [mass]",
                    "  Движение макросом: drive <forward|back> <сек> | turn <left|right> <сек>",
                    "  Экспорт действий: export_macro (сохраняет все действия в console_macro.txt и буфер)",
                    "  Сборка: build export | build import <код> | cvarlist | find <текст>",
                    "========================================================================",
                ]
                for ln in lines:
                    self.log(ln, "SYS")
                return

            case "clear":
                self.logs.clear()
                self.scroll_offset = 0
                return

            case "export_macro":
                self.export_macro_script()
                return

            case "export":
                try:
                    with open(CONSOLE_LOG_EXPORT, "w", encoding="utf-8") as f:
                        for l_str, _ in self.logs:
                            f.write(l_str + "\n")
                    self.log(f"Лог консоли выгружен в {CONSOLE_LOG_EXPORT}", "OK")
                except Exception as e:
                    self.log(f"Ошибка выгрузки: {e}", "ERR")
                return

            case "ui_tab":
                if len(parts) >= 2:
                    ctx["set_ui_tab"](parts[1].upper())
                return

            case "start_sim":
                ctx["start_sim"]()
                return

            case "drive":
                if len(parts) < 3:
                    self.log("Синтаксис: drive <forward|back> <секунды>", "WARN")
                    return
                d_dir = 1.0 if parts[1].lower() in ("forward", "fwd", "1", "+") else -1.0
                dur = max(0.05, min(15.0, float(parts[2])))
                self.active_drive_macro = {"fwd": d_dir, "turn": 0.0, "until": time.time() + dur}
                self.log(f"Движение {'вперёд' if d_dir > 0 else 'назад'} ({dur:.2f}с)", "OK")
                return

            case "turn":
                if len(parts) < 3:
                    self.log("Синтаксис: turn <left|right> <секунды>", "WARN")
                    return
                t_dir = -1.0 if parts[1].lower() in ("left", "lt", "-1") else 1.0
                dur = max(0.05, min(15.0, float(parts[2])))
                self.active_drive_macro = {"fwd": 0.0, "turn": t_dir, "until": time.time() + dur}
                self.log(f"Поворот {'влево' if t_dir < 0 else 'вправо'} ({dur:.2f}с)", "OK")
                return

            case "set_speed":
                if len(parts) < 2:
                    self.log(f"Базовая скорость: {engine_cvars['phys_base_speed']} px/s", "SYS")
                else:
                    engine_cvars["phys_base_speed"] = max(40.0, min(800.0, float(parts[1])))
                    self.log(f"Базовая скорость установлена: {engine_cvars['phys_base_speed']} px/s", "OK")
                return

            case "set_gears":
                if len(parts) < 4:
                    self.log(
                        f"Коэффициенты передач: G1={engine_cvars['phys_gear1_ratio']}, "
                        f"G2={engine_cvars['phys_gear2_ratio']}, G3={engine_cvars['phys_gear3_ratio']}",
                        "SYS",
                    )
                else:
                    engine_cvars["phys_gear1_ratio"] = float(parts[1])
                    engine_cvars["phys_gear2_ratio"] = float(parts[2])
                    engine_cvars["phys_gear3_ratio"] = float(parts[3])
                    self.log(f"Передачи обновлены: G1={parts[1]}, G2={parts[2]}, G3={parts[3]}", "OK")
                return

            case "chassis_mass":
                if len(parts) >= 2:
                    val_m = max(0.5, min(25.0, float(parts[1])))
                    robot["chassis_mass"] = val_m
                    engine_cvars["phys_chassis_mass"] = val_m
                    robot_body.recalculate_mass_properties()
                    ctx["invalidate_cache"]()
                    self.log(f"Вес платформы установлен: {val_m:.2f} кг (Общий вес: {robot_body.mass:.2f} кг)", "OK")
                return

            case "motor_mass":
                if len(parts) >= 3:
                    mid = int(parts[1])
                    val_m = max(0.05, min(10.0, float(parts[2])))
                    for m in robot["motors"]:
                        if m["id"] == mid:
                            m["mass"] = val_m
                            robot_body.recalculate_mass_properties()
                            ctx["invalidate_cache"]()
                            self.log(f"Вес мотора M{mid} установлен: {val_m:.2f} кг (Общий вес: {robot_body.mass:.2f} кг)", "OK")
                            return
                return

            case "actuator_mass":
                if len(parts) >= 3:
                    aid = int(parts[1])
                    val_m = max(0.05, min(10.0, float(parts[2])))
                    for a in robot.get("actuators", []):
                        if a["id"] == aid:
                            a["mass"] = val_m
                            robot_body.recalculate_mass_properties()
                            ctx["invalidate_cache"]()
                            self.log(f"Вес актуатора A{aid} установлен: {val_m:.2f} кг (Общий вес: {robot_body.mass:.2f} кг)", "OK")
                            return
                return

            case "motor_wheel":
                if len(parts) >= 3:
                    mid = int(parts[1])
                    w_type = parts[2].lower()
                    if w_type in ("omni", "rubber"):
                        for m in robot["motors"]:
                            if m["id"] == mid:
                                m["wheel"] = w_type
                                ctx["invalidate_cache"]()
                                self.log(f"Колесо мотора M{mid} изменено на: {w_type}", "OK")
                                return
                return

            case "gear_1" | "gear_2" | "gear_3":
                ctx["set_gear"](cmd[-1])
                self.log(f"Передача скорости установлена: GEAR {cmd[-1]}", "OK")
                return

            case "workshop_open":
                ctx["open_workshop"]()
                self.log("Открыт конфигуратор робота.", "SYS")
                return

            case "tk_console":
                self.start_tk_console()
                return

            case "respawn":
                ctx["respawn"]()
                self.log("Робот телепортирован в точку спавна.", "OK")
                return

            case "noclip":
                engine_cvars["phys_noclip"] = not engine_cvars["phys_noclip"]
                self.log(f"noclip -> {'ON' if engine_cvars['phys_noclip'] else 'OFF'}", "OK")
                return

            case "bind":
                if len(parts) < 3:
                    self.log("Синтаксис: bind <клавиша> <motor1+|motor1-|act1+|команда>", "WARN")
                    return
                k_name = parts[1].lower()
                act_str = " ".join(parts[2:]).strip('"')
                if act_str.lower().startswith("motor") and len(act_str) >= 7:
                    try:
                        sign = 1 if act_str[-1] == "+" else (-1 if act_str[-1] == "-" else 0)
                        mid = int(act_str[5:-1])
                        if sign != 0:
                            remote["buttons"] = [b for b in remote["buttons"] if b.get("key") != k_name]
                            ox = 46 + ((mid - 1) % 6) * 54
                            oy = 36 if sign > 0 else 84
                            remote["buttons"].append({
                                "x": ox, "y": oy, "key": k_name, "label": k_name.upper()[:4],
                                "target": "motor", "motor_id": mid, "dir": sign
                            })
                            invalidate_workshop_cache()
                            self.log(f"Кнопка {k_name.upper()} привязана к мотору M{mid} ({'+' if sign > 0 else '-'}).", "OK")
                            return
                    except ValueError:
                        pass
                self.custom_binds[k_name] = act_str
                self.log(f"Клавиша [{k_name.upper()}] привязана к команде: {act_str}", "OK")
                return

            case "build":
                if len(parts) < 2:
                    return
                sub = parts[1].lower()
                if sub == "export":
                    code_line = self.generate_build_export_string(robot, remote)
                    self.log("КОД СБОРКИ:", "SYS")
                    self.log(f"build import {code_line}", "OK")
                    try:
                        pygame.scrap.init()
                        pygame.scrap.put(pygame.SCRAP_TEXT, f"build import {code_line}".encode("utf-8"))
                    except Exception:
                        pass
                elif sub == "import":
                    payload = raw_cmd[raw_cmd.lower().find("import") + 6:].strip()
                    for step_cmd in payload.split(";"):
                        sc = step_cmd.strip()
                        if sc:
                            self.execute(sc, ctx, _depth + 1)
                    save_all_configs()
                    ctx["invalidate_cache"]()
                    self.log(f"Сборка '{robot['name']}' успешно импортирована!", "OK")
                elif sub == "rename" and len(parts) >= 3:
                    robot["name"] = " ".join(parts[2:]).strip('"')
                    ctx["invalidate_cache"]()
                elif sub == "shape" and len(parts) >= 3:
                    sh = parts[2].lower()
                    if sh in ("rect", "square", "circle"):
                        robot["shape"] = sh
                        ctx["invalidate_cache"]()
                return

            case "motor_add" | "motor_del" | "motor_pos" | "motor_angle" | "motor_list" | "motor_clear":
                sub = cmd.split("_", 1)[1]
                if sub == "clear":
                    robot["motors"].clear()
                    ctx["invalidate_cache"]()
                elif sub == "add" and len(parts) >= 4:
                    m_id, mx, my = int(parts[1]), int(parts[2]), int(parts[3])
                    ang = int(parts[4]) if len(parts) > 4 else 0
                    w_t = parts[5].lower() if len(parts) > 5 else "omni"
                    m_kg = float(parts[6]) if len(parts) > 6 else 0.55
                    robot["motors"] = [m for m in robot["motors"] if m["id"] != m_id]
                    robot["motors"].append({"id": m_id, "x": mx, "y": my, "wheel": w_t, "angle": ang, "mass": m_kg})
                    robot["motors"].sort(key=lambda item: item["id"])
                    ctx["invalidate_cache"]()
                    self.log(f"Мотор M{m_id} ({w_t}, {m_kg}кг) установлен в ({mx}, {my}).", "OK")
                elif sub == "del" and len(parts) >= 2:
                    m_id = int(parts[1])
                    robot["motors"] = [m for m in robot["motors"] if m["id"] != m_id]
                    ctx["invalidate_cache"]()
                elif sub == "pos" and len(parts) >= 4:
                    m_id, mx, my = int(parts[1]), int(parts[2]), int(parts[3])
                    for m in robot["motors"]:
                        if m["id"] == m_id:
                            m["x"], m["y"] = mx, my
                            ctx["invalidate_cache"]()
                            self.log(f"Мотор M{m_id} перемещён в ({mx}, {my}).", "OK")
                            return
                elif sub == "angle" and len(parts) >= 3:
                    m_id, ang = int(parts[1]), int(parts[2])
                    for m in robot["motors"]:
                        if m["id"] == m_id:
                            m["angle"] = ang
                            ctx["invalidate_cache"]()
                            return
                return

            case "actuator_add" | "actuator_clear":
                sub = cmd.split("_", 1)[1]
                robot.setdefault("actuators", [])
                if sub == "clear":
                    robot["actuators"].clear()
                    ctx["invalidate_cache"]()
                elif sub == "add" and len(parts) >= 4:
                    aid, ax, ay = int(parts[1]), int(parts[2]), int(parts[3])
                    a_kg = float(parts[4]) if len(parts) > 4 else 0.70
                    robot["actuators"] = [a for a in robot["actuators"] if a["id"] != aid]
                    robot["actuators"].append({"id": aid, "x": ax, "y": ay, "kind": "claw", "name": f"Захват A{aid}", "mass": a_kg})
                    ctx["invalidate_cache"]()
                return

            case "cfg_select":
                if len(parts) >= 3:
                    ctx["select_config"](parts[1].lower(), int(parts[2]), silent=True)
                return

            case "cvarlist":
                items = [f"{k}={v}" for k, v in sorted(engine_cvars.items())]
                for i in range(0, len(items), 5):
                    self.log("  " + " | ".join(items[i:i + 5]), "SYS")
                return

            case _:
                if cmd in engine_cvars:
                    cur_val = engine_cvars[cmd]
                    if len(parts) < 2:
                        self.log(f'"{cmd}" = "{cur_val}"', "SYS")
                        return
                    raw_val = parts[1].lower()
                    try:
                        if isinstance(cur_val, bool):
                            engine_cvars[cmd] = raw_val in ("1", "true", "on", "yes")
                        elif isinstance(cur_val, int):
                            engine_cvars[cmd] = int(float(raw_val))
                        else:
                            engine_cvars[cmd] = float(raw_val)
                        self.log(f"{cmd} -> {engine_cvars[cmd]}", "OK")
                    except ValueError:
                        self.log(f"Некорректное значение: {parts[1]}", "ERR")
                    return
                self.log(f'Команда "{cmd}" не найдена. Введите "help".', "ERR")

    def draw(self, surface, fps_val, telemetry_str):
        if engine_cvars.get("cl_showfps", True) or engine_cvars.get("r_showfps", True):
            fps_surf = self.font.render(f"FPS: {int(fps_val)} | {telemetry_str}", True, C_GREEN_GLOW)
            surface.blit(fps_surf, (CANVAS_W - fps_surf.get_width() - 16, 14))
        if not self.is_open:
            return

        vis_lines = max(8, min(25, int(engine_cvars.get("cl_console_lines", 15))))
        panel_h = 68 + vis_lines * 18
        panel_y = CANVAS_H - panel_h
        panel = pygame.Surface((CANVAS_W, panel_h), pygame.SRCALPHA)
        alpha_bg = max(120, min(255, int(engine_cvars.get("cl_console_alpha", 238))))
        panel.fill((8, 10, 14, alpha_bg))
        pygame.draw.line(panel, C_GREEN, (0, 2), (CANVAS_W, 2), 1)
        surface.blit(panel, (0, panel_y))

        header = self.font.render(
            "ROBOT EMULATOR MODIFICATED // CS2 CONSOLE ([=] скрыть | export_macro — экспорт всех действий)",
            True, C_GREEN
        )
        surface.blit(header, (16, panel_y + 10))
        color_map = {"OK": C_GREEN, "ERR": C_RED, "WARN": C_GOLD, "SYS": C_BLUE}

        total_logs = len(self.logs)
        end_idx = max(0, total_logs - self.scroll_offset)
        start_idx = max(0, end_idx - vis_lines)
        visible_slice = self.logs[start_idx:end_idx]

        for idx, (line, lvl) in enumerate(visible_slice):
            t = self.font.render(line, True, color_map.get(lvl, C_TEXT))
            surface.blit(t, (16, panel_y + 34 + idx * 18))

        in_rect = pygame.Rect(14, CANVAS_H - 36, CANVAS_W - 28, 26)
        pygame.draw.rect(surface, (18, 22, 30), in_rect, border_radius=4)
        pygame.draw.rect(surface, C_GREEN, in_rect, 1, border_radius=4)
        prompt = self.font.render(f"> {self.input_text}_", True, C_GREEN_GLOW)
        surface.blit(prompt, (20, in_rect.y + 4))


# =========================================================================
# 9. ДИНАМИЧЕСКАЯ 2D-ОТРИСОВКА РОБОТА (ОБЫЧНАЯ РЕЗИНА + ЖЁЛТЫЙ OMNI)
# =========================================================================
def make_dynamic_wheel_surface(m_x, m_y, wheel_type="omni", spin_phase=0.0, w=48, h=44, ss=2):
    sw, sh = w * ss, h * ss
    surf = pygame.Surface((sw, sh), pygame.SRCALPHA)
    wheel_y = 0 if m_y < 0 else sh - 17 * ss
    motor_y = 17 * ss if m_y < 0 else 4 * ss

    m_body_col = (240, 195, 20) if wheel_type == "omni" else (120, 134, 150)
    m_rim_col = (150, 110, 10) if wheel_type == "omni" else (65, 75, 88)
    pygame.draw.rect(surf, m_body_col, (5 * ss, motor_y, (w - 10) * ss, 20 * ss), border_radius=3 * ss)
    pygame.draw.rect(surf, m_rim_col, (5 * ss, motor_y, (w - 10) * ss, 20 * ss), 2 * ss, border_radius=3 * ss)
    pygame.draw.rect(surf, (175, 185, 200), (sw // 2 - 4 * ss, 2 * ss, 8 * ss, sh - 4 * ss), border_radius=2 * ss)

    phase_px = int((spin_phase * 12.0) % (8 * ss))

    if wheel_type == "rubber":
        # Обычная чёрная резина с прямым протектором
        pygame.draw.rect(surf, (32, 36, 44), (0, wheel_y, sw, 17 * ss), border_radius=4 * ss)
        pygame.draw.rect(surf, (88, 98, 112), (0, wheel_y, sw, 17 * ss), max(1, ss), border_radius=4 * ss)
        for rx in range(-8 * ss + phase_px, w * ss, 8 * ss):
            pygame.draw.line(surf, (110, 120, 136), (rx, wheel_y + 2 * ss), (rx, wheel_y + 15 * ss), 2 * ss)
    else:
        # Жёлтое омни-колесо с диагональными роликами 45°
        pygame.draw.rect(surf, (235, 190, 25), (0, wheel_y, sw, 17 * ss), border_radius=3 * ss)
        pygame.draw.rect(surf, C_GOLD, (0, wheel_y, sw, 17 * ss), max(1, ss), border_radius=3 * ss)
        diag_dir = 1 if ((m_x >= 0 and m_y < 0) or (m_x < 0 and m_y >= 0)) else -1
        for rx in range(-8 * ss + phase_px, w * ss, 8 * ss):
            p1 = (rx, wheel_y + (2 * ss if diag_dir > 0 else 15 * ss))
            p2 = (rx + 6 * ss, wheel_y + (15 * ss if diag_dir > 0 else 2 * ss))
            pygame.draw.line(surf, (32, 38, 48), p1, p2, 3 * ss)

    return surf


def render_robot_2d_surface(cfg, scale=1.0, actuator_states=None, spin_phases=None):
    if actuator_states is None:
        actuator_states = {}
    if spin_phases is None:
        spin_phases = {}
    ss = 2 if engine_cvars["r_hd_supersample"] else 1
    base_size = 210
    surf = pygame.Surface((base_size * ss, base_size * ss), pygame.SRCALPHA)
    cx, cy = (base_size * ss) // 2, (base_size * ss) // 2
    shape = cfg.get("shape", "square")
    font_m = pygame.font.SysFont("segoeui", 11 * ss, bold=True)

    for act in cfg.get("actuators", []):
        ax = cx + int(act["x"] * ss)
        ay = cy + int(act["y"] * ss)
        st = actuator_states.get(act["id"], 0)
        spread = (8 if st > 0 else 18) * ss
        arm_len = (26 if st >= 0 else 18) * ss
        col_act = C_GREEN if st > 0 else C_BLUE
        pygame.draw.rect(surf, (55, 68, 86), (ax - 8 * ss, ay - 14 * ss, 14 * ss, 28 * ss), border_radius=3 * ss)
        pygame.draw.line(surf, col_act, (ax, ay - spread), (ax + arm_len, ay - spread + (4 * ss if st > 0 else 0)), 4 * ss)
        pygame.draw.line(surf, col_act, (ax, ay + spread), (ax + arm_len, ay + spread - (4 * ss if st > 0 else 0)), 4 * ss)
        lbl_a = font_m.render(f"A{act['id']}", True, C_GOLD)
        surf.blit(lbl_a, lbl_a.get_rect(center=(ax - 2 * ss, ay)))

    if shape == "square":
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), 2 * ss, border_radius=12 * ss)
        pygame.draw.rect(surf, C_GREEN, (cx + 35 * ss, cy - 11 * ss, 10 * ss, 22 * ss), border_radius=3 * ss)
    elif shape == "circle":
        pygame.draw.circle(surf, (195, 218, 240, 235), (cx, cy), 56 * ss)
        pygame.draw.circle(surf, (95, 125, 155), (cx, cy), 56 * ss, 2 * ss)
        pygame.draw.polygon(surf, C_GREEN, [(cx + 50 * ss, cy), (cx + 35 * ss, cy - 9 * ss), (cx + 35 * ss, cy + 9 * ss)])
    else:
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), 2 * ss, border_radius=12 * ss)
        pygame.draw.polygon(surf, C_GREEN, [(cx + 58 * ss, cy), (cx + 43 * ss, cy - 9 * ss), (cx + 43 * ss, cy + 9 * ss)])

    pygame.draw.rect(surf, (45, 55, 68), (cx - 18 * ss, cy - 14 * ss, 30 * ss, 28 * ss), border_radius=4 * ss)
    pygame.draw.circle(surf, C_GREEN, (cx - 8 * ss, cy - 6 * ss), 3 * ss)

    for m in cfg.get("motors", []):
        w_surf = make_dynamic_wheel_surface(m["x"], m["y"], m.get("wheel", "omni"), spin_phases.get(m["id"], 0.0), ss=ss)
        ang = m.get("angle", 0)
        if ang != 0:
            w_surf = pygame.transform.rotate(w_surf, -ang)
        m_rect = w_surf.get_rect(center=(cx + m["x"] * ss, cy + m["y"] * ss))
        surf.blit(w_surf, m_rect)
        pygame.draw.circle(surf, (20, 25, 35), m_rect.center, 11 * ss)
        pygame.draw.circle(surf, C_GOLD if m.get("wheel") == "omni" else C_CYAN, m_rect.center, 11 * ss, max(1, ss))
        num_txt = font_m.render(f"M{m['id']}", True, (255, 255, 255))
        surf.blit(num_txt, num_txt.get_rect(center=m_rect.center))

    final_w = max(1, int(base_size * scale))
    final_h = max(1, int(base_size * scale))
    return pygame.transform.smoothscale(surf, (final_w, final_h)) if (engine_cvars["r_antialiasing"] or ss > 1) else pygame.transform.scale(surf, (final_w, final_h))


# =========================================================================
# 10. UI-ХЕЛПЕРЫ (ТОНКИЕ РАМКИ, ПОЛУПРОЗРАЧНЫЙ БЕЛЫЙ БЛИК, ПРЕВЬЮ)
# =========================================================================
MOTOR_SNAP_SLOTS = [
    (-36, -44), (0, -46), (36, -44),
    (-36, 44),  (0, 46),  (36, 44),
    (-36, -36), (36, -36), (-36, 36), (36, 36),
    (-48, 0),   (48, 0),
]


def snap_to_motor_slot(raw_x, raw_y, snap_radius=18):
    best_slot = None
    best_dist = snap_radius
    for sx, sy in MOTOR_SNAP_SLOTS:
        d = math.hypot(raw_x - sx, raw_y - sy)
        if d <= best_dist:
            best_dist = d
            best_slot = (sx, sy)
    return best_slot if best_slot is not None else (round(raw_x / 6) * 6, round(raw_y / 6) * 6)


def find_safe_spawn_position(field_objs, preferred_pos=(CANVAS_W // 2, CANVAS_H // 2)):
    cx, cy = preferred_pos
    for radius in range(0, 560, 20):
        steps = 1 if radius == 0 else max(8, int(2 * math.pi * radius / 20))
        for s in range(steps):
            ang = 2.0 * math.pi * s / steps
            tx = int(cx + math.cos(ang) * radius)
            ty = int(cy + math.sin(ang) * radius)
            if not (65 <= tx <= CANVAS_W - 65 and 65 <= ty <= CANVAS_H - 65):
                continue
            test_rect = pygame.Rect(0, 0, 96, 96)
            test_rect.center = (tx, ty)
            if not any(test_rect.colliderect(o["rect"]) for o in field_objs if o["type"] != "zone"):
                return pygame.math.Vector2(tx, ty)
    return pygame.math.Vector2(80, 80)


def draw_rounded_card(surface, rect, bg_col, border_col=None, radius=8, border_w=1):
    pygame.draw.rect(surface, bg_col, rect, border_radius=radius)
    if border_col:
        # Уменьшенные аккуратные рамки (1px)
        pygame.draw.rect(surface, border_col, rect, 1, border_radius=radius)


def draw_neon_glow(surface, rect, glow_col, ticks_ms, radius=10):
    """Тонкое и аккуратное свечение без жирной зелёной обводки."""
    if not engine_cvars.get("r_neon_glow", True):
        return
    pulse = 0.65 + 0.35 * (math.sin(ticks_ms * 0.005) * 0.5 + 0.5)
    g_rect = rect.inflate(4, 4)
    g_surf = pygame.Surface((g_rect.w, g_rect.h), pygame.SRCALPHA)
    alpha = int(34 * pulse)
    pygame.draw.rect(g_surf, (*glow_col, alpha), (0, 0, g_rect.w, g_rect.h), border_radius=radius + 1)
    surface.blit(g_surf, g_rect.topleft, special_flags=pygame.BLEND_RGBA_ADD)


def draw_foil_shimmer(surface, rect, ticks_ms, alpha=None, speed=None):
    """Полупрозрачный эффект бегающего белого блика, не перекрывающий текст."""
    if not engine_cvars.get("ui_shimmer_enabled", True):
        return
    if alpha is None:
        alpha = int(engine_cvars.get("r_shimmer_alpha", 26))
    if speed is None:
        speed = float(engine_cvars.get("r_shimmer_speed", 0.42))
    shim_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    sx = ((ticks_ms * speed) % (rect.width + 240)) - 120
    pygame.draw.polygon(
        shim_surf,
        (255, 255, 255, alpha),
        [(sx, 0), (sx + 44, 0), (sx + 10, rect.height), (sx - 34, rect.height)],
    )
    surface.blit(shim_surf, rect.topleft, special_flags=pygame.BLEND_RGBA_ADD)


def draw_shimmer_button(surface, rect, text, font, base_rgb, glow_rgb, ticks_ms, text_color=(255, 255, 255), border_col=None):
    pulse = math.sin(ticks_ms * 0.006) * 0.5 + 0.5
    cur_col = tuple(min(255, int(base_rgb[i] + (glow_rgb[i] - base_rgb[i]) * pulse * 0.35)) for i in range(3))
    pygame.draw.rect(surface, cur_col, rect, border_radius=7)
    draw_foil_shimmer(surface, rect, ticks_ms, alpha=28)
    pygame.draw.rect(surface, border_col if border_col else glow_rgb, rect, 1, border_radius=7)
    txt_s = font.render(text, True, text_color)
    surface.blit(txt_s, txt_s.get_rect(center=rect.center))


def draw_tinkercad_grid(surface, rect):
    pygame.draw.rect(surface, (238, 243, 248), rect, border_radius=8)
    for gx in range(rect.left, rect.right, 20):
        col = (195, 215, 235) if (gx - rect.left) % 100 == 0 else (220, 230, 240)
        pygame.draw.line(surface, col, (gx, rect.top), (gx, rect.bottom), 1)
    for gy in range(rect.top, rect.bottom, 20):
        col = (195, 215, 235) if (gy - rect.top) % 100 == 0 else (220, 230, 240)
        pygame.draw.line(surface, col, (rect.left, gy), (rect.right, gy), 1)
    pygame.draw.rect(surface, (140, 165, 190), rect, 1, border_radius=8)


workshop_preview_cache = {}


def invalidate_workshop_cache():
    workshop_preview_cache.clear()


def get_workshop_card_preview(sub_tab, idx, item, font_small, w=290, h=135):
    wheels_sig = "".join(m.get("wheel", "o")[0] for m in item.get("motors", []))
    key = (sub_tab, idx, item.get("name", ""), wheels_sig, len(item.get("objects", [])), len(item.get("buttons", [])), w, h)
    if key in workshop_preview_cache:
        return workshop_preview_cache[key]

    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((16, 21, 30))

    if sub_tab == "ROBOT":
        meshes = MeshFactory.build_rem_meshes(item)
        aurora_3d.render_showcase(surf, (w // 2, h // 2 + 4), meshes, 0.52, -0.62, zoom=1.15)
    elif sub_tab == "FIELD":
        fl_s = pygame.transform.smoothscale(level_gfx.get_floor(item.get("floor_mat", "metal")), (w, h))
        surf.blit(fl_s, (0, 0))
        sx, sy = w / CANVAS_W, h / CANVAS_H
        for obj in item.get("objects", []):
            r = pygame.Rect(int(obj["x"] * sx), int(obj["y"] * sy), max(3, int(obj["w"] * sx)), max(3, int(obj["h"] * sy)))
            if obj["type"] == "zone":
                pygame.draw.rect(surf, C_GREEN, r, 1)
            elif obj.get("shape") == "circle" or obj["type"] == "barrel":
                mat_c = MATERIALS.get(obj.get("mat", "barrel"), MATERIALS["barrel"]).albedo
                pygame.draw.ellipse(surf, mat_c, r)
            else:
                mat_c = MATERIALS.get(obj.get("mat", "brick"), MATERIALS["brick"]).albedo
                pygame.draw.rect(surf, mat_c, r)
    elif sub_tab == "REMOTE":
        pad_r = pygame.Rect(w // 2 - 115, h // 2 - 56, 230, 112)
        pygame.draw.rect(surf, (30, 38, 50), pad_r, border_radius=10)
        pygame.draw.rect(surf, C_BLUE, pad_r, 1, border_radius=10)
        for b in item.get("buttons", [])[:12]:
            bx = pad_r.x + int(b["x"] * 0.62)
            by = pad_r.y + int(b["y"] * 0.64)
            br = pygame.Rect(bx - 10, by - 10, 20, 20)
            col_b = C_GREEN_DARK if b.get("target") == "actuator" else (55, 68, 88)
            pygame.draw.rect(surf, col_b, br, border_radius=4)
            lbl = font_small.render(str(b.get("label", "?"))[:2], True, C_TEXT)
            surf.blit(lbl, lbl.get_rect(center=br.center))

    grad = pygame.Surface((w, 54), pygame.SRCALPHA)
    for gy in range(54):
        a = int(235 * (gy / 54.0))
        pygame.draw.line(grad, (10, 13, 18, a), (0, gy), (w, gy))
    surf.blit(grad, (0, h - 54))

    workshop_preview_cache[key] = surf
    return surf


# =========================================================================
# 11. ИНИЦИАЛИЗАЦИЯ ОКНА, ЗАСТАВКА И ГЛАВНЫЙ КОНТРОЛЛЕР
# =========================================================================
pygame.init()
pygame.font.init()

is_fullscreen = False
real_screen = pygame.display.set_mode((CANVAS_W, CANVAS_H), pygame.RESIZABLE)
canvas = pygame.Surface((CANVAS_W, CANVAS_H))
pygame.display.set_caption("REM Virtual Interface // CS2 Workshop & RigidBody Physics")

dev_console = DeveloperConsole()
demo_recorder = DemoRecorder()
particle_sys = SafeParticleSystem(count=320)
spectator_cam = SpectatorCamera()
robot_body = RobotPhysicsBody(saved_robots[active_robot_idx])


def get_letterbox_rect():
    rw, rh = real_screen.get_size()
    scale = min(rw / CANVAS_W, rh / CANVAS_H)
    nw, nh = int(CANVAS_W * scale), int(CANVAS_H * scale)
    return pygame.Rect((rw - nw) // 2, (rh - nh) // 2, nw, nh), scale


def to_canvas_pos(real_pos):
    lb, scale = get_letterbox_rect()
    if scale <= 0:
        return (0, 0)
    cx = int((real_pos[0] - lb.x) / scale)
    cy = int((real_pos[1] - lb.y) / scale)
    return (max(0, min(CANVAS_W - 1, cx)), max(0, min(CANVAS_H - 1, cy)))


def toggle_fullscreen():
    global is_fullscreen, real_screen
    is_fullscreen = not is_fullscreen
    if is_fullscreen:
        real_screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        real_screen = pygame.display.set_mode((CANVAS_W, CANVAS_H), pygame.RESIZABLE)


def present_canvas():
    real_screen.fill((0, 0, 0))
    lb, _ = get_letterbox_rect()
    scaled = pygame.transform.smoothscale(canvas, (lb.w, lb.h))
    real_screen.blit(scaled, lb.topleft)
    pygame.display.flip()


def play_intro():
    c_intro = pygame.time.Clock()
    f_team = pygame.font.SysFont("segoeui", 64, bold=True)
    f_sub = pygame.font.SysFont("segoeui", 20, bold=True)

    total_ms = 950
    t0 = pygame.time.get_ticks()

    while True:
        el = pygame.time.get_ticks() - t0
        if el >= total_ms:
            break

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        canvas.fill(C_BG_DARK)
        alpha = int(255 * min(1.0, el / 280.0))
        title_s = f_team.render("TEAM BB", True, C_GREEN)
        sub_s = f_sub.render("ROBOT EMULATOR MODIFICATED", True, C_TEXT_DIM)
        title_s.set_alpha(alpha)
        sub_s.set_alpha(alpha)
        canvas.blit(title_s, title_s.get_rect(center=(CANVAS_W // 2, CANVAS_H // 2 - 20)))
        canvas.blit(sub_s, sub_s.get_rect(center=(CANVAS_W // 2, CANVAS_H // 2 + 30)))
        present_canvas()
        c_intro.tick(60)


play_intro()

SerialObj = None
if HAS_SERIAL and engine_cvars.get("cl_serial_enabled", True):
    for p in serial.tools.list_ports.comports():
        desc = (p.description or "").lower()
        if any(k in desc for k in ("arduino", "ch340", "ch341", "usb-serial", "usb")):
            try:
                SerialObj = serial.Serial(p.device, baudrate=int(engine_cvars.get("cl_serial_baud", 9600)), timeout=0.1)
                break
            except Exception:
                SerialObj = None

clock = pygame.time.Clock()
font_title = pygame.font.SysFont("segoeui", 22, bold=True)
font_card  = pygame.font.SysFont("segoeui", 16, bold=True)
font_btn   = pygame.font.SysFont("segoeui", 26, bold=True)
font_hud   = pygame.font.SysFont("segoeui", 14, bold=True)
font_small = pygame.font.SysFont("segoeui", 12, bold=True)

programm_run = True
game_state = "MENU"        # MENU | LOADING | GAME | PLAYBACK
top_tab = "WORKSHOP"       # HOME | WORKSHOP | DEMOS | SETTINGS
editor_mode = None         # None | EDIT_ROBOT | EDIT_FIELD | EDIT_REMOTE
workshop_subtab = "ROBOT"  # ROBOT | FIELD | REMOTE
workshop_filter = "ALL"    # ALL | FAV | RECENT
workshop_search = ""
search_active = False
workshop_page = 0
last_card_click = (-1, 0)
card_flash_idx = (-1, 0)

rot3d_x = 0.52
rot3d_y = -0.65
is_dragging_3d = False
last_mouse_3d = (0, 0)

draft_robot = copy.deepcopy(saved_robots[0])
editing_robot_idx = 0
selected_draft_motor = None
drag_motor_idx = None
selected_draft_act = None
drag_act_idx = None

draft_remote = copy.deepcopy(saved_remotes[0])
editing_remote_idx = 0
selected_remote_btn = None
drag_remote_btn = None
waiting_key_bind = False

draft_field = copy.deepcopy(saved_fields[0])
editing_field_idx = 0
selected_field_obj = None
drag_field_obj = None

demos_list = list_saved_demos()
playback_demo = None
playback_frames_buffer = []
playback_start_ticks = 0
next_state_after_load = "GAME"

toast_text = ""
toast_timer = 0
load_start_ticks = 0
LOADING_DURATION_MS = 1350

live_field_objects = []
actuator_states = {}
grabbed_box_obj = None

current_gear = "2"
esc_press = 0
last_key_time = 0
mouse_was_pressed = False


def get_current_base_speed():
    base = float(engine_cvars.get("phys_base_speed", 185.0)) * float(engine_cvars.get("sv_maxspeed", 1.0))
    ratio_key = f"phys_gear{current_gear}_ratio"
    return base * float(engine_cvars.get(ratio_key, 0.78))


def show_toast(msg):
    global toast_text, toast_timer
    toast_text = msg
    toast_timer = pygame.time.get_ticks()


def exit_playback_safely():
    global game_state, playback_demo, playback_frames_buffer
    playback_frames_buffer.clear()
    playback_demo = None
    game_state = "MENU"


def respawn_robot_safely():
    global grabbed_box_obj
    grabbed_box_obj = None
    robot_body.cfg = saved_robots[active_robot_idx]
    sp = find_safe_spawn_position(live_field_objects, (CANVAS_W // 2, CANVAS_H // 2))
    robot_body.reset(sp)


def ctx_reload_configs():
    global saved_robots, saved_remotes, saved_fields, active_robot_idx, active_remote_idx, active_field_idx
    saved_robots, saved_remotes, saved_fields = load_all_configs()
    active_robot_idx = min(active_robot_idx, len(saved_robots) - 1)
    active_remote_idx = min(active_remote_idx, len(saved_remotes) - 1)
    active_field_idx = min(active_field_idx, len(saved_fields) - 1)
    invalidate_workshop_cache()


def ctx_reset_defaults():
    global saved_robots, saved_remotes, saved_fields, active_robot_idx, active_remote_idx, active_field_idx
    saved_robots = copy.deepcopy(DEFAULT_DATA["robots"])
    saved_remotes = copy.deepcopy(DEFAULT_DATA["remotes"])
    saved_fields = copy.deepcopy(DEFAULT_DATA["fields"])
    active_robot_idx = 0
    active_remote_idx = 0
    active_field_idx = 0
    save_all_configs()
    invalidate_workshop_cache()


def ctx_select_config(kind, idx, silent=False):
    global active_robot_idx, active_field_idx, active_remote_idx
    if kind == "robot" and 0 <= idx < len(saved_robots):
        active_robot_idx = idx
        if not silent:
            dev_console.log(f"Выбран робот [{idx}]: {saved_robots[idx]['name']}", "OK", cmd_equiv=f"cfg_select robot {idx}")
    elif kind == "field" and 0 <= idx < len(saved_fields):
        active_field_idx = idx
        if not silent:
            dev_console.log(f"Выбрано поле [{idx}]: {saved_fields[idx]['name']}", "OK", cmd_equiv=f"cfg_select field {idx}")
    elif kind == "remote" and 0 <= idx < len(saved_remotes):
        active_remote_idx = idx
        if not silent:
            dev_console.log(f"Выбран пульт [{idx}]: {saved_remotes[idx]['name']}", "OK", cmd_equiv=f"cfg_select remote {idx}")


def ctx_demo_rec_toggle():
    global demos_list
    if not demo_recorder.is_recording:
        r_cfg = saved_robots[active_robot_idx]
        f_cfg = saved_fields[active_field_idx]
        demo_recorder.start(active_robot_idx, active_remote_idx, active_field_idx, r_cfg["name"], f_cfg["name"])
        dev_console.log("Запись демки начата.", "OK", cmd_equiv="demo_start")
    else:
        nm = demo_recorder.stop_and_save()
        demos_list = list_saved_demos()
        dev_console.log(f"Запись остановлена. Сохранено: {nm}.txt", "OK", cmd_equiv="demo_stop")


def ctx_demo_play(filename):
    global playback_demo, playback_frames_buffer, active_robot_idx, active_field_idx, active_remote_idx
    global next_state_after_load, game_state, load_start_ticks
    clean = filename.replace(".txt", "").replace(".json", "")
    found = None
    for d in list_saved_demos():
        if d["name"] == clean or d.get("txt_file") == filename:
            found = d
            break
    if not found:
        dev_console.log(f"Демка '{filename}' не найдена.", "ERR")
        return
    playback_demo = found
    playback_frames_buffer = copy.deepcopy(found.get("frames", []))
    active_robot_idx = min(len(saved_robots) - 1, max(0, found.get("robot_idx", 0)))
    active_field_idx = min(len(saved_fields) - 1, max(0, found.get("field_idx", 0)))
    active_remote_idx = min(len(saved_remotes) - 1, max(0, found.get("remote_idx", 0)))
    next_state_after_load = "PLAYBACK"
    game_state = "LOADING"
    load_start_ticks = pygame.time.get_ticks()
    dev_console.log(f"Запуск воспроизведения демки: {found['name']}", "OK", cmd_equiv=f"demo_play {found['name']}")


def ctx_demo_stop():
    if game_state == "PLAYBACK":
        exit_playback_safely()
        dev_console.log("Воспроизведение демки остановлено.", "OK")


def ctx_open_workshop():
    global game_state, top_tab, editor_mode
    game_state = "MENU"
    top_tab = "WORKSHOP"
    editor_mode = None


def ctx_set_ui_tab(t_name):
    global game_state, top_tab, editor_mode
    if t_name in ("HOME", "WORKSHOP", "DEMOS", "SETTINGS"):
        game_state = "MENU"
        top_tab = t_name
        editor_mode = None


def ctx_start_sim():
    global next_state_after_load, game_state, load_start_ticks
    next_state_after_load = "GAME"
    game_state = "LOADING"
    load_start_ticks = pygame.time.get_ticks()


def ctx_set_gear(g):
    global current_gear
    if g in ("1", "2", "3"):
        current_gear = g


# =========================================================================
# 12. ГЛАВНЫЙ ИГРОВОЙ ЦИКЛ
# =========================================================================
while programm_run:
    dt = clock.tick(engine_cvars["fps_max"]) / 1000.0
    dt_safe = (min(0.05, dt) if dt > 0 else 0.016) * float(engine_cvars.get("sv_timescale", 1.0))
    if engine_cvars.get("sv_pause", False):
        dt_safe = 0.0
    ticks = pygame.time.get_ticks()

    mouse_pos = to_canvas_pos(pygame.mouse.get_pos())
    mouse_state = pygame.mouse.get_pressed()
    mouse_left = mouse_state[0]
    mouse_clicked = mouse_left and not mouse_was_pressed
    mouse_was_pressed = mouse_left
    window_active = pygame.key.get_focused()
    keys_pressed = pygame.key.get_pressed()

    target_robot_for_console = draft_robot if editor_mode == "EDIT_ROBOT" else saved_robots[active_robot_idx]
    target_remote_for_console = draft_remote if editor_mode == "EDIT_REMOTE" else saved_remotes[active_remote_idx]
    ctx = {
        "respawn": respawn_robot_safely,
        "robot": target_robot_for_console,
        "remote": target_remote_for_console,
        "invalidate_cache": invalidate_workshop_cache,
        "reload_configs": ctx_reload_configs,
        "reset_defaults": ctx_reset_defaults,
        "select_config": ctx_select_config,
        "demo_rec_toggle": ctx_demo_rec_toggle,
        "demo_play": ctx_demo_play,
        "demo_stop": ctx_demo_stop,
        "open_workshop": ctx_open_workshop,
        "set_ui_tab": ctx_set_ui_tab,
        "start_sim": ctx_start_sim,
        "set_gear": ctx_set_gear,
        "toggle_fullscreen": toggle_fullscreen,
        "quit": lambda: globals().__setitem__("programm_run", False),
    }
    dev_console.process_queued_commands(ctx)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            if demo_recorder.is_recording:
                demo_recorder.stop_and_save()
            programm_run = False
            continue
        if event.type == pygame.VIDEORESIZE and not is_fullscreen:
            real_screen = pygame.display.set_mode((max(640, event.w), max(360, event.h)), pygame.RESIZABLE)
            continue
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            toggle_fullscreen()
            continue
        if dev_console.handle_event(event, ctx):
            continue
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if drag_motor_idx is not None and 0 <= drag_motor_idx < len(draft_robot["motors"]):
                dm = draft_robot["motors"][drag_motor_idx]
                dev_console.log(f"Передвинут мотор M{dm['id']} -> ({dm['x']}, {dm['y']})", "OK", cmd_equiv=f"motor_pos {dm['id']} {dm['x']} {dm['y']}")
            drag_motor_idx = None
            drag_act_idx = None
            drag_remote_btn = None
            drag_field_obj = None
            is_dragging_3d = False
        elif event.type == pygame.KEYDOWN:
            if search_active and game_state == "MENU" and top_tab == "WORKSHOP" and editor_mode is None:
                if event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                    search_active = False
                elif event.key == pygame.K_BACKSPACE:
                    workshop_search = workshop_search[:-1]
                    workshop_page = 0
                elif event.unicode and event.unicode.isprintable():
                    workshop_search += event.unicode
                    workshop_page = 0
                continue

            if waiting_key_bind and selected_remote_btn is not None:
                if 0 <= selected_remote_btn < len(draft_remote["buttons"]):
                    key_name = pygame.key.name(event.key)
                    if key_name:
                        sb_bind = draft_remote["buttons"][selected_remote_btn]
                        sb_bind["key"] = key_name
                        sb_bind["label"] = key_name.upper()[:4]
                        tgt_desc = f"мотору M{sb_bind['motor_id']}" if sb_bind.get("target", "motor") == "motor" else f"актуатору A{sb_bind['motor_id']}"
                        sgn_desc = "+" if sb_bind.get("dir", 1) > 0 else "-"
                        dev_console.log(
                            f"Кнопка {sb_bind['label']} привязана к {tgt_desc} ({sgn_desc}).",
                            "OK",
                            cmd_equiv=f"bind {key_name} motor{sb_bind['motor_id']}{sgn_desc}",
                        )
                waiting_key_bind = False
            elif event.key == pygame.K_h and game_state == "GAME" and engine_cvars["r_mode_3d"]:
                spectator_cam.toggle(robot_body.pos, robot_body.angle)
                dev_console.log(f"Spectator Cam (бинд H): {'ON' if spectator_cam.active else 'OFF'}", "SYS")
            elif event.key == pygame.K_ESCAPE:
                if game_state == "PLAYBACK":
                    exit_playback_safely()
                elif game_state == "GAME":
                    if demo_recorder.is_recording:
                        demo_recorder.stop_and_save()
                        demos_list = list_saved_demos()
                    spectator_cam.active = False
                    game_state = "MENU"
                elif editor_mode is not None:
                    editor_mode = None
                else:
                    now = pygame.time.get_ticks()
                    if now - last_key_time < 500:
                        esc_press += 1
                        if esc_press >= 2:
                            programm_run = False
                    else:
                        esc_press = 1
                    last_key_time = now
            else:
                k_pressed_name = pygame.key.name(event.key).lower()
                if k_pressed_name in dev_console.custom_binds:
                    dev_console.execute(dev_console.custom_binds[k_pressed_name], ctx)

    # =====================================================================
    # СОСТОЯНИЕ: МЕНЮ В СТИЛЕ CS2 WORKSHOP
    # =====================================================================
    if game_state == "MENU":
        canvas.fill(C_BG_DARK)
        particle_sys.update_and_draw_bg(canvas, pygame.Rect(0, 0, CANVAS_W, CANVAS_H), dt_safe)
        can_interact = not dev_console.is_open

        top_h = 56
        pygame.draw.rect(canvas, C_SIDEBAR, (0, 0, CANVAS_W, top_h))
        pygame.draw.line(canvas, C_BORDER, (0, top_h), (CANVAS_W, top_h), 1)

        canvas.blit(font_title.render("REM // WORKSHOP", True, C_GREEN), (20, 14))

        top_items = [
            ("HOME", "ГЛАВНАЯ"),
            ("WORKSHOP", "КОНФИГУРАТОР"),
            ("DEMOS", "ДЕМКИ"),
            ("SETTINGS", "НАСТРОЙКИ"),
        ]
        for t_i, (tid, tname) in enumerate(top_items):
            tr = pygame.Rect(245 + t_i * 185, 8, 172, 40)
            is_t_act = (top_tab == tid)
            if is_t_act:
                draw_rounded_card(canvas, tr, C_PANEL_LIGHT, C_GREEN, radius=6)
                draw_foil_shimmer(canvas, tr, ticks)
                pygame.draw.rect(canvas, C_GREEN, (tr.x + 12, tr.bottom - 2, tr.w - 24, 2))
            elif tr.collidepoint(mouse_pos):
                draw_rounded_card(canvas, tr, C_PANEL, C_BORDER, radius=6)
            ts_surf = font_card.render(tname, True, C_GREEN_GLOW if is_t_act else C_TEXT_DIM)
            canvas.blit(ts_surf, ts_surf.get_rect(center=tr.center))
            if tr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                top_tab = tid
                editor_mode = None
                search_active = False
                dev_console.log(f"Открыт пункт меню: {tname}", "SYS", cmd_equiv=f"ui_tab {tid}")
                if tid == "DEMOS":
                    demos_list = list_saved_demos()

        btn_hdr_con = pygame.Rect(CANVAS_W - 210, 10, 190, 36)
        draw_rounded_card(canvas, btn_hdr_con, C_PANEL_LIGHT, C_GREEN, radius=6)
        t_con = font_small.render("CS2 DEV CONSOLE (OKNO)", True, C_GREEN_GLOW)
        canvas.blit(t_con, t_con.get_rect(center=btn_hdr_con.center))
        if btn_hdr_con.collidepoint(mouse_pos) and mouse_clicked and can_interact:
            dev_console.start_tk_console()

        # --- РЕДАКТОР РОБОТА (КОЛЁСА OMNI/РЕЗИНА + ВЕС КАЖДОГО КОМПОНЕНТА) ---
        if editor_mode == "EDIT_ROBOT":
            work_x = 24
            btn_back = pygame.Rect(work_x, 70, 175, 36)
            draw_rounded_card(canvas, btn_back, C_PANEL_LIGHT, C_BLUE, radius=6)
            canvas.blit(font_hud.render("<- В Workshop", True, C_CYAN), (btn_back.x + 34, btn_back.y + 9))
            if btn_back.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                editor_mode = None

            tot_m = float(draft_robot.get("chassis_mass", 2.4)) + sum(float(m.get("mass", 0.55)) + (0.15 if m.get("wheel") == "rubber" else 0.10) for m in draft_robot.get("motors", [])) + sum(float(a.get("mass", 0.70)) for a in draft_robot.get("actuators", []))
            canvas.blit(font_title.render(f"РЕДАКТОР РОБОТА: {draft_robot['name']}  |  ОБЩИЙ ВЕС: {tot_m:.2f} КГ", True, C_TEXT), (work_x + 195, 72))
            left_panel = pygame.Rect(work_x, 118, 270, 580)
            draw_rounded_card(canvas, left_panel, C_PANEL, C_BORDER, radius=8)

            btn_add_motor = pygame.Rect(work_x + 16, 134, 238, 36)
            draw_rounded_card(canvas, btn_add_motor, C_BLUE_DARK, C_BLUE, radius=6)
            canvas.blit(font_card.render("+ Добавить мотор", True, C_TEXT), (work_x + 54, 142))
            if btn_add_motor.collidepoint(mouse_pos) and mouse_clicked and can_interact and len(draft_robot["motors"]) < 8:
                used = {m["id"] for m in draft_robot["motors"]}
                new_id = next(i for i in range(1, 99) if i not in used)
                slot_x, slot_y = MOTOR_SNAP_SLOTS[(new_id - 1) % len(MOTOR_SNAP_SLOTS)] if engine_cvars["snap_slots"] else (0, 0)
                draft_robot["motors"].append({"id": new_id, "x": slot_x, "y": slot_y, "wheel": "rubber", "angle": 0, "mass": 0.55})
                selected_draft_motor = len(draft_robot["motors"]) - 1
                selected_draft_act = None
                dev_console.log(f"Мотор M{new_id} добавлен ({slot_x}, {slot_y}).", "OK", cmd_equiv=f"motor_add {new_id} {slot_x} {slot_y} 0 rubber 0.55")

            btn_add_act = pygame.Rect(work_x + 16, 178, 238, 36)
            draw_rounded_card(canvas, btn_add_act, C_GREEN_DARK, C_GREEN, radius=6)
            canvas.blit(font_card.render("+ Актуатор (Захват)", True, C_TEXT), (work_x + 44, 186))
            if btn_add_act.collidepoint(mouse_pos) and mouse_clicked and can_interact and len(draft_robot.get("actuators", [])) < 4:
                draft_robot.setdefault("actuators", [])
                used_a = {a["id"] for a in draft_robot["actuators"]}
                new_aid = next(i for i in range(1, 10) if i not in used_a)
                draft_robot["actuators"].append({"id": new_aid, "x": 62, "y": 0, "kind": "claw", "name": f"Захват A{new_aid}", "mass": 0.70})
                selected_draft_act = len(draft_robot["actuators"]) - 1
                selected_draft_motor = None
                dev_console.log(f"Актуатор A{new_aid} добавлен.", "OK", cmd_equiv=f"actuator_add {new_aid} 62 0 0.70")

            # Настройка веса платформы
            ch_m = float(draft_robot.get("chassis_mass", 2.4))
            canvas.blit(font_hud.render(f"Вес платформы: {ch_m:.2f} кг", True, C_TEXT_DIM), (work_x + 16, 224))
            b_ch_minus = pygame.Rect(work_x + 16, 246, 114, 28)
            b_ch_plus  = pygame.Rect(work_x + 140, 246, 114, 28)
            draw_rounded_card(canvas, b_ch_minus, C_PANEL_LIGHT, C_BORDER, radius=5)
            draw_rounded_card(canvas, b_ch_plus, C_PANEL_LIGHT, C_BORDER, radius=5)
            canvas.blit(font_small.render("-0.2 кг шасси", True, C_TEXT), font_small.render("-0.2 кг шасси", True, C_TEXT).get_rect(center=b_ch_minus.center))
            canvas.blit(font_small.render("+0.2 кг шасси", True, C_TEXT), font_small.render("+0.2 кг шасси", True, C_TEXT).get_rect(center=b_ch_plus.center))
            if b_ch_minus.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_robot["chassis_mass"] = round(max(0.6, ch_m - 0.2), 2)
                dev_console.log(f"Вес платформы: {draft_robot['chassis_mass']} кг", "OK", cmd_equiv=f"chassis_mass {draft_robot['chassis_mass']}")
            elif b_ch_plus.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_robot["chassis_mass"] = round(min(15.0, ch_m + 0.2), 2)
                dev_console.log(f"Вес платформы: {draft_robot['chassis_mass']} кг", "OK", cmd_equiv=f"chassis_mass {draft_robot['chassis_mass']}")

            if selected_draft_motor is not None and 0 <= selected_draft_motor < len(draft_robot["motors"]):
                cur_m = draft_robot["motors"][selected_draft_motor]
                w_cur = cur_m.get("wheel", "omni")
                m_kg = float(cur_m.get("mass", 0.55))
                canvas.blit(font_card.render(f"Мотор M{cur_m['id']} ({cur_m['x']}, {cur_m['y']})", True, C_GOLD), (work_x + 16, 288))

                # Переключатель типа колеса: Обычная резина / Омни 45°
                btn_wtype = pygame.Rect(work_x + 16, 316, 238, 36)
                draw_rounded_card(canvas, btn_wtype, C_PANEL_LIGHT, C_CYAN if w_cur == "rubber" else C_GOLD, radius=6)
                w_lbl = "Колесо: Обычная резина" if w_cur == "rubber" else "Колесо: Омни (ролики 45°)"
                canvas.blit(font_hud.render(w_lbl, True, C_CYAN if w_cur == "rubber" else C_GOLD), font_hud.render(w_lbl, True, C_GOLD).get_rect(center=btn_wtype.center))
                if btn_wtype.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cur_m["wheel"] = "omni" if w_cur == "rubber" else "rubber"
                    dev_console.log(f"Тип колеса M{cur_m['id']}: {cur_m['wheel']}", "OK", cmd_equiv=f"motor_wheel {cur_m['id']} {cur_m['wheel']}")

                # Вес выбранного мотора
                canvas.blit(font_hud.render(f"Вес мотора M{cur_m['id']}: {m_kg:.2f} кг", True, C_TEXT_DIM), (work_x + 16, 360))
                b_mm_m = pygame.Rect(work_x + 16, 382, 114, 28)
                b_mm_p = pygame.Rect(work_x + 140, 382, 114, 28)
                draw_rounded_card(canvas, b_mm_m, C_PANEL_LIGHT, C_BORDER, radius=5)
                draw_rounded_card(canvas, b_mm_p, C_PANEL_LIGHT, C_BORDER, radius=5)
                canvas.blit(font_small.render("-0.1 кг", True, C_TEXT), font_small.render("-0.1 кг", True, C_TEXT).get_rect(center=b_mm_m.center))
                canvas.blit(font_small.render("+0.1 кг", True, C_TEXT), font_small.render("+0.1 кг", True, C_TEXT).get_rect(center=b_mm_p.center))
                if b_mm_m.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cur_m["mass"] = round(max(0.1, m_kg - 0.1), 2)
                    dev_console.log(f"Вес M{cur_m['id']}: {cur_m['mass']} кг", "OK", cmd_equiv=f"motor_mass {cur_m['id']} {cur_m['mass']}")
                elif b_mm_p.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cur_m["mass"] = round(min(5.0, m_kg + 0.1), 2)
                    dev_console.log(f"Вес M{cur_m['id']}: {cur_m['mass']} кг", "OK", cmd_equiv=f"motor_mass {cur_m['id']} {cur_m['mass']}")

                btn_ang = pygame.Rect(work_x + 16, 420, 238, 36)
                draw_rounded_card(canvas, btn_ang, C_PANEL_LIGHT, C_BLUE, radius=6)
                canvas.blit(font_hud.render(f"Угол оси: {cur_m.get('angle', 0)}° (клик)", True, C_TEXT), (work_x + 38, 429))
                if btn_ang.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    angles_cycle = [0, 45, 90, -45]
                    cur_a = cur_m.get("angle", 0)
                    next_idx = (angles_cycle.index(cur_a) + 1) % len(angles_cycle) if cur_a in angles_cycle else 0
                    cur_m["angle"] = angles_cycle[next_idx]
                    dev_console.log(f"Угол мотора M{cur_m['id']}: {cur_m['angle']}°", "OK", cmd_equiv=f"motor_angle {cur_m['id']} {cur_m['angle']}")

                btn_del_m = pygame.Rect(work_x + 16, 466, 238, 34)
                draw_rounded_card(canvas, btn_del_m, C_RED_DARK, C_RED, radius=6)
                canvas.blit(font_hud.render("Удалить мотор", True, C_TEXT), (work_x + 68, 474))
                if btn_del_m.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    rem_id = cur_m["id"]
                    draft_robot["motors"].pop(selected_draft_motor)
                    selected_draft_motor = None
                    drag_motor_idx = None
                    dev_console.log(f"Мотор M{rem_id} удалён.", "OK", cmd_equiv=f"motor_del {rem_id}")

            elif selected_draft_act is not None and 0 <= selected_draft_act < len(draft_robot.get("actuators", [])):
                cur_a_obj = draft_robot["actuators"][selected_draft_act]
                a_kg = float(cur_a_obj.get("mass", 0.70))
                canvas.blit(font_card.render(f"Актуатор A{cur_a_obj['id']} ({a_kg:.2f} кг)", True, C_GREEN_GLOW), (work_x + 16, 288))
                b_am_m = pygame.Rect(work_x + 16, 318, 114, 28)
                b_am_p = pygame.Rect(work_x + 140, 318, 114, 28)
                draw_rounded_card(canvas, b_am_m, C_PANEL_LIGHT, C_BORDER, radius=5)
                draw_rounded_card(canvas, b_am_p, C_PANEL_LIGHT, C_BORDER, radius=5)
                canvas.blit(font_small.render("-0.1 кг", True, C_TEXT), font_small.render("-0.1 кг", True, C_TEXT).get_rect(center=b_am_m.center))
                canvas.blit(font_small.render("+0.1 кг", True, C_TEXT), font_small.render("+0.1 кг", True, C_TEXT).get_rect(center=b_am_p.center))
                if b_am_m.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cur_a_obj["mass"] = round(max(0.1, a_kg - 0.1), 2)
                elif b_am_p.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    cur_a_obj["mass"] = round(min(5.0, a_kg + 0.1), 2)

                btn_del_a = pygame.Rect(work_x + 16, 356, 238, 34)
                draw_rounded_card(canvas, btn_del_a, C_RED_DARK, C_RED, radius=6)
                canvas.blit(font_hud.render("Удалить актуатор", True, C_TEXT), (work_x + 58, 364))
                if btn_del_a.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    draft_robot["actuators"].pop(selected_draft_act)
                    selected_draft_act = None
                    drag_act_idx = None

            workplane = pygame.Rect(work_x + 288, 118, 670, 580)
            draw_tinkercad_grid(canvas, workplane)
            wp_center = workplane.center
            r_preview = render_robot_2d_surface(draft_robot, 2.0)
            canvas.blit(r_preview, r_preview.get_rect(center=wp_center))

            if engine_cvars["snap_slots"]:
                for sx, sy in MOTOR_SNAP_SLOTS:
                    pygame.draw.circle(canvas, C_BLUE, (wp_center[0] + int(sx * 2.0), wp_center[1] + int(sy * 2.0)), 5, 1)

            for idx_m, m in enumerate(draft_robot["motors"]):
                mx = wp_center[0] + int(m["x"] * 2.0)
                my = wp_center[1] + int(m["y"] * 2.0)
                m_box = pygame.Rect(mx - 28, my - 28, 56, 56)
                if selected_draft_motor == idx_m:
                    pygame.draw.rect(canvas, C_GREEN, m_box, 1, border_radius=6)
                if m_box.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    selected_draft_motor = idx_m
                    drag_motor_idx = idx_m
                    selected_draft_act = None

            for idx_a, act in enumerate(draft_robot.get("actuators", [])):
                ax = wp_center[0] + int(act["x"] * 2.0)
                ay = wp_center[1] + int(act["y"] * 2.0)
                a_box = pygame.Rect(ax - 24, ay - 24, 48, 48)
                if selected_draft_act == idx_a:
                    pygame.draw.rect(canvas, C_GOLD, a_box, 1, border_radius=6)
                if a_box.collidepoint(mouse_pos) and mouse_clicked and can_interact and drag_motor_idx is None:
                    selected_draft_act = idx_a
                    drag_act_idx = idx_a
                    selected_draft_motor = None

            if drag_motor_idx is not None and 0 <= drag_motor_idx < len(draft_robot["motors"]) and mouse_left and can_interact:
                raw_x = (mouse_pos[0] - wp_center[0]) / 2.0
                raw_y = (mouse_pos[1] - wp_center[1]) / 2.0
                sx, sy = snap_to_motor_slot(raw_x, raw_y) if engine_cvars["snap_slots"] else (round(raw_x / 6) * 6, round(raw_y / 6) * 6)
                draft_robot["motors"][drag_motor_idx]["x"] = sx
                draft_robot["motors"][drag_motor_idx]["y"] = sy

            if drag_act_idx is not None and 0 <= drag_act_idx < len(draft_robot.get("actuators", [])) and mouse_left and can_interact:
                draft_robot["actuators"][drag_act_idx]["x"] = max(-80, min(80, round(((mouse_pos[0] - wp_center[0]) / 2.0) / 6) * 6))
                draft_robot["actuators"][drag_act_idx]["y"] = max(-80, min(80, round(((mouse_pos[1] - wp_center[1]) / 2.0) / 6) * 6))

            right_panel = pygame.Rect(work_x + 976, 118, 256, 580)
            draw_rounded_card(canvas, right_panel, C_PANEL, C_BORDER, radius=8)
            canvas.blit(font_card.render("Форма платформы:", True, C_TEXT), (right_panel.x + 16, 134))
            for s_i, (s_code, s_lbl) in enumerate([("square", "Квадрат"), ("circle", "Круг"), ("rect", "Прямоуг.")]):
                s_card = pygame.Rect(right_panel.x + 16, 168 + s_i * 86, 224, 72)
                is_sh = (draft_robot["shape"] == s_code)
                draw_rounded_card(canvas, s_card, C_PANEL_LIGHT, C_GREEN if is_sh else C_BORDER, radius=8)
                canvas.blit(font_card.render(s_lbl, True, C_TEXT), (s_card.x + 16, s_card.y + 24))
                if s_card.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    draft_robot["shape"] = s_code
                    dev_console.log(f"Форма платформы: {s_code}", "OK", cmd_equiv=f"build shape {s_code}")

            btn_save_r = pygame.Rect(right_panel.x + 16, right_panel.bottom - 66, 224, 50)
            draw_shimmer_button(canvas, btn_save_r, "СОХРАНИТЬ СБОРКУ", font_card, C_GREEN_DARK, C_GREEN, ticks)
            if btn_save_r.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                if 0 <= editing_robot_idx < len(saved_robots):
                    saved_robots[editing_robot_idx] = copy.deepcopy(draft_robot)
                    active_robot_idx = editing_robot_idx
                else:
                    saved_robots.append(copy.deepcopy(draft_robot))
                    active_robot_idx = len(saved_robots) - 1
                invalidate_workshop_cache()
                save_all_configs()
                dev_console.log(f'Сборка "{draft_robot["name"]}" сохранена.', "OK", cmd_equiv="cfg_save")
                editor_mode = None
                show_toast("Робот сохранён в Workshop!")

        # --- РЕДАКТОР ПУЛЬТА (123456 / ЙЦУКЕН ПО КОЛИЧЕСТВУ МОТОРОВ) ---
        elif editor_mode == "EDIT_REMOTE":
            work_x = 24
            btn_back = pygame.Rect(work_x, 70, 175, 36)
            draw_rounded_card(canvas, btn_back, C_PANEL_LIGHT, C_BLUE, radius=6)
            canvas.blit(font_hud.render("<- В Workshop", True, C_CYAN), (btn_back.x + 34, btn_back.y + 9))
            if btn_back.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                editor_mode = None

            canvas.blit(font_title.render(f"РЕДАКТОР ПУЛЬТА (123456 / ЙЦУКЕН): {draft_remote['name']}", True, C_TEXT), (work_x + 195, 72))
            l_rem = pygame.Rect(work_x, 118, 260, 580)
            draw_rounded_card(canvas, l_rem, C_PANEL, C_BORDER, radius=8)

            canvas.blit(font_hud.render("Авто-раскладка под моторы:", True, C_GOLD), (l_rem.x + 14, 134))
            for idx_p, m_cnt in enumerate([2, 4, 6]):
                bp = pygame.Rect(l_rem.x + 14, 162 + idx_p * 42, 232, 34)
                draw_rounded_card(canvas, bp, C_BLUE_DARK, C_BLUE, radius=6)
                lbl_p = f"Схема на {m_cnt} мот. ({'12/ЙЦ' if m_cnt==2 else ('1234/ЙЦУК' if m_cnt==4 else '123456/ЙЦУКЕ')})"
                canvas.blit(font_small.render(lbl_p, True, C_TEXT), font_small.render(lbl_p, True, C_TEXT).get_rect(center=bp.center))
                if bp.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    draft_remote["buttons"].clear()
                    f_keys = ["1", "2", "3", "4", "5", "6"]
                    r_keys = ["q", "w", "e", "r", "t", "y"]
                    r_disp = ["Й", "Ц", "У", "К", "Е", "Н"]
                    for mi in range(m_cnt):
                        ox = 38 + mi * 46
                        draft_remote["buttons"].append({"x": ox, "y": 40, "key": f_keys[mi], "label": f_keys[mi], "target": "motor", "motor_id": mi + 1, "dir": 1})
                        draft_remote["buttons"].append({"x": ox, "y": 90, "key": r_keys[mi], "label": r_disp[mi], "target": "motor", "motor_id": mi + 1, "dir": -1})
                    dev_console.log(f"Сгенерирован пульт на {m_cnt} моторов.", "OK")

            btn_clear_b = pygame.Rect(l_rem.x + 14, 300, 232, 34)
            draw_rounded_card(canvas, btn_clear_b, C_PANEL_LIGHT, C_BORDER, radius=6)
            canvas.blit(font_hud.render("Очистить пульт", True, C_TEXT_DIM), (l_rem.x + 64, 308))
            if btn_clear_b.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_remote["buttons"].clear()
                selected_remote_btn = None

            wp_rem = pygame.Rect(work_x + 278, 118, 650, 580)
            draw_tinkercad_grid(canvas, wp_rem)
            pad_rect = pygame.Rect(0, 0, 340, 175)
            pad_rect.center = wp_rem.center
            draw_rounded_card(canvas, pad_rect, (34, 42, 54), C_BLUE, radius=14)

            for b_i, b_obj in enumerate(draft_remote["buttons"]):
                bx = pad_rect.x + b_obj["x"]
                by = pad_rect.y + b_obj["y"]
                b_r = pygame.Rect(bx - 19, by - 19, 38, 38)
                col_b = C_GREEN if selected_remote_btn == b_i else (65, 78, 98)
                draw_rounded_card(canvas, b_r, col_b, C_BORDER, radius=6)
                t_b = font_card.render(str(b_obj.get("label", "?")), True, C_TEXT)
                canvas.blit(t_b, t_b.get_rect(center=b_r.center))
                if b_r.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    selected_remote_btn = b_i
                    drag_remote_btn = b_i
                    waiting_key_bind = False

            if drag_remote_btn is not None and 0 <= drag_remote_btn < len(draft_remote["buttons"]) and mouse_left and can_interact:
                draft_remote["buttons"][drag_remote_btn]["x"] = max(22, min(318, mouse_pos[0] - pad_rect.x))
                draft_remote["buttons"][drag_remote_btn]["y"] = max(22, min(153, mouse_pos[1] - pad_rect.y))

            r_rem = pygame.Rect(work_x + 946, 118, 286, 580)
            draw_rounded_card(canvas, r_rem, C_PANEL, C_BORDER, radius=8)
            if selected_remote_btn is not None and 0 <= selected_remote_btn < len(draft_remote["buttons"]):
                sb = draft_remote["buttons"][selected_remote_btn]
                canvas.blit(font_card.render("Настройка бинда:", True, C_GREEN), (r_rem.x + 16, 134))
                b_key = pygame.Rect(r_rem.x + 16, 166, 254, 40)
                draw_rounded_card(canvas, b_key, C_ORANGE if waiting_key_bind else C_PANEL_LIGHT, C_GREEN if waiting_key_bind else C_BORDER, radius=6)
                k_str = "Жмите клавишу..." if waiting_key_bind else f"Клавиша: [{sb.get('label', '?')}]"
                canvas.blit(font_card.render(k_str, True, C_TEXT), (b_key.x + 42, b_key.y + 10))
                if b_key.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    waiting_key_bind = True

            btn_save_rem = pygame.Rect(r_rem.x + 16, r_rem.bottom - 66, 254, 50)
            draw_shimmer_button(canvas, btn_save_rem, "СОХРАНИТЬ ПУЛЬТ", font_card, C_GREEN_DARK, C_GREEN, ticks)
            if btn_save_rem.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                if 0 <= editing_remote_idx < len(saved_remotes):
                    saved_remotes[editing_remote_idx] = copy.deepcopy(draft_remote)
                    active_remote_idx = editing_remote_idx
                else:
                    saved_remotes.append(copy.deepcopy(draft_remote))
                    active_remote_idx = len(saved_remotes) - 1
                invalidate_workshop_cache()
                save_all_configs()
                editor_mode = None
                show_toast("Пульт сохранён!")

        # --- РЕДАКТОР ПОЛЯ (КУБИКИ, БОЧОНКИ, СТЕНЫ) ---
        elif editor_mode == "EDIT_FIELD":
            work_x = 24
            btn_back = pygame.Rect(work_x, 70, 175, 36)
            draw_rounded_card(canvas, btn_back, C_PANEL_LIGHT, C_BLUE, radius=6)
            canvas.blit(font_hud.render("<- В Workshop", True, C_CYAN), (btn_back.x + 34, btn_back.y + 9))
            if btn_back.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                editor_mode = None

            canvas.blit(font_title.render(f"РЕДАКТОР ПОЛЯ: {draft_field['name']}", True, C_TEXT), (work_x + 195, 72))
            l_fld = pygame.Rect(work_x, 118, 250, 580)
            draw_rounded_card(canvas, l_fld, C_PANEL, C_BORDER, radius=8)

            btn_add_wall   = pygame.Rect(work_x + 16, 134, 218, 36)
            btn_add_box    = pygame.Rect(work_x + 16, 178, 218, 36)
            btn_add_barrel = pygame.Rect(work_x + 16, 222, 218, 36)
            btn_add_zone   = pygame.Rect(work_x + 16, 266, 218, 36)
            draw_rounded_card(canvas, btn_add_wall, (168, 68, 56), radius=6)
            draw_rounded_card(canvas, btn_add_box, (180, 145, 30), radius=6)
            draw_rounded_card(canvas, btn_add_barrel, (95, 110, 128), radius=6)
            draw_rounded_card(canvas, btn_add_zone, C_GREEN_DARK, C_GREEN, radius=6)
            canvas.blit(font_card.render("+ Стена", True, C_TEXT), (work_x + 88, 142))
            canvas.blit(font_card.render("+ Передвижной куб", True, C_TEXT), (work_x + 44, 186))
            canvas.blit(font_card.render("+ Круглый бочонок", True, C_TEXT), (work_x + 42, 230))
            canvas.blit(font_card.render("+ Зона сброса", True, C_TEXT), (work_x + 66, 274))

            if btn_add_wall.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_field["objects"].append({"x": 540, "y": 300, "w": 110, "h": 34, "type": "wall", "mat": "brick"})
                selected_field_obj = len(draft_field["objects"]) - 1
            if btn_add_box.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_field["objects"].append({"x": 600, "y": 340, "w": 44, "h": 44, "type": "box", "mat": "brass"})
                selected_field_obj = len(draft_field["objects"]) - 1
            if btn_add_barrel.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_field["objects"].append({"x": 650, "y": 340, "w": 44, "h": 44, "type": "barrel", "mat": "barrel", "shape": "circle"})
                selected_field_obj = len(draft_field["objects"]) - 1
            if btn_add_zone.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                draft_field["objects"].append({"x": 980, "y": 280, "w": 120, "h": 120, "type": "zone", "mat": "zone"})
                selected_field_obj = len(draft_field["objects"]) - 1

            if selected_field_obj is not None and 0 <= selected_field_obj < len(draft_field["objects"]):
                fo = draft_field["objects"][selected_field_obj]
                btn_rot = pygame.Rect(work_x + 16, 324, 218, 34)
                btn_del_o = pygame.Rect(work_x + 16, 366, 218, 34)
                draw_rounded_card(canvas, btn_rot, C_PANEL_LIGHT, C_BLUE, radius=6)
                draw_rounded_card(canvas, btn_del_o, C_RED_DARK, C_RED, radius=6)
                canvas.blit(font_hud.render("Повернуть 90°", True, C_TEXT), (btn_rot.x + 58, btn_rot.y + 8))
                canvas.blit(font_hud.render("Удалить объект", True, C_TEXT), (btn_del_o.x + 54, btn_del_o.y + 8))
                if btn_rot.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    fo["w"], fo["h"] = fo["h"], fo["w"]
                if btn_del_o.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    draft_field["objects"].pop(selected_field_obj)
                    selected_field_obj = None

            btn_save_fld = pygame.Rect(work_x + 16, l_fld.bottom - 66, 218, 50)
            draw_shimmer_button(canvas, btn_save_fld, "СОХРАНИТЬ ПОЛЕ", font_card, C_GREEN_DARK, C_GREEN, ticks)
            if btn_save_fld.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                if 0 <= editing_field_idx < len(saved_fields):
                    saved_fields[editing_field_idx] = copy.deepcopy(draft_field)
                    active_field_idx = editing_field_idx
                else:
                    saved_fields.append(copy.deepcopy(draft_field))
                    active_field_idx = len(saved_fields) - 1
                invalidate_workshop_cache()
                save_all_configs()
                editor_mode = None
                show_toast("Поле сохранено!")

            map_rect = pygame.Rect(work_x + 275, 136, 940, 528)
            scale_map = map_rect.w / CANVAS_W
            fm_preview = pygame.transform.smoothscale(level_gfx.get_floor(draft_field.get("floor_mat", "metal")), (map_rect.w, map_rect.h))
            canvas.blit(fm_preview, map_rect.topleft)
            pygame.draw.rect(canvas, C_BLUE, map_rect, 1, border_radius=8)

            for f_i, obj in enumerate(draft_field["objects"]):
                o_r = pygame.Rect(map_rect.x + int(obj["x"] * scale_map), map_rect.y + int(obj["y"] * scale_map), int(obj["w"] * scale_map), int(obj["h"] * scale_map))
                if obj["type"] == "zone":
                    pygame.draw.rect(canvas, C_GREEN, o_r, 1, border_radius=4)
                else:
                    sh_o = "circle" if (obj.get("shape") == "circle" or obj["type"] == "barrel") else "rect"
                    w_tex = level_gfx.get_wall_texture(obj.get("mat", "brick"), max(4, o_r.w), max(4, o_r.h), sh_o)
                    canvas.blit(w_tex, o_r.topleft)
                if selected_field_obj == f_i:
                    pygame.draw.rect(canvas, C_GREEN_GLOW, o_r, 1, border_radius=4)
                if o_r.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    selected_field_obj = f_i
                    drag_field_obj = f_i

            if drag_field_obj is not None and 0 <= drag_field_obj < len(draft_field["objects"]) and mouse_left and can_interact:
                nx = round(int((mouse_pos[0] - map_rect.x) / scale_map) / 10) * 10
                ny = round(int((mouse_pos[1] - map_rect.y) / scale_map) / 10) * 10
                draft_field["objects"][drag_field_obj]["x"] = max(0, min(CANVAS_W - 40, nx))
                draft_field["objects"][drag_field_obj]["y"] = max(0, min(CANVAS_H - 40, ny))

        # --- КОНФИГУРАТОР CS2 / FACEIT WORKSHOP ---
        elif top_tab == "WORKSHOP":
            sb_w = 240
            pygame.draw.rect(canvas, C_SIDEBAR, (0, top_h, sb_w, CANVAS_H - top_h))
            pygame.draw.line(canvas, C_BORDER, (sb_w, top_h), (sb_w, CANVAS_H), 1)

            canvas.blit(font_small.render("ПОИСК ПО WORKSHOP", True, C_TEXT_DIM), (16, top_h + 16))
            srch_rect = pygame.Rect(16, top_h + 38, sb_w - 32, 36)
            draw_rounded_card(canvas, srch_rect, C_PANEL, C_GREEN if search_active else C_BORDER, radius=6)
            srch_disp = (workshop_search + ("_" if search_active else "")) if (workshop_search or search_active) else "Введите название..."
            canvas.blit(font_hud.render(srch_disp[:22], True, C_TEXT if (workshop_search or search_active) else C_TEXT_DIM), (srch_rect.x + 10, srch_rect.y + 9))
            if srch_rect.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                search_active = True

            canvas.blit(font_small.render("ФИЛЬТРЫ СБОРОК", True, C_TEXT_DIM), (16, top_h + 94))
            for f_i, (fid, fname) in enumerate([("ALL", "Мои сборки (Все)"), ("FAV", "Избранное  ★"), ("RECENT", "Недавние (Топ-6)")]):
                fr = pygame.Rect(16, top_h + 118 + f_i * 44, sb_w - 32, 36)
                is_fa = (workshop_filter == fid)
                draw_rounded_card(canvas, fr, C_PANEL_LIGHT if is_fa else C_PANEL, C_GREEN if is_fa else C_BORDER, radius=6)
                canvas.blit(font_hud.render(fname, True, C_GREEN_GLOW if is_fa else C_TEXT_DIM), (fr.x + 12, fr.y + 9))
                if fr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    workshop_filter = fid
                    workshop_page = 0

            sum_r = pygame.Rect(16, top_h + 275, sb_w - 32, 165)
            draw_rounded_card(canvas, sum_r, C_PANEL, C_BORDER, radius=8)
            canvas.blit(font_small.render("АКТИВНЫЙ СЕТАП:", True, C_GOLD), (sum_r.x + 12, sum_r.y + 10))
            canvas.blit(font_small.render(f"Робот: {saved_robots[active_robot_idx]['name'][:18]}", True, C_TEXT), (sum_r.x + 12, sum_r.y + 36))
            canvas.blit(font_small.render(f"Поле: {saved_fields[active_field_idx]['name'][:18]}", True, C_TEXT), (sum_r.x + 12, sum_r.y + 62))
            canvas.blit(font_small.render(f"Пульт: {saved_remotes[active_remote_idx]['name'][:18]}", True, C_TEXT), (sum_r.x + 12, sum_r.y + 88))
            canvas.blit(font_small.render("Двойной клик или ⚙ —", True, C_TEXT_DIM), (sum_r.x + 12, sum_r.y + 122))
            canvas.blit(font_small.render("открыть редактор", True, C_TEXT_DIM), (sum_r.x + 12, sum_r.y + 138))

            btn_create_new = pygame.Rect(16, CANVAS_H - 64, sb_w - 32, 46)
            draw_shimmer_button(canvas, btn_create_new, "+ Создать с нуля", font_card, C_BLUE_DARK, C_BLUE, ticks)
            if btn_create_new.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                if workshop_subtab == "ROBOT":
                    draft_robot = {"name": f"REM Новый #{len(saved_robots) + 1}", "shape": "rect", "chassis_mass": 2.4, "fav": False, "motors": [], "actuators": []}
                    editing_robot_idx = -1
                    selected_draft_motor = None
                    editor_mode = "EDIT_ROBOT"
                elif workshop_subtab == "FIELD":
                    draft_field = {"name": f"{len(saved_fields) + 1:02d}. Новое поле", "floor_mat": "metal", "fav": False, "objects": []}
                    editing_field_idx = -1
                    selected_field_obj = None
                    editor_mode = "EDIT_FIELD"
                elif workshop_subtab == "REMOTE":
                    draft_remote = {"name": f"Пульт #{len(saved_remotes) + 1}", "fav": False, "buttons": []}
                    editing_remote_idx = -1
                    selected_remote_btn = None
                    editor_mode = "EDIT_REMOTE"

            grid_x0 = sb_w + 24
            subtabs = [
                ("ROBOT", f"[ РОБОТ ]  ({len(saved_robots)})", C_GREEN),
                ("FIELD", f"[ ПОЛЕ ]  ({len(saved_fields)})", C_ORANGE),
                ("REMOTE", f"[ ПУЛЬТ ]  ({len(saved_remotes)})", C_BLUE),
            ]
            for st_i, (stid, stname, stcol) in enumerate(subtabs):
                sr = pygame.Rect(grid_x0 + st_i * 235, top_h + 14, 220, 42)
                is_st = (workshop_subtab == stid)
                if is_st:
                    glow_bg = tuple(int(c * 0.22) for c in stcol)
                    draw_rounded_card(canvas, sr, glow_bg, stcol, radius=7)
                    draw_foil_shimmer(canvas, sr, ticks)
                else:
                    draw_rounded_card(canvas, sr, C_PANEL, C_BORDER, radius=7)
                st_s = font_card.render(stname, True, C_TEXT if is_st else C_TEXT_DIM)
                canvas.blit(st_s, st_s.get_rect(center=sr.center))
                if sr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    workshop_subtab = stid
                    workshop_page = 0

            raw_source = saved_robots if workshop_subtab == "ROBOT" else (saved_fields if workshop_subtab == "FIELD" else saved_remotes)
            filtered_items = []
            for real_i, itm in enumerate(raw_source):
                if workshop_search and workshop_search.lower() not in itm.get("name", "").lower():
                    continue
                if workshop_filter == "FAV" and not itm.get("fav", False):
                    continue
                filtered_items.append((real_i, itm))
            if workshop_filter == "RECENT":
                filtered_items = list(reversed(filtered_items))[:6]

            per_page = 9
            total_pages = max(1, (len(filtered_items) + per_page - 1) // per_page)
            workshop_page = max(0, min(total_pages - 1, workshop_page))

            if total_pages > 1:
                bp_prev = pygame.Rect(CANVAS_W - 220, top_h + 18, 90, 34)
                bp_next = pygame.Rect(CANVAS_W - 120, top_h + 18, 90, 34)
                draw_rounded_card(canvas, bp_prev, C_PANEL_LIGHT, C_BORDER, radius=6)
                draw_rounded_card(canvas, bp_next, C_PANEL_LIGHT, C_BORDER, radius=6)
                canvas.blit(font_small.render(f"<- {workshop_page + 1}/{total_pages}", True, C_TEXT), font_small.render(f"<- {workshop_page + 1}/{total_pages}", True, C_TEXT).get_rect(center=bp_prev.center))
                canvas.blit(font_small.render("След ->", True, C_TEXT), font_small.render("След ->", True, C_TEXT).get_rect(center=bp_next.center))
                if bp_prev.collidepoint(mouse_pos) and mouse_clicked and can_interact and workshop_page > 0:
                    workshop_page -= 1
                elif bp_next.collidepoint(mouse_pos) and mouse_clicked and can_interact and workshop_page < total_pages - 1:
                    workshop_page += 1

            page_slice = filtered_items[workshop_page * per_page : (workshop_page + 1) * per_page]
            cw, ch = 315, 174
            gap_x, gap_y = 20, 14
            grid_y0 = top_h + 68
            cur_active_idx = active_robot_idx if workshop_subtab == "ROBOT" else (active_field_idx if workshop_subtab == "FIELD" else active_remote_idx)

            for slot_i, (real_i, itm) in enumerate(page_slice):
                col_c, row_c = slot_i % 3, slot_i // 3
                base_r = pygame.Rect(grid_x0 + col_c * (cw + gap_x), grid_y0 + row_c * (ch + gap_y), cw, ch)
                is_hov = base_r.collidepoint(mouse_pos) and can_interact
                is_sel = (real_i == cur_active_idx)

                draw_r = base_r.inflate(10, 6) if is_hov else base_r

                if is_sel:
                    draw_neon_glow(canvas, draw_r, C_GREEN, ticks, radius=8)

                draw_rounded_card(canvas, draw_r, C_PANEL, C_GREEN if is_sel else (C_BLUE if is_hov else C_BORDER), radius=8)

                prev_surf = get_workshop_card_preview(workshop_subtab, real_i, itm, font_small, draw_r.w - 4, draw_r.h - 52)
                canvas.blit(prev_surf, (draw_r.x + 2, draw_r.y + 2))

                if is_hov:
                    draw_foil_shimmer(canvas, draw_r, ticks, alpha=22)

                info_y = draw_r.bottom - 52
                pygame.draw.rect(canvas, (14, 18, 25), (draw_r.x + 2, info_y, draw_r.w - 4, 50), border_bottom_left_radius=7, border_bottom_right_radius=7)
                canvas.blit(font_card.render(itm.get("name", "Сборка")[:22], True, C_TEXT), (draw_r.x + 12, info_y + 5))

                if workshop_subtab == "ROBOT":
                    mass_est = float(itm.get("chassis_mass", 2.4)) + sum(float(m.get("mass", 0.55)) + (0.15 if m.get("wheel") == "rubber" else 0.10) for m in itm.get("motors", []))
                    sub_info = f"Вес: {mass_est:.1f}кг • Моторов: {len(itm.get('motors', []))}"
                elif workshop_subtab == "FIELD":
                    fmat_n = MATERIALS.get(itm.get("floor_mat", "metal"), MATERIALS["metal"]).name
                    sub_info = f"Покрытие: {fmat_n} • Объектов: {len(itm.get('objects', []))}"
                else:
                    sub_info = f"Биндов кнопок: {len(itm.get('buttons', []))} шт."
                canvas.blit(font_small.render(sub_info[:34], True, C_TEXT_DIM), (draw_r.x + 12, info_y + 28))

                btn_sel_c = pygame.Rect(draw_r.right - 92, info_y + 12, 82, 26)
                draw_rounded_card(canvas, btn_sel_c, C_GREEN_DARK if is_sel else C_PANEL_LIGHT, C_GREEN if is_sel else C_BORDER, radius=5)
                t_sc = font_small.render("ВЫБРАНО" if is_sel else "ВЫБРАТЬ", True, C_GREEN_GLOW if is_sel else C_TEXT)
                canvas.blit(t_sc, t_sc.get_rect(center=btn_sel_c.center))

                btn_fav = pygame.Rect(draw_r.right - 64, draw_r.y + 8, 24, 24)
                btn_gear = pygame.Rect(draw_r.right - 34, draw_r.y + 8, 24, 24)
                draw_rounded_card(canvas, btn_fav, (15, 19, 26), C_GOLD if itm.get("fav") else C_BORDER, radius=5)
                draw_rounded_card(canvas, btn_gear, (15, 19, 26), C_BLUE, radius=5)
                canvas.blit(font_small.render("★", True, C_GOLD if itm.get("fav") else C_TEXT_DIM), (btn_fav.x + 6, btn_fav.y + 4))
                canvas.blit(font_small.render("⚙", True, C_CYAN), (btn_gear.x + 6, btn_gear.y + 4))

                if is_sel:
                    chk_r = pygame.Rect(draw_r.x + 8, draw_r.y + 8, 22, 22)
                    pygame.draw.rect(canvas, C_GREEN, chk_r, border_radius=5)
                    pygame.draw.lines(canvas, (255, 255, 255), False, [(chk_r.x + 5, chk_r.y + 11), (chk_r.x + 9, chk_r.y + 16), (chk_r.x + 17, chk_r.y + 6)], 2)

                if mouse_clicked and is_hov:
                    if btn_fav.collidepoint(mouse_pos):
                        itm["fav"] = not itm.get("fav", False)
                        save_all_configs()
                    elif btn_gear.collidepoint(mouse_pos):
                        if workshop_subtab == "ROBOT":
                            draft_robot = copy.deepcopy(itm)
                            editing_robot_idx = real_i
                            selected_draft_motor = None
                            editor_mode = "EDIT_ROBOT"
                        elif workshop_subtab == "FIELD":
                            draft_field = copy.deepcopy(itm)
                            editing_field_idx = real_i
                            selected_field_obj = None
                            editor_mode = "EDIT_FIELD"
                        else:
                            draft_remote = copy.deepcopy(itm)
                            editing_remote_idx = real_i
                            selected_remote_btn = None
                            editor_mode = "EDIT_REMOTE"
                    else:
                        if workshop_subtab == "ROBOT":
                            active_robot_idx = real_i
                            dev_console.log(f'Выбран робот: "{itm["name"]}"', "OK", cmd_equiv=f"cfg_select robot {real_i}")
                        elif workshop_subtab == "FIELD":
                            active_field_idx = real_i
                            dev_console.log(f'Выбрано поле: "{itm["name"]}"', "OK", cmd_equiv=f"cfg_select field {real_i}")
                        else:
                            active_remote_idx = real_i
                            dev_console.log(f'Выбран пульт: "{itm["name"]}"', "OK", cmd_equiv=f"cfg_select remote {real_i}")
                        if last_card_click[0] == real_i and ticks - last_card_click[1] < 380:
                            if workshop_subtab == "ROBOT":
                                draft_robot = copy.deepcopy(itm)
                                editing_robot_idx = real_i
                                selected_draft_motor = None
                                editor_mode = "EDIT_ROBOT"
                            elif workshop_subtab == "FIELD":
                                draft_field = copy.deepcopy(itm)
                                editing_field_idx = real_i
                                selected_field_obj = None
                                editor_mode = "EDIT_FIELD"
                            else:
                                draft_remote = copy.deepcopy(itm)
                                editing_remote_idx = real_i
                                selected_remote_btn = None
                                editor_mode = "EDIT_REMOTE"
                        last_card_click = (real_i, ticks)

            btn_go = pygame.Rect(CANVAS_W - 245, CANVAS_H - 68, 225, 54)
            draw_shimmer_button(canvas, btn_go, "GO  (ИГРАТЬ)", font_btn, C_GREEN_DARK, C_GREEN, ticks, border_col=C_GREEN_GLOW)
            if btn_go.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                ctx_start_sim()
                dev_console.log("Запуск симуляции на полигоне...", "SYS", cmd_equiv="start_sim")

        # --- ГЛАВНАЯ (ЖИВОЙ 3D SHOWCASE) ---
        elif top_tab == "HOME":
            work_x = 28
            canvas.blit(font_title.render("3D-ПРЕВЬЮ ПЛАТФОРМЫ REM (Авто-облёт / ЛКМ — вращение)", True, C_TEXT), (work_x, 74))
            view_area = pygame.Rect(work_x, 112, 780, 570)
            draw_rounded_card(canvas, view_area, C_PANEL, C_BLUE, radius=10)

            if view_area.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                is_dragging_3d = True
                last_mouse_3d = mouse_pos
            if is_dragging_3d and mouse_left:
                dx = mouse_pos[0] - last_mouse_3d[0]
                dy = mouse_pos[1] - last_mouse_3d[1]
                rot3d_y += dx * 0.012
                rot3d_x = max(-1.35, min(1.35, rot3d_x + dy * 0.012))
                last_mouse_3d = mouse_pos
            else:
                rot3d_y += 0.55 * dt_safe

            cur_r = saved_robots[active_robot_idx]
            robot_body.cfg = cur_r
            robot_body.recalculate_mass_properties()
            t_sec = ticks * 0.001
            live_spins = {m["id"]: (t_sec * 3.8) for m in cur_r.get("motors", [])}
            bounce_y = math.sin(t_sec * 4.2) * 2.2
            beacon_pulse = 0.75 + 0.45 * (math.sin(t_sec * 5.0) * 0.5 + 0.5)

            live_meshes = MeshFactory.build_rem_meshes(cur_r, spin_phases=live_spins, bounce_y=bounce_y, beacon_pulse=beacon_pulse)
            aurora_3d.render_showcase(canvas, view_area.center, live_meshes, rot3d_x, rot3d_y)

            stat_box = pygame.Rect(work_x + 804, 112, 420, 480)
            draw_rounded_card(canvas, stat_box, C_PANEL, C_BORDER, radius=10)
            canvas.blit(font_card.render("ТЕЛЕМЕТРИЯ СБОРКИ REM:", True, C_GREEN), (stat_box.x + 20, 134))
            canvas.blit(font_card.render(f"Робот: {cur_r['name']}", True, C_TEXT), (stat_box.x + 20, 174))
            canvas.blit(font_card.render(f"Общая масса: {robot_body.mass:.2f} кг", True, C_GOLD), (stat_box.x + 20, 210))
            canvas.blit(font_card.render(f"Моторов: {len(cur_r.get('motors', []))} шт.", True, C_CYAN), (stat_box.x + 20, 246))
            canvas.blit(font_card.render(f"Пульт: {saved_remotes[active_remote_idx]['name']}", True, C_TEXT), (stat_box.x + 20, 282))
            canvas.blit(font_card.render(f"Поле: {saved_fields[active_field_idx]['name']}", True, C_TEXT), (stat_box.x + 20, 318))

            btn_go = pygame.Rect(stat_box.x + 20, stat_box.bottom - 76, 380, 58)
            draw_shimmer_button(canvas, btn_go, "GO  (ЗАПУСК)", font_btn, C_GREEN_DARK, C_GREEN, ticks, border_col=C_GREEN_GLOW)
            if btn_go.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                ctx_start_sim()

        # --- ДЕМКИ ---
        elif top_tab == "DEMOS":
            work_x = 28
            canvas.blit(font_title.render("СОХРАНЁННЫЕ ДЕМКИ (PLAYBACK & ПО-МОТОРНЫЙ .TXT ЛОГ)", True, C_TEXT), (work_x, 74))
            if not demos_list:
                empty_box = pygame.Rect(work_x, 125, 860, 130)
                draw_rounded_card(canvas, empty_box, C_PANEL, C_BORDER, radius=10)
                canvas.blit(font_card.render("Нет сохранённых демок. Нажмите [● REC] на полигоне.", True, C_GOLD), (empty_box.x + 24, empty_box.y + 52))
            else:
                for di, dm in enumerate(demos_list[:6]):
                    dr = pygame.Rect(work_x, 118 + di * 90, 1220, 78)
                    draw_rounded_card(canvas, dr, C_PANEL, C_BLUE, radius=8)
                    r_idx_d = min(len(saved_robots) - 1, max(0, dm.get("robot_idx", 0)))
                    f_idx_d = min(len(saved_fields) - 1, max(0, dm.get("field_idx", 0)))
                    canvas.blit(font_card.render(f"#{di + 1}  {dm.get('name', 'demo')}  •  Длительность: {dm.get('duration', 0):.1f} сек.", True, C_GREEN_GLOW), (dr.x + 20, dr.y + 12))
                    canvas.blit(font_hud.render(f"Робот: {saved_robots[r_idx_d]['name']}  |  Поле: {saved_fields[f_idx_d]['name']}", True, C_TEXT_DIM), (dr.x + 20, dr.y + 42))

                    b_play_d = pygame.Rect(dr.right - 220, dr.y + 16, 130, 46)
                    draw_shimmer_button(canvas, b_play_d, "▶ СМОТРЕТЬ", font_hud, C_GREEN_DARK, C_GREEN, ticks)
                    if b_play_d.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                        ctx_demo_play(dm["name"])

        # --- НАСТРОЙКИ ---
        elif top_tab == "SETTINGS":
            work_x = 28
            canvas.blit(font_title.render("НАСТРОЙКИ ДВИЖКА REM И ВЫНОСНОЙ КОНСОЛИ", True, C_TEXT), (work_x, 74))
            toggles = [
                ("snap_slots", "Магнитные слоты в конструкторе"),
                ("r_hd_supersample", "HD Supersampling (x2 сглаживание)"),
                ("r_pbr_lighting", "PBR Освещение и блики"),
                ("r_draw_shadows", "Динамические тени (r_draw_shadows)"),
                ("r_fog", "Атмосферный туман в 3D"),
                ("r_third_person", "Вид от 3-го лица в 3D"),
            ]
            for ti, (t_key, t_name) in enumerate(toggles):
                tr = pygame.Rect(work_x, 122 + ti * 60, 740, 48)
                val = bool(engine_cvars[t_key])
                draw_rounded_card(canvas, tr, C_PANEL, C_GREEN if val else C_BORDER, radius=8)
                canvas.blit(font_card.render(t_name, True, C_TEXT), (tr.x + 20, tr.y + 13))
                canvas.blit(font_card.render("ВКЛ" if val else "ВЫКЛ", True, C_GREEN if val else C_RED), (tr.right - 90, tr.y + 13))
                if tr.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                    engine_cvars[t_key] = not val
                    if t_key == "r_draw_shadows":
                        engine_cvars["r_shadows"] = engine_cvars[t_key]
                    dev_console.log(f"{t_key} -> {engine_cvars[t_key]}", "OK", cmd_equiv=f"{t_key} {1 if engine_cvars[t_key] else 0}")

            btn_open_tk = pygame.Rect(work_x, 510, 440, 56)
            draw_shimmer_button(canvas, btn_open_tk, "ОТКРЫТЬ ВЫНОСНУЮ КОНСОЛЬ CS2", font_card, C_GREEN_DARK, C_GREEN, ticks)
            if btn_open_tk.collidepoint(mouse_pos) and mouse_clicked and can_interact:
                dev_console.start_tk_console()

    # =====================================================================
    # СОСТОЯНИЕ: ЭКРАН ЗАГРУЗКИ (3D РОБОТ СЛЕВА, ПОЛЕ ПО ЦЕНТРУ, ПУЛЬТ СПРАВА)
    # =====================================================================
    elif game_state == "LOADING":
        elapsed = ticks - load_start_ticks
        progress = min(1.0, elapsed / LOADING_DURATION_MS)
        canvas.fill(C_BG_DARK)
        particle_sys.update_and_draw_bg(canvas, pygame.Rect(0, 0, CANVAS_W, CANVAS_H), dt_safe)

        cur_r = saved_robots[active_robot_idx]
        cur_f = saved_fields[active_field_idx]
        cur_rem = saved_remotes[active_remote_idx]
        spin_angle = (ticks * 0.0022)

        # Заголовки трёх 3D-витрин
        lbl_l = font_card.render(f"РОБОТ: {cur_r['name'][:22]}", True, C_GREEN_GLOW)
        lbl_c = font_card.render(f"ПОЛЕ: {cur_f['name'][:24]}", True, C_GOLD)
        lbl_r = font_card.render(f"ПУЛЬТ: {cur_rem['name'][:22]}", True, C_CYAN)
        canvas.blit(lbl_l, lbl_l.get_rect(center=(240, 145)))
        canvas.blit(lbl_c, lbl_c.get_rect(center=(640, 145)))
        canvas.blit(lbl_r, lbl_r.get_rect(center=(1040, 145)))

        # 1. Слева: вращается 3D-конфигурация робота
        r_meshes = MeshFactory.build_rem_meshes(cur_r, spin_phases={m["id"]: ticks * 0.005 for m in cur_r.get("motors", [])})
        aurora_3d.render_showcase(canvas, (240, 325), r_meshes, 0.48, spin_angle, zoom=1.55)

        # 2. Посередине: вращается 3D-макет поля
        f_meshes = MeshFactory.build_field_3d_meshes(cur_f)
        aurora_3d.render_showcase(canvas, (640, 325), f_meshes, 0.56, -spin_angle * 0.75, zoom=1.65)

        # 3. Справа: вращается 3D-модель пульта
        rem_meshes = MeshFactory.build_remote_3d_meshes(cur_rem)
        aurora_3d.render_showcase(canvas, (1040, 325), rem_meshes, 0.50, spin_angle * 1.1, zoom=1.65)

        # Прогресс-бар снизу
        bar_bg = pygame.Rect(CANVAS_W // 2 - 280, 520, 560, 16)
        pygame.draw.rect(canvas, C_PANEL_LIGHT, bar_bg, border_radius=8)
        pygame.draw.rect(canvas, C_GREEN, (bar_bg.x, bar_bg.y, int(bar_bg.w * progress), bar_bg.h), border_radius=8)
        t_ld = font_card.render(f"ЗАГРУЗКА СЦЕНЫ И ФИЗИКИ... {int(progress * 100)}%", True, C_TEXT)
        canvas.blit(t_ld, t_ld.get_rect(center=(CANVAS_W // 2, 558)))

        if progress >= 1.0:
            live_field_objects = []
            for o in cur_f.get("objects", []):
                live_field_objects.append({
                    "rect": pygame.Rect(o["x"], o["y"], o["w"], o["h"]),
                    "type": o["type"],
                    "mat": o.get("mat", "brick"),
                    "shape": o.get("shape", "rect"),
                })
            robot_body.cfg = cur_r
            sp = find_safe_spawn_position(live_field_objects, (CANVAS_W // 2, CANVAS_H // 2))
            robot_body.reset(sp)
            actuator_states = {a["id"]: 0 for a in cur_r.get("actuators", [])}
            grabbed_box_obj = None
            spectator_cam.active = False

            if next_state_after_load == "PLAYBACK" and playback_frames_buffer:
                playback_start_ticks = pygame.time.get_ticks()
                game_state = "PLAYBACK"
            else:
                game_state = "GAME"

    # =====================================================================
    # СОСТОЯНИЕ: ИГРА (2D / 3D + СЛЕДЫ КОЛЁС + СВОБОДНАЯ КАМЕРА H)
    # =====================================================================
    elif game_state == "GAME":
        cur_r = saved_robots[active_robot_idx]
        cur_rem = saved_remotes[active_remote_idx]
        cur_f = saved_fields[active_field_idx]
        can_control = window_active and not dev_console.is_open

        if can_control and not spectator_cam.active:
            if keys_pressed[pygame.K_KP1] and current_gear != "1":
                current_gear = "1"
                dev_console.log("Переключена передача: GEAR 1", "OK", cmd_equiv="gear_1")
            elif keys_pressed[pygame.K_KP2] and current_gear != "2":
                current_gear = "2"
                dev_console.log("Переключена передача: GEAR 2", "OK", cmd_equiv="gear_2")
            elif keys_pressed[pygame.K_KP3] and current_gear != "3":
                current_gear = "3"
                dev_console.log("Переключена передача: GEAR 3", "OK", cmd_equiv="gear_3")

        motor_power = {m["id"]: 0.0 for m in cur_r.get("motors", [])}
        active_key_names = []

        # Поддержка макроса движения из консоли (drive / turn)
        if dev_console.active_drive_macro:
            m_fwd = dev_console.active_drive_macro["fwd"]
            m_trn = dev_console.active_drive_macro["turn"]
            for m in cur_r.get("motors", []):
                side_s = 1.0 if m["y"] < 0 else -1.0
                pwr = m_fwd + m_trn * side_s
                motor_power[m["id"]] = max(-1.0, min(1.0, pwr))

        # Считывание пульта + стрелок для первого мотора M1 (если пульт не занят движением камерой)
        if can_control and not spectator_cam.active:
            if keys_pressed[pygame.K_UP] and 1 in motor_power:
                motor_power[1] = 1.0
                active_key_names.append("UP")
            elif keys_pressed[pygame.K_DOWN] and 1 in motor_power:
                motor_power[1] = -1.0
                active_key_names.append("DOWN")

            # Адаптивный пульт: для N моторов работают N пар кнопок (12/ЙЦ для 2, 1234/ЙЦУК для 4, 123456/ЙЦУКЕН для 6)
            n_m = len(cur_r.get("motors", []))
            active_btns = cur_rem.get("buttons", [])[: max(2, n_m * 2)]
            for b in active_btns:
                try:
                    kc = pygame.key.key_code(b["key"])
                    if keys_pressed[kc]:
                        active_key_names.append(b["label"])
                        if b.get("target", "motor") == "motor":
                            mid = b["motor_id"]
                            if mid in motor_power:
                                motor_power[mid] = max(-1.0, min(1.0, motor_power[mid] + float(b["dir"])))
                        else:
                            aid = b["motor_id"]
                            actuator_states[aid] = int(b["dir"])
                except Exception:
                    pass

        for aid, st in actuator_states.items():
            if st > 0 and grabbed_box_obj is None:
                claw_world = robot_body.pos + pygame.math.Vector2(62, 0).rotate(-robot_body.angle)
                for obj in live_field_objects:
                    if obj["type"] in ("box", "barrel") and claw_world.distance_to(obj["rect"].center) < engine_cvars["phys_claw_range"]:
                        grabbed_box_obj = obj
                        break
            elif st < 0 and grabbed_box_obj is not None:
                grabbed_box_obj = None

        if grabbed_box_obj is not None:
            hold_pos = robot_body.pos + pygame.math.Vector2(66, 0).rotate(-robot_body.angle)
            grabbed_box_obj["rect"].center = (round(hold_pos.x), round(hold_pos.y))
            grabbed_box_obj["rect"].clamp_ip(pygame.Rect(0, 0, CANVAS_W, CANVAS_H))

        base_spd = get_current_base_speed()
        motor_cmds_px = {mid: pwr * base_spd for mid, pwr in motor_power.items()}
        robot_body.step(dt_safe, motor_cmds_px, live_field_objects, grabbed_box_obj, particle_sys)

        if spectator_cam.active:
            spectator_cam.update(dt_safe, keys_pressed, robot_body.pos, robot_body.angle)

        if demo_recorder.is_recording:
            demo_recorder.record_frame(robot_body, motor_power, actuator_states, active_key_names)

        # Отрисовка сцены (2D или 3D)
        if engine_cvars["r_mode_3d"]:
            aurora_3d.render_3d_world(canvas, robot_body, live_field_objects, cur_f.get("floor_mat", "metal"), spectator_cam)
        else:
            canvas.blit(level_gfx.get_floor(cur_f.get("floor_mat", "metal")), (0, 0))
            # Следы пробуксовки колёс на полу (исчезают через 2 секунды)
            particle_sys.draw_skid_marks_2d(canvas)

            for obj in live_field_objects:
                if obj["type"] == "zone":
                    z_surf = pygame.Surface((obj["rect"].w, obj["rect"].h), pygame.SRCALPHA)
                    z_col = MATERIALS.get(obj.get("mat", "zone"), MATERIALS["zone"]).albedo
                    z_surf.fill((*z_col, 55))
                    pygame.draw.rect(z_surf, z_col, z_surf.get_rect(), 2, border_radius=8)
                    canvas.blit(z_surf, obj["rect"].topleft)
                else:
                    sh_o = "circle" if (obj.get("shape") == "circle" or obj["type"] == "barrel") else "rect"
                    w_tex = level_gfx.get_wall_texture(obj.get("mat", "brick"), obj["rect"].w, obj["rect"].h, sh_o)
                    canvas.blit(w_tex, obj["rect"].topleft)

            r_surf = render_robot_2d_surface(cur_r, 1.0, actuator_states, robot_body.wheel_spin_phases)
            rot_r = pygame.transform.rotate(r_surf, robot_body.angle)
            canvas.blit(rot_r, rot_r.get_rect(center=(round(robot_body.pos.x), round(robot_body.pos.y))))

        particle_sys.update_and_draw_impacts(canvas, dt_safe)

        # Компактный визуальный пульт в углу экрана (показывает активные кнопки под число моторов)
        n_m = len(cur_r.get("motors", []))
        vis_btns = cur_rem.get("buttons", [])[: max(2, n_m * 2)]
        if vis_btns:
            hud_pad = pygame.Rect(14, CANVAS_H - 96, max(130, 34 + n_m * 36), 82)
            draw_rounded_card(canvas, hud_pad, (12, 16, 22), C_BORDER, radius=8)
            for idx_hb, hb in enumerate(vis_btns):
                col_i = idx_hb // 2
                row_i = idx_hb % 2
                bx = hud_pad.x + 14 + col_i * 36
                by = hud_pad.y + 10 + row_i * 34
                br = pygame.Rect(bx, by, 28, 28)
                is_pr = hb["label"] in active_key_names
                draw_rounded_card(canvas, br, C_GREEN if is_pr else C_PANEL_LIGHT, C_GREEN_GLOW if is_pr else C_BORDER, radius=5)
                lt = font_small.render(str(hb["label"])[:2], True, (10, 14, 18) if is_pr else C_TEXT)
                canvas.blit(lt, lt.get_rect(center=br.center))

        # Верхняя панель HUD
        hud_bg = pygame.Surface((CANVAS_W, 48), pygame.SRCALPHA)
        hud_bg.fill((10, 14, 20, 215))
        canvas.blit(hud_bg, (0, 0))

        btn_menu = pygame.Rect(12, 8, 100, 32)
        draw_rounded_card(canvas, btn_menu, C_PANEL_LIGHT, C_BORDER, radius=6)
        canvas.blit(font_hud.render("<- МЕНЮ", True, C_TEXT), (btn_menu.x + 16, btn_menu.y + 7))
        if btn_menu.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            spectator_cam.active = False
            game_state = "MENU"

        btn_3d = pygame.Rect(120, 8, 108, 32)
        is_3d = engine_cvars["r_mode_3d"]
        draw_rounded_card(canvas, btn_3d, C_BLUE_DARK if is_3d else C_PANEL_LIGHT, C_CYAN if is_3d else C_BORDER, radius=6)
        canvas.blit(font_hud.render("ВИД: 3D" if is_3d else "ВИД: 2D", True, C_CYAN if is_3d else C_TEXT), (btn_3d.x + 22, btn_3d.y + 7))
        if btn_3d.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            engine_cvars["r_mode_3d"] = not engine_cvars["r_mode_3d"]
            spectator_cam.active = False
            dev_console.log(f"r_mode_3d -> {engine_cvars['r_mode_3d']}", "OK", cmd_equiv=f"r_mode_3d {1 if engine_cvars['r_mode_3d'] else 0}")

        btn_rec = pygame.Rect(236, 8, 114, 32)
        rec_on = demo_recorder.is_recording
        draw_rounded_card(canvas, btn_rec, C_RED_DARK if rec_on else C_PANEL_LIGHT, C_RED if rec_on else C_BORDER, radius=6)
        canvas.blit(font_hud.render("■ СТОП" if rec_on else "● REC", True, C_RED if rec_on else C_TEXT), (btn_rec.x + 26, btn_rec.y + 7))
        if btn_rec.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            ctx_demo_rec_toggle()

        btn_rsp = pygame.Rect(358, 8, 108, 32)
        draw_rounded_card(canvas, btn_rsp, C_PANEL_LIGHT, C_GOLD, radius=6)
        canvas.blit(font_hud.render("СПАВН", True, C_GOLD), (btn_rsp.x + 28, btn_rsp.y + 7))
        if btn_rsp.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
            respawn_robot_safely()

        spec_tag = " | FREE-CAM [H] (WASD+Space/Shift)" if spectator_cam.active else (" | [H] Своб.камера" if is_3d else "")
        hud_info = f"{cur_r['name']} ({robot_body.mass:.1f}кг) | GEAR {current_gear}{spec_tag}"
        canvas.blit(font_small.render(hud_info, True, C_TEXT_DIM), (478, 15))

    # =====================================================================
    # СОСТОЯНИЕ: PLAYBACK ДЕМКИ
    # =====================================================================
    elif game_state == "PLAYBACK":
        cur_r = saved_robots[active_robot_idx]
        cur_f = saved_fields[active_field_idx]

        if not playback_frames_buffer:
            exit_playback_safely()
        else:
            t_play = (ticks - playback_start_ticks) / 1000.0
            total_dur = playback_frames_buffer[-1]["t"]
            if t_play > total_dur:
                playback_start_ticks = ticks
                t_play = 0.0

            frame_now = interpolate_demo_frame(playback_frames_buffer, t_play)
            if frame_now:
                robot_body.pos.update(frame_now["x"], frame_now["y"])
                robot_body.vx = frame_now.get("vx", 0.0)
                robot_body.vy = frame_now.get("vy", 0.0)
                robot_body.vel.update(robot_body.vx, robot_body.vy)
                robot_body.angle = frame_now["a"]

            canvas.blit(level_gfx.get_floor(cur_f.get("floor_mat", "metal")), (0, 0))
            for obj in live_field_objects:
                if obj["type"] == "zone":
                    pygame.draw.rect(canvas, C_GREEN, obj["rect"], 2, border_radius=8)
                else:
                    sh_o = "circle" if (obj.get("shape") == "circle" or obj["type"] == "barrel") else "rect"
                    w_tex = level_gfx.get_wall_texture(obj.get("mat", "brick"), obj["rect"].w, obj["rect"].h, sh_o)
                    canvas.blit(w_tex, obj["rect"].topleft)

            r_surf = render_robot_2d_surface(cur_r, 1.0, frame_now.get("act", {}) if frame_now else {})
            rot_r = pygame.transform.rotate(r_surf, robot_body.angle)
            canvas.blit(rot_r, rot_r.get_rect(center=(round(robot_body.pos.x), round(robot_body.pos.y))))

            pb_bar = pygame.Surface((CANVAS_W, 52), pygame.SRCALPHA)
            pb_bar.fill((12, 16, 24, 225))
            canvas.blit(pb_bar, (0, 0))

            btn_exit_pb = pygame.Rect(14, 10, 145, 32)
            draw_rounded_card(canvas, btn_exit_pb, C_RED_DARK, C_RED, radius=6)
            canvas.blit(font_hud.render("<- ВЫЙТИ ИЗ ДЕМКИ", True, C_TEXT), (btn_exit_pb.x + 12, btn_exit_pb.y + 7))
            if btn_exit_pb.collidepoint(mouse_pos) and mouse_clicked and not dev_console.is_open:
                exit_playback_safely()

            canvas.blit(font_card.render(f"PLAYBACK: {playback_demo.get('name', 'demo')} ({t_play:.1f} / {total_dur:.1f}s)", True, C_GREEN_GLOW), (180, 14))

    # =====================================================================
    # ПОВЕРХ ВСЕХ СЛОЁВ: КОНСОЛЬ CS2 И TOAST-УВЕДОМЛЕНИЯ
    # =====================================================================
    if toast_text and (ticks - toast_timer) < int(engine_cvars.get("ui_toast_duration", 2400)):
        ts_box = pygame.Rect(CANVAS_W // 2 - 210, 66, 420, 36)
        draw_rounded_card(canvas, ts_box, (18, 42, 30), C_GREEN, radius=8)
        ts_lbl = font_hud.render(toast_text, True, C_GREEN_GLOW)
        canvas.blit(ts_lbl, ts_lbl.get_rect(center=ts_box.center))

    telem = f"POS:({int(robot_body.pos.x)},{int(robot_body.pos.y)}) MASS:{robot_body.mass:.1f}kg"
    dev_console.draw(canvas, clock.get_fps(), telem)

    present_canvas()

if SerialObj is not None:
    try:
        SerialObj.close()
    except Exception:
        pass
pygame.quit()
