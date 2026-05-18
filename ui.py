import tkinter as tk
from tkinter import ttk
from datetime import datetime
import random

# ====== CONFIG THEME ======
BG = "#F5F7FA"
CARD_BG = "#FFFFFF"
BORDER = "#E6E9EF"
PRIMARY = "#1E88E5"
OK = "#2E7D32"
NG = "#D32F2F"
TEXT = "#1F2937"
SUBTEXT = "#6B7280"

FONT_H1 = ("Segoe UI", 18, "bold")
FONT_H2 = ("Segoe UI", 12, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_KPI = ("Segoe UI", 28, "bold")
FONT_MONO = ("Consolas", 10)

def chip_text(value: str):
    return "OK" if value.upper() == "OK" else "NG"

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Air Leakage Test - Laser Station (Tkinter)")
        self.geometry("1500x800")
        self.configure(bg=BG)
        self.minsize(1200, 720)

        self._setup_style()
        self._build_ui()
        self._seed_data()
        self._tick_clock()

    # ---------- STYLE ----------
    def _setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD_BG, relief="flat")
        style.configure("Header.TFrame", background=CARD_BG)

        style.configure("TLabel", background=BG, foreground=TEXT, font=FONT_BODY)
        style.configure("Header.TLabel", background=CARD_BG, foreground=TEXT, font=FONT_H2)
        style.configure("Title.TLabel", background=CARD_BG, foreground=TEXT, font=FONT_H1)
        style.configure("Sub.TLabel", background=CARD_BG, foreground=SUBTEXT, font=FONT_BODY)

        style.configure("KPI.Value.TLabel", background=CARD_BG, foreground=TEXT, font=FONT_KPI)
        style.configure("KPI.Name.TLabel", background=CARD_BG, foreground=SUBTEXT, font=FONT_BODY)

        style.configure("TableTitle.TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 12, "bold"))

        style.configure("TEntry", fieldbackground="#FFFFFF", borderwidth=1)
        style.map("TEntry",
                  fieldbackground=[("readonly", "#F9FAFB")],
                  foreground=[("readonly", TEXT)])

        # Treeview
        style.configure("Treeview",
                        background="#FFFFFF",
                        fieldbackground="#FFFFFF",
                        foreground=TEXT,
                        rowheight=26,
                        bordercolor=BORDER,
                        borderwidth=1,
                        font=FONT_BODY)
        style.configure("Treeview.Heading",
                        background="#EEF3FF",
                        foreground=TEXT,
                        relief="flat",
                        font=("Segoe UI", 10, "bold"))
        style.map("Treeview.Heading", background=[("active", "#E3ECFF")])

    # ---------- UI BUILD ----------
    def _build_ui(self):
        # Root grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header
        self.header = ttk.Frame(self, style="Header.TFrame", padding=12)
        self.header.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        self.header.grid_columnconfigure(1, weight=1)

        self.lbl_logo = ttk.Label(self.header, text="finepro  AUTOMATION", style="Header.TLabel")
        self.lbl_logo.grid(row=0, column=0, sticky="w")

        self.lbl_title = ttk.Label(self.header, text="Air Leakage Test - Laser Station", style="Title.TLabel")
        self.lbl_title.grid(row=0, column=1, sticky="w", padx=16)

        self.lbl_clock = ttk.Label(self.header, text=now_str(), style="Sub.TLabel")
        self.lbl_clock.grid(row=0, column=2, sticky="e")

        # KPI Row
        self.kpi_row = ttk.Frame(self, padding=0)
        self.kpi_row.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        for i in range(4):
            self.kpi_row.grid_columnconfigure(i, weight=1)

        self.kpi_cards = []
        kpi_defs = [
            ("Leak OK", OK),
            ("Leak NG", NG),
            ("Laser OK", OK),
            ("Pin OK", OK),
        ]
        for i, (name, accent) in enumerate(kpi_defs):
            card = self._make_kpi_card(self.kpi_row, name, accent)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            self.kpi_cards.append(card)

        # Main content (Top + Bottom)
        self.content = ttk.Frame(self)
        self.content.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # Top split: Left (Image+Info) | Right (Laser Table)
        self.top = ttk.Frame(self.content)
        self.top.grid(row=0, column=0, sticky="nsew")
        self.top.grid_columnconfigure(0, weight=1)
        self.top.grid_columnconfigure(1, weight=2)
        self.top.grid_rowconfigure(0, weight=1)

        self.left_panel = self._card(self.top, padding=12)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.left_panel.grid_rowconfigure(1, weight=1)
        self.left_panel.grid_columnconfigure(0, weight=1)

        self.right_panel = self._card(self.top, padding=12)
        self.right_panel.grid(row=0, column=1, sticky="nsew")
        self.right_panel.grid_rowconfigure(1, weight=1)
        self.right_panel.grid_columnconfigure(0, weight=1)

        # Left panel content: image + info
        ttk.Label(self.left_panel, text="Product Preview", style="Header.TLabel").grid(row=0, column=0, sticky="w")

        self.preview_area = ttk.Frame(self.left_panel, style="Card.TFrame")
        self.preview_area.grid(row=1, column=0, sticky="nsew", pady=(10, 12))
        self.preview_area.grid_rowconfigure(0, weight=1)
        self.preview_area.grid_columnconfigure(0, weight=1)

        # Canvas placeholder for image
        self.canvas = tk.Canvas(self.preview_area, bg="#EEF2F7", highlightthickness=1, highlightbackground=BORDER)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.create_text(250, 140, text="(Product Image)\nReplace with your image", fill=SUBTEXT, font=("Segoe UI", 12))
        self.canvas.bind("<Configure>", self._redraw_canvas)

        info = ttk.Frame(self.left_panel, style="Card.TFrame")
        info.grid(row=2, column=0, sticky="ew")
        info.grid_columnconfigure(1, weight=1)

        ttk.Label(info, text="Internal DMC", style="Sub.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=4)
        self.ent_internal = ttk.Entry(info, font=FONT_MONO)
        self.ent_internal.grid(row=0, column=1, sticky="ew", pady=4)
        self.ent_internal.insert(0, "358250004E8608B0A5Z13K11A")
        self.ent_internal.state(["readonly"])

        ttk.Label(info, text="Original DMC", style="Sub.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=4)
        self.ent_original = ttk.Entry(info, font=FONT_MONO)
        self.ent_original.grid(row=1, column=1, sticky="ew", pady=4)
        self.ent_original.insert(0, "358250004E8608B0A5Z13K11A")
        self.ent_original.state(["readonly"])

        # Right panel: Laser table
        ttk.Label(self.right_panel, text="Data Table of Laser", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        self.tbl_laser = self._make_table(
            self.right_panel,
            columns=("DMC", "DMC_ori", "DMC_scan", "TimeLaser", "Result", "Status"),
            widths=(300, 300, 300, 170, 80, 80)
        )
        self.tbl_laser.grid(row=1, column=0, sticky="nsew", pady=(10, 0))

        # Bottom split: Air table | Pin table
        self.bottom = ttk.Frame(self.content)
        self.bottom.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        self.bottom.grid_columnconfigure(0, weight=2)
        self.bottom.grid_columnconfigure(1, weight=1)
        self.bottom.grid_rowconfigure(0, weight=1)

        self.air_panel = self._card(self.bottom, padding=12)
        self.air_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.air_panel.grid_rowconfigure(1, weight=1)
        self.air_panel.grid_columnconfigure(0, weight=1)

        self.pin_panel = self._card(self.bottom, padding=12)
        self.pin_panel.grid(row=0, column=1, sticky="nsew")
        self.pin_panel.grid_rowconfigure(1, weight=1)
        self.pin_panel.grid_columnconfigure(0, weight=1)

        ttk.Label(self.air_panel, text="Data Table of Air Leakage", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        self.tbl_air = self._make_table(
            self.air_panel,
            columns=("Barcode", "Air", "Quality", "TimeFinish", "TimeStart", "Note"),
            widths=(270, 80, 90, 180, 180, 120)
        )
        self.tbl_air.grid(row=1, column=0, sticky="nsew", pady=(10, 0))

        ttk.Label(self.pin_panel, text="Data Table of Pin", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        self.tbl_pin = self._make_table(
            self.pin_panel,
            columns=("DMC_product", "TimeStart", "TimeFinish", "Result"),
            widths=(260, 180, 180, 80)
        )
        self.tbl_pin.grid(row=1, column=0, sticky="nsew", pady=(10, 0))

        # Tag colors for OK/NG
        for tv in (self.tbl_laser, self.tbl_air, self.tbl_pin):
            tv.tag_configure("ok", foreground=OK)
            tv.tag_configure("ng", foreground=NG)
            tv.tag_configure("latest", background="#FFF7ED")  # highlight newest row

    def _card(self, parent, padding=12):
        card = ttk.Frame(parent, style="Card.TFrame", padding=padding)
        return card

    def _make_kpi_card(self, parent, name, accent):
        outer = tk.Frame(parent, bg=BORDER)
        inner = tk.Frame(outer, bg=CARD_BG)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        # Left accent bar
        bar = tk.Frame(inner, bg=accent, width=6)
        bar.pack(side="left", fill="y")

        body = tk.Frame(inner, bg=CARD_BG)
        body.pack(side="left", fill="both", expand=True, padx=12, pady=10)

        lbl_value = tk.Label(body, text="0", bg=CARD_BG, fg=TEXT, font=FONT_KPI)
        lbl_value.pack(anchor="w")

        lbl_name = tk.Label(body, text=name, bg=CARD_BG, fg=SUBTEXT, font=FONT_BODY)
        lbl_name.pack(anchor="w")

        # store refs
        outer.value_label = lbl_value
        outer.name = name
        outer.accent = accent
        return outer

    def _make_table(self, parent_card_wrap, columns, widths):
        # parent_card_wrap is tk.Frame (border wrapper). Inside it, the ttk card is pack()'d.
        # We need the inner ttk frame: it's the only child.
        inner = parent_card_wrap.winfo_children()[0]

        container = ttk.Frame(inner, style="Card.TFrame")
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        tv = ttk.Treeview(container, columns=columns, show="headings")
        vsb = ttk.Scrollbar(container, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=vsb.set)

        tv.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        for col, w in zip(columns, widths):
            tv.heading(col, text=col)
            tv.column(col, width=w, anchor="w")

        # zebra stripes
        tv.tag_configure("odd", background="#FFFFFF")
        tv.tag_configure("even", background="#F9FAFB")

        # Put container in grid so caller can place it
        container._tree = tv
        return tv

    # ---------- DATA ----------
    def _seed_data(self):
        # Fake initial data
        for i in range(12):
            self._append_laser_row(ok=True if i % 7 else True)

        for i in range(10):
            self._append_air_row(ok=False if i % 6 == 0 else True)

        for i in range(10):
            self._append_pin_row(ok=True)

        self._refresh_kpi()

    def _append_laser_row(self, ok=True):
        dmc = f"35825{random.randint(1000,9999)}E8608B0A5Z13K{random.randint(10,99)}A"
        t = now_str()
        res = "OK" if ok else "NG"
        status = "OK" if ok else "NG"

        tv = self.tbl_laser
        self._clear_latest_tag(tv)
        idx = tv.insert("", 0, values=(dmc, dmc, dmc, t, chip_text(res), chip_text(status)))
        self._apply_row_tags(tv, idx, ok)
        tv.item(idx, tags=tv.item(idx, "tags") + ("latest",))

    def _append_air_row(self, ok=True):
        barcode = f"4918{random.randint(100000000000,999999999999)}"
        air = f"{random.uniform(10.0, 60.0):.1f}"
        q = "OK" if ok else "NG"
        finish = now_str()
        start = "None" if random.random() < 0.3 else now_str()
        note = ""

        tv = self.tbl_air
        self._clear_latest_tag(tv)
        idx = tv.insert("", 0, values=(barcode, air, q, finish, start, note))
        self._apply_row_tags(tv, idx, ok)
        tv.item(idx, tags=tv.item(idx, "tags") + ("latest",))

    def _append_pin_row(self, ok=True):
        dmc = f"4918{random.randint(100000000000,999999999999)}"
        start = now_str()
        finish = now_str()
        res = "OK" if ok else "NG"

        tv = self.tbl_pin
        self._clear_latest_tag(tv)
        idx = tv.insert("", 0, values=(dmc, start, finish, res))
        self._apply_row_tags(tv, idx, ok)
        tv.item(idx, tags=tv.item(idx, "tags") + ("latest",))

    def _apply_row_tags(self, tv, item_id, ok: bool):
        # zebra based on current index
        children = tv.get_children("")
        pos = children.index(item_id)
        zebra = "even" if pos % 2 == 0 else "odd"
        quality = "ok" if ok else "ng"
        tv.item(item_id, tags=(zebra, quality))

    def _clear_latest_tag(self, tv):
        for iid in tv.get_children(""):
            tags = tuple(t for t in tv.item(iid, "tags") if t != "latest")
            tv.item(iid, tags=tags)

    def _refresh_kpi(self):
        # Count OK/NG in tables
        air_ok = 0
        air_ng = 0
        for iid in self.tbl_air.get_children(""):
            q = self.tbl_air.item(iid, "values")[2]
            if str(q).upper() == "OK":
                air_ok += 1
            else:
                air_ng += 1

        laser_ok = 0
        laser_ng = 0
        for iid in self.tbl_laser.get_children(""):
            q = self.tbl_laser.item(iid, "values")[4]
            if str(q).upper() == "OK":
                laser_ok += 1
            else:
                laser_ng += 1

        pin_ok = 0
        pin_ng = 0
        for iid in self.tbl_pin.get_children(""):
            q = self.tbl_pin.item(iid, "values")[3]
            if str(q).upper() == "OK":
                pin_ok += 1
            else:
                pin_ng += 1

        # Assign KPI cards: Leak OK, Leak NG, Laser OK, Pin OK
        self.kpi_cards[0].value_label.config(text=str(air_ok))
        self.kpi_cards[1].value_label.config(text=str(air_ng))
        self.kpi_cards[2].value_label.config(text=str(laser_ok))
        self.kpi_cards[3].value_label.config(text=str(pin_ok))

    # ---------- CLOCK + DEMO UPDATE ----------
    def _tick_clock(self):
        self.lbl_clock.config(text=now_str())

        # demo auto add a row sometimes
        if random.random() < 0.20:
            ok = random.random() > 0.15
            self._append_laser_row(ok=ok)
        if random.random() < 0.15:
            ok = random.random() > 0.20
            self._append_air_row(ok=ok)
        if random.random() < 0.10:
            ok = True
            self._append_pin_row(ok=ok)

        self._refresh_kpi()
        self.after(1000, self._tick_clock)

    def _redraw_canvas(self, e):
        self.canvas.delete("all")
        w, h = e.width, e.height
        self.canvas.create_rectangle(8, 8, w-8, h-8, outline=BORDER, width=1)
        self.canvas.create_text(w/2, h/2, text="(Product Image)\nReplace with your image",
                                fill=SUBTEXT, font=("Segoe UI", 12), justify="center")

if __name__ == "__main__":
    App().mainloop()
