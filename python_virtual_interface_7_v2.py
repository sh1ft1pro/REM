import os
import sys
import math
import copy
import time
import array
import random
import pygame

try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    serial = None
    HAS_SERIAL = False

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    np = None
    HAS_NUMPY = False

# =========================================================================
# 1. ИНИЦИАЛИЗАЦИЯ PYGAME, ВИРТУАЛЬНОГО ЭКРАНА И ПОЛНОЭКРАННОГО РЕЖИМА
# =========================================================================
pygame.init()
pygame.font.init()

BASE_W, BASE_H = 1280, 800
TOPBAR_H = 34

is_fullscreen = False
screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)
virtual_screen = pygame.Surface((BASE_W, BASE_H))
pygame.display.set_caption("REM // EUROBOT 2027 — ROBOT EMULATOR MODIFICATED")

try:
    if os.path.exists("logo.jpeg"):
        pygame.display.set_icon(pygame.image.load("logo.jpeg"))
except Exception:
    pass


def toggle_fullscreen():
    global is_fullscreen, screen
    is_fullscreen = not is_fullscreen
    if is_fullscreen:
        info = pygame.display.Info()
        screen = pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)


def get_scaled_mouse_pos():
    mx, my = pygame.mouse.get_pos()
    win_w, win_h = screen.get_size()
    if win_w <= 0 or win_h <= 0:
        return (0, 0)
    scale = min(win_w / BASE_W, win_h / BASE_H)
    off_x = (win_w - BASE_W * scale) * 0.5
    off_y = (win_h - BASE_H * scale) * 0.5
    vx = int((mx - off_x) / scale)
    vy = int((my - off_y) / scale)
    return (max(0, min(BASE_W - 1, vx)), max(0, min(BASE_H - 1, vy)))


def present_virtual_screen():
    win_w, win_h = screen.get_size()
    scale = min(win_w / BASE_W, win_h / BASE_H)
    new_w = max(1, int(BASE_W * scale))
    new_h = max(1, int(BASE_H * scale))
    off_x = (win_w - new_w) // 2
    off_y = (win_h - new_h) // 2
    screen.fill((5, 8, 7))
    scaled = pygame.transform.smoothscale(virtual_screen, (new_w, new_h))
    screen.blit(scaled, (off_x, off_y))
    pygame.display.flip()


# =========================================================================
# 2. ГЛОБАЛЬНЫЕ НАСТРОЙКИ ДВИЖКА, ЛОКАЛИЗАЦИЯ (RU / EN) И ПАЛИТРА
# =========================================================================
engine_cvars = {
    "r_hd_supersample": True,
    "cl_showfps": True,
    "sv_maxspeed": 1.0,
    "speed_mode": 2,
    "fps_max": 60,
    "lang": "ru",
    "score_panel": True,
    "sound_enabled": True,
    "baud_rate": 115200,
    "radio_baud": 9600,
}

I18N = {
    "ru": {
        "nav_home": "ГЛАВНАЯ",
        "nav_play": "МАТЧ",
        "nav_robot": "РОБОТ",
        "nav_field": "ПОЛЕ",
        "nav_mcu": "МК",
        "nav_records": "ЗАПИСЬ",
        "nav_cc": "СЕССИИ",
        "nav_explorer": "ПРОВОДНИК",
        "nav_settings": "ОПЦИИ",
        "home_title": "REM // EUROBOT 2027 — ПАНЕЛЬ УПРАВЛЕНИЯ РОБОТОМ",
        "home_sub": "THE LEGEND OF CAMELOT • ПОЛЕ 3000×2000 ММ • КОНФИГУРАЦИИ .TXT",
        "btn_launch": "ЗАПУСТИТЬ МАТЧ",
        "btn_upload_fw": "ЗАГРУЗИТЬ ПРОШИВКУ",
        "btn_pin_corr": "КОРРЕКЦИЯ ПОДКЛЮЧЕНИЙ",
        "btn_upload_code": "ЗАГРУЗИТЬ КОД",
        "btn_save_txt": "СОХРАНИТЬ В .TXT",
        "status_title": "СТАТУС СИСТЕМЫ",
        "settings_title": "ОПЦИИ СИСТЕМЫ",
        "lang_label": "Язык интерфейса (RU / EN)",
        "mcu_title": "МК // МИКРОКОНТРОЛЛЕР И РАДИОКАНАЛ",
        "mcu_tab_code": "1. КОД И ЗАГРУЗКА",
        "mcu_tab_serial": "2. SERIAL PORT (IDE)",
        "mcu_tab_ctrl": "3. УПРАВЛЕНИЕ",
        "explorer_title": "ПРОВОДНИК ФАЙЛОВ СИСТЕМЫ",
        "robot_title": "КОНФИГУРАЦИЯ РОБОТА И МОДУЛЕЙ (robot/*.txt)",
        "field_title": "РЕДАКТОР ПОЛЯ EUROBOT 2027 — CAMELOT",
        "records_title": "ЗАПИСЬ // АРХИВ ДЕМОЗАПИСЕЙ (demo/*.txt)",
        "cc_title": "ЖУРНАЛ СЕССИЙ И КОМАНД (sessions/*.txt)",
    },
    "en": {
        "nav_home": "HOME",
        "nav_play": "MATCH",
        "nav_robot": "ROBOT",
        "nav_field": "FIELD",
        "nav_mcu": "MCU",
        "nav_records": "RECORDS",
        "nav_cc": "SESSIONS",
        "nav_explorer": "EXPLORER",
        "nav_settings": "OPTIONS",
        "home_title": "REM // EUROBOT 2027 — ROBOT CONTROL PANEL",
        "home_sub": "THE LEGEND OF CAMELOT • FIELD 3000×2000 MM • .TXT CONFIGS",
        "btn_launch": "START MATCH",
        "btn_upload_fw": "UPLOAD FIRMWARE",
        "btn_pin_corr": "PIN CONNECTIONS",
        "btn_upload_code": "UPLOAD CODE",
        "btn_save_txt": "SAVE TO .TXT",
        "status_title": "SYSTEM STATUS",
        "settings_title": "SYSTEM OPTIONS",
        "lang_label": "Interface Language (RU / EN)",
        "mcu_title": "MCU // MICROCONTROLLER & RADIO LINK",
        "mcu_tab_code": "1. CODE & UPLOAD",
        "mcu_tab_serial": "2. SERIAL PORT (IDE)",
        "mcu_tab_ctrl": "3. CONTROL",
        "explorer_title": "SYSTEM FILE EXPLORER",
        "robot_title": "ROBOT & MODULES CONFIGURATION (robot/*.txt)",
        "field_title": "EUROBOT 2027 FIELD EDITOR — CAMELOT",
        "records_title": "RECORDS // DEMO ARCHIVE (demo/*.txt)",
        "cc_title": "SESSION & COMMAND LOG (sessions/*.txt)",
    }
}


def tr(key):
    lang = engine_cvars.get("lang", "ru")
    return I18N.get(lang, I18N["ru"]).get(key, key)


SPEED_MODE_MAP = {1: 0.45, 2: 1.0, 3: 1.65}


def apply_speed_mode(mode_int):
    m = max(1, min(3, int(mode_int)))
    engine_cvars["speed_mode"] = m
    engine_cvars["sv_maxspeed"] = SPEED_MODE_MAP[m]


# Палитра интерфейса
UI_BG_DARK        = (9, 14, 12)
UI_PANEL_BG       = (14, 22, 18)
UI_PANEL_CARD     = (19, 30, 24)
UI_BORDER_DIM     = (36, 62, 48)
UI_ACCENT_GREEN   = (46, 229, 108)
UI_ACCENT_LIME    = (132, 255, 62)
UI_ACCENT_EMERALD = (16, 168, 86)
UI_ACCENT_CYAN    = (56, 232, 198)
UI_ACCENT_GOLD    = (245, 194, 66)
UI_ACCENT_RED     = (240, 62, 62)
UI_TEXT_MAIN      = (238, 248, 242)
UI_TEXT_MUTED     = (134, 164, 148)

# Допустимые пины Arduino Nano (цифровые D2..D13 и аналоговые A0..A5 как 14..19)
VALID_NANO_PINS = set(range(2, 20))


def validate_arduino_nano_pin(pin_str):
    s = str(pin_str).strip().upper()
    if s.startswith("D") and s[1:].isdigit():
        p = int(s[1:])
        if p in VALID_NANO_PINS and p <= 13:
            return True, p, f"D{p}"
        return False, None, "Ошибка: используйте D2..D13 (D0/D1 заняты UART, GND/5V запрещены)"
    if s.startswith("A") and s[1:].isdigit():
        idx = int(s[1:])
        if 0 <= idx <= 5:
            return True, 14 + idx, f"A{idx}"
        return False, None, "Ошибка: аналоговые пины Nano A0..A5"
    if not s.isdigit():
        return False, None, "Ошибка: введите целое число (например, 2..13 или 14..19 для A0..A5)"
    p = int(s)
    if p in (0, 1):
        return False, None, "Ошибка: пины 0 и 1 (RX/TX) зарезервированы под Serial"
    if p in VALID_NANO_PINS:
        label = f"A{p-14}" if p >= 14 else f"D{p}"
        return True, p, label
    return False, None, f"Ошибка: пин {p} не существует на Arduino Nano (допустимо: 2..19)"


# =========================================================================
# 3. ПРОЦЕДУРНЫЙ ЗВУК
# =========================================================================
class ProceduralAudio:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._generate_all()
        except Exception:
            self.enabled = False

    def _make_tone(self, freq_start, freq_end, duration, volume=0.22, wave="sine"):
        sr = 44100
        n_samples = int(sr * duration)
        if HAS_NUMPY:
            t = np.linspace(0, duration, n_samples, False)
            freqs = np.linspace(freq_start, freq_end, n_samples)
            phase = np.cumsum(2.0 * np.pi * freqs / sr)
            sig = np.sin(phase) if wave == "sine" else (np.sign(np.sin(phase)) * 0.6 + np.sin(phase) * 0.4)
            env = np.exp(-t * (6.0 / max(0.01, duration)))
            data = np.int16(sig * env * volume * 32767)
            return pygame.mixer.Sound(buffer=data.tobytes())
        else:
            buf = array.array("h")
            phase = 0.0
            for i in range(n_samples):
                ratio = i / max(1, n_samples)
                f = freq_start + (freq_end - freq_start) * ratio
                phase += 2.0 * math.pi * f / sr
                env = math.exp(-ratio * 6.0)
                val = math.sin(phase) * env * volume * 32767
                buf.append(int(max(-32767, min(32767, val))))
            return pygame.mixer.Sound(buffer=buf.tobytes())

    def _generate_all(self):
        self.sounds["hover"] = self._make_tone(420, 680, 0.04, 0.08, "sine")
        self.sounds["click"] = self._make_tone(190, 65, 0.085, 0.24, "sine")
        self.sounds["go"]    = self._make_tone(240, 880, 0.20, 0.22, "square")
        self.sounds["alert"] = self._make_tone(620, 310, 0.16, 0.22, "square")

    def play(self, name):
        if self.enabled and engine_cvars.get("sound_enabled", True) and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass


audio_fx = ProceduralAudio()

# =========================================================================
# 4. ПРУЖИННАЯ ФИЗИКА, ЧАСТИЦЫ (ТОЛЬКО ДЛЯ ГЛАВНОГО ОКНА) И ВИДЖЕТЫ UI
# =========================================================================
class Spring:
    def __init__(self, target=1.0, stiffness=260.0, damping=18.0):
        self.value = float(target)
        self.target = float(target)
        self.velocity = 0.0
        self.stiffness = stiffness
        self.damping = damping

    def impulse(self, force):
        self.velocity += force

    def update(self, dt):
        disp = self.value - self.target
        accel = -self.stiffness * disp - self.damping * self.velocity
        self.velocity += accel * dt
        self.value += self.velocity * dt
        return self.value


