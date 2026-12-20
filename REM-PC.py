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
# 1. ИНИЦИАЛИЗАЦИЯ PYGAME И ВИРТУАЛЬНОГО ЭКРАНА
# =========================================================================
pygame.init()
pygame.font.init()

BASE_W, BASE_H = 1280, 800
TOPBAR_H = 34

is_fullscreen = False
screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)
virtual_screen = pygame.Surface((BASE_W, BASE_H))
pygame.display.set_caption("REM // EUROBOT 2027 — CONTROL SUITE")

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
    screen.fill((6, 10, 8))
    scaled = pygame.transform.smoothscale(virtual_screen, (new_w, new_h))
    screen.blit(scaled, (off_x, off_y))
    pygame.display.flip()


# =========================================================================
# 2. НАСТРОЙКИ ДВИЖКА, ЛОКАЛИЗАЦИЯ (RU / EN) И ПАЛИТРА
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
    "serial_autoscroll": True,
    "serial_timestamp": True,
}

SPEED_MODE_MAP = {1: 0.45, 2: 1.0, 3: 1.65}


def apply_speed_mode(mode_int):
    m = max(1, min(3, int(mode_int)))
    engine_cvars["speed_mode"] = m
    engine_cvars["sv_maxspeed"] = SPEED_MODE_MAP[m]


I18N = {
    "ru": {
        "nav_home": "ГЛАВНАЯ",
        "nav_play": "МАТЧ",
        "nav_robot": "РОБОТ",
        "nav_field": "ПОЛЕ",
        "nav_mcu": "МК",
        "nav_records": "ЗАПИСЬ",
        "nav_cc": "КЦ",
        "nav_explorer": "ФАЙЛЫ",
        "nav_settings": "ОПЦИИ",
        "home_title": "REM // EUROBOT 2027 — СИСТЕМА УПРАВЛЕНИЯ",
        "home_sub": "THE LEGEND OF CAMELOT • ПОЛЕ 3000×2000 ММ • ЛОКАЛЬНЫЕ КОНФИГУРАЦИИ .TXT",
        "status_title": "СОСТОЯНИЕ СИСТЕМЫ",
        "btn_launch": "ЗАПУСТИТЬ МАТЧ",
        "btn_quick_opt": "БЫСТРЫЕ ОПЦИИ",
        "btn_done": "ГОТОВО",
        "play_title": "ВЫБОР РОБОТА И ПОЛЯ",
        "play_pick_r": "1. ВЫБЕРИТЕ СБОРКУ РОБОТА:",
        "play_pick_f": "2. ВЫБЕРИТЕ ПОЛЕ:",
        "selected": "ВЫБРАНО",
        "select": "ВЫБРАТЬ",
        "robot_title": "КОНФИГУРАЦИЯ РОБОТА (robot/*.txt)",
        "btn_add_motor": "+ ДОБАВИТЬ МОТОР",
        "btn_del_motor": "УДАЛИТЬ МОТОР",
        "btn_pin_corr": "КОРРЕКЦИЯ ПОДКЛЮЧЕНИЙ",
        "btn_save_txt": "СОХРАНИТЬ В .TXT",
        "btn_upload_code": "ЗАГРУЗИТЬ КОД",
        "btn_back": "НАЗАД",
        "field_title": "РЕДАКТОР ПОЛЯ EUROBOT 2027 (3000×2000 ММ)",
        "mcu_title": "МК // МИКРОКОНТРОЛЛЕР И РАДИОМОДУЛЬ HC-12",
        "mcu_tab_code": "1. КОД И ЗАГРУЗКА",
        "mcu_tab_serial": "2. SERIAL PORT",
        "mcu_tab_control": "3. УПРАВЛЕНИЕ",
        "mcu_ctrl_left": "ОТПРАВЛЕНО (КНОПКИ / HC-12)",
        "mcu_ctrl_mid": "SERIAL-ПОРТ РОБОТА (RX)",
        "mcu_ctrl_right": "РЕЗУЛЬТАТЫ ДЕЙСТВИЙ",
        "rec_title": "ЗАПИСЬ // АРХИВ МАРШРУТОВ (demo/*.txt)",
        "cc_title": "КОМАНДНЫЙ ЦЕНТР // СЕССИИ (sessions/*.txt)",
        "exp_title": "ПРОВОДНИК ФАЙЛОВ",
        "set_title": "ОПЦИИ И НАСТРОЙКИ ПОДКЛЮЧЕНИЯ",
        "set_lang": "Язык интерфейса / Language",
        "set_sound": "Звуковые отклики интерфейса",
        "set_score": "Панель таймера и баллов в матче",
        "set_radio_port": "COM-порт радиомодуля / Arduino",
        "set_radio_baud": "Скорость передачи радиомодуля (бод)",
        "set_remote_port": "COM-порт пульта Arduino",
        "set_remote_baud": "Скорость передачи пульта (бод)",
        "btn_scan_ports": "ОБНОВИТЬ COM-ПОРТЫ",
        "btn_connect": "ПОДКЛЮЧИТЬ",
        "btn_disconnect": "ОТКЛЮЧИТЬ",
        "send": "ОТПРАВИТЬ",
        "clear": "ОЧИСТИТЬ",
        "open": "ОТКРЫТЬ",
        "copy": "КОПИЯ",
        "delete": "УДАЛИТЬ",
        "close": "ЗАКРЫТЬ",
    },
    "en": {
        "nav_home": "HOME",
        "nav_play": "MATCH",
        "nav_robot": "ROBOT",
        "nav_field": "FIELD",
        "nav_mcu": "MCU",
        "nav_records": "RECORDS",
        "nav_cc": "CC",
        "nav_explorer": "FILES",
        "nav_settings": "OPTIONS",
        "home_title": "REM // EUROBOT 2027 — CONTROL SUITE",
        "home_sub": "THE LEGEND OF CAMELOT • FIELD 3000×2000 MM • LOCAL .TXT CONFIGS",
        "status_title": "SYSTEM STATUS",
        "btn_launch": "LAUNCH MATCH",
        "btn_quick_opt": "QUICK OPTIONS",
        "btn_done": "DONE",
        "play_title": "ROBOT & FIELD SELECTION",
        "play_pick_r": "1. SELECT ROBOT BUILD:",
        "play_pick_f": "2. SELECT FIELD:",
        "selected": "SELECTED",
        "select": "SELECT",
        "robot_title": "ROBOT CONFIGURATION (robot/*.txt)",
        "btn_add_motor": "+ ADD MOTOR",
        "btn_del_motor": "DELETE MOTOR",
        "btn_pin_corr": "WIRING & PIN CORRECTION",
        "btn_save_txt": "SAVE TO .TXT",
        "btn_upload_code": "UPLOAD CODE",
        "btn_back": "BACK",
        "field_title": "FIELD EDITOR EUROBOT 2027 (3000×2000 MM)",
        "mcu_title": "MCU // MICROCONTROLLER & HC-12 RADIO",
        "mcu_tab_code": "1. CODE & UPLOAD",
        "mcu_tab_serial": "2. SERIAL PORT",
        "mcu_tab_control": "3. CONTROL PANEL",
        "mcu_ctrl_left": "SENT (BUTTONS / HC-12)",
        "mcu_ctrl_mid": "ROBOT SERIAL PORT (RX)",
        "mcu_ctrl_right": "ACTION RESULTS",
        "rec_title": "RECORDS // ROUTE ARCHIVE (demo/*.txt)",
        "cc_title": "COMMAND CENTER // SESSIONS (sessions/*.txt)",
        "exp_title": "FILE EXPLORER",
        "set_title": "OPTIONS & SERIAL SETTINGS",
        "set_lang": "Interface Language / Язык",
        "set_sound": "UI sound feedback",
        "set_score": "Show timer & score in match",
        "set_radio_port": "Computer Radio / Arduino COM port",
        "set_radio_baud": "Radio / Arduino baud rate",
        "set_remote_port": "Arduino Remote COM port",
        "set_remote_baud": "Remote baud rate",
        "btn_scan_ports": "REFRESH COM PORTS",
        "btn_connect": "CONNECT",
        "btn_disconnect": "DISCONNECT",
        "send": "SEND",
        "clear": "CLEAR",
        "open": "OPEN",
        "copy": "COPY",
        "delete": "DELETE",
        "close": "CLOSE",
    },
}


def tr(key):
    lang = engine_cvars.get("lang", "ru")
    return I18N.get(lang, I18N["ru"]).get(key, key)


# Цветовая палитра (сдержанный тактический темный + зеленый акцент)
UI_BG_DARK        = (9, 13, 12)
UI_PANEL_BG       = (14, 21, 18)
UI_PANEL_CARD     = (18, 28, 23)
UI_BORDER_DIM     = (38, 60, 49)
UI_ACCENT_GREEN   = (46, 224, 112)
UI_ACCENT_LIME    = (132, 248, 92)
UI_ACCENT_EMERALD = (20, 158, 84)
UI_ACCENT_CYAN    = (64, 216, 198)
UI_ACCENT_GOLD    = (240, 192, 68)
UI_ACCENT_RED     = (232, 68, 68)
UI_TEXT_MAIN      = (236, 246, 240)
UI_TEXT_MUTED     = (138, 164, 150)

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
            sig = np.sin(phase) if wave == "sine" else (np.sign(np.sin(phase)) * 0.55 + np.sin(phase) * 0.45)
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
        self.sounds["hover"] = self._make_tone(420, 640, 0.04, 0.08, "sine")
        self.sounds["click"] = self._make_tone(180, 75, 0.08, 0.22, "sine")
        self.sounds["go"]    = self._make_tone(260, 780, 0.18, 0.20, "sine")
        self.sounds["alert"] = self._make_tone(580, 320, 0.16, 0.22, "square")

    def play(self, name):
        if self.enabled and engine_cvars.get("sound_enabled", True) and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass


audio_fx = ProceduralAudio()

