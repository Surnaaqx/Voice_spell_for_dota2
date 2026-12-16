"""Окно настройки героев и комбо.  Запуск: python gui.py"""
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import config

COMMON = "Общие"
COMMON_ROW = "common:"  # метка строки, взятой из общих
# фон, поле, текст, кнопка, выделение
THEMES = {"Светлая": ("#f0f0f0", "#ffffff", "#000000", "#e1e1e1", "#3874c8"),
          "Тёмная": ("#1e1e1e", "#2b2b2b", "#e8e8e8", "#3a3a3a", "#4a6a95")}


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = config.load()
        self.hero = None      # None = общие клавиши
        self.selected = None  # действие выбранной строки
        self.process = None
        self.output = queue.Queue()  # строки из voice_dota.py
        root.title("Dota 2: голосовое управление")
        root.geometry("860x720")
        root.protocol("WM_DELETE_WINDOW", self.close)

        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True)
        main = ttk.Frame(tabs)
        settings = ttk.Frame(tabs, padding=16)
        tabs.add(main, text="Персонажи")
        tabs.add(settings, text="Настройки")
        self.build_settings(settings)

        left = ttk.Frame(main, padding=8)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Персонаж (введите имя):").pack(anchor="w")
        self.search = tk.StringVar()
        entry = ttk.Entry(left, textvariable=self.search)
        entry.pack(fill="x")
        entry.bind("<Return>", lambda e: self.open_typed())
        self.search.trace_add("write", lambda *a: self.fill_heroes())
        self.heroes = tk.Listbox(left, exportselection=False, width=24)
        self.heroes.pack(fill="y", expand=True, pady=4)
        self.heroes.bind("<<ListboxSelect>>", self.pick_hero)
        for text, command in [("Открыть / создать", self.open_typed),
                              ("Удалить", self.delete_hero),
                              ("Сделать активным", self.activate),
                              ("▶ Запустить / перезапустить", self.start),
                              ("■ Остановить", self.stop)]:
            ttk.Button(left, text=text, command=command).pack(fill="x", pady=1)

        right = ttk.Frame(main, padding=8)
        right.pack(side="left", fill="both", expand=True)
        self.title = ttk.Label(right, font=("", 13, "bold"))
        self.title.pack(anchor="w")
        names_row = ttk.Frame(right)
        names_row.pack(fill="x", pady=4)
        ttk.Label(names_row, text="Имя голосом:").pack(side="left")
        self.names = ttk.Entry(names_row)
        self.names.pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(names_row, text="Сохранить имя", command=self.save_names).pack(side="left")

        self.skills = tk.BooleanVar()
        self.skills_box = ttk.Checkbutton(right, text="Брать общие бинды на скиллы",
                                          variable=self.skills, command=self.toggle_skills)
        self.skills_box.pack(anchor="w")

        self.table = ttk.Treeview(right, columns=("phrases", "action"), show="headings",
                                  selectmode="browse", height=10)
        self.table.heading("phrases", text="Что говорить")
        self.table.heading("action", text="Клавиши / комбо")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.pick_row)

        form = ttk.Frame(right)
        form.pack(fill="x", pady=6)
        form.columnconfigure(1, weight=1)
        ttk.Label(form, text="Фразы (через запятую):").grid(row=0, column=0, sticky="w")
        self.phrases = ttk.Entry(form)
        self.phrases.grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Label(form, text="Клавиши / комбо:").grid(row=1, column=0, sticky="w")
        self.action = ttk.Entry(form)
        self.action.grid(row=1, column=1, sticky="ew", padx=4, pady=2)
        ttk.Label(form, text="Пример: w w q r 0.5s f   (0.5s = пауза)").grid(
            row=2, column=1, sticky="w", padx=4)

        buttons = ttk.Frame(right)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Новая строка", command=self.clear_form).pack(side="left")
        ttk.Button(buttons, text="Сохранить строку", command=self.save_row).pack(side="left", padx=4)
        ttk.Button(buttons, text="Удалить строку", command=self.delete_row).pack(side="left")

        self.status = ttk.Label(right)
        self.status.pack(anchor="w", pady=(6, 0))
        self.log = tk.Text(right, height=8, wrap="word", state="disabled")
        self.log.pack(fill="x")
        self.apply_theme()
        self.read_output()
        self.fill_heroes()
        active = self.cfg["active"]
        self.show(None if active == "default" else active)

    def build_settings(self, frame):
        ttk.Label(frame, text="Задержки (в секундах)", font=("", 13, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.delays = {}
        labels = {"combo_gap": "Между клавишами в комбо (сферы)",
                  "cast_gap": "Перед применением (последняя клавиша комбо)",
                  "cast_delay": "Между командами в очереди"}
        for row, (key, text) in enumerate(labels.items(), start=1):
            ttk.Label(frame, text=text).grid(row=row, column=0, sticky="w", pady=4)
            var = tk.StringVar(value=str(self.cfg.get(key, config.DELAYS[key])))
            ttk.Spinbox(frame, textvariable=var, from_=0, to=5, increment=0.05, width=8).grid(
                row=row, column=1, sticky="w", padx=12)
            self.delays[key] = var
        ttk.Button(frame, text="Сохранить задержки", command=self.save_delays).grid(
            row=4, column=0, sticky="w", pady=8)
        self.delay_status = ttk.Label(frame)
        self.delay_status.grid(row=5, column=0, columnspan=2, sticky="w")

        ttk.Label(frame, text="Цвет", font=("", 13, "bold")).grid(
            row=6, column=0, sticky="w", pady=(24, 8))
        theme = self.cfg.get("theme")
        self.theme = tk.StringVar(value=theme if theme in THEMES else "Светлая")
        box = ttk.Combobox(frame, textvariable=self.theme, values=list(THEMES), state="readonly")
        box.grid(row=7, column=0, sticky="w")
        box.bind("<<ComboboxSelected>>", self.change_theme)

    def save_delays(self):
        try:
            values = {k: float(v.get().replace(",", ".")) for k, v in self.delays.items()}
            if not all(0 <= v <= 5 for v in values.values()):
                raise ValueError
        except ValueError:
            self.delay_status.config(text="Введите числа от 0 до 5")
            return
        self.cfg.update(values)
        config.save(self.cfg)
        if self.process and self.process.poll() is None:
            self.start()  # чтобы новые задержки сразу заработали
        self.delay_status.config(text="Сохранено")

    def bindings(self):
        return self.cfg["default"] if self.hero is None else self.cfg["heroes"][self.hero]["bindings"]

    def fill_heroes(self):
        typed = self.search.get().strip().lower()
        self.heroes.delete(0, "end")
        self.heroes.insert("end", COMMON)
        for name in sorted(self.cfg["heroes"]):
            if typed in name:
                self.heroes.insert("end", name)

    def pick_hero(self, event):
        if self.heroes.curselection():
            name = self.heroes.get(self.heroes.curselection()[0])
            self.show(None if name == COMMON else name)

    def open_typed(self):
        name = self.search.get().strip().lower()
        if not name or name in ("default", COMMON.lower()):
            return
        if name not in self.cfg["heroes"]:
            self.cfg["heroes"][name] = {"names": [name], "bindings": {}, "skills": False}
            self.save(f"Создан: {name}")
        self.search.set("")
        self.show(name)

    def show(self, hero):
        self.hero = hero
        self.title.config(text=hero or COMMON)
        self.names.config(state="normal")
        self.names.delete(0, "end")
        if hero:
            self.names.insert(0, ", ".join(self.cfg["heroes"][hero]["names"]))
        else:
            self.names.config(state="disabled")
        self.skills.set(self.cfg["heroes"][hero].get("skills", True) if hero else True)
        self.skills_box.config(state="normal" if hero else "disabled")
        self.fill_table()

    def toggle_skills(self):
        self.cfg["heroes"][self.hero]["skills"] = self.skills.get()
        self.save("Сохранено")
        self.fill_table()

    def fill_table(self):
        self.table.delete(*self.table.get_children())
        for action, phrases in self.bindings().items():
            self.table.insert("", "end", iid=action, values=(", ".join(phrases), action))
        if self.hero:
            for action, phrases in config.inherited(self.cfg, self.hero).items():
                self.table.insert("", "end", iid=COMMON_ROW + action, tags=("common",),
                                  values=(", ".join(phrases), action + "   (общая)"))
        self.clear_form()

    def clear_form(self):
        self.selected = None
        self.table.selection_set(())
        self.phrases.delete(0, "end")
        self.action.delete(0, "end")

    def pick_row(self, event):
        if not self.table.selection():
            return
        row = self.table.selection()[0]
        common = row.startswith(COMMON_ROW)
        action = row.removeprefix(COMMON_ROW)
        rows = config.inherited(self.cfg, self.hero) if common else self.bindings()
        # изменение общей строки создаёт свою строку героя, общая не меняется
        self.selected = None if common else action
        self.phrases.delete(0, "end")
        self.phrases.insert(0, ", ".join(rows[action]))
        self.action.delete(0, "end")
        self.action.insert(0, action)

    def save_row(self):
        try:
            config.set_binding(self.bindings(), self.phrases.get().split(","),
                               self.action.get(), self.selected)
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return
        self.save("Строка сохранена")
        self.fill_table()

    def delete_row(self):
        if not self.selected and self.table.selection():
            self.status.config(text="Общую строку можно удалить только в «Общие»")
        elif self.selected:
            config.remove_action(self.bindings(), self.selected)
            self.save("Строка удалена")
            self.fill_table()

    def save_names(self):
        if not self.hero:
            return
        names = [config.norm(n) for n in self.names.get().split(",") if n.strip()]
        self.cfg["heroes"][self.hero]["names"] = names or [self.hero]
        self.save("Имя сохранено")

    def delete_hero(self):
        if self.hero and messagebox.askyesno("Удалить", f"Удалить {self.hero}?"):
            del self.cfg["heroes"][self.hero]
            if self.cfg["active"] == self.hero:
                self.cfg["active"] = "default"
            self.save("Персонаж удалён")
            self.fill_heroes()
            self.show(None)

    def activate(self):
        self.cfg["active"] = self.hero or "default"
        self.save(f"Активный: {self.hero or COMMON}")

    def save(self, message):
        config.save(self.cfg)
        self.fill_heroes()
        running = self.process and self.process.poll() is None
        self.status.config(text=message + (". Нажмите «перезапустить»" if running else ""))

    def change_theme(self, event=None):
        self.cfg["theme"] = self.theme.get()
        config.save(self.cfg)
        self.apply_theme()

    def apply_theme(self):
        bg, field, fg, button, accent = THEMES[self.theme.get()]
        style = ttk.Style(self.root)
        style.theme_use("clam")  # эту тему можно перекрашивать
        style.configure(".", background=bg, foreground=fg, fieldbackground=field,
                        bordercolor=button, lightcolor=button, darkcolor=button,
                        insertcolor=fg)
        style.configure("TButton", background=button)
        style.map("TCheckbutton", background=[("active", bg)])
        style.configure("TCheckbutton", indicatorbackground=field, indicatorforeground=fg)
        style.map("TButton", background=[("active", accent)], foreground=[("active", "#ffffff")])
        style.configure("Treeview", background=field, fieldbackground=field, foreground=fg)
        style.map("Treeview", background=[("selected", accent)], foreground=[("selected", "#ffffff")])
        style.configure("Treeview.Heading", background=button, foreground=fg)
        style.map("Treeview.Heading", background=[("active", button)])
        style.configure("TNotebook.Tab", background=button, padding=(12, 4))
        style.map("TNotebook.Tab", background=[("selected", bg)])
        style.configure("TSpinbox", arrowcolor=fg, background=button)
        style.map("TCombobox", fieldbackground=[("readonly", field)],
                  foreground=[("readonly", fg)])
        style.configure("TCombobox", arrowcolor=fg, background=button)
        style.map("TEntry", fieldbackground=[("disabled", bg)])
        self.root.configure(background=bg)
        # обычные tk-виджеты стилями ttk не красятся
        self.heroes.configure(background=field, foreground=fg, selectbackground=accent,
                              selectforeground="#ffffff", highlightthickness=0)
        self.table.tag_configure("common", foreground="#888888")
        self.log.configure(background=field, foreground=fg, highlightthickness=0)
        self.root.option_add("*TCombobox*Listbox.background", field)
        self.root.option_add("*TCombobox*Listbox.foreground", fg)

    def write_log(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text)
        self.log.delete("1.0", "end-200l")
        self.log.see("end")
        self.log.config(state="disabled")

    def read_output(self):
        while not self.output.empty():
            process, line = self.output.get()
            if process is not self.process:
                continue  # остатки от предыдущего запуска
            if line is None:
                code = process.wait()
                self.status.config(text=f"Голос остановился (код {code}). Смотрите сообщения ниже")
            else:
                self.write_log(line)
        self.root.after(100, self.read_output)

    def forward(self, process):
        for line in process.stdout:
            self.output.put((process, line))
        self.output.put((process, None))

    def start(self):
        self.stop()
        script = Path(__file__).with_name("voice_dota.py")
        python = sys.executable.replace("pythonw.exe", "python.exe")
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.write_log("Запуск...\n")
        try:
            self.process = subprocess.Popen(
                [python, "-u", str(script), self.hero or "default"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                encoding="utf-8", errors="replace",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            self.write_log(f"Не удалось запустить: {e}\n")
            return
        threading.Thread(target=self.forward, args=(self.process,), daemon=True).start()
        self.status.config(text=f"Запущено: {self.hero or COMMON}")

    def stop(self):
        if self.process and self.process.poll() is None:
            process, self.process = self.process, None
            if sys.platform == "win32":  # закрываем вместе с дочерними процессами
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                process.terminate()
            process.wait()
            self.status.config(text="Остановлено")

    def close(self):
        self.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()