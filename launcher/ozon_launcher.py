# -*- coding: utf-8 -*-
"""Лаунчер Ozon Builder: кнопка входа с рабочего стола. Только stdlib."""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
from webbrowser import open_new_tab

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = HERE if os.path.isfile(os.path.join(HERE, "ozon_builder.py")) else os.path.join(
    os.path.expanduser("~"), "Desktop", "ozon-builder"
)
CDN_URL = "https://bashkatov-hoz.github.io/avito-cdn/"
LOG = os.path.join(PROJECT, "ozon_launcher.log")

root = tk.Tk()
root.title("Ozon Builder — вход")
root.geometry("420x270")
root.resizable(False, False)
root.configure(bg="#1b1f27")
root.eval("tk::PlaceWindow . center")
ICO = os.path.join(HERE, "ozon_builder.ico")
if os.path.isfile(ICO):
    root.iconbitmap(ICO)

status = tk.StringVar(value="Готово к запуску")

tk.Label(root, text="OZON BUILDER", bg="#1b1f27", fg="#f2f4f8",
         font=("Segoe UI", 18, "bold")).pack(pady=(26, 2))
tk.Label(root, text=PROJECT, bg="#1b1f27", fg="#8e97a8",
         font=("Segoe UI", 9)).pack(pady=(0, 18))


def enter():
    target = os.path.join(PROJECT, "ozon_builder.py")
    if not os.path.isfile(target):
        messagebox.showerror("Ozon Builder", "Не найден файл:\n" + target)
        return
    btn.configure(state="disabled", text="Запускаю…")
    status.set("Запускаю ozon_builder.py…")
    try:
        log = open(LOG, "w", encoding="utf-8")
        proc = subprocess.Popen([sys.executable, target], cwd=PROJECT,
                                stdout=log, stderr=subprocess.STDOUT)
    except OSError as exc:
        messagebox.showerror("Ozon Builder", "Не удалось запустить Python:\n" + str(exc))
        btn.configure(state="normal", text="Войти")
        status.set("Ошибка запуска")
        return
    root.after(1500, lambda: check(proc, log))


def check(proc, log):
    log.close()
    if proc.poll() is not None and proc.returncode != 0:
        with open(LOG, "r", encoding="utf-8", errors="replace") as f:
            tail = f.read()[-1200:]
        messagebox.showerror("Ozon Builder",
                             "Приложение завершилось с ошибкой " + str(proc.returncode)
                             + "\n\n" + tail + "\n\nЛог: " + LOG)
        btn.configure(state="normal", text="Войти")
        status.set("Ошибка — см. ozon_launcher.log")
    else:
        root.destroy()


btn = tk.Button(root, text="Войти", command=enter, bg="#2d7ff9", fg="white",
                activebackground="#1c6be0", activeforeground="white",
                relief="flat", cursor="hand2", font=("Segoe UI", 13, "bold"),
                width=22, pady=11)
btn.pack(pady=(0, 12))

row = tk.Frame(root, bg="#1b1f27")
row.pack()
tk.Button(row, text="Открыть CDN", command=lambda: open_new_tab(CDN_URL),
          bg="#2a303c", fg="#c8d0df", activebackground="#384152",
          activeforeground="white", relief="flat", cursor="hand2",
          font=("Segoe UI", 9)).pack(side="left", padx=(0, 8))
tk.Button(row, text="Папка проекта", command=lambda: os.startfile(PROJECT),
          bg="#2a303c", fg="#c8d0df", activebackground="#384152",
          activeforeground="white", relief="flat", cursor="hand2",
          font=("Segoe UI", 9)).pack(side="left")

tk.Label(root, textvariable=status, bg="#1b1f27", fg="#8e97a8",
         font=("Segoe UI", 9)).pack(side="bottom", pady=14)

root.mainloop()