class Particle:
    def __init__(self, x, y, vx, vy, color, size=3.0, life=0.7, gravity=180.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity

    def update(self, dt):
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surf):
        ratio = max(0.0, self.life / max(0.001, self.max_life))
        alpha = int(255 * ratio)
        rad = max(1, int(self.size * (0.4 + 0.6 * ratio)))
        glow_s = pygame.Surface((rad * 4, rad * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_s, (*self.color, int(alpha * 0.35)), (rad * 2, rad * 2), rad * 2)
        pygame.draw.circle(glow_s, (*self.color, alpha), (rad * 2, rad * 2), rad)
        surf.blit(glow_s, (int(self.x - rad * 2), int(self.y - rad * 2)), special_flags=pygame.BLEND_ADD)


class UIEffectsManager:
    """Менеджер визуальных эффектов: блёстки снизу отображаются ТОЛЬКО в главном окне (HOME)."""
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.particles = []
        self.ambient_sparks = []
        self.ripples = []
        self.bokeh = [
            {
                "x": random.uniform(0, w),
                "y": random.uniform(TOPBAR_H, h),
                "r": random.uniform(28, 70),
                "vx": random.uniform(-10, 10),
                "vy": random.uniform(-8, 8),
                "col": random.choice([(24, 90, 52), (18, 78, 64), (36, 105, 48)])
            }
            for _ in range(10)
        ]
        self.bottom_glow = pygame.Surface((w, 120), pygame.SRCALPHA)
        for row in range(120):
            t = row / 120.0
            a = int((t ** 2.2) * 44)
            pygame.draw.line(self.bottom_glow, (46, 229, 108, a), (0, row), (w, row))

    def spawn_hover_sparks(self, rect, count=2):
        for _ in range(count):
            sx = random.uniform(rect.left, rect.right)
            sy = random.uniform(rect.top, rect.bottom)
            col = random.choice([UI_ACCENT_GREEN, UI_ACCENT_LIME, UI_ACCENT_CYAN])
            self.particles.append(Particle(
                sx, sy,
                random.uniform(-30, 30),
                random.uniform(-55, -18),
                col, size=2.1, life=random.uniform(0.28, 0.5), gravity=40.0
            ))

    def spawn_click_burst(self, x, y, color=UI_ACCENT_GREEN, count=14):
        self.ripples.append({"x": x, "y": y, "r": 4.0, "max_r": 75.0, "alpha": 190, "col": color})
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(55, 210)
            col = random.choice([color, UI_ACCENT_LIME, UI_ACCENT_CYAN, (255, 255, 255)])
            self.particles.append(Particle(
                x, y,
                math.cos(ang) * spd,
                math.sin(ang) * spd - 35.0,
                col, size=random.uniform(2.2, 3.8), life=random.uniform(0.35, 0.65), gravity=280.0
            ))

    def update(self, dt, emit_bottom_sparks=False):
        if emit_bottom_sparks:
            if len(self.ambient_sparks) < 75 and random.random() < 0.65:
                sx = random.uniform(0, self.w)
                col = random.choice([UI_ACCENT_GREEN, UI_ACCENT_LIME, UI_ACCENT_CYAN])
                self.ambient_sparks.append(Particle(
                    sx, self.h + 4,
                    random.uniform(-16, 16),
                    random.uniform(-82, -32),
                    col, size=random.uniform(1.8, 3.2), life=random.uniform(2.2, 4.0), gravity=-8.0
                ))
        else:
            # Очищаем фоновые блёстки вне главного окна
            self.ambient_sparks.clear()

        for b in self.bokeh:
            b["x"] = (b["x"] + b["vx"] * dt) % self.w
            b["y"] = (b["y"] + b["vy"] * dt) % self.h

        self.particles = [p for p in self.particles if p.update(dt)]
        self.ambient_sparks = [p for p in self.ambient_sparks if p.update(dt)]
        for rp in self.ripples:
            rp["r"] += 240.0 * dt
            rp["alpha"] = max(0, int(190 * (1.0 - rp["r"] / rp["max_r"])))
        self.ripples = [rp for rp in self.ripples if rp["r"] < rp["max_r"]]

    def draw_background_fx(self, surf, show_bottom_sparks=False):
        if show_bottom_sparks:
            surf.blit(self.bottom_glow, (0, self.h - 120))
            for b in self.bokeh:
                r = int(b["r"])
                bs = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(bs, (*b["col"], 22), (r, r), r)
                surf.blit(bs, (int(b["x"] - r), int(b["y"] - r)), special_flags=pygame.BLEND_ADD)

    def draw_foreground_fx(self, surf, show_bottom_sparks=False):
        if show_bottom_sparks:
            for p in self.ambient_sparks:
                p.draw(surf)
        for p in self.particles:
            p.draw(surf)
        for rp in self.ripples:
            rs = pygame.Surface((int(rp["r"] * 2 + 4), int(rp["r"] * 2 + 4)), pygame.SRCALPHA)
            c = int(rp["r"] + 2)
            pygame.draw.circle(rs, (*rp["col"], rp["alpha"]), (c, c), int(rp["r"]), 2)
            surf.blit(rs, (int(rp["x"] - c), int(rp["y"] - c)), special_flags=pygame.BLEND_ADD)


ui_fx = UIEffectsManager(BASE_W, BASE_H)


class AnimatedButton:
    def __init__(self, key_id, text, accent=UI_ACCENT_GREEN, is_primary=False):
        self.key_id = key_id
        self.text = text
        self.accent = accent
        self.is_primary = is_primary
        self.scale_spring = Spring(1.0, stiffness=320.0, damping=17.0)
        self.was_hovered = False

    def update_and_draw(self, surf, rect, mouse_pos, mouse_clicked, dt, now_ms, font_obj, enabled=True):
        hov = enabled and rect.collidepoint(mouse_pos)
        if hov and not self.was_hovered:
            self.scale_spring.impulse(0.85)
            audio_fx.play("hover")
        self.was_hovered = hov

        self.scale_spring.target = 1.035 if hov else 1.0
        clicked_now = False
        if hov and mouse_clicked:
            self.scale_spring.impulse(-1.6)
            audio_fx.play("go" if self.is_primary else "click")
            ui_fx.spawn_click_burst(mouse_pos[0], mouse_pos[1], self.accent, count=18 if self.is_primary else 10)
            clicked_now = True

        sc = max(0.90, min(1.12, self.scale_spring.update(dt)))
        bw = max(10, int(rect.w * sc))
        bh = max(10, int(rect.h * sc))
        btn_s = pygame.Surface((bw + 16, bh + 16), pygame.SRCALPHA)
        inner = pygame.Rect(8, 8, bw, bh)

        if hov or self.is_primary:
            pulse = 0.65 + 0.35 * math.sin(now_ms * 0.006)
            glow_a = int((55 if self.is_primary else 35) * pulse)
            pygame.draw.rect(btn_s, (*self.accent, glow_a), inner.inflate(8, 8), border_radius=10)

        if self.is_primary:
            pygame.draw.rect(btn_s, (34, 198, 92, 245) if hov else (26, 172, 78, 240), inner, border_radius=8)
        else:
            bg_c = (28, 46, 36, 240) if hov else (19, 30, 24, 225)
            pygame.draw.rect(btn_s, bg_c, inner, border_radius=8)

        border_c = UI_ACCENT_LIME if hov else self.accent
        pygame.draw.rect(btn_s, border_c, inner, 2, border_radius=8)
        txt_col = (8, 16, 11) if self.is_primary else (255, 255, 255)
        txt_s = font_obj.render(self.text, True, txt_col)
        btn_s.blit(txt_s, txt_s.get_rect(center=inner.center))
        surf.blit(btn_s, btn_s.get_rect(center=rect.center))
        return clicked_now


class ToggleSwitch:
    def __init__(self, label, state=True):
        self.label = label
        self.state = bool(state)
        self.pos_spring = Spring(1.0 if self.state else 0.0, stiffness=340.0, damping=19.0)

    def update_and_draw(self, surf, rect, mouse_pos, mouse_clicked, dt, font_obj):
        hov = rect.collidepoint(mouse_pos)
        pygame.draw.rect(surf, (23, 36, 29) if hov else UI_PANEL_CARD, rect, border_radius=8)
        pygame.draw.rect(surf, UI_ACCENT_GREEN if self.state else UI_BORDER_DIM, rect, 1, border_radius=8)
        surf.blit(font_obj.render(self.label, True, UI_TEXT_MAIN), (rect.x + 14, rect.y + 13))

        sw_r = pygame.Rect(rect.right - 68, rect.centery - 13, 52, 26)
        if hov and mouse_clicked:
            self.state = not self.state
            self.pos_spring.impulse(1.8 if self.state else -1.8)
            audio_fx.play("click")

        self.pos_spring.target = 1.0 if self.state else 0.0
        t = max(0.0, min(1.0, self.pos_spring.update(dt)))
        bg_c = (int(24 + t * 22), int(38 + t * 175), int(30 + t * 72))
        pygame.draw.rect(surf, bg_c, sw_r, border_radius=13)
        kx = int(sw_r.x + 13 + t * (sw_r.w - 26))
        pygame.draw.circle(surf, (255, 255, 255), (kx, sw_r.centery), 10)
        return self.state


# =========================================================================
# 5. ОТРИСОВКА КАРТОЧЕК И ЭЛЕМЕНТОВ ИНТЕРФЕЙСА
# =========================================================================
def draw_card(surface, rect, hovered=False, active=False, accent=UI_ACCENT_GREEN, show_checkmark=False):
    if hovered or active:
        pad = 5 if active else 3
        bloom = pygame.Surface((rect.w + pad * 2, rect.h + pad * 2), pygame.SRCALPHA)
        pygame.draw.rect(bloom, (*accent, 36 if active else 18), (0, 0, bloom.get_width(), bloom.get_height()), border_radius=10)
        surface.blit(bloom, (rect.x - pad, rect.y - pad), special_flags=pygame.BLEND_ADD)

    card_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    bg_col = (22, 35, 28, 240) if (hovered or active) else (15, 23, 19, 226)
    pygame.draw.rect(card_s, bg_col, (0, 0, rect.w, rect.h), border_radius=8)
    surface.blit(card_s, rect.topleft)

    b_col = accent if active else ((95, 165, 125) if hovered else UI_BORDER_DIM)
    pygame.draw.rect(surface, b_col, rect, 2 if active else 1, border_radius=8)
    if active:
        pygame.draw.rect(surface, accent, (rect.x, rect.y + 8, 3, max(4, rect.h - 16)), border_radius=2)
    if active and show_checkmark:
        cx, cy = rect.right - 16, rect.top + 16
        pygame.draw.circle(surface, accent, (cx, cy), 10)
        pygame.draw.lines(surface, (8, 16, 11), False, [(cx - 5, cy), (cx - 1, cy + 4), (cx + 5, cy - 4)], 2)


def draw_keycap_badge(surface, x, y, key_text, font_k, accent=UI_ACCENT_GREEN):
    tw, th = font_k.size(key_text)
    kw = max(24, tw + 12)
    kh = th + 6
    kr = pygame.Rect(x, y, kw, kh)
    pygame.draw.rect(surface, (10, 16, 13), kr.move(0, 2), border_radius=4)
    pygame.draw.rect(surface, (22, 36, 28), kr, border_radius=4)
    pygame.draw.rect(surface, accent, kr, 1, border_radius=4)
    txt_s = font_k.render(key_text, True, (245, 255, 248))
    surface.blit(txt_s, txt_s.get_rect(center=kr.center))
    return kw


def draw_status_badge(surface, x, y, w, h, label, value_str, dot_color, border_accent):
    br = pygame.Rect(x, y, w, h)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (18, 28, 23, 230), (0, 0, w, h), border_radius=6)
    surface.blit(s, (x, y))
    pygame.draw.rect(surface, border_accent, br, 1, border_radius=6)
    pygame.draw.circle(surface, dot_color, (x + 13, y + h // 2), 4)
    f_lbl = pygame.font.SysFont("arial", 12, bold=True)
    f_val = pygame.font.SysFont("consolas", 12, bold=True)
    surface.blit(f_lbl.render(label, True, UI_TEXT_MUTED), (x + 25, y + (h - 14) // 2))
    v_s = f_val.render(value_str, True, UI_TEXT_MAIN)
    surface.blit(v_s, (br.right - v_s.get_width() - 10, y + (h - 14) // 2))


def build_background(w, h):
    surf = pygame.Surface((w, h))
    surf.fill(UI_BG_DARK)
    for y in range(0, h, 4):
        for x in range((y // 4) % 2 * 2, w, 4):
            surf.set_at((x, y), (13, 20, 16))
    return surf


tactical_bg = build_background(BASE_W, BASE_H)


# =========================================================================
# 6. ПРОТОКОЛ MODBUS ASCII И СИСТЕМА ДИАГНОСТИКИ КОНТРОЛЛЕРА
# =========================================================================
class ModbusAsciiProtocol:
    @staticmethod
    def calc_lrc(payload_ascii: str) -> str:
        total = sum(ord(ch) for ch in payload_ascii) & 0xFF
        lrc = ((~total) + 1) & 0xFF
        return f"{lrc:02X}"

    @classmethod
    def verify_frame(cls, raw_line: str) -> bool:
        s = raw_line.strip()
        if not s.startswith(":") or len(s) < 7:
            return False
        body = s[1:-2]
        lrc_recv = s[-2:].upper()
        return cls.calc_lrc(body) == lrc_recv

    @classmethod
    def build_motor_frame(cls, slave_addr: int, motor_idx: int, speed_signed: int, line_ending="\r\n") -> str:
        addr_hex = f"{max(1, min(247, slave_addr)):02X}"
        func_hex = f"{max(1, min(99, motor_idx)):02X}"
        sign = "+" if speed_signed >= 0 else "-"
        spd_val = max(0, min(255, abs(int(speed_signed))))
        body = f"{addr_hex}{func_hex}{sign}{spd_val:02X}"
        return f":{body}{cls.calc_lrc(body)}{line_ending}"


class DiagnosticsMonitor:
    """Система диагностики, контроля радиоканала и журналов блока управления."""
    def __init__(self):
        self.ping_ms = 0
        self.crc_errors = 0
        self.link_alive = False
        self.last_heartbeat_ms = pygame.time.get_ticks()
        self.override_active = False
        self.status_text = "ОФФЛАЙН / СИМУЛЯЦИЯ"
        self.button_tx_log = [
            "[INIT] Журнал нажатий и команд радиомодуля готов",
        ]
        self.serial_rx_log = [
            "SYS_BOOT: EUROBOT_2027_CONTROLLER_READY",
            "WAITING_FOR_CONNECTION...",
        ]
        self.action_results_log = [
            "[OK] Ожидание подтверждения действий робота...",
        ]
        self.serial_monitor_lines = [
            "Arduino Serial Monitor готов к работе.",
        ]

    def log_button_tx(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.button_tx_log.append(f"[{ts}] TX: {msg}")
        if len(self.button_tx_log) > 22:
            self.button_tx_log.pop(0)

    def log_action_result(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.action_results_log.append(f"[{ts}] {msg}")
        if len(self.action_results_log) > 22:
            self.action_results_log.pop(0)

    def push_serial_rx(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.serial_rx_log.append(f"[{ts}] RX << {msg}")
        if len(self.serial_rx_log) > 22:
            self.serial_rx_log.pop(0)
        self.serial_monitor_lines.append(f"{ts} -> {msg}")
        if len(self.serial_monitor_lines) > 40:
            self.serial_monitor_lines.pop(0)

    def report_crc_error(self, raw_pkt):
        self.crc_errors += 1
        self.status_text = "ОШИБКА КОНТРОЛЬНОЙ СУММЫ LRC"
        self.log_action_result(f"ERR_LRC: Повреждён пакет '{raw_pkt[:18]}' (всего: {self.crc_errors})")
        audio_fx.play("alert")

    def trigger_emergency_stop(self, reason="РУЧНАЯ ОСТАНОВКА (ROBOT_STOP)"):
        self.override_active = True
        self.status_text = "АВАРИЙНАЯ ОСТАНОВКА"
        self.log_button_tx(f"STOP ({reason})")
        self.push_serial_rx("ACK: ROBOT_STOP ВЫПОЛНЕН")
        self.log_action_result("РОБОТ: Остановлен, ожидание ручных команд")
        audio_fx.play("alert")

    def update(self, now_ms, serial_connected):
        self.link_alive = serial_connected
        if serial_connected:
            elapsed = now_ms - self.last_heartbeat_ms
            self.ping_ms = min(999, max(4, elapsed // 8))
            if elapsed > 2500:
                self.status_text = "ВЫСОКАЯ ЗАДЕРЖКА СВЯЗИ"
        else:
            self.ping_ms = 0
            if not self.override_active:
                self.status_text = "ОФФЛАЙН / СИМУЛЯЦИЯ"


diag = DiagnosticsMonitor()


# =========================================================================
# 7. ПОЛЕ EUROBOT 2027 (THE LEGEND OF CAMELOT) — 3000×2000 ММ
# =========================================================================
FIELD_W, FIELD_H = 1000, 600


def draw_aruco_marker(surf, rect, marker_id=13):
    pygame.draw.rect(surf, (250, 250, 250), rect)
    pygame.draw.rect(surf, (15, 18, 20), rect, 1)
    inner = rect.inflate(-max(2, rect.w // 4), -max(2, rect.h // 4))
    pygame.draw.rect(surf, (15, 18, 20), inner)
    if inner.w >= 6:
        cw = max(1, inner.w // 3)
        ch = max(1, inner.h // 3)
        bits = [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)] if marker_id == 13 else [(1, 0), (0, 1), (2, 1), (1, 2)]
        for bx, by in bits:
            pygame.draw.rect(surf, (250, 250, 250), (inner.x + bx * cw, inner.y + by * ch, cw, ch))


def draw_eurobot_2027_field(surf, w, h):
    sx = w / 3000.0
    sy = h / 2000.0

    def X(mm): return int(round(mm * sx))
    def Y(mm): return int(round(mm * sy))
    def R(x_mm, y_mm, w_mm, h_mm): return pygame.Rect(X(x_mm), Y(y_mm), max(1, X(w_mm)), max(1, Y(h_mm)))

    COL_GRASS        = (64, 128, 56)
    COL_GRASS_GRID   = (54, 112, 48)
    COL_TEAM_BLUE    = (18, 98, 168)
    COL_COURT_YELLOW = (206, 152, 18)
    COL_COURT_BLUE   = (124, 152, 184)
    COL_THRONE_STONE = (132, 136, 142)
    COL_MOAT_WATER   = (24, 108, 196)
    COL_MOAT_SHORE   = (184, 116, 54)
    COL_STABLE_BROWN = (176, 104, 42)
    COL_RAMPART_GRAY = (156, 160, 166)
    COL_BORDER_RAL   = (186, 182, 172)

    surf.fill(COL_GRASS)
    font_grid = pygame.font.SysFont("consolas", max(8, Y(32)))
    for gx_mm in range(0, 3001, 100):
        px = X(gx_mm)
        maj = (gx_mm % 500 == 0)
        pygame.draw.line(surf, (86, 154, 78) if maj else COL_GRASS_GRID, (px, 0), (px, h), 1)
        if maj and 0 < gx_mm < 3000:
            surf.blit(font_grid.render(str(gx_mm), True, (220, 240, 220)), (px + 2, Y(24)))
    for gy_mm in range(0, 2001, 100):
        py = Y(gy_mm)
        maj = (gy_mm % 500 == 0)
        pygame.draw.line(surf, (86, 154, 78) if maj else COL_GRASS_GRID, (0, py), (w, py), 1)
        if maj and 0 < gy_mm < 2000:
            surf.blit(font_grid.render(str(gy_mm), True, (220, 240, 220)), (X(24), py + 2))

    pygame.draw.line(surf, (235, 242, 245), (X(1500), 0), (X(1500), h), 1)

    left_moat_outer = [
        (X(420), Y(160)), (X(820), Y(220)), (X(1080), Y(540)),
        (X(1135), Y(1000)), (X(1080), Y(1460)), (X(820), Y(1780)),
        (X(420), Y(1840)), (X(420), Y(1600)), (X(790), Y(1350)),
        (X(870), Y(1000)), (X(790), Y(650)), (X(420), Y(400))
    ]
    right_moat_outer = [(w - px, py) for (px, py) in left_moat_outer]
    pygame.draw.polygon(surf, COL_MOAT_SHORE, [(px + X(26), py) for px, py in left_moat_outer])
    pygame.draw.polygon(surf, COL_MOAT_SHORE, [(px - X(26), py) for px, py in right_moat_outer])
    pygame.draw.polygon(surf, COL_MOAT_WATER, left_moat_outer)
    pygame.draw.polygon(surf, COL_MOAT_WATER, right_moat_outer)

    for bridge_x_mm in (1000, 1840):
        br = R(bridge_x_mm, 810, 160, 380)
        pygame.draw.rect(surf, (152, 92, 46), br)
        for plank_y in range(830, 1180, 35):
            pygame.draw.line(surf, (105, 60, 28), (br.left, Y(plank_y)), (br.right, Y(plank_y)), 1)
        pygame.draw.rect(surf, (14, 58, 155), br, 2)

    left_courtyard = [
        (X(0), Y(250)), (X(590), Y(250)), (X(855), Y(620)),
        (X(855), Y(1380)), (X(590), Y(1750)), (X(0), Y(1750))
    ]
    right_courtyard = [(w - px, py) for (px, py) in left_courtyard]
    pygame.draw.polygon(surf, COL_COURT_YELLOW, left_courtyard)
    pygame.draw.polygon(surf, COL_COURT_BLUE, right_courtyard)

    throne_left = R(0, 750, 500, 500)
    throne_right = R(2500, 750, 500, 500)
    pygame.draw.rect(surf, COL_THRONE_STONE, throne_left)
    pygame.draw.rect(surf, (245, 195, 25), throne_left, max(2, X(20)))
    pygame.draw.rect(surf, COL_THRONE_STONE, throne_right)
    pygame.draw.rect(surf, COL_TEAM_BLUE, throne_right, max(2, X(20)))

    stables = [
        (R(0, 0, 450, 250), (245, 195, 25)),
        (R(0, 1750, 450, 250), (245, 195, 25)),
        (R(2550, 0, 450, 250), COL_TEAM_BLUE),
        (R(2550, 1750, 450, 250), COL_TEAM_BLUE),
    ]
    for sr, tc in stables:
        pygame.draw.rect(surf, COL_STABLE_BROWN, sr)
        pygame.draw.rect(surf, tc, sr, max(2, X(16)))

    left_towers_mm = [
        (230, 285), (600, 355), (850, 680),
        (850, 1320), (600, 1645), (230, 1715),
    ]
    right_towers_mm = [(3000 - tx, ty) for (tx, ty) in left_towers_mm]

    def draw_wall_segment(x1, y1, x2, y2):
        cx_m, cy_m = (x1 + x2) * 0.5, (y1 + y2) * 0.5
        ang = -math.degrees(math.atan2(y2 - y1, x2 - x1)) + 90.0
        ww, wh = max(4, X(145)), max(8, Y(390))
        ws = pygame.Surface((ww, wh), pygame.SRCALPHA)
        pygame.draw.rect(ws, COL_RAMPART_GRAY, (0, 0, ww, wh), border_radius=2)
        pygame.draw.rect(ws, (75, 80, 86), (0, 0, ww, wh), 1, border_radius=2)
        rw = pygame.transform.rotate(ws, ang)
        surf.blit(rw, rw.get_rect(center=(X(cx_m), Y(cy_m))))

    for i in range(5):
        draw_wall_segment(*left_towers_mm[i], *left_towers_mm[i + 1])
        draw_wall_segment(*right_towers_mm[i], *right_towers_mm[i + 1])

    t_rad = max(5, X(100))
    for tx, ty in left_towers_mm + right_towers_mm:
        pygame.draw.circle(surf, COL_RAMPART_GRAY, (X(tx), Y(ty)), t_rad)
        pygame.draw.circle(surf, (65, 70, 76), (X(tx), Y(ty)), t_rad, 2)

    nav_top = [
        (X(180), Y(215)), (X(660), Y(215)), (X(1180), Y(565)),
        (X(1820), Y(565)), (X(2340), Y(215)), (X(2820), Y(215))
    ]
    nav_bot = [(px, h - py) for (px, py) in nav_top]
    pygame.draw.lines(surf, (15, 18, 20), False, nav_top, max(4, Y(42)))
    pygame.draw.lines(surf, (248, 248, 248), False, nav_top, max(2, Y(18)))
    pygame.draw.lines(surf, (15, 18, 20), False, nav_bot, max(4, Y(42)))
    pygame.draw.lines(surf, (248, 248, 248), False, nav_bot, max(2, Y(18)))

    for ax_mm, ay_mm in [(560, 520), (560, 1480), (2440, 520), (2440, 1480)]:
        draw_aruco_marker(surf, R(ax_mm - 55, ay_mm - 55, 110, 110), marker_id=42)

    emblem_r = R(1230, 810, 540, 380)
    pygame.draw.rect(surf, (206, 178, 122), emblem_r, border_radius=6)
    pygame.draw.rect(surf, (130, 95, 45), emblem_r, 2, border_radius=6)
    cx_e, cy_e = emblem_r.center
    f_sub = pygame.font.SysFont("georgia", max(8, Y(38)), italic=True)
    f_main = pygame.font.SysFont("georgia", max(11, Y(76)), bold=True)
    surf.blit(f_sub.render("The legend of", True, (42, 28, 18)), (cx_e - X(90), emblem_r.top + Y(48)))
    surf.blit(f_main.render("CAMELOT", True, (168, 28, 22)), (cx_e - X(135), emblem_r.centery - Y(15)))

    pygame.draw.rect(surf, COL_BORDER_RAL, (0, 0, w, h), max(3, X(22)))


floor_cache = {}


def get_floor_surface(mat_key):
    if mat_key not in floor_cache:
        s = pygame.Surface((FIELD_W, FIELD_H))
        if mat_key == "eurobot2027":
            draw_eurobot_2027_field(s, FIELD_W, FIELD_H)
        else:
            s.fill((22, 32, 26))
            for gx in range(0, FIELD_W, 100):
                pygame.draw.line(s, (36, 54, 44), (gx, 0), (gx, FIELD_H), 1)
            for gy in range(0, FIELD_H, 100):
                pygame.draw.line(s, (36, 54, 44), (0, gy), (FIELD_W, gy), 1)
        floor_cache[mat_key] = s
    return floor_cache[mat_key]


# =========================================================================
# 8. ФИЗИКА РОБОТА (ZERO DRIFT)
# =========================================================================
class ZeroDriftRobotPhysics:
    def __init__(self):
        self.vx = 0.0
        self.vy = 0.0
        self.omega = 0.0
        self.wheel_spin_phases = {}
        self.wheel_loads = {}

    def reset(self):
        self.vx = self.vy = self.omega = 0.0
        self.wheel_spin_phases.clear()
        self.wheel_loads.clear()

    def step(self, pos_vec, theta_rad, motors_cfg, motor_target_omega, dt, field_objects, crab_override_dir=0.0):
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
            fx_loc = v_rim * math.cos(alpha_rad)
            fy_loc = v_rim * math.sin(alpha_rad)
            if w_type == "standard":
                fy_loc *= 0.12

            sum_vx_loc += fx_loc
            sum_vy_loc += fy_loc
            x_loc = float(m["x"])
            y_loc = -float(m["y"])
            r_sq = max(900.0, x_loc * x_loc + y_loc * y_loc)
            sum_omega += (x_loc * fy_loc - y_loc * fx_loc) / r_sq

        if active_wheels == 0 and abs(crab_override_dir) < 1e-4:
            self.vx = self.vy = self.omega = 0.0
            return pos_vec, theta_rad

        scale_factor = 1.0 / max(1.0, total_wheels * 0.52)
        v_loc_x = sum_vx_loc * scale_factor
        v_loc_y = sum_vy_loc * scale_factor
        omega_now = sum_omega * (1.25 / max(1.0, total_wheels * 0.45))

        if abs(crab_override_dir) > 1e-4:
            if omni_count >= 2:
                avg_w = sum(abs(float(motor_target_omega.get(m["id"], 0.0))) for m in motors_cfg) / max(1, total_wheels)
                avg_r = sum(float(m.get("radius", 22.0)) for m in motors_cfg) / max(1, total_wheels)
                v_loc_x = 0.0
                v_loc_y = crab_override_dir * (avg_w * avg_r * 0.72 * (omni_count / float(total_wheels)))
                omega_now = 0.0
            else:
                v_loc_y = 0.0
                omega_now = 0.0

        cos_t = math.cos(theta_rad)
        sin_t = math.sin(theta_rad)
        vx_world = v_loc_x * cos_t - v_loc_y * sin_t
        vy_world = v_loc_x * sin_t + v_loc_y * cos_t
        self.vx, self.vy, self.omega = vx_world, vy_world, omega_now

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
    cx, cy = preferred_pos
    for radius in range(0, 460, 20):
        steps = 1 if radius == 0 else max(8, int(2 * math.pi * radius / 20))
        for s in range(steps):
            ang = 2.0 * math.pi * s / steps
            tx = int(cx + math.cos(ang) * radius)
            ty = int(cy + math.sin(ang) * radius)
            if not (55 <= tx <= FIELD_W - 55 and 55 <= ty <= FIELD_H - 55):
                continue
            tr_box = pygame.Rect(0, 0, 74, 74)
            tr_box.center = (tx, ty)
            if not any(tr_box.colliderect(o["rect"]) for o in field_objs):
                return pygame.math.Vector2(tx, ty)
    return pygame.math.Vector2(85, 300)


# =========================================================================
# 9. ФАЙЛОВАЯ СИСТЕМА (.TXT): demo, sessions, robot, fields, mcu
# =========================================================================
DIRS = {
    "demo":     "demo",
    "sessions": "sessions",
    "robot":    "robot",
    "fields":   "fields",
    "mcu":      "mcu",
}
for d_path in DIRS.values():
    os.makedirs(d_path, exist_ok=True)


def default_modules():
    return [
        {"id": "HC-12", "type": "HC-12", "name": "HC-12 Радиомодуль", "x": 0, "y": -20, "pins": {"TXD": None, "RXD": None, "SET": None}},
        {"id": "L298N_1", "type": "L298N", "name": "L298N Драйвер моторов", "x": 0, "y": 20, "pins": {"ENA": None, "IN1": None, "IN2": None, "IN3": None, "IN4": None, "ENB": None}},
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
                "x": cx_px + off_x - 14, "y": cy_px - 10, "w": 28, "h": 20,
                "type": "box", "mat": "stone_box", "aruco_id": 13,
            })
    return objs


def save_robot_txt(robot_cfg, filename=None):
    if not filename:
        safe = "".join(c if c.isalnum() else "_" for c in robot_cfg["name"])[:24]
        filename = f"{safe}.txt"
    path = os.path.join(DIRS["robot"], filename)
    lines = [
        "# REM_ROBOT_CONFIG_V2",
        f"NAME={robot_cfg['name']}",
        f"SHAPE={robot_cfg.get('shape', 'rect')}",
        "[MOTORS]",
    ]
    for m in robot_cfg.get("motors", []):
        lines.append(f"MOTOR={m['id']},{m['x']},{m['y']},{m.get('wheel','omni')},{m.get('angle',0)},{m.get('radius',22)}")
    lines.append("[MODULES]")
    for mod in robot_cfg.get("modules", []):
        pins_str = ";".join(f"{pk}:{'' if pv is None else pv}" for pk, pv in mod.get("pins", {}).items())
        lines.append(f"MODULE={mod['id']},{mod['type']},{mod['name']},{mod['x']},{mod['y']},{pins_str}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    robot_cfg["_filename"] = filename
    return filename


def load_robots_from_txt():
    res = []
    for fn in sorted(os.listdir(DIRS["robot"])):
        if not fn.endswith(".txt"):
            continue
        p = os.path.join(DIRS["robot"], fn)
        try:
            with open(p, "r", encoding="utf-8") as f:
                cfg = {"name": fn[:-4], "shape": "rect", "motors": [], "modules": [], "_filename": fn}
                for ln in f:
                    ln = ln.strip()
                    if ln.startswith("NAME="):
                        cfg["name"] = ln[5:]
                    elif ln.startswith("SHAPE="):
                        cfg["shape"] = ln[6:]
                    elif ln.startswith("MOTOR="):
                        parts = ln[6:].split(",")
                        if len(parts) >= 6:
                            cfg["motors"].append({
                                "id": int(parts[0]), "x": float(parts[1]), "y": float(parts[2]),
                                "wheel": parts[3], "angle": float(parts[4]), "radius": float(parts[5]),
                            })
                    elif ln.startswith("MODULE="):
                        parts = ln[7:].split(",", 5)
                        if len(parts) >= 6:
                            pins_dict = {}
                            for kv in parts[5].split(";"):
                                if ":" in kv:
                                    pk, pv = kv.split(":", 1)
                                    pins_dict[pk] = int(pv) if pv.isdigit() else None
                            cfg["modules"].append({
                                "id": parts[0], "type": parts[1], "name": parts[2],
                                "x": float(parts[3]), "y": float(parts[4]), "pins": pins_dict,
                            })
                if not cfg["modules"]:
                    cfg["modules"] = default_modules()
                if cfg["motors"]:
                    res.append(cfg)
        except Exception:
            pass
    if not res:
        defaults = [
            {"name": "Eurobot 4WD Omni", "shape": "rect",
             "motors": [
                 {"id": 1, "x": 36, "y": -44, "wheel": "omni", "angle": 0, "radius": 22},
                 {"id": 2, "x": 36, "y": 44,  "wheel": "omni", "angle": 0, "radius": 22},
                 {"id": 3, "x": -36, "y": -44, "wheel": "omni", "angle": 0, "radius": 22},
                 {"id": 4, "x": -36, "y": 44,  "wheel": "omni", "angle": 0, "radius": 22},
             ],
             "modules": default_modules()},
            {"name": "Eurobot 2WD Standard", "shape": "square",
             "motors": [
                 {"id": 1, "x": 0, "y": -44, "wheel": "standard", "angle": 0, "radius": 22},
                 {"id": 2, "x": 0, "y": 44,  "wheel": "standard", "angle": 0, "radius": 22},
             ],
             "modules": default_modules()},
        ]
        for idx, d in enumerate(defaults):
            save_robot_txt(d, f"robot_{idx+1}.txt")
            res.append(d)
    return res


def save_field_txt(field_cfg, filename=None):
    if not filename:
        safe = "".join(c if c.isalnum() else "_" for c in field_cfg["name"])[:24]
        filename = f"{safe}.txt"
    path = os.path.join(DIRS["fields"], filename)
    lines = [
        "# REM_FIELD_CONFIG_V1",
        f"NAME={field_cfg['name']}",
        f"FLOOR={field_cfg.get('floor_mat', 'eurobot2027')}",
        "[OBJECTS]",
    ]
    for o in field_cfg.get("objects", []):
        lines.append(f"OBJ={o['x']},{o['y']},{o['w']},{o['h']},{o['type']},{o.get('mat','stone_box')},{o.get('aruco_id',13)}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    field_cfg["_filename"] = filename
    return filename


def load_fields_from_txt():
    res = []
    for fn in sorted(os.listdir(DIRS["fields"])):
        if not fn.endswith(".txt"):
            continue
        p = os.path.join(DIRS["fields"], fn)
        try:
            with open(p, "r", encoding="utf-8") as f:
                cfg = {"name": fn[:-4], "floor_mat": "eurobot2027", "objects": [], "_filename": fn}
                for ln in f:
                    ln = ln.strip()
                    if ln.startswith("NAME="):
                        cfg["name"] = ln[5:]
                    elif ln.startswith("FLOOR="):
                        cfg["floor_mat"] = ln[6:]
                    elif ln.startswith("OBJ="):
                        pts = ln[4:].split(",")
                        if len(pts) >= 7:
                            cfg["objects"].append({
                                "x": int(pts[0]), "y": int(pts[1]), "w": int(pts[2]), "h": int(pts[3]),
                                "type": pts[4], "mat": pts[5], "aruco_id": int(pts[6])
                            })
                res.append(cfg)
        except Exception:
            pass
    if not res:
        eb = {"name": "Eurobot 2027 (Camelot)", "floor_mat": "eurobot2027", "objects": create_eurobot_2027_stones()}
        tr_f = {
            "name": "Тренировочный полигон", "floor_mat": "metal",
            "objects": [
                {"x": 240, "y": 140, "w": 40, "h": 260, "type": "wall", "mat": "brick", "aruco_id": 0},
                {"x": 720, "y": 180, "w": 40, "h": 260, "type": "wall", "mat": "brick", "aruco_id": 0},
                {"x": 460, "y": 260, "w": 44, "h": 44, "type": "box", "mat": "stone_box", "aruco_id": 13},
            ]
        }
        save_field_txt(eb, "eurobot_2027_camelot.txt")
        save_field_txt(tr_f, "training_arena.txt")
        res = [eb, tr_f]
    return res


def save_demo_txt(demo_name, events_list, filename=None):
    if not filename:
        filename = f"demo_{time.strftime('%Y%m%d_%H%M%S')}.txt"
    path = os.path.join(DIRS["demo"], filename)
    lines = [
        "# REM_DEMO_RECORD_V1",
        f"TITLE={demo_name}",
        f"CREATED={time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"COUNT={len(events_list)}",
        "[FRAMES]",
    ]
    for ev in events_list:
        m_str = ";".join(f"{k}:{v}" for k, v in ev.get("motors", {}).items())
        a_str = ";".join(f"{k}:{v}" for k, v in ev.get("acts", {}).items())
        fr_str = "|".join(fr.strip() for fr in ev.get("frames", []))
        lines.append(f"STEP={ev['t_ms']}|{m_str}|{a_str}|{fr_str}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return filename


def load_demos_from_txt():
    res = []
    for fn in sorted(os.listdir(DIRS["demo"]), reverse=True):
        if not fn.endswith(".txt"):
            continue
        p = os.path.join(DIRS["demo"], fn)
        try:
            with open(p, "r", encoding="utf-8") as f:
                raw_text = f.read()
            d_obj = {"filename": fn, "title": fn[:-4], "created": "", "events": [], "raw_text": raw_text}
            for ln in raw_text.splitlines():
                ln = ln.strip()
                if ln.startswith("TITLE="):
                    d_obj["title"] = ln[6:]
                elif ln.startswith("CREATED="):
                    d_obj["created"] = ln[8:]
                elif ln.startswith("STEP="):
                    pts = ln[5:].split("|", 3)
                    if len(pts) >= 3:
                        t_ms = int(pts[0])
                        motors = {}
                        if pts[1]:
                            for kv in pts[1].split(";"):
                                if ":" in kv:
                                    k, v = kv.split(":", 1)
                                    motors[k] = int(v)
                        acts = {}
                        if pts[2]:
                            for kv in pts[2].split(";"):
                                if ":" in kv:
                                    k, v = kv.split(":", 1)
                                    acts[k] = int(v)
                        frames = pts[3].split("|") if len(pts) > 3 and pts[3] else []
                        d_obj["events"].append({"t_ms": t_ms, "motors": motors, "acts": acts, "frames": frames})
            res.append(d_obj)
        except Exception:
            pass
    if not res:
        sample_events = [
            {"t_ms": 0,    "motors": {"1": 210, "2": 210, "3": 210, "4": 210}, "acts": {"1": 0, "2": 0, "3": 0}, "frames": [":0101+D22C", ":0102+D22B"]},
            {"t_ms": 900,  "motors": {"1": -180, "2": 180, "3": -180, "4": 180}, "acts": {"1": 0, "2": 0, "3": 0}, "frames": [":0101-B44A", ":0102+B449"]},
            {"t_ms": 1500, "motors": {"1": 210, "2": 210, "3": 210, "4": 210}, "acts": {"1": 1, "2": 0, "3": 0}, "frames": [":0111+D21C"]},
            {"t_ms": 2300, "motors": {"1": 0, "2": 0, "3": 0, "4": 0}, "acts": {"1": 0, "2": 0, "3": 0}, "frames": [":0121+00DD"]},
        ]
        save_demo_txt("Автономный выезд из Тронного Зала", sample_events, "demo_camelot_start.txt")
        return load_demos_from_txt()
    return res


saved_robots = load_robots_from_txt()
saved_fields = load_fields_from_txt()
saved_demos = load_demos_from_txt()
active_robot_idx = 0
active_field_idx = 0


# =========================================================================
# 10. ЖУРНАЛ СЕССИЙ СИСТЕМЫ (ЗАПИСЬ ВСЕХ ДЕЙСТВИЙ В sessions/*.txt)
# =========================================================================
class CommandSessionRecorder:
    def __init__(self):
        self.sessions = []
        self.current_filename = f"session_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        self.current_header = f"========= {time.strftime('%Y-%m-%d %H:%M:%S')} ========="
        self.current_commands = [
            f"open_window {BASE_W}x{BASE_H}",
            "init_audio_engine",
            "load_configs robot fields demo",
            "tab_open HOME",
        ]
        self.active_drive_cmd = None
        self.active_drive_start_ms = 0
        self.load_all_from_dir()
        self.save_current_session()

    def load_all_from_dir(self):
        loaded = []
        for fn in sorted(os.listdir(DIRS["sessions"]), reverse=True):
            if not fn.endswith(".txt") or fn == self.current_filename:
                continue
            p = os.path.join(DIRS["sessions"], fn)
            try:
                with open(p, "r", encoding="utf-8") as f:
                    parsed = self.parse_script_text(f.read())
                    parsed["filename"] = fn
                    loaded.append(parsed)
            except Exception:
                pass
        self.sessions = [{
            "filename": self.current_filename,
            "header": self.current_header,
            "commands": self.current_commands,
        }] + loaded

    def save_current_session(self):
        p = os.path.join(DIRS["sessions"], self.current_filename)
        try:
            with open(p, "w", encoding="utf-8") as f:
                f.write(self.format_session_script(self.sessions[0]))
        except Exception:
            pass

    def record(self, cmd_str: str):
        c = cmd_str.strip().rstrip(";")
        if not c:
            return
        self.current_commands.append(c)
        self.save_current_session()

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
        header = f"========= {time.strftime('%Y-%m-%d %H:%M:%S')} ========="
        body_parts = []
        for ln in lines:
            if ln.startswith("===") and ln.endswith("==="):
                header = ln
            else:
                body_parts.append(ln)
        cmds = [c.strip() for c in " ".join(body_parts).split(";") if c.strip()]
        return {"header": header, "commands": cmds}


cmd_recorder = CommandSessionRecorder()


# =========================================================================
# 11. ТАЙМЕР МАТЧА И ПОДСЧЁТ БАЛЛОВ
# =========================================================================
class MatchTimerAndScore:
    def __init__(self, duration_sec=100.0):
        self.duration_sec = duration_sec
        self.remaining_sec = duration_sec
        self.running = False
        self.score = 0

    def toggle(self):
        self.running = not self.running
        cmd_recorder.record("timer_start" if self.running else "timer_pause")

    def reset(self):
        self.running = False
        self.remaining_sec = self.duration_sec
        cmd_recorder.record("timer_reset")

    def add_score(self, delta: int):
        self.score = max(0, self.score + int(delta))
        cmd_recorder.record(f"score_add {delta:+d}")

    def update(self, dt):
        if self.running:
            self.remaining_sec = max(0.0, self.remaining_sec - dt)
            if self.remaining_sec <= 0.0:
                self.running = False
                cmd_recorder.record("timer_finished")


match_tracker = MatchTimerAndScore(100.0)


# =========================================================================
# 12. КОНСОЛЬ РАЗРАБОТЧИКА (КОМАНДЫ ДЛЯ ВСЕГО)
# =========================================================================
class DeveloperConsole:
    def __init__(self):
        self.is_open = False
        self.input_text = ""
        self.logs = [
            "REM // КОНСОЛЬ УПРАВЛЕНИЯ (Нажмите '=' для открытия/закрытия)",
            "Команды: help | tab <name> | lang <ru|en> | robot_stop | ping_robot | move <dir> <cm> | score_add <n> | speed_mode <1..3>",
        ]
        self.font = pygame.font.SysFont("consolas", 13, bold=True)

    def log(self, msg):
        self.logs.append(str(msg))
        if len(self.logs) > 10:
            self.logs.pop(0)

    def handle_event(self, event, ctx):
        if event.type != pygame.KEYDOWN:
            return False
        if event.unicode == "=" or event.key == pygame.K_EQUALS:
            self.is_open = not self.is_open
            cmd_recorder.record("console_open" if self.is_open else "console_close")
            audio_fx.play("click")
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
            self.log("tab [HOME|PLAY|CFG_ROBOT|CFG_FIELD|MCU|RECORDS|CC|EXPLORER|SETTINGS], lang [ru|en], fullscreen, match_start, match_exit")
            self.log("robot_stop, ping_robot, move [fwd|rev|left|right] [cm], timer_toggle, timer_reset, score_add [n], respawn, clear")
        elif cmd == "tab" and len(parts) > 1:
            t_name = parts[1].upper()
            if t_name in ("HOME", "PLAY", "CFG_ROBOT", "CFG_FIELD", "MCU", "RECORDS", "CC", "EXPLORER", "SETTINGS"):
                ctx["set_tab"](t_name)
                self.log(f"Открыта вкладка: {t_name}")
            else:
                self.log(f"Неизвестная вкладка: {t_name}")
        elif cmd == "lang" and len(parts) > 1:
            lg = parts[1].lower()
            if lg in ("ru", "en"):
                engine_cvars["lang"] = lg
                self.log(f"Язык переключён на: {lg.upper()}")
        elif cmd == "fullscreen":
            toggle_fullscreen()
        elif cmd == "match_start":
            ctx["launch_match"]()
        elif cmd == "match_exit":
            ctx["exit_match"]()
        elif cmd == "robot_stop":
            diag.trigger_emergency_stop("КОМАНДА КОНСОЛИ: ROBOT_STOP")
            ctx["send_cmd"]("ROBOT_STOP", "АВАРИЙНАЯ ОСТАНОВКА ВЫПОЛНЕНА")
        elif cmd == "ping_robot":
            diag.push_serial_rx("PONG: СВЯЗЬ СТАБИЛЬНА, МОТОРЫ ГОТОВЫ")
            diag.log_action_result("РОБОТ: Ответ на запрос связи получен")
            self.log("PONG: Связь с роботом подтверждена.")
        elif cmd == "move" and len(parts) >= 2:
            direction = parts[1].upper()
            cm = parts[2] if len(parts) > 2 else "5"
            ctx["send_cmd"](f"MOVE_{direction}_{cm}CM", f"РОБОТ: Проехал {cm} см ({direction})")
        elif cmd == "timer_toggle":
            match_tracker.toggle()
        elif cmd == "timer_reset":
            match_tracker.reset()
        elif cmd == "clear":
            self.logs.clear()
        elif cmd == "respawn":
            ctx["respawn"]()
        elif cmd == "speed_mode" and len(parts) > 1:
            try:
                apply_speed_mode(int(parts[1]))
            except ValueError:
                pass
        elif cmd == "score_add" and len(parts) > 1:
            try:
                match_tracker.add_score(int(parts[1]))
            except ValueError:
                pass
        elif cmd == "close_window":
            ctx["quit"]()
        else:
            self.log(f"Неизвестная команда: '{cmd}'. Введите help")

    def draw(self, surface):
        if not self.is_open:
            return
        panel = pygame.Surface((BASE_W, 215), pygame.SRCALPHA)
        panel.fill((8, 13, 11, 236))
        pygame.draw.line(panel, UI_ACCENT_GREEN, (0, 213), (BASE_W, 213), 2)
        surface.blit(panel, (0, TOPBAR_H))
        surface.blit(self.font.render("REM // КОНСОЛЬ РАЗРАБОТЧИКА И УПРАВЛЕНИЯ", True, UI_ACCENT_GREEN), (14, TOPBAR_H + 6))
        for idx, line in enumerate(self.logs[-8:]):
            surface.blit(self.font.render(line, True, UI_TEXT_MAIN), (14, TOPBAR_H + 26 + idx * 17))
        pygame.draw.rect(surface, (18, 28, 23), (12, TOPBAR_H + 178, BASE_W - 24, 26), border_radius=5)
        pygame.draw.rect(surface, UI_ACCENT_GREEN, (12, TOPBAR_H + 178, BASE_W - 24, 26), 1, border_radius=5)
        surface.blit(self.font.render(f"> {self.input_text}_", True, UI_ACCENT_LIME), (18, TOPBAR_H + 182))


dev_console = DeveloperConsole()


# =========================================================================
# 13. SERIAL-ПОРТЫ (РАДИОМОДУЛЬ ПК И ARDUINO)
# =========================================================================
def scan_serial_ports():
    if not HAS_SERIAL:
        return ["COM3", "COM4", "COM5"]
    ports = [p.device for p in serial.tools.list_ports.comports()]
    return ports if ports else ["COM3", "COM4"]


available_ports = scan_serial_ports()
robot_com_port = available_ports[0]
remote_com_port = available_ports[1] if len(available_ports) > 1 else available_ports[0]
SerialRobotObj = None
SerialRemoteObj = None
BAUD_OPTIONS = [9600, 19200, 38400, 57600, 115200]


# =========================================================================
# 14. ОТРИСОВКА РОБОТА (ВКЛЮЧАЯ HC-12 И L298N) И ПУЛЬТА УПРАВЛЕНИЯ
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
        diag = 1 if (m_x * m_y) >= 0 else -1
        step_px = 9 * ss
        phase_shift = int(((spin_phase / math.tau) * step_px) % step_px)
        for base_rx in range(-step_px, sw + step_px, step_px):
            rx = base_rx + phase_shift
            pts = ([(rx, wheel_y + 15 * ss), (rx + 5 * ss, wheel_y + 2 * ss), (rx + 9 * ss, wheel_y + 2 * ss), (rx + 4 * ss, wheel_y + 15 * ss)]
                   if diag > 0 else
                   [(rx, wheel_y + 2 * ss), (rx + 5 * ss, wheel_y + 15 * ss), (rx + 9 * ss, wheel_y + 15 * ss), (rx + 4 * ss, wheel_y + 2 * ss)])
            pygame.draw.polygon(surf, (22, 26, 32), pts)
    else:
        pygame.draw.rect(surf, (34, 38, 46), (0, wheel_y, sw, 17 * ss), border_radius=3 * ss)
    return surf


def render_robot_config_surface(cfg, scale=1.0, spin_phases=None, motor_loads=None, show_modules=True):
    ss = 2 if engine_cvars["r_hd_supersample"] else 1
    base_size = 196
    surf = pygame.Surface((base_size * ss, base_size * ss), pygame.SRCALPHA)
    cx, cy = (base_size * ss) // 2, (base_size * ss) // 2
    shape = cfg.get("shape", "square")
    font_m = pygame.font.SysFont("arial", 11 * ss, bold=True)

    if shape == "square":
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), 3 * ss, border_radius=12 * ss)
    elif shape == "circle":
        pygame.draw.circle(surf, (195, 218, 240, 235), (cx, cy), 56 * ss)
        pygame.draw.circle(surf, (95, 125, 155), (cx, cy), 56 * ss, 3 * ss)
    else:
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), 3 * ss, border_radius=12 * ss)

    pygame.draw.polygon(surf, UI_ACCENT_GREEN, [(cx + 52 * ss, cy), (cx + 38 * ss, cy - 8 * ss), (cx + 38 * ss, cy + 8 * ss)])

    # Отрисовка установленных электронных модулей (HC-12, L298N)
    if show_modules:
        for mod in cfg.get("modules", []):
            mx = cx + int(mod["x"] * ss)
            my = cy + int(mod["y"] * ss)
            if mod["type"] == "HC-12":
                mr = pygame.Rect(mx - 18 * ss, my - 10 * ss, 36 * ss, 20 * ss)
                pygame.draw.rect(surf, (24, 92, 168), mr, border_radius=3 * ss)
                pygame.draw.rect(surf, (120, 210, 255), mr, max(1, ss), border_radius=3 * ss)
                lbl = font_m.render("HC-12", True, (255, 255, 255))
                surf.blit(lbl, lbl.get_rect(center=mr.center))
            elif mod["type"] == "L298N":
                mr = pygame.Rect(mx - 22 * ss, my - 14 * ss, 44 * ss, 28 * ss)
                pygame.draw.rect(surf, (175, 42, 42), mr, border_radius=3 * ss)
                pygame.draw.rect(surf, (255, 160, 120), mr, max(1, ss), border_radius=3 * ss)
                lbl = font_m.render("L298N", True, (255, 255, 255))
                surf.blit(lbl, lbl.get_rect(center=mr.center))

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
        pygame.draw.circle(surf, (14, 22, 18), m_rect.center, 11 * ss)
        ring_c = UI_ACCENT_LIME if load_v > 0.1 else (UI_ACCENT_GREEN if w_type == "omni" else UI_ACCENT_GOLD)
        pygame.draw.circle(surf, ring_c, m_rect.center, 11 * ss, max(1, ss))
        num_txt = font_m.render(f"M{m_id}", True, (255, 255, 255))
        surf.blit(num_txt, num_txt.get_rect(center=m_rect.center))

    fw, fh = max(1, int(base_size * scale)), max(1, int(base_size * scale))
    return pygame.transform.smoothscale(surf, (fw, fh))


def build_fixed_remote_buttons(robot_cfg):
    num_motors = max(2, min(5, len(robot_cfg.get("motors", []))))
    fwd_keys = ["1", "2", "3", "4", "5"]
    rev_keys = ["q", "w", "e", "r", "t"]
    buttons = [
        {"x": 58, "y": 44, "key": "up", "label": "▲", "kind": "drive", "action": "fwd"},
        {"x": 24, "y": 78, "key": "left", "label": "◄", "kind": "drive", "action": "tank_left"},
        {"x": 92, "y": 78, "key": "right", "label": "►", "kind": "drive", "action": "tank_right"},
        {"x": 58, "y": 112, "key": "down", "label": "▼", "kind": "drive", "action": "rev"},
        {"x": 38, "y": 156, "key": "[", "label": "◄C", "kind": "drive", "action": "crab_left"},
        {"x": 78, "y": 156, "key": "]", "label": "C►", "kind": "drive", "action": "crab_right"},
    ]
    for i in range(num_motors):
        bx = 142 + i * 32
        buttons.append({"x": bx, "y": 44, "key": fwd_keys[i], "label": fwd_keys[i].upper(), "kind": "motor", "motor_idx": i, "dir": 1})
        buttons.append({"x": bx, "y": 80, "key": rev_keys[i], "label": rev_keys[i].upper(), "kind": "motor", "motor_idx": i, "dir": -1})
    return buttons


# =========================================================================
# 15. ШРИФТЫ, СОСТОЯНИЯ И ВИДЖЕТЫ
# =========================================================================
clock = pygame.time.Clock()
font_title = pygame.font.SysFont("arial", 21, bold=True)
font_card  = pygame.font.SysFont("arial", 15, bold=True)
font_btn   = pygame.font.SysFont("arial", 20, bold=True)
font_hud   = pygame.font.SysFont("arial", 13, bold=True)
font_mono  = pygame.font.SysFont("consolas", 13, bold=True)

btn_launch_go   = AnimatedButton("launch", tr("btn_launch"), accent=UI_ACCENT_GREEN, is_primary=True)
btn_mcu_upload  = AnimatedButton("mcu_go", tr("btn_upload_fw"), accent=UI_ACCENT_GREEN, is_primary=True)
toggle_sound    = ToggleSwitch("Звуковые уведомления интерфейса", True)
toggle_score    = ToggleSwitch("Панель подсчёта баллов в матче", True)

programm_run = True
game_state = "MENU"
menu_tab = "HOME"
nav_indicator_y = float(TOPBAR_H + 10)

mcu_subtab = "CODE"          # CODE | SERIAL | CONTROL
mcu_code_sel_idx = 0
serial_input_text = ""

explorer_folder = "robot"
explorer_sel_idx = 0
selected_session_idx = 0
cc_editor_text = cmd_recorder.format_session_script(cmd_recorder.sessions[0])
selected_record_idx = 0
rec_editor_text = saved_demos[0]["raw_text"] if saved_demos else ""

draft_robot = copy.deepcopy(saved_robots[0])
selected_draft_item = None   # ("motor", idx) или ("module", idx)
drag_draft_item = None

# Режим «Коррекция подключений» (увеличенный робот + ввод пинов Arduino Nano)
pin_modal_open = False
pin_zoom_module_idx = None
pin_input_active_key = None
pin_input_text = ""
pin_validation_msg = ""
pin_zoom_spring = Spring(1.0, stiffness=260.0, damping=18.0)

# Окно выбора COM-порта для загрузки кода
upload_com_modal_open = False
upload_selected_port = robot_com_port

draft_field = copy.deepcopy(saved_fields[0])
drag_field_obj = None

is_recording_demo = False
is_playing_demo = False
demo_record_start_ms = 0
demo_play_start_ms = 0
recorded_demo_events = copy.deepcopy(saved_demos[0]["events"]) if saved_demos else []
demo_play_cursor = 0

robot_pos = pygame.math.Vector2(85, 300)
robot_theta = 0.0
live_field_objects = []

toast_text = ""
toast_timer = 0
load_start_ticks = 0
mouse_was_pressed = False


def show_toast(msg):
    global toast_text, toast_timer
    toast_text = msg
    toast_timer = pygame.time.get_ticks()


def set_menu_tab(new_tab):
    global menu_tab, selected_record_idx, rec_editor_text, selected_session_idx, cc_editor_text
    if menu_tab != new_tab:
        menu_tab = new_tab
        cmd_recorder.record(f"tab_open {new_tab}")
        audio_fx.play("click")
        if menu_tab == "RECORDS":
            saved_demos[:] = load_demos_from_txt()
            if saved_demos:
                selected_record_idx = 0
                rec_editor_text = saved_demos[0]["raw_text"]
        elif menu_tab == "CC":
            cmd_recorder.load_all_from_dir()
            selected_session_idx = 0
            cc_editor_text = cmd_recorder.format_session_script(cmd_recorder.sessions[0])


def respawn_robot_safely():
    global robot_pos, robot_theta
    robot_physics.reset()
    cur_fld = saved_fields[active_field_idx]
    pref = (85, 300) if cur_fld.get("floor_mat") == "eurobot2027" else (FIELD_W // 2, FIELD_H // 2)
    robot_pos = find_safe_spawn_position(live_field_objects, pref)
    robot_theta = 0.0
    cmd_recorder.record("robot_respawn")


def launch_match_with_demo(auto_play_demo=False):
    global game_state, load_start_ticks, is_playing_demo, demo_play_start_ms, demo_play_cursor
    game_state = "LOADING"
    load_start_ticks = pygame.time.get_ticks()
    cmd_recorder.record(f"match_start demo={int(auto_play_demo)}")
    if auto_play_demo and recorded_demo_events:
        is_playing_demo = True
        demo_play_start_ms = load_start_ticks + 650
        demo_play_cursor = 0
    else:
        is_playing_demo = False


def send_radio_command(tx_cmd, result_msg):
    diag.log_button_tx(tx_cmd)
    diag.push_serial_rx(f"TX >> {tx_cmd}")
    diag.log_action_result(result_msg)
    cmd_recorder.record(f"radio_tx {tx_cmd}")
    if SerialRobotObj is not None and SerialRobotObj.is_open:
        try:
            SerialRobotObj.write((tx_cmd + "\r\n").encode("ascii"))
        except Exception as e:
            diag.log_action_result(f"TX_ERR: {e}")


def poll_serial_ports(now_ms):
    if SerialRobotObj is not None and SerialRobotObj.is_open:
        try:
            while SerialRobotObj.in_waiting > 0:
                raw = SerialRobotObj.readline().decode("utf-8", errors="ignore").strip()
                if raw:
                    diag.last_heartbeat_ms = now_ms
                    diag.push_serial_rx(raw)
                    diag.log_action_result(f"RX: {raw}")
                    if raw.startswith(":") and not ModbusAsciiProtocol.verify_frame(raw):
                        diag.report_crc_error(raw)
        except Exception as e:
            diag.log_action_result(f"SERIAL_ROBOT_ERR: {e}")

    if SerialRemoteObj is not None and SerialRemoteObj.is_open:
        try:
            while SerialRemoteObj.in_waiting > 0:
                rcmd = SerialRemoteObj.readline().decode("utf-8", errors="ignore").strip().upper()
                if rcmd:
                    diag.push_serial_rx(f"[ARDUINO REMOTE] -> {rcmd}")
                    if rcmd == "STOP":
                        diag.trigger_emergency_stop("СИГНАЛ STOP С ПУЛЬТА ARDUINO")
                    elif rcmd in ("LEFT", "RIGHT", "FWD", "REV"):
                        send_radio_command(f"MANUAL_{rcmd}", f"Выполнено: {rcmd}")
        except Exception as e:
            diag.log_action_result(f"SERIAL_REMOTE_ERR: {e}")


def draw_grid_bg(surface, rect):
    pygame.draw.rect(surface, (13, 21, 17), rect, border_radius=8)
    for gx in range(rect.left, rect.right, 20):
        col = (28, 48, 38) if (gx - rect.left) % 100 == 0 else (19, 32, 25)
        pygame.draw.line(surface, col, (gx, rect.top), (gx, rect.bottom), 1)
    for gy in range(rect.top, rect.bottom, 20):
        col = (28, 48, 38) if (gy - rect.top) % 100 == 0 else (19, 32, 25)
        pygame.draw.line(surface, col, (rect.left, gy), (rect.right, gy), 1)
    pygame.draw.rect(surface, UI_BORDER_DIM, rect, 1, border_radius=8)


def all_module_pins_configured(robot_cfg):
    mods = robot_cfg.get("modules", [])
    if not mods:
        return False
    for mod in mods:
        for pv in mod.get("pins", {}).values():
            if pv is None:
                return False
    return True


def draw_topbar(surface, fps_val, telemetry_str, mouse_pos, mouse_clicked):
    global programm_run
    bar_r = pygame.Rect(0, 0, BASE_W, TOPBAR_H)
    pygame.draw.rect(surface, (7, 11, 9), bar_r)
    pygame.draw.line(surface, UI_ACCENT_GREEN, (0, TOPBAR_H - 1), (BASE_W, TOPBAR_H - 1), 1)
    pygame.draw.circle(surface, UI_ACCENT_GREEN, (15, TOPBAR_H // 2), 5)
    t_s = pygame.font.SysFont("arial", 13, bold=True).render("REM // EUROBOT 2027 — ROBOT EMULATOR MODIFICATED", True, UI_TEXT_MAIN)
    surface.blit(t_s, (28, 9))
    if engine_cvars["cl_showfps"]:
        info_s = pygame.font.SysFont("consolas", 12, bold=True).render(f"FPS:{int(fps_val)} | {telemetry_str}", True, UI_ACCENT_LIME)
        surface.blit(info_s, (BASE_W - info_s.get_width() - 115, 10))

    btn_fs = pygame.Rect(BASE_W - 102, 5, 30, 24)
    btn_min = pygame.Rect(BASE_W - 68, 5, 28, 24)
    btn_cls = pygame.Rect(BASE_W - 36, 5, 28, 24)
    for br, lbl, bg_h in [(btn_fs, "⛶", UI_ACCENT_EMERALD), (btn_min, "—", (32, 52, 42)), (btn_cls, "✕", UI_ACCENT_RED)]:
        hov = br.collidepoint(mouse_pos)
        pygame.draw.rect(surface, bg_h if hov else (18, 28, 23), br, border_radius=4)
        pygame.draw.rect(surface, UI_BORDER_DIM, br, 1, border_radius=4)
        ls = pygame.font.SysFont("arial", 12, bold=True).render(lbl, True, (255, 255, 255))
        surface.blit(ls, ls.get_rect(center=br.center))

    if btn_fs.collidepoint(mouse_pos) and mouse_clicked:
        audio_fx.play("click")
        cmd_recorder.record("toggle_fullscreen")
        toggle_fullscreen()
    elif btn_min.collidepoint(mouse_pos) and mouse_clicked:
        cmd_recorder.record("minimize_window")
        pygame.display.iconify()
    elif btn_cls.collidepoint(mouse_pos) and mouse_clicked:
        cmd_recorder.record("close_window")
        programm_run = False


# =========================================================================
# 16. ГЛАВНЫЙ ЦИКЛ ПРИЛОЖЕНИЯ
# =========================================================================
while programm_run:
    dt = clock.tick(engine_cvars["fps_max"]) / 1000.0
    dt_clamped = min(0.05, dt) if dt > 0 else 0.016
    now_ms = pygame.time.get_ticks()

    mouse_pos = get_scaled_mouse_pos()
    mouse_state = pygame.mouse.get_pressed()
    mouse_left = mouse_state[0]
    mouse_clicked = mouse_left and not mouse_was_pressed
    mouse_was_pressed = mouse_left
    window_active = pygame.key.get_focused()
    keys_pressed = pygame.key.get_pressed()

    # Обновляем переводы кнопок при смене языка
    btn_launch_go.text = tr("btn_launch")
    btn_mcu_upload.text = tr("btn_upload_fw")

    is_home_screen = (game_state == "MENU" and menu_tab == "HOME")
    ui_fx.update(dt_clamped, emit_bottom_sparks=is_home_screen)
    poll_serial_ports(now_ms)
    diag.update(now_ms, bool(SerialRobotObj and SerialRobotObj.is_open))

    ctx = {
        "respawn": respawn_robot_safely,
        "send_cmd": send_radio_command,
        "set_tab": set_menu_tab,
        "launch_match": lambda: launch_match_with_demo(False),
        "exit_match": lambda: globals().__setitem__("game_state", "MENU"),
        "quit": lambda: globals().__setitem__("programm_run", False),
    }

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            cmd_recorder.record("close_window")
            programm_run = False
            continue
        if event.type == pygame.VIDEORESIZE and not is_fullscreen:
            screen = pygame.display.set_mode((max(800, event.w), max(500, event.h)), pygame.RESIZABLE)
        if dev_console.handle_event(event, ctx):
            continue
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            drag_draft_item = None
            drag_field_obj = None
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11:
                toggle_fullscreen()
                cmd_recorder.record("toggle_fullscreen")
                continue

            # Ввод номера пина Arduino Nano в модальном окне «Коррекция подключений»
            if pin_modal_open and pin_input_active_key is not None and pin_zoom_module_idx is not None:
                if event.key == pygame.K_RETURN:
                    ok, pin_num, msg = validate_arduino_nano_pin(pin_input_text)
                    if ok:
                        draft_robot["modules"][pin_zoom_module_idx]["pins"][pin_input_active_key] = pin_num
                        pin_validation_msg = f"OK: назначен пин {msg} ({pin_num})"
                        cmd_recorder.record(f"pin_set {draft_robot['modules'][pin_zoom_module_idx]['id']}.{pin_input_active_key}={pin_num}")
                        pin_input_active_key = None
                        pin_input_text = ""
                    else:
                        pin_validation_msg = msg
                    continue
                elif event.key == pygame.K_BACKSPACE:
                    pin_input_text = pin_input_text[:-1]
                    continue
                elif event.key == pygame.K_ESCAPE:
                    pin_input_active_key = None
                    pin_input_text = ""
                    continue
                elif event.unicode and (event.unicode.isalnum()):
                    pin_input_text += event.unicode
                    continue

            if game_state == "MENU" and menu_tab in ("CC", "RECORDS") and not pin_modal_open and not upload_com_modal_open:
                if event.key == pygame.K_BACKSPACE:
                    if menu_tab == "CC":
                        cc_editor_text = cc_editor_text[:-1]
                    else:
                        rec_editor_text = rec_editor_text[:-1]
                    continue
                elif event.key == pygame.K_RETURN:
                    if menu_tab == "CC":
                        cc_editor_text += "\n"
                    else:
                        rec_editor_text += "\n"
                    continue
                elif event.unicode and event.unicode.isprintable():
                    if menu_tab == "CC":
                        cc_editor_text += event.unicode
                    else:
                        rec_editor_text += event.unicode
                    continue

            if game_state == "MENU" and menu_tab == "MCU" and mcu_subtab == "SERIAL" and not pin_modal_open:
                if event.key == pygame.K_RETURN and serial_input_text.strip():
                    msg_tx = serial_input_text.strip()
                    serial_input_text = ""
                    send_radio_command(msg_tx, f"SERIAL TX: {msg_tx}")
                    continue
                elif event.key == pygame.K_BACKSPACE:
                    serial_input_text = serial_input_text[:-1]
                    continue
                elif event.unicode and event.unicode.isprintable():
                    serial_input_text += event.unicode
                    continue

            if game_state == "MENU" and menu_tab == "MCU" and mcu_subtab == "CONTROL":
                if event.key == pygame.K_LEFT:
                    send_radio_command("MOVE_LEFT_2CM", "РОБОТ: Проехал 2 см влево")
                elif event.key == pygame.K_RIGHT:
                    send_radio_command("MOVE_RIGHT_2CM", "РОБОТ: Проехал 2 см вправо")
                elif event.key == pygame.K_UP:
                    send_radio_command("MOVE_FWD_5CM", "РОБОТ: Проехал 5 см вперёд")
                elif event.key == pygame.K_DOWN:
                    send_radio_command("MOVE_REV_5CM", "РОБОТ: Проехал 5 см назад")
                elif event.key == pygame.K_SPACE:
                    diag.trigger_emergency_stop("КЛАВИША ПРОБЕЛ")

            if game_state == "GAME":
                if event.key == pygame.K_r:
                    is_recording_demo = not is_recording_demo
                    is_playing_demo = False
                    cmd_recorder.record("demo_record_start" if is_recording_demo else "demo_record_stop")
                    if is_recording_demo:
                        recorded_demo_events.clear()
                        demo_record_start_ms = now_ms
                        show_toast("● ЗАПИСЬ МАРШРУТА СТАРТОВАЛА")
                    else:
                        fn = save_demo_txt(f"Запись полигона ({len(recorded_demo_events)} шагов)", recorded_demo_events)
                        saved_demos[:] = load_demos_from_txt()
                        show_toast(f"Сохранено в demo/{fn}")
                elif event.key == pygame.K_p and recorded_demo_events:
                    is_recording_demo = False
                    is_playing_demo = not is_playing_demo
                    cmd_recorder.record("demo_play_toggle")
                    demo_play_start_ms = now_ms
                    demo_play_cursor = 0
                elif event.key == pygame.K_t:
                    match_tracker.toggle()

    # =====================================================================
    # ГЛАВНОЕ МЕНЮ
    # =====================================================================
    if game_state == "MENU":
        virtual_screen.blit(tactical_bg, (0, 0))
        ui_fx.draw_background_fx(virtual_screen, show_bottom_sparks=is_home_screen)

        nav_w = 92
        nav_panel = pygame.Surface((nav_w, BASE_H - TOPBAR_H), pygame.SRCALPHA)
        nav_panel.fill((11, 18, 14, 244))
        virtual_screen.blit(nav_panel, (0, TOPBAR_H))
        pygame.draw.line(virtual_screen, UI_BORDER_DIM, (nav_w, TOPBAR_H), (nav_w, BASE_H), 1)

        nav_buttons = [
            {"id": "HOME",      "y": TOPBAR_H + 10,  "hint": tr("nav_home")},
            {"id": "PLAY",      "y": TOPBAR_H + 84,  "hint": tr("nav_play")},
            {"id": "CFG_ROBOT", "y": TOPBAR_H + 158, "hint": tr("nav_robot")},
            {"id": "CFG_FIELD", "y": TOPBAR_H + 232, "hint": tr("nav_field")},
            {"id": "MCU",       "y": TOPBAR_H + 306, "hint": tr("nav_mcu")},
            {"id": "RECORDS",   "y": TOPBAR_H + 380, "hint": tr("nav_records")},
            {"id": "CC",        "y": TOPBAR_H + 454, "hint": tr("nav_cc")},
            {"id": "EXPLORER",  "y": TOPBAR_H + 528, "hint": tr("nav_explorer")},
            {"id": "SETTINGS",  "y": TOPBAR_H + 602, "hint": tr("nav_settings")},
        ]

        target_nav_y = next((nb["y"] for nb in nav_buttons if nb["id"] == menu_tab), TOPBAR_H + 10)
        nav_indicator_y += (target_nav_y - nav_indicator_y) * min(1.0, dt_clamped * 18.0)
        pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, (0, int(nav_indicator_y) + 6, 4, 48), border_radius=2)

        for nb in nav_buttons:
            base_nb = pygame.Rect(10, nb["y"], 72, 58)
            is_act = (menu_tab == nb["id"])
            is_hov = base_nb.collidepoint(mouse_pos) and not pin_modal_open and not upload_com_modal_open
            if is_hov and mouse_clicked:
                set_menu_tab(nb["id"])
            if is_act or is_hov:
                draw_card(virtual_screen, base_nb, hovered=is_hov, active=is_act, accent=UI_ACCENT_GREEN)
            cx, cy = base_nb.centerx, base_nb.centery - 7
            c_ico = (255, 255, 255) if is_act else (UI_ACCENT_LIME if is_hov else UI_TEXT_MUTED)
            if nb["id"] == "HOME":
                pygame.draw.polygon(virtual_screen, c_ico, [(cx, cy - 11), (cx - 11, cy), (cx + 11, cy)], 2)
                pygame.draw.rect(virtual_screen, c_ico, (cx - 7, cy, 14, 10), 2)
            elif nb["id"] == "PLAY":
                pygame.draw.circle(virtual_screen, c_ico, (cx, cy), 12, 2)
                pygame.draw.polygon(virtual_screen, c_ico, [(cx - 3, cy - 5), (cx - 3, cy + 5), (cx + 6, cy)])
            elif nb["id"] == "CFG_ROBOT":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 9, cy - 5, 18, 12), 2, border_radius=3)
                pygame.draw.line(virtual_screen, c_ico, (cx, cy - 5), (cx, cy - 11), 2)
            elif nb["id"] == "CFG_FIELD":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 10, cy - 9, 20, 18), 2)
                pygame.draw.line(virtual_screen, c_ico, (cx, cy - 9), (cx, cy + 9), 1)
            elif nb["id"] == "MCU":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 8, cy - 8, 16, 16), 2, border_radius=2)
            elif nb["id"] == "RECORDS":
                pygame.draw.circle(virtual_screen, UI_ACCENT_RED if is_act else c_ico, (cx, cy), 8)
            elif nb["id"] == "CC":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 10, cy - 8, 20, 16), 2, border_radius=2)
            elif nb["id"] == "EXPLORER":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 11, cy - 6, 22, 14), 2, border_radius=2)
            elif nb["id"] == "SETTINGS":
                pygame.draw.circle(virtual_screen, c_ico, (cx, cy), 8, 2)
                pygame.draw.circle(virtual_screen, c_ico, (cx, cy), 3)
            lbl = pygame.font.SysFont("arial", 9, bold=True).render(nb["hint"], True, c_ico)
            virtual_screen.blit(lbl, lbl.get_rect(center=(cx, base_nb.bottom - 10)))

        work_x = nav_w + 22
        base_y = TOPBAR_H + 16
        work_w = BASE_W - work_x - 22

        # -----------------------------------------------------------------
        # 1. HOME (ГЛАВНОЕ ОКНО — ЕДИНСТВЕННОЕ МЕСТО С БЛЁСТКАМИ ВНИЗУ)
        # -----------------------------------------------------------------
        if menu_tab == "HOME":
            float_y = math.sin(now_ms * 0.003) * 2.5
            virtual_screen.blit(font_title.render(tr("home_title"), True, UI_ACCENT_LIME), (work_x, int(base_y + float_y)))
            virtual_screen.blit(font_hud.render(tr("home_sub"), True, UI_TEXT_MUTED), (work_x, base_y + 28))

            view_area = pygame.Rect(work_x, base_y + 56, 730, 580)
            draw_card(virtual_screen, view_area, hovered=view_area.collidepoint(mouse_pos), active=True, accent=UI_ACCENT_GREEN)
            cur_r = saved_robots[active_robot_idx]
            demo_spin = {m["id"]: (now_ms * 0.004) for m in cur_r["motors"]}
            demo_load = {m["id"]: (0.45 + 0.45 * math.sin(now_ms * 0.003 + i)) for i, m in enumerate(cur_r["motors"])}
            r_showcase = render_robot_config_surface(cur_r, 2.35, spin_phases=demo_spin, motor_loads=demo_load)
            virtual_screen.blit(r_showcase, r_showcase.get_rect(center=view_area.center))

            stat_box = pygame.Rect(work_x + 748, base_y + 56, work_w - 748, 500)
            draw_card(virtual_screen, stat_box, hovered=stat_box.collidepoint(mouse_pos))
            virtual_screen.blit(font_card.render(tr("status_title"), True, UI_ACCENT_GREEN), (stat_box.x + 16, stat_box.y + 16))
            bx_in, bw_in = stat_box.x + 14, stat_box.w - 28
            cur_f = saved_fields[active_field_idx]
            draw_status_badge(virtual_screen, bx_in, stat_box.y + 48, bw_in, 32, "ШАССИ:", cur_r["name"][:20], UI_ACCENT_GREEN, UI_BORDER_DIM)
            draw_status_badge(virtual_screen, bx_in, stat_box.y + 86, bw_in, 32, "МОТОРЫ:", f"{len(cur_r['motors'])} ШТ.", UI_ACCENT_LIME, UI_BORDER_DIM)
            draw_status_badge(virtual_screen, bx_in, stat_box.y + 124, bw_in, 32, "МОДУЛИ:", f"{len(cur_r.get('modules', []))} ШТ.", UI_ACCENT_CYAN, UI_BORDER_DIM)
            draw_status_badge(virtual_screen, bx_in, stat_box.y + 162, bw_in, 32, "ПОЛЕ:", cur_f["name"][:20], UI_ACCENT_GOLD, UI_BORDER_DIM)
            draw_status_badge(virtual_screen, bx_in, stat_box.y + 200, bw_in, 32, "ARDUINO:", robot_com_port if (SerialRobotObj and SerialRobotObj.is_open) else "ОФФЛАЙН", UI_ACCENT_GREEN if (SerialRobotObj and SerialRobotObj.is_open) else UI_ACCENT_RED, UI_BORDER_DIM)

            virtual_screen.blit(font_hud.render("БЫСТРЫЕ КЛАВИШИ:", True, UI_ACCENT_GREEN), (bx_in, stat_box.y + 252))
            f_kc = pygame.font.SysFont("consolas", 11, bold=True)
            for row_k, (k_str, desc_str) in enumerate([
                ("▲ ▼ ◄ ►", "Движение / Разворот"),
                ("[ / ]", "Боковой ход (Omni)"),
                ("R / P", "Запись и повтор маршрута"),
                ("=", "Открыть консоль команд"),
                ("F11", "Полноэкранный режим"),
            ]):
                yk = stat_box.y + 278 + row_k * 32
                wk = draw_keycap_badge(virtual_screen, bx_in, yk, k_str, f_kc, UI_ACCENT_GREEN)
                virtual_screen.blit(font_hud.render(desc_str, True, UI_TEXT_MAIN), (bx_in + wk + 10, yk + 4))

        # -----------------------------------------------------------------
        # 2. PLAY
        # -----------------------------------------------------------------
        elif menu_tab == "PLAY":
            virtual_screen.blit(font_title.render("ВЫБОР РОБОТА И ПОЛЯ", True, UI_TEXT_MAIN), (work_x, base_y))
            virtual_screen.blit(font_card.render("1. ВЫБЕРИТЕ ШАССИ РОБОТА:", True, UI_ACCENT_GREEN), (work_x, base_y + 38))
            for i, r_cfg in enumerate(saved_robots[:5]):
                c_rect = pygame.Rect(work_x + i * 224, base_y + 68, 210, 250)
                is_hov = c_rect.collidepoint(mouse_pos)
                is_sel = (active_robot_idx == i)
                if is_hov and mouse_clicked:
                    active_robot_idx = i
                    cmd_recorder.record(f"select_robot {r_cfg['name']}")
                    audio_fx.play("click")
                draw_card(virtual_screen, c_rect, hovered=is_hov, active=is_sel, accent=UI_ACCENT_GREEN, show_checkmark=True)
                r_img = render_robot_config_surface(r_cfg, 0.85)
                virtual_screen.blit(r_img, r_img.get_rect(center=(c_rect.centerx, c_rect.y + 92)))
                t_name = font_card.render(r_cfg["name"][:20], True, UI_TEXT_MAIN)
                virtual_screen.blit(t_name, t_name.get_rect(center=(c_rect.centerx, c_rect.y + 185)))
                badge_r = pygame.Rect(c_rect.centerx - 55, c_rect.y + 208, 110, 28)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if is_sel else (24, 38, 30), badge_r, border_radius=5)
                bt = font_hud.render("ВЫБРАНО" if is_sel else "ВЫБРАТЬ", True, (8, 16, 11) if is_sel else (255, 255, 255))
                virtual_screen.blit(bt, bt.get_rect(center=badge_r.center))

            virtual_screen.blit(font_card.render("2. ВЫБЕРИТЕ ПОЛЕ ДЛЯ МАТЧА:", True, UI_ACCENT_GREEN), (work_x, base_y + 340))
            for f_i, f_cfg in enumerate(saved_fields[:4]):
                f_rect = pygame.Rect(work_x + f_i * 280, base_y + 370, 266, 220)
                is_hov = f_rect.collidepoint(mouse_pos)
                is_sel = (active_field_idx == f_i)
                if is_hov and mouse_clicked:
                    active_field_idx = f_i
                    cmd_recorder.record(f"select_field {f_cfg['name']}")
                    audio_fx.play("click")
                draw_card(virtual_screen, f_rect, hovered=is_hov, active=is_sel, accent=UI_ACCENT_GREEN, show_checkmark=True)
                mini_f = pygame.transform.smoothscale(get_floor_surface(f_cfg.get("floor_mat", "eurobot2027")), (236, 140))
                virtual_screen.blit(mini_f, (f_rect.x + 15, f_rect.y + 16))
                fn_t = font_card.render(f_cfg["name"][:24], True, UI_TEXT_MAIN)
                virtual_screen.blit(fn_t, fn_t.get_rect(center=(f_rect.centerx, f_rect.y + 184)))

        # -----------------------------------------------------------------
        # 3. CFG_ROBOT (HC-12, L298N, ПЕРЕМЕЩЕНИЕ, КОРРЕКЦИЯ ПОДКЛЮЧЕНИЙ)
        # -----------------------------------------------------------------
        elif menu_tab == "CFG_ROBOT":
            virtual_screen.blit(font_title.render(tr("robot_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            left_p = pygame.Rect(work_x, base_y + 42, 250, 620)
            draw_card(virtual_screen, left_p)

            b_add_m = pygame.Rect(left_p.x + 14, left_p.y + 18, 222, 38)
            b_add_hc = pygame.Rect(left_p.x + 14, left_p.y + 66, 222, 38)
            b_add_l2 = pygame.Rect(left_p.x + 14, left_p.y + 114, 222, 38)
            b_pin_corr = pygame.Rect(left_p.x + 14, left_p.y + 174, 222, 44)

            for br, lbl, col in [
                (b_add_m, "+ ДОБАВИТЬ МОТОР", (26, 46, 36)),
                (b_add_hc, "+ ДОБАВИТЬ HC-12", (24, 62, 108)),
                (b_add_l2, "+ ДОБАВИТЬ L298N", (112, 34, 34)),
                (b_pin_corr, tr("btn_pin_corr"), UI_ACCENT_EMERALD),
            ]:
                pygame.draw.rect(virtual_screen, col, br, border_radius=6)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, br, 1, border_radius=6)
                ts = font_hud.render(lbl, True, (255, 255, 255))
                virtual_screen.blit(ts, ts.get_rect(center=br.center))

            if b_add_m.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open and len(draft_robot["motors"]) < 5:
                used = {m["id"] for m in draft_robot["motors"]}
                nid = next(i for i in range(1, 99) if i not in used)
                draft_robot["motors"].append({"id": nid, "x": 0, "y": 0, "wheel": "omni", "angle": 0, "radius": 22})
                selected_draft_item = ("motor", len(draft_robot["motors"]) - 1)
                cmd_recorder.record(f"robot_add_motor M{nid}")

            if b_add_hc.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                idx_hc = sum(1 for m in draft_robot.get("modules", []) if m["type"] == "HC-12") + 1
                draft_robot.setdefault("modules", []).append({
                    "id": f"HC-12_{idx_hc}", "type": "HC-12", "name": f"HC-12 Радиомодуль #{idx_hc}",
                    "x": 0, "y": -20, "pins": {"TXD": None, "RXD": None, "SET": None}
                })
                cmd_recorder.record(f"robot_add_module HC-12_{idx_hc}")
                show_toast("Добавлен передатчик HC-12")

            if b_add_l2.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                idx_l2 = sum(1 for m in draft_robot.get("modules", []) if m["type"] == "L298N") + 1
                draft_robot.setdefault("modules", []).append({
                    "id": f"L298N_{idx_l2}", "type": "L298N", "name": f"L298N Драйвер #{idx_l2}",
                    "x": 0, "y": 20, "pins": {"ENA": None, "IN1": None, "IN2": None, "IN3": None, "IN4": None, "ENB": None}
                })
                cmd_recorder.record(f"robot_add_module L298N_{idx_l2}")
                show_toast("Добавлен драйвер L298N")

            if b_pin_corr.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                pin_modal_open = True
                pin_zoom_module_idx = None
                pin_input_active_key = None
                pin_validation_msg = "Нажмите на любой модуль (HC-12 / L298N) для приближения и настройки пинов"
                cmd_recorder.record("open_pin_correction")

            virtual_screen.blit(font_hud.render("Перетаскивайте моторы и", True, UI_TEXT_MUTED), (left_p.x + 14, left_p.y + 240))
            virtual_screen.blit(font_hud.render("модули мышью по сетке.", True, UI_TEXT_MUTED), (left_p.x + 14, left_p.y + 258))

            if selected_draft_item is not None:
                kind_s, idx_s = selected_draft_item
                if kind_s == "motor" and 0 <= idx_s < len(draft_robot["motors"]):
                    cm = draft_robot["motors"][idx_s]
                    virtual_screen.blit(font_mono.render(f"M{cm['id']} (X:{int(cm['x'])}, Y:{int(cm['y'])})", True, UI_ACCENT_LIME), (left_p.x + 14, left_p.y + 300))
                    b_wt = pygame.Rect(left_p.x + 14, left_p.y + 328, 222, 36)
                    b_del = pygame.Rect(left_p.x + 14, left_p.y + 374, 222, 36)
                    pygame.draw.rect(virtual_screen, (24, 58, 44), b_wt, border_radius=6)
                    pygame.draw.rect(virtual_screen, UI_ACCENT_RED, b_del, border_radius=6)
                    virtual_screen.blit(font_hud.render(f"КОЛЕСО: {cm['wheel'].upper()}", True, UI_ACCENT_LIME), (b_wt.x + 42, b_wt.y + 10))
                    virtual_screen.blit(font_hud.render("УДАЛИТЬ МОТОР", True, (255, 255, 255)), (b_del.x + 54, b_del.y + 10))
                    if b_wt.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                        cm["wheel"] = "standard" if cm["wheel"] == "omni" else "omni"
                    if b_del.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                        draft_robot["motors"].pop(idx_s)
                        selected_draft_item = None
                elif kind_s == "module" and 0 <= idx_s < len(draft_robot.get("modules", [])):
                    cmod = draft_robot["modules"][idx_s]
                    virtual_screen.blit(font_mono.render(f"{cmod['id']} ({int(cmod['x'])},{int(cmod['y'])})", True, UI_ACCENT_CYAN), (left_p.x + 14, left_p.y + 300))
                    b_del = pygame.Rect(left_p.x + 14, left_p.y + 328, 222, 36)
                    pygame.draw.rect(virtual_screen, UI_ACCENT_RED, b_del, border_radius=6)
                    virtual_screen.blit(font_hud.render("УДАЛИТЬ МОДУЛЬ", True, (255, 255, 255)), (b_del.x + 50, b_del.y + 10))
                    if b_del.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                        draft_robot["modules"].pop(idx_s)
                        selected_draft_item = None

            # Рабочая область с сеткой и перетаскиванием элементов
            wp = pygame.Rect(work_x + 266, base_y + 42, 600, 620)
            draw_grid_bg(virtual_screen, wp)
            r_prev = render_robot_config_surface(draft_robot, 2.1, show_modules=True)
            virtual_screen.blit(r_prev, r_prev.get_rect(center=wp.center))

            # Подсветка и перетаскивание моторов
            for idx_m, m in enumerate(draft_robot["motors"]):
                mx = wp.centerx + int(m["x"] * 2.1)
                my = wp.centery + int(m["y"] * 2.1)
                mb = pygame.Rect(mx - 26, my - 26, 52, 52)
                if selected_draft_item == ("motor", idx_m):
                    pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, mb, 2, border_radius=6)
                if mb.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open and not upload_com_modal_open:
                    selected_draft_item = ("motor", idx_m)
                    drag_draft_item = ("motor", idx_m)

            # Подсветка и перетаскивание модулей (HC-12, L298N)
            for idx_mod, mod in enumerate(draft_robot.get("modules", [])):
                mx = wp.centerx + int(mod["x"] * 2.1)
                my = wp.centery + int(mod["y"] * 2.1)
                mb = pygame.Rect(mx - 36, my - 22, 72, 44)
                if selected_draft_item == ("module", idx_mod):
                    pygame.draw.rect(virtual_screen, UI_ACCENT_CYAN, mb, 2, border_radius=6)
                if mb.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open and not upload_com_modal_open:
                    selected_draft_item = ("module", idx_mod)
                    drag_draft_item = ("module", idx_mod)

            if drag_draft_item is not None and mouse_left:
                dk, di = drag_draft_item
                nx = round((mouse_pos[0] - wp.centerx) / 2.1 / 4) * 4
                ny = round((mouse_pos[1] - wp.centery) / 2.1 / 4) * 4
                nx = max(-72, min(72, nx))
                ny = max(-72, min(72, ny))
                if dk == "motor" and 0 <= di < len(draft_robot["motors"]):
                    draft_robot["motors"][di]["x"] = nx
                    draft_robot["motors"][di]["y"] = ny
                elif dk == "module" and 0 <= di < len(draft_robot.get("modules", [])):
                    draft_robot["modules"][di]["x"] = nx
                    draft_robot["modules"][di]["y"] = ny

            right_p = pygame.Rect(work_x + 882, base_y + 42, work_w - 882, 620)
            draw_card(virtual_screen, right_p)
            for s_i, (sc_code, sc_lbl) in enumerate([("square", "КВАДРАТ"), ("circle", "КРУГ"), ("rect", "ПРЯМОУГ.")]):
                sc_r = pygame.Rect(right_p.x + 14, right_p.y + 20 + s_i * 70, right_p.w - 28, 58)
                draw_card(virtual_screen, sc_r, hovered=sc_r.collidepoint(mouse_pos), active=(draft_robot["shape"] == sc_code), show_checkmark=True)
                virtual_screen.blit(font_card.render(sc_lbl, True, UI_TEXT_MAIN), (sc_r.x + 16, sc_r.y + 19))
                if sc_r.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                    draft_robot["shape"] = sc_code
                    cmd_recorder.record(f"robot_shape {sc_code}")

            b_save_r = pygame.Rect(right_p.x + 14, right_p.bottom - 58, right_p.w - 28, 44)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_save_r, border_radius=6)
            ts_sr = font_card.render(tr("btn_save_txt"), True, (8, 16, 11))
            virtual_screen.blit(ts_sr, ts_sr.get_rect(center=b_save_r.center))
            if b_save_r.collidepoint(mouse_pos) and mouse_clicked and not pin_modal_open:
                new_r = copy.deepcopy(draft_robot)
                new_r["name"] = f"Робот #{len(saved_robots)+1}"
                fn = save_robot_txt(new_r)
                saved_robots[:] = load_robots_from_txt()
                cmd_recorder.record(f"robot_save {fn}")
                show_toast(f"Сохранено в robot/{fn}")

        # -----------------------------------------------------------------
        # 4. CFG_FIELD
        # -----------------------------------------------------------------
        elif menu_tab == "CFG_FIELD":
            virtual_screen.blit(font_title.render(tr("field_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            lf = pygame.Rect(work_x, base_y + 42, 230, 620)
            draw_card(virtual_screen, lf)
            b_rst_eb = pygame.Rect(lf.x + 14, lf.y + 18, 202, 40)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_rst_eb, border_radius=6)
            virtual_screen.blit(font_card.render("СБРОС EUROBOT 2027", True, (8, 16, 11)), (b_rst_eb.x + 18, b_rst_eb.y + 10))
            if b_rst_eb.collidepoint(mouse_pos) and mouse_clicked:
                draft_field["name"] = "Eurobot 2027 (Camelot)"
                draft_field["floor_mat"] = "eurobot2027"
                draft_field["objects"] = create_eurobot_2027_stones()
                cmd_recorder.record("field_reset eurobot2027")

            b_save_f = pygame.Rect(lf.x + 14, lf.bottom - 58, 202, 44)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_save_f, border_radius=6)
            virtual_screen.blit(font_card.render(tr("btn_save_txt"), True, (8, 16, 11)), (b_save_f.x + 28, b_save_f.y + 12))
            if b_save_f.collidepoint(mouse_pos) and mouse_clicked:
                nf = copy.deepcopy(draft_field)
                nf["name"] = f"Поле Camelot #{len(saved_fields)+1}"
                fn = save_field_txt(nf)
                saved_fields[:] = load_fields_from_txt()
                cmd_recorder.record(f"field_save {fn}")
                show_toast(f"Сохранено в fields/{fn}")

            map_r = pygame.Rect(work_x + 246, base_y + 60, 880, 528)
            fm_prev = pygame.transform.smoothscale(get_floor_surface(draft_field.get("floor_mat", "eurobot2027")), (map_r.w, map_r.h))
            virtual_screen.blit(fm_prev, map_r.topleft)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, map_r, 2, border_radius=4)
            sc_f = map_r.w / float(FIELD_W)
            for f_i, obj in enumerate(draft_field["objects"]):
                o_r = pygame.Rect(map_r.x + int(obj["x"] * sc_f), map_r.y + int(obj["y"] * sc_f), max(5, int(obj["w"] * sc_f)), max(5, int(obj["h"] * sc_f)))
                pygame.draw.rect(virtual_screen, (198, 168, 124), o_r, border_radius=2)
                if obj.get("mat") == "stone_box":
                    draw_aruco_marker(virtual_screen, o_r.inflate(-4, -4), 13)
                if o_r.collidepoint(mouse_pos) and mouse_clicked:
                    drag_field_obj = f_i
            if drag_field_obj is not None and mouse_left:
                draft_field["objects"][drag_field_obj]["x"] = max(0, min(960, int((mouse_pos[0] - map_r.x) / sc_f)))
                draft_field["objects"][drag_field_obj]["y"] = max(0, min(570, int((mouse_pos[1] - map_r.y) / sc_f)))

        # -----------------------------------------------------------------
        # 5. МК (БЕЗ НАСТРОЕК И ПИНОВ — ОНИ ПЕРЕНЕСЕНЫ В ОПЦИИ)
        # -----------------------------------------------------------------
        elif menu_tab == "MCU":
            virtual_screen.blit(font_title.render(tr("mcu_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            mcu_tabs = [
                ("CODE",    tr("mcu_tab_code")),
                ("SERIAL",  tr("mcu_tab_serial")),
                ("CONTROL", tr("mcu_tab_ctrl")),
            ]
            for st_i, (st_id, st_lbl) in enumerate(mcu_tabs):
                sr = pygame.Rect(work_x + st_i * 380, base_y + 38, 366, 38)
                is_st = (mcu_subtab == st_id)
                draw_card(virtual_screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_st, accent=UI_ACCENT_GREEN, show_checkmark=True)
                ts = font_hud.render(st_lbl, True, (255, 255, 255) if is_st else UI_TEXT_MUTED)
                virtual_screen.blit(ts, ts.get_rect(center=sr.center))
                if sr.collidepoint(mouse_pos) and mouse_clicked:
                    mcu_subtab = st_id
                    cmd_recorder.record(f"mcu_tab {st_id}")
                    audio_fx.play("click")

            if mcu_subtab == "CODE":
                virtual_screen.blit(font_card.render("ВЫБЕРИТЕ КОНФИГУРАЦИЮ ДЛЯ ЗАГРУЗКИ В ARDUINO ЧЕРЕЗ РАДИОМОДУЛЬ:", True, UI_ACCENT_LIME), (work_x, base_y + 92))
                for d_i, demo_item in enumerate(saved_demos[:8]):
                    col, row = d_i % 4, d_i // 4
                    b_r = pygame.Rect(work_x + col * 285, base_y + 124 + row * 210, 270, 192)
                    is_sel = (mcu_code_sel_idx == d_i)
                    if b_r.collidepoint(mouse_pos) and mouse_clicked:
                        mcu_code_sel_idx = d_i
                        cmd_recorder.record(f"mcu_select_fw {demo_item['filename']}")
                        audio_fx.play("click")
                    draw_card(virtual_screen, b_r, hovered=b_r.collidepoint(mouse_pos), active=is_sel, accent=UI_ACCENT_GREEN, show_checkmark=True)
                    virtual_screen.blit(font_card.render(demo_item["title"][:24], True, UI_TEXT_MAIN), (b_r.x + 14, b_r.y + 16))
                    virtual_screen.blit(font_mono.render(f"Файл: {demo_item['filename'][:24]}", True, UI_ACCENT_CYAN), (b_r.x + 14, b_r.y + 46))
                    virtual_screen.blit(font_mono.render(f"Кадров: {len(demo_item['events'])}", True, UI_ACCENT_LIME), (b_r.x + 14, b_r.y + 72))

                if btn_mcu_upload.update_and_draw(
                    virtual_screen, pygame.Rect(BASE_W - 340, BASE_H - 92, 310, 68),
                    mouse_pos, mouse_clicked, dt_clamped, now_ms, font_btn
                ):
                    if saved_demos:
                        chosen = saved_demos[mcu_code_sel_idx]
                        recorded_demo_events[:] = copy.deepcopy(chosen["events"])
                        diag.push_serial_rx(f"ПРОШИВКА ОТПРАВЛЕНА ПО РАДИОКАНАЛУ: {chosen['filename']}")
                        diag.log_action_result(f"Загружено в Arduino: {chosen['filename']}")
                        cmd_recorder.record(f"mcu_upload_radio {chosen['filename']}")
                        show_toast(f"Загружено в МК: {chosen['filename']}")
                        mcu_subtab = "SERIAL"

            elif mcu_subtab == "SERIAL":
                ide_box = pygame.Rect(work_x, base_y + 90, work_w, 575)
                draw_card(virtual_screen, ide_box, active=True, accent=UI_ACCENT_CYAN)
                hdr_bar = pygame.Rect(ide_box.x + 12, ide_box.y + 12, ide_box.w - 24, 42)
                pygame.draw.rect(virtual_screen, (11, 20, 17), hdr_bar, border_radius=6)
                virtual_screen.blit(font_card.render(f"Serial Monitor — {robot_com_port} ({engine_cvars['baud_rate']} бод)", True, UI_ACCENT_CYAN), (hdr_bar.x + 14, hdr_bar.y + 11))

                b_clr = pygame.Rect(hdr_bar.right - 140, hdr_bar.y + 6, 130, 30)
                pygame.draw.rect(virtual_screen, (32, 48, 40), b_clr, border_radius=5)
                virtual_screen.blit(font_hud.render("ОЧИСТИТЬ ВЫВОД", True, UI_TEXT_MAIN), (b_clr.x + 12, b_clr.y + 7))
                if b_clr.collidepoint(mouse_pos) and mouse_clicked:
                    diag.serial_monitor_lines.clear()

                inp_r = pygame.Rect(ide_box.x + 12, ide_box.y + 64, ide_box.w - 180, 38)
                send_r = pygame.Rect(ide_box.right - 156, ide_box.y + 64, 144, 38)
                pygame.draw.rect(virtual_screen, (9, 14, 12), inp_r, border_radius=5)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, inp_r, 1, border_radius=5)
                virtual_screen.blit(font_mono.render(f"{serial_input_text}_", True, UI_TEXT_MAIN), (inp_r.x + 12, inp_r.y + 10))
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, send_r, border_radius=5)
                st_s = font_card.render("ОТПРАВИТЬ", True, (8, 16, 11))
                virtual_screen.blit(st_s, st_s.get_rect(center=send_r.center))
                if send_r.collidepoint(mouse_pos) and mouse_clicked and serial_input_text.strip():
                    msg_tx = serial_input_text.strip()
                    serial_input_text = ""
                    send_radio_command(msg_tx, f"SERIAL TX: {msg_tx}")

                out_r = pygame.Rect(ide_box.x + 12, ide_box.y + 112, ide_box.w - 24, ide_box.h - 126)
                pygame.draw.rect(virtual_screen, (7, 12, 10), out_r, border_radius=6)
                for l_i, line in enumerate(diag.serial_monitor_lines[-20:]):
                    col = UI_ACCENT_LIME if "ACK" in line or "TX" in line else (UI_ACCENT_RED if "ERR" in line else UI_TEXT_MAIN)
                    virtual_screen.blit(font_mono.render(line[:115], True, col), (out_r.x + 12, out_r.y + 10 + l_i * 21))

            elif mcu_subtab == "CONTROL":
                # 1. СЛЕВА: Нажатия кнопок и отправленные действия через радиомодуль к роботу
                left_c = pygame.Rect(work_x, base_y + 90, 360, 575)
                draw_card(virtual_screen, left_c, active=True, accent=UI_ACCENT_GREEN)
                virtual_screen.blit(font_card.render("НАЖАТИЯ И ОТПРАВКА (RADIO TX)", True, UI_ACCENT_GREEN), (left_c.x + 14, left_c.y + 14))
                for i_tx, tx_ln in enumerate(diag.button_tx_log[-18:]):
                    virtual_screen.blit(font_mono.render(tx_ln[:42], True, UI_ACCENT_LIME), (left_c.x + 12, left_c.y + 46 + i_tx * 22))

                # Кнопки быстрого управления внизу левой колонки
                pad_btns = [
                    (pygame.Rect(left_c.x + 14, left_c.bottom - 110, 105, 42), "▲ ВПЕРЁД", "MOVE_FWD_5CM", "РОБОТ: Проехал 5 см вперёд"),
                    (pygame.Rect(left_c.x + 127, left_c.bottom - 110, 105, 42), "▼ НАЗАД", "MOVE_REV_5CM", "РОБОТ: Проехал 5 см назад"),
                    (pygame.Rect(left_c.x + 240, left_c.bottom - 110, 105, 42), "СТОП", "ROBOT_STOP", "РОБОТ: Остановлен"),
                    (pygame.Rect(left_c.x + 14, left_c.bottom - 58, 160, 42), "◄ ВЛЕВО", "MOVE_LEFT_2CM", "РОБОТ: Проехал 2 см влево"),
                    (pygame.Rect(left_c.x + 185, left_c.bottom - 58, 160, 42), "ВПРАВО ►", "MOVE_RIGHT_2CM", "РОБОТ: Проехал 2 см вправо"),
                ]
                for pr_b, p_lbl, tx_c, res_c in pad_btns:
                    hov_p = pr_b.collidepoint(mouse_pos)
                    pygame.draw.rect(virtual_screen, UI_ACCENT_RED if tx_c == "ROBOT_STOP" else (UI_ACCENT_GREEN if hov_p else (24, 42, 33)), pr_b, border_radius=6)
                    lt = font_hud.render(p_lbl, True, (8, 16, 11) if (hov_p and tx_c != "ROBOT_STOP") else (255, 255, 255))
                    virtual_screen.blit(lt, lt.get_rect(center=pr_b.center))
                    if hov_p and mouse_clicked:
                        if tx_c == "ROBOT_STOP":
                            diag.trigger_emergency_stop("КНОПКА СТОП")
                        else:
                            send_radio_command(tx_c, res_c)

                # 2. ПО СЕРЕДИНЕ: Serial порт робота
                mid_c = pygame.Rect(work_x + 374, base_y + 90, 390, 575)
                draw_card(virtual_screen, mid_c, active=True, accent=UI_ACCENT_CYAN)
                virtual_screen.blit(font_card.render("SERIAL ПОРТ РОБОТА", True, UI_ACCENT_CYAN), (mid_c.x + 14, mid_c.y + 14))
                virtual_screen.blit(font_hud.render(f"Порт: {robot_com_port} | Статус: {diag.status_text}", True, UI_TEXT_MUTED), (mid_c.x + 14, mid_c.y + 40))
                for i_rx, rx_ln in enumerate(diag.serial_rx_log[-21:]):
                    c_rx = UI_ACCENT_LIME if "ACK" in rx_ln else UI_TEXT_MAIN
                    virtual_screen.blit(font_mono.render(rx_ln[:45], True, c_rx), (mid_c.x + 12, mid_c.y + 68 + i_rx * 22))

                # 3. СПРАВА: Результаты действий (например: проехал направо, налево)
                right_c = pygame.Rect(work_x + 778, base_y + 90, work_w - 778, 575)
                draw_card(virtual_screen, right_c, active=True, accent=UI_ACCENT_GOLD)
                virtual_screen.blit(font_card.render("РЕЗУЛЬТАТЫ ДЕЙСТВИЙ РОБОТА", True, UI_ACCENT_GOLD), (right_c.x + 14, right_c.y + 14))
                for a_i, res_ln in enumerate(diag.action_results_log[-21:]):
                    c_al = UI_ACCENT_RED if "ERR" in res_ln else UI_ACCENT_GREEN
                    virtual_screen.blit(font_mono.render(res_ln[:42], True, c_al), (right_c.x + 12, right_c.y + 48 + a_i * 22))

        # -----------------------------------------------------------------
        # 6. ЗАПИСЬ
        # -----------------------------------------------------------------
        elif menu_tab == "RECORDS":
            virtual_screen.blit(font_title.render(tr("records_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            rec_list_r = pygame.Rect(work_x, base_y + 46, 320, 620)
            draw_card(virtual_screen, rec_list_r)
            for d_i, d_item in enumerate(saved_demos[:9]):
                sr = pygame.Rect(rec_list_r.x + 12, rec_list_r.y + 16 + d_i * 60, 296, 52)
                is_sel = (selected_record_idx == d_i)
                draw_card(virtual_screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_sel, accent=UI_ACCENT_GREEN, show_checkmark=True)
                virtual_screen.blit(font_hud.render(f"#{d_i+1} {d_item['title'][:22]}", True, UI_ACCENT_LIME if is_sel else UI_TEXT_MAIN), (sr.x + 12, sr.y + 8))
                virtual_screen.blit(font_mono.render(d_item["filename"][:30], True, UI_TEXT_MUTED), (sr.x + 12, sr.y + 28))
                if sr.collidepoint(mouse_pos) and mouse_clicked:
                    selected_record_idx = d_i
                    rec_editor_text = d_item["raw_text"]

            ed_r = pygame.Rect(work_x + 336, base_y + 46, work_w - 336, 620)
            draw_card(virtual_screen, ed_r, active=True, accent=UI_ACCENT_GREEN)
            code_box = pygame.Rect(ed_r.x + 14, ed_r.y + 14, ed_r.w - 28, 490)
            pygame.draw.rect(virtual_screen, (7, 12, 10), code_box, border_radius=6)
            for l_i, ln in enumerate(rec_editor_text.splitlines()[:24]):
                virtual_screen.blit(font_mono.render(ln[:84], True, UI_TEXT_MAIN), (code_box.x + 10, code_box.y + 10 + l_i * 19))

            b_run_demo = pygame.Rect(ed_r.x + 14, ed_r.bottom - 52, ed_r.w - 28, 38)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_run_demo, border_radius=6)
            rt_run = font_card.render("▶ ЗАПУСТИТЬ ДЕМОЗАПИСЬ НА ПОЛЕ", True, (8, 16, 11))
            virtual_screen.blit(rt_run, rt_run.get_rect(center=b_run_demo.center))
            if b_run_demo.collidepoint(mouse_pos) and mouse_clicked and saved_demos:
                recorded_demo_events[:] = copy.deepcopy(saved_demos[selected_record_idx]["events"])
                launch_match_with_demo(auto_play_demo=True)

        # -----------------------------------------------------------------
        # 7. СЕССИИ (КЦ)
        # -----------------------------------------------------------------
        elif menu_tab == "CC":
            virtual_screen.blit(font_title.render(tr("cc_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            sess_r = pygame.Rect(work_x, base_y + 46, 310, 620)
            draw_card(virtual_screen, sess_r)
            for s_i, sess in enumerate(cmd_recorder.sessions[:9]):
                sr = pygame.Rect(sess_r.x + 12, sess_r.y + 16 + s_i * 60, 286, 52)
                is_s = (selected_session_idx == s_i)
                draw_card(virtual_screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_s, accent=UI_ACCENT_GREEN, show_checkmark=True)
                tag = "ТЕКУЩАЯ СЕССИЯ" if s_i == 0 else f"#{s_i}"
                virtual_screen.blit(font_hud.render(f"{tag} ({len(sess['commands'])})", True, UI_ACCENT_LIME if s_i == 0 else UI_ACCENT_CYAN), (sr.x + 12, sr.y + 8))
                virtual_screen.blit(font_mono.render(sess.get("filename", "")[:28], True, UI_TEXT_MAIN), (sr.x + 12, sr.y + 28))
                if sr.collidepoint(mouse_pos) and mouse_clicked:
                    selected_session_idx = s_i
                    cc_editor_text = cmd_recorder.format_session_script(sess)

            ed_p = pygame.Rect(work_x + 326, base_y + 46, work_w - 326, 620)
            draw_card(virtual_screen, ed_p, active=True, accent=UI_ACCENT_GREEN)
            c_box = pygame.Rect(ed_p.x + 14, ed_p.y + 14, ed_p.w - 28, 520)
            pygame.draw.rect(virtual_screen, (7, 12, 10), c_box, border_radius=6)
            for l_i, ln in enumerate(cc_editor_text.splitlines()[:25]):
                virtual_screen.blit(font_mono.render(ln[:84], True, UI_ACCENT_LIME), (c_box.x + 10, c_box.y + 10 + l_i * 19))

            b_save_s = pygame.Rect(ed_p.x + 14, ed_p.bottom - 54, ed_p.w - 28, 40)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_save_s, border_radius=6)
            st_sv = font_card.render("СОХРАНИТЬ СЕССИЮ В .TXT", True, (8, 16, 11))
            virtual_screen.blit(st_sv, st_sv.get_rect(center=b_save_s.center))
            if b_save_s.collidepoint(mouse_pos) and mouse_clicked:
                fn = f"session_custom_{time.strftime('%H%M%S')}.txt"
                with open(os.path.join(DIRS["sessions"], fn), "w", encoding="utf-8") as f:
                    f.write(cc_editor_text)
                cmd_recorder.load_all_from_dir()
                show_toast(f"Сохранено в sessions/{fn}")

        # -----------------------------------------------------------------
        # 8. ПРОВОДНИК (УЛУЧШЕННЫЙ ПОНЯТНЫЙ ИНТЕРФЕЙС: ПАПКИ | ТАБЛИЦА | ПРЕДПРОСМОТР)
        # -----------------------------------------------------------------
        elif menu_tab == "EXPLORER":
            virtual_screen.blit(font_title.render(tr("explorer_title"), True, UI_TEXT_MAIN), (work_x, base_y))

            # Левая колонка: список папок
            dir_panel = pygame.Rect(work_x, base_y + 42, 230, 624)
            draw_card(virtual_screen, dir_panel)
            virtual_screen.blit(font_hud.render("РАЗДЕЛЫ:", True, UI_ACCENT_GREEN), (dir_panel.x + 14, dir_panel.y + 14))
            folders_list = [
                ("robot",    "Сборки роботов (robot)"),
                ("fields",   "Игровые поля (fields)"),
                ("demo",     "Демозаписи (demo)"),
                ("sessions", "Сессии команд (sessions)"),
                ("mcu",      "Файлы МК (mcu)"),
            ]
            for f_i, (fk, flbl) in enumerate(folders_list):
                fr = pygame.Rect(dir_panel.x + 10, dir_panel.y + 42 + f_i * 46, dir_panel.w - 20, 38)
                is_f = (explorer_folder == fk)
                draw_card(virtual_screen, fr, hovered=fr.collidepoint(mouse_pos), active=is_f, accent=UI_ACCENT_GREEN)
                virtual_screen.blit(font_hud.render(flbl, True, (255, 255, 255) if is_f else UI_TEXT_MUTED), (fr.x + 12, fr.y + 11))
                if fr.collidepoint(mouse_pos) and mouse_clicked:
                    explorer_folder = fk
                    explorer_sel_idx = 0
                    cmd_recorder.record(f"explorer_open {fk}")
                    audio_fx.play("click")

            # Центральная колонка: таблица файлов
            folder_path = DIRS[explorer_folder]
            files_in_folder = sorted([fn for fn in os.listdir(folder_path) if fn.endswith(".txt")])
            if explorer_sel_idx >= len(files_in_folder):
                explorer_sel_idx = max(0, len(files_in_folder) - 1)

            table_area = pygame.Rect(work_x + 244, base_y + 42, 540, 624)
            draw_card(virtual_screen, table_area)
            pygame.draw.rect(virtual_screen, (14, 24, 19), (table_area.x + 1, table_area.y + 1, table_area.w - 2, 34), border_radius=6)
            virtual_screen.blit(font_hud.render("ИМЯ ФАЙЛА", True, UI_ACCENT_CYAN), (table_area.x + 16, table_area.y + 10))
            virtual_screen.blit(font_hud.render("РАЗМЕР", True, UI_ACCENT_CYAN), (table_area.x + 360, table_area.y + 10))
            virtual_screen.blit(font_hud.render("ТИП", True, UI_ACCENT_CYAN), (table_area.x + 460, table_area.y + 10))

            for idx_f, fname in enumerate(files_in_folder[:14]):
                row_r = pygame.Rect(table_area.x + 8, table_area.y + 42 + idx_f * 40, table_area.w - 16, 36)
                is_sel = (explorer_sel_idx == idx_f)
                if is_sel or row_r.collidepoint(mouse_pos):
                    pygame.draw.rect(virtual_screen, (28, 48, 38) if is_sel else (20, 32, 26), row_r, border_radius=5)
                if is_sel:
                    pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, row_r, 1, border_radius=5)
                sz_b = os.path.getsize(os.path.join(folder_path, fname))
                virtual_screen.blit(font_mono.render(fname[:34], True, UI_TEXT_MAIN), (row_r.x + 10, row_r.y + 10))
                virtual_screen.blit(font_mono.render(f"{max(1, sz_b)} B", True, UI_TEXT_MUTED), (row_r.x + 350, row_r.y + 10))
                virtual_screen.blit(font_hud.render(".TXT", True, UI_ACCENT_LIME), (row_r.x + 455, row_r.y + 10))
                if row_r.collidepoint(mouse_pos) and mouse_clicked:
                    explorer_sel_idx = idx_f
                    audio_fx.play("click")

            # Правая колонка: предпросмотр и действия
            act_panel = pygame.Rect(work_x + 798, base_y + 42, work_w - 798, 624)
            draw_card(virtual_screen, act_panel, active=True, accent=UI_ACCENT_CYAN)
            virtual_screen.blit(font_card.render("ПРЕДПРОСМОТР И ДЕЙСТВИЯ", True, UI_ACCENT_CYAN), (act_panel.x + 14, act_panel.y + 14))
            if files_in_folder:
                cur_fn = files_in_folder[explorer_sel_idx]
                full_p = os.path.join(folder_path, cur_fn)
                virtual_screen.blit(font_mono.render(cur_fn[:30], True, UI_ACCENT_LIME), (act_panel.x + 14, act_panel.y + 44))
                prev_box = pygame.Rect(act_panel.x + 14, act_panel.y + 72, act_panel.w - 28, 360)
                pygame.draw.rect(virtual_screen, (7, 12, 10), prev_box, border_radius=6)
                try:
                    with open(full_p, "r", encoding="utf-8") as f:
                        preview_lines = f.read().splitlines()[:17]
                except Exception:
                    preview_lines = ["Не удалось прочитать файл"]
                for li, pl in enumerate(preview_lines):
                    virtual_screen.blit(font_mono.render(pl[:36], True, UI_TEXT_MUTED), (prev_box.x + 8, prev_box.y + 8 + li * 20))

                b_edit = pygame.Rect(act_panel.x + 14, act_panel.y + 450, act_panel.w - 28, 42)
                b_copy = pygame.Rect(act_panel.x + 14, act_panel.y + 502, act_panel.w - 28, 42)
                b_del  = pygame.Rect(act_panel.x + 14, act_panel.y + 554, act_panel.w - 28, 42)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_edit, border_radius=6)
                pygame.draw.rect(virtual_screen, (26, 58, 44), b_copy, border_radius=6)
                pygame.draw.rect(virtual_screen, UI_ACCENT_RED, b_del, border_radius=6)
                virtual_screen.blit(font_hud.render("ОТКРЫТЬ / РЕДАКТИРОВАТЬ", True, (8, 16, 11)), (b_edit.x + 20, b_edit.y + 13))
                virtual_screen.blit(font_hud.render("СОЗДАТЬ КОПИЮ (.TXT)", True, (255, 255, 255)), (b_copy.x + 20, b_copy.y + 13))
                virtual_screen.blit(font_hud.render("УДАЛИТЬ ФАЙЛ", True, (255, 255, 255)), (b_del.x + 20, b_del.y + 13))

                if b_edit.collidepoint(mouse_pos) and mouse_clicked:
                    if explorer_folder == "robot":
                        saved_robots[:] = load_robots_from_txt()
                        for r_obj in saved_robots:
                            if r_obj.get("_filename") == cur_fn:
                                draft_robot = copy.deepcopy(r_obj)
                        set_menu_tab("CFG_ROBOT")
                    elif explorer_folder == "fields":
                        saved_fields[:] = load_fields_from_txt()
                        for f_obj in saved_fields:
                            if f_obj.get("_filename") == cur_fn:
                                draft_field = copy.deepcopy(f_obj)
                        set_menu_tab("CFG_FIELD")
                    elif explorer_folder == "demo":
                        saved_demos[:] = load_demos_from_txt()
                        for d_obj in saved_demos:
                            if d_obj["filename"] == cur_fn:
                                recorded_demo_events[:] = copy.deepcopy(d_obj["events"])
                        launch_match_with_demo(auto_play_demo=True)
                    elif explorer_folder == "sessions":
                        with open(full_p, "r", encoding="utf-8") as f:
                            cc_editor_text = f.read()
                        set_menu_tab("CC")

                if b_copy.collidepoint(mouse_pos) and mouse_clicked:
                    with open(full_p, "r", encoding="utf-8") as f:
                        content = f.read()
                    copy_fn = f"copy_{int(time.time())}_{cur_fn}"
                    with open(os.path.join(folder_path, copy_fn), "w", encoding="utf-8") as f:
                        f.write(content)
                    cmd_recorder.record(f"explorer_copy {cur_fn} -> {copy_fn}")
                    show_toast(f"Создана копия: {copy_fn}")

                if b_del.collidepoint(mouse_pos) and mouse_clicked:
                    try:
                        os.remove(full_p)
                        cmd_recorder.record(f"explorer_delete {cur_fn}")
                        show_toast(f"Удалён файл: {cur_fn}")
                    except Exception as e:
                        show_toast(f"Ошибка удаления: {e}")

        # -----------------------------------------------------------------
        # 9. ОПЦИИ (RU/EN + SERIAL ПОРТЫ РАДИОМОДУЛЯ ПК И ARDUINO + СКОРОСТЬ)
        # -----------------------------------------------------------------
        elif menu_tab == "SETTINGS":
            virtual_screen.blit(font_title.render(tr("settings_title"), True, UI_TEXT_MAIN), (work_x, base_y))

            # Блок языка интерфейса
            lang_card = pygame.Rect(work_x, base_y + 46, 760, 62)
            draw_card(virtual_screen, lang_card)
            virtual_screen.blit(font_card.render(tr("lang_label"), True, UI_TEXT_MAIN), (lang_card.x + 16, lang_card.y + 20))
            b_ru = pygame.Rect(lang_card.right - 190, lang_card.y + 13, 82, 36)
            b_en = pygame.Rect(lang_card.right - 98, lang_card.y + 13, 82, 36)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if engine_cvars["lang"] == "ru" else (24, 38, 30), b_ru, border_radius=6)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if engine_cvars["lang"] == "en" else (24, 38, 30), b_en, border_radius=6)
            virtual_screen.blit(font_card.render("RU", True, (8, 16, 11) if engine_cvars["lang"] == "ru" else (255, 255, 255)), (b_ru.x + 29, b_ru.y + 9))
            virtual_screen.blit(font_card.render("EN", True, (8, 16, 11) if engine_cvars["lang"] == "en" else (255, 255, 255)), (b_en.x + 29, b_en.y + 9))
            if b_ru.collidepoint(mouse_pos) and mouse_clicked:
                engine_cvars["lang"] = "ru"
                cmd_recorder.record("lang ru")
                audio_fx.play("click")
            if b_en.collidepoint(mouse_pos) and mouse_clicked:
                engine_cvars["lang"] = "en"
                cmd_recorder.record("lang en")
                audio_fx.play("click")

            # Настройки Serial-порта радиомодуля компьютера и Arduino + скорость
            ser_card = pygame.Rect(work_x, base_y + 124, 760, 290)
            draw_card(virtual_screen, ser_card, active=True, accent=UI_ACCENT_CYAN)
            virtual_screen.blit(font_card.render("SERIAL-ПОРТ РАДИОМОДУЛЯ ПК И ARDUINO", True, UI_ACCENT_CYAN), (ser_card.x + 16, ser_card.y + 16))

            b_scan = pygame.Rect(ser_card.right - 200, ser_card.y + 12, 184, 32)
            pygame.draw.rect(virtual_screen, (26, 48, 36), b_scan, border_radius=5)
            virtual_screen.blit(font_hud.render("ОБНОВИТЬ ПОРТЫ", True, UI_TEXT_MAIN), (b_scan.x + 36, b_scan.y + 8))
            if b_scan.collidepoint(mouse_pos) and mouse_clicked:
                available_ports[:] = scan_serial_ports()
                cmd_recorder.record("serial_scan_ports")

            # Порт Arduino (робот)
            virtual_screen.blit(font_hud.render("Порт Arduino / Робота:", True, UI_TEXT_MAIN), (ser_card.x + 16, ser_card.y + 62))
            for p_i, p_dev in enumerate(available_ports[:4]):
                pr = pygame.Rect(ser_card.x + 16 + p_i * 105, ser_card.y + 86, 96, 34)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if robot_com_port == p_dev else (24, 38, 30), pr, border_radius=5)
                virtual_screen.blit(font_card.render(p_dev, True, (8, 16, 11) if robot_com_port == p_dev else (255, 255, 255)), (pr.x + 22, pr.y + 8))
                if pr.collidepoint(mouse_pos) and mouse_clicked:
                    robot_com_port = p_dev
                    cmd_recorder.record(f"serial_set_robot_port {p_dev}")

            is_r_open = bool(SerialRobotObj and SerialRobotObj.is_open)
            b_conn_r = pygame.Rect(ser_card.x + 450, ser_card.y + 86, 290, 34)
            pygame.draw.rect(virtual_screen, UI_ACCENT_RED if is_r_open else UI_ACCENT_EMERALD, b_conn_r, border_radius=5)
            virtual_screen.blit(font_hud.render(f"{'ОТКЛЮЧИТЬ' if is_r_open else 'ПОДКЛЮЧИТЬ'} ({robot_com_port})", True, (255, 255, 255)), (b_conn_r.x + 70, b_conn_r.y + 9))
            if b_conn_r.collidepoint(mouse_pos) and mouse_clicked:
                if is_r_open:
                    SerialRobotObj.close()
                    SerialRobotObj = None
                    cmd_recorder.record("serial_disconnect_robot")
                elif HAS_SERIAL:
                    try:
                        SerialRobotObj = serial.Serial(robot_com_port, baudrate=engine_cvars["baud_rate"], timeout=0.05)
                        cmd_recorder.record(f"serial_connect_robot {robot_com_port} {engine_cvars['baud_rate']}")
                        show_toast(f"Подключено: {robot_com_port}")
                    except Exception as e:
                        show_toast(f"Ошибка: {e}")

            # Порт радиомодуля компьютера
            virtual_screen.blit(font_hud.render("Порт радиомодуля ПК:", True, UI_TEXT_MAIN), (ser_card.x + 16, ser_card.y + 138))
            for p_i, p_dev in enumerate(available_ports[:4]):
                pr = pygame.Rect(ser_card.x + 16 + p_i * 105, ser_card.y + 162, 96, 34)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GOLD if remote_com_port == p_dev else (24, 38, 30), pr, border_radius=5)
                virtual_screen.blit(font_card.render(p_dev, True, (8, 16, 11) if remote_com_port == p_dev else (255, 255, 255)), (pr.x + 22, pr.y + 8))
                if pr.collidepoint(mouse_pos) and mouse_clicked:
                    remote_com_port = p_dev
                    cmd_recorder.record(f"serial_set_radio_port {p_dev}")

            # Скорость передачи данных (baud rate)
            virtual_screen.blit(font_hud.render("Скорость передачи данных (baud rate):", True, UI_TEXT_MAIN), (ser_card.x + 16, ser_card.y + 214))
            for b_i, b_val in enumerate(BAUD_OPTIONS):
                br = pygame.Rect(ser_card.x + 16 + b_i * 116, ser_card.y + 238, 108, 36)
                act_b = (engine_cvars["baud_rate"] == b_val)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if act_b else (24, 38, 30), br, border_radius=5)
                virtual_screen.blit(font_mono.render(str(b_val), True, (8, 16, 11) if act_b else (255, 255, 255)), (br.x + 24, br.y + 10))
                if br.collidepoint(mouse_pos) and mouse_clicked:
                    engine_cvars["baud_rate"] = b_val
                    cmd_recorder.record(f"serial_set_baud {b_val}")

            engine_cvars["sound_enabled"] = toggle_sound.update_and_draw(
                virtual_screen, pygame.Rect(work_x, base_y + 432, 760, 52), mouse_pos, mouse_clicked, dt_clamped, font_card
            )
            engine_cvars["score_panel"] = toggle_score.update_and_draw(
                virtual_screen, pygame.Rect(work_x, base_y + 498, 760, 52), mouse_pos, mouse_clicked, dt_clamped, font_card
            )

        if menu_tab in ("HOME", "PLAY") and not pin_modal_open and not upload_com_modal_open:
            if btn_launch_go.update_and_draw(
                virtual_screen, pygame.Rect(BASE_W - 280, BASE_H - 92, 250, 68),
                mouse_pos, mouse_clicked, dt_clamped, now_ms, font_btn
            ):
                launch_match_with_demo(auto_play_demo=False)

        # -----------------------------------------------------------------
        # МОДАЛЬНОЕ ОКНО: КОРРЕКЦИЯ ПОДКЛЮЧЕНИЙ (УВЕЛИЧЕНИЕ + ВВОД ПИНОВ NANO)
        # -----------------------------------------------------------------
        if pin_modal_open:
            dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            dim.fill((4, 8, 6, 210))
            virtual_screen.blit(dim, (0, 0))
            mr = pygame.Rect(90, 55, BASE_W - 180, BASE_H - 110)
            draw_card(virtual_screen, mr, hovered=True, active=True, accent=UI_ACCENT_CYAN)
            virtual_screen.blit(font_title.render("КОРРЕКЦИЯ ПОДКЛЮЧЕНИЙ — ARDUINO NANO", True, UI_ACCENT_CYAN), (mr.x + 24, mr.y + 18))

            b_close_p = pygame.Rect(mr.right - 130, mr.y + 14, 110, 34)
            pygame.draw.rect(virtual_screen, UI_ACCENT_RED, b_close_p, border_radius=6)
            virtual_screen.blit(font_hud.render("ЗАКРЫТЬ", True, (255, 255, 255)), (b_close_p.x + 26, b_close_p.y + 9))
            if b_close_p.collidepoint(mouse_pos) and mouse_clicked:
                pin_modal_open = False
                pin_zoom_module_idx = None
                pin_input_active_key = None

            # Слева: увеличенный робот (эффект приближения при выборе модуля)
            pin_zoom_spring.target = 3.2 if pin_zoom_module_idx is not None else 2.5
            z_sc = pin_zoom_spring.update(dt_clamped)
            zoom_box = pygame.Rect(mr.x + 24, mr.y + 66, 560, 520)
            draw_grid_bg(virtual_screen, zoom_box)
            r_big = render_robot_config_surface(draft_robot, z_sc, show_modules=True)
            virtual_screen.blit(r_big, r_big.get_rect(center=zoom_box.center))

            for idx_mod, mod in enumerate(draft_robot.get("modules", [])):
                mx = zoom_box.centerx + int(mod["x"] * z_sc)
                my = zoom_box.centery + int(mod["y"] * z_sc)
                mb = pygame.Rect(mx - int(26 * (z_sc / 2.5)), my - int(16 * (z_sc / 2.5)), int(52 * (z_sc / 2.5)), int(32 * (z_sc / 2.5)))
                is_sel_m = (pin_zoom_module_idx == idx_mod)
                pygame.draw.rect(virtual_screen, UI_ACCENT_LIME if is_sel_m else UI_ACCENT_CYAN, mb, 2, border_radius=4)
                if mb.collidepoint(mouse_pos) and mouse_clicked:
                    pin_zoom_module_idx = idx_mod
                    pin_input_active_key = None
                    pin_validation_msg = f"Выбран модуль {mod['id']}. Нажмите на пин справа для ввода номера."
                    audio_fx.play("click")

            # Справа: пины выбранного элемента + ввод цифр Arduino Nano
            rp = pygame.Rect(mr.x + 604, mr.y + 66, mr.w - 628, 520)
            draw_card(virtual_screen, rp)
            if pin_zoom_module_idx is not None and 0 <= pin_zoom_module_idx < len(draft_robot.get("modules", [])):
                mod = draft_robot["modules"][pin_zoom_module_idx]
                virtual_screen.blit(font_card.render(f"ПИНЫ: {mod['name']}", True, UI_ACCENT_LIME), (rp.x + 16, rp.y + 16))
                for p_i, (pk, pv) in enumerate(mod["pins"].items()):
                    pr = pygame.Rect(rp.x + 16, rp.y + 56 + p_i * 52, rp.w - 32, 42)
                    is_act_pin = (pin_input_active_key == pk)
                    pygame.draw.rect(virtual_screen, (28, 54, 42) if is_act_pin else (18, 28, 23), pr, border_radius=6)
                    pygame.draw.rect(virtual_screen, UI_ACCENT_LIME if is_act_pin else (UI_ACCENT_GREEN if pv is not None else UI_BORDER_DIM), pr, 1, border_radius=6)
                    val_disp = f"{pin_input_text}_" if is_act_pin else (f"Пин {pv}" if pv is not None else "Не задан (нажмите)")
                    virtual_screen.blit(font_mono.render(f"{pk}  ->  {val_disp}", True, UI_TEXT_MAIN), (pr.x + 14, pr.y + 12))
                    if pr.collidepoint(mouse_pos) and mouse_clicked:
                        pin_input_active_key = pk
                        pin_input_text = "" if pv is None else str(pv)
                        pin_validation_msg = "Введите номер пина Arduino Nano (2..13 или 14..19 для A0..A5) и нажмите Enter"
            else:
                virtual_screen.blit(font_card.render("НАЖМИТЕ НА ЭЛЕМЕНТ РОБОТА СЛЕВА", True, UI_TEXT_MUTED), (rp.x + 24, rp.y + 180))

            # Сообщение валидации пинов
            virtual_screen.blit(font_hud.render(pin_validation_msg, True, UI_ACCENT_GOLD if "Ошибка" in pin_validation_msg else UI_ACCENT_LIME), (mr.x + 24, mr.bottom - 88))

            # Кнопка «Загрузить код» (активна, когда выставлены все пины)
            all_ok = all_module_pins_configured(draft_robot)
            b_upl_code = pygame.Rect(mr.right - 290, mr.bottom - 62, 266, 46)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if all_ok else (45, 58, 52), b_upl_code, border_radius=8)
            ut = font_card.render(tr("btn_upload_code"), True, (8, 16, 11) if all_ok else (160, 175, 168))
            virtual_screen.blit(ut, ut.get_rect(center=b_upl_code.center))
            if b_upl_code.collidepoint(mouse_pos) and mouse_clicked:
                if all_ok:
                    upload_com_modal_open = True
                    available_ports[:] = scan_serial_ports()
                    upload_selected_port = available_ports[0]
                    cmd_recorder.record("open_upload_com_modal")
                else:
                    pin_validation_msg = "Ошибка: сначала укажите ВСЕ пины всех модулей!"

        # Модальное окно выбора COM-порта для загрузки кода
        if upload_com_modal_open:
            dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            dim.fill((4, 8, 6, 220))
            virtual_screen.blit(dim, (0, 0))
            umr = pygame.Rect(BASE_W // 2 - 240, BASE_H // 2 - 150, 480, 300)
            draw_card(virtual_screen, umr, hovered=True, active=True, accent=UI_ACCENT_GREEN)
            virtual_screen.blit(font_title.render("ВЫБОР COM-ПОРТА ДЛЯ ЗАГРУЗКИ", True, UI_ACCENT_GREEN), (umr.x + 28, umr.y + 22))
            for p_i, p_dev in enumerate(available_ports[:4]):
                pr = pygame.Rect(umr.x + 28 + p_i * 108, umr.y + 90, 98, 42)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if upload_selected_port == p_dev else (24, 38, 30), pr, border_radius=6)
                virtual_screen.blit(font_card.render(p_dev, True, (8, 16, 11) if upload_selected_port == p_dev else (255, 255, 255)), (pr.x + 22, pr.y + 12))
                if pr.collidepoint(mouse_pos) and mouse_clicked:
                    upload_selected_port = p_dev

            b_go_upl = pygame.Rect(umr.x + 28, umr.bottom - 72, 200, 44)
            b_cancel = pygame.Rect(umr.right - 228, umr.bottom - 72, 200, 44)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_go_upl, border_radius=6)
            pygame.draw.rect(virtual_screen, (48, 58, 52), b_cancel, border_radius=6)
            virtual_screen.blit(font_card.render("ЗАГРУЗИТЬ", True, (8, 16, 11)), (b_go_upl.x + 48, b_go_upl.y + 12))
            virtual_screen.blit(font_card.render("ОТМЕНА", True, (255, 255, 255)), (b_cancel.x + 64, b_cancel.y + 12))
            if b_cancel.collidepoint(mouse_pos) and mouse_clicked:
                upload_com_modal_open = False
            if b_go_upl.collidepoint(mouse_pos) and mouse_clicked:
                upload_com_modal_open = False
                pin_modal_open = False
                fn = save_robot_txt(draft_robot)
                saved_robots[:] = load_robots_from_txt()
                diag.push_serial_rx(f"ЗАГРУЗКА КОДА ЧЕРЕЗ {upload_selected_port} (конфиг: {fn})")
                diag.log_action_result(f"Код загружен на {upload_selected_port}")
                cmd_recorder.record(f"upload_code {upload_selected_port} {fn}")
                show_toast(f"Код загружен в {upload_selected_port}!")

    # =====================================================================
    # ЭКРАН ЗАГРУЗКИ ПОЛЯ
    # =====================================================================
    elif game_state == "LOADING":
        virtual_screen.blit(tactical_bg, (0, 0))
        elapsed = now_ms - load_start_ticks
        progress = min(1.0, elapsed / 650.0)
        big_r = render_robot_config_surface(saved_robots[active_robot_idx], 2.0)
        virtual_screen.blit(big_r, big_r.get_rect(center=(BASE_W // 2, BASE_H // 2 - 60)))
        lt = font_title.render("ЗАГРУЗКА ПОЛЯ EUROBOT 2027 (CAMELOT)...", True, UI_ACCENT_GREEN)
        virtual_screen.blit(lt, lt.get_rect(center=(BASE_W // 2, BASE_H // 2 + 80)))
        bar_r = pygame.Rect(BASE_W // 2 - 240, BASE_H // 2 + 120, 480, 22)
        pygame.draw.rect(virtual_screen, UI_PANEL_CARD, bar_r, border_radius=5)
        pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, (bar_r.x + 3, bar_r.y + 3, int((bar_r.w - 6) * progress), bar_r.h - 6), border_radius=4)
        if elapsed >= 650:
            cur_fld = saved_fields[active_field_idx]
            live_field_objects = [
                {"rect": pygame.Rect(o["x"], o["y"], o["w"], o["h"]), "type": o["type"], "mat": o.get("mat", "stone_box"), "aruco_id": o.get("aruco_id", 13)}
                for o in cur_fld.get("objects", [])
            ]
            respawn_robot_safely()
            game_state = "GAME"

    # =====================================================================
    # ПОЛИГОН EUROBOT 2027
    # =====================================================================
    elif game_state == "GAME":
        virtual_screen.blit(tactical_bg, (0, 0))
        match_tracker.update(dt_clamped)
        cur_robot_cfg = saved_robots[active_robot_idx]
        cur_field_cfg = saved_fields[active_field_idx]
        field_off_x = (BASE_W - FIELD_W) // 2
        field_off_y = TOPBAR_H + 46
        virtual_screen.blit(get_floor_surface(cur_field_cfg.get("floor_mat", "eurobot2027")), (field_off_x, field_off_y))
        for obj in live_field_objects:
            draw_o = obj["rect"].move(field_off_x, field_off_y)
            pygame.draw.rect(virtual_screen, (198, 168, 124), draw_o, border_radius=3)
            if obj.get("mat") == "stone_box":
                ar_m = pygame.Rect(0, 0, 12, 12)
                ar_m.center = draw_o.center
                draw_aruco_marker(virtual_screen, ar_m, obj.get("aruco_id", 13))

        if window_active and not dev_console.is_open:
            if keys_pressed[pygame.K_m]:
                game_state = "MENU"
                is_recording_demo = False
                is_playing_demo = False
                cmd_recorder.record("match_exit")
            if keys_pressed[pygame.K_z]:
                respawn_robot_safely()

        remote_buttons = build_fixed_remote_buttons(cur_robot_cfg)
        hud_pad = pygame.Rect(BASE_W - 310, BASE_H - 196, 296, 186)
        active_buttons_now = []
        for btn in remote_buttons:
            b_r = pygame.Rect(hud_pad.x + btn["x"] - 15, hud_pad.y + btn["y"] - 15, 30, 30)
            kd = False
            if window_active and not dev_console.is_open:
                try:
                    kd = bool(keys_pressed[pygame.key.key_code(btn["key"])])
                except Exception:
                    kd = False
            if kd or (mouse_left and b_r.collidepoint(mouse_pos)):
                active_buttons_now.append(btn)

        max_omega_mot = 13.5 * engine_cvars["sv_maxspeed"]
        motors_list = cur_robot_cfg["motors"]
        motor_target_omega = {m["id"]: 0.0 for m in motors_list}
        crab_dir = 0.0
        for btn in active_buttons_now:
            if btn["kind"] == "drive":
                act = btn["action"]
                cmd_recorder.track_drive_state(act, now_ms)
                if act == "fwd":
                    for m in motors_list: motor_target_omega[m["id"]] += max_omega_mot
                elif act == "rev":
                    for m in motors_list: motor_target_omega[m["id"]] -= max_omega_mot
                elif act == "tank_left":
                    for m in motors_list: motor_target_omega[m["id"]] += (-max_omega_mot if m["y"] < 0 else max_omega_mot)
                elif act == "tank_right":
                    for m in motors_list: motor_target_omega[m["id"]] += (max_omega_mot if m["y"] < 0 else -max_omega_mot)
                elif act == "crab_left":
                    crab_dir = 1.0
                    for m in motors_list: motor_target_omega[m["id"]] += max_omega_mot * (-1.0 if (m["x"] * m["y"]) >= 0 else 1.0)
                elif act == "crab_right":
                    crab_dir = -1.0
                    for m in motors_list: motor_target_omega[m["id"]] += max_omega_mot * (1.0 if (m["x"] * m["y"]) >= 0 else -1.0)
        if not active_buttons_now:
            cmd_recorder.track_drive_state(None, now_ms)

        robot_pos, robot_theta = robot_physics.step(
            robot_pos, robot_theta, motors_list, motor_target_omega, dt_clamped, live_field_objects, crab_override_dir=crab_dir
        )
        r_surf = render_robot_config_surface(cur_robot_cfg, 0.85, robot_physics.wheel_spin_phases, robot_physics.wheel_loads)
        r_rot = pygame.transform.rotozoom(r_surf, math.degrees(robot_theta), 1.0)
        virtual_screen.blit(r_rot, r_rot.get_rect(center=(round(robot_pos.x) + field_off_x, round(robot_pos.y) + field_off_y)))

        top_hud = font_hud.render(f"{cur_robot_cfg['name']} | [R] Запись | [P] Повтор | [Z] Сброс | [M] Меню | [=] Консоль", True, UI_TEXT_MAIN)
        virtual_screen.blit(top_hud, (field_off_x, TOPBAR_H + 14))
        if engine_cvars["score_panel"]:
            t_box = pygame.Rect(BASE_W - 260, TOPBAR_H + 8, 246, 34)
            draw_card(virtual_screen, t_box, active=match_tracker.running, accent=UI_ACCENT_GREEN)
            virtual_screen.blit(font_mono.render(f"ТАЙМЕР: {match_tracker.remaining_sec:05.1f}s | БАЛЛЫ: {match_tracker.score}", True, UI_ACCENT_LIME), (t_box.x + 10, t_box.y + 9))

    if toast_text and now_ms - toast_timer < 2400:
        t_bg = pygame.Rect(BASE_W // 2 - 210, BASE_H - 46, 420, 32)
        pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, t_bg, border_radius=6)
        ts = font_card.render(toast_text, True, (8, 16, 11))
        virtual_screen.blit(ts, ts.get_rect(center=t_bg.center))

    ui_fx.draw_foreground_fx(virtual_screen, show_bottom_sparks=is_home_screen)
    telemetry = f"X:{int(robot_pos.x*3)}mm Y:{int(robot_pos.y*3.33)}mm | θ:{int(math.degrees(robot_theta))%360}°"
    dev_console.draw(virtual_screen)
    draw_topbar(virtual_screen, clock.get_fps(), telemetry, mouse_pos, mouse_clicked)
    present_virtual_screen()

cmd_recorder.track_drive_state(None, pygame.time.get_ticks())
pygame.quit()
if SerialRobotObj is not None and SerialRobotObj.is_open:
    SerialRobotObj.close()
if SerialRemoteObj is not None and SerialRemoteObj.is_open:
    SerialRemoteObj.close()
