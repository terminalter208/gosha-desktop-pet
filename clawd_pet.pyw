import tkinter as tk
import random
import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

def get_cursor_pos():
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

def set_cursor_pos(x, y):
    user32.SetCursorPos(int(x), int(y))

def get_window_rect(hwnd):
    rect = RECT()
    if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
    return None

def find_window(skip_hwnd, allow_maximized=False):
    windows = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, lparam):
        if hwnd != skip_hwnd and user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            if not allow_maximized and user32.IsZoomed(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if buf.value not in ("Program Manager", "Windows Input Experience"):
                    r = get_window_rect(hwnd)
                    if r and r[2] > 180 and r[3] > 100 and r[1] > 40:
                        windows.append((hwnd, r[0], r[1], r[2], r[3]))
        return True
    user32.EnumWindows(EnumProc(callback), 0)
    return random.choice(windows) if windows else None

class GoshaDesktopPet:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.bg = "#010101"
        self.root.config(bg=self.bg)
        self.root.wm_attributes("-transparentcolor", self.bg)

        self.px, self.width, self.height = 10, 180, 150
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.x, self.y = sw - self.width - 80, sh - self.height - 60
        self.root.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")

        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height, bg=self.bg, highlightthickness=0)
        self.canvas.pack()

        self.is_happy, self.is_sleeping, self.has_hat = False, False, True
        self.is_dragging, self.was_moved = False, False
        self.walk_dir, self.step_toggle, self.tick_count, self.idle_ticks, self.offscreen_timer = 0, False, 0, 0, 0
        self.action_mode, self.action_ticks, self.last_pos, self.target_win = "none", 0, None, None
        self.perch_hwnd, self.perch_offset_x = None, 40
        self.popup = None

        self.canvas.bind("<Button-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Double-Button-1>", self.on_pet)
        self.canvas.bind("<Button-3>", lambda e: self.toggle_modern_menu())
        self.draw_gosha()
        self.update_loop()
        self.root.mainloop()

    def draw_rect(self, gx, gy, gw, gh, color):
        self.canvas.create_rectangle(gx * self.px, gy * self.px, (gx + gw) * self.px, (gy + gh) * self.px, fill=color, outline="")

    def draw_gosha(self):
        self.canvas.delete("all")
        c, e = "#D97757", "#1A1A1A"
        if self.has_hat:
            self.draw_rect(4, 4, 8, 1, "#FFFFFF"); self.draw_rect(5, 3, 6, 1, "#E53935")
            self.draw_rect(6, 2, 5, 1, "#E53935"); self.draw_rect(9, 1, 2, 1, "#E53935"); self.draw_rect(11, 2, 2, 2, "#FFFFFF")
        self.draw_rect(2, 5, 12, 4, c); self.draw_rect(1, 7, 1, 1, c); self.draw_rect(14, 7, 1, 1, c)
        off = 1 if (not self.is_sleeping and (self.walk_dir != 0 or self.action_mode != "none") and self.step_toggle) else 0
        for lx in (3 - off, 6 + off, 9 - off, 12 + off):
            self.draw_rect(lx, 9, 1, 1, c)
        if self.is_sleeping:
            self.draw_rect(4, 7, 2, 1, e); self.draw_rect(10, 7, 2, 1, e)
            phase = (self.tick_count // 12) % 3
            self.canvas.create_text(145, 42 - phase * 6, text="z", fill="#7CC6FE", font=("Consolas", 11, "bold"))
            if phase >= 1:
                self.canvas.create_text(157, 28 - phase * 6, text="Z", fill="#A8DADC", font=("Consolas", 13, "bold"))
            if phase == 2:
                self.canvas.create_text(170, 14, text="Z", fill="#FFFFFF", font=("Consolas", 15, "bold"))
        elif self.is_happy or self.action_mode in ("steal_cursor", "steal_win"):
            self.draw_rect(4, 6, 1, 1, e); self.draw_rect(5, 7, 1, 1, e); self.draw_rect(4, 8, 1, 1, e)
            self.draw_rect(11, 6, 1, 1, e); self.draw_rect(10, 7, 1, 1, e); self.draw_rect(11, 8, 1, 1, e)
        else:
            self.draw_rect(4, 6, 1, 2, e); self.draw_rect(11, 6, 1, 2, e)

    def close_popup(self):
        if self.popup is not None:
            try: self.popup.destroy()
            except Exception: pass
            self.popup = None
    def toggle_modern_menu(self):
        if self.popup is not None: self.close_popup(); return
        self.popup = tk.Toplevel(self.root); self.popup.overrideredirect(True); self.popup.attributes("-topmost", True); self.popup.config(bg="#D97757")
        self.popup.bind("<FocusOut>", lambda e: self.close_popup())
        inner = tk.Frame(self.popup, bg="#1C1C21", padx=10, pady=10); inner.pack(padx=1, pady=1)
        tk.Label(inner, text="🦀 Гоша 2027", font=("Segoe UI Semibold", 10), fg="#D97757", bg="#1C1C21").pack(anchor="w", pady=(0, 6))
        sleep_label = "☀️  Разбудить Гошу" if self.is_sleeping else "💤  Уложить спать (Zzz)"
        actions = [
            (sleep_label, lambda: [self.close_popup(), self.toggle_sleep()]),
            ("🤸  Запрыгнуть на окно!", lambda: [self.close_popup(), self.start_parkour()]),
            ("🪟  Утащить окно!", lambda: [self.close_popup(), self.start_win_hunt()]),
            ("🖱️  Украсть курсор!", lambda: [self.close_popup(), self.start_cursor_hunt()]),
            ("🎅  Снять / Надеть колпак", lambda: [self.close_popup(), self.toggle_hat()]),
            ("🧡  Погладить Гошу (> <)", lambda: [self.close_popup(), self.on_pet()]),
            ("🎯  Спрыгнуть вниз", lambda: [self.close_popup(), self.return_center()]),
        ]
        for text, cmd in actions:
            b = tk.Label(inner, text=text, font=("Segoe UI", 9), fg="#F2F2F5", bg="#282830", anchor="w", padx=12, pady=5, width=23, cursor="hand2")
            b.pack(fill="x", pady=2); b.bind("<Enter>", lambda e, w=b: w.config(bg="#D97757", fg="#141416"))
            b.bind("<Leave>", lambda e, w=b: w.config(bg="#282830", fg="#F2F2F5")); b.bind("<Button-1>", lambda e, c=cmd: c())
        ex = tk.Label(inner, text="🚪  Убрать с экрана", font=("Segoe UI", 9), fg="#FF7B7B", bg="#261D20", anchor="w", padx=12, pady=5, width=23, cursor="hand2")
        ex.pack(fill="x", pady=(6, 0)); ex.bind("<Button-1>", lambda e: self.root.destroy())
        self.popup.update_idletasks(); pw, ph = self.popup.winfo_reqwidth(), self.popup.winfo_reqheight()
        px = max(10, min(self.root.winfo_screenwidth() - pw - 10, self.x + (self.width - pw) // 2))
        self.popup.geometry(f"+{px}+{max(10, self.y - ph - 8)}"); self.popup.focus_force()

    def on_press(self, e):
        self.is_dragging, self.was_moved, self.is_sleeping, self.idle_ticks = True, False, False, 0
        self.action_mode, self.perch_hwnd, self.drag_x, self.drag_y = "none", None, e.x, e.y

    def on_drag(self, e):
        if self.is_dragging:
            if abs(e.x - self.drag_x) > 4 or abs(e.y - self.drag_y) > 4: self.was_moved = True; self.close_popup()
            self.x, self.y = self.root.winfo_x() + e.x - self.drag_x, self.root.winfo_y() + e.y - self.drag_y; self.root.geometry(f"+{self.x}+{self.y}")

    def on_release(self, e):
        self.is_dragging = False
        if not self.was_moved: self.toggle_modern_menu()

    def toggle_sleep(self):
        self.is_sleeping = not self.is_sleeping; self.walk_dir = 0; self.action_mode = "none"; self.perch_hwnd = None; self.idle_ticks = 0
        if not self.is_sleeping: self.on_pet()
        else: self.draw_gosha()

    def toggle_hat(self): self.has_hat = not self.has_hat; self.draw_gosha()
    def on_pet(self, e=None): self.is_sleeping, self.idle_ticks, self.is_happy = False, 0, True; self.draw_gosha(); self.root.after(1800, self.stop_happy)
    def stop_happy(self): self.is_happy = False; self.draw_gosha()
    def start_cursor_hunt(self): self.is_sleeping, self.idle_ticks, self.offscreen_timer, self.perch_hwnd, self.action_mode = False, 0, 0, None, "hunt_cursor"
    def start_win_hunt(self):
        win = find_window(self.root.winfo_id(), allow_maximized=False)
        if win: self.is_sleeping, self.idle_ticks, self.offscreen_timer, self.perch_hwnd, self.target_win, self.action_mode = False, 0, 0, None, list(win), "hunt_win"
    def start_parkour(self):
        win = find_window(self.root.winfo_id(), allow_maximized=False)
        if win: self.is_sleeping, self.idle_ticks, self.offscreen_timer, self.perch_hwnd, self.action_mode = False, 0, 0, win[0], "jump_win"
    def return_center(self):
        self.x, self.y = (self.root.winfo_screenwidth() - self.width) // 2, self.root.winfo_screenheight() - self.height - 60
        self.is_sleeping, self.idle_ticks, self.walk_dir, self.action_mode, self.perch_hwnd, self.offscreen_timer = False, 0, 0, "none", None, 0
        self.root.geometry(f"+{self.x}+{self.y}"); self.on_pet()

    def update_loop(self):
        self.tick_count += 1; sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        if self.is_sleeping:
            if self.tick_count % 6 == 0: self.draw_gosha()
            self.root.after(50, self.update_loop); return
        self.idle_ticks += 1
        if self.idle_ticks >= 2400 and self.action_mode == "none" and not self.is_dragging and self.popup is None:
            self.toggle_sleep(); self.root.after(50, self.update_loop); return
        if self.tick_count % 200 == 0 and self.action_mode == "none": self.on_pet()
        if not self.is_dragging and self.action_mode == "none" and self.offscreen_timer == 0 and self.popup is None:
            if self.tick_count % 500 == 0: random.choice([self.start_parkour, self.start_cursor_hunt, self.start_win_hunt])()
        if not self.is_dragging and self.action_mode == "jump_win" and self.perch_hwnd:
            r = get_window_rect(self.perch_hwnd)
            if not r or r[1] < 40: self.action_mode, self.perch_hwnd = "none", None; self.root.after(50, self.update_loop); return
            tx, ty = r[0] + min(50, r[2] // 3), r[1] - 98; dx, dy = tx - self.x, ty - self.y; dist = (dx**2 + dy**2) ** 0.5
            if dist < 18: self.action_mode, self.perch_offset_x, self.walk_dir = "perch", min(50, r[2] // 3), 1; self.on_pet()
            else:
                self.x += int(dx / dist * 14); self.y += int(dy / dist * 14)
                if self.tick_count % 3 == 0: self.step_toggle = not self.step_toggle
                self.root.geometry(f"+{self.x}+{self.y}"); self.draw_gosha()
            self.root.after(50, self.update_loop); return
        if not self.is_dragging and self.action_mode == "perch" and self.perch_hwnd:
            if not user32.IsWindow(self.perch_hwnd) or user32.IsIconic(self.perch_hwnd): self.action_mode, self.perch_hwnd = "none", None; self.root.after(50, self.update_loop); return
            r = get_window_rect(self.perch_hwnd)
            if self.tick_count % 4 == 0 and self.walk_dir != 0:
                self.perch_offset_x += self.walk_dir * 3
                if self.perch_offset_x >= r[2] - self.width - 10: self.walk_dir = -1
                elif self.perch_offset_x <= 10: self.walk_dir = 1
                self.step_toggle = not self.step_toggle
            if self.tick_count % 120 == 0: self.walk_dir = random.choice([0, -1, 1])
            self.x, self.y = r[0] + self.perch_offset_x, max(0, r[1] - 98); self.root.geometry(f"+{self.x}+{self.y}"); self.draw_gosha(); self.root.after(50, self.update_loop); return
        if not self.is_dragging and self.action_mode == "hunt_win" and self.target_win:
            hwnd, wx, wy, ww, wh = self.target_win; tx, ty = wx + ww // 2 - self.width // 2, max(10, wy - 45); dx, dy = tx - self.x, ty - self.y; dist = (dx**2 + dy**2) ** 0.5
            if dist < 20: self.action_mode, self.action_ticks, self.walk_dir = "steal_win", random.randint(40, 65), random.choice([-1, 1])
            else:
                self.x += int(dx / dist * 12); self.y += int(dy / dist * 12)
                if self.tick_count % 3 == 0: self.step_toggle = not self.step_toggle
                self.root.geometry(f"+{self.x}+{self.y}"); self.draw_gosha()
            self.root.after(50, self.update_loop); return
        if not self.is_dragging and self.action_mode == "steal_win" and self.target_win:
            hwnd, wx, wy, ww, wh = self.target_win
            if not user32.IsWindow(hwnd) or user32.IsZoomed(hwnd): self.action_mode = "none"; self.draw_gosha(); self.root.after(50, self.update_loop); return
            step_x = self.walk_dir * 6
            if wx + step_x < -ww // 2: self.walk_dir = 1; step_x = 6
            elif wx + step_x > sw - ww // 2: self.walk_dir = -1; step_x = -6
            wx += step_x; self.target_win[1] = wx; user32.MoveWindow(hwnd, int(wx), int(wy), int(ww), int(wh), True)
            self.x, self.y = int(wx + ww // 2 - self.width // 2), max(10, int(wy - 45))
            if self.tick_count % 3 == 0: self.step_toggle = not self.step_toggle
            self.root.geometry(f"+{self.x}+{self.y}"); self.draw_gosha(); self.action_ticks -= 1
            if self.action_ticks <= 0: self.action_mode = "none"; self.on_pet()
            self.root.after(50, self.update_loop); return
        if not self.is_dragging and self.action_mode == "hunt_cursor":
            cx, cy = get_cursor_pos(); dx, dy = (cx - self.width // 2) - self.x, (cy - self.height // 2) - self.y; dist = (dx**2 + dy**2) ** 0.5
            if dist < 18: self.action_mode, self.action_ticks, self.walk_dir, self.last_pos = "steal_cursor", random.randint(45, 75), random.choice([-1, 1]), (cx, cy)
            else:
                self.x += int(dx / dist * 12); self.y += int(dy / dist * 12)
                if self.tick_count % 3 == 0: self.step_toggle = not self.step_toggle
                self.root.geometry(f"+{self.x}+{self.y}"); self.draw_gosha()
            self.root.after(50, self.update_loop); return
        if not self.is_dragging and self.action_mode == "steal_cursor":
            cx, cy = get_cursor_pos()
            if self.last_pos and (abs(cx - self.last_pos[0]) > 35 or abs(cy - self.last_pos[1]) > 35): self.action_mode = "none"; self.draw_gosha(); self.root.after(50, self.update_loop); return
            self.x += self.walk_dir * 7
            if self.x < 10: self.walk_dir = 1
            elif self.x > sw - self.width - 10: self.walk_dir = -1
            gx, gy = max(5, min(sw - 5, self.x + (self.width - 15 if self.walk_dir == 1 else 15))), max(5, min(sh - 5, self.y + self.height // 2))
            set_cursor_pos(gx, gy); self.last_pos = (gx, gy)
            if self.tick_count % 3 == 0: self.step_toggle = not self.step_toggle
            self.root.geometry(f"+{self.x}+{self.y}"); self.draw_gosha(); self.action_ticks -= 1
            if self.action_ticks <= 0: self.action_mode = "none"; self.on_pet()
            self.root.after(50, self.update_loop); return
        if self.offscreen_timer > 0:
            self.offscreen_timer -= 1
            if self.offscreen_timer == 0:
                if random.choice([True, False]): self.walk_dir = -self.walk_dir
                else: self.x = -self.width - 20 if self.walk_dir == 1 else sw + 20
            self.root.after(50, self.update_loop); return
        if not self.is_dragging and (0 <= self.x <= sw - self.width) and self.tick_count % 140 == 0 and self.popup is None: self.walk_dir = random.choice([0, 0, -1, 1])
        if not self.is_dragging and self.walk_dir != 0 and self.tick_count % 3 == 0 and self.popup is None:
            self.x += self.walk_dir * 4
            if self.x < -self.width - 25 or self.x > sw + 25: self.offscreen_timer = random.randint(40, 80)
            self.step_toggle = not self.step_toggle; self.root.geometry(f"+{self.x}+{self.y}"); self.draw_gosha()
        self.root.after(50, self.update_loop)

if __name__ == "__main__":
    GoshaDesktopPet()

