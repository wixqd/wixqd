# -*- coding: utf-8 -*-
"""
Систематизация верстаков — настольное приложение (Tkinter).

Роли:
  * Преподаватель / Контролирующий — управляет столами, предметами, пользователями, логами.
  * Обучающийся / Работник         — после авторизации только выбирает стол и работает с ним.

В будущем модуль esp32_client подключится к контроллерам по Wi-Fi; сейчас статус
и наличие предметов моделируются в интерфейсе (точки расширения помечены в db.py).
"""
import os
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db  # noqa: E402

APP_TITLE = "Систематизация верстаков"
VERSION = "1.0"

C_BG = "#1e2430"        # фон
C_PANEL = "#273043"     # панели
C_CARD = "#31405c"      # карточки
C_ACCENT = "#4f9cf9"    # акцент
C_TEXT = "#e8ecf4"
C_MUTED = "#93a0b8"
C_OK = "#3ddc84"
C_WARN = "#ffb020"
C_ERR = "#ff5c5c"

ITEM_COLORS = [
    ("Красный", "#e74c3c"),
    ("Оранжевый", "#e67e22"),
    ("Жёлтый", "#f1c40f"),
    ("Зелёный", "#2ecc71"),
    ("Голубой", "#3498db"),
    ("Синий", "#2c3e91"),
    ("Фиолетовый", "#9b59b6"),
    ("Серый", "#95a5a6"),
]

SHAPES = [("Прямоугольник", "rect"), ("Круг", "circle"), ("L-образный", "lshape")]


