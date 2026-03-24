
import json
import os
import sys
import tkinter as tk
from tkinter import ttk
from datetime import date, datetime
import calendar

APP_NAME = "DesktopTodoPro"
BASE_DIR = os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))
DATA_FILE = os.path.join(BASE_DIR, "desktop_todo_pro_data.json")

THEMES = {
    "light": {
        "root": "#edf3f9", "panel": "#f8fbff", "panel2": "#ffffff", "border": "#d9e5f2",
        "text": "#17324a", "subtext": "#67788b", "accent": "#3b82f6", "accent_active": "#2563eb",
        "tab_inactive": "#e7eff8", "danger": "#ef4444", "entry": "#ffffff", "entry_text": "#1b2a3b",
        "calendar_has_task": "#fff2cf", "calendar_selected": "#dbeafe", "button_bg": "#ffffff",
        "button_fg": "#243041", "button_active": "#eef4fb", "task_card": "#ffffff", "canvas": "#f8fbff",
        "check_select": "#dbeafe",
    },
    "dark": {
        "root": "#141a22", "panel": "#1b2430", "panel2": "#202b38", "border": "#2b394b",
        "text": "#e7edf5", "subtext": "#9fb0c2", "accent": "#4f8cff", "accent_active": "#2f6ef1",
        "tab_inactive": "#243243", "danger": "#f05d5e", "entry": "#243243", "entry_text": "#eef4fb",
        "calendar_has_task": "#4a3f1f", "calendar_selected": "#1f3b63", "button_bg": "#243243",
        "button_fg": "#e7edf5", "button_active": "#2c3d52", "task_card": "#202b38", "canvas": "#1b2430",
        "check_select": "#2c3d52",
    },
}
PRIORITY_ORDER = {"高优先级": 0, "中优先级": 1, "低优先级": 2}

class SoftButton(tk.Button):
    def __init__(self, master=None, **kwargs):
        super().__init__(master, bd=0, relief="flat", cursor="hand2", font=("微软雅黑", 10), padx=10, pady=6, **kwargs)

