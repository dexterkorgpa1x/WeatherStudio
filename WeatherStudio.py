
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox
import json
import urllib.request
import threading

APP_TITLE = "Weather Studio - By Dexter"
SCALE = 2
W, H = 480, 270

DEFAULTS = {
    "bg": "#080C18",
    "border": "#00FFFF",
    "text": "#FFFFFF",
    "temperature": "#FFFF00",
    "accent": "#00FF00",
    "temperatureX": 8,
    "temperatureY": 30,
    "iconX": 143,
    "iconY": 55,
    "pageDuration": 10000,
    "animationInterval": 150,
    "slideDuration": 600,
    "sun": True,
    "clouds": True,
    "rain": True,
    "snow": True
}


def rgb565_to_hex(value):
    try:
        value = int(value)
        r = ((value >> 11) & 31) * 255 // 31
        g = ((value >> 5) & 63) * 255 // 63
        b = (value & 31) * 255 // 31
        return f"#{r:02X}{g:02X}{b:02X}"
    except (TypeError, ValueError):
        return "#FFFFFF"


def hex_to_rgb565(color):
    color = color.lstrip("#")
    r = int(color[0:2], 16)
    g = int(color[2:4], 16)
    b = int(color[4:6], 16)
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


class WeatherStudio:

    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1120x760")
        self.root.minsize(900, 620)

        self.cfg = DEFAULTS.copy()
        self.data = {}
        self.page = 0
        self.dragging = False

        self.build_ui()
        self.draw_preview()

    def build_ui(self):

        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        # LEFT SETTINGS PANEL

        left = ttk.Frame(main, width=350)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        self.scroll = tk.Canvas(left, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            left, orient="vertical", command=self.scroll.yview
        )

        self.panel = ttk.Frame(self.scroll, padding=8)

        self.panel.bind(
            "<Configure>",
            lambda e: self.scroll.configure(
                scrollregion=self.scroll.bbox("all")
            )
        )

        self.scroll.create_window(
            (0, 0), window=self.panel, anchor="nw", width=325
        )

        self.scroll.configure(yscrollcommand=scrollbar.set)

        self.scroll.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.scroll.bind_all(
            "<MouseWheel>",
            lambda e: self.scroll.yview_scroll(
                int(-e.delta / 120), "units"
            )
        )

        # CONNECTION

        ttk.Label(
            self.panel,
            text="ESP32 CONNECTION",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        self.ip = tk.StringVar(value="http://192.168.1.100")

        ttk.Entry(
            self.panel, textvariable=self.ip
        ).pack(fill="x", pady=4)

        connection_row = ttk.Frame(self.panel)
        connection_row.pack(fill="x")

        ttk.Button(
            connection_row,
            text="CHECK CONNECTION",
            command=self.check_connection
        ).pack(side="left", fill="x", expand=True)

        ttk.Button(
            connection_row,
            text="READ FROM ESP32",
            command=self.read_from_esp32
        ).pack(side="left", fill="x", expand=True, padx=4)

        ttk.Button(
            self.panel,
            text="SEND SETTINGS TO ESP32",
            command=self.send_settings
        ).pack(fill="x", pady=5)

        self.status = tk.StringVar(value="Enter ESP32 IP address.")

        ttk.Label(
            self.panel,
            textvariable=self.status,
            wraplength=300
        ).pack(anchor="w", pady=(0, 8))

        # PAGE SELECTOR

        ttk.Separator(self.panel).pack(fill="x", pady=6)

        ttk.Label(
            self.panel,
            text="DISPLAY PAGE",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        pages = ttk.Frame(self.panel)
        pages.pack(fill="x", pady=4)

        ttk.Button(
            pages,
            text="WEATHER",
            command=lambda: self.set_page(0)
        ).pack(side="left", fill="x", expand=True)

        ttk.Button(
            pages,
            text="AIR / ATMOSPHERE",
            command=lambda: self.set_page(1)
        ).pack(side="left", fill="x", expand=True, padx=4)

        # COLORS

        ttk.Separator(self.panel).pack(fill="x", pady=6)

        ttk.Label(
            self.panel,
            text="COLORS",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        self.color_buttons = {}

        color_names = [
            ("bg", "Background"),
            ("border", "Lines / border"),
            ("text", "Text"),
            ("temperature", "Temperature"),
            ("accent", "Air quality accent")
        ]

        for key, label in color_names:

            row = ttk.Frame(self.panel)
            row.pack(fill="x", pady=3)

            ttk.Label(row, text=label).pack(side="left")

            button = tk.Button(
                row,
                text="Choose",
                width=10,
                command=lambda k=key: self.choose_color(k)
            )

            button.pack(side="right")
            self.color_buttons[key] = button

        self.refresh_color_buttons()

        # POSITIONS

        ttk.Separator(self.panel).pack(fill="x", pady=6)

        ttk.Label(
            self.panel,
            text="POSITIONS (TFT coordinates)",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        self.pos_vars = {}
        self.pos_labels = {}

        position_settings = [
            ("temperatureX", "Temperature X", 0, 130),
            ("temperatureY", "Temperature Y", 25, 75),
            ("iconX", "Weather icon X", 120, 185),
            ("iconY", "Weather icon Y", 35, 85)
        ]

        for key, label, low, high in position_settings:

            row = ttk.Frame(self.panel)
            row.pack(fill="x", pady=3)

            ttk.Label(
                row, text=label, width=16
            ).pack(side="left")

            variable = tk.IntVar(value=self.cfg[key])
            self.pos_vars[key] = variable

            scale = ttk.Scale(
                row,
                from_=low,
                to=high,
                orient="horizontal",
                command=lambda value, k=key: self.position_changed(k, value)
            )

            scale.set(self.cfg[key])
            scale.pack(side="left", fill="x", expand=True)

            value_label = ttk.Label(
                row, text=str(self.cfg[key]), width=4
            )

            value_label.pack(side="right")
            self.pos_labels[key] = value_label

        ttk.Label(
            self.panel,
            text="You can also drag the weather icon in the preview.",
            wraplength=300
        ).pack(anchor="w", pady=5)

        # TIMING

        ttk.Separator(self.panel).pack(fill="x", pady=6)

        ttk.Label(
            self.panel,
            text="TIMING",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        self.timing_vars = {}

        timing_settings = [
            ("pageDuration", "Page duration (ms)", 2000, 60000),
            ("animationInterval", "Animation interval (ms)", 50, 2000),
            ("slideDuration", "Slide duration (ms)", 100, 3000)
        ]

        for key, label, low, high in timing_settings:

            ttk.Label(self.panel, text=label).pack(anchor="w")

            variable = tk.IntVar(value=self.cfg[key])
            self.timing_vars[key] = variable

            ttk.Spinbox(
                self.panel,
                from_=low,
                to=high,
                increment=50,
                textvariable=variable,
                width=12
            ).pack(anchor="w", pady=(0, 4))

        # ANIMATIONS

        ttk.Label(
            self.panel,
            text="ANIMATIONS",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(6, 2))

        self.anim_vars = {}

        for key, label in [
            ("sun", "Sun"),
            ("clouds", "Clouds"),
            ("rain", "Rain"),
            ("snow", "Snow")
        ]:

            variable = tk.BooleanVar(value=self.cfg[key])
            self.anim_vars[key] = variable

            ttk.Checkbutton(
                self.panel,
                text=label,
                variable=variable
            ).pack(anchor="w")

        # PROFILE BUTTONS

        ttk.Separator(self.panel).pack(fill="x", pady=6)

        profiles = ttk.Frame(self.panel)
        profiles.pack(fill="x", pady=4)

        ttk.Button(
            profiles,
            text="SAVE PROFILE",
            command=self.save_profile
        ).pack(side="left", fill="x", expand=True)

        ttk.Button(
            profiles,
            text="LOAD PROFILE",
            command=self.load_profile
        ).pack(side="left", fill="x", expand=True, padx=4)

        ttk.Label(
            self.panel,
            text="By Dexter",
            foreground="#777"
        ).pack(anchor="w", pady=10)

        # RIGHT PREVIEW PANEL

        right = ttk.Frame(main)
        right.pack(side="left", fill="both", expand=True)

        ttk.Label(
            right,
            text="LIVE DISPLAY PREVIEW",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w")

        self.canvas = tk.Canvas(
            right,
            width=W,
            height=H,
            bg="#222222",
            highlightthickness=0
        )

        self.canvas.pack(anchor="center", pady=12)

        self.canvas.bind("<ButtonPress-1>", self.drag_start)
        self.canvas.bind("<B1-Motion>", self.drag_move)
        self.canvas.bind("<ButtonRelease-1>", self.drag_end)

        self.readout = ttk.Label(
            right,
            text="Press READ FROM ESP32 to load the station data.",
            wraplength=650
        )

        self.readout.pack(anchor="w", pady=10)

        ttk.Label(
            right,
            text="Preview recreates the display. It is not a pixel screenshot.",
            foreground="#777"
        ).pack(anchor="w")

    # COLORS

    def refresh_color_buttons(self):

        for key, button in self.color_buttons.items():

            button.configure(
                bg=self.cfg[key],
                activebackground=self.cfg[key],
                fg="#000000"
            )

    def choose_color(self, key):

        selected = colorchooser.askcolor(
            color=self.cfg[key],
            title="Choose " + key
        )[1]

        if selected:

            self.cfg[key] = selected.upper()

            self.refresh_color_buttons()
            self.draw_preview()

    # POSITIONS

    def position_changed(self, key, value):

        number = int(float(value))

        self.cfg[key] = number
        self.pos_vars[key].set(number)

        self.pos_labels[key].configure(text=str(number))

        self.draw_preview()

    def collect_settings(self):

        for key, variable in self.pos_vars.items():
            self.cfg[key] = int(variable.get())

        for key, variable in self.timing_vars.items():

            try:
                self.cfg[key] = int(variable.get())
            except (ValueError, tk.TclError):
                pass

        for key, variable in self.anim_vars.items():
            self.cfg[key] = bool(variable.get())

    def set_page(self, page):

        self.page = page
        self.draw_preview()

    # PREVIEW

    def draw_preview(self):

        c = self.canvas
        c.delete("all")

        bg = self.cfg["bg"]
        border = self.cfg["border"]
        white = self.cfg["text"]
        yellow = self.cfg["temperature"]
        accent = self.cfg["accent"]

        c.create_rectangle(
            0, 0, W, H,
            fill=bg,
            outline=border,
            width=3
        )

        c.create_line(10, 50, 470, 50, fill=border, width=2)
        c.create_line(10, 216, 470, 216, fill=border, width=2)

        d = self.data
        clock = d.get("time", "--:--")

        if self.page == 0:

            c.create_text(
                16, 14,
                anchor="nw",
                text="CURTEA DE ARGES",
                fill=border,
                font=("Arial", 14, "bold")
            )

            c.create_text(
                456, 14,
                anchor="ne",
                text=clock,
                fill=white,
                font=("Arial", 13)
            )

            temp = d.get("temperature", "--.-")

            tx = self.cfg["temperatureX"] * SCALE
            ty = self.cfg["temperatureY"] * SCALE

            c.create_text(
                tx, ty,
                anchor="nw",
                text=str(temp),
                fill=yellow,
                font=("Arial", 48, "bold")
            )

            c.create_text(
                tx + 184, ty + 24,
                anchor="nw",
                text="C",
                fill=white,
                font=("Arial", 23)
            )

            c.create_text(
                16, 160,
                anchor="nw",
                text=f"Resimtita {d.get('feelsLike', '--.-')} C",
                fill="#BDBDBD",
                font=("Arial", 12)
            )

            c.create_text(
                16, 192,
                anchor="nw",
                text=d.get("description", "Vreme indisponibila"),
                fill=border,
                font=("Arial", 11)
            )

            c.create_text(
                16, 230,
                anchor="nw",
                text=f"PM2.5 {d.get('pm25', '--.-')}",
                fill=white,
                font=("Arial", 13)
            )

            c.create_text(
                224, 230,
                anchor="nw",
                text=d.get("airQuality", "--"),
                fill=accent,
                font=("Arial", 13, "bold")
            )

            self.draw_weather_icon()

        else:

            c.create_text(
                16, 14,
                anchor="nw",
                text="AER SI ATMOSFERA",
                fill=border,
                font=("Arial", 14, "bold")
            )

            c.create_text(
                456, 14,
                anchor="ne",
                text=clock,
                fill=white,
                font=("Arial", 13)
            )

            c.create_text(
                18, 64,
                anchor="nw",
                text="PM2.5",
                fill=yellow,
                font=("Arial", 14, "bold")
            )

            c.create_text(
                18, 98,
                anchor="nw",
                text=str(d.get("pm25", "--.-")),
                fill=white,
                font=("Arial", 25, "bold")
            )

            c.create_text(
                180, 64,
                anchor="nw",
                text="PM10",
                fill=yellow,
                font=("Arial", 14, "bold")
            )

            c.create_text(
                180, 98,
                anchor="nw",
                text=str(d.get("pm10", "--.-")),
                fill=white,
                font=("Arial", 25, "bold")
            )

            c.create_text(
                332, 70,
                anchor="nw",
                text=f"AQI {d.get('aqi', '--')}",
                fill=accent,
                font=("Arial", 15, "bold")
            )

            c.create_text(
                332, 110,
                anchor="nw",
                text=d.get("airQuality", "--"),
                fill=accent,
                font=("Arial", 11)
            )

            c.create_line(16, 154, 464, 154, fill=border, width=2)

            c.create_text(
                16, 166,
                anchor="nw",
                text=f"Pres {d.get('pressure', '--')} hPa",
                fill=white,
                font=("Arial", 13)
            )

            c.create_text(
                250, 166,
                anchor="nw",
                text=f"Umid {d.get('humidity', '--')}%",
                fill=white,
                font=("Arial", 13)
            )

            c.create_text(
                16, 226,
                anchor="nw",
                text=f"Vant {d.get('wind', '--')} km/h",
                fill=white,
                font=("Arial", 13)
            )

            c.create_text(
                250, 226,
                anchor="nw",
                text=f"{d.get('windDirection', '--')} UV {d.get('uv', '--')}",
                fill=white,
                font=("Arial", 13)
            )

    def draw_weather_icon(self):

        c = self.canvas

        x = self.cfg["iconX"] * SCALE
        y = self.cfg["iconY"] * SCALE

        desc = str(self.data.get("description", "")).lower()

        # SUN

        if "senin" in desc or "partial" in desc:

            c.create_oval(
                x + 28, y - 12,
                x + 72, y + 32,
                fill=self.cfg["temperature"],
                outline=self.cfg["temperature"]
            )

            for ax, ay in [
                (50, -25), (82, 5), (50, 48), (18, 5)
            ]:

                c.create_line(
                    x + 50, y + 10,
                    x + ax, y + ay,
                    fill=self.cfg["temperature"],
                    width=3
                )

        # CLOUDS

        cloud_words = [
            "nor", "ploa", "burn", "averse",
            "ninso", "ceata", "furt"
        ]

        if any(word in desc for word in cloud_words):

            cloud = self.cfg["text"]

            c.create_oval(
                x + 8, y + 18,
                x + 48, y + 58,
                fill=cloud, outline=cloud
            )

            c.create_oval(
                x + 32, y + 2,
                x + 84, y + 58,
                fill=cloud, outline=cloud
            )

            c.create_oval(
                x + 68, y + 18,
                x + 108, y + 58,
                fill=cloud, outline=cloud
            )

            c.create_rectangle(
                x + 18, y + 34,
                x + 98, y + 60,
                fill=cloud, outline=cloud
            )

            # RAIN

            if any(word in desc for word in [
                "ploa", "burn", "averse", "furt"
            ]):

                for i in range(5):

                    xx = x + 22 + i * 17

                    c.create_line(
                        xx, y + 64,
                        xx - 7, y + 80,
                        fill=self.cfg["border"],
                        width=3
                    )

            # SNOW

            if "ninso" in desc:

                for i in range(5):

                    xx = x + 20 + i * 18

                    c.create_oval(
                        xx, y + 65,
                        xx + 6, y + 71,
                        fill=self.cfg["text"],
                        outline=self.cfg["text"]
                    )

    # DRAG ICON

    def drag_start(self, event):

        x = self.cfg["iconX"] * SCALE
        y = self.cfg["iconY"] * SCALE

        if abs(event.x - x) < 160 and abs(event.y - y) < 110:
            self.dragging = True

    def drag_move(self, event):

        if not self.dragging:
            return

        self.cfg["iconX"] = max(
            120, min(185, int(event.x / SCALE))
        )

        self.cfg["iconY"] = max(
            35, min(85, int(event.y / SCALE))
        )

        self.pos_vars["iconX"].set(self.cfg["iconX"])
        self.pos_vars["iconY"].set(self.cfg["iconY"])

        self.pos_labels["iconX"].configure(
            text=str(self.cfg["iconX"])
        )

        self.pos_labels["iconY"].configure(
            text=str(self.cfg["iconY"])
        )

        self.draw_preview()

    def drag_end(self, event):
        self.dragging = False

    # ESP32 COMMUNICATION

    def base_url(self):

        address = self.ip.get().strip().rstrip("/")

        if not address.startswith(("http://", "https://")):
            address = "http://" + address

        return address

    def http_json(self, path, method="GET", payload=None):

        body = None

        if payload is not None:
            body = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            self.base_url() + path,
            data=body,
            method=method,
            headers={"Content-Type": "application/json"}
        )

        with urllib.request.urlopen(request, timeout=8) as response:

            return json.loads(
                response.read().decode("utf-8")
            )

    def background(self, function):

        threading.Thread(
            target=function,
            daemon=True
        ).start()

    def ui_status(self, text):

        self.root.after(
            0,
            lambda: self.status.set(text)
        )

    def check_connection(self):

        self.status.set("Checking ESP32...")

        def job():

            try:

                result = self.http_json("/status")

                self.ui_status(
                    "Connected. ESP32 IP: " +
                    result.get("ip", "available")
                )

            except Exception as error:

                self.ui_status(
                    "Connection failed: " + str(error)
                )

        self.background(job)

    def read_from_esp32(self):

        self.status.set("Reading current display and settings...")

        def job():

            try:

                result = self.http_json("/display")

                config = result.get("config", {})
                display = result.get("display", {})

                self.root.after(
                    0,
                    lambda: self.apply_read_result(
                        result, config, display
                    )
                )

            except Exception as error:

                self.ui_status(
                    "READ failed: " + str(error) +
                    " | ESP32 firmware needs the /display endpoint."
                )

        self.background(job)

    def apply_read_result(self, result, config, display):

        for key in [
            "bg", "border", "text", "temperature", "accent"
        ]:

            if key in config:
                self.cfg[key] = rgb565_to_hex(config[key])

        for key in [
            "temperatureX", "temperatureY",
            "iconX", "iconY",
            "pageDuration", "animationInterval",
            "slideDuration"
        ]:

            if key in config:
                self.cfg[key] = int(config[key])

        for key in ["sun", "clouds", "rain", "snow"]:

            if key in config:
                self.cfg[key] = bool(config[key])

        for key, variable in self.pos_vars.items():

            variable.set(self.cfg[key])

            self.pos_labels[key].configure(
                text=str(self.cfg[key])
            )

        for key, variable in self.timing_vars.items():
            variable.set(self.cfg[key])

        for key, variable in self.anim_vars.items():
            variable.set(self.cfg[key])

        self.data = display
        self.page = int(result.get("page", 0))

        self.refresh_color_buttons()
        self.draw_preview()

        self.readout.configure(
            text="Display data and graphic settings read from ESP32."
        )

        self.status.set("ESP32 display loaded into preview.")

    def send_settings(self):

        self.collect_settings()

        payload = {
            "bg": hex_to_rgb565(self.cfg["bg"]),
            "border": hex_to_rgb565(self.cfg["border"]),
            "text": hex_to_rgb565(self.cfg["text"]),
            "temperature": hex_to_rgb565(self.cfg["temperature"]),
            "accent": hex_to_rgb565(self.cfg["accent"]),

            "temperatureX": self.cfg["temperatureX"],
            "temperatureY": self.cfg["temperatureY"],
            "iconX": self.cfg["iconX"],
            "iconY": self.cfg["iconY"],

            "pageDuration": self.cfg["pageDuration"],
            "animationInterval": self.cfg["animationInterval"],
            "slideDuration": self.cfg["slideDuration"],

            "sun": self.cfg["sun"],
            "clouds": self.cfg["clouds"],
            "rain": self.cfg["rain"],
            "snow": self.cfg["snow"]
        }

        self.status.set("Sending settings to ESP32...")

        def job():

            try:

                self.http_json(
                    "/config",
                    "POST",
                    payload
                )

                self.ui_status(
                    "Settings sent to ESP32 successfully."
                )

            except Exception as error:

                self.ui_status(
                    "SEND failed: " + str(error)
                )

        self.background(job)

    # SAVE AND LOAD PROFILES

    def save_profile(self):

        self.collect_settings()

        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[
                ("Weather Studio profile", "*.json")
            ]
        )

        if path:

            with open(path, "w", encoding="utf-8") as file:

                json.dump(
                    self.cfg,
                    file,
                    indent=2
                )

            self.status.set("Profile saved.")

    def load_profile(self):

        path = filedialog.askopenfilename(
            filetypes=[
                ("Weather Studio profile", "*.json")
            ]
        )

        if not path:
            return

        try:

            with open(path, "r", encoding="utf-8") as file:
                self.cfg.update(json.load(file))

            for key, variable in self.pos_vars.items():

                variable.set(self.cfg[key])

                self.pos_labels[key].configure(
                    text=str(self.cfg[key])
                )

            for key, variable in self.timing_vars.items():
                variable.set(self.cfg[key])

            for key, variable in self.anim_vars.items():
                variable.set(self.cfg[key])

            self.refresh_color_buttons()
            self.draw_preview()

            self.status.set(
                "Profile loaded. Send settings to apply them."
            )

        except Exception as error:

            messagebox.showerror(
                "Profile error",
                str(error)
            )


if __name__ == "__main__":

    root = tk.Tk()
    app = WeatherStudio(root)
    root.mainloop()