def resource_path(rel):
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("%s v%s" % (APP_TITLE, VERSION))
        self.geometry("1100x720")
        self.minsize(900, 600)
        self.configure(bg=C_BG)
        try:
            icon = resource_path(os.path.join("assets", "app.ico"))
            if os.path.exists(icon):
                self.iconbitmap(icon)
        except Exception:
            pass

        self.f_big = tkfont.Font(family="Segoe UI", size=18, weight="bold")
        self.f_h = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        self.f = tkfont.Font(family="Segoe UI", size=11)
        self.f_small = tkfont.Font(family="Segoe UI", size=9)
        self.f_mono = tkfont.Font(family="Consolas", size=10)

        self.user = None          # текущий пользователь (dict)
        self.session_id = None    # активная сессия обучающегося
        self.current_table = None # выбранный стол (dict)

        db.init_db()
        self._build_style()
        self.show_login()

    def _build_style(self):
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TNotebook", background=C_BG, borderwidth=0)
        st.configure("TNotebook.Tab", background=C_PANEL, foreground=C_TEXT,
                    padding=(14, 7), font=self.f)
        st.map("TNotebook.Tab", background=[("selected", C_ACCENT)],
               foreground=[("selected", "#ffffff")])
        st.configure("Treeview", background=C_PANEL, fieldbackground=C_PANEL,
                     foreground=C_TEXT, rowheight=26, borderwidth=0, font=self.f)
        st.configure("Treeview.Heading", background=C_CARD, foreground=C_TEXT,
                     font=self.f_h, borderwidth=0)
        st.map("Treeview", background=[("selected", C_ACCENT)])
        st.configure("Vertical.TScrollbar", background=C_CARD, troughcolor=C_BG,
                     arrowcolor=C_TEXT)
        st.configure("Horizontal.TScrollbar", background=C_CARD, troughcolor=C_BG,
                     arrowcolor=C_TEXT)

    # ---------- виджеты-хелперы ----------
    def btn(self, parent, text, cmd, bg=C_ACCENT, fg="#ffffff", width=None):
        b = tk.Label(parent, text=text, bg=bg, fg=fg, font=self.f_h, padx=14, pady=7,
                     cursor="hand2")
        b.bind("<Button-1>", lambda e: cmd())
        b.bind("<Enter>", lambda e: b.configure(bg=self._lighten(bg)))
        b.bind("<Leave>", lambda e: b.configure(bg=bg))
        if width:
            b.configure(width=width)
        return b

    @staticmethod
    def _lighten(hexcolor):
        hexcolor = hexcolor.lstrip("#")
        r, g, b = (int(hexcolor[i:i + 2], 16) for i in (0, 2, 4))
        return "#%02x%02x%02x" % (min(255, r + 25), min(255, g + 25), min(255, b + 25))

    def entry(self, parent, show=None, width=30):
        e = tk.Entry(parent, bg=C_PANEL, fg=C_TEXT, insertbackground=C_TEXT,
                     relief="flat", font=self.f, show=show or "", width=width)
        return e

    def label(self, parent, text, color=C_MUTED, font=None):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                        font=font or self.f, anchor="w", justify="left")

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    # ================= ЭКРАН ВХОДА =================
    def show_login(self):
        self.user = None
        self.session_id = None
        self.current_table = None
        self.clear()

        wrap = tk.Frame(self, bg=C_BG)
        wrap.place(relx=0.5, rely=0.5, anchor="center")

        card = tk.Frame(wrap, bg=C_PANEL, bd=0, highlightthickness=1,
                        highlightbackground=C_CARD)
        card.pack(padx=40, pady=40, ipadx=40, ipady=30)

        tk.Label(card, text="🛠 " + APP_TITLE, bg=C_PANEL, fg=C_TEXT,
                 font=self.f_big).pack(pady=(0, 4))
        tk.Label(card, text="Учётная запись", bg=C_PANEL, fg=C_MUTED,
                 font=self.f).pack(pady=(0, 18))

        tk.Label(card, text="Логин", bg=C_PANEL, fg=C_MUTED, font=self.f_small).pack(anchor="w")
        self.e_user = self.entry(card, width=34)
        self.e_user.pack(pady=(2, 12), ipady=5)

        tk.Label(card, text="Пароль", bg=C_PANEL, fg=C_MUTED, font=self.f_small).pack(anchor="w")
        self.e_pwd = self.entry(card, show="•", width=34)
        self.e_pwd.pack(pady=(2, 6), ipady=5)

        self.var_show = tk.BooleanVar(value=False)
        chk = tk.Checkbutton(card, text="показывать пароль", variable=self.var_show,
                             command=lambda: self.e_pwd.configure(show="" if self.var_show.get() else "•"),
                             bg=C_PANEL, fg=C_MUTED, selectcolor=C_BG, activebackground=C_PANEL,
                             activeforeground=C_TEXT, font=self.f_small)
        chk.pack(anchor="w", pady=(0, 14))

        self.btn(card, "ВОЙТИ", self.do_login, bg=C_ACCENT, width=30).pack(pady=(0, 10))
        self.btn(card, "Гостевой вход (обучающийся demo)", self.guest_login,
                 bg=C_CARD, width=30).pack()

        tk.Label(card, text="Демо-доступ:  admin / admin123  (преподаватель)\n"
                            "student / student123  (обучающийся)",
                 bg=C_PANEL, fg=C_MUTED, font=self.f_small, justify="left").pack(pady=(18, 0))

        self.e_user.insert(0, "admin")
        self.e_pwd.focus_set()
        self.bind("<Return>", lambda e: self.do_login())

    def guest_login(self):
        u = db.authenticate("student", "student123")
        if u:
            self.enter_app(u)
        else:
            messagebox.showerror("Ошибка", "Демо-аккаунт student недоступен")

    def do_login(self):
        username = self.e_user.get().strip()
        password = self.e_pwd.get()
        if not username or not password:
            messagebox.showwarning("Вход", "Введите логин и пароль")
            return
        u = db.authenticate(username, password)
        if not u:
            messagebox.showerror("Ошибка входа", "Неверный логин или пароль.\nДействие занесено в лог.")
            return
        db.log("Успешный вход (%s)" % db.ROLE_NAMES.get(u["role"], u["role"]), username=username)
        self.unbind("<Return>")
        self.enter_app(u)

    # ================= КАРКАС ПОСЛЕ ВХОДА =================
    def enter_app(self, user):
        self.user = user
        self.clear()

        top = tk.Frame(self, bg=C_PANEL, height=56)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(top, text="🛠 " + APP_TITLE, bg=C_PANEL, fg=C_TEXT,
                 font=self.f_h).pack(side="left", padx=16)
        role_color = C_WARN if user["role"] == db.ROLE_TEACHER else C_OK
        tk.Label(top, text="%s   [%s]" % (user["full_name"] or user["username"],
                                          db.ROLE_NAMES.get(user["role"], "")),
                 bg=C_PANEL, fg=role_color, font=self.f).pack(side="left", padx=8)
        self.btn(top, "Выйти", self.logout, bg=C_ERR, fg="#fff").pack(side="right", padx=12, pady=10)

        self.body = tk.Frame(self, bg=C_BG)
        self.body.pack(fill="both", expand=True)

        if user["role"] == db.ROLE_TEACHER:
            self.build_teacher_ui()
        else:
            self.build_student_ui()

    def logout(self):
        if self.session_id:
            db.finish_session(self.session_id)
            self.session_id = None
        db.log("Выход из учётной записи", username=self.user["username"])
        self.show_login()

    def set_status(self, text, color=C_MUTED):
        """Строка состояния внизу."""
        if hasattr(self, "statusbar"):
            self.statusbar.config(text=text, fg=color)

    def ensure_statusbar(self):
        if not hasattr(self, "statusbar") or not self.statusbar.winfo_exists():
            self.statusbar = tk.Label(self, text="", bg=C_PANEL, fg=C_MUTED,
                                      font=self.f_small, anchor="w", padx=12, height=2)
            self.statusbar.pack(fill="x", side="bottom")

    # ================= ИНТЕРФЕЙС ПРЕПОДАВАТЕЛЯ =================
    def build_teacher_ui(self):
        self.ensure_statusbar()
        nb = ttk.Notebook(self.body)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_tables = tk.Frame(nb, bg=C_BG)
        self.tab_users = tk.Frame(nb, bg=C_BG)
        self.tab_logs = tk.Frame(nb, bg=C_BG)
        self.tab_sessions = tk.Frame(nb, bg=C_BG)
        nb.add(self.tab_tables, text="  Столы и индикация  ")
        nb.add(self.tab_users, text="  Пользователи  ")
        nb.add(self.tab_logs, text="  Логи  ")
        nb.add(self.tab_sessions, text="  Сессии  ")

        self.build_tables_tab()
        self.build_users_tab()
        self.build_logs_tab()
        self.build_sessions_tab()
        self.set_status("Авторизован как преподаватель. Логи пишутся в data/app.log и БД.", C_OK)

    # ---------- вкладка «Столы» ----------
    def build_tables_tab(self):
        f = self.tab_tables
        left = tk.Frame(f, bg=C_BG, width=320)
        left.pack(side="left", fill="y", padx=(6, 10), pady=6)
        left.pack_propagate(False)

        right = tk.Frame(f, bg=C_BG)
        right.pack(side="left", fill="both", expand=True, pady=6)

        tk.Label(left, text="Верстаки:", bg=C_BG, fg=C_TEXT, font=self.f_h).pack(anchor="w", pady=(4, 6))
        self.lst_tables = tk.Listbox(left, bg=C_PANEL, fg=C_TEXT, relief="flat",
                                     font=self.f, activestyle="none", selectbackground=C_ACCENT,
                                     highlightthickness=1, highlightbackground=C_CARD)
        self.lst_tables.pack(fill="both", expand=True)
        self.lst_tables.bind("<<ListboxSelect>>", self.on_table_selected)

        row = tk.Frame(left, bg=C_BG)
        row.pack(fill="x", pady=8)
        self.btn(row, "+ Добавить стол", self.add_table_dialog, bg=C_OK, fg="#06371c").pack(side="left")
        self.btn(row, "Удалить", self.delete_table, bg=C_ERR).pack(side="right")

        row2 = tk.Frame(left, bg=C_BG)
        row2.pack(fill="x", pady=(0, 8))
        self.btn(row2, "✎ Изменить", self.edit_table_dialog, bg=C_CARD).pack(side="left")
        self.btn(row2, "⟳ ESP32 on/off", self.toggle_online, bg=C_CARD).pack(side="right")

        self.tbl_detail = tk.Frame(right, bg=C_BG)
        self.tbl_detail.pack(fill="both", expand=True)
        self.refresh_tables()
        self.refresh_table_detail()

    def refresh_tables(self):
        self.tables = db.list_tables()
        lb = self.lst_tables
        lb.delete(0, "end")
        for t in self.tables:
            mark = "●" if t["online"] else "○"
            n_missing = sum(1 for i in t["items"] if not i["present"])
            txt = "%s %s   [%d предм." % (mark, t["name"], len(t["items"]))
            txt += ", ✗%d]" % n_missing if n_missing else "]"
            lb.insert("end", txt)
            lb.itemconfig("end", fg=C_TEXT if not n_missing else C_WARN)

    def selected_table(self):
        sel = self.lst_tables.curselection()
        if not sel:
            return None
        return self.tables[sel[0]]

    def on_table_selected(self, event=None):
        self.refresh_table_detail()

    def refresh_table_detail(self):
        for w in self.tbl_detail.winfo_children():
            w.destroy()
        t = self.selected_table()
        if not t:
            tk.Label(self.tbl_detail, text="Выберите стол слева,\nили добавьте новый.",
                     bg=C_BG, fg=C_MUTED, font=self.f_h, justify="left").pack(pady=60)
            return

        head = tk.Frame(self.tbl_detail, bg=C_BG)
        head.pack(fill="x", pady=(0, 6))
        status_txt = "ESP32: on-line" if t["online"] else "ESP32: off-line (имитация)"
        status_col = C_OK if t["online"] else C_ERR
        tk.Label(head, text=t["name"], bg=C_BG, fg=C_TEXT, font=self.f_big).pack(side="left")
        tk.Label(head, text=status_txt, bg=C_BG, fg=status_col, font=self.f).pack(side="right")
        info = "IP: %s" % (t["esp_ip"] or "не задан")
        if t["description"]:
            info += "   |   " + t["description"]
        tk.Label(head, text=info, bg=C_BG, fg=C_MUTED, font=self.f_small).pack(side="right", padx=12)

        # полотно стола с индикацией
        canvas_frame = tk.Frame(self.tbl_detail, bg=C_CARD, highlightthickness=1,
                                highlightbackground=C_PANEL)
        canvas_frame.pack(fill="both", expand=True)
        cv = tk.Canvas(canvas_frame, bg="#3a2c22", highlightthickness=0)  # «дерево» верстака
        cv.pack(fill="both", expand=True, padx=8, pady=8)
        self.table_canvas = cv
        canvas_frame.bind("<Configure>", lambda e: self.draw_table_items(cv, t, e.width, e.height))
        cv.bind("<Configure>", lambda e: self.draw_table_items(cv, t, e.width, e.height))

        foot = tk.Frame(self.tbl_detail, bg=C_BG)
        foot.pack(fill="x", pady=8)
        self.btn(foot, "+ Предмет на стол", lambda: self.add_item_dialog(t), bg=C_OK,
                 fg="#06371c").pack(side="left")
        self.btn(foot, "Сбросить индикацию", lambda: self.reset_table(t), bg=C_CARD).pack(side="left", padx=8)
        tk.Label(foot, text="Клик по предмету — отметить взятым/вернутым. Цвет рамки = LED: "
                            "зелёный на месте / красный отсутствует.",
                 bg=C_BG, fg=C_MUTED, font=self.f_small).pack(side="right")

    def draw_table_items(self, cv, table, w, h):
        cv.delete("all")
        t = db.get_table(table["id"])  # свежие данные
        if not t:
            return
        pad = 30
        iw, ih = max(50, w - 2 * pad), max(50, h - 2 * pad)
        cv.create_rectangle(pad, pad, pad + iw, pad + ih, outline="#5a4632", width=3)
        for idx, it in enumerate(t["items"]):
            x = pad + it["pos_x"] * iw
            y = pad + it["pos_y"] * ih
            sz = 26
            present = bool(it["present"])
            led = C_OK if present else C_ERR
            fill = it["color"]
            shape = it.get("shape", "square")
            if shape == "circle":
                oid = cv.create_oval(x - sz, y - sz, x + sz, y + sz, fill=fill, outline=led, width=4)
            elif shape == "lshape":
                pts = [x - sz, y - sz, x - sz, y + sz, x + sz, y + sz,
                       x + sz, y, x, y, x - sz, y - sz]
                oid = cv.create_polygon(pts, fill=fill, outline=led, width=4)
            else:
                oid = cv.create_rectangle(x - sz, y - sz * 0.7, x + sz, y + sz * 0.7,
                                          fill=fill, outline=led, width=4)
            tag = "item_%d" % it["id"]
            cv.addtag_withtag(tag, oid)
            cv.create_text(x, y + sz + 12, text=("✓ " if present else "✗ ") + it["name"],
                           fill="#ffffff" if present else C_ERR, font=self.f_small, tags=tag)
            if not present:
                cv.create_line(x - sz - 6, y - sz - 6, x + sz + 6, y + sz + 6,
                               fill=C_ERR, width=3, tags=tag)
                cv.create_line(x + sz + 6, y - sz - 6, x - sz - 6, y + sz + 6,
                               fill=C_ERR, width=3, tags=tag)
            cv.tag_bind(tag, "<Button-1>",
                        lambda e, item=it: self.toggle_item(item))
            cv.tag_bind(tag, "<Button-3>",
                        lambda e, item=it: self.item_menu(e, item))

    def toggle_item(self, item):
        new_state = 0 if item["present"] else 1
        db.set_item_present(item["id"], new_state, username=self.user["username"], source="Преподаватель(UI)")
        self.refresh_tables()
        self.refresh_table_detail()

    def item_menu(self, event, item):
        m = tk.Menu(self, tearoff=0, bg=C_PANEL, fg=C_TEXT, activebackground=C_ACCENT,
                    activeforeground="#fff", font=self.f)
        m.add_command(label="Отметить взятым" if item["present"] else "Отметить на месте",
                      command=lambda: self.toggle_item(item))
        m.add_command(label="Удалить предмет",
                      command=lambda: (db.delete_item(item["id"], self.user["username"]),
                                       self.refresh_tables(), self.refresh_table_detail()))
        m.tk_popup(event.x_root, event.y_root)

    def reset_table(self, table):
        db.reset_items(table["id"], username=self.user["username"])
        self.refresh_tables()
        self.refresh_table_detail()

    def toggle_online(self):
        t = self.selected_table()
        if not t:
            messagebox.showinfo("Столы", "Сначала выберите стол")
            return
        db.set_table_online(t["id"], not t["online"], username=self.user["username"])
        self.refresh_tables()
        self.refresh_table_detail()

    # ---------- диалоги ----------
    def _dialog(self, title, fields, on_ok, width=420):
        dlg = tk.Toplevel(self)
        dlg.title(title)
        dlg.configure(bg=C_PANEL)
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        entries = {}
        tk.Label(dlg, text=title, bg=C_PANEL, fg=C_TEXT, font=self.f_h).pack(pady=(14, 10))
        for key, lbl, val, kind in fields:
            fr = tk.Frame(dlg, bg=C_PANEL)
            fr.pack(fill="x", padx=20, pady=4)
            tk.Label(fr, text=lbl, bg=C_PANEL, fg=C_MUTED, font=self.f_small, width=16,
                     anchor="w").pack(side="left")
            if kind == "combo":
                cb = ttk.Combobox(fr, values=val[0], state="readonly", width=24, font=self.f)
                cb.current(val[1])
                cb.pack(side="left")
                entries[key] = cb
            elif kind == "colors":
                var = tk.StringVar()
                holder = {}
                cf = tk.Frame(fr, bg=C_PANEL)
                cf.pack(side="left")
                for cname, chex in ITEM_COLORS:
                    sw = tk.Label(cf, bg=chex, width=3, relief="raised", bd=2, cursor="hand2")
                    sw.pack(side="left", padx=2)
                    sw.bind("<Button-1>", lambda e, n=cname, hx=chex, d=holder, vv=var: (
                        d.update(sel=hx), vv.set(n),
                        [s.config(bd=2) for s in cf.winfo_children()],
                        e.widget.config(bd=4)))
                    holder.setdefault("sel", chex)
                var.set(ITEM_COLORS[0][0])
                entries[key] = (var, holder)
            else:
                e = tk.Entry(fr, bg=C_BG, fg=C_TEXT, insertbackground=C_TEXT, relief="flat",
                             font=self.f, width=26)
                e.insert(0, val if isinstance(val, str) else "")
                e.pack(side="left", ipady=4)
                entries[key] = e
        bf = tk.Frame(dlg, bg=C_PANEL)
        bf.pack(pady=14)
        def ok():
            vals = {}
            for k, wdg in entries.items():
                if isinstance(wdg, tuple):       # colors
                    vals[k] = wdg[1].get("sel", ITEM_COLORS[0][1])
                elif isinstance(wdg, ttk.Combobox):
                    vals[k] = wdg.get()
                else:
                    vals[k] = wdg.get()
            try:
                on_ok(vals)
            except ValueError as ex:
                messagebox.showerror("Ошибка", str(ex), parent=dlg)
                return
            dlg.destroy()
        self.btn(bf, "Сохранить", ok, bg=C_OK, fg="#06371c").pack(side="left", padx=6)
        self.btn(bf, "Отмена", dlg.destroy, bg=C_CARD).pack(side="left", padx=6)
        return dlg

    def add_table_dialog(self):
        def do(v):
            tid = db.add_table(v["name"], v["desc"], v["ip"], creator=self.user["username"])
            self.refresh_tables()
            idx = next((i for i, t in enumerate(self.tables) if t["id"] == tid), 0)
            self.lst_tables.selection_set(idx)
            self.refresh_table_detail()
        self._dialog("Новый стол (верстак)",
                     [("name", "Название:", "Стол №%d" % (len(getattr(self, 'tables', [])) + 1), "text"),
                      ("desc", "Описание:", "", "text"),
                      ("ip", "IP ESP32:", "192.168.1.", "text")], do)

    def edit_table_dialog(self):
        t = self.selected_table()
        if not t:
            messagebox.showinfo("Столы", "Сначала выберите стол")
            return
        def do(v):
            db.update_table(t["id"], v["name"], v["desc"], v["ip"], creator=self.user["username"])
            self.refresh_tables()
            self.refresh_table_detail()
        self._dialog("Изменить стол",
                     [("name", "Название:", t["name"], "text"),
                      ("desc", "Описание:", t["description"], "text"),
                      ("ip", "IP ESP32:", t["esp_ip"], "text")], do)

    def delete_table(self):
        t = self.selected_table()
        if not t:
            messagebox.showinfo("Столы", "Сначала выберите стол")
            return
        if messagebox.askyesno("Подтверждение", "Удалить стол «%s» и все его предметы?" % t["name"]):
            db.delete_table(t["id"], creator=self.user["username"])
            self.refresh_tables()
            self.refresh_table_detail()

    def add_item_dialog(self, table):
        def do(v):
            import random
            pos = (random.uniform(0.12, 0.88), random.uniform(0.12, 0.85))
            shape = dict(SHAPES).get(v["shape"], "rect")
            db.add_item(table["id"], v["name"], v["color"], shape, pos,
                        creator=self.user["username"])
            self.refresh_tables()
            self.refresh_table_detail()
        self._dialog("Добавить предмет на «%s»" % table["name"],
                     [("name", "Название:", "Молоток", "text"),
                      ("color", "Цвет предмета:", None, "colors"),
                      ("shape", "Форма:", ([s[0] for s in SHAPES], 0), "combo")], do)

    # ---------- вкладка «Пользователи» ----------
    def build_users_tab(self):
        f = self.tab_users
        bar = tk.Frame(f, bg=C_BG)
        bar.pack(fill="x", pady=8, padx=6)
        self.btn(bar, "+ Добавить пользователя", self.add_user_dialog, bg=C_OK,
                 fg="#06371c").pack(side="left")
        self.btn(bar, "Удалить выбранного", self.delete_user, bg=C_ERR).pack(side="left", padx=10)

        cols = ("login", "fio", "role", "created")
        self.tr_users = ttk.Treeview(f, columns=cols, show="headings", height=18)
        for cid, txt, w in zip(cols, ("Логин", "ФИО", "Роль", "Создан"), (140, 320, 260, 160)):
            self.tr_users.heading(cid, text=txt)
            self.tr_users.column(cid, width=w, anchor="w")
        self.tr_users.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.refresh_users()

    def refresh_users(self):
        self.tr_users.delete(*self.tr_users.get_children())
        self._users = db.list_users()
        for u in self._users:
            self.tr_users.insert("", "end", iid=str(u["id"]), values=(
                u["username"], u["full_name"], ROLE_LABEL(u["role"]), u["created_at"]))

    def add_user_dialog(self):
        def do(v):
            role = ROLE_TEACHER_REV.get(v["role"], db.ROLE_STUDENT)
            db.add_user(v["login"], v["pwd"], role, v["fio"], creator=self.user["username"])
            self.refresh_users()
        self._dialog("Новый пользователь",
                     [("login", "Логин:", "", "text"),
                      ("pwd", "Пароль:", "", "text"),
                      ("fio", "ФИО:", "", "text"),
                      ("role", "Роль:", (["Обучающийся (Работник)", "Преподаватель (Контролирующий)"], 0), "combo")],
                     do)

    def delete_user(self):
        sel = self.tr_users.selection()
        if not sel:
            messagebox.showinfo("Пользователи", "Выберите пользователя в списке")
            return
        uid = int(sel[0])
        if uid == self.user["id"]:
            messagebox.showerror("Пользователи", "Нельзя удалить самого себя")
            return
        if messagebox.askyesno("Подтверждение", "Удалить выбранного пользователя?"):
            try:
                db.delete_user(uid, creator=self.user["username"])
            except ValueError as ex:
                messagebox.showerror("Ошибка", str(ex))
                return
            self.refresh_users()

    # ---------- вкладка «Логи» ----------
    def build_logs_tab(self):
        f = self.tab_logs
        bar = tk.Frame(f, bg=C_BG)
        bar.pack(fill="x", pady=8, padx=6)
        self.btn(bar, "⟳ Обновить", self.refresh_logs, bg=C_CARD).pack(side="left")
        self.btn(bar, "Очистить логи", self.clear_logs, bg=C_ERR).pack(side="left", padx=10)
        tk.Label(bar, text="Фильтр:", bg=C_BG, fg=C_MUTED, font=self.f).pack(side="left", padx=(20, 4))
        self.log_filter = ttk.Combobox(bar, values=["ВСЕ", "INFO", "WARN"], state="readonly", width=8, font=self.f)
        self.log_filter.set("ВСЕ")
        self.log_filter.pack(side="left")
        self.log_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh_logs())
        tk.Label(bar, text="Файл: data/app.log  (+ таблица logs в БД)", bg=C_BG, fg=C_MUTED,
                 font=self.f_small).pack(side="right")

        cols = ("ts", "level", "user", "event", "details")
        self.tr_logs = ttk.Treeview(f, columns=cols, show="headings", height=20)
        for cid, txt, w in zip(cols, ("Время", "Уровень", "Пользователь", "Событие", "Подробности"),
                               (150, 80, 120, 420, 260)):
            self.tr_logs.heading(cid, text=txt)
            self.tr_logs.column(cid, width=w, anchor="w")
        self.tr_logs.tag_configure("INFO", foreground=C_TEXT)
        self.tr_logs.tag_configure("WARN", foreground=C_WARN)
        self.tr_logs.tag_configure("ERROR", foreground=C_ERR)
        self.tr_logs.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.refresh_logs()

    def refresh_logs(self):
        self.tr_logs.delete(*self.tr_logs.get_children())
        for r in db.get_logs(limit=800, level=self.log_filter.get()):
            self.tr_logs.insert("", "end", values=(r["ts"], r["level"], r["username"],
                                                   r["event"], r["details"]),
                                tags=(r["level"],))
        self.set_status("Загружено записей журнала: %d" % len(self.tr_logs.get_children()), C_OK)

    def clear_logs(self):
        if messagebox.askyesno("Логи", "Очистить весь журнал событий?"):
            db.clear_logs(username=self.user["username"])
            self.refresh_logs()

    # ---------- вкладка «Сессии» ----------
    def build_sessions_tab(self):
        f = self.tab_sessions
        bar = tk.Frame(f, bg=C_BG)
        bar.pack(fill="x", pady=8, padx=6)
        self.btn(bar, "⟳ Обновить", self.refresh_sessions, bg=C_CARD).pack(side="left")
        tk.Label(bar, text="История работы обучающихся за верстаками", bg=C_BG, fg=C_MUTED,
                 font=self.f).pack(side="left", padx=12)
        cols = ("id", "user", "table", "start", "finish")
        self.tr_sess = ttk.Treeview(f, columns=cols, show="headings", height=20)
        for cid, txt, w in zip(cols, ("№", "Пользователь", "Стол", "Начало", "Завершение"),
                               (60, 160, 200, 180, 180)):
            self.tr_sess.heading(cid, text=txt)
            self.tr_sess.column(cid, width=w, anchor="w")
        self.tr_sess.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.refresh_sessions()

    def refresh_sessions(self):
        self.tr_sess.delete(*self.tr_sess.get_children())
        for s in db.list_sessions():
            self.tr_sess.insert("", "end", values=(
                s["id"], s["username"], s["table_name"] or "-", s["started_at"],
                s["finished_at"] or "активна"))

    # ================= ИНТЕРФЕЙС ОБУЧАЮЩЕГОСЯ =================
    def build_student_ui(self):
        self.ensure_statusbar()
        if self.current_table is None:
            self.build_table_choice()
        else:
            self.build_workbench_view()

    def build_table_choice(self):
        f = self.body
        for w in f.winfo_children():
            w.destroy()
        head = tk.Frame(f, bg=C_BG)
        head.pack(fill="x", pady=18, padx=20)
        tk.Label(head, text="Выберите верстак", bg=C_BG, fg=C_TEXT, font=self.f_big).pack(anchor="w")
        tk.Label(head, text="После выбора стола вам будет доступна только работа с предметами на нём.",
                 bg=C_BG, fg=C_MUTED, font=self.f).pack(anchor="w")

        grid = tk.Frame(f, bg=C_BG)
        grid.pack(fill="both", expand=True, padx=20)
        tables = db.list_tables()
        if not tables:
            tk.Label(grid, text="Преподаватель ещё не добавил ни одного стола.\n"
                                "Подождите или обратитесь к преподавателю.",
                     bg=C_BG, fg=C_WARN, font=self.f_h, justify="left").pack(pady=60)
            return
        for i, t in enumerate(tables):
            n_missing = sum(1 for it in t["items"] if not it["present"])
            card = tk.Frame(grid, bg=C_PANEL, highlightthickness=1, highlightbackground=C_CARD,
                            cursor="hand2")
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=8, pady=8)
            grid.grid_columnconfigure(i % 3, weight=1)
            tk.Label(card, text=t["name"], bg=C_PANEL, fg=C_TEXT, font=self.f_h).pack(pady=(16, 4))
            dot = "● ESP32 on-line" if t["online"] else "○ ESP32 off-line"
            tk.Label(card, text=dot, bg=C_PANEL, fg=C_OK if t["online"] else C_ERR,
                     font=self.f_small).pack()
            tk.Label(card, text="Предметов: %d%s" % (len(t["items"]),
                     ("  (отсутствует: %d)" % n_missing) if n_missing else ""),
                     bg=C_PANEL, fg=C_MUTED, font=self.f_small).pack(pady=(2, 14))
            for wd in (card,) + tuple(card.winfo_children()):
                wd.bind("<Button-1>", lambda e, tt=t: self.choose_table(tt))
        self.set_status("Выберите стол для начала работы.", C_ACCENT)

    def choose_table(self, table):
        self.current_table = table
        self.session_id = db.start_session(self.user["id"], table["id"])
        db.log("Начал работу за столом: %s" % table["name"], username=self.user["username"])
        self.build_student_ui()

    def build_workbench_view(self):
        f = self.body
        for w in f.winfo_children():
            w.destroy()
        t = db.get_table(self.current_table["id"])
        if not t:
            self.current_table = None
            self.build_table_choice()
            return

        head = tk.Frame(f, bg=C_BG)
        head.pack(fill="x", pady=(14, 6), padx=20)
        tk.Label(head, text="Верстак: %s" % t["name"], bg=C_BG, fg=C_TEXT, font=self.f_big).pack(side="left")
        dot = "● ESP32 on-line" if t["online"] else "○ ESP32 off-line"
        tk.Label(head, text=dot, bg=C_BG, fg=C_OK if t["online"] else C_ERR, font=self.f).pack(side="left", padx=14)
        self.btn(head, "← Сменить стол", self.back_to_choice, bg=C_CARD).pack(side="right")

        legend = tk.Frame(f, bg=C_BG)
        legend.pack(fill="x", padx=20)
        tk.Label(legend, text="Кликните по предмету, чтобы отметить его взятым или возвращённым. "
                              "Все действия фиксируются в журнале.",
                 bg=C_BG, fg=C_MUTED, font=self.f).pack(anchor="w")

        canvas_frame = tk.Frame(f, bg=C_CARD, highlightthickness=1, highlightbackground=C_PANEL)
        canvas_frame.pack(fill="both", expand=True, padx=20, pady=10)
        cv = tk.Canvas(canvas_frame, bg="#3a2c22", highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=8, pady=8)
        canvas_frame.bind("<Configure>", lambda e: self.draw_student_items(cv, t, e.width, e.height))
        cv.bind("<Configure>", lambda e: self.draw_student_items(cv, t, e.width, e.height))
        self.set_status("Сессия активна. Стол: %s" % t["name"], C_OK)

    def draw_student_items(self, cv, table, w, h):
        cv.delete("all")
        t = db.get_table(table["id"])
        if not t:
            return
        pad = 30
        iw, ih = max(50, w - 2 * pad), max(50, h - 2 * pad)
        cv.create_rectangle(pad, pad, pad + iw, pad + ih, outline="#5a4632", width=3)
        if not t["items"]:
            cv.create_text(w / 2, h / 2, text="На столе пока нет предметов",
                           fill="#d8c9b0", font=self.f_h)
        for it in t["items"]:
            x = pad + it["pos_x"] * iw
            y = pad + it["pos_y"] * ih
            sz = 28
            present = bool(it["present"])
            led = C_OK if present else C_ERR
            shape = it.get("shape", "square")
            if shape == "circle":
                oid = cv.create_oval(x - sz, y - sz, x + sz, y + sz, fill=it["color"],
                                     outline=led, width=5)
            elif shape == "lshape":
                pts = [x - sz, y - sz, x - sz, y + sz, x + sz, y + sz,
                       x + sz, y, x, y, x - sz, y - sz]
                oid = cv.create_polygon(pts, fill=it["color"], outline=led, width=5)
            else:
                oid = cv.create_rectangle(x - sz, y - sz * 0.7, x + sz, y + sz * 0.7,
                                          fill=it["color"], outline=led, width=5)
            tag = "sitem_%d" % it["id"]
            cv.addtag_withtag(tag, oid)
            cv.create_text(x, y + sz + 14,
                           text=("✓ " if present else "✗ ВЗЯТ ") + it["name"],
                           fill="#111111" if present else C_ERR, font=self.f, tags=tag)
            if not present:
                cv.create_line(x - sz - 6, y - sz - 6, x + sz + 6, y + sz + 6,
                               fill=C_ERR, width=4, tags=tag)
                cv.create_line(x + sz + 6, y - sz - 6, x - sz - 6, y + sz + 6,
                               fill=C_ERR, width=4, tags=tag)
            cv.tag_bind(tag, "<Button-1>", lambda e, item=it: self.student_toggle(item, table))

    def student_toggle(self, item, table):
        new_state = 0 if item["present"] else 1
        db.set_item_present(item["id"], new_state, username=self.user["username"],
                            source="Обучающийся(UI) → позже датчик ESP32")
        t = db.get_table(table["id"])
        if t:
            self.draw_student_items(self._cv_ref(t), t, *self._canvas_size(t))

    # простые помощники для перерисовки после клика
    def _cv_ref(self, table):
        return self._find_canvas(self.body)

    def _canvas_size(self, table):
        cv = self._cv_ref(table)
        return (cv.winfo_width(), cv.winfo_height())

    @staticmethod
    def _find_canvas(widget):
        for w in widget.winfo_children():
            if isinstance(w, tk.Canvas):
                return w
            found = App._find_canvas(w)
            if found:
                return found
        return None

    def back_to_choice(self):
        if self.session_id:
            db.finish_session(self.session_id)
            db.log("Завершил работу за столом: %s" % self.current_table["name"],
                   username=self.user["username"])
            self.session_id = None
        self.current_table = None
        self.build_student_ui()


ROLE_TEACHER_REV = {
    "Преподаватель (Контролирующий)": db.ROLE_TEACHER,
    "Обучающийся (Работник)": db.ROLE_STUDENT,
}


def ROLE_LABEL(role):
    return db.ROLE_NAMES.get(role, role)


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
