import datetime
import platform
import subprocess
import winreg
from tkinter import filedialog, messagebox
import customtkinter as ctk
import psutil

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def get_cpu_name():
    try:
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
        )
        name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
        winreg.CloseKey(key)
        if name and name.strip():
            return name.strip()
    except Exception:
        pass
    return platform.processor() or "Неизвестный процессор"


def get_gpu_name():
    try:
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_VideoController).Name",
        ]
        out = subprocess.check_output(
            cmd, stderr=subprocess.DEVNULL, creationflags=0x08000000
        )
        lines = [line.strip() for line in out.decode("cp866", errors="ignore").splitlines() if line.strip()]
        if lines:
            return ", ".join(lines)
    except Exception:
        pass

    try:
        gpus = []
        base_path = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        base_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_path)
        for i in range(10):
            try:
                sub_name = winreg.EnumKey(base_key, i)
                if sub_name.isdigit():
                    sub_key = winreg.OpenKey(base_key, sub_name)
                    desc, _ = winreg.QueryValueEx(sub_key, "DriverDesc")
                    if desc and desc not in gpus:
                        gpus.append(desc)
                    winreg.CloseKey(sub_key)
            except OSError:
                break
        winreg.CloseKey(base_key)
        if gpus:
            return ", ".join(gpus)
    except Exception:
        pass

    return "Интегрированная / Не определена"


def format_bytes(bytes_val):
    for unit in ["Б", "КБ", "МБ", "ГБ", "ТБ"]:
        if bytes_val < 1024.0:
            return f"{bytes_val:.2f} {unit}"
        bytes_val /= 1024.0
    return f"{bytes_val:.2f} ПБ"


class DiagnosticApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.geometry("760x430")
        self.resizable(False, False)

        self.current_mode = "info"
        self.current_category = "cpu"
        self.current_lang = "RU"
        self.current_theme = "Dark"
        self.last_disk_io = psutil.disk_io_counters()

        self.themes = {
            "Light": {
                "appearance": "Light",
                "bg": "#EAEFF5",
                "card": "#FFFFFF",
                "border": "#C5D1E0",
                "btn": "#D5DFEC",
                "btn_hover": "#C0CFE2",
                "btn_active": "#2B7DE9",
                "text": "#1A202C",
                "text_active": "#FFFFFF",
                "accent": "#2B7DE9",
            },
            "Dark": {
                "appearance": "Dark",
                "bg": "#1E1F22",
                "card": "#2B2D30",
                "border": "#43454A",
                "btn": "#393B40",
                "btn_hover": "#4A4D54",
                "btn_active": "#1F6AA5",
                "text": "#F2F3F5",
                "text_active": "#FFFFFF",
                "accent": "#2CC985",
            },
            "Sea": {
                "appearance": "Dark",
                "bg": "#0F2942",
                "card": "#163B5C",
                "border": "#265C8A",
                "btn": "#1E4E79",
                "btn_hover": "#28659C",
                "btn_active": "#00A896",
                "text": "#E6F4F1",
                "text_active": "#FFFFFF",
                "accent": "#00A896",
            },
        }

        self.texts = {
            "RU": {
                "title": "Диагностическая утилита ПК",
                "settings": "Настройки",
                "report": "Отчёт",
                "load": "Нагрузка",
                "general_top": "Общие сведения",
                "choose": "Выберите:",
                "info_header": "Сведения",
                "load_header": "Нагрузка (в реальном времени)",
                "cpu": "Процессор",
                "ram": "Память",
                "disk": "Диски",
                "general_btn": "Общие сведения",
                "lang_btn": "Язык",
                "theme_btn": "Интерфейс",
                "theme_title": "Выбор интерфейса",
                "lang_title": "Выбор языка интерфейса",
                "light": "Светлый",
                "dark": "Тёмный",
                "sea": "Морской",
                "save": "Сохранить",
                "reset": "Сбросить",
                "report_saved": "Отчёт о диагностике успешно сохранён:\n{}",
                "report_title": "Успех",
            },
            "EN": {
                "title": "PC Diagnostic Utility",
                "settings": "Settings",
                "report": "Report",
                "load": "System Load",
                "general_top": "System Specs",
                "choose": "Select:",
                "info_header": "Hardware Details",
                "load_header": "Real-time Load",
                "cpu": "Processor (CPU)",
                "ram": "Memory (RAM)",
                "disk": "Storage (Disks)",
                "general_btn": "General Info",
                "lang_btn": "Language",
                "theme_btn": "Theme",
                "theme_title": "Select Appearance Theme",
                "lang_title": "Select Interface Language",
                "light": "Light",
                "dark": "Dark",
                "sea": "Sea Breeze",
                "save": "Save",
                "reset": "Reset",
                "report_saved": "Diagnostic report saved successfully:\n{}",
                "report_title": "Success",
            },
        }

        self.cpu_model = get_cpu_name()
        self.gpu_model = get_gpu_name()

        self.build_ui()
        self.apply_language()
        self.apply_theme_colors()
        self.show_info_mode()
        self.update_realtime_loop()

    def t(self, key):
        return self.texts[self.current_lang][key]

    def build_ui(self):
        self.top_bar = ctk.CTkFrame(self, fg_color="transparent")
        self.top_bar.pack(fill="x", padx=10, pady=(10, 5))

        self.btn_settings = ctk.CTkButton(
            self.top_bar,
            text="",
            width=95,
            height=32,
            corner_radius=6,
            font=("Calibri", 13, "bold"),
            command=self.open_settings,
        )
        self.btn_settings.pack(side="left", padx=(0, 6))

        self.btn_report = ctk.CTkButton(
            self.top_bar,
            text="",
            width=85,
            height=32,
            corner_radius=6,
            font=("Calibri", 13, "bold"),
            command=self.save_report,
        )
        self.btn_report.pack(side="left", padx=(0, 15))

        self.btn_load = ctk.CTkButton(
            self.top_bar,
            text="",
            height=32,
            corner_radius=6,
            font=("Calibri", 14, "bold"),
            command=self.show_load_mode,
        )
        self.btn_load.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_general_top = ctk.CTkButton(
            self.top_bar,
            text="",
            height=32,
            corner_radius=6,
            font=("Calibri", 14, "bold"),
            command=self.show_info_mode,
        )
        self.btn_general_top.pack(side="left", fill="x", expand=True)

        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.main_frame.grid_columnconfigure(0, weight=0)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)

        self.lbl_choose = ctk.CTkLabel(
            self.main_frame, text="", font=("Calibri", 18, "bold")
        )
        self.lbl_choose.grid(row=0, column=0, padx=10, pady=6)

        self.lbl_right_header = ctk.CTkLabel(
            self.main_frame, text="", font=("Calibri", 18, "bold")
        )
        self.lbl_right_header.grid(row=0, column=1, padx=10, pady=6)

        self.left_menu = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.left_menu.grid(row=1, column=0, sticky="ns", padx=(0, 10))

        self.btn_cpu = ctk.CTkButton(
            self.left_menu,
            text="",
            width=165,
            height=62,
            corner_radius=10,
            font=("Calibri", 14, "bold"),
            command=self.on_click_cpu,
        )
        self.btn_cpu.pack(pady=(0, 8))

        self.btn_ram = ctk.CTkButton(
            self.left_menu,
            text="",
            width=165,
            height=62,
            corner_radius=10,
            font=("Calibri", 14, "bold"),
            command=self.on_click_ram,
        )
        self.btn_ram.pack(pady=(0, 8))

        self.btn_disk = ctk.CTkButton(
            self.left_menu,
            text="",
            width=165,
            height=62,
            corner_radius=10,
            font=("Calibri", 14, "bold"),
            command=self.on_click_disk,
        )
        self.btn_disk.pack(pady=(0, 8))

        self.btn_general_side = ctk.CTkButton(
            self.left_menu,
            text="",
            width=165,
            height=62,
            corner_radius=10,
            font=("Calibri", 14, "bold"),
            command=self.on_click_general,
        )
        self.btn_general_side.pack()

        self.info_card = ctk.CTkFrame(
            self.main_frame,
            corner_radius=12,
            border_width=1,
        )
        self.info_card.grid(row=1, column=1, sticky="nsew")

        self.textbox_info = ctk.CTkTextbox(
            self.info_card,
            font=("Consolas", 14),
            fg_color="transparent",
            wrap="word",
            activate_scrollbars=True,
        )
        self.textbox_info.pack(fill="both", expand=True, padx=14, pady=14)
        self.textbox_info.configure(state="disabled")

        self.settings_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.settings_frame.grid_columnconfigure(0, weight=0)
        self.settings_frame.grid_columnconfigure(1, weight=1)
        self.settings_frame.grid_rowconfigure(1, weight=1)

        self.lbl_set_choose = ctk.CTkLabel(
            self.settings_frame, text="", font=("Calibri", 18, "bold")
        )
        self.lbl_set_choose.grid(row=0, column=0, padx=15, pady=6)

        self.lbl_set_right = ctk.CTkLabel(
            self.settings_frame, text="", font=("Calibri", 18, "bold")
        )
        self.lbl_set_right.grid(row=0, column=1, padx=15, pady=6)

        left_set = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        left_set.grid(row=1, column=0, sticky="ns", padx=(0, 10))

        self.btn_set_lang = ctk.CTkButton(
            left_set,
            text="",
            width=165,
            height=125,
            corner_radius=12,
            font=("Calibri", 15, "bold"),
            command=self.open_lang_tab,
        )
        self.btn_set_lang.pack(pady=(0, 12))

        self.btn_set_theme = ctk.CTkButton(
            left_set,
            text="",
            width=165,
            height=125,
            corner_radius=12,
            font=("Calibri", 15, "bold"),
            command=self.open_theme_tab,
        )
        self.btn_set_theme.pack()

        self.subframe_theme = ctk.CTkFrame(
            self.settings_frame, fg_color="transparent"
        )
        self.card_theme = ctk.CTkFrame(
            self.subframe_theme,
            corner_radius=15,
            border_width=1,
        )
        self.card_theme.pack(fill="both", expand=True, pady=(0, 10))

        self.var_theme = ctk.StringVar(value="Dark")
        self.radio_light = ctk.CTkRadioButton(
            self.card_theme,
            text="",
            variable=self.var_theme,
            value="Light",
            font=("Calibri", 18),
        )
        self.radio_light.pack(pady=(25, 12))

        self.radio_dark = ctk.CTkRadioButton(
            self.card_theme,
            text="",
            variable=self.var_theme,
            value="Dark",
            font=("Calibri", 18),
        )
        self.radio_dark.pack(pady=12)

        self.radio_sea = ctk.CTkRadioButton(
            self.card_theme,
            text="",
            variable=self.var_theme,
            value="Sea",
            font=("Calibri", 18),
        )
        self.radio_sea.pack(pady=(12, 25))

        btns_theme = ctk.CTkFrame(self.subframe_theme, fg_color="transparent")
        btns_theme.pack(fill="x")
        btns_theme.grid_columnconfigure((0, 1), weight=1)

        self.btn_save_theme = ctk.CTkButton(
            btns_theme,
            text="",
            height=36,
            corner_radius=8,
            font=("Calibri", 14, "bold"),
            command=self.apply_theme,
        )
        self.btn_save_theme.grid(row=0, column=0, padx=(0, 6), sticky="ew")

        self.btn_reset_theme = ctk.CTkButton(
            btns_theme,
            text="",
            height=36,
            corner_radius=8,
            font=("Calibri", 14, "bold"),
            command=self.reset_theme,
        )
        self.btn_reset_theme.grid(row=0, column=1, padx=(6, 0), sticky="ew")

        self.subframe_lang = ctk.CTkFrame(
            self.settings_frame, fg_color="transparent"
        )
        self.card_lang = ctk.CTkFrame(
            self.subframe_lang,
            corner_radius=15,
            border_width=1,
        )
        self.card_lang.pack(fill="both", expand=True, pady=(0, 10))

        self.var_lang = ctk.StringVar(value="RU")
        self.radio_ru = ctk.CTkRadioButton(
            self.card_lang,
            text="Русский (RU)",
            variable=self.var_lang,
            value="RU",
            font=("Calibri", 18),
        )
        self.radio_ru.pack(pady=(45, 15))

        self.radio_en = ctk.CTkRadioButton(
            self.card_lang,
            text="English (EN)",
            variable=self.var_lang,
            value="EN",
            font=("Calibri", 18),
        )
        self.radio_en.pack(pady=(15, 45))

        btns_lang = ctk.CTkFrame(self.subframe_lang, fg_color="transparent")
        btns_lang.pack(fill="x")
        btns_lang.grid_columnconfigure((0, 1), weight=1)

        self.btn_save_lang = ctk.CTkButton(
            btns_lang,
            text="",
            height=36,
            corner_radius=8,
            font=("Calibri", 14, "bold"),
            command=self.save_language,
        )
        self.btn_save_lang.grid(row=0, column=0, padx=(0, 6), sticky="ew")

        self.btn_reset_lang = ctk.CTkButton(
            btns_lang,
            text="",
            height=36,
            corner_radius=8,
            font=("Calibri", 14, "bold"),
            command=self.reset_language,
        )
        self.btn_reset_lang.grid(row=0, column=1, padx=(6, 0), sticky="ew")

    def show_load_mode(self):
        self.switch_main_mode("load")

    def show_info_mode(self):
        self.switch_main_mode("info")

    def on_click_cpu(self):
        self.select_category("cpu")

    def on_click_ram(self):
        self.select_category("ram")

    def on_click_disk(self):
        self.select_category("disk")

    def on_click_general(self):
        self.select_category("general")

    def open_lang_tab(self):
        self.switch_settings_tab("lang")

    def open_theme_tab(self):
        self.switch_settings_tab("theme")

    def switch_main_mode(self, mode):
        self.current_mode = mode
        self.settings_frame.pack_forget()
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        if mode == "load":
            self.btn_general_side.pack_forget()
            if self.current_category == "general":
                self.current_category = "cpu"
            self.lbl_right_header.configure(text=self.t("load_header"))
        else:
            self.btn_general_side.pack()
            self.lbl_right_header.configure(text=self.t("info_header"))

        self.apply_theme_colors()
        self.refresh_display()

    def open_settings(self):
        self.current_mode = "settings"
        self.main_frame.pack_forget()
        self.settings_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.switch_settings_tab("theme")
        self.apply_theme_colors()

    def switch_settings_tab(self, tab):
        self.current_settings_tab = tab
        self.subframe_theme.grid_remove()
        self.subframe_lang.grid_remove()
        if tab == "theme":
            self.lbl_set_right.configure(text=self.t("theme_title"))
            self.subframe_theme.grid(row=1, column=1, sticky="nsew")
        else:
            self.lbl_set_right.configure(text=self.t("lang_title"))
            self.subframe_lang.grid(row=1, column=1, sticky="nsew")
        self.apply_theme_colors()

    def select_category(self, category):
        self.current_category = category
        self.apply_theme_colors()
        self.refresh_display()

    def apply_theme_colors(self):
        pal = self.themes[self.current_theme]
        ctk.set_appearance_mode(pal["appearance"])
        self.configure(fg_color=pal["bg"])

        for card in [self.info_card, self.card_theme, self.card_lang]:
            card.configure(fg_color=pal["card"], border_color=pal["border"])

        self.textbox_info.configure(text_color=pal["text"])

        for lbl in [
            self.lbl_choose,
            self.lbl_right_header,
            self.lbl_set_choose,
            self.lbl_set_right,
        ]:
            lbl.configure(text_color=pal["text"])

        for rb in [
            self.radio_light,
            self.radio_dark,
            self.radio_sea,
            self.radio_ru,
            self.radio_en,
        ]:
            rb.configure(text_color=pal["text"], fg_color=pal["accent"])

        all_buttons = [
            self.btn_settings,
            self.btn_report,
            self.btn_load,
            self.btn_general_top,
            self.btn_cpu,
            self.btn_ram,
            self.btn_disk,
            self.btn_general_side,
            self.btn_set_lang,
            self.btn_set_theme,
            self.btn_save_theme,
            self.btn_reset_theme,
            self.btn_save_lang,
            self.btn_reset_lang,
        ]
        for btn in all_buttons:
            btn.configure(
                fg_color=pal["btn"],
                hover_color=pal["btn_hover"],
                text_color=pal["text"],
            )

        active_buttons = []
        if self.current_mode == "settings":
            active_buttons.append(self.btn_settings)
            if getattr(self, "current_settings_tab", "theme") == "theme":
                active_buttons.append(self.btn_set_theme)
            else:
                active_buttons.append(self.btn_set_lang)
        elif self.current_mode == "load":
            active_buttons.append(self.btn_load)
        elif self.current_mode == "info":
            active_buttons.append(self.btn_general_top)

        if self.current_mode in ("info", "load"):
            mapping = {
                "cpu": self.btn_cpu,
                "ram": self.btn_ram,
                "disk": self.btn_disk,
                "general": self.btn_general_side,
            }
            if self.current_category in mapping:
                active_buttons.append(mapping[self.current_category])

        for btn in active_buttons:
            btn.configure(
                fg_color=pal["btn_active"],
                hover_color=pal["btn_active"],
                text_color=pal["text_active"],
            )

    def get_hardware_text(self):
        ru = self.current_lang == "RU"
        cat = self.current_category

        if self.current_mode == "info":
            if cat == "cpu":
                freq = psutil.cpu_freq()
                max_f = f"{freq.max:.0f} МГц" if freq else "Н/Д"
                return (
                    f"{'Модель процессора' if ru else 'CPU Model'}:\n  {self.cpu_model}\n\n"
                    f"{'Архитектура' if ru else 'Architecture'}: {platform.machine()}\n"
                    f"{'Физических ядер' if ru else 'Physical cores'}: {psutil.cpu_count(logical=False)}\n"
                    f"{'Логических потоков' if ru else 'Logical threads'}: {psutil.cpu_count(logical=True)}\n"
                    f"{'Максимальная частота' if ru else 'Max frequency'}: {max_f}"
                )
            elif cat == "ram":
                vm = psutil.virtual_memory()
                sw = psutil.swap_memory()
                return (
                    f"{'Оперативная память (ОЗУ)' if ru else 'Random Access Memory (RAM)'}:\n"
                    f"  {'Всего установлено' if ru else 'Total installed'}: {format_bytes(vm.total)}\n"
                    f"  {'Доступно сейчас' if ru else 'Available now'}: {format_bytes(vm.available)}\n"
                    f"  {'Используется' if ru else 'In use'}: {format_bytes(vm.used)}\n\n"
                    f"{'Файл подкачки (Swap)' if ru else 'Pagefile / Swap'}:\n"
                    f"  {'Всего' if ru else 'Total'}: {format_bytes(sw.total)}\n"
                    f"  {'Используется' if ru else 'Used'}: {format_bytes(sw.used)}"
                )
            elif cat == "disk":
                lines = [
                    "Логические разделы и накопители:"
                    if ru
                    else "Logical Drives & Storage:",
                    "",
                ]
                for part in psutil.disk_partitions():
                    try:
                        usage = psutil.disk_usage(part.mountpoint)
                        lines.append(
                            f"Диск {part.device} ({part.fstype}): "
                            f"{format_bytes(usage.used)} / {format_bytes(usage.total)} "
                            f"({'свободно' if ru else 'free'}: {format_bytes(usage.free)})"
                        )
                    except PermissionError:
                        continue
                return "\n".join(lines)
            elif cat == "general":
                boot_time = datetime.datetime.fromtimestamp(
                    psutil.boot_time()
                ).strftime("%d.%m.%Y %H:%M:%S")
                return (
                    f"{'Операционная система' if ru else 'Operating System'}: {platform.system()} {platform.release()} (Build {platform.version()})\n"
                    f"{'Имя компьютера' if ru else 'PC Hostname'}: {platform.node()}\n"
                    f"{'Процессор' if ru else 'CPU'}: {self.cpu_model}\n"
                    f"{'Видеокарта' if ru else 'GPU'}: {self.gpu_model}\n"
                    f"{'Оперативная память' if ru else 'RAM'}: {format_bytes(psutil.virtual_memory().total)}\n"
                    f"{'Время запуска системы' if ru else 'System boot time'}: {boot_time}"
                )

        elif self.current_mode == "load":
            if cat == "cpu":
                total_load = psutil.cpu_percent(interval=None)
                per_core = psutil.cpu_percent(interval=None, percpu=True)
                freq = psutil.cpu_freq()
                cur_f = f"{freq.current:.0f} МГц" if freq else "Н/Д"
                cores_str = "\n".join(
                    [
                        f"  {'Ядро' if ru else 'Core'} #{i+1}: {val:.1f}%"
                        for i, val in enumerate(per_core)
                    ]
                )
                return (
                    f"{'Общая загрузка ЦП' if ru else 'Total CPU Load'}: {total_load:.1f}%\n"
                    f"{'Текущая частота' if ru else 'Current frequency'}: {cur_f}\n\n"
                    f"{'Нагрузка по потокам' if ru else 'Load per logical thread'}:\n{cores_str}"
                )
            elif cat == "ram":
                vm = psutil.virtual_memory()
                sw = psutil.swap_memory()
                return (
                    f"{'Загрузка оперативной памяти' if ru else 'RAM Utilization'}: {vm.percent:.1f}%\n"
                    f"  {'Занято' if ru else 'Used'}: {format_bytes(vm.used)} из {format_bytes(vm.total)}\n"
                    f"  {'Свободно' if ru else 'Free'}: {format_bytes(vm.available)}\n\n"
                    f"{'Загрузка файла подкачки' if ru else 'Swap Utilization'}: {sw.percent:.1f}%\n"
                    f"  {'Занято' if ru else 'Used'}: {format_bytes(sw.used)} из {format_bytes(sw.total)}"
                )
            elif cat == "disk":
                now_io = psutil.disk_io_counters()
                read_speed = max(
                    0, now_io.read_bytes - self.last_disk_io.read_bytes
                )
                write_speed = max(
                    0, now_io.write_bytes - self.last_disk_io.write_bytes
                )
                self.last_disk_io = now_io

                lines = [
                    f"{'Активность дисковой подсистемы (в сек.)' if ru else 'Disk I/O Activity (per sec)'}:",
                    f"  {'Скорость чтения' if ru else 'Read speed'}:  {format_bytes(read_speed)}/с",
                    f"  {'Скорость записи' if ru else 'Write speed'}: {format_bytes(write_speed)}/с",
                    "",
                    "Заполненность томов:"
                    if ru
                    else "Partition Space Usage:",
                ]
                for part in psutil.disk_partitions():
                    try:
                        usage = psutil.disk_usage(part.mountpoint)
                        lines.append(
                            f"  {part.device} — {usage.percent:.1f}% ({format_bytes(usage.used)} / {format_bytes(usage.total)})"
                        )
                    except PermissionError:
                        continue
                return "\n".join(lines)

        return ""

    def refresh_display(self):
        if self.current_mode == "settings":
            return
        text = self.get_hardware_text()
        self.textbox_info.configure(state="normal")
        self.textbox_info.delete("1.0", "end")
        self.textbox_info.insert("1.0", text)
        self.textbox_info.configure(state="disabled")

    def update_realtime_loop(self):
        if self.current_mode == "load":
            self.refresh_display()
        self.after(1000, self.update_realtime_loop)

    def apply_theme(self):
        self.current_theme = self.var_theme.get()
        self.apply_theme_colors()

    def reset_theme(self):
        self.var_theme.set("Dark")
        self.apply_theme()

    def save_language(self):
        self.current_lang = self.var_lang.get()
        self.apply_language()

    def reset_language(self):
        self.var_lang.set("RU")
        self.save_language()

    def apply_language(self):
        self.title(self.t("title"))
        self.btn_settings.configure(text=self.t("settings"))
        self.btn_report.configure(text=self.t("report"))
        self.btn_load.configure(text=self.t("load"))
        self.btn_general_top.configure(text=self.t("general_top"))
        self.lbl_choose.configure(text=self.t("choose"))
        self.btn_cpu.configure(text=self.t("cpu"))
        self.btn_ram.configure(text=self.t("ram"))
        self.btn_disk.configure(text=self.t("disk"))
        self.btn_general_side.configure(text=self.t("general_btn"))
        self.lbl_set_choose.configure(text=self.t("choose"))
        self.btn_set_lang.configure(text=self.t("lang_btn"))
        self.btn_set_theme.configure(text=self.t("theme_btn"))
        self.radio_light.configure(text=self.t("light"))
        self.radio_dark.configure(text=self.t("dark"))
        self.radio_sea.configure(text=self.t("sea"))
        self.btn_save_theme.configure(text=self.t("save"))
        self.btn_reset_theme.configure(text=self.t("reset"))
        self.btn_save_lang.configure(text=self.t("save"))
        self.btn_reset_lang.configure(text=self.t("reset"))
        if self.current_mode == "info":
            self.lbl_right_header.configure(text=self.t("info_header"))
        elif self.current_mode == "load":
            self.lbl_right_header.configure(text=self.t("load_header"))
        self.refresh_display()

    def save_report(self):
        now_str = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        default_name = f"PC_Diagnostic_Report_{now_str}.txt"
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not filepath:
            return

        vm = psutil.virtual_memory()
        cpu_total = psutil.cpu_percent(interval=0.2)

        report_lines = [
            "=" * 60,
            f"ОТЧЁТ ДИАГНОСТИЧЕСКОЙ УТИЛИТЫ ПК ({datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')})",
            "=" * 60,
            f"ОС: {platform.system()} {platform.release()} ({platform.machine()})",
            f"Имя ПК: {platform.node()}",
            f"Процессор: {self.cpu_model}",
            f"Ядра / Потоки: {psutil.cpu_count(logical=False)} / {psutil.cpu_count(logical=True)}",
            f"Текущая загрузка ЦП: {cpu_total:.1f}%",
            f"Видеокарта: {self.gpu_model}",
            "-" * 60,
            f"Оперативная память (RAM): {format_bytes(vm.used)} / {format_bytes(vm.total)} ({vm.percent:.1f}%)",
            "-" * 60,
            "НАКОПИТЕЛИ И РАЗДЕЛЫ:",
        ]
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                report_lines.append(
                    f"  Диск {part.device} ({part.fstype}): занято {format_bytes(usage.used)} из {format_bytes(usage.total)} ({usage.percent:.1f}%)"
                )
            except PermissionError:
                continue
        report_lines.append("=" * 60)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(report_lines))

        messagebox.showinfo(
            self.t("report_title"), self.t("report_saved").format(filepath)
        )


if __name__ == "__main__":
    app = DiagnosticApp()
    app.mainloop()
