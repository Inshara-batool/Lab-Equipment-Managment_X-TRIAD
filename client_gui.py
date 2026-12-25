
import argparse
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from client_network import NetworkClient


# ============================================================
# X-TRIAD | OBSIDIAN DESIGN SYSTEM
# ============================================================

C = {
    "bg": "#070708",
    "sidebar": "#0B0B0D",
    "panel": "#111113",
    "panel2": "#19191C",
    "hover": "#222126",
    "border": "#302A28",
    "gold": "#92743B",
    "gold_light": "#C5A45B",
    "gold_dim": "#574526",
    "red": "#351417",
    "red_light": "#A45D62",
    "green": "#10251A",
    "green_light": "#72947A",
    "blue": "#111C2B",
    "blue_light": "#829BB9",
    "text": "#E5E0D7",
    "ash": "#A09A91",
    "muted": "#696660",
    "white": "#FFFFFF",
}


class XTriadApp:

    def __init__(self, root, host, port):
        self.root = root
        self.host = host
        self.port = port

        self.client = None
        self.token = None
        self.current_user = None
        self.busy = False
        self.current_page = "Overview"

        self.equipment_data = []
        self.request_data = []
        self.issue_data = []
        self.records_overdue_only = False

        self.root.title("X-TRIAD | Laboratory Management")
        self.root.geometry("1180x760")
        self.root.minsize(950, 650)
        self.root.configure(bg=C["bg"])

        self.configure_styles()
        self.show_login()

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    # ========================================================
    # STYLING
    # ========================================================

    def configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=C["panel"],
            foreground=C["text"],
            fieldbackground=C["panel"],
            borderwidth=0,
            rowheight=38,
            font=("Helvetica Neue", 10),
        )

        style.configure(
            "Treeview.Heading",
            background=C["panel2"],
            foreground=C["gold_light"],
            relief="flat",
            borderwidth=0,
            font=("Helvetica Neue", 9, "bold"),
            padding=(12, 12),
        )

        style.map(
            "Treeview",
            background=[("selected", C["blue"])],
            foreground=[("selected", C["white"])],
        )

        button_styles = {
            "XGold.TButton": (
                C["gold"], C["bg"], C["gold_light"]
            ),
            "XBlue.TButton": (
                C["blue"], C["blue_light"], "#1B293B"
            ),
            "XRed.TButton": (
                C["red"], C["red_light"], "#4A1D21"
            ),
            "XDark.TButton": (
                C["panel2"], C["text"], C["hover"]
            ),
        }

        for name, (background, foreground, active) in button_styles.items():
            style.configure(
                name,
                background=background,
                foreground=foreground,
                borderwidth=1,
                bordercolor=C["border"],
                relief="flat",
                padding=(15, 9),
                font=("Helvetica Neue", 9, "bold"),
            )

            style.map(
                name,
                background=[
                    ("disabled", C["panel"]),
                    ("pressed", C["gold_dim"]),
                    ("active", active),
                ],
                foreground=[
                    ("disabled", C["muted"]),
                    ("active", foreground),
                ],
            )

        style.configure(
            "Dark.Vertical.TScrollbar",
            background=C["panel2"],
            troughcolor=C["bg"],
            bordercolor=C["bg"],
            arrowcolor=C["gold_light"],
            relief="flat",
            borderwidth=0,
        )

    # ========================================================
    # REUSABLE COMPONENTS
    # ========================================================

    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def label(self, parent, text, size=10, color=None, weight="normal"):
        return tk.Label(
            parent,
            text=text,
            bg=parent.cget("bg"),
            fg=color or C["text"],
            font=("Helvetica Neue", size, weight),
            anchor="w",
        )

    def button(self, parent, text, command, color=None, width=None):
        button_color = color or C["gold"]

        if button_color == C["gold"]:
            style = "XGold.TButton"
        elif button_color == C["blue"]:
            style = "XBlue.TButton"
        elif button_color == C["red"]:
            style = "XRed.TButton"
        else:
            style = "XDark.TButton"

        return ttk.Button(
            parent,
            text=text,
            command=command,
            style=style,
            width=width,
            cursor="hand2",
        )

    def entry(self, parent, show=None):
        return tk.Entry(
            parent,
            bg=C["panel2"],
            fg=C["text"],
            insertbackground=C["gold_light"],
            selectbackground=C["blue"],
            selectforeground=C["white"],
            relief="flat",
            bd=0,
            font=("Helvetica Neue", 11),
            show=show,
            highlightthickness=1,
            highlightbackground=C["border"],
            highlightcolor=C["gold_dim"],
        )

    def brand(self, parent, compact=False):
        frame = tk.Frame(parent, bg=parent.cget("bg"))

        tk.Frame(
            frame,
            bg=C["gold"],
            width=3,
            height=38 if compact else 48,
        ).pack(side="left", padx=(0, 14))

        text_frame = tk.Frame(frame, bg=parent.cget("bg"))
        text_frame.pack(side="left")

        self.label(
            text_frame,
            "X-TRIAD",
            size=19 if compact else 25,
            color=C["gold_light"],
            weight="bold",
        ).pack(anchor="w")

        self.label(
            text_frame,
            "LABORATORY MANAGEMENT SYSTEM",
            size=7,
            color=C["muted"],
            weight="bold",
        ).pack(anchor="w", pady=(3, 0))

        return frame

    # ========================================================
    # LOGIN SCREEN
    # ========================================================

    def show_login(self):
        self.clear_screen()

        outer = tk.Frame(self.root, bg=C["bg"])
        outer.pack(fill="both", expand=True)

        composition = tk.Frame(outer, bg=C["bg"])
        composition.place(relx=0.5, rely=0.5, anchor="center")

        left = tk.Frame(
            composition,
            bg=C["sidebar"],
            width=440,
            height=535,
            highlightthickness=1,
            highlightbackground=C["border"],
        )
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        tk.Frame(left, bg=C["gold"], height=2).pack(fill="x")

        content = tk.Frame(left, bg=C["sidebar"])
        content.pack(fill="both", expand=True, padx=42, pady=38)

        self.brand(content).pack(anchor="w", pady=(5, 65))

        self.label(
            content, "BEYOND ORDINARY",
            size=8, color=C["gold_light"], weight="bold"
        ).pack(anchor="w", pady=(0, 17))

        self.label(
            content, "Precision in",
            size=27, weight="bold"
        ).pack(anchor="w")

        self.label(
            content, "every operation.",
            size=27, color=C["gold_light"], weight="bold"
        ).pack(anchor="w")

        tk.Frame(
            content, bg=C["gold_dim"], width=52, height=2
        ).pack(anchor="w", pady=25)

        for line in (
            "A centralized environment for",
            "laboratory resources, access and",
            "equipment accountability.",
        ):
            self.label(
                content, line, size=10, color=C["ash"]
            ).pack(anchor="w", pady=2)

        self.label(
            content,
            "CONFIDENTIAL  /  AUTHORIZED ACCESS ONLY",
            size=8,
            color=C["muted"],
        ).pack(side="bottom", anchor="w")

        right = tk.Frame(
            composition,
            bg=C["panel"],
            width=425,
            height=535,
            highlightthickness=1,
            highlightbackground=C["border"],
        )
        right.pack(side="left", fill="y")
        right.pack_propagate(False)

        tk.Frame(right, bg=C["red"], height=3).pack(fill="x")

        form = tk.Frame(right, bg=C["panel"])
        form.place(relx=0.5, rely=0.49, anchor="center", width=315)

        self.label(
            form, "IDENTITY VERIFICATION",
            size=8, color=C["gold_light"], weight="bold"
        ).pack(anchor="w")

        self.label(
            form, "Access your workspace",
            size=22, weight="bold"
        ).pack(anchor="w", pady=(12, 7))

        self.label(
            form,
            "Authenticate using your registered credentials.",
            size=9,
            color=C["muted"],
        ).pack(anchor="w", pady=(0, 35))

        self.label(
            form, "REGISTRATION NUMBER",
            size=8, color=C["ash"], weight="bold"
        ).pack(anchor="w", pady=(0, 9))

        self.reg_entry = self.entry(form)
        self.reg_entry.pack(fill="x", ipady=13)

        self.label(
            form, "PASSWORD",
            size=8, color=C["ash"], weight="bold"
        ).pack(anchor="w", pady=(23, 9))

        self.password_entry = self.entry(form, show="•")
        self.password_entry.pack(fill="x", ipady=13)

        self.password_entry.bind(
            "<Return>", lambda event: self.login()
        )

        self.login_button = self.button(
            form, "AUTHENTICATE", self.login
        )
        self.login_button.pack(fill="x", pady=(32, 15))

        self.login_status = self.label(
            form, "", size=9, color=C["red_light"]
        )
        self.login_status.pack(anchor="w")

        self.label(
            form, "YOUR SESSION IS PROTECTED",
            size=8, color=C["muted"]
        ).pack(anchor="center", pady=(35, 0))

        self.reg_entry.focus_set()

    # ========================================================
    # NETWORKING
    # ========================================================

    def run_network_task(self, action, data, callback):
        if self.busy:
            return

        self.busy = True

        def worker():
            try:
                if self.client is None:
                    self.client = NetworkClient(
                        self.host, self.port
                    )
                    self.client.connect()

                response = self.client.send_request(
                    action,
                    data=data,
                    token=self.token,
                )

                def finish():
                    self.busy = False
                    callback(response)

                self.root.after(0, finish)

            except Exception as exc:
                def finish_error(error=str(exc)):
                    self.busy = False
                    self.network_error(error)

                self.root.after(0, finish_error)

        threading.Thread(target=worker, daemon=True).start()

    def reset_busy(self):
        self.busy = False

    def network_error(self, error):
        self.busy = False

        if self.client:
            try:
                self.client.disconnect()
            except Exception:
                pass
            self.client = None

        if hasattr(self, "login_status"):
            self.login_status.config(
                text="Unable to connect. Check the server.",
                fg=C["red_light"],
            )

            if hasattr(self, "login_button"):
                self.login_button.config(
                    text="AUTHENTICATE",
                    state="normal",
                )
        else:
            messagebox.showerror("Connection Error", error)

    # ========================================================
    # LOGIN ACTION
    # ========================================================

    def login(self):
        reg_no = self.reg_entry.get().strip()
        password = self.password_entry.get()

        if not reg_no or not password:
            self.login_status.config(
                text="Please complete both fields.",
                fg=C["red_light"],
            )
            return

        self.login_button.config(
            text="AUTHENTICATING...",
            state="disabled",
        )

        self.login_status.config(
            text="Verifying credentials...",
            fg=C["gold_light"],
        )

        self.run_network_task(
            "LOGIN",
            {"reg_no": reg_no, "password": password},
            self.handle_login,
        )

    def handle_login(self, response):
        self.login_button.config(
            text="AUTHENTICATE",
            state="normal",
        )

        if not response.get("success"):
            self.login_status.config(
                text=response.get("error", "Authentication failed."),
                fg=C["red_light"],
            )
            return

        result = response["data"]
        self.token = result["token"]
        self.current_user = result["user"]

        self.show_dashboard()

    # ========================================================
    # ROLE-BASED NAVIGATION
    # ========================================================

    def navigation_items(self):
        if self.current_user["role"] == "student":
            return [
                "Overview",
                "Equipment Inventory",
                "Request Equipment",
                "My Requests",
                "My Issued Items",
            ]

        return [
            "Overview",
            "Equipment Inventory",
            "Pending Requests",
            "Issue & Return",
            "Records",
        ]

    def show_dashboard(self, page="Overview"):
        self.current_page = page
        self.clear_screen()

        user = self.current_user
        role = user["role"].upper()

        shell = tk.Frame(self.root, bg=C["bg"])
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(
            shell, bg=C["sidebar"], width=235
        )
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        self.brand(sidebar, compact=True).pack(
            anchor="w", padx=22, pady=(27, 27)
        )

        tk.Frame(
            sidebar, bg=C["border"], height=1
        ).pack(fill="x", padx=18)

        self.label(
            sidebar, "WORKSPACE",
            size=8, color=C["muted"], weight="bold"
        ).pack(anchor="w", padx=23, pady=(30, 12))

        for item in self.navigation_items():
            self.sidebar_item(sidebar, item)

        footer = tk.Frame(sidebar, bg=C["sidebar"])
        footer.pack(side="bottom", fill="x", padx=20, pady=22)

        tk.Frame(
            footer, bg=C["border"], height=1
        ).pack(fill="x", pady=(0, 15))

        self.label(
            footer, user["full_name"],
            size=10, weight="bold"
        ).pack(anchor="w")

        self.label(
            footer, role,
            size=8, color=C["gold_light"]
        ).pack(anchor="w", pady=(4, 13))

        self.button(
            footer, "SIGN OUT", self.logout, color=C["red"]
        ).pack(fill="x")

        self.main_area = tk.Frame(shell, bg=C["bg"])
        self.main_area.pack(
            side="left", fill="both", expand=True
        )

        topbar = tk.Frame(
            self.main_area, bg=C["panel"], height=70
        )
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        self.page_heading = self.label(
            topbar, page.upper(),
            size=9, color=C["gold_light"], weight="bold"
        )
        self.page_heading.pack(side="left", padx=30)

        self.label(
            topbar, f"{role} WORKSPACE",
            size=8, color=C["muted"]
        ).pack(side="right", padx=30)

        self.page_body = tk.Frame(
            self.main_area, bg=C["bg"]
        )
        self.page_body.pack(
            fill="both", expand=True, padx=34, pady=30
        )

        renderers = {
            "Overview": self.render_overview,
            "Equipment Inventory": self.render_inventory,
            "Request Equipment": self.render_request_equipment,
            "My Requests": self.render_my_requests,
            "My Issued Items": self.render_my_issued_items,
            "Pending Requests": self.render_pending_requests,
            "Issue & Return": self.render_issue_return,
            "Records": self.render_records,
        }

        renderer = renderers.get(page)

        if renderer:
            renderer()
        else:
            self.render_overview()

    def sidebar_item(self, parent, text):
        active = self.current_page == text
        bg = "#211A10" if active else C["sidebar"]
        fg = C["gold_light"] if active else C["ash"]

        item = tk.Frame(parent, bg=bg)
        item.pack(fill="x", padx=12, pady=3)

        if active:
            tk.Frame(
                item, bg=C["gold"], width=3
            ).pack(side="left", fill="y")

        label = tk.Label(
            item,
            text=text,
            bg=bg,
            fg=fg,
            font=(
                "Helvetica Neue", 9,
                "bold" if active else "normal"
            ),
            anchor="w",
            padx=15,
            pady=12,
            cursor="hand2",
        )
        label.pack(fill="x")

        label.bind(
            "<Button-1>",
            lambda event, p=text: self.navigate(p),
        )

        item.bind(
            "<Button-1>",
            lambda event, p=text: self.navigate(p),
        )

    def navigate(self, page):
        if self.busy:
            return

        if page not in self.navigation_items():
            return

        self.show_dashboard(page)

    # ========================================================
    # PAGE HEADERS AND CARDS
    # ========================================================

    def page_intro(self, eyebrow, title, description):
        body = self.page_body

        self.label(
            body, eyebrow,
            size=8, color=C["gold_light"], weight="bold"
        ).pack(anchor="w")

        self.label(
            body, title,
            size=24, weight="bold"
        ).pack(anchor="w", pady=(7, 5))

        self.label(
            body, description,
            size=9, color=C["muted"]
        ).pack(anchor="w", pady=(0, 22))

    def stat_card(self, parent, heading, value, description, accent):
        card = tk.Frame(
            parent,
            bg=C["panel"],
            highlightthickness=1,
            highlightbackground=C["border"],
        )

        content = tk.Frame(card, bg=C["panel"])
        content.pack(fill="both", padx=17, pady=19)

        self.label(
            content, heading,
            size=8, color=C["muted"], weight="bold"
        ).pack(anchor="w")

        self.label(
            content, value,
            size=23, color=accent, weight="bold"
        ).pack(anchor="w", pady=(12, 5))

        self.label(
            content, description,
            size=8, color=C["ash"]
        ).pack(anchor="w")

        return card

    # ========================================================
    # OVERVIEW
    # ========================================================

    def render_overview(self):
        body = self.page_body
        user = self.current_user
        role = user["role"]

        self.page_intro(
            "SYSTEM ACCESS",
            f"Welcome, {user['full_name']}",
            "Your laboratory management workspace.",
        )

        self.label(
            body, "SYSTEM OVERVIEW",
            size=9, color=C["gold_light"], weight="bold"
        ).pack(anchor="w", pady=(0, 13))

        cards = tk.Frame(body, bg=C["bg"])
        cards.pack(fill="x")

        self.overview_values = {}

        if role == "student":
            definitions = [
                ("active", "MY ACTIVE ISSUES", "—",
                 "Items currently borrowed", C["gold_light"]),
                ("due", "NEXT DUE DATE", "—",
                 "Nearest return deadline", C["blue_light"]),
                ("requests", "PENDING REQUESTS", "—",
                 "Awaiting staff review", C["green_light"]),
            ]
        else:
            definitions = [
                ("inventory", "EQUIPMENT INVENTORY", "—",
                 "Registered equipment", C["gold_light"]),
                ("pending", "PENDING REQUESTS", "—",
                 "Awaiting approval", C["blue_light"]),
                ("issues", "ACTIVE ISSUES", "—",
                 "Currently issued items", C["green_light"]),
            ]

        for index, (key, heading, value, description, accent) in enumerate(definitions):
            card = self.stat_card(
                cards, heading, value, description, accent
            )
            card.pack(
                side="left", fill="both", expand=True,
                padx=(0, 9) if index == 0 else
                ((9, 0) if index == 2 else 9),
            )

            self.overview_values[key] = card.winfo_children()[0].winfo_children()[1]

        panel = tk.Frame(
            body, bg=C["panel"],
            highlightthickness=1,
            highlightbackground=C["border"],
        )
        panel.pack(fill="x", pady=(27, 0))

        content = tk.Frame(panel, bg=C["panel"])
        content.pack(fill="x", padx=25, pady=25)

        if role == "student":
            title = "STUDENT RESOURCE ACCESS"
            message = (
                "Browse laboratory equipment, submit borrowing requests "
                "and track your issued items."
            )
            action_text = "BROWSE EQUIPMENT"
            action = lambda: self.navigate("Equipment Inventory")
            self.load_student_overview()
        else:
            title = "STAFF MANAGEMENT WORKSPACE"
            message = (
                "Manage laboratory resources and review student "
                "equipment requests."
            )
            action_text = "REVIEW PENDING REQUESTS"
            action = lambda: self.navigate("Pending Requests")
            self.load_staff_overview()

        self.label(
            content, title,
            size=9, color=C["green_light"], weight="bold"
        ).pack(anchor="w")

        self.label(
            content, message,
            size=10, color=C["ash"]
        ).pack(anchor="w", pady=(12, 5))

        self.button(
            content, action_text, action
        ).pack(anchor="w", pady=(20, 0))

    def update_overview_value(self, key, value):
        widget = self.overview_values.get(key)

        if widget and widget.winfo_exists():
            widget.config(text=str(value))

    def load_student_overview(self):
        self.run_network_task(
            "MY_ISSUES", {}, self.handle_student_overview_issues
        )

    def handle_student_overview_issues(self, response):
        if not response.get("success"):
            return

        if self.current_page != "Overview":
            return

        issues = response.get("data", [])
        today = date.today()

        active = [
            item for item in issues
            if item["return_date"] is None
        ]

        future_dates = [
            item["due_date"] for item in active
            if date.fromisoformat(item["due_date"]) >= today
        ]

        next_due = min(future_dates) if future_dates else "—"

        self.update_overview_value("active", len(active))
        self.update_overview_value("due", next_due)

        self.run_network_task(
            "MY_REQUESTS", {}, self.handle_student_overview_requests
        )

    def handle_student_overview_requests(self, response):
        if not response.get("success"):
            return

        if self.current_page != "Overview":
            return

        pending = sum(
            1 for request in response.get("data", [])
            if request["status"] == "pending"
        )

        self.update_overview_value("requests", pending)

    def load_staff_overview(self):
        self.run_network_task(
            "LIST_EQUIPMENT", {}, self.handle_staff_overview_equipment
        )

    def handle_staff_overview_equipment(self, response):
        if not response.get("success"):
            return

        if self.current_page != "Overview":
            return

        self.update_overview_value(
            "inventory", len(response.get("data", []))
        )

        self.run_network_task(
            "LIST_REQUESTS",
            {"status": "pending"},
            self.handle_staff_overview_requests,
        )

    def handle_staff_overview_requests(self, response):
        if not response.get("success"):
            return

        if self.current_page != "Overview":
            return

        self.update_overview_value(
            "pending", len(response.get("data", []))
        )

        self.run_network_task(
            "LIST_ISSUES", {},
            self.handle_staff_overview_issues
        )

    def handle_staff_overview_issues(self, response):
        if not response.get("success"):
            return

        if self.current_page != "Overview":
            return

        active = sum(
            1 for issue in response.get("data", [])
            if issue["return_date"] is None
        )

        self.update_overview_value("issues", active)

    # ========================================================
    # TREEVIEW HELPER
    # ========================================================

    def create_table(self, parent, columns, headings):
        frame = tk.Frame(
            parent,
            bg=C["panel"],
            highlightthickness=1,
            highlightbackground=C["border"],
        )
        frame.pack(fill="both", expand=True)

        table = ttk.Treeview(
            frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )

        for column, heading, width in headings:
            table.heading(column, text=heading)
            table.column(column, width=width, anchor="center")

        scrollbar = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=table.yview,
            style="Dark.Vertical.TScrollbar",
        )

        table.configure(yscrollcommand=scrollbar.set)

        table.pack(
            side="left", fill="both", expand=True,
            padx=(10, 0), pady=10
        )
        scrollbar.pack(
            side="right", fill="y",
            padx=(0, 8), pady=10
        )

        return table

    # ========================================================
    # EQUIPMENT INVENTORY
    # ========================================================

    def render_inventory(self):
        body = self.page_body
        is_staff = self.current_user["role"] == "staff"

        self.page_intro(
            "RESOURCE MANAGEMENT",
            "Equipment Inventory",
            "Browse and search laboratory equipment.",
        )

        toolbar = tk.Frame(body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 18))

        search_area = tk.Frame(toolbar, bg=C["bg"])
        search_area.pack(side="left", fill="x", expand=True)

        self.search_entry = self.entry(search_area)
        self.search_entry.pack(
            side="left", fill="x", expand=True,
            ipady=10, padx=(0, 9)
        )

        self.search_entry.bind(
            "<Return>", lambda event: self.search_equipment()
        )

        self.button(
            search_area, "SEARCH",
            self.search_equipment, color=C["blue"]
        ).pack(side="left", padx=(0, 7))

        self.button(
            search_area, "RESET",
            self.load_equipment, color=C["panel2"]
        ).pack(side="left")

        if is_staff:
            self.button(
                toolbar, "+ ADD EQUIPMENT",
                self.add_equipment_dialog
            ).pack(side="right", padx=(12, 0))

        summary = tk.Frame(
            body, bg=C["panel"],
            highlightthickness=1,
            highlightbackground=C["border"],
        )
        summary.pack(fill="x", pady=(0, 15))

        summary_content = tk.Frame(summary, bg=C["panel"])
        summary_content.pack(fill="x", padx=18, pady=15)

        self.inventory_count = self.label(
            summary_content,
            "EQUIPMENT RECORDS  /  LOADING...",
            size=8, color=C["gold_light"], weight="bold"
        )
        self.inventory_count.pack(side="left")

        self.inventory_status = self.label(
            summary_content,
            "CONNECTED TO DATABASE",
            size=8, color=C["green_light"]
        )
        self.inventory_status.pack(side="right")

        columns = (
            "equipment_id", "name", "category",
            "total_qty", "available_qty"
        )

        headings = [
            ("equipment_id", "ID", 65),
            ("name", "EQUIPMENT NAME", 260),
            ("category", "CATEGORY", 180),
            ("total_qty", "TOTAL", 110),
            ("available_qty", "AVAILABLE", 120),
        ]

        self.inventory_table = self.create_table(
            body, columns, headings
        )

        if is_staff:
            actions = tk.Frame(body, bg=C["bg"])
            actions.pack(fill="x", pady=(15, 0))

            self.button(
                actions, "UPDATE SELECTED",
                self.update_equipment_dialog,
                color=C["blue"]
            ).pack(side="left", padx=(0, 9))

            self.button(
                actions, "DELETE SELECTED",
                self.delete_equipment,
                color=C["red"]
            ).pack(side="left")

        self.load_equipment()

    def load_equipment(self):
        if self.busy or self.current_page != "Equipment Inventory":
            return

        self.inventory_status.config(
            text="RETRIEVING RECORDS...",
            fg=C["gold_light"],
        )

        self.run_network_task(
            "LIST_EQUIPMENT", {}, self.handle_equipment_loaded
        )

    def handle_equipment_loaded(self, response):
        if self.current_page != "Equipment Inventory":
            return

        if not response.get("success"):
            messagebox.showerror(
                "Inventory Error",
                response.get("error", "Unable to retrieve equipment."),
            )
            return

        self.display_equipment(response.get("data", []))

    def search_equipment(self):
        if self.busy:
            return

        search_text = self.search_entry.get().strip()

        if not search_text:
            self.load_equipment()
            return

        self.inventory_status.config(
            text="SEARCHING RECORDS...",
            fg=C["gold_light"],
        )

        self.run_network_task(
            "SEARCH_EQUIPMENT",
            {"search_text": search_text},
            self.handle_equipment_loaded,
        )

    def display_equipment(self, equipment):
        self.equipment_data = equipment

        for item in self.inventory_table.get_children():
            self.inventory_table.delete(item)

        for item in equipment:
            self.inventory_table.insert(
                "", "end",
                values=(
                    item["equipment_id"],
                    item["name"],
                    item["category"],
                    item["total_qty"],
                    item["available_qty"],
                ),
            )

        self.inventory_count.config(
            text=f"EQUIPMENT RECORDS  /  {len(equipment)}"
        )

        self.inventory_status.config(
            text="DATABASE SYNCHRONIZED",
            fg=C["green_light"],
        )

    def get_selected_equipment(self):
        selection = self.inventory_table.selection()

        if not selection:
            messagebox.showwarning(
                "No Selection",
                "Please select an equipment record first.",
            )
            return None

        values = self.inventory_table.item(
            selection[0], "values"
        )

        return {
            "equipment_id": int(values[0]),
            "name": values[1],
            "category": values[2],
            "total_qty": int(values[3]),
            "available_qty": int(values[4]),
        }

    # ========================================================
    # EQUIPMENT ADD / UPDATE DIALOG
    # ========================================================

    def equipment_dialog(self, title, existing=None):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("440x390")
        dialog.resizable(False, False)
        dialog.configure(bg=C["panel"])
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Frame(
            dialog, bg=C["gold"], height=3
        ).pack(fill="x")

        content = tk.Frame(dialog, bg=C["panel"])
        content.pack(fill="both", expand=True, padx=30, pady=25)

        self.label(
            content, "EQUIPMENT MANAGEMENT",
            size=8, color=C["gold_light"], weight="bold"
        ).pack(anchor="w")

        self.label(
            content, title, size=20, weight="bold"
        ).pack(anchor="w", pady=(8, 22))

        fields = {}

        initial = {
            "Equipment Name": existing["name"] if existing else "",
            "Category": existing["category"] if existing else "",
            "Total Quantity": str(existing["total_qty"]) if existing else "",
        }

        for name, value in initial.items():
            self.label(
                content, name.upper(),
                size=8, color=C["ash"], weight="bold"
            ).pack(anchor="w", pady=(8, 7))

            field = self.entry(content)
            field.pack(fill="x", ipady=9)
            field.insert(0, value)
            fields[name] = field

        def submit():
            name = fields["Equipment Name"].get().strip()
            category = fields["Category"].get().strip()
            quantity_text = fields["Total Quantity"].get().strip()

            if not name or not category or not quantity_text:
                messagebox.showwarning(
                    "Validation", "All fields are required.",
                    parent=dialog
                )
                return

            try:
                quantity = int(quantity_text)
            except ValueError:
                messagebox.showwarning(
                    "Validation", "Quantity must be a whole number.",
                    parent=dialog
                )
                return

            if quantity <= 0:
                messagebox.showwarning(
                    "Validation", "Quantity must be greater than zero.",
                    parent=dialog
                )
                return

            dialog.destroy()

            if existing:
                self.perform_update(
                    existing["equipment_id"],
                    name, category, quantity
                )
            else:
                self.perform_add(name, category, quantity)

        self.button(
            content, "SAVE EQUIPMENT", submit
        ).pack(fill="x", pady=(22, 0))

        dialog.bind("<Return>", lambda event: submit())

    def add_equipment_dialog(self):
        if self.current_user["role"] == "staff":
            self.equipment_dialog("Add New Equipment")

    def perform_add(self, name, category, quantity):
        self.run_network_task(
            "ADD_EQUIPMENT",
            {
                "name": name,
                "category": category,
                "total_qty": quantity,
            },
            self.handle_equipment_mutation,
        )

    def update_equipment_dialog(self):
        if self.current_user["role"] != "staff":
            return

        equipment = self.get_selected_equipment()

        if equipment:
            self.equipment_dialog(
                "Update Equipment", existing=equipment
            )

    def perform_update(self, equipment_id, name, category, quantity):
        self.run_network_task(
            "UPDATE_EQUIPMENT",
            {
                "equipment_id": equipment_id,
                "name": name,
                "category": category,
                "total_qty": quantity,
            },
            self.handle_equipment_mutation,
        )

    def delete_equipment(self):
        if self.current_user["role"] != "staff":
            return

        equipment = self.get_selected_equipment()

        if not equipment:
            return

        confirmed = messagebox.askyesno(
            "Confirm Deletion",
            f"Delete '{equipment['name']}'?\n\n"
            "Equipment with issue history cannot be deleted.",
        )

        if confirmed:
            self.run_network_task(
                "DELETE_EQUIPMENT",
                {"equipment_id": equipment["equipment_id"]},
                self.handle_equipment_mutation,
            )

    def handle_equipment_mutation(self, response):
        if not response.get("success"):
            messagebox.showerror(
                "Operation Failed",
                response.get("error", "Operation failed."),
            )
            return

        data = response.get("data", {})
        message = (
            data.get("message", "Operation completed successfully.")
            if isinstance(data, dict)
            else "Operation completed successfully."
        )

        messagebox.showinfo("X-TRIAD", message)

        if self.current_page == "Equipment Inventory":
            self.root.after(100, self.load_equipment)

    # ========================================================
    # STUDENT: REQUEST EQUIPMENT
    # ========================================================

    def render_request_equipment(self):
        self.page_intro(
            "STUDENT SERVICES",
            "Request Equipment",
            "Select laboratory equipment and submit a borrowing request.",
        )

        toolbar = tk.Frame(self.page_body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 15))

        self.request_inventory_status = self.label(
            toolbar,
            "SELECT AN EQUIPMENT RECORD TO REQUEST IT.",
            size=8,
            color=C["muted"],
        )
        self.request_inventory_status.pack(side="left")

        self.button(
            toolbar, "REFRESH",
            self.load_request_equipment,
            color=C["blue"],
        ).pack(side="right")

        columns = (
            "equipment_id", "name", "category",
            "total_qty", "available_qty"
        )

        headings = [
            ("equipment_id", "ID", 65),
            ("name", "EQUIPMENT NAME", 260),
            ("category", "CATEGORY", 180),
            ("total_qty", "TOTAL", 110),
            ("available_qty", "AVAILABLE", 120),
        ]

        self.request_equipment_table = self.create_table(
            self.page_body, columns, headings
        )

        actions = tk.Frame(self.page_body, bg=C["bg"])
        actions.pack(fill="x", pady=(15, 0))

        self.button(
            actions,
            "SUBMIT BORROWING REQUEST",
            self.submit_equipment_request,
        ).pack(side="left")

        self.load_request_equipment()

    def load_request_equipment(self):
        if self.busy or self.current_page != "Request Equipment":
            return

        self.run_network_task(
            "LIST_EQUIPMENT", {},
            self.handle_request_equipment_loaded
        )

    def handle_request_equipment_loaded(self, response):
        if self.current_page != "Request Equipment":
            return

        if not response.get("success"):
            messagebox.showerror(
                "Equipment Error",
                response.get("error", "Unable to load equipment."),
            )
            return

        table = self.request_equipment_table

        for row in table.get_children():
            table.delete(row)

        for item in response.get("data", []):
            table.insert(
                "", "end",
                values=(
                    item["equipment_id"],
                    item["name"],
                    item["category"],
                    item["total_qty"],
                    item["available_qty"],
                ),
            )

    def submit_equipment_request(self):
        if self.current_user["role"] != "student":
            return

        selection = self.request_equipment_table.selection()

        if not selection:
            messagebox.showwarning(
                "No Selection",
                "Select an equipment record first.",
            )
            return

        values = self.request_equipment_table.item(
            selection[0], "values"
        )

        equipment_id = int(values[0])
        equipment_name = values[1]
        available = int(values[4])

        if available <= 0:
            messagebox.showwarning(
                "Unavailable",
                "This equipment currently has no available stock.",
            )
            return

        confirmed = messagebox.askyesno(
            "Confirm Request",
            f"Submit a borrowing request for {equipment_name}?\n\n"
            "The request must be approved by laboratory staff.",
        )

        if not confirmed:
            return

        self.run_network_task(
            "REQUEST_EQUIPMENT",
            {"equipment_id": equipment_id},
            self.handle_request_submitted,
        )

    def handle_request_submitted(self, response):
        if not response.get("success"):
            messagebox.showerror(
                "Request Failed",
                response.get("error", "Unable to submit request."),
            )
            return

        data = response.get("data", {})

        messagebox.showinfo(
            "Request Submitted",
            data.get(
                "message",
                "Your equipment request was submitted."
            ),
        )

        self.show_dashboard("My Requests")

    # ========================================================
    # STUDENT: MY REQUESTS
    # ========================================================

    def render_my_requests(self):
        self.page_intro(
            "STUDENT SERVICES",
            "My Requests",
            "Track the status of your equipment borrowing requests.",
        )

        toolbar = tk.Frame(self.page_body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 15))

        self.my_requests_status = self.label(
            toolbar,
            "REQUEST HISTORY",
            size=8,
            color=C["muted"],
        )
        self.my_requests_status.pack(side="left")

        self.button(
            toolbar, "REFRESH",
            self.load_my_requests,
            color=C["blue"],
        ).pack(side="right")

        columns = (
            "request_id", "equipment", "category",
            "request_date", "status", "decision"
        )

        headings = [
            ("request_id", "REQUEST ID", 90),
            ("equipment", "EQUIPMENT", 190),
            ("category", "CATEGORY", 140),
            ("request_date", "REQUEST DATE", 150),
            ("status", "STATUS", 120),
            ("decision", "STAFF NOTE", 220),
        ]

        self.my_requests_table = self.create_table(
            self.page_body, columns, headings
        )

        self.load_my_requests()

    def load_my_requests(self):
        if self.busy or self.current_page != "My Requests":
            return

        self.run_network_task(
            "MY_REQUESTS", {}, self.handle_my_requests_loaded
        )

    def handle_my_requests_loaded(self, response):
        if self.current_page != "My Requests":
            return

        if not response.get("success"):
            messagebox.showerror(
                "Request Error",
                response.get("error", "Unable to load requests."),
            )
            return

        table = self.my_requests_table

        for row in table.get_children():
            table.delete(row)

        requests = response.get("data", [])
        self.request_data = requests

        for item in requests:
            table.insert(
                "", "end",
                values=(
                    item["request_id"],
                    item["equipment_name"],
                    item["category"],
                    item["request_date"],
                    item["status"].upper(),
                    item.get("decision_note") or "—",
                ),
            )

        self.my_requests_status.config(
            text=f"TOTAL REQUESTS  /  {len(requests)}"
        )

    # ========================================================
    # STUDENT: MY ISSUED ITEMS
    # ========================================================

    def render_my_issued_items(self):
        self.page_intro(
            "STUDENT SERVICES",
            "My Issued Items",
            "View equipment issued to you, due dates and return history.",
        )

        toolbar = tk.Frame(self.page_body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 15))

        self.my_issues_status = self.label(
            toolbar, "ISSUE HISTORY",
            size=8, color=C["muted"]
        )
        self.my_issues_status.pack(side="left")

        self.button(
            toolbar, "REFRESH",
            self.load_my_issued_items,
            color=C["blue"],
        ).pack(side="right")

        columns = (
            "issue_id", "equipment", "category",
            "issue_date", "due_date", "status"
        )

        headings = [
            ("issue_id", "ISSUE ID", 80),
            ("equipment", "EQUIPMENT", 190),
            ("category", "CATEGORY", 140),
            ("issue_date", "ISSUE DATE", 145),
            ("due_date", "DUE DATE", 145),
            ("status", "RETURN STATUS", 140),
        ]

        self.my_issues_table = self.create_table(
            self.page_body, columns, headings
        )

        self.load_my_issued_items()

    def load_my_issued_items(self):
        if self.busy or self.current_page != "My Issued Items":
            return

        self.run_network_task(
            "MY_ISSUES", {}, self.handle_my_issued_items_loaded
        )

    def handle_my_issued_items_loaded(self, response):
        if self.current_page != "My Issued Items":
            return

        if not response.get("success"):
            messagebox.showerror(
                "Issue Error",
                response.get("error", "Unable to load issue history."),
            )
            return

        table = self.my_issues_table

        for row in table.get_children():
            table.delete(row)

        issues = response.get("data", [])
        self.issue_data = issues
        today = date.today()

        for item in issues:
            if item["return_date"]:
                status = "RETURNED"
            elif date.fromisoformat(item["due_date"]) < today:
                status = "OVERDUE"
            else:
                status = "ACTIVE"

            table.insert(
                "", "end",
                values=(
                    item["issue_id"],
                    item["equipment_name"],
                    item["category"],
                    item["issue_date"],
                    item["due_date"],
                    status,
                ),
            )

        self.my_issues_status.config(
            text=f"TOTAL ISSUE RECORDS  /  {len(issues)}"
        )

    # ========================================================
    # STAFF: PENDING REQUESTS
    # ========================================================

    def render_pending_requests(self):
        self.page_intro(
            "STAFF MANAGEMENT",
            "Pending Equipment Requests",
            "Review student borrowing requests and approve or reject them.",
        )

        toolbar = tk.Frame(self.page_body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 15))

        self.pending_status = self.label(
            toolbar,
            "AWAITING STAFF REVIEW",
            size=8,
            color=C["muted"],
        )
        self.pending_status.pack(side="left")

        self.button(
            toolbar, "REFRESH",
            self.load_pending_requests,
            color=C["blue"],
        ).pack(side="right")

        columns = (
            "request_id", "reg_no", "student",
            "equipment", "category", "request_date"
        )

        headings = [
            ("request_id", "REQUEST ID", 90),
            ("reg_no", "REGISTRATION", 135),
            ("student", "STUDENT NAME", 180),
            ("equipment", "EQUIPMENT", 180),
            ("category", "CATEGORY", 130),
            ("request_date", "REQUEST DATE", 150),
        ]

        self.pending_table = self.create_table(
            self.page_body, columns, headings
        )

        actions = tk.Frame(self.page_body, bg=C["bg"])
        actions.pack(fill="x", pady=(15, 0))

        self.button(
            actions, "APPROVE & ISSUE",
            self.approve_selected_request,
            color=C["gold"],
        ).pack(side="left", padx=(0, 9))

        self.button(
            actions, "REJECT REQUEST",
            self.reject_selected_request,
            color=C["red"],
        ).pack(side="left")

        self.load_pending_requests()

    def load_pending_requests(self):
        if self.busy or self.current_page != "Pending Requests":
            return

        self.run_network_task(
            "LIST_REQUESTS",
            {"status": "pending"},
            self.handle_pending_requests_loaded,
        )

    def handle_pending_requests_loaded(self, response):
        if self.current_page != "Pending Requests":
            return

        if not response.get("success"):
            messagebox.showerror(
                "Request Error",
                response.get("error", "Unable to load pending requests."),
            )
            return

        requests = response.get("data", [])
        self.request_data = requests

        table = self.pending_table

        for row in table.get_children():
            table.delete(row)

        for item in requests:
            table.insert(
                "", "end",
                values=(
                    item["request_id"],
                    item["reg_no"],
                    item["full_name"],
                    item["equipment_name"],
                    item["category"],
                    item["request_date"],
                ),
            )

        self.pending_status.config(
            text=f"PENDING REQUESTS  /  {len(requests)}"
        )

    def get_selected_request_id(self):
        selection = self.pending_table.selection()

        if not selection:
            messagebox.showwarning(
                "No Selection",
                "Select a pending request first.",
            )
            return None

        values = self.pending_table.item(
            selection[0], "values"
        )

        return int(values[0])

    def approve_selected_request(self):
        if self.current_user["role"] != "staff":
            return

        request_id = self.get_selected_request_id()

        if request_id is None:
            return

        confirmed = messagebox.askyesno(
            "Approve Request",
            "Approve this request and issue the equipment?\n\n"
            "Available inventory will decrease by one.",
        )

        if not confirmed:
            return

        self.run_network_task(
            "REVIEW_REQUEST",
            {
                "request_id": request_id,
                "decision": "approved",
                "decision_note": "Approved by laboratory staff.",
            },
            self.handle_request_decision,
        )

    def reject_selected_request(self):
        if self.current_user["role"] != "staff":
            return

        request_id = self.get_selected_request_id()

        if request_id is None:
            return

        confirmed = messagebox.askyesno(
            "Reject Request",
            "Are you sure you want to reject this request?",
        )

        if not confirmed:
            return

        self.run_network_task(
            "REVIEW_REQUEST",
            {
                "request_id": request_id,
                "decision": "rejected",
                "decision_note": "Request rejected by laboratory staff.",
            },
            self.handle_request_decision,
        )

    def handle_request_decision(self, response):
        if not response.get("success"):
            messagebox.showerror(
                "Request Decision Failed",
                response.get("error", "Unable to process request."),
            )
            return

        data = response.get("data", {})

        messagebox.showinfo(
            "X-TRIAD",
            data.get("message", "Request processed successfully."),
        )

        if self.current_page == "Pending Requests":
            self.root.after(100, self.load_pending_requests)

    # ========================================================
    # STAFF: ISSUE & RETURN
    # ========================================================

    def render_issue_return(self):
        self.page_intro(
            "STAFF MANAGEMENT",
            "Issue & Return",
            "Issue equipment to registered students and process returns.",
        )

        form_panel = tk.Frame(
            self.page_body,
            bg=C["panel"],
            highlightthickness=1,
            highlightbackground=C["border"],
        )
        form_panel.pack(fill="x", pady=(0, 18))

        form = tk.Frame(form_panel, bg=C["panel"])
        form.pack(fill="x", padx=20, pady=18)

        self.label(
            form, "ISSUE EQUIPMENT",
            size=9, color=C["gold_light"], weight="bold"
        ).pack(anchor="w", pady=(0, 14))

        fields = tk.Frame(form, bg=C["panel"])
        fields.pack(fill="x")

        student_area = tk.Frame(fields, bg=C["panel"])
        student_area.pack(
            side="left", fill="x", expand=True, padx=(0, 12)
        )

        equipment_area = tk.Frame(fields, bg=C["panel"])
        equipment_area.pack(
            side="left", fill="x", expand=True, padx=(12, 0)
        )

        self.label(
            student_area, "STUDENT DATABASE ID",
            size=8, color=C["ash"], weight="bold"
        ).pack(anchor="w", pady=(0, 7))

        self.issue_student_entry = self.entry(student_area)
        self.issue_student_entry.pack(fill="x", ipady=10)

        self.label(
            equipment_area, "EQUIPMENT ID",
            size=8, color=C["ash"], weight="bold"
        ).pack(anchor="w", pady=(0, 7))

        self.issue_equipment_entry = self.entry(equipment_area)
        self.issue_equipment_entry.pack(fill="x", ipady=10)

        self.label(
            form,
            "Enter numeric database IDs. The borrowing period is 7 days.",
            size=8, color=C["muted"]
        ).pack(anchor="w", pady=(12, 14))

        self.button(
            form, "ISSUE EQUIPMENT",
            self.submit_manual_issue,
            color=C["gold"],
        ).pack(anchor="w")

        toolbar = tk.Frame(self.page_body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 12))

        self.issue_return_status = self.label(
            toolbar, "ACTIVE EQUIPMENT ISSUES",
            size=8, color=C["muted"]
        )
        self.issue_return_status.pack(side="left")

        self.button(
            toolbar, "REFRESH",
            self.load_issue_return,
            color=C["blue"],
        ).pack(side="right")

        columns = (
            "issue_id", "student", "equipment",
            "category", "issue_date", "due_date"
        )

        headings = [
            ("issue_id", "ISSUE ID", 75),
            ("student", "STUDENT", 155),
            ("equipment", "EQUIPMENT", 175),
            ("category", "CATEGORY", 120),
            ("issue_date", "ISSUE DATE", 120),
            ("due_date", "DUE DATE", 120),
        ]

        self.issue_return_table = self.create_table(
            self.page_body, columns, headings
        )

        actions = tk.Frame(self.page_body, bg=C["bg"])
        actions.pack(fill="x", pady=(14, 0))

        self.button(
            actions, "RETURN SELECTED ITEM",
            self.return_selected_issue,
            color=C["green"],
        ).pack(side="left")

        self.load_issue_return()

    def submit_manual_issue(self):
        if self.current_user["role"] != "staff":
            return

        student_text = self.issue_student_entry.get().strip()
        equipment_text = self.issue_equipment_entry.get().strip()

        if not student_text or not equipment_text:
            messagebox.showwarning(
                "Missing Information",
                "Enter both the student ID and equipment ID.",
            )
            return

        try:
            student_id = int(student_text)
            equipment_id = int(equipment_text)

            if student_id <= 0 or equipment_id <= 0:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                "Invalid IDs",
                "Both IDs must be positive whole numbers.",
            )
            return

        confirmed = messagebox.askyesno(
            "Confirm Equipment Issue",
            f"Issue equipment ID {equipment_id} "
            f"to student ID {student_id}?\n\n"
            "The borrowing period will be 7 days.",
        )

        if not confirmed:
            return

        self.run_network_task(
            "ISSUE_ITEM",
            {
                "student_id": student_id,
                "equipment_id": equipment_id,
            },
            self.handle_manual_issue,
        )

    def handle_manual_issue(self, response):
        if not response.get("success"):
            messagebox.showerror(
                "Issue Failed",
                response.get("error", "Unable to issue equipment."),
            )
            return

        data = response.get("data", {})

        messagebox.showinfo(
            "X-TRIAD",
            f"Equipment issued successfully.\n"
            f"Issue ID: {data.get('issue_id', '—')}",
        )

        self.issue_student_entry.delete(0, "end")
        self.issue_equipment_entry.delete(0, "end")

        self.load_issue_return()

    def load_issue_return(self):
        if self.busy or self.current_page != "Issue & Return":
            return

        self.run_network_task(
            "LIST_ISSUES",
            {"overdue_only": False},
            self.handle_issue_return_loaded,
        )

    def handle_issue_return_loaded(self, response):
        if self.current_page != "Issue & Return":
            return

        if not response.get("success"):
            messagebox.showerror(
                "Issue Records",
                response.get("error", "Unable to load issue records."),
            )
            return

        issues = response.get("data", [])

        active = [
            item for item in issues
            if item["return_date"] is None
        ]

        table = self.issue_return_table

        for row in table.get_children():
            table.delete(row)

        for item in active:
            table.insert(
                "", "end",
                values=(
                    item["issue_id"],
                    item["full_name"],
                    item["equipment_name"],
                    item["category"],
                    item["issue_date"],
                    item["due_date"],
                ),
            )

        self.issue_return_status.config(
            text=f"ACTIVE ISSUES  /  {len(active)}"
        )

    def return_selected_issue(self):
        if self.current_user["role"] != "staff":
            return

        selection = self.issue_return_table.selection()

        if not selection:
            messagebox.showwarning(
                "No Selection",
                "Select an active issue record first.",
            )
            return

        values = self.issue_return_table.item(
            selection[0], "values"
        )

        issue_id = int(values[0])

        confirmed = messagebox.askyesno(
            "Confirm Return",
            f"Mark issue #{issue_id} as returned?\n\n"
            "The equipment will become available again.",
        )

        if not confirmed:
            return

        self.run_network_task(
            "RETURN_ITEM",
            {"issue_id": issue_id},
            self.handle_equipment_returned,
        )

    def handle_equipment_returned(self, response):
        if not response.get("success"):
            messagebox.showerror(
                "Return Failed",
                response.get("error", "Unable to return equipment."),
            )
            return

        data = response.get("data", {})

        messagebox.showinfo(
            "X-TRIAD",
            data.get("message", "Equipment returned successfully."),
        )

        self.load_issue_return()

    # ========================================================
    # STAFF: COMPLETE ISSUE RECORDS
    # ========================================================

    def render_records(self):
        self.page_intro(
            "STAFF MANAGEMENT",
            "Issue Records",
            "Review equipment borrowing history and overdue items.",
        )

        toolbar = tk.Frame(self.page_body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 15))

        self.records_status = self.label(
            toolbar,
            "COMPLETE ISSUE HISTORY",
            size=8, color=C["muted"]
        )
        self.records_status.pack(side="left")

        actions = tk.Frame(toolbar, bg=C["bg"])
        actions.pack(side="right")

        self.button(
            actions, "ALL RECORDS",
            lambda: self.load_records(False),
            color=C["blue"],
        ).pack(side="left", padx=(0, 7))

        self.button(
            actions, "OVERDUE ONLY",
            lambda: self.load_records(True),
            color=C["red"],
        ).pack(side="left", padx=(0, 7))

        self.button(
            actions, "REFRESH",
            lambda: self.load_records(self.records_overdue_only),
            color=C["panel2"],
        ).pack(side="left")

        columns = (
            "issue_id", "reg_no", "student",
            "equipment", "category",
            "issue_date", "due_date", "return_date"
        )

        headings = [
            ("issue_id", "ISSUE ID", 70),
            ("reg_no", "REGISTRATION", 115),
            ("student", "STUDENT", 135),
            ("equipment", "EQUIPMENT", 145),
            ("category", "CATEGORY", 105),
            ("issue_date", "ISSUED", 105),
            ("due_date", "DUE DATE", 105),
            ("return_date", "RETURNED", 105),
        ]

        self.records_table = self.create_table(
            self.page_body, columns, headings
        )

        self.records_overdue_only = False
        self.load_records(False)

    def load_records(self, overdue_only=False):
        if self.busy or self.current_page != "Records":
            return

        self.records_overdue_only = overdue_only

        self.records_status.config(
            text=(
                "RETRIEVING OVERDUE RECORDS..."
                if overdue_only
                else "RETRIEVING COMPLETE ISSUE HISTORY..."
            ),
            fg=C["gold_light"],
        )

        self.run_network_task(
            "LIST_ISSUES",
            {"overdue_only": overdue_only},
            self.handle_records_loaded,
        )

    def handle_records_loaded(self, response):
        if self.current_page != "Records":
            return

        if not response.get("success"):
            messagebox.showerror(
                "Records Error",
                response.get("error", "Unable to retrieve records."),
            )
            return

        issues = response.get("data", [])
        table = self.records_table

        for row in table.get_children():
            table.delete(row)

        today = date.today()

        for item in issues:
            if item["return_date"]:
                status = "RETURNED"
            elif date.fromisoformat(item["due_date"]) < today:
                status = "OVERDUE"
            else:
                status = "ACTIVE"

            table.insert(
                "", "end",
                values=(
                    item["issue_id"],
                    item["reg_no"],
                    item["full_name"],
                    item["equipment_name"],
                    item["category"],
                    item["issue_date"],
                    item["due_date"],
                    item["return_date"] or status,
                ),
            )

        label = (
            "OVERDUE RECORDS"
            if self.records_overdue_only
            else "ISSUE RECORDS"
        )

        self.records_status.config(
            text=f"{label}  /  {len(issues)}",
            fg=C["gold_light"],
        )

    # ========================================================
    # LOGOUT
    # ========================================================

    def logout(self):
        if self.busy:
            return

        if self.client is None:
            self.token = None
            self.current_user = None
            self.show_login()
            return

        self.busy = True

        def worker():
            try:
                response = self.client.send_request(
                    "LOGOUT",
                    token=self.token,
                )

                self.root.after(
                    0, lambda result=response: self.handle_logout(result)
                )

            except Exception as exc:
                self.root.after(
                    0,
                    lambda error=str(exc): self.network_error(error),
                )

        threading.Thread(target=worker, daemon=True).start()

    def handle_logout(self, response):
        self.busy = False

        if not response.get("success"):
            messagebox.showerror(
                "Logout Failed",
                response.get("error", "Unable to log out."),
            )
            return

        if self.client:
            self.client.disconnect()
            self.client = None

        self.token = None
        self.current_user = None

        self.show_login()

    # ========================================================
    # APPLICATION SHUTDOWN
    # ========================================================

    def close_app(self):
        if self.client:
            try:
                self.client.disconnect()
            except Exception:
                pass

        self.root.destroy()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="X-TRIAD Laboratory Management System"
    )

    parser.add_argument("--host", default="192.168.100.39")
    parser.add_argument("--port", type=int, default=5000)

    args = parser.parse_args()

    root = tk.Tk()

    XTriadApp(root, args.host, args.port)

    root.mainloop()


if __name__ == "__main__":
    main()