# =========================================================================
# 4. ПРУЖИННАЯ ФИЗИКА, ЧАСТИЦЫ (ТОЛЬКО ДЛЯ ГЛАВНОГО ОКНА) И ВИДЖЕТЫ
# =========================================================================
class Spring:
    def __init__(self, target=1.0, stiffness=280.0, damping=18.0):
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
    def __init__(self, x, y, vx, vy, color, size=2.5, life=1.0, gravity=120.0):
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
        alpha = int(210 * ratio)
        rad = max(1, int(self.size * (0.4 + 0.6 * ratio)))
        glow_s = pygame.Surface((rad * 4, rad * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_s, (*self.color, int(alpha * 0.3)), (rad * 2, rad * 2), rad * 2)
        pygame.draw.circle(glow_s, (*self.color, alpha), (rad * 2, rad * 2), rad)
        surf.blit(glow_s, (int(self.x - rad * 2), int(self.y - rad * 2)), special_flags=pygame.BLEND_ADD)


class HomeSparkManager:
    """Фоновые искры снизу экрана отображаются ТОЛЬКО в главном окне (HOME)."""
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.particles = []
        self.bottom_glow = pygame.Surface((w, 110), pygame.SRCALPHA)
        for row in range(110):
            t = row / 110.0
            a = int((t ** 2.3) * 34)
            pygame.draw.line(self.bottom_glow, (46, 224, 112, a), (0, row), (w, row))

    def update(self, dt, spawn_ambient=False):
        if spawn_ambient and len(self.particles) < 55 and random.random() < 0.45:
            sx = random.uniform(96, self.w)
            col = random.choice([UI_ACCENT_GREEN, UI_ACCENT_LIME, UI_ACCENT_CYAN])
            self.particles.append(Particle(
                sx, self.h + 4,
                random.uniform(-12, 12),
                random.uniform(-75, -32),
                col, size=random.uniform(1.6, 2.8), life=random.uniform(2.0, 3.8), gravity=-6.0
            ))
        self.particles = [p for p in self.particles if p.update(dt)]

    def draw_home_only(self, surf):
        surf.blit(self.bottom_glow, (0, self.h - 110))
        for p in self.particles:
            p.draw(surf)


home_sparks = HomeSparkManager(BASE_W, BASE_H)


class UIButton:
    def __init__(self, key_id, text_key, accent=UI_ACCENT_GREEN, is_primary=False):
        self.key_id = key_id
        self.text_key = text_key
        self.accent = accent
        self.is_primary = is_primary
        self.scale_spring = Spring(1.0, stiffness=320.0, damping=18.0)
        self.was_hovered = False

    def update_and_draw(self, surf, rect, mouse_pos, mouse_clicked, dt, now_ms, font_obj, text_override=None, enabled=True):
        hov = enabled and rect.collidepoint(mouse_pos)
        if hov and not self.was_hovered:
            self.scale_spring.impulse(0.6)
            audio_fx.play("hover")
        self.was_hovered = hov

        self.scale_spring.target = 1.03 if hov else 1.0
        clicked_now = False
        if hov and mouse_clicked:
            self.scale_spring.impulse(-1.4)
            audio_fx.play("go" if self.is_primary else "click")
            clicked_now = True

        sc = max(0.92, min(1.08, self.scale_spring.update(dt)))
        bw, bh = max(10, int(rect.w * sc)), max(10, int(rect.h * sc))
        btn_r = pygame.Rect(0, 0, bw, bh)
        btn_r.center = rect.center

        if not enabled:
            pygame.draw.rect(surf, (24, 30, 27), btn_r, border_radius=7)
            pygame.draw.rect(surf, (50, 62, 56), btn_r, 1, border_radius=7)
            txt_c = (110, 125, 118)
        elif self.is_primary:
            bg = (58, 232, 124) if hov else UI_ACCENT_GREEN
            pygame.draw.rect(surf, bg, btn_r, border_radius=8)
            pygame.draw.rect(surf, (175, 255, 200), btn_r, 1, border_radius=8)
            txt_c = (8, 16, 11)
        else:
            bg = (28, 46, 36) if hov else (19, 30, 24)
            pygame.draw.rect(surf, bg, btn_r, border_radius=7)
            pygame.draw.rect(surf, UI_ACCENT_LIME if hov else self.accent, btn_r, 1, border_radius=7)
            txt_c = UI_TEXT_MAIN

        label = text_override if text_override is not None else tr(self.text_key)
        t_s = font_obj.render(label, True, txt_c)
        surf.blit(t_s, t_s.get_rect(center=btn_r.center))
        return clicked_now


class UIToggle:
    def __init__(self, state=True):
        self.state = bool(state)
        self.pos_spring = Spring(1.0 if self.state else 0.0, stiffness=340.0, damping=20.0)

    def update_and_draw(self, surf, rect, label, mouse_pos, mouse_clicked, dt, font_obj):
        hov = rect.collidepoint(mouse_pos)
        pygame.draw.rect(surf, (23, 35, 29) if hov else UI_PANEL_CARD, rect, border_radius=8)
        pygame.draw.rect(surf, UI_ACCENT_GREEN if self.state else UI_BORDER_DIM, rect, 1, border_radius=8)
        surf.blit(font_obj.render(label, True, UI_TEXT_MAIN), (rect.x + 14, rect.y + (rect.h - font_obj.get_height()) // 2))

        sw_r = pygame.Rect(rect.right - 66, rect.centery - 12, 50, 24)
        if hov and mouse_clicked:
            self.state = not self.state
            self.pos_spring.impulse(1.4 if self.state else -1.4)
            audio_fx.play("click")

        self.pos_spring.target = 1.0 if self.state else 0.0
        t = max(0.0, min(1.0, self.pos_spring.update(dt)))
        bg_c = (int(26 + t * 20), int(40 + t * 175), int(32 + t * 72))
        pygame.draw.rect(surf, bg_c, sw_r, border_radius=12)
        kx = int(sw_r.x + 12 + t * (sw_r.w - 24))
        pygame.draw.circle(surf, (255, 255, 255), (kx, sw_r.centery), 9)
        return self.state


def draw_card(surface, rect, hovered=False, active=False, accent=UI_ACCENT_GREEN, show_checkmark=False):
    card_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    bg_col = (23, 35, 29, 242) if (hovered or active) else (15, 24, 19, 232)
    pygame.draw.rect(card_s, bg_col, (0, 0, rect.w, rect.h), border_radius=8)
    surface.blit(card_s, rect.topleft)

    b_col = accent if active else ((90, 148, 115) if hovered else UI_BORDER_DIM)
    pygame.draw.rect(surface, b_col, rect, 2 if active else 1, border_radius=8)

    if active:
        pygame.draw.rect(surface, accent, (rect.x, rect.y + 8, 3, max(4, rect.h - 16)), border_radius=2)

    if active and show_checkmark:
        cx, cy = rect.right - 16, rect.top + 16
        pygame.draw.circle(surface, accent, (cx, cy), 9)
        pygame.draw.lines(surface, (8, 16, 11), False, [(cx - 4, cy), (cx - 1, cy + 3), (cx + 4, cy - 4)], 2)


def draw_keycap(surface, x, y, key_text, font_k, accent=UI_ACCENT_GREEN):
    tw, th = font_k.size(key_text)
    kw = max(24, tw + 12)
    kh = th + 6
    kr = pygame.Rect(x, y, kw, kh)
    pygame.draw.rect(surface, (20, 32, 26), kr, border_radius=4)
    pygame.draw.rect(surface, accent, kr, 1, border_radius=4)
    txt_s = font_k.render(key_text, True, (240, 250, 244))
    surface.blit(txt_s, txt_s.get_rect(center=kr.center))
    return kw


def draw_status_row(surface, x, y, w, h, label, value_str, dot_color):
    br = pygame.Rect(x, y, w, h)
    pygame.draw.rect(surface, (18, 28, 23), br, border_radius=6)
    pygame.draw.rect(surface, UI_BORDER_DIM, br, 1, border_radius=6)
    pygame.draw.circle(surface, dot_color, (x + 12, y + h // 2), 4)
    f_lbl = pygame.font.SysFont("arial", 12, bold=True)
    f_val = pygame.font.SysFont("consolas", 12, bold=True)
    surface.blit(f_lbl.render(label, True, UI_TEXT_MUTED), (x + 24, y + (h - 14) // 2))
    v_s = f_val.render(value_str, True, UI_TEXT_MAIN)
    surface.blit(v_s, (br.right - v_s.get_width() - 10, y + (h - 14) // 2))


def build_background(w, h):
    surf = pygame.Surface((w, h))
    surf.fill(UI_BG_DARK)
    for y in range(0, h, 24):
        pygame.draw.line(surf, (12, 18, 15), (0, y), (w, y), 1)
    for x in range(0, w, 24):
        pygame.draw.line(surf, (12, 18, 15), (x, 0), (x, h), 1)
    return surf


tactical_bg = build_background(BASE_W, BASE_H)


# =========================================================================
# 5. ВАЛИДАЦИЯ ПИНОВ ARDUINO NANO И ПРОТОКОЛ MODBUS ASCII
# =========================================================================
# Запрещены GND, 5V, 3.3V, RESET, VIN, а также 0/1 (RX/TX USB).
VALID_NANO_DIGITAL = set(range(2, 14))  # D2..D13
VALID_NANO_ANALOG = {f"A{i}" for i in range(0, 8)}  # A0..A7
VALID_NANO_NUMERIC = set(range(2, 22))  # 2..13 и 14..21 (как числовые эквиваленты A0..A7)


def validate_arduino_nano_pin(raw_str, used_pins=None, current_pin=None):
    """Проверка соответствия пину Arduino Nano и что это корректное число."""
    s = str(raw_str).strip().upper()
    if not s:
        return False, None, "Пустое значение. Введите число 2–13 или A0–A7."
    if s in ("GND", "5V", "3V3", "3.3V", "VIN", "RST", "RESET", "AREF"):
        return False, None, f"Запрещенный силовой/служебный пин ({s})!"
    if not s.isdigit():
        return False, None, "Разрешены только цифры (пины Arduino Nano: 2..13 или 14..21)."
    pin_num = int(s)
    if pin_num in (0, 1):
        return False, None, "Пины 0 и 1 заняты USB/UART. Выберите 2..13."
    if pin_num not in VALID_NANO_NUMERIC:
        return False, None, "Недопустимый пин Arduino Nano (доступно: 2..13, 14..21)."
    if used_pins is not None and pin_num in used_pins and pin_num != current_pin:
        return False, None, f"Пин D{pin_num} уже занят другим элементом!"
    return True, pin_num, "OK"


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
        return cls.calc_lrc(s[1:-2]) == s[-2:].upper()

    @classmethod
    def build_motor_frame(cls, slave_addr: int, motor_idx: int, speed_signed: int, line_ending="
") -> str:
        addr_hex = f"{max(1, min(247, slave_addr)):02X}"
        func_hex = f"{max(1, min(99, motor_idx)):02X}"
        sign = "+" if speed_signed >= 0 else "-"
        spd_val = max(0, min(255, abs(int(speed_signed))))
        body = f"{addr_hex}{func_hex}{sign}{spd_val:02X}"
        return f":{body}{cls.calc_lrc(body)}{line_ending}"


# =========================================================================
# 6. ЖУРНАЛ ДИАГНОСТИКИ, SERIAL-МОНИТОРА И БЛОКА УПРАВЛЕНИЯ
# =========================================================================
class ControlDiagnostics:
    def __init__(self):
        self.ping_ms = 0
        self.crc_errors = 0
        self.override_active = False
        # Три независимых журнала для вкладки МК -> Управление
        self.sent_buttons_log = [
            "[INIT] Радиомодуль HC-12 готов к передаче",
        ]
        self.serial_rx_log = [
            "SYS_BOOT: EUROBOT_2027_READY",
            "WAITING_FOR_ROBOT_LINK...",
        ]
        self.action_results_log = [
            "[OK] Ожидание команд оператора",
        ]
        # Отдельный буфер для Arduino IDE Serial Monitor
        self.serial_monitor_lines = [
            "Arduino Serial Monitor готов.",
        ]

    def log_sent(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.sent_buttons_log.append(f"[{ts}] TX >> {msg}")
        if len(self.sent_buttons_log) > 26:
            self.sent_buttons_log.pop(0)

    def log_serial_rx(self, msg):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {msg}" if engine_cvars["serial_timestamp"] else str(msg)
        self.serial_rx_log.append(line)
        if len(self.serial_rx_log) > 26:
            self.serial_rx_log.pop(0)
        self.serial_monitor_lines.append(line)
        if len(self.serial_monitor_lines) > 40:
            self.serial_monitor_lines.pop(0)

    def log_result(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.action_results_log.append(f"[{ts}] {msg}")
        if len(self.action_results_log) > 26:
            self.action_results_log.pop(0)

    def trigger_stop(self, reason="ROBOT_STOP"):
        self.override_active = True
        self.log_sent(f"CMD: {reason}")
        self.log_serial_rx("ACK: ROBOT_STOP ВЫПОЛНЕН")
        self.log_result("Робот остановлен. Ручной режим активен.")
        audio_fx.play("alert")


diag = ControlDiagnostics()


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
    sx, sy = w / 3000.0, h / 2000.0
    def X(mm): return int(round(mm * sx))
    def Y(mm): return int(round(mm * sy))
    def R(xm, ym, wm, hm): return pygame.Rect(X(xm), Y(ym), max(1, X(wm)), max(1, Y(hm)))

    surf.fill((64, 128, 56))
    font_grid = pygame.font.SysFont("consolas", max(8, Y(32)))
    for gx_mm in range(0, 3001, 100):
        px = X(gx_mm)
        maj = (gx_mm % 500 == 0)
        pygame.draw.line(surf, (86, 154, 78) if maj else (54, 112, 48), (px, 0), (px, h), 1)
        if maj and 0 < gx_mm < 3000:
            surf.blit(font_grid.render(str(gx_mm), True, (220, 240, 220)), (px + 2, Y(24)))
    for gy_mm in range(0, 2001, 100):
        py = Y(gy_mm)
        maj = (gy_mm % 500 == 0)
        pygame.draw.line(surf, (86, 154, 78) if maj else (54, 112, 48), (0, py), (w, py), 1)
        if maj and 0 < gy_mm < 2000:
            surf.blit(font_grid.render(str(gy_mm), True, (220, 240, 220)), (X(24), py + 2))

    pygame.draw.line(surf, (235, 242, 245), (X(1500), 0), (X(1500), h), 1)

    left_moat = [
        (X(420), Y(160)), (X(820), Y(220)), (X(1080), Y(540)),
        (X(1135), Y(1000)), (X(1080), Y(1460)), (X(820), Y(1780)),
        (X(420), Y(1840)), (X(420), Y(1600)), (X(790), Y(1350)),
        (X(870), Y(1000)), (X(790), Y(650)), (X(420), Y(400))
    ]
    right_moat = [(w - px, py) for (px, py) in left_moat]
    pygame.draw.polygon(surf, (184, 116, 54), [(px + X(26), py) for px, py in left_moat])
    pygame.draw.polygon(surf, (184, 116, 54), [(px - X(26), py) for px, py in right_moat])
    pygame.draw.polygon(surf, (24, 108, 196), left_moat)
    pygame.draw.polygon(surf, (24, 108, 196), right_moat)

    for bridge_x_mm in (1000, 1840):
        br = R(bridge_x_mm, 810, 160, 380)
        pygame.draw.rect(surf, (152, 92, 46), br)
        pygame.draw.rect(surf, (14, 58, 155), br, 2)

    left_court = [(X(0), Y(250)), (X(590), Y(250)), (X(855), Y(620)), (X(855), Y(1380)), (X(590), Y(1750)), (X(0), Y(1750))]
    right_court = [(w - px, py) for (px, py) in left_court]
    pygame.draw.polygon(surf, (206, 152, 18), left_court)
    pygame.draw.polygon(surf, (124, 152, 184), right_court)

    pygame.draw.rect(surf, (132, 136, 142), R(0, 750, 500, 500))
    pygame.draw.rect(surf, (245, 195, 25), R(0, 750, 500, 500), max(2, X(20)))
    pygame.draw.rect(surf, (132, 136, 142), R(2500, 750, 500, 500))
    pygame.draw.rect(surf, (18, 98, 168), R(2500, 750, 500, 500), max(2, X(20)))

    for sr, tc in [
        (R(0, 0, 450, 250), (245, 195, 25)), (R(0, 1750, 450, 250), (245, 195, 25)),
        (R(2550, 0, 450, 250), (18, 98, 168)), (R(2550, 1750, 450, 250), (18, 98, 168)),
    ]:
        pygame.draw.rect(surf, (176, 104, 42), sr)
        pygame.draw.rect(surf, tc, sr, max(2, X(16)))

    nav_top = [(X(180), Y(215)), (X(660), Y(215)), (X(1180), Y(565)), (X(1820), Y(565)), (X(2340), Y(215)), (X(2820), Y(215))]
    nav_bot = [(px, h - py) for (px, py) in nav_top]
    for path in (nav_top, nav_bot):
        pygame.draw.lines(surf, (15, 18, 20), False, path, max(4, Y(42)))
        pygame.draw.lines(surf, (248, 248, 248), False, path, max(2, Y(18)))

    for ax_mm, ay_mm in [(560, 520), (560, 1480), (2440, 520), (2440, 1480)]:
        draw_aruco_marker(surf, R(ax_mm - 55, ay_mm - 55, 110, 110), 42)

    emblem_r = R(1230, 810, 540, 380)
    pygame.draw.rect(surf, (206, 178, 122), emblem_r, border_radius=6)
    pygame.draw.rect(surf, (130, 95, 45), emblem_r, 2, border_radius=6)
    f_main = pygame.font.SysFont("georgia", max(11, Y(72)), bold=True)
    tm = f_main.render("CAMELOT", True, (168, 28, 22))
    surf.blit(tm, tm.get_rect(center=emblem_r.center))
    pygame.draw.rect(surf, (186, 182, 172), (0, 0, w, h), max(3, X(22)))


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
        self.vx = self.vy = self.omega = 0.0
        self.wheel_spin_phases = {}
        self.wheel_loads = {}

    def reset(self):
        self.vx = self.vy = self.omega = 0.0
        self.wheel_spin_phases.clear()
        self.wheel_loads.clear()

    def step(self, pos_vec, theta_rad, motors_cfg, motor_target_omega, dt, field_objects, crab_override_dir=0.0):
        if dt <= 0.0 or not motors_cfg:
            return pos_vec, theta_rad
        sum_vx = sum_vy = sum_omega = 0.0
        active_wheels = 0
        total_wheels = len(motors_cfg)
        omni_count = sum(1 for m in motors_cfg if m.get("wheel", "omni") == "omni")

        for m in motors_cfg:
            m_id = m["id"]
            w_mot = float(motor_target_omega.get(m_id, 0.0))
            r_w = float(m.get("radius", 22.0))
            a_rad = math.radians(-float(m.get("angle", 0.0)))
            w_type = m.get("wheel", "omni")
            self.wheel_spin_phases[m_id] = (self.wheel_spin_phases.get(m_id, 0.0) + w_mot * dt * 1.4) % math.tau
            self.wheel_loads[m_id] = min(1.0, abs(w_mot) / 13.5)
            if abs(w_mot) < 1e-4:
                continue
            active_wheels += 1
            v_rim = w_mot * r_w * 0.72
            fx = v_rim * math.cos(a_rad)
            fy = v_rim * math.sin(a_rad) * (0.12 if w_type == "standard" else 1.0)
            sum_vx += fx
            sum_vy += fy
            xl, yl = float(m["x"]), -float(m["y"])
            sum_omega += (xl * fy - yl * fx) / max(900.0, xl * xl + yl * yl)

        if active_wheels == 0 and abs(crab_override_dir) < 1e-4:
            return pos_vec, theta_rad

        sc = 1.0 / max(1.0, total_wheels * 0.52)
        vlx, vly = sum_vx * sc, sum_vy * sc
        omega_now = sum_omega * (1.25 / max(1.0, total_wheels * 0.45))

        if abs(crab_override_dir) > 1e-4 and omni_count >= 2:
            avg_w = sum(abs(float(motor_target_omega.get(m["id"], 0.0))) for m in motors_cfg) / max(1, total_wheels)
            avg_r = sum(float(m.get("radius", 22.0)) for m in motors_cfg) / max(1, total_wheels)
            vlx = 0.0
            vly = crab_override_dir * avg_w * avg_r * 0.72 * (omni_count / float(total_wheels))
            omega_now = 0.0

        ct, st = math.cos(theta_rad), math.sin(theta_rad)
        vx_w = vlx * ct - vly * st
        vy_w = vlx * st + vly * ct
        dx_scr, dy_scr = vx_w * dt, -vy_w * dt
        new_theta = (theta_rad + omega_now * dt) % math.tau

        final_pos = pygame.math.Vector2(pos_vec.x, pos_vec.y)
        for axis in ("x", "y"):
            tp = pygame.math.Vector2(final_pos.x + (dx_scr if axis == "x" else 0),
                                     final_pos.y + (dy_scr if axis == "y" else 0))
            hb = pygame.Rect(0, 0, 68, 68)
            hb.center = (round(tp.x), round(tp.y))
            blocked = False
            for obj in field_objects:
                if hb.colliderect(obj["rect"]):
                    if obj["type"] == "wall":
                        blocked = True
                    elif obj["type"] == "box":
                        mv = obj["rect"].move(round(dx_scr) if axis == "x" else 0, round(dy_scr) if axis == "y" else 0)
                        mv.clamp_ip(pygame.Rect(10, 10, FIELD_W - 20, FIELD_H - 20))
                        if not any(mv.colliderect(o["rect"]) for o in field_objects if o is not obj):
                            obj["rect"] = mv
                        else:
                            blocked = True
            if not blocked:
                final_pos = tp
        final_pos.x = max(44, min(FIELD_W - 44, final_pos.x))
        final_pos.y = max(44, min(FIELD_H - 44, final_pos.y))
        return final_pos, new_theta


robot_physics = ZeroDriftRobotPhysics()


def find_safe_spawn_position(field_objs, preferred_pos=(85, 300)):
    cx, cy = preferred_pos
    for radius in range(0, 420, 20):
        steps = 1 if radius == 0 else max(8, int(2 * math.pi * radius / 20))
        for s in range(steps):
            ang = 2.0 * math.pi * s / steps
            tx, ty = int(cx + math.cos(ang) * radius), int(cy + math.sin(ang) * radius)
            if not (55 <= tx <= FIELD_W - 55 and 55 <= ty <= FIELD_H - 55):
                continue
            tb = pygame.Rect(0, 0, 74, 74)
            tb.center = (tx, ty)
            if not any(tb.colliderect(o["rect"]) for o in field_objs):
                return pygame.math.Vector2(tx, ty)
    return pygame.math.Vector2(85, 300)


# =========================================================================
# 9. ФАЙЛОВАЯ СИСТЕМА (.TXT): robot, fields, demo, sessions, mcu
# =========================================================================
DIRS = {
    "demo": "demo",
    "sessions": "sessions",
    "robot": "robot",
    "fields": "fields",
    "mcu": "mcu",
}
for d_path in DIRS.values():
    os.makedirs(d_path, exist_ok=True)


def default_modules():
    return [
        {"id": "HC-12", "name": "HC-12 Radio", "kind": "hc12", "x": 0, "y": -18, "pins": {"TXD": None, "RXD": None, "SET": None}},
        {"id": "L298N", "name": "L298N Driver", "kind": "l298n", "x": 0, "y": 18, "pins": {"ENA": None, "IN1": None, "IN2": None, "ENB": None, "IN3": None, "IN4": None}},
    ]


def ensure_robot_modules(cfg):
    if "modules" not in cfg or not cfg["modules"]:
        cfg["modules"] = default_modules()
    for m in cfg.get("motors", []):
        if "pins" not in m:
            m["pins"] = {"PWM": None, "DIR": None}
    return cfg


def get_all_robot_elements(cfg):
    ensure_robot_modules(cfg)
    elems = []
    for m in cfg.get("motors", []):
        elems.append({"kind": "motor", "id": f"M{m['id']}", "ref": m, "label": f"Мотор M{m['id']} ({m.get('wheel', 'omni')})"})
    for mod in cfg.get("modules", []):
        elems.append({"kind": "module", "id": mod["id"], "ref": mod, "label": mod["name"]})
    return elems


def get_all_assigned_pins(cfg):
    pins = set()
    for el in get_all_robot_elements(cfg):
        for pval in el["ref"].get("pins", {}).values():
            if isinstance(pval, int):
                pins.add(pval)
    return pins


def are_all_pins_assigned(cfg):
    elems = get_all_robot_elements(cfg)
    if not elems:
        return False
    for el in elems:
        pdict = el["ref"].get("pins", {})
        if not pdict or any(v is None for v in pdict.values()):
            return False
    return True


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
            objs.append({"x": cx_px + off_x - 14, "y": cy_px - 10, "w": 28, "h": 20, "type": "box", "mat": "stone_box", "aruco_id": 13})
    return objs


def save_robot_txt(robot_cfg, filename=None):
    ensure_robot_modules(robot_cfg)
    if not filename:
        safe = "".join(c if c.isalnum() else "_" for c in robot_cfg["name"])[:24]
        filename = f"{safe}.txt"
    path = os.path.join(DIRS["robot"], filename)
    lines = [
        "# REM_ROBOT_BUILD_V2",
        f"NAME={robot_cfg['name']}",
        f"SHAPE={robot_cfg.get('shape', 'rect')}",
        "[MOTORS]",
    ]
    for m in robot_cfg.get("motors", []):
        pstr = ";".join(f"{k}:{'' if v is None else v}" for k, v in m.get("pins", {}).items())
        lines.append(f"MOTOR={m['id']},{m['x']},{m['y']},{m.get('wheel','omni')},{m.get('angle',0)},{m.get('radius',22)},{pstr}")
    lines.append("[MODULES]")
    for mod in robot_cfg.get("modules", []):
        pstr = ";".join(f"{k}:{'' if v is None else v}" for k, v in mod.get("pins", {}).items())
        lines.append(f"MOD={mod['id']},{mod['name']},{mod['kind']},{mod['x']},{mod['y']},{pstr}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    robot_cfg["_filename"] = filename
    return filename


def _parse_pins(pstr):
    out = {}
    if not pstr:
        return out
    for kv in pstr.split(";"):
        if ":" in kv:
            k, v = kv.split(":", 1)
            out[k] = int(v) if v.strip().isdigit() else None
    return out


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
                        pts = ln[6:].split(",")
                        if len(pts) >= 6:
                            m = {"id": int(pts[0]), "x": float(pts[1]), "y": float(pts[2]), "wheel": pts[3], "angle": float(pts[4]), "radius": float(pts[5])}
                            m["pins"] = _parse_pins(pts[6]) if len(pts) >= 7 else {"PWM": None, "DIR": None}
                            cfg["motors"].append(m)
                    elif ln.startswith("MOD="):
                        pts = ln[4:].split(",")
                        if len(pts) >= 6:
                            cfg["modules"].append({
                                "id": pts[0], "name": pts[1], "kind": pts[2],
                                "x": float(pts[3]), "y": float(pts[4]), "pins": _parse_pins(pts[5])
                            })
                if cfg["motors"]:
                    res.append(ensure_robot_modules(cfg))
        except Exception:
            pass
    if not res:
        defaults = [
            {"name": "Eurobot 4WD Omni", "shape": "rect",
             "motors": [
                 {"id": 1, "x": 36, "y": -44, "wheel": "omni", "angle": 0, "radius": 22, "pins": {"PWM": 3, "DIR": 4}},
                 {"id": 2, "x": 36, "y": 44, "wheel": "omni", "angle": 0, "radius": 22, "pins": {"PWM": 5, "DIR": 7}},
                 {"id": 3, "x": -36, "y": -44, "wheel": "omni", "angle": 0, "radius": 22, "pins": {"PWM": 6, "DIR": 8}},
                 {"id": 4, "x": -36, "y": 44, "wheel": "omni", "angle": 0, "radius": 22, "pins": {"PWM": 9, "DIR": 10}},
             ],
             "modules": [
                 {"id": "HC-12", "name": "HC-12 Radio", "kind": "hc12", "x": 0, "y": -18, "pins": {"TXD": 11, "RXD": 12, "SET": 13}},
                 {"id": "L298N", "name": "L298N Driver", "kind": "l298n", "x": 0, "y": 18, "pins": {"ENA": 14, "IN1": 15, "IN2": 16, "ENB": 17, "IN3": 18, "IN4": 19}},
             ]},
            {"name": "Eurobot 2WD Standard", "shape": "square",
             "motors": [
                 {"id": 1, "x": 0, "y": -44, "wheel": "standard", "angle": 0, "radius": 22, "pins": {"PWM": None, "DIR": None}},
                 {"id": 2, "x": 0, "y": 44, "wheel": "standard", "angle": 0, "radius": 22, "pins": {"PWM": None, "DIR": None}},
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
    lines = ["# REM_FIELD_CONFIG_V1", f"NAME={field_cfg['name']}", f"FLOOR={field_cfg.get('floor_mat', 'eurobot2027')}", "[OBJECTS]"]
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
        tr_f = {"name": "Тренировочный полигон", "floor_mat": "metal", "objects": [
            {"x": 240, "y": 140, "w": 40, "h": 260, "type": "wall", "mat": "brick", "aruco_id": 0},
            {"x": 720, "y": 180, "w": 40, "h": 260, "type": "wall", "mat": "brick", "aruco_id": 0},
            {"x": 460, "y": 260, "w": 44, "h": 44, "type": "box", "mat": "stone_box", "aruco_id": 13},
        ]}
        save_field_txt(eb, "eurobot_2027_camelot.txt")
        save_field_txt(tr_f, "training_arena.txt")
        res = [eb, tr_f]
    return res


def save_demo_txt(demo_name, events_list, filename=None):
    if not filename:
        filename = f"demo_{time.strftime('%Y%m%d_%H%M%S')}.txt"
    path = os.path.join(DIRS["demo"], filename)
    lines = ["# REM_DEMO_RECORD_V1", f"TITLE={demo_name}", f"CREATED={time.strftime('%Y-%m-%d %H:%M:%S')}", f"COUNT={len(events_list)}", "[FRAMES]"]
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
                        motors = {kv.split(":")[0]: int(kv.split(":")[1]) for kv in pts[1].split(";") if ":" in kv}
                        acts = {kv.split(":")[0]: int(kv.split(":")[1]) for kv in pts[2].split(";") if ":" in kv}
                        frames = pts[3].split("|") if len(pts) > 3 and pts[3] else []
                        d_obj["events"].append({"t_ms": t_ms, "motors": motors, "acts": acts, "frames": frames})
            res.append(d_obj)
        except Exception:
            pass
    if not res:
        sample_events = [
            {"t_ms": 0, "motors": {"1": 210, "2": 210, "3": 210, "4": 210}, "acts": {"1": 0, "2": 0, "3": 0}, "frames": [":0101+D22C", ":0102+D22B"]},
            {"t_ms": 900, "motors": {"1": -180, "2": 180, "3": -180, "4": 180}, "acts": {"1": 0, "2": 0, "3": 0}, "frames": [":0101-B44A", ":0102+B449"]},
            {"t_ms": 1600, "motors": {"1": 0, "2": 0, "3": 0, "4": 0}, "acts": {"1": 0, "2": 0, "3": 0}, "frames": [":0121+00DD"]},
        ]
        save_demo_txt("Выезд из Тронного Зала", sample_events, "demo_camelot_start.txt")
        return load_demos_from_txt()
    return res


def generate_arduino_firmware_txt(robot_cfg):
    fn = f"firmware_{int(time.time())}.txt"
    p = os.path.join(DIRS["mcu"], fn)
    lines = [
        f"// AUTO-GENERATED ARDUINO NANO FIRMWARE — {robot_cfg['name']}",
        f"// Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
    ]
    for el in get_all_robot_elements(robot_cfg):
        for pk, pv in el["ref"].get("pins", {}).items():
            lines.append(f"#define {el['id'].replace('-', '_')}_{pk} {pv}")
    lines.append("void setup() { Serial.begin(9600); }")
    lines.append("void loop() { /* HC-12 & L298N control loop */ }")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return fn


saved_robots = load_robots_from_txt()
saved_fields = load_fields_from_txt()
saved_demos = load_demos_from_txt()

active_robot_idx = 0
active_field_idx = 0


# =========================================================================
# 10. ЖУРНАЛ СЕССИЙ КЦ (ПОЛНОЕ ЛОГИРОВАНИЕ ВСЕХ ДЕЙСТВИЙ)
# =========================================================================
class CommandSessionRecorder:
    def __init__(self):
        self.sessions = []
        self.current_filename = f"session_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        self.current_header = f"========= {time.strftime('%Y-%m-%d %H:%M:%S')} ========="
        self.current_commands = ["open_window"]
        self.active_drive_cmd = None
        self.active_drive_start_ms = 0
        self.load_all_from_dir()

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
        return f"{header}\n" + ("; ".join(cmds) + ";" if cmds else "")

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
# 11. ТАЙМЕР МАТЧА И ПОДСЧЕТ БАЛЛОВ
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
# 12. КОНСОЛЬ РАЗРАБОТЧИКА (КОМАНДЫ ДЛЯ ВСЕГО В СИСТЕМЕ)
# =========================================================================
class DeveloperConsole:
    def __init__(self):
        self.is_open = False
        self.input_text = ""
        self.logs = [
            "REM // SYSTEM CONSOLE ('=' - открыть/закрыть, 'help' - список всех команд)",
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
        cmd_recorder.record(f"console_cmd {raw_cmd}")
        parts = raw_cmd.split()
        if not parts:
            return
        cmd = parts[0].lower()

        if cmd == "help":
            self.log("Команды: tab <id>, launch, menu, robot_stop, ping_robot, move_left/right/fwd/rev <cm>,")
            self.log("  lang <ru|en>, speed_mode <1..3>, score_add <n>, timer <start|pause|reset>,")
            self.log("  select_robot <idx>, select_field <idx>, respawn, sound <on|off>, clear, exit")
        elif cmd == "tab" and len(parts) > 1:
            t_id = parts[1].upper()
            valid = {"HOME", "PLAY", "CFG_ROBOT", "CFG_FIELD", "MCU", "RECORDS", "CC", "EXPLORER", "SETTINGS"}
            if t_id in valid:
                ctx["set_tab"](t_id)
                self.log(f"Переход на вкладку: {t_id}")
            else:
                self.log(f"Неизвестная вкладка: {t_id}")
        elif cmd == "launch":
            ctx["launch"](False)
            self.log("Запуск матча...")
        elif cmd == "menu":
            ctx["set_state"]("MENU")
        elif cmd == "robot_stop":
            diag.trigger_stop("КОНСОЛЬ: ROBOT_STOP")
            ctx["send_cmd"]("ROBOT_STOP", "Аварийный стоп", "Робот остановлен")
        elif cmd == "ping_robot":
            ctx["send_cmd"]("PING", "Запрос связи HC-12", "Робот на связи (OK)")
        elif cmd in ("move_left", "move_right", "move_fwd", "move_rev"):
            cm = parts[1] if len(parts) > 1 else "5"
            dir_name = {"move_left": "влево", "move_right": "вправо", "move_fwd": "вперед", "move_rev": "назад"}[cmd]
            ctx["send_cmd"](f"{cmd.upper()}_{cm}", f"Движение {dir_name} ({cm} см)", f"Проехал {dir_name} на {cm} см")
        elif cmd == "lang" and len(parts) > 1 and parts[1].lower() in ("ru", "en"):
            engine_cvars["lang"] = parts[1].lower()
            cmd_recorder.record(f"set_lang {engine_cvars['lang']}")
            self.log(f"Язык установлен: {engine_cvars['lang'].upper()}")
        elif cmd == "speed_mode" and len(parts) > 1:
            try:
                apply_speed_mode(int(parts[1]))
                self.log(f"Режим скорости: {engine_cvars['speed_mode']} (x{engine_cvars['sv_maxspeed']})")
            except ValueError:
                pass
        elif cmd == "score_add" and len(parts) > 1:
            try:
                match_tracker.add_score(int(parts[1]))
                self.log(f"Счет: {match_tracker.score}")
            except ValueError:
                pass
        elif cmd == "timer" and len(parts) > 1:
            sub = parts[1].lower()
            if sub == "start":
                match_tracker.running = True
            elif sub == "pause":
                match_tracker.running = False
            elif sub == "reset":
                match_tracker.reset()
        elif cmd == "select_robot" and len(parts) > 1:
            try:
                ctx["select_robot"](int(parts[1]))
            except ValueError:
                pass
        elif cmd == "select_field" and len(parts) > 1:
            try:
                ctx["select_field"](int(parts[1]))
            except ValueError:
                pass
        elif cmd == "sound" and len(parts) > 1:
            engine_cvars["sound_enabled"] = (parts[1].lower() in ("on", "1", "true"))
        elif cmd == "respawn":
            ctx["respawn"]()
        elif cmd == "clear":
            self.logs.clear()
        elif cmd == "exit":
            ctx["quit"]()
        else:
            self.log(f"Неизвестная команда: '{cmd}'. Введите help.")

    def draw(self, surface):
        if not self.is_open:
            return
        panel = pygame.Surface((BASE_W, 214), pygame.SRCALPHA)
        panel.fill((8, 12, 10, 236))
        pygame.draw.line(panel, UI_ACCENT_GREEN, (0, 212), (BASE_W, 212), 2)
        surface.blit(panel, (0, TOPBAR_H))
        surface.blit(self.font.render("REM // CONSOLE", True, UI_ACCENT_GREEN), (14, TOPBAR_H + 6))
        for idx, line in enumerate(self.logs[-8:]):
            surface.blit(self.font.render(line, True, UI_TEXT_MAIN), (14, TOPBAR_H + 26 + idx * 17))
        pygame.draw.rect(surface, (18, 28, 23), (12, TOPBAR_H + 176, BASE_W - 24, 26), border_radius=5)
        pygame.draw.rect(surface, UI_ACCENT_GREEN, (12, TOPBAR_H + 176, BASE_W - 24, 26), 1, border_radius=5)
        surface.blit(self.font.render(f"> {self.input_text}_", True, UI_ACCENT_LIME), (18, TOPBAR_H + 180))


dev_console = DeveloperConsole()


# =========================================================================
# 13. SERIAL-ПОРТЫ (РАДИОМОДУЛЬ КОМПЬЮТЕРА/ARDUINO И ПУЛЬТ)
# =========================================================================
def scan_serial_ports():
    if not HAS_SERIAL:
        return ["COM3", "COM4", "COM5"]
    ports = [p.device for p in serial.tools.list_ports.comports()]
    return ports if ports else ["COM3", "COM4"]


available_ports = scan_serial_ports()
radio_com_port = available_ports[0]
remote_com_port = available_ports[1] if len(available_ports) > 1 else available_ports[0]
BAUD_OPTIONS = [9600, 19200, 38400, 57600, 115200]
radio_baud_rate = 9600
remote_baud_rate = 9600
SerialRobotObj = None
SerialRemoteObj = None


# =========================================================================
# 14. ОТРИСОВКА РОБОТА (МОТОРЫ + HC-12 + L298N) И МИНИ-ПУЛЬТА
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
            pts = [(rx, wheel_y + 15 * ss), (rx + 5 * ss, wheel_y + 2 * ss), (rx + 9 * ss, wheel_y + 2 * ss), (rx + 4 * ss, wheel_y + 15 * ss)] if diag > 0 else                   [(rx, wheel_y + 2 * ss), (rx + 5 * ss, wheel_y + 15 * ss), (rx + 9 * ss, wheel_y + 15 * ss), (rx + 4 * ss, wheel_y + 2 * ss)]
            pygame.draw.polygon(surf, (22, 26, 32), pts)
    else:
        pygame.draw.rect(surf, (34, 38, 46), (0, wheel_y, sw, 17 * ss), border_radius=3 * ss)
        step_px = 8 * ss
        phase_shift = int(((spin_phase / math.tau) * step_px) % step_px)
        for base_rx in range(-step_px, sw + step_px, step_px):
            pygame.draw.rect(surf, (68, 76, 90), (base_rx + phase_shift, wheel_y + 2 * ss, 4 * ss, 13 * ss))
    return surf


def render_robot_config_surface(cfg, scale=1.0, spin_phases=None, motor_loads=None, show_modules=True):
    ensure_robot_modules(cfg)
    ss = 2 if engine_cvars["r_hd_supersample"] else 1
    base_size = 196
    surf = pygame.Surface((base_size * ss, base_size * ss), pygame.SRCALPHA)
    cx, cy = (base_size * ss) // 2, (base_size * ss) // 2
    shape = cfg.get("shape", "square")
    font_m = pygame.font.SysFont("arial", 10 * ss, bold=True)

    if shape == "square":
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 50 * ss, cy - 50 * ss, 100 * ss, 100 * ss), 3 * ss, border_radius=12 * ss)
        pygame.draw.rect(surf, UI_ACCENT_GREEN, (cx + 35 * ss, cy - 11 * ss, 10 * ss, 22 * ss), border_radius=3 * ss)
    elif shape == "circle":
        pygame.draw.circle(surf, (195, 218, 240, 235), (cx, cy), 56 * ss)
        pygame.draw.circle(surf, (95, 125, 155), (cx, cy), 56 * ss, 3 * ss)
        pygame.draw.polygon(surf, UI_ACCENT_GREEN, [(cx + 50 * ss, cy), (cx + 35 * ss, cy - 9 * ss), (cx + 35 * ss, cy + 9 * ss)])
    else:
        pygame.draw.rect(surf, (185, 208, 232, 235), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), border_radius=12 * ss)
        pygame.draw.rect(surf, (85, 112, 142), (cx - 64 * ss, cy - 42 * ss, 128 * ss, 84 * ss), 3 * ss, border_radius=12 * ss)
        pygame.draw.polygon(surf, UI_ACCENT_GREEN, [(cx + 58 * ss, cy), (cx + 43 * ss, cy - 9 * ss), (cx + 43 * ss, cy + 9 * ss)])

    # Модули: HC-12 (сине-бирюзовый) и L298N (красно-бордовый)
    if show_modules:
        for mod in cfg.get("modules", []):
            mx = cx + int(mod["x"] * ss)
            my = cy + int(mod["y"] * ss)
            if mod["kind"] == "hc12":
                mr = pygame.Rect(mx - 20 * ss, my - 11 * ss, 40 * ss, 22 * ss)
                pygame.draw.rect(surf, (24, 110, 142), mr, border_radius=4 * ss)
                pygame.draw.rect(surf, UI_ACCENT_CYAN, mr, max(1, ss), border_radius=4 * ss)
                lbl = font_m.render("HC-12", True, (255, 255, 255))
            else:
                mr = pygame.Rect(mx - 22 * ss, my - 13 * ss, 44 * ss, 26 * ss)
                pygame.draw.rect(surf, (162, 34, 42), mr, border_radius=4 * ss)
                pygame.draw.rect(surf, (245, 170, 170), mr, max(1, ss), border_radius=4 * ss)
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
# 15. СОСТОЯНИЕ ПРИЛОЖЕНИЯ И ШРИФТЫ
# =========================================================================
clock = pygame.time.Clock()
font_title = pygame.font.SysFont("arial", 21, bold=True)
font_card  = pygame.font.SysFont("arial", 15, bold=True)
font_btn   = pygame.font.SysFont("arial", 19, bold=True)
font_hud   = pygame.font.SysFont("arial", 13, bold=True)
font_mono  = pygame.font.SysFont("consolas", 13, bold=True)

btn_launch_go   = UIButton("launch", "btn_launch", accent=UI_ACCENT_GREEN, is_primary=True)
btn_open_modal  = UIButton("modal_opt", "btn_quick_opt", accent=UI_ACCENT_CYAN)
btn_close_modal = UIButton("modal_cls", "btn_done", accent=UI_ACCENT_GREEN, is_primary=True)
btn_mcu_upload  = UIButton("mcu_go", "btn_upload_code", accent=UI_ACCENT_GREEN, is_primary=True)

toggle_sound = UIToggle(True)
toggle_score = UIToggle(True)

modal_open = False
modal_spring = Spring(0.0, stiffness=280.0, damping=18.0)

programm_run = True
game_state = "MENU"
menu_tab = "HOME"
nav_indicator_y = float(TOPBAR_H + 10)

# Подвкладки МК: CODE | SERIAL | CONTROL (Настройки и пины переехали в ОПЦИИ)
mcu_subtab = "CODE"
mcu_code_sel_idx = 0
serial_input_text = ""

# Режим коррекции подключений во вкладке РОБОТ
robot_pin_mode = False
selected_elem_ref = None      # dict из get_all_robot_elements()
elem_zoom_spring = Spring(0.0, stiffness=260.0, damping=18.0)
pin_input_modal = None        # {"elem": ..., "pin_name": ..., "text": "", "error": ""}
upload_com_modal = False
upload_selected_port = radio_com_port

# Перетаскивание элементов во вкладке РОБОТ
selected_draft_motor = None
drag_item = None              # ("motor", idx) или ("module", idx)

# Проводник
explorer_folder = "robot"
explorer_sel_idx = 0

selected_session_idx = 0
cc_editor_text = cmd_recorder.format_session_script(cmd_recorder.sessions[0])

selected_record_idx = 0
rec_editor_text = saved_demos[0]["raw_text"] if saved_demos else ""

draft_robot = copy.deepcopy(saved_robots[0])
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


def respawn_robot_safely():
    global robot_pos, robot_theta
    robot_physics.reset()
    cur_fld = saved_fields[active_field_idx]
    pref = (85, 300) if cur_fld.get("floor_mat") == "eurobot2027" else (FIELD_W // 2, FIELD_H // 2)
    robot_pos = find_safe_spawn_position(live_field_objects, pref)
    robot_theta = 0.0


def launch_match_with_demo(auto_play_demo=False):
    global game_state, load_start_ticks, is_playing_demo, demo_play_start_ms, demo_play_cursor
    cmd_recorder.record("launch_demo" if auto_play_demo else "launch_match")
    game_state = "LOADING"
    load_start_ticks = pygame.time.get_ticks()
    if auto_play_demo and recorded_demo_events:
        is_playing_demo = True
        demo_play_start_ms = load_start_ticks + 600
        demo_play_cursor = 0
    else:
        is_playing_demo = False


def send_radio_command(tx_cmd, sent_desc, result_desc):
    diag.log_sent(f"{tx_cmd} ({sent_desc})")
    cmd_recorder.record(f"radio_tx {tx_cmd}")
    if SerialRobotObj is not None and SerialRobotObj.is_open:
        try:
            SerialRobotObj.write((tx_cmd + "\r\n").encode("ascii"))
        except Exception as e:
            diag.log_serial_rx(f"TX_ERR: {e}")
    else:
        diag.log_serial_rx(f"ACK: {tx_cmd}")
    diag.log_result(result_desc)


def poll_serial_ports():
    if SerialRobotObj is not None and SerialRobotObj.is_open:
        try:
            while SerialRobotObj.in_waiting > 0:
                raw = SerialRobotObj.readline().decode("utf-8", errors="ignore").strip()
                if raw:
                    diag.log_serial_rx(raw)
                    if raw.startswith(":") and not ModbusAsciiProtocol.verify_frame(raw):
                        diag.crc_errors += 1
        except Exception as e:
            diag.log_serial_rx(f"ROBOT_ERR: {e}")

    if SerialRemoteObj is not None and SerialRemoteObj.is_open:
        try:
            while SerialRemoteObj.in_waiting > 0:
                rcmd = SerialRemoteObj.readline().decode("utf-8", errors="ignore").strip().upper()
                if rcmd:
                    diag.log_sent(f"[Пульт Arduino] {rcmd}")
                    if rcmd == "STOP":
                        diag.trigger_stop("Пульт Arduino: STOP")
                    elif rcmd in ("LEFT", "RIGHT", "FWD", "REV"):
                        send_radio_command(f"MANUAL_{rcmd}", "Пульт Arduino", f"Выполнено: {rcmd}")
        except Exception as e:
            diag.log_serial_rx(f"REMOTE_ERR: {e}")


def draw_grid_canvas(surface, rect):
    pygame.draw.rect(surface, (13, 20, 17), rect, border_radius=8)
    for gx in range(rect.left, rect.right, 20):
        col = (28, 46, 36) if (gx - rect.left) % 100 == 0 else (18, 29, 23)
        pygame.draw.line(surface, col, (gx, rect.top), (gx, rect.bottom), 1)
    for gy in range(rect.top, rect.bottom, 20):
        col = (28, 46, 36) if (gy - rect.top) % 100 == 0 else (18, 29, 23)
        pygame.draw.line(surface, col, (rect.left, gy), (rect.right, gy), 1)
    pygame.draw.rect(surface, UI_BORDER_DIM, rect, 1, border_radius=8)


def draw_topbar(surface, fps_val, telemetry_str, mouse_pos, mouse_clicked):
    global programm_run
    bar_r = pygame.Rect(0, 0, BASE_W, TOPBAR_H)
    pygame.draw.rect(surface, (8, 12, 10), bar_r)
    pygame.draw.line(surface, UI_ACCENT_GREEN, (0, TOPBAR_H - 1), (BASE_W, TOPBAR_H - 1), 1)
    pygame.draw.circle(surface, UI_ACCENT_GREEN, (15, TOPBAR_H // 2), 4)
    surface.blit(pygame.font.SysFont("arial", 13, bold=True).render("REM // EUROBOT 2027", True, UI_TEXT_MAIN), (28, 9))

    if engine_cvars["cl_showfps"]:
        info_s = pygame.font.SysFont("consolas", 12, bold=True).render(f"FPS:{int(fps_val)} | {telemetry_str}", True, UI_ACCENT_LIME)
        surface.blit(info_s, (BASE_W - info_s.get_width() - 118, 10))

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
        toggle_fullscreen()
    elif btn_min.collidepoint(mouse_pos) and mouse_clicked:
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

    # Искры спавнятся ТОЛЬКО в главном окне (HOME)
    home_sparks.update(dt_clamped, spawn_ambient=(game_state == "MENU" and menu_tab == "HOME"))
    poll_serial_ports()

    def _set_tab(t_id):
        global menu_tab, game_state
        game_state = "MENU"
        menu_tab = t_id
        cmd_recorder.record(f"tab_switch {t_id}")

    def _set_state(st):
        global game_state
        game_state = st
        cmd_recorder.record(f"state_switch {st}")

    def _sel_robot(idx):
        global active_robot_idx
        if 0 <= idx < len(saved_robots):
            active_robot_idx = idx
            cmd_recorder.record(f"select_robot {idx}")

    def _sel_field(idx):
        global active_field_idx
        if 0 <= idx < len(saved_fields):
            active_field_idx = idx
            cmd_recorder.record(f"select_field {idx}")

    def _quit():
        global programm_run
        programm_run = False

    ctx = {
        "respawn": respawn_robot_safely,
        "send_cmd": send_radio_command,
        "set_tab": _set_tab,
        "set_state": _set_state,
        "launch": launch_match_with_demo,
        "select_robot": _sel_robot,
        "select_field": _sel_field,
        "quit": _quit,
    }

    any_modal = modal_open or (pin_input_modal is not None) or upload_com_modal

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
            drag_item = None
            drag_field_obj = None
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11:
                toggle_fullscreen()
                continue
            if event.key in (pygame.K_F1, pygame.K_F2, pygame.K_F3):
                m_num = 1 if event.key == pygame.K_F1 else (2 if event.key == pygame.K_F2 else 3)
                apply_speed_mode(m_num)
                cmd_recorder.record(f"speed_mode {m_num}")
                show_toast(f"Скорость: x{engine_cvars['sv_maxspeed']}")

            # Ввод в модальное окно пина Arduino Nano
            if pin_input_modal is not None:
                if event.key == pygame.K_ESCAPE:
                    pin_input_modal = None
                elif event.key == pygame.K_BACKSPACE:
                    pin_input_modal["text"] = pin_input_modal["text"][:-1]
                    pin_input_modal["error"] = ""
                elif event.key == pygame.K_RETURN:
                    used = get_all_assigned_pins(draft_robot)
                    cur_v = pin_input_modal["elem"]["ref"]["pins"].get(pin_input_modal["pin_name"])
                    ok, pnum, err = validate_arduino_nano_pin(pin_input_modal["text"], used, cur_v)
                    if ok:
                        pin_input_modal["elem"]["ref"]["pins"][pin_input_modal["pin_name"]] = pnum
                        cmd_recorder.record(f"robot_set_pin {pin_input_modal['elem']['id']}.{pin_input_modal['pin_name']}={pnum}")
                        show_toast(f"Пин {pin_input_modal['pin_name']} -> D{pnum}")
                        pin_input_modal = None
                    else:
                        pin_input_modal["error"] = err
                        audio_fx.play("alert")
                elif event.unicode and event.unicode.isprintable():
                    pin_input_modal["text"] += event.unicode
                    pin_input_modal["error"] = ""
                continue

            # Ввод в редакторе КЦ или ЗАПИСЬ
            if game_state == "MENU" and menu_tab in ("CC", "RECORDS") and not any_modal:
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

            # Ввод в Serial Monitor
            if game_state == "MENU" and menu_tab == "MCU" and mcu_subtab == "SERIAL" and not any_modal:
                if event.key == pygame.K_RETURN and serial_input_text.strip():
                    msg_tx = serial_input_text.strip()
                    serial_input_text = ""
                    send_radio_command(msg_tx, "Serial Monitor", f"Отправлено: {msg_tx}")
                    continue
                elif event.key == pygame.K_BACKSPACE:
                    serial_input_text = serial_input_text[:-1]
                    continue
                elif event.unicode and event.unicode.isprintable():
                    serial_input_text += event.unicode
                    continue

            # Клавиши ручного управления во вкладке МК -> Управление
            if game_state == "MENU" and menu_tab == "MCU" and mcu_subtab == "CONTROL" and not any_modal:
                if event.key == pygame.K_LEFT:
                    send_radio_command("MOVE_LEFT_2CM", "Клавиша ◄", "Проехал налево (2 см)")
                elif event.key == pygame.K_RIGHT:
                    send_radio_command("MOVE_RIGHT_2CM", "Клавиша ►", "Проехал направо (2 см)")
                elif event.key == pygame.K_UP:
                    send_radio_command("MOVE_FWD_5CM", "Клавиша ▲", "Проехал вперед (5 см)")
                elif event.key == pygame.K_DOWN:
                    send_radio_command("MOVE_REV_5CM", "Клавиша ▼", "Проехал назад (5 см)")
                elif event.key == pygame.K_SPACE:
                    diag.trigger_stop("Пробел: ROBOT_STOP")

            if game_state == "GAME":
                if event.key == pygame.K_r:
                    is_recording_demo = not is_recording_demo
                    is_playing_demo = False
                    if is_recording_demo:
                        recorded_demo_events.clear()
                        demo_record_start_ms = now_ms
                        cmd_recorder.record("demo_record_start")
                        show_toast("● ЗАПИСЬ МАРШРУТА")
                    else:
                        fn = save_demo_txt(f"Запись полигона ({len(recorded_demo_events)})", recorded_demo_events)
                        saved_demos[:] = load_demos_from_txt()
                        cmd_recorder.record(f"demo_record_save {fn}")
                        show_toast(f"Сохранено: demo/{fn}")
                elif event.key == pygame.K_p and recorded_demo_events:
                    is_recording_demo = False
                    is_playing_demo = not is_playing_demo
                    demo_play_start_ms = now_ms
                    demo_play_cursor = 0
                elif event.key == pygame.K_t:
                    match_tracker.toggle()

    # =====================================================================
    # ГЛАВНОЕ МЕНЮ
    # =====================================================================
    if game_state == "MENU":
        virtual_screen.blit(tactical_bg, (0, 0))
        if menu_tab == "HOME":
            home_sparks.draw_home_only(virtual_screen)

        nav_w = 90
        pygame.draw.rect(virtual_screen, (11, 17, 14), (0, TOPBAR_H, nav_w, BASE_H - TOPBAR_H))
        pygame.draw.line(virtual_screen, UI_BORDER_DIM, (nav_w, TOPBAR_H), (nav_w, BASE_H), 1)

        nav_buttons = [
            {"id": "HOME",      "y": TOPBAR_H + 10,  "hint": tr("nav_home")},
            {"id": "PLAY",      "y": TOPBAR_H + 82,  "hint": tr("nav_play")},
            {"id": "CFG_ROBOT", "y": TOPBAR_H + 154, "hint": tr("nav_robot")},
            {"id": "CFG_FIELD", "y": TOPBAR_H + 226, "hint": tr("nav_field")},
            {"id": "MCU",       "y": TOPBAR_H + 298, "hint": tr("nav_mcu")},
            {"id": "RECORDS",   "y": TOPBAR_H + 370, "hint": tr("nav_records")},
            {"id": "CC",        "y": TOPBAR_H + 442, "hint": tr("nav_cc")},
            {"id": "EXPLORER",  "y": TOPBAR_H + 514, "hint": tr("nav_explorer")},
            {"id": "SETTINGS",  "y": TOPBAR_H + 586, "hint": tr("nav_settings")},
        ]

        target_nav_y = next((nb["y"] for nb in nav_buttons if nb["id"] == menu_tab), TOPBAR_H + 10)
        nav_indicator_y += (target_nav_y - nav_indicator_y) * min(1.0, dt_clamped * 18.0)
        pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, (0, int(nav_indicator_y) + 6, 4, 48), border_radius=2)

        for nb in nav_buttons:
            br = pygame.Rect(10, nb["y"], 70, 58)
            is_act = (menu_tab == nb["id"])
            is_hov = br.collidepoint(mouse_pos) and not any_modal
            if is_hov and mouse_clicked:
                if menu_tab != nb["id"]:
                    menu_tab = nb["id"]
                    robot_pin_mode = False
                    selected_elem_ref = None
                    cmd_recorder.record(f"tab_switch {menu_tab}")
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

            if is_act or is_hov:
                draw_card(virtual_screen, br, hovered=is_hov, active=is_act)

            cx, cy = br.centerx, br.centery - 7
            c_ico = (255, 255, 255) if is_act else (UI_ACCENT_LIME if is_hov else UI_TEXT_MUTED)
            if nb["id"] == "HOME":
                pygame.draw.polygon(virtual_screen, c_ico, [(cx, cy - 10), (cx - 10, cy), (cx + 10, cy)], 2)
                pygame.draw.rect(virtual_screen, c_ico, (cx - 6, cy, 12, 9), 2)
            elif nb["id"] == "PLAY":
                pygame.draw.circle(virtual_screen, c_ico, (cx, cy), 11, 2)
                pygame.draw.polygon(virtual_screen, c_ico, [(cx - 3, cy - 5), (cx - 3, cy + 5), (cx + 6, cy)])
            elif nb["id"] == "CFG_ROBOT":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 9, cy - 5, 18, 12), 2, border_radius=3)
                pygame.draw.line(virtual_screen, c_ico, (cx, cy - 5), (cx, cy - 10), 2)
            elif nb["id"] == "CFG_FIELD":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 10, cy - 8, 20, 16), 2)
                pygame.draw.line(virtual_screen, c_ico, (cx, cy - 8), (cx, cy + 8), 1)
            elif nb["id"] == "MCU":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 8, cy - 8, 16, 16), 2, border_radius=2)
                for p_off in (-4, 0, 4):
                    pygame.draw.line(virtual_screen, c_ico, (cx - 12, cy + p_off), (cx - 8, cy + p_off), 2)
                    pygame.draw.line(virtual_screen, c_ico, (cx + 8, cy + p_off), (cx + 12, cy + p_off), 2)
            elif nb["id"] == "RECORDS":
                pygame.draw.circle(virtual_screen, UI_ACCENT_RED if is_act else c_ico, (cx, cy), 7)
                pygame.draw.circle(virtual_screen, c_ico, (cx, cy), 11, 1)
            elif nb["id"] == "CC":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 10, cy - 8, 20, 16), 2, border_radius=2)
                pygame.draw.line(virtual_screen, c_ico, (cx - 5, cy - 2), (cx - 1, cy + 1), 2)
            elif nb["id"] == "EXPLORER":
                pygame.draw.rect(virtual_screen, c_ico, (cx - 10, cy - 5, 20, 13), 2, border_radius=2)
                pygame.draw.rect(virtual_screen, c_ico, (cx - 10, cy - 9, 9, 4), 2)
            elif nb["id"] == "SETTINGS":
                pygame.draw.circle(virtual_screen, c_ico, (cx, cy), 8, 2)
                pygame.draw.circle(virtual_screen, c_ico, (cx, cy), 3)

            lbl = pygame.font.SysFont("arial", 9, bold=True).render(nb["hint"], True, c_ico)
            virtual_screen.blit(lbl, lbl.get_rect(center=(cx, br.bottom - 10)))

        work_x = nav_w + 22
        base_y = TOPBAR_H + 16
        work_w = BASE_W - work_x - 22

        # -----------------------------------------------------------------
        # 1. HOME (ГЛАВНОЕ ОКНО — ЕДИНСТВЕННОЕ С ИСКРАМИ)
        # -----------------------------------------------------------------
        if menu_tab == "HOME":
            virtual_screen.blit(font_title.render(tr("home_title"), True, UI_ACCENT_LIME), (work_x, base_y))
            virtual_screen.blit(font_hud.render(tr("home_sub"), True, UI_TEXT_MUTED), (work_x, base_y + 28))

            view_area = pygame.Rect(work_x, base_y + 56, 730, 580)
            draw_card(virtual_screen, view_area, active=True, accent=UI_ACCENT_GREEN)
            cur_r = saved_robots[active_robot_idx]
            demo_spin = {m["id"]: (now_ms * 0.004) for m in cur_r["motors"]}
            demo_load = {m["id"]: (0.45 + 0.45 * math.sin(now_ms * 0.003 + i)) for i, m in enumerate(cur_r["motors"])}
            r_showcase = render_robot_config_surface(cur_r, 2.35, spin_phases=demo_spin, motor_loads=demo_load)
            virtual_screen.blit(r_showcase, r_showcase.get_rect(center=view_area.center))

            stat_box = pygame.Rect(work_x + 748, base_y + 56, work_w - 748, 500)
            draw_card(virtual_screen, stat_box)
            virtual_screen.blit(font_card.render(tr("status_title"), True, UI_ACCENT_GREEN), (stat_box.x + 16, stat_box.y + 16))
            bx_in, bw_in = stat_box.x + 14, stat_box.w - 28
            cur_f = saved_fields[active_field_idx]
            draw_status_row(virtual_screen, bx_in, stat_box.y + 48, bw_in, 32, "ROBOT:", cur_r["name"][:20], UI_ACCENT_GREEN)
            draw_status_row(virtual_screen, bx_in, stat_box.y + 86, bw_in, 32, "MOTORS:", f"{len(cur_r['motors'])}", UI_ACCENT_LIME)
            draw_status_row(virtual_screen, bx_in, stat_box.y + 124, bw_in, 32, "FIELD:", cur_f["name"][:20], UI_ACCENT_GOLD)
            draw_status_row(virtual_screen, bx_in, stat_box.y + 162, bw_in, 32, "PINS:", "READY" if are_all_pins_assigned(cur_r) else "INCOMPLETE", UI_ACCENT_GREEN if are_all_pins_assigned(cur_r) else UI_ACCENT_GOLD)
            draw_status_row(virtual_screen, bx_in, stat_box.y + 200, bw_in, 32, "HC-12:", radio_com_port if (SerialRobotObj and SerialRobotObj.is_open) else "OFFLINE", UI_ACCENT_GREEN if (SerialRobotObj and SerialRobotObj.is_open) else UI_ACCENT_RED)

            f_kc = pygame.font.SysFont("consolas", 11, bold=True)
            for row_k, (k_str, desc_str) in enumerate([
                ("▲ ▼ ◄ ►", "Движение / Разворот"),
                ("[ / ]", "Крабовый ход"),
                ("R / P", "Запись и повтор"),
                ("=", "Системная консоль"),
                ("F11", "Полный экран"),
            ]):
                yk = stat_box.y + 258 + row_k * 32
                wk = draw_keycap(virtual_screen, bx_in, yk, k_str, f_kc)
                virtual_screen.blit(font_hud.render(desc_str, True, UI_TEXT_MAIN), (bx_in + wk + 10, yk + 4))

            if btn_open_modal.update_and_draw(virtual_screen, pygame.Rect(bx_in, stat_box.bottom - 52, bw_in, 40), mouse_pos, mouse_clicked and not any_modal, dt_clamped, now_ms, font_card):
                modal_open = True
                modal_spring.target = 1.0

        # -----------------------------------------------------------------
        # 2. PLAY (ВЫБОР РОБОТА И ПОЛЯ)
        # -----------------------------------------------------------------
        elif menu_tab == "PLAY":
            virtual_screen.blit(font_title.render(tr("play_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            virtual_screen.blit(font_card.render(tr("play_pick_r"), True, UI_ACCENT_GREEN), (work_x, base_y + 38))
            for i, r_cfg in enumerate(saved_robots[:5]):
                c_rect = pygame.Rect(work_x + i * 224, base_y + 68, 210, 246)
                is_hov = c_rect.collidepoint(mouse_pos) and not any_modal
                is_sel = (active_robot_idx == i)
                if is_hov and mouse_clicked:
                    _sel_robot(i)
                    audio_fx.play("click")
                draw_card(virtual_screen, c_rect, hovered=is_hov, active=is_sel, show_checkmark=True)
                r_img = render_robot_config_surface(r_cfg, 0.85)
                virtual_screen.blit(r_img, r_img.get_rect(center=(c_rect.centerx, c_rect.y + 92)))
                tn = font_card.render(r_cfg["name"][:20], True, UI_TEXT_MAIN)
                virtual_screen.blit(tn, tn.get_rect(center=(c_rect.centerx, c_rect.y + 184)))
                badge_r = pygame.Rect(c_rect.centerx - 54, c_rect.y + 206, 108, 26)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if is_sel else (26, 40, 32), badge_r, border_radius=5)
                bt = font_hud.render(tr("selected") if is_sel else tr("select"), True, (8, 16, 11) if is_sel else UI_TEXT_MAIN)
                virtual_screen.blit(bt, bt.get_rect(center=badge_r.center))

            virtual_screen.blit(font_card.render(tr("play_pick_f"), True, UI_ACCENT_GREEN), (work_x, base_y + 336))
            for f_i, f_cfg in enumerate(saved_fields[:4]):
                f_rect = pygame.Rect(work_x + f_i * 280, base_y + 366, 266, 216)
                is_hov = f_rect.collidepoint(mouse_pos) and not any_modal
                is_sel = (active_field_idx == f_i)
                if is_hov and mouse_clicked:
                    _sel_field(f_i)
                    audio_fx.play("click")
                draw_card(virtual_screen, f_rect, hovered=is_hov, active=is_sel, show_checkmark=True)
                mini_f = pygame.transform.smoothscale(get_floor_surface(f_cfg.get("floor_mat", "eurobot2027")), (236, 140))
                virtual_screen.blit(mini_f, (f_rect.x + 15, f_rect.y + 15))
                fn_t = font_card.render(f_cfg["name"][:24], True, UI_TEXT_MAIN)
                virtual_screen.blit(fn_t, fn_t.get_rect(center=(f_rect.centerx, f_rect.y + 182)))

        # -----------------------------------------------------------------
        # 3. CFG_ROBOT (ДВИЖЕНИЕ ЭЛЕМЕНТОВ + HC-12 + L298N + КОРРЕКЦИЯ ПИНОВ)
        # -----------------------------------------------------------------
        elif menu_tab == "CFG_ROBOT":
            ensure_robot_modules(draft_robot)
            virtual_screen.blit(font_title.render(tr("robot_title"), True, UI_TEXT_MAIN), (work_x, base_y))

            if not robot_pin_mode:
                left_p = pygame.Rect(work_x, base_y + 42, 248, 620)
                draw_card(virtual_screen, left_p)

                b_add_m = pygame.Rect(left_p.x + 14, left_p.y + 16, 220, 38)
                pygame.draw.rect(virtual_screen, (26, 46, 36), b_add_m, border_radius=6)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_add_m, 1, border_radius=6)
                virtual_screen.blit(font_hud.render(tr("btn_add_motor"), True, UI_TEXT_MAIN), (b_add_m.x + 28, b_add_m.y + 11))
                if b_add_m.collidepoint(mouse_pos) and mouse_clicked and not any_modal and len(draft_robot["motors"]) < 5:
                    used = {m["id"] for m in draft_robot["motors"]}
                    nid = next(i for i in range(1, 99) if i not in used)
                    draft_robot["motors"].append({"id": nid, "x": 0, "y": 0, "wheel": "omni", "angle": 0, "radius": 22, "pins": {"PWM": None, "DIR": None}})
                    selected_draft_motor = len(draft_robot["motors"]) - 1
                    cmd_recorder.record(f"robot_add_motor M{nid}")

                if selected_draft_motor is not None and 0 <= selected_draft_motor < len(draft_robot["motors"]):
                    cm = draft_robot["motors"][selected_draft_motor]
                    b_wt = pygame.Rect(left_p.x + 14, left_p.y + 64, 220, 34)
                    pygame.draw.rect(virtual_screen, (24, 52, 40), b_wt, border_radius=6)
                    virtual_screen.blit(font_hud.render(f"M{cm['id']}: {cm['wheel'].upper()}", True, UI_ACCENT_LIME), (b_wt.x + 18, b_wt.y + 9))
                    if b_wt.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        cm["wheel"] = "standard" if cm["wheel"] == "omni" else "omni"
                        cmd_recorder.record(f"robot_motor_type M{cm['id']} {cm['wheel']}")

                    b_del = pygame.Rect(left_p.x + 14, left_p.y + 106, 220, 34)
                    pygame.draw.rect(virtual_screen, UI_ACCENT_RED, b_del, border_radius=6)
                    virtual_screen.blit(font_hud.render(tr("btn_del_motor"), True, (255, 255, 255)), (b_del.x + 42, b_del.y + 9))
                    if b_del.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        cmd_recorder.record(f"robot_del_motor M{cm['id']}")
                        draft_robot["motors"].pop(selected_draft_motor)
                        selected_draft_motor = None

                virtual_screen.blit(font_hud.render("ЭЛЕМЕНТЫ НА ШАССИ:", True, UI_ACCENT_CYAN), (left_p.x + 14, left_p.y + 162))
                for e_i, mod in enumerate(draft_robot["modules"]):
                    mr = pygame.Rect(left_p.x + 14, left_p.y + 188 + e_i * 42, 220, 34)
                    col_m = UI_ACCENT_CYAN if mod["kind"] == "hc12" else UI_ACCENT_RED
                    draw_card(virtual_screen, mr, active=True, accent=col_m)
                    virtual_screen.blit(font_hud.render(f"● {mod['name']}", True, UI_TEXT_MAIN), (mr.x + 12, mr.y + 9))

                b_pin_mode = pygame.Rect(left_p.x + 14, left_p.bottom - 110, 220, 44)
                pygame.draw.rect(virtual_screen, (28, 72, 92), b_pin_mode, border_radius=7)
                pygame.draw.rect(virtual_screen, UI_ACCENT_CYAN, b_pin_mode, 1, border_radius=7)
                pt = font_hud.render(tr("btn_pin_corr"), True, (255, 255, 255))
                virtual_screen.blit(pt, pt.get_rect(center=b_pin_mode.center))
                if b_pin_mode.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    robot_pin_mode = True
                    selected_elem_ref = None
                    cmd_recorder.record("robot_pin_correction_open")
                    audio_fx.play("click")

                b_save_r = pygame.Rect(left_p.x + 14, left_p.bottom - 56, 220, 42)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_save_r, border_radius=7)
                st = font_card.render(tr("btn_save_txt"), True, (8, 16, 11))
                virtual_screen.blit(st, st.get_rect(center=b_save_r.center))
                if b_save_r.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    nr = copy.deepcopy(draft_robot)
                    nr["name"] = f"Робот #{len(saved_robots)+1}"
                    fn = save_robot_txt(nr)
                    saved_robots[:] = load_robots_from_txt()
                    cmd_recorder.record(f"robot_save {fn}")
                    show_toast(f"Сохранено: robot/{fn}")

                wp = pygame.Rect(work_x + 264, base_y + 42, 620, 620)
                draw_grid_canvas(virtual_screen, wp)
                virtual_screen.blit(font_hud.render("Перетаскивайте моторы, HC-12 и L298N мышью по сетке", True, UI_TEXT_MUTED), (wp.x + 14, wp.y + 10))
                r_prev = render_robot_config_surface(draft_robot, 2.1, show_modules=True)
                virtual_screen.blit(r_prev, r_prev.get_rect(center=wp.center))

                for idx_m, m in enumerate(draft_robot["motors"]):
                    mx, my = wp.centerx + int(m["x"] * 2.1), wp.centery + int(m["y"] * 2.1)
                    mb = pygame.Rect(mx - 28, my - 28, 56, 56)
                    if selected_draft_motor == idx_m:
                        pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, mb, 2, border_radius=6)
                    if mb.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        selected_draft_motor = idx_m
                        drag_item = ("motor", idx_m)

                for idx_mod, mod in enumerate(draft_robot["modules"]):
                    mx, my = wp.centerx + int(mod["x"] * 2.1), wp.centery + int(mod["y"] * 2.1)
                    mb = pygame.Rect(mx - 44, my - 26, 88, 52)
                    if mb.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        drag_item = ("module", idx_mod)

                if drag_item is not None and mouse_left and not any_modal:
                    kind_d, idx_d = drag_item
                    nx = max(-80, min(80, round((mouse_pos[0] - wp.centerx) / 2.1 / 4) * 4))
                    ny = max(-70, min(70, round((mouse_pos[1] - wp.centery) / 2.1 / 4) * 4))
                    if kind_d == "motor":
                        draft_robot["motors"][idx_d]["x"] = nx
                        draft_robot["motors"][idx_d]["y"] = ny
                    else:
                        draft_robot["modules"][idx_d]["x"] = nx
                        draft_robot["modules"][idx_d]["y"] = ny

                right_p = pygame.Rect(work_x + 900, base_y + 42, work_w - 900, 620)
                draw_card(virtual_screen, right_p)
                virtual_screen.blit(font_card.render("ФОРМА ШАССИ:", True, UI_ACCENT_GREEN), (right_p.x + 14, right_p.y + 16))
                for s_i, (sc_code, sc_lbl) in enumerate([("square", "КВАДРАТ"), ("circle", "КРУГ"), ("rect", "ПРЯМОУГ.")]):
                    sc_r = pygame.Rect(right_p.x + 14, right_p.y + 48 + s_i * 70, right_p.w - 28, 58)
                    draw_card(virtual_screen, sc_r, hovered=sc_r.collidepoint(mouse_pos), active=(draft_robot["shape"] == sc_code), show_checkmark=True)
                    virtual_screen.blit(font_card.render(sc_lbl, True, UI_TEXT_MAIN), (sc_r.x + 16, sc_r.y + 19))
                    if sc_r.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        draft_robot["shape"] = sc_code
                        cmd_recorder.record(f"robot_shape {sc_code}")

            else:
                # РЕЖИМ КОРРЕКЦИИ ПОДКЛЮЧЕНИЙ (УВЕЛИЧЕННЫЙ РОБОТ + ПРИБЛИЖЕНИЕ К ЭЛЕМЕНТУ)
                top_bar_pin = pygame.Rect(work_x, base_y + 40, work_w, 46)
                draw_card(virtual_screen, top_bar_pin, active=True, accent=UI_ACCENT_CYAN)
                b_back = pygame.Rect(top_bar_pin.x + 10, top_bar_pin.y + 7, 130, 32)
                pygame.draw.rect(virtual_screen, (28, 42, 36), b_back, border_radius=5)
                bt = font_hud.render(f"← {tr('btn_back')}", True, UI_TEXT_MAIN)
                virtual_screen.blit(bt, bt.get_rect(center=b_back.center))
                if b_back.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    robot_pin_mode = False
                    selected_elem_ref = None

                all_ok = are_all_pins_assigned(draft_robot)
                status_pin = "Все пины Arduino Nano назначены!" if all_ok else "Нажмите на любой элемент робота и задайте все пины Arduino Nano"
                virtual_screen.blit(font_hud.render(status_pin, True, UI_ACCENT_LIME if all_ok else UI_ACCENT_GOLD), (b_back.right + 18, top_bar_pin.y + 15))

                b_upload = pygame.Rect(top_bar_pin.right - 190, top_bar_pin.y + 6, 180, 34)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if all_ok else (38, 48, 43), b_upload, border_radius=6)
                ut = font_hud.render(tr("btn_upload_code"), True, (8, 16, 11) if all_ok else (130, 145, 138))
                virtual_screen.blit(ut, ut.get_rect(center=b_upload.center))
                if b_upload.collidepoint(mouse_pos) and mouse_clicked and all_ok and not any_modal:
                    upload_com_modal = True
                    upload_selected_port = radio_com_port
                    cmd_recorder.record("robot_upload_dialog_open")

                big_area = pygame.Rect(work_x, base_y + 98, 700, 564)
                draw_grid_canvas(virtual_screen, big_area)
                sc_zoom = 2.6
                r_big = render_robot_config_surface(draft_robot, sc_zoom, show_modules=True)
                virtual_screen.blit(r_big, r_big.get_rect(center=big_area.center))

                elems = get_all_robot_elements(draft_robot)
                for el in elems:
                    ref = el["ref"]
                    ex = big_area.centerx + int(ref["x"] * sc_zoom)
                    ey = big_area.centery + int(ref["y"] * sc_zoom)
                    er = pygame.Rect(ex - 48, ey - 30, 96, 60) if el["kind"] == "module" else pygame.Rect(ex - 36, ey - 36, 72, 72)
                    p_done = all(v is not None for v in ref.get("pins", {}).values())
                    is_sel = (selected_elem_ref is not None and selected_elem_ref["id"] == el["id"])
                    pygame.draw.rect(virtual_screen, UI_ACCENT_CYAN if is_sel else (UI_ACCENT_GREEN if p_done else UI_ACCENT_GOLD), er, 2, border_radius=6)
                    if er.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        selected_elem_ref = el
                        elem_zoom_spring.value = 0.65
                        elem_zoom_spring.target = 1.0
                        audio_fx.play("click")

                # Правая панель: эффект приближения к выбранному элементу и список его пинов
                side_p = pygame.Rect(work_x + 716, base_y + 98, work_w - 716, 564)
                draw_card(virtual_screen, side_p, active=(selected_elem_ref is not None), accent=UI_ACCENT_CYAN)
                if selected_elem_ref is None:
                    virtual_screen.blit(font_card.render("Выберите элемент на схеме", True, UI_TEXT_MUTED), (side_p.x + 24, side_p.y + 32))
                else:
                    zf = max(0.5, min(1.08, elem_zoom_spring.update(dt_clamped)))
                    zw, zh = int((side_p.w - 28) * zf), int(480 * zf)
                    zrect = pygame.Rect(0, 0, zw, zh)
                    zrect.center = (side_p.centerx, side_p.y + 260)
                    pygame.draw.rect(virtual_screen, (12, 22, 18), zrect, border_radius=10)
                    pygame.draw.rect(virtual_screen, UI_ACCENT_CYAN, zrect, 2, border_radius=10)
                    virtual_screen.blit(font_card.render(selected_elem_ref["label"], True, UI_ACCENT_CYAN), (side_p.x + 24, side_p.y + 24))
                    virtual_screen.blit(font_hud.render("Нажмите на пин, чтобы указать номер Arduino Nano (2–13, 14–21):", True, UI_TEXT_MUTED), (side_p.x + 24, side_p.y + 50))

                    pins_dict = selected_elem_ref["ref"].get("pins", {})
                    for pi, (pname, pval) in enumerate(pins_dict.items()):
                        pr = pygame.Rect(side_p.x + 24, side_p.y + 84 + pi * 54, side_p.w - 48, 44)
                        is_h = pr.collidepoint(mouse_pos) and not any_modal
                        draw_card(virtual_screen, pr, hovered=is_h, active=(pval is not None), accent=UI_ACCENT_GREEN if pval is not None else UI_ACCENT_GOLD)
                        virtual_screen.blit(font_card.render(pname, True, UI_TEXT_MAIN), (pr.x + 14, pr.y + 12))
                        v_txt = f"D{pval}" if pval is not None else "НЕ ЗАДАН"
                        v_col = UI_ACCENT_LIME if pval is not None else UI_ACCENT_GOLD
                        vs = font_mono.render(v_txt, True, v_col)
                        virtual_screen.blit(vs, (pr.right - vs.get_width() - 16, pr.y + 14))
                        if is_h and mouse_clicked:
                            pin_input_modal = {
                                "elem": selected_elem_ref,
                                "pin_name": pname,
                                "text": "" if pval is None else str(pval),
                                "error": "",
                            }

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
            if b_rst_eb.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                draft_field["name"] = "Eurobot 2027 (Camelot)"
                draft_field["floor_mat"] = "eurobot2027"
                draft_field["objects"] = create_eurobot_2027_stones()

            b_save_f = pygame.Rect(lf.x + 14, lf.bottom - 58, 202, 42)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_save_f, border_radius=6)
            virtual_screen.blit(font_card.render(tr("btn_save_txt"), True, (8, 16, 11)), (b_save_f.x + 28, b_save_f.y + 11))
            if b_save_f.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                nf = copy.deepcopy(draft_field)
                nf["name"] = f"Поле Camelot #{len(saved_fields)+1}"
                fn = save_field_txt(nf)
                saved_fields[:] = load_fields_from_txt()
                cmd_recorder.record(f"field_save {fn}")
                show_toast(f"Сохранено: fields/{fn}")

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
                if o_r.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    drag_field_obj = f_i
            if drag_field_obj is not None and mouse_left and not any_modal:
                draft_field["objects"][drag_field_obj]["x"] = max(0, min(960, int((mouse_pos[0] - map_r.x) / sc_f)))
                draft_field["objects"][drag_field_obj]["y"] = max(0, min(570, int((mouse_pos[1] - map_r.y) / sc_f)))

        # -----------------------------------------------------------------
        # 5. МК (КОД, SERIAL MONITOR ARDUINO IDE, 3-КОЛОНОЧНОЕ УПРАВЛЕНИЕ)
        # -----------------------------------------------------------------
        elif menu_tab == "MCU":
            virtual_screen.blit(font_title.render(tr("mcu_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            mcu_tabs = [
                ("CODE", tr("mcu_tab_code")),
                ("SERIAL", tr("mcu_tab_serial")),
                ("CONTROL", tr("mcu_tab_control")),
            ]
            for st_i, (st_id, st_lbl) in enumerate(mcu_tabs):
                sr = pygame.Rect(work_x + st_i * 378, base_y + 38, 366, 38)
                is_st = (mcu_subtab == st_id)
                draw_card(virtual_screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_st, show_checkmark=True)
                ts = font_hud.render(st_lbl, True, (255, 255, 255) if is_st else UI_TEXT_MUTED)
                virtual_screen.blit(ts, ts.get_rect(center=sr.center))
                if sr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    mcu_subtab = st_id
                    cmd_recorder.record(f"mcu_subtab {st_id}")
                    audio_fx.play("click")

            if mcu_subtab == "CODE":
                virtual_screen.blit(font_card.render("ВЫБЕРИТЕ КОНФИГУРАЦИЮ / ЗАПИСЬ ДЛЯ ОТПРАВКИ В ARDUINO ЧЕРЕЗ HC-12:", True, UI_ACCENT_LIME), (work_x, base_y + 94))
                for d_i, demo_item in enumerate(saved_demos[:8]):
                    col, row = d_i % 4, d_i // 4
                    b_r = pygame.Rect(work_x + col * 285, base_y + 128 + row * 204, 270, 186)
                    is_sel = (mcu_code_sel_idx == d_i)
                    if b_r.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        mcu_code_sel_idx = d_i
                        audio_fx.play("click")
                    draw_card(virtual_screen, b_r, hovered=b_r.collidepoint(mouse_pos), active=is_sel, show_checkmark=True)
                    virtual_screen.blit(font_card.render(demo_item["title"][:24], True, UI_TEXT_MAIN), (b_r.x + 14, b_r.y + 16))
                    virtual_screen.blit(font_mono.render(demo_item["filename"][:26], True, UI_ACCENT_CYAN), (b_r.x + 14, b_r.y + 46))
                    virtual_screen.blit(font_mono.render(f"Шагов: {len(demo_item['events'])}", True, UI_ACCENT_LIME), (b_r.x + 14, b_r.y + 72))

                if btn_mcu_upload.update_and_draw(virtual_screen, pygame.Rect(BASE_W - 310, BASE_H - 86, 280, 60), mouse_pos, mouse_clicked and not any_modal, dt_clamped, now_ms, font_btn):
                    if saved_demos:
                        chosen = saved_demos[mcu_code_sel_idx]
                        recorded_demo_events[:] = copy.deepcopy(chosen["events"])
                        diag.log_sent(f"UPLOAD_HC12: {chosen['filename']}")
                        diag.log_serial_rx(f"ПРОШИВКА ПРИНЯТА: {chosen['filename']}")
                        diag.log_result("Загрузка через радиомодуль HC-12 завершена")
                        cmd_recorder.record(f"mcu_upload_hc12 {chosen['filename']}")
                        show_toast(f"Отправлено через HC-12: {chosen['filename']}")
                        mcu_subtab = "SERIAL"

            elif mcu_subtab == "SERIAL":
                ide_box = pygame.Rect(work_x, base_y + 90, work_w, 575)
                draw_card(virtual_screen, ide_box, active=True, accent=UI_ACCENT_CYAN)
                hdr = pygame.Rect(ide_box.x + 12, ide_box.y + 12, ide_box.w - 24, 42)
                pygame.draw.rect(virtual_screen, (11, 20, 17), hdr, border_radius=6)
                virtual_screen.blit(font_card.render(f"Serial Monitor — {radio_com_port} ({radio_baud_rate} бод)", True, UI_ACCENT_CYAN), (hdr.x + 14, hdr.y + 11))

                b_clr = pygame.Rect(hdr.right - 120, hdr.y + 6, 108, 30)
                pygame.draw.rect(virtual_screen, (28, 42, 36), b_clr, border_radius=5)
                ct = font_hud.render(tr("clear"), True, UI_TEXT_MAIN)
                virtual_screen.blit(ct, ct.get_rect(center=b_clr.center))
                if b_clr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    diag.serial_monitor_lines.clear()

                inp_r = pygame.Rect(ide_box.x + 12, ide_box.y + 64, ide_box.w - 180, 36)
                send_r = pygame.Rect(ide_box.right - 156, ide_box.y + 64, 144, 36)
                pygame.draw.rect(virtual_screen, (9, 14, 12), inp_r, border_radius=5)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, inp_r, 1, border_radius=5)
                virtual_screen.blit(font_mono.render(f"{serial_input_text}_", True, UI_TEXT_MAIN), (inp_r.x + 12, inp_r.y + 10))
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, send_r, border_radius=5)
                st_s = font_hud.render(tr("send"), True, (8, 16, 11))
                virtual_screen.blit(st_s, st_s.get_rect(center=send_r.center))
                if send_r.collidepoint(mouse_pos) and mouse_clicked and serial_input_text.strip() and not any_modal:
                    msg_tx = serial_input_text.strip()
                    serial_input_text = ""
                    send_radio_command(msg_tx, "Serial Monitor", f"Команда отправлена: {msg_tx}")

                out_r = pygame.Rect(ide_box.x + 12, ide_box.y + 110, ide_box.w - 24, ide_box.h - 124)
                pygame.draw.rect(virtual_screen, (7, 11, 10), out_r, border_radius=6)
                for l_i, line in enumerate(diag.serial_monitor_lines[-20:]):
                    col = UI_ACCENT_LIME if "ACK" in line else (UI_ACCENT_RED if "ERR" in line else UI_TEXT_MAIN)
                    virtual_screen.blit(font_mono.render(line[:116], True, col), (out_r.x + 12, out_r.y + 10 + l_i * 21))

            elif mcu_subtab == "CONTROL":
                # Строго 3 колонки по WORK_PLAN:
                # 1. Слева: нажатия кнопок и отправленные действия через радиомодуль HC-12
                col_w = (work_w - 24) // 3
                left_c = pygame.Rect(work_x, base_y + 90, col_w, 480)
                mid_c = pygame.Rect(work_x + col_w + 12, base_y + 90, col_w, 480)
                right_c = pygame.Rect(work_x + (col_w + 12) * 2, base_y + 90, col_w, 480)

                draw_card(virtual_screen, left_c, active=True, accent=UI_ACCENT_CYAN)
                virtual_screen.blit(font_hud.render(tr("mcu_ctrl_left"), True, UI_ACCENT_CYAN), (left_c.x + 12, left_c.y + 12))
                for i_s, ln in enumerate(diag.sent_buttons_log[-18:]):
                    virtual_screen.blit(font_mono.render(ln[:41], True, UI_TEXT_MAIN), (left_c.x + 10, left_c.y + 42 + i_s * 22))

                # 2. Посередине: Serial-порт робота (RX)
                draw_card(virtual_screen, mid_c, active=True, accent=UI_ACCENT_GREEN)
                virtual_screen.blit(font_hud.render(tr("mcu_ctrl_mid"), True, UI_ACCENT_GREEN), (mid_c.x + 12, mid_c.y + 12))
                for i_r, ln in enumerate(diag.serial_rx_log[-18:]):
                    c_r = UI_ACCENT_LIME if "ACK" in ln else UI_TEXT_MAIN
                    virtual_screen.blit(font_mono.render(ln[:41], True, c_r), (mid_c.x + 10, mid_c.y + 42 + i_r * 22))

                # 3. Справа: результаты действий (проехал направо, налево и т.д.)
                draw_card(virtual_screen, right_c, active=True, accent=UI_ACCENT_GOLD)
                virtual_screen.blit(font_hud.render(tr("mcu_ctrl_right"), True, UI_ACCENT_GOLD), (right_c.x + 12, right_c.y + 12))
                for i_a, ln in enumerate(diag.action_results_log[-18:]):
                    virtual_screen.blit(font_mono.render(ln[:41], True, UI_ACCENT_LIME), (right_c.x + 10, right_c.y + 42 + i_a * 22))

                # Нижняя панель кнопок блока управления
                ctrl_bar = pygame.Rect(work_x, base_y + 584, work_w, 80)
                draw_card(virtual_screen, ctrl_bar)
                for bi, (blbl, tx_c, s_desc, r_desc, col_b) in enumerate([
                    ("▲ ВПЕРЕД", "MOVE_FWD_5CM", "Кнопка Вперед", "Проехал вперед (5 см)", (28, 52, 38)),
                    ("▼ НАЗАД", "MOVE_REV_5CM", "Кнопка Назад", "Проехал назад (5 см)", (28, 52, 38)),
                    ("◄ ВЛЕВО", "MOVE_LEFT_2CM", "Кнопка Влево", "Проехал налево (2 см)", (28, 52, 38)),
                    ("ВПРАВО ►", "MOVE_RIGHT_2CM", "Кнопка Вправо", "Проехал направо (2 см)", (28, 52, 38)),
                    ("ПРОВЕРКА HC-12", "PING", "Запрос связи", "Робот на связи (OK)", (24, 68, 84)),
                    ("■ СТОП (ROBOT_STOP)", "ROBOT_STOP", "Аварийный стоп", "Робот остановлен", UI_ACCENT_RED),
                ]):
                    br = pygame.Rect(ctrl_bar.x + 14 + bi * 184, ctrl_bar.y + 18, 172, 44)
                    pygame.draw.rect(virtual_screen, col_b, br, border_radius=6)
                    pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if col_b != UI_ACCENT_RED else (255, 160, 160), br, 1, border_radius=6)
                    lt = font_hud.render(blbl, True, (255, 255, 255))
                    virtual_screen.blit(lt, lt.get_rect(center=br.center))
                    if br.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                        if tx_c == "ROBOT_STOP":
                            diag.trigger_stop("Кнопка ROBOT_STOP")
                        else:
                            send_radio_command(tx_c, s_desc, r_desc)

        # -----------------------------------------------------------------
        # 6. ЗАПИСЬ (demo/*.txt)
        # -----------------------------------------------------------------
        elif menu_tab == "RECORDS":
            virtual_screen.blit(font_title.render(tr("rec_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            rec_list_r = pygame.Rect(work_x, base_y + 46, 320, 616)
            draw_card(virtual_screen, rec_list_r)
            for d_i, d_item in enumerate(saved_demos[:9]):
                sr = pygame.Rect(rec_list_r.x + 12, rec_list_r.y + 14 + d_i * 60, 296, 52)
                is_sel = (selected_record_idx == d_i)
                draw_card(virtual_screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_sel, show_checkmark=True)
                virtual_screen.blit(font_hud.render(f"#{d_i+1} {d_item['title'][:22]}", True, UI_ACCENT_LIME if is_sel else UI_TEXT_MAIN), (sr.x + 12, sr.y + 8))
                virtual_screen.blit(font_mono.render(d_item["filename"][:30], True, UI_TEXT_MUTED), (sr.x + 12, sr.y + 28))
                if sr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    selected_record_idx = d_i
                    rec_editor_text = d_item["raw_text"]

            ed_r = pygame.Rect(work_x + 336, base_y + 46, work_w - 336, 616)
            draw_card(virtual_screen, ed_r, active=True)
            code_box = pygame.Rect(ed_r.x + 14, ed_r.y + 14, ed_r.w - 28, 490)
            pygame.draw.rect(virtual_screen, (7, 12, 10), code_box, border_radius=6)
            for l_i, ln in enumerate(rec_editor_text.splitlines()[:24]):
                virtual_screen.blit(font_mono.render(ln[:84], True, UI_TEXT_MAIN), (code_box.x + 10, code_box.y + 10 + l_i * 19))

            b_save_rec = pygame.Rect(ed_r.x + 14, ed_r.bottom - 96, 260, 36)
            b_run_demo = pygame.Rect(ed_r.x + 14, ed_r.bottom - 50, ed_r.w - 28, 38)
            pygame.draw.rect(virtual_screen, (26, 62, 44), b_save_rec, border_radius=6)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_run_demo, border_radius=6)
            virtual_screen.blit(font_hud.render(tr("btn_save_txt"), True, (255, 255, 255)), (b_save_rec.x + 58, b_save_rec.y + 10))
            rt_run = font_card.render("▶ ЗАПУСТИТЬ МАРШРУТ НА ПОЛЕ", True, (8, 16, 11))
            virtual_screen.blit(rt_run, rt_run.get_rect(center=b_run_demo.center))
            if b_save_rec.collidepoint(mouse_pos) and mouse_clicked and saved_demos and not any_modal:
                fn = saved_demos[selected_record_idx]["filename"]
                with open(os.path.join(DIRS["demo"], fn), "w", encoding="utf-8") as f:
                    f.write(rec_editor_text)
                saved_demos[:] = load_demos_from_txt()
                cmd_recorder.record(f"demo_edit_save {fn}")
                show_toast(f"Обновлено: demo/{fn}")
            if b_run_demo.collidepoint(mouse_pos) and mouse_clicked and saved_demos and not any_modal:
                recorded_demo_events[:] = copy.deepcopy(saved_demos[selected_record_idx]["events"])
                launch_match_with_demo(auto_play_demo=True)

        # -----------------------------------------------------------------
        # 7. КЦ (sessions/*.txt)
        # -----------------------------------------------------------------
        elif menu_tab == "CC":
            virtual_screen.blit(font_title.render(tr("cc_title"), True, UI_TEXT_MAIN), (work_x, base_y))
            sess_r = pygame.Rect(work_x, base_y + 46, 310, 616)
            draw_card(virtual_screen, sess_r)
            for s_i, sess in enumerate(cmd_recorder.sessions[:9]):
                sr = pygame.Rect(sess_r.x + 12, sess_r.y + 14 + s_i * 60, 286, 52)
                is_s = (selected_session_idx == s_i)
                draw_card(virtual_screen, sr, hovered=sr.collidepoint(mouse_pos), active=is_s, show_checkmark=True)
                tag = "ТЕКУЩАЯ" if s_i == 0 else f"#{s_i}"
                virtual_screen.blit(font_hud.render(f"{tag} ({len(sess['commands'])})", True, UI_ACCENT_LIME if s_i == 0 else UI_ACCENT_CYAN), (sr.x + 12, sr.y + 8))
                virtual_screen.blit(font_mono.render(sess.get("filename", "")[:28], True, UI_TEXT_MAIN), (sr.x + 12, sr.y + 28))
                if sr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    selected_session_idx = s_i
                    cc_editor_text = cmd_recorder.format_session_script(sess)

            ed_p = pygame.Rect(work_x + 326, base_y + 46, work_w - 326, 616)
            draw_card(virtual_screen, ed_p, active=True)
            c_box = pygame.Rect(ed_p.x + 14, ed_p.y + 14, ed_p.w - 28, 520)
            pygame.draw.rect(virtual_screen, (7, 12, 10), c_box, border_radius=6)
            for l_i, ln in enumerate(cc_editor_text.splitlines()[:25]):
                virtual_screen.blit(font_mono.render(ln[:84], True, UI_ACCENT_LIME), (c_box.x + 10, c_box.y + 10 + l_i * 19))

            b_save_s = pygame.Rect(ed_p.x + 14, ed_p.bottom - 52, ed_p.w - 28, 38)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_save_s, border_radius=6)
            st_sv = font_card.render(tr("btn_save_txt"), True, (8, 16, 11))
            virtual_screen.blit(st_sv, st_sv.get_rect(center=b_save_s.center))
            if b_save_s.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                fn = f"session_custom_{time.strftime('%H%M%S')}.txt"
                with open(os.path.join(DIRS["sessions"], fn), "w", encoding="utf-8") as f:
                    f.write(cc_editor_text)
                cmd_recorder.load_all_from_dir()
                show_toast(f"Сохранено: sessions/{fn}")

        # -----------------------------------------------------------------
        # 8. ПРОВОДНИК (ПОНЯТНЫЙ ТАБЛИЧНЫЙ ВИД + АДРЕСНАЯ СТРОКА + ПРЕВЬЮ)
        # -----------------------------------------------------------------
        elif menu_tab == "EXPLORER":
            virtual_screen.blit(font_title.render(tr("exp_title"), True, UI_TEXT_MAIN), (work_x, base_y))

            folders_tabs = [
                ("robot", "Сборки (robot)"),
                ("fields", "Поля (fields)"),
                ("demo", "Демки (demo)"),
                ("sessions", "Сессии (sessions)"),
                ("mcu", "Прошивки (mcu)"),
            ]
            for f_i, (fk, flbl) in enumerate(folders_tabs):
                fr = pygame.Rect(work_x + f_i * 226, base_y + 38, 218, 36)
                is_f = (explorer_folder == fk)
                draw_card(virtual_screen, fr, hovered=fr.collidepoint(mouse_pos), active=is_f)
                ft = font_hud.render(flbl, True, (255, 255, 255) if is_f else UI_TEXT_MUTED)
                virtual_screen.blit(ft, ft.get_rect(center=fr.center))
                if fr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    explorer_folder = fk
                    explorer_sel_idx = 0
                    cmd_recorder.record(f"explorer_folder {fk}")
                    audio_fx.play("click")

            folder_path = DIRS[explorer_folder]
            files_in_folder = sorted([fn for fn in os.listdir(folder_path) if fn.endswith(".txt")])
            if explorer_sel_idx >= len(files_in_folder):
                explorer_sel_idx = max(0, len(files_in_folder) - 1)
            cur_fn = files_in_folder[explorer_sel_idx] if files_in_folder else "—"

            # Адресная строка (хлебные крошки)
            addr_bar = pygame.Rect(work_x, base_y + 84, work_w, 34)
            draw_card(virtual_screen, addr_bar)
            virtual_screen.blit(font_mono.render(f"REM  >  {explorer_folder}  >  {cur_fn}", True, UI_ACCENT_LIME), (addr_bar.x + 14, addr_bar.y + 9))

            # Таблица файлов
            tbl_r = pygame.Rect(work_x, base_y + 128, 720, 534)
            draw_card(virtual_screen, tbl_r)
            hdr_r = pygame.Rect(tbl_r.x + 8, tbl_r.y + 8, tbl_r.w - 16, 30)
            pygame.draw.rect(virtual_screen, (20, 32, 26), hdr_r, border_radius=4)
            virtual_screen.blit(font_hud.render("ИМЯ ФАЙЛА", True, UI_ACCENT_GREEN), (hdr_r.x + 12, hdr_r.y + 7))
            virtual_screen.blit(font_hud.render("РАЗМЕР", True, UI_ACCENT_GREEN), (hdr_r.x + 410, hdr_r.y + 7))
            virtual_screen.blit(font_hud.render("ИЗМЕНЕН", True, UI_ACCENT_GREEN), (hdr_r.x + 530, hdr_r.y + 7))

            for idx_f, fname in enumerate(files_in_folder[:12]):
                full_p = os.path.join(folder_path, fname)
                row_r = pygame.Rect(tbl_r.x + 8, tbl_r.y + 44 + idx_f * 38, tbl_r.w - 16, 34)
                is_sel = (explorer_sel_idx == idx_f)
                is_h = row_r.collidepoint(mouse_pos) and not any_modal
                pygame.draw.rect(virtual_screen, (26, 48, 36) if is_sel else ((20, 32, 26) if is_h else (14, 22, 18)), row_r, border_radius=5)
                if is_sel:
                    pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, row_r, 1, border_radius=5)
                sz_b = os.path.getsize(full_p)
                mtime = time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(full_p)))
                virtual_screen.blit(font_mono.render(fname[:36], True, UI_TEXT_MAIN), (row_r.x + 12, row_r.y + 9))
                virtual_screen.blit(font_mono.render(f"{sz_b} B", True, UI_TEXT_MUTED), (row_r.x + 410, row_r.y + 9))
                virtual_screen.blit(font_mono.render(mtime, True, UI_TEXT_MUTED), (row_r.x + 530, row_r.y + 9))
                if is_h and mouse_clicked:
                    explorer_sel_idx = idx_f
                    audio_fx.play("click")

            # Правая панель: предпросмотр и действия
            act_p = pygame.Rect(work_x + 736, base_y + 128, work_w - 736, 534)
            draw_card(virtual_screen, act_p, active=True, accent=UI_ACCENT_CYAN)
            virtual_screen.blit(font_card.render("ПРЕДПРОСМОТР", True, UI_ACCENT_CYAN), (act_p.x + 14, act_p.y + 14))
            if files_in_folder:
                full_p = os.path.join(folder_path, cur_fn)
                prev_box = pygame.Rect(act_p.x + 14, act_p.y + 44, act_p.w - 28, 310)
                pygame.draw.rect(virtual_screen, (8, 13, 11), prev_box, border_radius=6)
                try:
                    with open(full_p, "r", encoding="utf-8", errors="ignore") as f:
                        prev_lines = f.read().splitlines()[:14]
                except Exception:
                    prev_lines = ["Не удалось прочитать файл"]
                for li, pl in enumerate(prev_lines):
                    virtual_screen.blit(font_mono.render(pl[:38], True, UI_TEXT_MAIN), (prev_box.x + 8, prev_box.y + 8 + li * 20))

                b_open = pygame.Rect(act_p.x + 14, act_p.bottom - 156, act_p.w - 28, 40)
                b_copy = pygame.Rect(act_p.x + 14, act_p.bottom - 106, act_p.w - 28, 40)
                b_del  = pygame.Rect(act_p.x + 14, act_p.bottom - 56, act_p.w - 28, 40)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_open, border_radius=6)
                pygame.draw.rect(virtual_screen, (28, 56, 42), b_copy, border_radius=6)
                pygame.draw.rect(virtual_screen, UI_ACCENT_RED, b_del, border_radius=6)
                virtual_screen.blit(font_hud.render(tr("open"), True, (8, 16, 11)), (b_open.x + 140, b_open.y + 12))
                virtual_screen.blit(font_hud.render(tr("copy"), True, (255, 255, 255)), (b_copy.x + 146, b_copy.y + 12))
                virtual_screen.blit(font_hud.render(tr("delete"), True, (255, 255, 255)), (b_del.x + 140, b_del.y + 12))

                if b_open.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    cmd_recorder.record(f"explorer_open {explorer_folder}/{cur_fn}")
                    if explorer_folder == "robot":
                        saved_robots[:] = load_robots_from_txt()
                        for r_obj in saved_robots:
                            if r_obj.get("_filename") == cur_fn:
                                draft_robot = copy.deepcopy(r_obj)
                        menu_tab = "CFG_ROBOT"
                    elif explorer_folder == "fields":
                        saved_fields[:] = load_fields_from_txt()
                        for f_obj in saved_fields:
                            if f_obj.get("_filename") == cur_fn:
                                draft_field = copy.deepcopy(f_obj)
                        menu_tab = "CFG_FIELD"
                    elif explorer_folder == "demo":
                        saved_demos[:] = load_demos_from_txt()
                        for d_obj in saved_demos:
                            if d_obj["filename"] == cur_fn:
                                recorded_demo_events[:] = copy.deepcopy(d_obj["events"])
                        launch_match_with_demo(auto_play_demo=True)
                    elif explorer_folder == "sessions":
                        with open(full_p, "r", encoding="utf-8") as f:
                            cc_editor_text = f.read()
                        menu_tab = "CC"
                    elif explorer_folder == "mcu":
                        menu_tab = "MCU"
                        mcu_subtab = "CODE"

                if b_copy.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    with open(full_p, "r", encoding="utf-8") as f:
                        content = f.read()
                    cfn = f"copy_{int(time.time())}_{cur_fn}"
                    with open(os.path.join(folder_path, cfn), "w", encoding="utf-8") as f:
                        f.write(content)
                    cmd_recorder.record(f"explorer_copy {cfn}")
                    show_toast(f"Создана копия: {cfn}")

                if b_del.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    try:
                        os.remove(full_p)
                        cmd_recorder.record(f"explorer_delete {cur_fn}")
                        show_toast(f"Удален: {cur_fn}")
                    except Exception as e:
                        show_toast(f"Ошибка: {e}")

        # -----------------------------------------------------------------
        # 9. ОПЦИИ (ЯЗЫК RU/EN + SERIAL РАДИОМОДУЛЯ И ARDUINO + БАЗОВЫЕ)
        # -----------------------------------------------------------------
        elif menu_tab == "SETTINGS":
            virtual_screen.blit(font_title.render(tr("set_title"), True, UI_TEXT_MAIN), (work_x, base_y))

            # Язык интерфейса
            lang_box = pygame.Rect(work_x, base_y + 48, 760, 56)
            draw_card(virtual_screen, lang_box)
            virtual_screen.blit(font_card.render(tr("set_lang"), True, UI_TEXT_MAIN), (lang_box.x + 16, lang_box.y + 18))
            for li, (lc, ll) in enumerate([("ru", "РУССКИЙ"), ("en", "ENGLISH")]):
                lr = pygame.Rect(lang_box.right - 230 + li * 110, lang_box.y + 11, 100, 34)
                is_l = (engine_cvars["lang"] == lc)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if is_l else (24, 38, 30), lr, border_radius=5)
                lt = font_hud.render(ll, True, (8, 16, 11) if is_l else UI_TEXT_MAIN)
                virtual_screen.blit(lt, lt.get_rect(center=lr.center))
                if lr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    engine_cvars["lang"] = lc
                    cmd_recorder.record(f"set_lang {lc}")
                    audio_fx.play("click")

            engine_cvars["sound_enabled"] = toggle_sound.update_and_draw(
                virtual_screen, pygame.Rect(work_x, base_y + 116, 760, 50), tr("set_sound"), mouse_pos, mouse_clicked and not any_modal, dt_clamped, font_card
            )
            engine_cvars["score_panel"] = toggle_score.update_and_draw(
                virtual_screen, pygame.Rect(work_x, base_y + 178, 760, 50), tr("set_score"), mouse_pos, mouse_clicked and not any_modal, dt_clamped, font_card
            )

            # Блок настроек Serial-портов (переехал из МК)
            ser_box = pygame.Rect(work_x, base_y + 244, 760, 320)
            draw_card(virtual_screen, ser_box, active=True, accent=UI_ACCENT_CYAN)

            b_scan = pygame.Rect(ser_box.right - 210, ser_box.y + 14, 194, 34)
            pygame.draw.rect(virtual_screen, (26, 48, 38), b_scan, border_radius=5)
            st_sc = font_hud.render(tr("btn_scan_ports"), True, UI_TEXT_MAIN)
            virtual_screen.blit(st_sc, st_sc.get_rect(center=b_scan.center))
            if b_scan.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                available_ports[:] = scan_serial_ports()
                cmd_recorder.record("serial_scan")

            # Радиомодуль / Arduino робота
            virtual_screen.blit(font_hud.render(tr("set_radio_port"), True, UI_ACCENT_CYAN), (ser_box.x + 16, ser_box.y + 22))
            for pi, pd in enumerate(available_ports[:4]):
                pr = pygame.Rect(ser_box.x + 16 + pi * 102, ser_box.y + 48, 94, 32)
                is_p = (radio_com_port == pd)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if is_p else (24, 38, 30), pr, border_radius=5)
                pt = font_hud.render(pd, True, (8, 16, 11) if is_p else UI_TEXT_MAIN)
                virtual_screen.blit(pt, pt.get_rect(center=pr.center))
                if pr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    radio_com_port = pd
                    cmd_recorder.record(f"set_port robot {pd}")

            is_r_open = bool(SerialRobotObj and SerialRobotObj.is_open)
            b_cr = pygame.Rect(ser_box.x + 440, ser_box.y + 48, 170, 32)
            pygame.draw.rect(virtual_screen, UI_ACCENT_RED if is_r_open else UI_ACCENT_EMERALD, b_cr, border_radius=5)
            ct = font_hud.render(tr("btn_disconnect") if is_r_open else tr("btn_connect"), True, (255, 255, 255))
            virtual_screen.blit(ct, ct.get_rect(center=b_cr.center))
            if b_cr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                if is_r_open:
                    SerialRobotObj.close()
                    SerialRobotObj = None
                elif HAS_SERIAL:
                    try:
                        SerialRobotObj = serial.Serial(radio_com_port, baudrate=radio_baud_rate, timeout=0.05)
                        show_toast(f"Подключено: {radio_com_port}")
                    except Exception as e:
                        diag.log_serial_rx(f"ERR: {e}")

            virtual_screen.blit(font_hud.render(f"{tr('set_radio_baud')}: {radio_baud_rate}", True, UI_TEXT_MUTED), (ser_box.x + 16, ser_box.y + 92))
            for bi, bv in enumerate(BAUD_OPTIONS):
                br = pygame.Rect(ser_box.x + 16 + bi * 92, ser_box.y + 116, 84, 30)
                is_b = (radio_baud_rate == bv)
                pygame.draw.rect(virtual_screen, UI_ACCENT_CYAN if is_b else (24, 38, 30), br, border_radius=5)
                bt = font_hud.render(str(bv), True, (8, 16, 11) if is_b else UI_TEXT_MAIN)
                virtual_screen.blit(bt, bt.get_rect(center=br.center))
                if br.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    radio_baud_rate = bv
                    cmd_recorder.record(f"set_baud robot {bv}")

            # Пульт Arduino
            virtual_screen.blit(font_hud.render(tr("set_remote_port"), True, UI_ACCENT_GOLD), (ser_box.x + 16, ser_box.y + 170))
            for pi, pd in enumerate(available_ports[:4]):
                pr = pygame.Rect(ser_box.x + 16 + pi * 102, ser_box.y + 196, 94, 32)
                is_p = (remote_com_port == pd)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GOLD if is_p else (24, 38, 30), pr, border_radius=5)
                pt = font_hud.render(pd, True, (8, 16, 11) if is_p else UI_TEXT_MAIN)
                virtual_screen.blit(pt, pt.get_rect(center=pr.center))
                if pr.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    remote_com_port = pd
                    cmd_recorder.record(f"set_port remote {pd}")

            is_rem_open = bool(SerialRemoteObj and SerialRemoteObj.is_open)
            b_crem = pygame.Rect(ser_box.x + 440, ser_box.y + 196, 170, 32)
            pygame.draw.rect(virtual_screen, UI_ACCENT_RED if is_rem_open else (34, 88, 118), b_crem, border_radius=5)
            ct2 = font_hud.render(tr("btn_disconnect") if is_rem_open else tr("btn_connect"), True, (255, 255, 255))
            virtual_screen.blit(ct2, ct2.get_rect(center=b_crem.center))
            if b_crem.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                if is_rem_open:
                    SerialRemoteObj.close()
                    SerialRemoteObj = None
                elif HAS_SERIAL:
                    try:
                        SerialRemoteObj = serial.Serial(remote_com_port, baudrate=remote_baud_rate, timeout=0.05)
                        show_toast(f"Пульт подключен: {remote_com_port}")
                    except Exception as e:
                        diag.log_serial_rx(f"ERR: {e}")

            virtual_screen.blit(font_hud.render(f"{tr('set_remote_baud')}: {remote_baud_rate}", True, UI_TEXT_MUTED), (ser_box.x + 16, ser_box.y + 240))
            for bi, bv in enumerate(BAUD_OPTIONS):
                br = pygame.Rect(ser_box.x + 16 + bi * 92, ser_box.y + 264, 84, 30)
                is_b = (remote_baud_rate == bv)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GOLD if is_b else (24, 38, 30), br, border_radius=5)
                bt = font_hud.render(str(bv), True, (8, 16, 11) if is_b else UI_TEXT_MAIN)
                virtual_screen.blit(bt, bt.get_rect(center=br.center))
                if br.collidepoint(mouse_pos) and mouse_clicked and not any_modal:
                    remote_baud_rate = bv
                    cmd_recorder.record(f"set_baud remote {bv}")

        if menu_tab in ("HOME", "PLAY"):
            if btn_launch_go.update_and_draw(virtual_screen, pygame.Rect(BASE_W - 280, BASE_H - 90, 250, 64), mouse_pos, mouse_clicked and not any_modal, dt_clamped, now_ms, font_btn):
                launch_match_with_demo(auto_play_demo=False)

        # Модальное окно быстрых опций
        m_val = modal_spring.update(dt_clamped)
        if modal_open or m_val > 0.02:
            dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            dim.fill((4, 8, 6, int(185 * min(1.0, m_val))))
            virtual_screen.blit(dim, (0, 0))
            mr = pygame.Rect(0, 0, int(520 * max(0.1, m_val)), int(280 * max(0.1, m_val)))
            mr.center = (BASE_W // 2, BASE_H // 2)
            draw_card(virtual_screen, mr, active=True)
            if m_val > 0.78:
                virtual_screen.blit(font_title.render(tr("btn_quick_opt"), True, UI_ACCENT_GREEN), (mr.x + 24, mr.y + 20))
                engine_cvars["sound_enabled"] = toggle_sound.update_and_draw(virtual_screen, pygame.Rect(mr.x + 24, mr.y + 72, mr.w - 48, 48), tr("set_sound"), mouse_pos, mouse_clicked, dt_clamped, font_card)
                engine_cvars["score_panel"] = toggle_score.update_and_draw(virtual_screen, pygame.Rect(mr.x + 24, mr.y + 132, mr.w - 48, 48), tr("set_score"), mouse_pos, mouse_clicked, dt_clamped, font_card)
                if btn_close_modal.update_and_draw(virtual_screen, pygame.Rect(mr.centerx - 85, mr.bottom - 62, 170, 42), mouse_pos, mouse_clicked, dt_clamped, now_ms, font_card):
                    modal_open = False
                    modal_spring.target = 0.0

        # Модальное окно ввода пина Arduino Nano
        if pin_input_modal is not None:
            dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            dim.fill((4, 8, 6, 195))
            virtual_screen.blit(dim, (0, 0))
            pm = pygame.Rect(0, 0, 460, 230)
            pm.center = (BASE_W // 2, BASE_H // 2)
            draw_card(virtual_screen, pm, active=True, accent=UI_ACCENT_CYAN)
            virtual_screen.blit(font_card.render(f"Пин {pin_input_modal['elem']['id']} -> {pin_input_modal['pin_name']} (Arduino Nano)", True, UI_ACCENT_CYAN), (pm.x + 20, pm.y + 18))
            virtual_screen.blit(font_hud.render("Введите номер пина (2–13 или 14–21 для A0–A7):", True, UI_TEXT_MUTED), (pm.x + 20, pm.y + 48))

            inp = pygame.Rect(pm.x + 20, pm.y + 78, pm.w - 40, 40)
            pygame.draw.rect(virtual_screen, (9, 14, 12), inp, border_radius=6)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, inp, 1, border_radius=6)
            virtual_screen.blit(font_card.render(f"{pin_input_modal['text']}_", True, UI_TEXT_MAIN), (inp.x + 12, inp.y + 10))

            if pin_input_modal["error"]:
                virtual_screen.blit(font_hud.render(pin_input_modal["error"], True, UI_ACCENT_RED), (pm.x + 20, pm.y + 126))

            b_ok = pygame.Rect(pm.x + 20, pm.bottom - 54, 195, 38)
            b_cn = pygame.Rect(pm.right - 215, pm.bottom - 54, 195, 38)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_ok, border_radius=6)
            pygame.draw.rect(virtual_screen, (36, 48, 42), b_cn, border_radius=6)
            virtual_screen.blit(font_card.render("OK", True, (8, 16, 11)), (b_ok.x + 84, b_ok.y + 10))
            virtual_screen.blit(font_card.render(tr("close"), True, UI_TEXT_MAIN), (b_cn.x + 62, b_cn.y + 10))
            if b_ok.collidepoint(mouse_pos) and mouse_clicked:
                used = get_all_assigned_pins(draft_robot)
                cur_v = pin_input_modal["elem"]["ref"]["pins"].get(pin_input_modal["pin_name"])
                ok, pnum, err = validate_arduino_nano_pin(pin_input_modal["text"], used, cur_v)
                if ok:
                    pin_input_modal["elem"]["ref"]["pins"][pin_input_modal["pin_name"]] = pnum
                    cmd_recorder.record(f"robot_set_pin {pin_input_modal['elem']['id']}.{pin_input_modal['pin_name']}={pnum}")
                    show_toast(f"Пин {pin_input_modal['pin_name']} -> D{pnum}")
                    pin_input_modal = None
                else:
                    pin_input_modal["error"] = err
                    audio_fx.play("alert")
            elif b_cn.collidepoint(mouse_pos) and mouse_clicked:
                pin_input_modal = None

        # Модальное окно выбора COM-порта для загрузки кода
        if upload_com_modal:
            dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
            dim.fill((4, 8, 6, 195))
            virtual_screen.blit(dim, (0, 0))
            um = pygame.Rect(0, 0, 460, 240)
            um.center = (BASE_W // 2, BASE_H // 2)
            draw_card(virtual_screen, um, active=True, accent=UI_ACCENT_GREEN)
            virtual_screen.blit(font_card.render("Выберите COM-порт для загрузки кода", True, UI_ACCENT_GREEN), (um.x + 20, um.y + 18))
            for pi, pd in enumerate(available_ports[:4]):
                pr = pygame.Rect(um.x + 20 + pi * 106, um.y + 66, 98, 40)
                is_p = (upload_selected_port == pd)
                pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if is_p else (24, 38, 30), pr, border_radius=6)
                pt = font_card.render(pd, True, (8, 16, 11) if is_p else UI_TEXT_MAIN)
                virtual_screen.blit(pt, pt.get_rect(center=pr.center))
                if pr.collidepoint(mouse_pos) and mouse_clicked:
                    upload_selected_port = pd

            b_go_up = pygame.Rect(um.x + 20, um.bottom - 58, 210, 40)
            b_cl_up = pygame.Rect(um.right - 210, um.bottom - 58, 190, 40)
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, b_go_up, border_radius=6)
            pygame.draw.rect(virtual_screen, (36, 48, 42), b_cl_up, border_radius=6)
            virtual_screen.blit(font_hud.render(tr("btn_upload_code"), True, (8, 16, 11)), (b_go_up.x + 48, b_go_up.y + 12))
            virtual_screen.blit(font_hud.render(tr("close"), True, UI_TEXT_MAIN), (b_cl_up.x + 64, b_cl_up.y + 12))
            if b_go_up.collidepoint(mouse_pos) and mouse_clicked:
                fn = generate_arduino_firmware_txt(draft_robot)
                diag.log_sent(f"FLASH {upload_selected_port}: {fn}")
                diag.log_serial_rx(f"UPLOAD OK -> {upload_selected_port}")
                diag.log_result(f"Прошивка {fn} загружена")
                cmd_recorder.record(f"robot_upload_code {upload_selected_port} {fn}")
                show_toast(f"Код загружен ({upload_selected_port}): mcu/{fn}")
                upload_com_modal = False
            elif b_cl_up.collidepoint(mouse_pos) and mouse_clicked:
                upload_com_modal = False

    # =====================================================================
    # ЗАГРУЗКА ПОЛЯ
    # =====================================================================
    elif game_state == "LOADING":
        virtual_screen.blit(tactical_bg, (0, 0))
        elapsed = now_ms - load_start_ticks
        progress = min(1.0, elapsed / 600.0)
        big_r = render_robot_config_surface(saved_robots[active_robot_idx], 2.0)
        virtual_screen.blit(big_r, big_r.get_rect(center=(BASE_W // 2, BASE_H // 2 - 50)))
        bar_r = pygame.Rect(BASE_W // 2 - 240, BASE_H // 2 + 100, 480, 20)
        pygame.draw.rect(virtual_screen, UI_PANEL_CARD, bar_r, border_radius=5)
        pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, (bar_r.x + 3, bar_r.y + 3, int((bar_r.w - 6) * progress), bar_r.h - 6), border_radius=4)
        if elapsed >= 600:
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
            pygame.draw.rect(virtual_screen, (40, 32, 22), draw_o, 1, border_radius=3)
            if obj.get("mat") == "stone_box":
                ar_m = pygame.Rect(0, 0, 12, 12)
                ar_m.center = draw_o.center
                draw_aruco_marker(virtual_screen, ar_m, obj.get("aruco_id", 13))

        if window_active and not dev_console.is_open:
            if keys_pressed[pygame.K_m]:
                game_state = "MENU"
                is_recording_demo = False
                is_playing_demo = False
                cmd_recorder.record("return_to_menu")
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

        if is_playing_demo and recorded_demo_events:
            el_play = now_ms - demo_play_start_ms
            while demo_play_cursor + 1 < len(recorded_demo_events) and recorded_demo_events[demo_play_cursor + 1]["t_ms"] <= el_play:
                demo_play_cursor += 1
            step_d = recorded_demo_events[demo_play_cursor]
            for mid_s, p_val in step_d["motors"].items():
                if int(mid_s) in motor_target_omega:
                    motor_target_omega[int(mid_s)] = (p_val / 255.0) * max_omega_mot
            if el_play > recorded_demo_events[-1]["t_ms"] + 250:
                is_playing_demo = False
        else:
            for btn in active_buttons_now:
                if btn["kind"] == "drive":
                    act = btn["action"]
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
                elif btn["kind"] == "motor":
                    m_idx = btn["motor_idx"]
                    if 0 <= m_idx < len(motors_list):
                        motor_target_omega[motors_list[m_idx]["id"]] += max_omega_mot * btn["dir"]

        robot_pos, robot_theta = robot_physics.step(robot_pos, robot_theta, motors_list, motor_target_omega, dt_clamped, live_field_objects, crab_override_dir=crab_dir)
        drive_key = active_buttons_now[0]["action"] if (active_buttons_now and active_buttons_now[0]["kind"] == "drive") else None
        cmd_recorder.track_drive_state(drive_key, now_ms)

        r_surf = render_robot_config_surface(cur_robot_cfg, 0.85, robot_physics.wheel_spin_phases, robot_physics.wheel_loads)
        r_rot = pygame.transform.rotozoom(r_surf, math.degrees(robot_theta), 1.0)
        virtual_screen.blit(r_rot, r_rot.get_rect(center=(round(robot_pos.x) + field_off_x, round(robot_pos.y) + field_off_y)))

        virtual_screen.blit(font_hud.render(f"{cur_robot_cfg['name']} | [R] Запись | [P] Повтор | [Z] Сброс | [M] Меню | [=] Консоль", True, UI_TEXT_MAIN), (field_off_x, TOPBAR_H + 14))
        if engine_cvars["score_panel"]:
            t_box = pygame.Rect(BASE_W - 260, TOPBAR_H + 8, 246, 32)
            draw_card(virtual_screen, t_box, active=match_tracker.running)
            virtual_screen.blit(font_mono.render(f"TIME: {match_tracker.remaining_sec:05.1f}s | PTS: {match_tracker.score}", True, UI_ACCENT_LIME), (t_box.x + 12, t_box.y + 8))

        draw_card(virtual_screen, hud_pad)
        for btn in remote_buttons:
            br = pygame.Rect(hud_pad.x + btn["x"] - 14, hud_pad.y + btn["y"] - 14, 28, 28)
            act_b = btn in active_buttons_now
            pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN if act_b else (24, 38, 30), br, border_radius=5)
            tb = font_hud.render(btn["label"], True, (8, 16, 11) if act_b else (255, 255, 255))
            virtual_screen.blit(tb, tb.get_rect(center=br.center))

    if toast_text and now_ms - toast_timer < 2400:
        t_bg = pygame.Rect(BASE_W // 2 - 220, BASE_H - 46, 440, 32)
        pygame.draw.rect(virtual_screen, UI_ACCENT_GREEN, t_bg, border_radius=6)
        ts = font_card.render(toast_text, True, (8, 16, 11))
        virtual_screen.blit(ts, ts.get_rect(center=t_bg.center))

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
