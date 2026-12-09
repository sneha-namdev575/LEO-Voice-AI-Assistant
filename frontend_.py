import threading
import queue
import tkinter.font as tkfont
from main import handle_command
from assistant.voice import listen, speak
import math
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk, ImageDraw
import customtkinter as ctk
from datetime import datetime
from database.db_manager import get_recent_activities

# Appearance Settings
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Color Palette (Matching the futuristic neon cyan/blue theme)
BG_DARK = "#030917"
PANEL_BG = "#061126"
CARD_BG = "#081733"
NEON_CYAN = "#00E5FF"
NEON_BLUE = "#0077FF"
BORDER_CYAN = "#00B8D4"
TEXT_WHITE = "#FFFFFF"
TEXT_MUTED = "#8FA8C8"
GREEN_ONLINE = "#00E676"
PINK_DOT = "#FF4081"


class LeoAssistantUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup (Borderless futuristic look)
        self.title("LEO - Your Personal AI Assistant")
        self.geometry("1366x768")
        self.configure(fg_color=BG_DARK)
        self.overrideredirect(True) # Custom title bar ke liye
        self.bind("<Map>", self._on_restore)
        self.is_maximized = False
        # Open LEO according to laptop screen size
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        self.geometry(f"{screen_width}x{screen_height}+0+0")
        # Manual window resizing settings
        self.resize_border = 8
        self.min_width = 1050
        self.min_height = 650

        self._resize_edge = None
        self._resize_start_x = 0
        self._resize_start_y = 0

        self._resize_start_width = 0
        self._resize_start_height = 0
        self._resize_start_left = 0
        self._resize_start_top = 0

       # Window Setup
        self.title("LEO - Your Personal AI Assistant")
        self.configure(fg_color=BG_DARK)
        self.overrideredirect(True)

        self.bind("<Map>", self._on_restore)
        self.is_maximized = False

        # Laptop screen dimensions
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()

        # Keep LEO centered with safe screen margins
        window_w = min(1366, screen_w - 40)
        window_h = min(768, screen_h - 80)

        x = (screen_w - window_w) // 2
        y = (screen_h - window_h) // 2

        self.geometry(f"{window_w}x{window_h}+{x}+{y}")

        # Animation state variables
        self.wave_phase = 0.0
        self.pulse_angle = 0.0
        self.is_listening = False
        self.active_nav = "Home"

        # Backend connection
        self.command_running = False
        self.awaiting_backend_input = False
        self.backend_input_queue = queue.Queue()
        self.ui_queue = queue.Queue()
        self.keyboard_queue = queue.Queue()

        # Build UI Components
        self.build_top_bar()
        self.build_main_layout()

        # Start Animations & Clock
        self.update_clock()
        self.animate_center_hub()

        self.after(100, self.process_ui_queue)

        self.after(1000, lambda: speak(
            "Hello Boss. Leo is online. You can use voice and keyboard commands."
        ))
      

    def request_backend_input(self, prompt,):
        self.ui_queue.put(("input_prompt", prompt))
        code = self.backend_input_queue.get()
        self.awaiting_backend_input = False
        return code

    def send_analyze_result(self, result):
        self.ui_queue.put(("analyze_result",result))

    # ---------------------------------------------------------
    # 1. TOP HEADER BAR (Logo, Tagline, Online Status, Clock)
    # ---------------------------------------------------------
    def build_top_bar(self):
        self.top_bar = ctk.CTkFrame(self, height=85, fg_color=BG_DARK, corner_radius=0)
        self.top_bar.pack(fill="x", padx=20, pady=(10, 0))
        self.top_bar.pack_propagate(False)

        # Make window draggable from top bar
        self.top_bar.bind("<ButtonPress-1>", self.start_move)
        self.top_bar.bind("<B1-Motion>", self.do_move)

        # Left: Logo + LEO Title
        logo_frame = ctk.CTkFrame(self.top_bar, fg_color="transparent")
        logo_frame.pack(side="left", padx=10)

        logo_img = self.load_or_create_logo()
        logo_label = ctk.CTkLabel(logo_frame, image=logo_img, text="")
        logo_label.pack(side="left", padx=(0, 12))

        title_stack = ctk.CTkFrame(logo_frame, fg_color="transparent")
        title_stack.pack(side="left")

        ctk.CTkLabel(
            title_stack,
            text="L E O",
            font=("Orbitron", 28, "bold") if self.font_exists("Orbitron") else ("Segoe UI", 28, "bold"),
            text_color=NEON_CYAN
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_stack,
            text="Your Personal AI Assistant",
            font=("Segoe UI", 12),
            text_color=TEXT_MUTED
        ).pack(anchor="w")

        # Center: Tagline Banner ("Always Here. Always Listening.")
        tagline_frame = ctk.CTkFrame(
            self.top_bar,
            fg_color=PANEL_BG,
            border_width=1,
            border_color=BORDER_CYAN,
            corner_radius=12,
            width=420,
            height=42
        )
        tagline_frame.place(relx=0.5, rely=0.45, anchor="center")
        tagline_frame.pack_propagate(False)

        ctk.CTkLabel(
            tagline_frame,
            text="///   Always Here. Always Listening.   ///",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXT_WHITE
        ).pack(expand=True)

        # Right: Online Status, Time/Date, Window Controls
        right_controls = ctk.CTkFrame(
            self.top_bar,
            fg_color=PANEL_BG,
            border_width=1,
            border_color=BORDER_CYAN,
            corner_radius=14,
            height=48
        )
        right_controls.pack(side="right", padx=10)

        # Online indicator
        status_dot = ctk.CTkLabel(right_controls, text="●", font=("Arial", 16), text_color=GREEN_ONLINE)
        status_dot.pack(side="left", padx=(14, 5))

        ctk.CTkLabel(
            right_controls, text="Online ⌄", font=("Segoe UI", 13, "bold"), text_color=TEXT_WHITE
        ).pack(side="left", padx=(0, 15))

        # Divider
        ctk.CTkFrame(right_controls, width=1, height=25, fg_color="#1E3A5F").pack(side="left", pady=8)

        # Clock & Date
        clock_frame = ctk.CTkFrame(right_controls, fg_color="transparent")
        clock_frame.pack(side="left", padx=15)

        self.time_label = ctk.CTkLabel(
            clock_frame, text="12:45 PM", font=("Segoe UI", 13, "bold"), text_color=TEXT_WHITE
        )
        self.time_label.pack(anchor="w")

        self.date_label = ctk.CTkLabel(
            clock_frame, text="Fri, Nov 20, 2026", font=("Segoe UI", 10), text_color=TEXT_MUTED
        )
        self.date_label.pack(anchor="w")

        # Window Control Buttons (-, □, ×)
        btn_min = ctk.CTkButton(
            right_controls, text="—", width=28, height=28, fg_color="transparent",
            hover_color="#112B4A", text_color=TEXT_WHITE, command=self.minimize_window
        )
        btn_min.pack(side="left", padx=2)

        btn_max = ctk.CTkButton(
            right_controls, text="□", width=28, height=28, fg_color="transparent",
            hover_color="#112B4A", text_color=TEXT_WHITE, command=self.toggle_maximize
        )
        btn_max.pack(side="left", padx=2)

        btn_close = ctk.CTkButton(
            right_controls, text="✕", width=28, height=28, fg_color="transparent",
            hover_color="#B71C1C", text_color=TEXT_WHITE, command=self.destroy
        )
        btn_close.pack(side="left", padx=(2, 10))


    '''def refresh_recent_activity(self):

        # Remove old activity rows
        for widget in self.activity_list_frame.winfo_children():
            widget.destroy()

        activities = get_recent_activities(limit=5)

        if not activities:
            ctk.CTkLabel(
                self.activity_list_frame,
                text="No activity yet.",
                font=("Segoe UI", 12),
                text_color=TEXT_MUTED
            ).pack(anchor="w", pady=5)
            return

        for action, file_name, status, timestamp in activities:

            if action == "file_analysis":
                desc = f"File analyzed: {file_name}"

            elif action == "file_sharing":
                desc = f"File sharing: {file_name}"

            elif action == "youtube":
                desc = "Opened YouTube"

            elif action == "youtube_search":
                desc = f"YouTube search: {file_name}"

            elif action == "spotify":
                desc = f"Spotify: {file_name}"

            elif action == "instagram":
                desc = "Opened Instagram"

            elif action == "whatsapp":
                desc = "Opened WhatsApp"

            elif action in ["gmail", "email"]:
                desc = "Opened Gmail"

            else:
                desc = f"{action}: {file_name or status}"

            dot_color = (
                GREEN_ONLINE
                if "success" in str(status).lower()
                or "completed" in str(status).lower()
                or "opened" in str(status).lower()
                else PINK_DOT
            )

            try:
                time_text = datetime.strptime(
                    str(timestamp),
                    "%Y-%m-%d %H:%M:%S"
                ).strftime("%H:%M")
            except (ValueError, TypeError):
                time_text = ""

            row = ctk.CTkFrame(
                self.activity_list_frame,
                fg_color="transparent"
            )
            row.pack(fill="x", pady=3)

            ctk.CTkLabel(
                row,
                text="●",
                font=("Arial", 12),
                text_color=dot_color
            ).pack(side="left", padx=(0, 8))

            ctk.CTkLabel(
                row,
                text=desc,
                font=("Segoe UI", 11),
                text_color=TEXT_WHITE,
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                row,
                text=time_text,
                font=("Segoe UI", 10),
                text_color=TEXT_MUTED
            ).pack(side="right")'''

    # ---------------------------------------------------------
    # 2. MAIN BODY (Left Sidebar, Center Stage, Right Panel)
    # ---------------------------------------------------------
    def build_main_layout(self):
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=20, pady=15)

        # --- LEFT SIDEBAR ---
        left_panel = ctk.CTkFrame(
            main_container, width=210, fg_color=PANEL_BG,
            border_width=1, border_color="#0D3B66", corner_radius=18
        )
        left_panel.pack(side="left", fill="y", padx=(0, 15))
        left_panel.pack_propagate(False)

        nav_items = [
            ("🏠", "Home"),
            ("📁", "Files"),
            ("👤", "Contacts"),
            ("🛠️", "Tools"),
            ("⚙️", "Settings"),
            ("ℹ️", "About"),
        ]

        self.nav_buttons = {}
        nav_container = ctk.CTkFrame(left_panel, fg_color="transparent")
        nav_container.pack(fill="x", pady=(20, 10), padx=12)

        for icon, name in nav_items:
            is_active = (name == self.active_nav)
            btn = ctk.CTkButton(
                nav_container,
                text=f"  {icon}   {name}",
                anchor="w",
                height=44,
                corner_radius=10,
                font=("Segoe UI", 14, "bold" if is_active else "normal"),
                fg_color="#0A2E52" if is_active else "transparent",
                border_width=1 if is_active else 0,
                border_color=NEON_CYAN,
                text_color=TEXT_WHITE if is_active else TEXT_MUTED,
                hover_color="#0D3863",
                command=lambda n=name: self.select_nav(n)
            )
            btn.pack(fill="x", pady=4)
            self.nav_buttons[name] = btn

        # Bottom Quote Card ("Dream Big... Aim High... — LEO")
        quote_card = ctk.CTkFrame(
            left_panel, fg_color=CARD_BG, border_width=1,
            border_color=BORDER_CYAN, corner_radius=14, height=145
        )
        quote_card.pack(side="bottom", fill="x", padx=14, pady=16)
        quote_card.pack_propagate(False)

        ctk.CTkLabel(quote_card, text="👑", font=("Arial", 20), text_color=NEON_CYAN).pack(pady=(12, 2))
        ctk.CTkLabel(
            quote_card,
            text="Dream Big...\nAim High...",
            font=("Segoe UI", 15, "bold"),
            text_color=NEON_CYAN
        ).pack()
        ctk.CTkLabel(
            quote_card,
            text="— LEO",
            font=("Segoe UI", 11),
            text_color=TEXT_MUTED
        ).pack(pady=(4, 0))

        # --- CENTER STAGE + BOTTOM ACTIVITY/LISTENING ---
        center_column = ctk.CTkFrame(main_container, fg_color="transparent")
        center_column.pack(side="left", fill="both", expand=True)

        # Hologram & Waveform Canvas
        self.holo_canvas = tk.Canvas(
            center_column, bg=BG_DARK, highlightthickness=0
        )
        self.holo_canvas.pack(fill="both", expand=True)
        self.holo_canvas.bind("<Button-1>", self.toggle_listening)

        # Bottom Row under Center Stage (Recent Activity + Listening Pill)
        bottom_center = ctk.CTkFrame(center_column, fg_color="transparent", height=165)
        bottom_center.pack(fill="x", pady=(5, 0))
        bottom_center.pack_propagate(False)

        # Recent Activity Card (Bottom-Left of center)
        activity_card = ctk.CTkFrame(
            bottom_center, width=350, fg_color=PANEL_BG,
            border_width=1, border_color=BORDER_CYAN, corner_radius=16
        )
        activity_card.pack(side="left", fill="y", padx=(0, 15))
        activity_card.pack_propagate(False)

        act_header = ctk.CTkFrame(activity_card, fg_color="transparent")
        act_header.pack(fill="x", padx=14, pady=(10, 6))

        self.analysis_result_label = ctk.CTkLabel(
            activity_card,
            text="No file analyzed yet.",
            font=("Segoe UI", 12),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=300
        )
        self.analysis_result_label.pack(
            fill="x",
            padx=14,
            pady=10
        )

        ctk.CTkLabel(
            act_header, text="🕒  Recent Activity", font=("Segoe UI", 14, "bold"), text_color=TEXT_WHITE
        ).pack(side="left")

        ctk.CTkLabel(
            act_header, text="View All →", font=("Segoe UI", 11, "bold"), text_color=NEON_CYAN, cursor="hand2"
        ).pack(side="right")

        activities = [  
        (GREEN_ONLINE, "File analyzed: student_data.csv", "2m ago"),  
        (GREEN_ONLINE, "Email sent successfully", "5m ago"),  
        (PINK_DOT, "Voice command executed", "8m ago"),  
        ]  

        for dot_color, desc, ago in activities:  
            row = ctk.CTkFrame(activity_card, fg_color="transparent")  
            row.pack(fill="x", padx=14, pady=3)  
            ctk.CTkLabel(row, text="●", font=("Arial", 12), text_color=dot_color).pack(side="left", padx=(0, 8))  
            ctk.CTkLabel(row, text=desc, font=("Segoe UI", 12), text_color=TEXT_WHITE).pack(side="left")  
            ctk.CTkLabel(row, text=ago, font=("Segoe UI", 11), text_color=TEXT_MUTED).pack(side="right")  

        # Dynamic Recent Activity List
        '''self.activity_list_frame = ctk.CTkFrame(
            activity_card,
            fg_color="transparent"
        )
        self.activity_list_frame.pack(
            fill="both",
            expand=True,
            padx=14,
            pady=(0, 10)
        )

        self.refresh_recent_activity()'''

        # Bottom Listening Pill Box
        listen_wrapper = ctk.CTkFrame(bottom_center, fg_color="transparent")
        listen_wrapper.pack(side="left", fill="both", expand=True)

        # Keyboard Command Input
        keyboard_frame = ctk.CTkFrame(
            listen_wrapper,
            fg_color="transparent"
        )
        keyboard_frame.pack(
            side="top",
            fill="x",
            padx=10,
            pady=(5, 0)
        )

        self.command_entry = ctk.CTkEntry(
            keyboard_frame,
            placeholder_text="Type your command here...",
            height=40,
            fg_color=CARD_BG,
            border_color=BORDER_CYAN,
            text_color=TEXT_WHITE,
            font=("Segoe UI", 13)
        )
        self.command_entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8)
        )

        self.command_entry.bind(
            "<Return>",
            self.submit_keyboard_command
        )

        ctk.CTkButton(
            keyboard_frame, text="Send", width=65, height=40,
            fg_color="#0D3863", hover_color="#154C8A",
            text_color=TEXT_WHITE, command=self.submit_keyboard_command
        ).pack(side="right")

        self.listen_box = ctk.CTkFrame(
            listen_wrapper, height=62, fg_color=PANEL_BG,
            border_width=2, border_color=NEON_CYAN, corner_radius=16
        )
        self.listen_box.pack(side="bottom", fill="x", padx=10, pady=12)
        self.listen_box.pack_propagate(False)

        self.listen_label = ctk.CTkLabel(
            self.listen_box,
            text="ılılı   Listening...   ılılı",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT_WHITE
        )
        self.listen_label.pack(expand=True)

        # --- RIGHT SIDEBAR (Quick Actions & Tips for You — System Status Removed) ---
        right_panel = ctk.CTkFrame(main_container, width=360, fg_color="transparent")
        right_panel.pack(side="right", fill="y", padx=(15, 0))
        right_panel.pack_propagate(False)

        # 1. Quick Actions Card
        qa_card = ctk.CTkFrame(
            right_panel, fg_color=PANEL_BG, border_width=1,
            border_color=BORDER_CYAN, corner_radius=16, height=230
        )
        qa_card.pack(fill="x", pady=(0, 20))
        qa_card.pack_propagate(False)

        qa_header = ctk.CTkFrame(qa_card, fg_color="transparent")
        qa_header.pack(fill="x", padx=16, pady=(14, 12))

        ctk.CTkLabel(
            qa_header, text="⚡  Quick Actions", font=("Segoe UI", 15, "bold"), text_color=TEXT_WHITE
        ).pack(side="left")

        ctk.CTkLabel(
            qa_header, text="View All →", font=("Segoe UI", 12, "bold"), text_color=NEON_CYAN, cursor="hand2"
        ).pack(side="right")

        qa_grid = ctk.CTkFrame(qa_card, fg_color="transparent")
        qa_grid.pack(fill="both", expand=True, padx=12, pady=(0, 14))

        actions = [
            ("📂", "Open\nFiles"),
            ("🌐", "Search\nWeb"),
            ("✉️", "Send\nEmail"),
            ("💬", "WhatsApp\nMessage"),
        ]

        for idx, (icon, label) in enumerate(actions):
            btn_card = ctk.CTkButton(
                qa_grid,
                text=f"{icon}\n\n{label}",
                font=("Segoe UI", 12, "bold"),
                fg_color=CARD_BG,
                hover_color="#0F2D5E",
                border_width=1,
                border_color="#154C8A",
                corner_radius=14,
                width=74,
                height=130,
                command=lambda l=label.replace("\n", " "): self.trigger_action(l)
            )
            btn_card.grid(row=0, column=idx, padx=4, sticky="nsew")
            qa_grid.grid_columnconfigure(idx, weight=1)

        # 2. Tips for You Card (Expanded cleanly to fill space naturally without System Status)
        tips_card = ctk.CTkFrame(
            right_panel, fg_color=PANEL_BG, border_width=1,
            border_color=BORDER_CYAN, corner_radius=16
        )
        tips_card.pack(fill="both", expand=True)

        tips_header = ctk.CTkFrame(tips_card, fg_color="transparent")
        tips_header.pack(fill="x", padx=16, pady=(16, 10))

        ctk.CTkLabel(
            tips_header, text="💡  Tips for You", font=("Segoe UI", 15, "bold"), text_color=TEXT_WHITE
        ).pack(side="left")

        tips_body = ctk.CTkFrame(tips_card, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color="#0E3A6B")
        tips_body.pack(fill="both", expand=True, padx=16, pady=(4, 16))

        tip_text_frame = ctk.CTkFrame(tips_body, fg_color="transparent")
        tip_text_frame.pack(side="left", fill="both", expand=True, padx=14, pady=14)

        ctk.CTkLabel(
            tip_text_frame,
            text="Tip: You can say:",
            font=("Segoe UI", 14, "bold"),
            text_color=NEON_CYAN,
            anchor="w"
        ).pack(fill="x", pady=(0, 8))

        sample_commands = [
            '• "Open my files"',
            '• "Search Google for AI trends"',
            '• "Send a WhatsApp message"',
            '• "Analyze student_data.csv"',
            '• "Schedule a meeting for tomorrow"'
        ]

        for cmd in sample_commands:
            ctk.CTkLabel(
                tip_text_frame,
                text=cmd,
                font=("Segoe UI", 13),
                text_color=TEXT_WHITE,
                anchor="w"
            ).pack(fill="x", pady=4)

        ctk.CTkButton(
            tips_body,
            text="»",
            width=36,
            font=("Segoe UI", 22, "bold"),
            fg_color="transparent",
            hover_color="#0D3863",
            text_color=NEON_CYAN
        ).pack(side="right", padx=8)

        # Enable mouse-based window resizing
        #self.bind_all("<Motion>", self._update_resize_cursor, add="+")
        #self.bind_all("<ButtonPress-1>", self._start_resize, add="+")
        #self.bind_all("<B1-Motion>", self._do_resize, add="+")
        #self.bind_all("<ButtonRelease-1>", self._stop_resize, add="+")

    # ---------------------------------------------------------
    # 3. CENTER HOLOGRAM & WAVEFORM ANIMATION (Math + Canvas)
    # ---------------------------------------------------------
    def animate_center_hub(self):
        c = self.holo_canvas
        c.delete("all")

        w = c.winfo_width()
        h = c.winfo_height()
        if w < 100 or h < 100:
            self.after(50, self.animate_center_hub)
            return

        cx = w // 2
        cy = int(h * 0.42)

        # Top & Bottom Hologram Pedestal Rings (Perspective Ellipses)
        for i, offset_y in enumerate([-int(h * 0.34), int(h * 0.36)]):
            ring_y = cy + offset_y
            for r_idx, (rx, ry, col) in enumerate([
                (210, 36, "#06254D"),
                (170, 26, "#0077FF"),
                (130, 18, NEON_CYAN)
            ]):
                c.create_oval(
                    cx - rx, ring_y - ry, cx + rx, ring_y + ry,
                    outline=col, width=2 if r_idx > 0 else 4
                )

        # Vertical Hologram Light Beams
        c.create_line(cx - 135, cy - int(h * 0.34), cx - 135, cy + int(h * 0.36), fill="#082854", width=2)
        c.create_line(cx + 135, cy - int(h * 0.34), cx + 135, cy + int(h * 0.36), fill="#082854", width=2)

        # Animated Audio Equalizer Bars (Left & Right of Mic)
        num_bars = 18
        bar_spacing = 9
        for side in [-1, 1]:
            for i in range(num_bars):
                bx = cx + side * (95 + i * bar_spacing)
                envelope = math.sin((i / num_bars) * math.pi)
                if self.is_listening:
                    wave = abs(math.sin(self.wave_phase + i * 0.45)) * 48 * envelope + 6
                else:
                    wave = 6 * envelope + 3

                c.create_line(
                    bx, cy - wave, bx, cy + wave,
                    fill=NEON_CYAN if i % 2 == 0 else NEON_BLUE,
                    width=3,
                    capstyle=tk.ROUND
                )

        # Outer Rotating Segmented Arcs around Mic
        outer_r = 74
        for start_deg in [0, 90, 180, 270]:
            c.create_arc(
                cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r,
                start=start_deg + math.degrees(self.pulse_angle),
                extent=65,
                style=tk.ARC,
                outline=NEON_CYAN,
                width=3
            )

        inner_r = 60
        c.create_oval(
            cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
            fill="#071B3B", outline=NEON_BLUE, width=2
        )

        # Draw Vector Microphone Icon in Center
        # Mic Capsule
        c.create_oval(cx - 11, cy - 26, cx + 11, cy - 4, fill=NEON_CYAN, outline="")
        c.create_rectangle(cx - 11, cy - 15, cx + 11, cy + 4, fill=NEON_CYAN, outline="")
        c.create_oval(cx - 11, cy - 6, cx + 11, cy + 14, fill=NEON_CYAN, outline="")
        # Mic U-Stand
        c.create_arc(
            cx - 18, cy - 12, cx + 18, cy + 22,
            start=180, extent=180, style=tk.ARC, outline=NEON_CYAN, width=3
        )
        c.create_line(cx, cy + 22, cx, cy + 31, fill=NEON_CYAN, width=3)
        c.create_line(cx - 10, cy + 31, cx + 10, cy + 31, fill=NEON_CYAN, width=3)

        # Greeting Text ("Hello Sneha! / How can I help you today?")
        text_y = cy + 102
        c.create_text(
            cx, text_y,
            text="Hello Sneha!",
            font=("Segoe UI", 22, "bold"),
            fill=TEXT_WHITE
        )
        c.create_text(
            cx, text_y + 30,
            text="How can I help you today?",
            font=("Segoe UI", 13),
            fill=TEXT_MUTED
        )

        # Decorative Bracket under Greeting
        c.create_line(cx - 125, text_y + 35, cx - 125, text_y + 46, cx + 125, text_y + 46, cx + 125, text_y + 35,
                      fill=BORDER_CYAN, width=2)

        # Update animation counters
        self.wave_phase += 0.18
        self.pulse_angle += 0.03
        self.after(40, self.animate_center_hub)

    # ---------------------------------------------------------
    # 4. HELPER FUNCTIONS (Logo, Clock, Navigation, Drag)
    # ---------------------------------------------------------
    def load_or_create_logo(self):
        logo_path = Path("lion_logo.png")
        if logo_path.exists():
            img = Image.open(logo_path).convert("RGBA").resize((54, 54), Image.LANCZOS)
        else:
            # Create a glowing cyan emblem using PIL ImageDraw
            img = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.ellipse((4, 4, 56, 56), outline=(0, 229, 255, 255), width=3)
            draw.polygon([(30, 10), (46, 24), (40, 48), (20, 48), (14, 24)], outline=(0, 229, 255, 255), fill=(0, 119, 255, 110))
            draw.ellipse((22, 22, 38, 38), fill=(0, 229, 255, 220))

        return ctk.CTkImage(light_image=img, dark_image=img, size=(54, 54))

    def update_clock(self):
        now = datetime.now()
        self.time_label.configure(text=now.strftime("%I:%M %p"))
        self.date_label.configure(text=now.strftime("%a, %b %d, %Y"))
        self.after(1000, self.update_clock)

    def select_nav(self, name):
        self.active_nav = name
        for btn_name, btn in self.nav_buttons.items():
            if btn_name == name:
                btn.configure(
                    fg_color="#0A2E52",
                    border_width=1,
                    text_color=TEXT_WHITE,
                    font=("Segoe UI", 14, "bold")
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    border_width=0,
                    text_color=TEXT_MUTED,
                    font=("Segoe UI", 14, "normal")
                )

    def process_ui_queue(self):
        try:
            while True:
                message_type, message= self.ui_queue.get_nowait()
               

                if message_type == "status":
                    self.listen_label.configure(text=message)

                elif message_type == "input_prompt":
                    self.awaiting_backend_input = True
                    self.listen_label.configure(text=message)
                    self.deiconify()
                    self.lift()
                    self.focus_force()
                    self.command_entry.focus_set()

                elif message_type == "analyze_result":
                    self.show_analyze_result(message)

                elif message_type == "refresh_activity":
                    self.refresh_recent_activity()
    
                elif message_type == "listening":
                    self.is_listening = message

                elif message_type == "close":
                    self.after(1500, self.destroy)
                    return

        except queue.Empty:
            pass

        self.after(100, self.process_ui_queue)

    def show_analyze_result(self, result):
            file_name = result.get("file_name", "Unknown file")
            findings = result.get("findings", [])
    
            if findings:
                message = (
                    f"File: {file_name}\n"
                    f"Privacy Warning!\n"
                    f"Detected: {', '.join(findings)}"
                )
                color = "#FFB74D"
    
            else:
                message = (
                    f"File: {file_name}\n"
                    "No sensitive information detected."
                )
                color = GREEN_ONLINE
    
            self.analysis_result_label.configure(
                text=message,
                text_color=color
            )

    def toggle_listening(self, event=None):
        
        if self.command_running:
            return

        self.command_running = True

        self.ui_queue.put(("listening", True))
        self.ui_queue.put(("status", "Listening..."))

        threading.Thread(
            target=self._voice_worker,
            daemon=True
        ).start()


    def submit_keyboard_command(self, event=None):
        print("SEND BUTTON CLICKED")
        command = self.command_entry.get().strip().lower()

        print("Typed command:", command)

        if not command:
            return

        # Secret code response
        if self.awaiting_backend_input:
            self.command_entry.delete(0, "end")
            self.awaiting_backend_input = False
            self.backend_input_queue.put(command)
            self.withdraw()
            return

        self.command_entry.delete(0, "end")

        if self.command_running:
            self.keyboard_queue.put(command)
            self.ui_queue.put((
                "status",
                f"Keyboard command queued: {command}"
            ))
            return

        self.command_running = True

        threading.Thread(
            target=self._keyboard_command_worker,
            args=(command,),
            daemon=True
        ).start()


    def _keyboard_command_worker(self, command):

        try:
            if command == "stop":
                self.ui_queue.put((
                    "status",
                    "Voice listening is not active."
                ))
                return

            self.ui_queue.put((
                "status",
                f"Executing: {command}"
            ))

            result = handle_command(command, self.request_backend_input,self.send_analyze_result)
            #self.ui_queue.put(("refresh_activity",None))

            if result is False:
                self.ui_queue.put(("status", "Goodbye Boss!"))
                self.ui_queue.put(("close", None))
                return

            self.ui_queue.put(("status", "Ready"))

        except Exception as error:
            self.ui_queue.put((
                "status",
                f"Error: {error}"
            ))

        finally:
            self.command_running = False

    def _voice_worker(self):
        try:
            while True:

                # First check keyboard command queue
                try:
                    command = self.keyboard_queue.get_nowait()

                except queue.Empty:
                    self.ui_queue.put(("listening", True))
                    self.ui_queue.put(("status", "Listening..."))

                    command = (listen() or "").strip().lower()
                    print("Voice command:",repr(command))

                    # Check keyboard queue again
                    try:
                        keyboard_command = self.keyboard_queue.get_nowait()

                        if keyboard_command:
                            command = keyboard_command

                    except queue.Empty:
                        pass

                if not command:
                    self.ui_queue.put((
                        "status",
                        "I couldn't hear you. Listening again..."
                    ))
                    continue

                self.ui_queue.put(("listening", False))

                self.ui_queue.put((
                    "status",
                    f"Executing: {command}"
                ))

                # Send command to existing backend
                result = handle_command(command, self.request_backend_input, self.send_analyze_result)
                #self.ui_queue.put(("refresh_activity",None))
                self.ui_queue.put(("status", "Ready"))

                # Stop voice listening, keep LEO open
                if command == "stop":
                    self.ui_queue.put(("status", "Okay Boss"))
                    break

                # Exit LEO
                if result is False:
                    self.ui_queue.put(("status", "Goodbye Boss!"))
                    self.ui_queue.put(("close", None))
                    break

                self.ui_queue.put(("status", "Ready"))

        except Exception as error:
            self.ui_queue.put((
                "status",
               f"Error: {error}"
            ))

        finally:
            self.ui_queue.put(("listening", False))
            self.command_running = False


    def trigger_action(self, action_name):

        if self.command_running:
            return

        commands = {
            "Open Files": "open files",
            "Search Web": "open google",
            "Send Email": "gmail",
            "WhatsApp Message": "whatsapp"
        }

        command = commands.get(action_name)

        if not command:
            return

        self.command_running = True
        self.ui_queue.put(("status", f"Opening {action_name}..."))

        threading.Thread(
            target=self._command_worker,
            args=(command,),
            daemon=True
        ).start()


    def _command_worker(self, command):

        try:
            handle_command(command)
            self.ui_queue.put(("status", "Ready"))

        except Exception as error:
            self.ui_queue.put(("status", f"Error: {error}"))

        finally:
            self.command_running = False


    def font_exists(self, font_name):
        return font_name in tkfont.families()

    def toggle_maximize(self):

        if not self.is_maximized:
            self.normal_geometry = self.geometry()
            self.state("zoomed")
            self.is_maximized = True

        else:
            self.state("normal")
            self.geometry(self.normal_geometry)
            self.is_maximized = False

    def minimize_window(self):
        self._was_minimized = True
        self.overrideredirect(False)
        self.iconify()

    def _on_restore(self, event=None):
        if getattr(self, "_was_minimized", False):
            self.after(100, self._restore_borderless)

    def _restore_borderless(self):
        if self.state() != "iconic":
            self.overrideredirect(True)
            self._was_minimized = False


    # ---------------------------------------------------------
    # MANUAL WINDOW RESIZING (Mouse Edges & Corners)
    # ---------------------------------------------------------

    def _get_resize_edge(self, event):

        x = event.x_root - self.winfo_rootx()
        y = event.y_root - self.winfo_rooty()

        width = self.winfo_width()
        height = self.winfo_height()
        border = self.resize_border

        left = x <= border
        right = x >= width - border
        top = y <= border
        bottom = y >= height - border

        if top and left:
            return "nw"
        elif top and right:
            return "ne"
        elif bottom and left:
            return "sw"
        elif bottom and right:
            return "se"
        elif left:
            return "w"
        elif right:
            return "e"
        elif top:
            return "n"
        elif bottom:
            return "s"

        return None

    def _update_resize_cursor(self, event):

        if self.is_maximized or self._resize_edge:
            return

        edge = self._get_resize_edge(event)

        cursors = {
            "nw": "size_nw_se",
            "se": "size_nw_se",
            "ne": "size_ne_sw",
            "sw": "size_ne_sw",
            "n": "size_ns",
            "s": "size_ns",
            "e": "size_we",
            "w": "size_we"
        }

        self.configure(cursor=cursors.get(edge, "arrow"))

    def _start_resize(self, event):

        if self.is_maximized:
            return

        edge = self._get_resize_edge(event)

        if not edge:
            return

        self._resize_edge = edge

        self._resize_start_x = event.x_root
        self._resize_start_y = event.y_root

        self._resize_start_width = self.winfo_width()
        self._resize_start_height = self.winfo_height()

        self._resize_start_left = self.winfo_x()
        self._resize_start_top = self.winfo_y()

    def _do_resize(self, event):

        if not self._resize_edge:
            return

        dx = event.x_root - self._resize_start_x
        dy = event.y_root - self._resize_start_y

        width = self._resize_start_width
        height = self._resize_start_height

        x = self._resize_start_left
        y = self._resize_start_top

        edge = self._resize_edge

        # Horizontal resizing
        if "e" in edge:
            width = max(self.min_width, self._resize_start_width + dx)

        elif "w" in edge:
            width = max(self.min_width, self._resize_start_width - dx)
            x = self._resize_start_left + self._resize_start_width - width

        # Vertical resizing
        if "s" in edge:
            height = max(self.min_height, self._resize_start_height + dy)

        elif "n" in edge:
            height = max(self.min_height, self._resize_start_height - dy)
            y = self._resize_start_top + self._resize_start_height - height

        self.geometry(f"{width}x{height}+{x}+{y}")

    def _stop_resize(self, event=None):

        self._resize_edge = None

    def start_move(self, event):

        if self._resize_edge or self.is_maximized:
            return

        self._drag_x = event.x_root - self.winfo_x()
        self._drag_y = event.y_root - self.winfo_y()


    def do_move(self, event):

        if self._resize_edge or self.is_maximized:
            return

        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y

        self.geometry(f"+{x}+{y}")


if __name__ == "__main__":
    app = LeoAssistantUI()
    app.mainloop()