class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.overrideredirect(True)
        self.root.geometry("480x1000+100+40")
        self.root.minsize(420, 760)

        self.selected_date = date.today().isoformat()
        self.filter_mode = "todo"
        self.current_tab = "tasks"
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.editing_task_id = None
        self.tray_icon = None
        self.tray_enabled = False
        self.active_canvas = None

        self.data = self.load_data()
        self.theme_name = self.data["settings"].get("theme", "light")
        self.theme = THEMES[self.theme_name]

        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        self.apply_saved_window_state()
        self.build_ui()
        self.setup_tray()
        self.apply_theme()
        self.refresh_all()
        self.root.bind("<Configure>", self.on_configure)
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)

    def default_data(self):
        return {
            "settings": {
                "alpha": 0.97, "topmost": True, "hide_to_tray_on_close": True,
                "auto_start": False, "theme": "light",
                "window_x": 100, "window_y": 40, "window_w": 480, "window_h": 1000,
            },
            "tasks": []
        }

    def load_data(self):
        if not os.path.exists(DATA_FILE):
            return self.default_data()
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            defaults = self.default_data()
            data.setdefault("settings", defaults["settings"])
            data.setdefault("tasks", [])
            for k, v in defaults["settings"].items():
                data["settings"].setdefault(k, v)
            return data
        except Exception:
            return self.default_data()

    def save_data(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def apply_saved_window_state(self):
        s = self.data["settings"]
        self.root.geometry(f'{s.get("window_w",480)}x{s.get("window_h",1000)}+{s.get("window_x",100)}+{s.get("window_y",40)}')
        self.root.attributes("-alpha", s.get("alpha", 0.97))
        self.root.attributes("-topmost", s.get("topmost", True))
        self.root.configure(bg=self.theme["root"])

    def on_configure(self, event=None):
        try:
            if self.root.state() == "normal" and self.root.winfo_viewable():
                s = self.data["settings"]
                s["window_x"] = self.root.winfo_x()
                s["window_y"] = self.root.winfo_y()
                s["window_w"] = self.root.winfo_width()
                s["window_h"] = self.root.winfo_height()
                self.save_data()
        except Exception:
            pass

    def startup_folder(self):
        return os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup")

    def startup_bat_path(self):
        return os.path.join(self.startup_folder(), "DesktopTodoPro_AutoStart.bat")

    def enable_autostart(self):
        try:
            os.makedirs(self.startup_folder(), exist_ok=True)
            target = os.path.abspath(sys.executable if getattr(sys, "frozen", False) else sys.argv[0])
            content = f'@echo off\nstart "" "{target}"\n' if getattr(sys, "frozen", False) else f'@echo off\nstart "" "{sys.executable}" "{target}"\n'
            with open(self.startup_bat_path(), "w", encoding="gbk", errors="ignore") as f:
                f.write(content)
            return True
        except Exception:
            return False

    def disable_autostart(self):
        try:
            p = self.startup_bat_path()
            if os.path.exists(p):
                os.remove(p)
            return True
        except Exception:
            return False

    def sync_autostart(self):
        wanted = bool(self.auto_start_var.get())
        ok = self.enable_autostart() if wanted else self.disable_autostart()
        if ok:
            self.data["settings"]["auto_start"] = wanted
            self.save_data()
            self.status_var.set("已更新开机自启动设置")
        else:
            self.auto_start_var.set(not wanted)
            self.status_var.set("开机自启动设置失败")

    def setup_tray(self):
        try:
            import pystray
            from PIL import Image, ImageDraw
        except Exception:
            self.tray_enabled = False
            return
        def create_image():
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle((6, 6, 58, 58), radius=16, fill=(59, 130, 246, 235))
            draw.rounded_rectangle((14, 14, 50, 50), radius=10, fill=(248, 251, 255, 255))
            draw.rounded_rectangle((20, 20, 44, 26), radius=3, fill=(59, 130, 246, 255))
            draw.rounded_rectangle((20, 31, 40, 35), radius=2, fill=(110, 122, 140, 255))
            draw.rounded_rectangle((20, 39, 36, 43), radius=2, fill=(110, 122, 140, 255))
            return img
        def on_show(icon=None, item=None): self.root.after(0, self.show_window)
        def on_hide(icon=None, item=None): self.root.after(0, self.hide_window)
        def on_exit(icon=None, item=None): self.root.after(0, self.exit_app)
        menu = pystray.Menu(
            pystray.MenuItem("显示主窗口", on_show),
            pystray.MenuItem("隐藏主窗口", on_hide),
            pystray.MenuItem("退出程序", on_exit),
        )
        self.tray_icon = pystray.Icon(APP_NAME, create_image(), APP_NAME, menu)
        try:
            self.tray_icon.run_detached()
            self.tray_enabled = True
        except Exception:
            self.tray_enabled = False

    def style_button(self, btn, primary=False, danger=False):
        if danger:
            btn.configure(bg=self.theme["danger"], fg="white", activebackground=self.theme["danger"], activeforeground="white")
        elif primary:
            btn.configure(bg=self.theme["accent"], fg="white", activebackground=self.theme["accent_active"], activeforeground="white")
        else:
            btn.configure(bg=self.theme["button_bg"], fg=self.theme["button_fg"], activebackground=self.theme["button_active"], activeforeground=self.theme["button_fg"])

    def make_panel(self, parent):
        outer = tk.Frame(parent, bg=self.theme["root"])
        panel = tk.Frame(outer, bg=self.theme["panel"], highlightthickness=1, highlightbackground=self.theme["border"])
        panel.pack(fill="both", expand=True)
        return outer, panel

    def bind_canvas_mousewheel(self, canvas, frame):
        def _set_active(_=None):
            self.active_canvas = canvas
        for w in (canvas, frame):
            w.bind("<Enter>", _set_active)
        canvas.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        canvas.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

    def _on_mousewheel(self, event):
        if self.active_canvas is None:
            return
        try:
            self.active_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

    def build_ui(self):
        self.main = tk.Frame(self.root, bg=self.theme["root"])
        self.main.pack(fill="both", expand=True, padx=8, pady=8)
        self.build_titlebar()
        self.build_summary()
        self.build_tabbar()
        self.build_content()

    def build_titlebar(self):
        outer, panel = self.make_panel(self.main)
        outer.pack(fill="x", pady=(0, 8))
        self.title_panel = panel
        panel.bind("<ButtonPress-1>", self.start_drag)
        panel.bind("<B1-Motion>", self.on_drag)
        left = tk.Frame(panel, bg=self.theme["panel"])
        left.pack(side="left", fill="x", expand=True, padx=12, pady=10)
        left.bind("<ButtonPress-1>", self.start_drag)
        left.bind("<B1-Motion>", self.on_drag)
        self.title_label = tk.Label(left, text="桌面待办 Pro", font=("微软雅黑", 18, "bold"), bg=self.theme["panel"], fg=self.theme["text"])
        self.title_label.pack(anchor="w")
        self.title_label.bind("<ButtonPress-1>", self.start_drag)
        self.title_label.bind("<B1-Motion>", self.on_drag)
        self.subtitle_label = tk.Label(left, text="简洁窄版 · 标签页切换 · 全部操作在主界面", font=("微软雅黑", 9), bg=self.theme["panel"], fg=self.theme["subtext"])
        self.subtitle_label.pack(anchor="w", pady=(3, 0))
        self.subtitle_label.bind("<ButtonPress-1>", self.start_drag)
        self.subtitle_label.bind("<B1-Motion>", self.on_drag)
        right = tk.Frame(panel, bg=self.theme["panel"])
        right.pack(side="right", padx=10, pady=10)
        self.theme_btn = SoftButton(right, text="主题", command=self.toggle_theme, width=6)
        self.theme_btn.pack(side="left", padx=(0, 6))
        self.min_btn = SoftButton(right, text="—", command=self.hide_window, width=4)
        self.min_btn.pack(side="left", padx=(0, 6))
        self.close_btn = SoftButton(right, text="×", command=self.on_close, width=4)
        self.close_btn.pack(side="left")

    def build_summary(self):
        outer, panel = self.make_panel(self.main)
        outer.pack(fill="x", pady=(0, 8))
        self.summary_panel = panel
        top = tk.Frame(panel, bg=self.theme["panel"])
        top.pack(fill="x", padx=12, pady=(12, 4))
        self.summary_label = tk.Label(top, text="", font=("微软雅黑", 15, "bold"), bg=self.theme["panel"], fg=self.theme["text"])
        self.summary_label.pack(anchor="w")
        self.date_label = tk.Label(panel, text="", font=("微软雅黑", 10), bg=self.theme["panel"], fg=self.theme["subtext"])
        self.date_label.pack(anchor="w", padx=12, pady=(0, 12))

    def build_tabbar(self):
        outer, panel = self.make_panel(self.main)
        outer.pack(fill="x", pady=(0, 8))
        self.tabbar_panel = panel
        self.top_tabs = {}
        bar = tk.Frame(panel, bg=self.theme["panel"])
        bar.pack(fill="x", padx=10, pady=10)
        for key, text in [("tasks", "任务"), ("calendar", "日历"), ("editor", "编辑"), ("settings", "设置")]:
            btn = tk.Button(bar, text=text, bd=0, relief="flat", cursor="hand2", font=("微软雅黑", 10), padx=14, pady=8, command=lambda k=key: self.switch_main_tab(k))
            btn.pack(side="left", padx=(0, 6))
            self.top_tabs[key] = btn

    def build_content(self):
        outer, panel = self.make_panel(self.main)
        outer.pack(fill="both", expand=True)
        self.content_panel = panel
        self.pages = {}
        for key in ["tasks", "calendar", "editor", "settings"]:
            self.pages[key] = tk.Frame(panel, bg=self.theme["panel"])
        self.build_tasks_page()
        self.build_calendar_page()
        self.build_editor_page()
        self.build_settings_page()
        self.switch_main_tab("tasks")

    def build_tasks_page(self):
        page = self.pages["tasks"]
        hdr = tk.Frame(page, bg=self.theme["panel"]); hdr.pack(fill="x", padx=12, pady=(12, 8))
        self.section_title = tk.Label(hdr, text="", font=("微软雅黑", 14, "bold"), bg=self.theme["panel"], fg=self.theme["text"]); self.section_title.pack(side="left")
        self.today_btn = SoftButton(hdr, text="今天", command=self.go_today, width=8); self.today_btn.pack(side="right")
        filter_bar = tk.Frame(page, bg=self.theme["panel"]); filter_bar.pack(fill="x", padx=12, pady=(0, 8))
        self.filter_tabs = {}
        for key, text in [("todo", "待办"), ("done", "已完成"), ("high", "高优先级"), ("all", "全部")]:
            btn = tk.Button(filter_bar, text=text, bd=0, relief="flat", cursor="hand2", font=("微软雅黑", 10), padx=12, pady=7, command=lambda k=key: self.set_filter(k))
            btn.pack(side="left", padx=(0, 6)); self.filter_tabs[key] = btn
        self.day_header = tk.Label(page, text="", font=("微软雅黑", 12, "bold"), bg=self.theme["panel"], fg=self.theme["text"]); self.day_header.pack(anchor="w", padx=12, pady=(0, 4))
        self.day_summary = tk.Label(page, text="", font=("微软雅黑", 10), bg=self.theme["panel"], fg=self.theme["subtext"]); self.day_summary.pack(anchor="w", padx=12, pady=(0, 8))
        list_wrap = tk.Frame(page, bg=self.theme["panel"]); list_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.task_canvas = tk.Canvas(list_wrap, highlightthickness=0, bd=0)
        self.task_scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.task_canvas.yview)
        self.task_frame = tk.Frame(self.task_canvas)
        self.task_frame.bind("<Configure>", lambda e: self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all")))
        self.task_canvas.bind("<Configure>", lambda e: self.task_canvas.itemconfigure(self.task_canvas_window, width=e.width))
        self.task_canvas_window = self.task_canvas.create_window((0, 0), window=self.task_frame, anchor="nw")
        self.task_canvas.configure(yscrollcommand=self.task_scroll.set)
        self.task_canvas.pack(side="left", fill="both", expand=True)
        self.task_scroll.pack(side="right", fill="y")
        self.bind_canvas_mousewheel(self.task_canvas, self.task_frame)

    def build_calendar_page(self):
        page = self.pages["calendar"]
        hdr = tk.Frame(page, bg=self.theme["panel"]); hdr.pack(fill="x", padx=12, pady=(12, 8))
        self.prev_btn = SoftButton(hdr, text="<", command=self.prev_month, width=4); self.prev_btn.pack(side="left")
        self.calendar_title = tk.Label(hdr, text="", font=("微软雅黑", 14, "bold"), bg=self.theme["panel"], fg=self.theme["text"]); self.calendar_title.pack(side="left", expand=True)
        self.next_btn = SoftButton(hdr, text=">", command=self.next_month, width=4); self.next_btn.pack(side="right")
        self.calendar_tip = tk.Label(page, text="点击日期后，任务页和编辑页都会同步到该日期", bg=self.theme["panel"], fg=self.theme["subtext"], font=("微软雅黑", 10)); self.calendar_tip.pack(anchor="w", padx=12, pady=(0, 8))
        self.calendar_body = tk.Frame(page, bg=self.theme["panel2"], highlightthickness=1, highlightbackground=self.theme["border"]); self.calendar_body.pack(fill="x", padx=12, pady=(0, 10))
        self.calendar_day_title = tk.Label(page, text="", font=("微软雅黑", 13, "bold"), bg=self.theme["panel"], fg=self.theme["text"]); self.calendar_day_title.pack(anchor="w", padx=12, pady=(0, 4))
        self.calendar_day_summary = tk.Label(page, text="", font=("微软雅黑", 10), bg=self.theme["panel"], fg=self.theme["subtext"]); self.calendar_day_summary.pack(anchor="w", padx=12, pady=(0, 8))
        day_wrap = tk.Frame(page, bg=self.theme["panel"]); day_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.day_canvas = tk.Canvas(day_wrap, highlightthickness=0, bd=0)
        self.day_scroll = ttk.Scrollbar(day_wrap, orient="vertical", command=self.day_canvas.yview)
        self.day_frame = tk.Frame(self.day_canvas)
        self.day_frame.bind("<Configure>", lambda e: self.day_canvas.configure(scrollregion=self.day_canvas.bbox("all")))
        self.day_canvas.bind("<Configure>", lambda e: self.day_canvas.itemconfigure(self.day_canvas_window, width=e.width))
        self.day_canvas_window = self.day_canvas.create_window((0, 0), window=self.day_frame, anchor="nw")
        self.day_canvas.configure(yscrollcommand=self.day_scroll.set)
        self.day_canvas.pack(side="left", fill="both", expand=True)
        self.day_scroll.pack(side="right", fill="y")
        self.bind_canvas_mousewheel(self.day_canvas, self.day_frame)
        d = datetime.strptime(self.selected_date, "%Y-%m-%d").date(); self.cal_year = d.year; self.cal_month = d.month

    def build_editor_page(self):
        page = self.pages["editor"]
        tk.Label(page, text="事项编辑区", font=("微软雅黑", 14, "bold"), bg=self.theme["panel"], fg=self.theme["text"]).pack(anchor="w", padx=12, pady=(12, 10))
        block = tk.Frame(page, bg=self.theme["panel"]); block.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        row1 = tk.Frame(block, bg=self.theme["panel"]); row1.pack(fill="x", pady=(0, 8))
        tk.Label(row1, text="标题", width=6, anchor="w", bg=self.theme["panel"], fg=self.theme["subtext"]).pack(side="left")
        self.title_var = tk.StringVar(); self.title_entry = tk.Entry(row1, textvariable=self.title_var, relief="flat", font=("微软雅黑", 11)); self.title_entry.pack(side="left", fill="x", expand=True)
        row2 = tk.Frame(block, bg=self.theme["panel"]); row2.pack(fill="x", pady=(0, 8))
        tk.Label(row2, text="日期", width=6, anchor="w", bg=self.theme["panel"], fg=self.theme["subtext"]).pack(side="left")
        self.date_var = tk.StringVar(value=self.selected_date); self.date_entry = tk.Entry(row2, textvariable=self.date_var, relief="flat", font=("微软雅黑", 11), width=16); self.date_entry.pack(side="left", padx=(0, 8))
        self.pick_selected_btn = SoftButton(row2, text="用当前日期", command=self.use_selected_date, width=10); self.pick_selected_btn.pack(side="left")
        row3 = tk.Frame(block, bg=self.theme["panel"]); row3.pack(fill="x", pady=(0, 8))
        tk.Label(row3, text="优先级", width=6, anchor="w", bg=self.theme["panel"], fg=self.theme["subtext"]).pack(side="left")
        self.priority_var = tk.StringVar(value="中优先级"); self.priority_box = ttk.Combobox(row3, textvariable=self.priority_var, values=["高优先级", "中优先级", "低优先级"], state="readonly", width=14); self.priority_box.pack(side="left")
        row4 = tk.Frame(block, bg=self.theme["panel"]); row4.pack(fill="x", pady=(0, 8))
        tk.Label(row4, text="备注", width=6, anchor="w", bg=self.theme["panel"], fg=self.theme["subtext"]).pack(side="left")
        self.note_var = tk.StringVar(); self.note_entry = tk.Entry(row4, textvariable=self.note_var, relief="flat", font=("微软雅黑", 11)); self.note_entry.pack(side="left", fill="x", expand=True)
        self.editor_tip = tk.Label(block, text="新建事项：填写后点“加入列表”｜编辑事项：先去任务页点“编辑”", bg=self.theme["panel"], fg=self.theme["subtext"], font=("微软雅黑", 10), justify="left", wraplength=400); self.editor_tip.pack(anchor="w", pady=(8, 12))
        btns = tk.Frame(block, bg=self.theme["panel"]); btns.pack(fill="x")
        self.add_btn = SoftButton(btns, text="加入列表", command=self.add_task, width=10); self.add_btn.pack(side="left")
        self.save_btn = SoftButton(btns, text="保存修改", command=self.save_edit, width=10); self.save_btn.pack(side="left", padx=(8, 0))
        self.clear_btn = SoftButton(btns, text="清空编辑区", command=self.clear_editor, width=10); self.clear_btn.pack(side="right")

    def build_settings_page(self):
        page = self.pages["settings"]
        tk.Label(page, text="界面设置", font=("微软雅黑", 14, "bold"), bg=self.theme["panel"], fg=self.theme["text"]).pack(anchor="w", padx=12, pady=(12, 10))
        self.status_var = tk.StringVar(value="准备就绪")
        self.status_label = tk.Label(page, textvariable=self.status_var, bg=self.theme["panel"], fg=self.theme["subtext"], font=("微软雅黑", 10), justify="left", wraplength=400); self.status_label.pack(anchor="w", padx=12, pady=(0, 12))
        self.top_var = tk.BooleanVar(value=self.data["settings"].get("topmost", True))
        self.hide_on_close_var = tk.BooleanVar(value=self.data["settings"].get("hide_to_tray_on_close", True))
        self.auto_start_var = tk.BooleanVar(value=self.data["settings"].get("auto_start", False))
        self.alpha_var = tk.DoubleVar(value=self.data["settings"].get("alpha", 0.97))

        options = tk.Frame(page, bg=self.theme["panel"]); options.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Checkbutton(options, text="置顶", variable=self.top_var, command=self.toggle_topmost, style="Custom.TCheckbutton").pack(anchor="w")
        ttk.Checkbutton(options, text="关闭时隐藏到托盘", variable=self.hide_on_close_var, command=self.toggle_hide_on_close, style="Custom.TCheckbutton").pack(anchor="w", pady=(6, 0))
        ttk.Checkbutton(options, text="开机自启动（可选）", variable=self.auto_start_var, command=self.sync_autostart, style="Custom.TCheckbutton").pack(anchor="w", pady=(6, 0))

        alpha_box = tk.Frame(page, bg=self.theme["panel"]); alpha_box.pack(fill="x", padx=12, pady=(0, 12))
        tk.Label(alpha_box, text="透明度", bg=self.theme["panel"], fg=self.theme["subtext"]).pack(anchor="w")
        self.alpha_scale = tk.Scale(alpha_box, from_=0.60, to=1.0, resolution=0.01, orient="horizontal", length=280, variable=self.alpha_var, highlightthickness=0, bd=0, command=self.change_alpha)
        self.alpha_scale.pack(anchor="w")

        btns = tk.Frame(page, bg=self.theme["panel"]); btns.pack(fill="x", padx=12, pady=(0, 12))
        self.hide_btn = SoftButton(btns, text="隐藏到托盘", command=self.hide_window, width=12); self.hide_btn.pack(side="left")
        self.exit_btn = SoftButton(btns, text="退出程序", command=self.exit_app, width=12); self.exit_btn.pack(side="right")

    def switch_main_tab(self, tab):
        self.current_tab = tab
        for key, frame in self.pages.items():
            frame.pack_forget()
        self.pages[tab].pack(fill="both", expand=True)
        self.update_top_tabs()

    def update_top_tabs(self):
        for key, btn in self.top_tabs.items():
            active = key == self.current_tab
            btn.configure(bg=self.theme["accent"] if active else self.theme["tab_inactive"],
                          fg="white" if active else self.theme["text"],
                          activebackground=self.theme["accent_active"] if active else self.theme["button_active"],
                          activeforeground="white" if active else self.theme["text"])

    def apply_theme(self):
        t = THEMES[self.theme_name]
        self.theme = t

        self.style.configure("Custom.TCheckbutton",
                             background=t["panel"],
                             foreground=t["text"],
                             indicatorcolor=t["panel2"],
                             indicatormargin=4,
                             focuscolor=t["panel"],
                             bordercolor=t["border"])
        self.style.map("Custom.TCheckbutton",
                       background=[("active", t["panel"]), ("selected", t["panel"])],
                       foreground=[("active", t["text"]), ("selected", t["text"])],
                       indicatorcolor=[("selected", t["accent"]), ("!selected", t["panel2"])])

        self.root.configure(bg=t["root"])
        self.main.configure(bg=t["root"])

        for widget in [self.title_panel, self.summary_panel, self.tabbar_panel, self.content_panel]:
            widget.configure(bg=t["panel"], highlightbackground=t["border"])

        self.title_label.configure(bg=t["panel"], fg=t["text"])
        self.subtitle_label.configure(bg=t["panel"], fg=t["subtext"])
        self.summary_label.configure(bg=t["panel"], fg=t["text"])
        self.date_label.configure(bg=t["panel"], fg=t["subtext"])
        self.task_canvas.configure(bg=t["canvas"])
        self.task_frame.configure(bg=t["canvas"])
        self.day_canvas.configure(bg=t["panel"])
        self.day_frame.configure(bg=t["panel"])
        self.title_entry.configure(bg=t["entry"], fg=t["entry_text"], insertbackground=t["entry_text"])
        self.date_entry.configure(bg=t["entry"], fg=t["entry_text"], insertbackground=t["entry_text"])
        self.note_entry.configure(bg=t["entry"], fg=t["entry_text"], insertbackground=t["entry_text"])

        for btn in [self.theme_btn, self.min_btn, self.today_btn, self.prev_btn, self.next_btn, self.pick_selected_btn, self.clear_btn, self.hide_btn]:
            self.style_button(btn)
        self.style_button(self.close_btn, danger=True)
        self.style_button(self.add_btn, primary=True)
        self.style_button(self.save_btn, primary=True)
        self.style_button(self.exit_btn, danger=True)
        self.alpha_scale.configure(bg=t["panel"], fg=t["subtext"], troughcolor=t["tab_inactive"])

        for page in self.pages.values():
            page.configure(bg=t["panel"])

        self.apply_theme_to_children(self.main)
        self.update_top_tabs()
        self.update_filter_tabs()
        self.refresh_all()
        self.data["settings"]["theme"] = self.theme_name
        self.save_data()

    def apply_theme_to_children(self, parent):
        t = self.theme
        for child in parent.winfo_children():
            try:
                cls = child.winfo_class()
                if cls in ("Frame", "Labelframe"):
                    child.configure(bg=child.master.cget("bg") if child.master else t["panel"])
                elif cls == "Label":
                    fg = t["text"]
                    text = child.cget("text")
                    if "提示" in text or "同步" in text or "当前日期" in text or "共 " in text:
                        fg = t["subtext"]
                    child.configure(bg=child.master.cget("bg"), fg=fg)
                elif cls == "Entry":
                    child.configure(bg=t["entry"], fg=t["entry_text"], insertbackground=t["entry_text"])
                elif cls == "Scale":
                    child.configure(bg=child.master.cget("bg"), fg=t["subtext"], troughcolor=t["tab_inactive"])
            except Exception:
                pass
            self.apply_theme_to_children(child)

    def toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self.apply_theme()
        self.status_var.set(f"已切换到{'深色' if self.theme_name == 'dark' else '浅色'}主题")

    def start_drag(self, event):
        self.drag_offset_x = event.x_root - self.root.winfo_x()
        self.drag_offset_y = event.y_root - self.root.winfo_y()

    def on_drag(self, event):
        self.root.geometry(f"+{event.x_root - self.drag_offset_x}+{event.y_root - self.drag_offset_y}")

    def use_selected_date(self):
        self.date_var.set(self.selected_date)
        self.status_var.set("已填入当前日期")

    def change_alpha(self, _=None):
        val = float(self.alpha_var.get())
        self.root.attributes("-alpha", val)
        self.data["settings"]["alpha"] = val
        self.save_data()

    def toggle_topmost(self):
        val = bool(self.top_var.get())
        self.root.attributes("-topmost", val)
        self.data["settings"]["topmost"] = val
        self.save_data()

    def toggle_hide_on_close(self):
        self.data["settings"]["hide_to_tray_on_close"] = bool(self.hide_on_close_var.get())
        self.save_data()

    def tasks_for_date(self, day_str):
        return [t for t in self.data["tasks"] if t.get("date") == day_str]

    def refresh_summary(self):
        all_tasks = self.tasks_for_date(self.selected_date)
        done = sum(1 for t in all_tasks if t.get("done", False))
        high = sum(1 for t in all_tasks if t.get("priority") == "高优先级")
        todo = len(all_tasks) - done
        self.summary_label.configure(text=f"待办 {todo} / 已完成 {done} / 高优先级 {high}")
        self.date_label.configure(text=f"当前日期：{self.selected_date}")

    def set_filter(self, mode):
        self.filter_mode = mode
        self.update_filter_tabs()
        self.refresh_tasks_page()

    def update_filter_tabs(self):
        title_map = {"todo": "待办", "done": "已完成", "high": "高优先级", "all": "全部"}
        self.section_title.configure(text=f"任务列表 · {title_map.get(self.filter_mode, '待办')}")
        for key, btn in self.filter_tabs.items():
            active = key == self.filter_mode
            btn.configure(bg=self.theme["accent"] if active else self.theme["tab_inactive"],
                          fg="white" if active else self.theme["text"],
                          activebackground=self.theme["accent_active"] if active else self.theme["button_active"],
                          activeforeground="white" if active else self.theme["text"])

    def clear_editor(self):
        self.editing_task_id = None
        self.title_var.set("")
        self.date_var.set(self.selected_date)
        self.priority_var.set("中优先级")
        self.note_var.set("")
        self.status_var.set("已清空编辑区")

    def next_id(self):
        ids = [t.get("id", 0) for t in self.data["tasks"]]
        return max(ids, default=0) + 1

    def validate_editor(self):
        title = self.title_var.get().strip()
        day = self.date_var.get().strip()
        if not title:
            self.status_var.set("标题不能为空")
            return None
        try:
            datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            self.status_var.set("日期格式必须是 YYYY-MM-DD")
            return None
        return {"title": title, "date": day, "priority": self.priority_var.get(), "note": self.note_var.get().strip()}

    def add_task(self):
        payload = self.validate_editor()
        if not payload:
            return
        payload["id"] = self.next_id()
        payload["done"] = False
        self.data["tasks"].append(payload)
        self.selected_date = payload["date"]
        self.date_var.set(payload["date"])
        self.save_data()
        self.align_calendar_to_selected()
        self.refresh_all()
        self.switch_main_tab("tasks")
        self.status_var.set("已添加事项")

    def save_edit(self):
        if self.editing_task_id is None:
            self.status_var.set("请先在任务页点击某条事项的编辑")
            return
        payload = self.validate_editor()
        if not payload:
            return
        for task in self.data["tasks"]:
            if task.get("id") == self.editing_task_id:
                task.update(payload)
                self.selected_date = payload["date"]
                break
        self.save_data()
        self.align_calendar_to_selected()
        self.refresh_all()
        self.switch_main_tab("tasks")
        self.status_var.set("已保存修改")

    def load_task_to_editor(self, task):
        self.editing_task_id = task.get("id")
        self.title_var.set(task.get("title", ""))
        self.date_var.set(task.get("date", self.selected_date))
        self.priority_var.set(task.get("priority", "中优先级"))
        self.note_var.set(task.get("note", ""))
        self.switch_main_tab("editor")
        self.status_var.set("已载入编辑区")

    def toggle_done(self, task, var):
        task["done"] = bool(var.get())
        self.save_data()
        self.refresh_all()
        self.status_var.set("已更新完成状态")

    def delete_task(self, task):
        self.data["tasks"] = [t for t in self.data["tasks"] if t.get("id") != task.get("id")]
        if self.editing_task_id == task.get("id"):
            self.clear_editor()
        self.save_data()
        self.refresh_all()
        self.status_var.set("已删除事项")

    def filtered_tasks(self):
        tasks = self.tasks_for_date(self.selected_date)
        if self.filter_mode == "todo":
            tasks = [t for t in tasks if not t.get("done", False)]
        elif self.filter_mode == "done":
            tasks = [t for t in tasks if t.get("done", False)]
        elif self.filter_mode == "high":
            tasks = [t for t in tasks if t.get("priority") == "高优先级"]
        return sorted(tasks, key=lambda t: (PRIORITY_ORDER.get(t.get("priority", "中优先级"), 99), t.get("id", 0)))

    def grouped_filtered_tasks(self):
        tasks = self.filtered_tasks()
        groups = {"高优先级": [], "中优先级": [], "低优先级": []}
        for t in tasks:
            groups.setdefault(t.get("priority", "中优先级"), []).append(t)
        return groups

    def refresh_tasks_page(self):
        for w in self.task_frame.winfo_children():
            w.destroy()
        all_tasks = self.tasks_for_date(self.selected_date)
        done = sum(1 for t in all_tasks if t.get("done", False))
        self.day_header.configure(text=f"当天日程 · {self.selected_date}")
        self.day_summary.configure(text=f"共 {len(all_tasks)} 项，已完成 {done} 项")

        groups = self.grouped_filtered_tasks()
        total = sum(len(v) for v in groups.values())
        if total == 0:
            tk.Label(self.task_frame, text="这个分类下还没有事项", font=("微软雅黑", 12), bg=self.theme["canvas"], fg=self.theme["subtext"]).pack(anchor="center", pady=30)
        else:
            for priority in ["高优先级", "中优先级", "低优先级"]:
                items = groups.get(priority, [])
                if not items:
                    continue
                sec = tk.Frame(self.task_frame, bg=self.theme["canvas"])
                sec.pack(fill="x", padx=10, pady=(8, 4))
                colors = {"高优先级": "#ef4444", "中优先级": "#f59e0b", "低优先级": "#10b981"}
                tk.Label(sec, text=priority, bg=colors[priority], fg="white", font=("微软雅黑", 10, "bold"), padx=10, pady=4).pack(side="left")
                tk.Label(sec, text=f"{len(items)} 项", bg=self.theme["canvas"], fg=self.theme["subtext"], font=("微软雅黑", 10)).pack(side="left", padx=(8, 0))

                for task in items:
                    outer = tk.Frame(self.task_frame, bg=self.theme["canvas"]); outer.pack(fill="x", padx=10, pady=6)
                    card = tk.Frame(outer, bg=self.theme["task_card"], highlightthickness=1, highlightbackground=self.theme["border"]); card.pack(fill="x")
                    top = tk.Frame(card, bg=self.theme["task_card"]); top.pack(fill="x", padx=10, pady=(10, 6))
                    done_var = tk.BooleanVar(value=task.get("done", False))
                    chk = ttk.Checkbutton(top, variable=done_var, command=lambda t=task, v=done_var: self.toggle_done(t, v), style="Custom.TCheckbutton")
                    chk.pack(side="left", padx=(0, 8))
                    title_fg = self.theme["subtext"] if task.get("done", False) else self.theme["text"]
                    title_font = ("微软雅黑", 12, "overstrike") if task.get("done", False) else ("微软雅黑", 12, "bold")
                    tk.Label(top, text=task.get("title", ""), bg=self.theme["task_card"], fg=title_fg, font=title_font).pack(side="left", anchor="w")
                    btns = tk.Frame(top, bg=self.theme["task_card"]); btns.pack(side="right")
                    edit_btn = SoftButton(btns, text="编辑", width=6, command=lambda t=task: self.load_task_to_editor(t)); self.style_button(edit_btn); edit_btn.pack(side="left", padx=(0, 6))
                    del_btn = SoftButton(btns, text="删", width=4, command=lambda t=task: self.delete_task(t)); self.style_button(del_btn, danger=True); del_btn.pack(side="left")
                    meta = tk.Frame(card, bg=self.theme["task_card"]); meta.pack(fill="x", padx=10, pady=(0, 8))
                    tk.Label(meta, text=task.get("priority", "中优先级"), bg=colors.get(task.get("priority"), "#9ca3af"), fg="white", font=("微软雅黑", 9), padx=8, pady=3).pack(side="left")
                    tk.Label(meta, text=task.get("date", ""), bg=self.theme["task_card"], fg=self.theme["subtext"], font=("微软雅黑", 10)).pack(side="left", padx=(10, 0))
                    if task.get("note"):
                        tk.Label(card, text=task["note"], bg=self.theme["task_card"], fg=self.theme["subtext"], font=("微软雅黑", 10), justify="left", wraplength=360).pack(anchor="w", padx=10, pady=(0, 10))

        self.root.after(30, lambda: self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all")))

    def refresh_calendar_page(self):
        self.draw_calendar()
        for w in self.day_frame.winfo_children():
            w.destroy()
        tasks = sorted(self.tasks_for_date(self.selected_date), key=lambda t: (PRIORITY_ORDER.get(t.get("priority", "中优先级"), 99), t.get("id", 0)))
        done = sum(1 for t in tasks if t.get("done", False))
        self.calendar_day_title.configure(text=f"{self.selected_date} 日程")
        self.calendar_day_summary.configure(text=f"共 {len(tasks)} 项，已完成 {done} 项")
        if not tasks:
            tk.Label(self.day_frame, text="这一天没有安排", font=("微软雅黑", 12), bg=self.theme["panel"], fg=self.theme["subtext"]).pack(anchor="center", pady=30)
        else:
            for task in tasks:
                item = tk.Frame(self.day_frame, bg=self.theme["panel2"], highlightthickness=1, highlightbackground=self.theme["border"]); item.pack(fill="x", padx=2, pady=6)
                title = task.get("title", "") + ("（已完成）" if task.get("done", False) else "")
                tk.Label(item, text=title, bg=self.theme["panel2"], fg=self.theme["text"], font=("微软雅黑", 12, "bold")).pack(anchor="w", padx=10, pady=(10, 4))
                tk.Label(item, text=f'{task.get("priority","中优先级")} · {task.get("date","")}', bg=self.theme["panel2"], fg=self.theme["subtext"], font=("微软雅黑", 10)).pack(anchor="w", padx=10, pady=(0, 4))
                if task.get("note"):
                    tk.Label(item, text=task.get("note"), bg=self.theme["panel2"], fg=self.theme["subtext"], font=("微软雅黑", 10), wraplength=360, justify="left").pack(anchor="w", padx=10, pady=(0, 10))
        self.root.after(30, lambda: self.day_canvas.configure(scrollregion=self.day_canvas.bbox("all")))

    def draw_calendar(self):
        for w in self.calendar_body.winfo_children():
            w.destroy()
        self.calendar_body.configure(bg=self.theme["panel2"], highlightbackground=self.theme["border"])
        self.calendar_title.configure(text=f"{self.cal_year}-{self.cal_month:02d}")
        headers = ["一", "二", "三", "四", "五", "六", "日"]
        for c, h in enumerate(headers):
            tk.Label(self.calendar_body, text=h, bg=self.theme["panel2"], fg=self.theme["subtext"], width=4, height=2, font=("微软雅黑", 10)).grid(row=0, column=c, padx=3, pady=3)
        month_weeks = calendar.monthcalendar(self.cal_year, self.cal_month)
        for r, week in enumerate(month_weeks, start=1):
            for c, day in enumerate(week):
                if day == 0:
                    tk.Label(self.calendar_body, text="", bg=self.theme["panel2"], width=4, height=2).grid(row=r, column=c, padx=3, pady=3); continue
                day_str = f"{self.cal_year:04d}-{self.cal_month:02d}-{day:02d}"
                has_task = any(t.get("date") == day_str for t in self.data["tasks"])
                bg = self.theme["calendar_selected"] if day_str == self.selected_date else (self.theme["calendar_has_task"] if has_task else self.theme["panel2"])
                tk.Button(self.calendar_body, text=str(day), width=4, height=2, bd=0, relief="flat", cursor="hand2",
                          bg=bg, fg=self.theme["text"], activebackground=self.theme["calendar_selected"], activeforeground=self.theme["text"],
                          command=lambda d=day_str: self.pick_date(d)).grid(row=r, column=c, padx=3, pady=3)

    def pick_date(self, day_str):
        self.selected_date = day_str
        self.date_var.set(day_str)
        d = datetime.strptime(day_str, "%Y-%m-%d").date()
        self.cal_year = d.year; self.cal_month = d.month
        self.refresh_all()
        self.status_var.set(f"已切换到 {day_str}")

    def align_calendar_to_selected(self):
        d = datetime.strptime(self.selected_date, "%Y-%m-%d").date()
        self.cal_year = d.year; self.cal_month = d.month

    def prev_month(self):
        self.cal_month -= 1
        if self.cal_month == 0:
            self.cal_month = 12; self.cal_year -= 1
        self.draw_calendar()

    def next_month(self):
        self.cal_month += 1
        if self.cal_month == 13:
            self.cal_month = 1; self.cal_year += 1
        self.draw_calendar()

    def go_today(self):
        self.pick_date(date.today().isoformat())

    def refresh_all(self):
        self.refresh_summary()
        self.update_filter_tabs()
        self.refresh_tasks_page()
        self.refresh_calendar_page()

    def hide_window(self):
        self.root.withdraw()
        self.status_var.set("已隐藏到托盘")

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", self.top_var.get())

    def on_close(self):
        if self.hide_on_close_var.get():
            self.hide_window()
        else:
            self.exit_app()

    def exit_app(self):
        self.save_data()
        try:
            if self.tray_enabled and self.tray_icon is not None:
                self.tray_icon.stop()
        except Exception:
            pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = TodoApp(root)
    root.mainloop()
