"""
=============================================================================
EMAIL DESKTOP AGENT - GUI (Graphical User Interface)
=============================================================================
File    : gui_agent.py
Purpose : Provides a visual window to control and monitor the Email Agent.
Built   : Using tkinter (comes built-in with Python, no extra install needed)

HOW TO RUN:
    python gui_agent.py

WHAT YOU WILL SEE:
    A window with 4 tabs:
      1. Dashboard  - Statistics and system resource bars
      2. Emails     - Color-coded table of classified emails
      3. Actions Log- Live log of everything the agent does
      4. Settings   - Change agent settings without editing config.py
    Plus: Connect / Start / Stop / Refresh buttons at the bottom.

THREADING MODEL:
    - The GUI runs on the MAIN thread (tkinter event loop).
    - The email agent runs on a BACKGROUND thread.
    - They communicate via a thread-safe Queue (like passing notes).
    - This prevents the GUI from freezing while the agent works.
=============================================================================
"""

# =============================================================================
# IMPORTS
# =============================================================================

# tkinter is Python's built-in GUI library (no pip install needed)
import tkinter as tk                     # Main GUI toolkit
from tkinter import ttk                  # Themed widgets (modern look)
from tkinter import scrolledtext         # Scrollable text widget (for the log)
from tkinter import messagebox           # Pop-up message boxes (alerts)

# threading lets us run the agent in the background so the GUI doesn't freeze
import threading

# queue is a thread-safe way to pass messages between threads
import queue

# Standard library imports
import time                              # For sleep/delays
import gc                                # Garbage collector (memory cleanup)
import sys                               # System functions
import os                                # Operating system functions
import logging                           # For capturing log messages
from datetime import datetime            # For timestamps

# psutil for system resource monitoring (memory, CPU)
import psutil

# Import our existing Email Agent components
from email_desktop_agent import (
    AgentController,        # The main controller that runs cycles
    EmailFact,              # Fact class for emails (used by Experta)
    SystemStatus,           # Fact class for system info
)
from email_utils import get_system_status   # Quick system health check
import config                               # All settings


# =============================================================================
# CUSTOM LOG HANDLER - Captures log messages for the GUI
# =============================================================================

class QueueLogHandler(logging.Handler):
    """
    A custom logging handler that puts log messages into a Queue.

    The existing agent uses Python's logging module to write messages.
    This handler intercepts those messages and sends them to the GUI
    so they appear in the Actions Log tab.

    Think of it like a mail forwarder:
    - The agent writes to its diary (logger).
    - This handler copies each entry and sends it to the GUI's inbox (queue).
    """

    def __init__(self, ui_queue):
        """
        Args:
            ui_queue: A queue.Queue where log messages will be placed.
        """
        super().__init__()           # Initialize the parent logging.Handler
        self._queue = ui_queue       # Store reference to the shared queue

    def emit(self, record):
        """
        Called automatically whenever a log message is created.

        Args:
            record: A logging.LogRecord containing the message details.
        """
        # Format the record into a readable string
        msg = self.format(record)

        # Determine the color tag based on content
        tag = record.levelname  # "INFO", "WARNING", "ERROR"

        # Override tag if message contains category keywords
        if "SPAM" in msg:
            tag = "SPAM"
        elif "IMPORTANT" in msg:
            tag = "IMPORTANT"
        elif "NEWSLETTER" in msg:
            tag = "NEWSLETTER"

        # Put the message in the queue for the GUI to pick up
        self._queue.put({"type": "log", "text": msg, "tag": tag})


# =============================================================================
# MAIN GUI CLASS
# =============================================================================

class EmailAgentGUI:
    """
    The main GUI application for the Email Desktop Agent.

    This class creates a window with tabs, buttons, and displays.
    It wraps the existing AgentController and runs it in a background thread.
    """

    # --- Color Constants (for consistent styling) ---
    COLOR_HEADER  = "#2c3e50"    # Dark blue-gray (header bar)
    COLOR_GREEN   = "#27ae60"    # Green (connected, important emails)
    COLOR_RED     = "#e74c3c"    # Red (disconnected, spam, errors)
    COLOR_BLUE    = "#2980b9"    # Blue (newsletters)
    COLOR_ORANGE  = "#f39c12"    # Orange (warnings)
    COLOR_GRAY    = "#95a5a6"    # Gray (disabled/inactive)
    COLOR_BG_DARK = "#1e1e1e"    # Dark background (log terminal)
    COLOR_FG_LIGHT = "#dcdcdc"   # Light text on dark background

    # --- Timing Constants ---
    POLL_INTERVAL_MS    = 500    # Check queue every 500ms (half a second)
    RESOURCE_UPDATE_MS  = 3000   # Update resource bars every 3 seconds

    def __init__(self, root):
        """
        Initialize the entire GUI application.

        Args:
            root: The tk.Tk() main window object.
        """
        self.root = root

        # Create the backend controller (same one used in CLI mode)
        self.controller = AgentController()

        # --- Threading Primitives ---
        # Queue for passing messages from background thread to GUI thread
        self._ui_queue = queue.Queue()

        # Event flag: when set, the background thread keeps running
        self._agent_event = threading.Event()

        # Reference to the background thread (None when not running)
        self._agent_thread = None

        # Lock for safely reading shared data between threads
        self._lock = threading.Lock()

        # --- State Flags ---
        self._connected = False       # Are we connected to the email server?
        self._agent_started = False   # Is the agent running?

        # --- Email Cache ---
        # Store email details (sender, subject) so we can display them
        # The expert system only stores classifications, not the raw email info
        self._email_cache = {}  # msg_id -> {"sender": ..., "subject": ..., "date_str": ...}

        # --- Build the UI ---
        self._configure_root()
        self._build_styles()
        self._build_header()
        self._build_notebook()
        self._build_control_bar()

        # --- Set up log handler to capture agent's log messages ---
        agent_logger = logging.getLogger("EmailDesktopAgent")
        self._log_handler = QueueLogHandler(self._ui_queue)
        self._log_handler.setFormatter(logging.Formatter(
            "%(levelname)s - %(message)s"
        ))
        agent_logger.addHandler(self._log_handler)

        # --- Start periodic tasks ---
        # Poll the queue for messages from the background thread
        self.root.after(self.POLL_INTERVAL_MS, self._poll_queue)
        # Update resource bars periodically
        self.root.after(self.RESOURCE_UPDATE_MS, self._update_resources_periodic)

        # --- Handle window close gracefully ---
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Log initial message
        self._append_log("Email Desktop Agent GUI started. Click 'Connect' to begin.", "INFO")

    # =====================================================================
    # UI BUILDING METHODS
    # =====================================================================

    def _configure_root(self):
        """Set up the main window: title, size, position."""
        self.root.title("Email Desktop Agent")
        # Window size
        w, h = 1020, 700
        # Center the window on screen
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = (screen_w - w) // 2
        y = (screen_h - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.minsize(800, 550)

    def _build_styles(self):
        """Configure ttk styles for a modern, clean appearance."""
        self.style = ttk.Style()
        self.style.theme_use("clam")  # "clam" looks clean on all platforms

        # Style for the big numbers in stat cards
        self.style.configure("CardValue.TLabel",
                             font=("Segoe UI", 28, "bold"))
        # Style for card titles
        self.style.configure("CardTitle.TLabel",
                             font=("Segoe UI", 10))
        # Style for the email treeview
        self.style.configure("Email.Treeview",
                             rowheight=28,
                             font=("Segoe UI", 10))
        self.style.configure("Email.Treeview.Heading",
                             font=("Segoe UI", 10, "bold"))
        # Progress bar styles (different colors for different levels)
        self.style.configure("green.Horizontal.TProgressbar",
                             troughcolor="#ecf0f1", background=self.COLOR_GREEN)
        self.style.configure("orange.Horizontal.TProgressbar",
                             troughcolor="#ecf0f1", background=self.COLOR_ORANGE)
        self.style.configure("red.Horizontal.TProgressbar",
                             troughcolor="#ecf0f1", background=self.COLOR_RED)

    def _build_header(self):
        """Build the dark header bar at the top of the window."""
        # Header frame (dark background)
        self._header = tk.Frame(self.root, bg=self.COLOR_HEADER, height=56)
        self._header.pack(fill=tk.X, side=tk.TOP)
        self._header.pack_propagate(False)  # Don't shrink

        # Status dot (green=connected, red=disconnected)
        self._dot_canvas = tk.Canvas(
            self._header, width=18, height=18,
            bg=self.COLOR_HEADER, highlightthickness=0
        )
        self._dot_canvas.pack(side=tk.LEFT, padx=(12, 4), pady=18)
        # Draw a red circle (disconnected initially)
        self._dot_id = self._dot_canvas.create_oval(
            2, 2, 16, 16, fill=self.COLOR_RED, outline=""
        )

        # Status text label
        self._lbl_status = tk.Label(
            self._header, text="Disconnected", fg="white",
            bg=self.COLOR_HEADER, font=("Segoe UI", 11, "bold")
        )
        self._lbl_status.pack(side=tk.LEFT, padx=(0, 16))

        # Email address label
        self._lbl_email = tk.Label(
            self._header, text=config.EMAIL_ADDRESS, fg="#bdc3c7",
            bg=self.COLOR_HEADER, font=("Segoe UI", 10)
        )
        self._lbl_email.pack(side=tk.LEFT)

        # Cycle count label (right side)
        self._lbl_cycle = tk.Label(
            self._header, text="Cycle: 0", fg="white",
            bg=self.COLOR_HEADER, font=("Segoe UI", 10)
        )
        self._lbl_cycle.pack(side=tk.RIGHT, padx=12)

    def _build_notebook(self):
        """Create the tabbed notebook with 4 tabs."""
        self._notebook = ttk.Notebook(self.root)
        self._notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(4, 0))

        # Create tab frames
        self._tab_dashboard = ttk.Frame(self._notebook)
        self._tab_emails = ttk.Frame(self._notebook)
        self._tab_actions = ttk.Frame(self._notebook)
        self._tab_settings = ttk.Frame(self._notebook)

        # Add tabs to the notebook
        self._notebook.add(self._tab_dashboard, text="  Dashboard  ")
        self._notebook.add(self._tab_emails, text="  Emails  ")
        self._notebook.add(self._tab_actions, text="  Actions Log  ")
        self._notebook.add(self._tab_settings, text="  Settings  ")

        # Build each tab's content
        self._build_dashboard_tab()
        self._build_emails_tab()
        self._build_actions_tab()
        self._build_settings_tab()

    def _build_dashboard_tab(self):
        """Build the Dashboard tab: stat cards + resource bars."""
        # --- Statistics Cards ---
        cards_frame = ttk.Frame(self._tab_dashboard)
        cards_frame.pack(fill=tk.X, padx=10, pady=10)

        # Configure grid: 3 columns, equal width
        for col in range(3):
            cards_frame.columnconfigure(col, weight=1, uniform="card")

        # Card definitions: (row, col, title, color, attribute_name)
        card_defs = [
            (0, 0, "Total Processed", None, "_lbl_stat_total"),
            (0, 1, "Spam Detected",   self.COLOR_RED, "_lbl_stat_spam"),
            (0, 2, "Important",       self.COLOR_GREEN, "_lbl_stat_important"),
            (1, 0, "Newsletters",     self.COLOR_BLUE, "_lbl_stat_newsletter"),
            (1, 1, "Auto-Replies",    None, "_lbl_stat_replies"),
            (1, 2, "Errors",          self.COLOR_RED, "_lbl_stat_errors"),
        ]

        for row, col, title, color, attr_name in card_defs:
            # Create a labeled frame for each card
            card = ttk.LabelFrame(cards_frame, text=title)
            card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

            # Create the big number label inside the card
            lbl = ttk.Label(card, text="0", style="CardValue.TLabel",
                            anchor=tk.CENTER)
            if color:
                lbl.configure(foreground=color)
            lbl.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)

            # Store reference so we can update it later
            setattr(self, attr_name, lbl)

        # --- System Resources ---
        res_frame = ttk.LabelFrame(self._tab_dashboard, text="System Resources")
        res_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        res_frame.columnconfigure(1, weight=1)

        # Memory bar
        ttk.Label(res_frame, text="Memory:", width=8).grid(
            row=0, column=0, padx=(10, 5), pady=5, sticky="e")
        self._bar_memory = ttk.Progressbar(
            res_frame, maximum=100, mode="determinate",
            style="green.Horizontal.TProgressbar")
        self._bar_memory.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self._lbl_mem_pct = ttk.Label(res_frame, text="0%", width=6)
        self._lbl_mem_pct.grid(row=0, column=2, padx=(5, 10), pady=5)

        # CPU bar
        ttk.Label(res_frame, text="CPU:", width=8).grid(
            row=1, column=0, padx=(10, 5), pady=5, sticky="e")
        self._bar_cpu = ttk.Progressbar(
            res_frame, maximum=100, mode="determinate",
            style="green.Horizontal.TProgressbar")
        self._bar_cpu.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        self._lbl_cpu_pct = ttk.Label(res_frame, text="0%", width=6)
        self._lbl_cpu_pct.grid(row=1, column=2, padx=(5, 10), pady=5)

        # Disk bar
        ttk.Label(res_frame, text="Disk:", width=8).grid(
            row=2, column=0, padx=(10, 5), pady=5, sticky="e")
        self._bar_disk = ttk.Progressbar(
            res_frame, maximum=100, mode="determinate",
            style="green.Horizontal.TProgressbar")
        self._bar_disk.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        self._lbl_disk_pct = ttk.Label(res_frame, text="0%", width=6)
        self._lbl_disk_pct.grid(row=2, column=2, padx=(5, 10), pady=5)

        # Memory limit info line
        self._lbl_mem_info = ttk.Label(
            res_frame, text=f"Memory Limit: {config.MAX_MEMORY_PERCENT}%",
            foreground=self.COLOR_GRAY)
        self._lbl_mem_info.grid(row=3, column=0, columnspan=3, padx=10, pady=(0, 5))

    def _build_emails_tab(self):
        """Build the Emails tab: treeview table + detail panel."""
        # --- Treeview (the table) ---
        tree_frame = ttk.Frame(self._tab_emails)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Define columns
        columns = ("id", "sender", "subject", "category", "priority", "folder")

        self._email_tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings",
            style="Email.Treeview", selectmode="browse"
        )

        # Configure each column
        self._email_tree.heading("id", text="ID")
        self._email_tree.heading("sender", text="Sender")
        self._email_tree.heading("subject", text="Subject")
        self._email_tree.heading("category", text="Category")
        self._email_tree.heading("priority", text="Priority")
        self._email_tree.heading("folder", text="Folder")

        self._email_tree.column("id", width=50, anchor=tk.CENTER, stretch=False)
        self._email_tree.column("sender", width=200, anchor=tk.W, stretch=False)
        self._email_tree.column("subject", width=320, anchor=tk.W, stretch=True)
        self._email_tree.column("category", width=90, anchor=tk.CENTER, stretch=False)
        self._email_tree.column("priority", width=70, anchor=tk.CENTER, stretch=False)
        self._email_tree.column("folder", width=100, anchor=tk.W, stretch=False)

        # Color-coded row tags
        self._email_tree.tag_configure("spam", background="#fadbd8")       # Light red
        self._email_tree.tag_configure("important", background="#d5f5e3")  # Light green
        self._email_tree.tag_configure("newsletter", background="#d6eaf8") # Light blue
        self._email_tree.tag_configure("general", background="#ffffff")    # White

        # Scrollbar
        tree_scroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL,
                                    command=self._email_tree.yview)
        self._email_tree.configure(yscrollcommand=tree_scroll.set)

        self._email_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Bind row selection event
        self._email_tree.bind("<<TreeviewSelect>>", self._on_email_select)

        # --- Detail Panel (below the table) ---
        detail_frame = ttk.LabelFrame(self._tab_emails, text="Email Details")
        detail_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        # Detail labels
        self._lbl_detail = tk.Label(
            detail_frame, text="Select an email from the table above to see details.",
            anchor=tk.W, justify=tk.LEFT, font=("Segoe UI", 10),
            wraplength=900
        )
        self._lbl_detail.pack(fill=tk.X, padx=10, pady=8)

    def _build_actions_tab(self):
        """Build the Actions Log tab: terminal-style scrolling log."""
        self._log_text = scrolledtext.ScrolledText(
            self._tab_actions,
            state=tk.DISABLED,                  # Read-only by default
            font=("Consolas", 10),              # Monospace font
            bg=self.COLOR_BG_DARK,              # Dark background
            fg=self.COLOR_FG_LIGHT,             # Light text
            insertbackground=self.COLOR_FG_LIGHT,
            wrap=tk.WORD,
            padx=8, pady=8,
        )
        self._log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Define color tags for different message types
        self._log_text.tag_configure("INFO", foreground=self.COLOR_FG_LIGHT)
        self._log_text.tag_configure("WARNING", foreground=self.COLOR_ORANGE)
        self._log_text.tag_configure("ERROR", foreground=self.COLOR_RED)
        self._log_text.tag_configure("SPAM", foreground=self.COLOR_RED)
        self._log_text.tag_configure("IMPORTANT", foreground=self.COLOR_GREEN)
        self._log_text.tag_configure("NEWSLETTER", foreground=self.COLOR_BLUE)

    def _build_settings_tab(self):
        """Build the Settings tab: editable configuration fields."""
        inner = ttk.Frame(self._tab_settings)
        inner.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        inner.columnconfigure(1, weight=1)

        row = 0

        # Check Interval
        ttk.Label(inner, text="Check Interval (seconds):").grid(
            row=row, column=0, sticky="e", padx=(0, 10), pady=8)
        self._ent_interval = ttk.Entry(inner, width=12)
        self._ent_interval.insert(0, str(config.CHECK_INTERVAL))
        self._ent_interval.grid(row=row, column=1, sticky="w", pady=8)
        row += 1

        # Batch Size
        ttk.Label(inner, text="Batch Size:").grid(
            row=row, column=0, sticky="e", padx=(0, 10), pady=8)
        self._ent_batch = ttk.Entry(inner, width=12)
        self._ent_batch.insert(0, str(config.BATCH_SIZE))
        self._ent_batch.grid(row=row, column=1, sticky="w", pady=8)
        row += 1

        # Max Memory %
        ttk.Label(inner, text="Max Memory (%):").grid(
            row=row, column=0, sticky="e", padx=(0, 10), pady=8)
        self._ent_memory = ttk.Entry(inner, width=12)
        self._ent_memory.insert(0, str(config.MAX_MEMORY_PERCENT))
        self._ent_memory.grid(row=row, column=1, sticky="w", pady=8)
        row += 1

        # Auto-Reply Toggle
        ttk.Label(inner, text="Auto-Reply Enabled:").grid(
            row=row, column=0, sticky="e", padx=(0, 10), pady=8)
        self._var_auto_reply = tk.BooleanVar(value=config.AUTO_REPLY_ENABLED)
        self._chk_auto_reply = ttk.Checkbutton(
            inner, variable=self._var_auto_reply, text="Enabled")
        self._chk_auto_reply.grid(row=row, column=1, sticky="w", pady=8)
        row += 1

        # Priority Senders (multi-line text)
        ttk.Label(inner, text="Priority Senders\n(one per line):").grid(
            row=row, column=0, sticky="ne", padx=(0, 10), pady=8)
        self._txt_senders = tk.Text(inner, width=40, height=6,
                                     font=("Segoe UI", 10))
        # Pre-fill with current priority senders
        senders_text = "\n".join(config.PRIORITY_SENDERS)
        self._txt_senders.insert("1.0", senders_text)
        self._txt_senders.grid(row=row, column=1, sticky="w", pady=8)
        row += 1

        # Apply Settings Button
        self._btn_save = ttk.Button(inner, text="Apply Settings",
                                     command=self._on_save_settings)
        self._btn_save.grid(row=row, column=1, sticky="w", pady=(8, 4))
        row += 1

        # Info note
        ttk.Label(inner, text="Changes apply to this session only.",
                  foreground=self.COLOR_GRAY).grid(
            row=row, column=0, columnspan=2, pady=(0, 8))

    def _build_control_bar(self):
        """Build the bottom control bar with buttons."""
        bar = ttk.Frame(self.root)
        bar.pack(fill=tk.X, side=tk.BOTTOM, padx=8, pady=8)

        # Connect button
        self._btn_connect = ttk.Button(bar, text="Connect",
                                        command=self._on_connect)
        self._btn_connect.pack(side=tk.LEFT, padx=4)

        # Start Agent button
        self._btn_start = ttk.Button(bar, text="Start Agent",
                                      command=self._on_start, state=tk.DISABLED)
        self._btn_start.pack(side=tk.LEFT, padx=4)

        # Stop Agent button
        self._btn_stop = ttk.Button(bar, text="Stop Agent",
                                     command=self._on_stop, state=tk.DISABLED)
        self._btn_stop.pack(side=tk.LEFT, padx=4)

        # Refresh button
        self._btn_refresh = ttk.Button(bar, text="Refresh",
                                        command=self._on_refresh)
        self._btn_refresh.pack(side=tk.LEFT, padx=4)

        # Last check time label (right side)
        self._lbl_last_check = ttk.Label(bar, text="Last check: --")
        self._lbl_last_check.pack(side=tk.RIGHT, padx=8)

    # =====================================================================
    # BUTTON CALLBACKS (User Actions)
    # =====================================================================

    def _on_connect(self):
        """
        Handle the Connect button click.
        Connects to the email server in a background thread
        to avoid freezing the GUI.
        """
        self._btn_connect.configure(state=tk.DISABLED)
        self._append_log("Connecting to email server...", "INFO")

        def _connect_thread():
            # This runs in a background thread
            success = self.controller.email_manager.connect_imap()
            # Send result to the GUI thread via the queue
            self._ui_queue.put({"type": "connect_result", "success": success})

        t = threading.Thread(target=_connect_thread, daemon=True)
        t.start()

    def _on_start(self):
        """Handle the Start Agent button click."""
        if not self._connected:
            messagebox.showwarning("Not Connected",
                                   "Please connect to the email server first.")
            return

        if self._agent_started:
            return  # Already running

        self._agent_started = True
        self._agent_event.set()  # Signal the background thread to run

        # Create and start the background thread
        self._agent_thread = threading.Thread(
            target=self._agent_thread_target, daemon=True)
        self._agent_thread.start()

        # Update button states
        self._btn_start.configure(state=tk.DISABLED)
        self._btn_stop.configure(state=tk.NORMAL)
        self._btn_connect.configure(state=tk.DISABLED)

        self._append_log("Agent started. Monitoring emails...", "INFO")

    def _on_stop(self):
        """Handle the Stop Agent button click."""
        self._agent_event.clear()  # Signal the background thread to stop
        self.controller.running = False

        # Update button states
        self._btn_start.configure(state=tk.NORMAL)
        self._btn_stop.configure(state=tk.DISABLED)

        self._append_log("Stopping agent...", "WARNING")

    def _on_refresh(self):
        """Handle the Refresh button click (manual update)."""
        # Update resource bars
        self._update_resources()

        # Update stats from the agent
        with self._lock:
            stats = dict(self.controller.agent.stats)
        self._update_dashboard_stats(stats)

        self._append_log("Manual refresh completed.", "INFO")

    def _on_save_settings(self):
        """Validate and apply settings from the Settings tab."""
        try:
            # Read and validate values
            interval = int(self._ent_interval.get())
            batch = int(self._ent_batch.get())
            memory = int(self._ent_memory.get())

            if interval < 30:
                messagebox.showwarning("Invalid", "Check Interval must be at least 30 seconds.")
                return
            if batch < 1 or batch > 50:
                messagebox.showwarning("Invalid", "Batch Size must be between 1 and 50.")
                return
            if memory < 50 or memory > 95:
                messagebox.showwarning("Invalid", "Max Memory must be between 50% and 95%.")
                return

            # Read priority senders
            senders_text = self._txt_senders.get("1.0", tk.END)
            senders = [s.strip() for s in senders_text.strip().split("\n") if s.strip()]

            # Apply to config module (runtime override)
            config.CHECK_INTERVAL = interval
            config.BATCH_SIZE = batch
            config.MAX_MEMORY_PERCENT = memory
            config.AUTO_REPLY_ENABLED = self._var_auto_reply.get()
            config.PRIORITY_SENDERS = senders

            # Update memory limit display
            self._lbl_mem_info.configure(
                text=f"Memory Limit: {memory}%")

            self._append_log(
                f"Settings updated: Interval={interval}s, Batch={batch}, "
                f"Memory={memory}%, AutoReply={self._var_auto_reply.get()}, "
                f"VIP Senders={len(senders)}", "INFO")

            messagebox.showinfo("Settings", "Settings applied successfully.")

        except ValueError:
            messagebox.showwarning("Invalid Input",
                                   "Please enter valid numbers for Interval, Batch Size, and Memory.")

    def _on_email_select(self, event):
        """Handle row selection in the email Treeview."""
        selection = self._email_tree.selection()
        if not selection:
            return

        item = self._email_tree.item(selection[0])
        values = item["values"]

        if len(values) >= 6:
            msg_id = str(values[0])
            sender = values[1]
            subject = values[2]
            category = values[3]
            priority = values[4]
            folder = values[5]

            # Get reason from classifications
            cls = self.controller.agent.classifications.get(msg_id, {})
            reason = cls.get("reason", "N/A")

            detail_text = (
                f"Sender: {sender}\n"
                f"Subject: {subject}\n"
                f"Category: {category}  |  Priority: {priority}/5  |  Folder: {folder}\n"
                f"Reason: {reason}"
            )
            self._lbl_detail.configure(text=detail_text)

    # =====================================================================
    # BACKGROUND THREAD (Agent Processing)
    # =====================================================================

    def _agent_thread_target(self):
        """
        Entry point for the background agent thread.
        Runs email processing cycles until stopped.

        IMPORTANT: This method NEVER touches any tkinter widget directly.
        All UI updates go through self._ui_queue.
        """
        try:
            self.controller.running = True
            cycle_num = self.controller.cycle_count

            while self._agent_event.is_set():
                cycle_num += 1
                self.controller.cycle_count = cycle_num

                self._ui_queue.put({
                    "type": "log",
                    "text": f"--- Cycle #{cycle_num} starting ---",
                    "tag": "INFO"
                })

                # Check system resources
                if not self.controller._check_system_resources():
                    self._ui_queue.put({
                        "type": "log",
                        "text": f"Cycle #{cycle_num}: Resources low, skipping.",
                        "tag": "WARNING"
                    })
                    gc.collect()
                    self._interruptible_sleep(config.CHECK_INTERVAL)
                    continue

                # Fetch unread emails
                emails = self.controller.email_manager.fetch_unread_emails(
                    max_count=config.BATCH_SIZE
                )

                if not emails:
                    self._ui_queue.put({
                        "type": "log",
                        "text": f"Cycle #{cycle_num}: No new unread emails.",
                        "tag": "INFO"
                    })
                else:
                    # Reset the expert system and declare facts
                    self.controller.agent.reset()

                    for email_data in emails:
                        self.controller.agent.declare(EmailFact(
                            msg_id=email_data["msg_id"],
                            sender=email_data["sender"],
                            subject=email_data["subject"],
                            body=email_data["body"],
                            date_str=email_data["date_str"],
                            has_attach=email_data["has_attach"],
                            is_read=email_data["is_read"],
                            size=email_data["size"],
                        ))

                    # Declare system status
                    mem = psutil.virtual_memory().percent
                    cpu = psutil.cpu_percent(interval=0.1)
                    self.controller.agent.declare(
                        SystemStatus(memory_percent=mem, cpu_percent=cpu))

                    # Run the Experta expert system rules
                    self.controller.agent.run()

                    # Execute pending actions (move emails, send replies, etc.)
                    self.controller._execute_actions()

                    # Clean up memory
                    gc.collect()

                self.controller.last_check_time = datetime.now()

                # Snapshot data safely for the UI
                with self._lock:
                    stats_copy = dict(self.controller.agent.stats)
                    class_copy = {
                        str(k): dict(v)
                        for k, v in self.controller.agent.classifications.items()
                    }

                # Send cycle results to the GUI
                self._ui_queue.put({
                    "type": "cycle_done",
                    "cycle_count": cycle_num,
                    "stats": stats_copy,
                    "classifications": class_copy,
                    "emails": emails if emails else [],
                    "last_check": datetime.now().strftime("%H:%M:%S"),
                })

                # Wait for next cycle (interruptible)
                self._interruptible_sleep(config.CHECK_INTERVAL)

        except Exception as e:
            self._ui_queue.put({
                "type": "agent_stopped",
                "error": str(e)
            })
            return

        self.controller.running = False
        self._ui_queue.put({"type": "agent_stopped"})

    def _interruptible_sleep(self, seconds):
        """
        Sleep for 'seconds' but check every 1 second if we should stop.
        This allows the Stop button to take effect within 1 second.
        """
        elapsed = 0
        while elapsed < seconds and self._agent_event.is_set():
            time.sleep(1)
            elapsed += 1

    # =====================================================================
    # QUEUE POLLING AND UI UPDATES (Main Thread Only)
    # =====================================================================

    def _poll_queue(self):
        """
        Check the message queue and process any messages from the background thread.
        Called every 500ms by tkinter's after() mechanism.
        """
        try:
            while True:
                msg = self._ui_queue.get_nowait()
                msg_type = msg.get("type")

                if msg_type == "connect_result":
                    self._handle_connect_result(msg)
                elif msg_type == "cycle_done":
                    self._handle_cycle_done(msg)
                elif msg_type == "agent_stopped":
                    self._handle_agent_stopped(msg)
                elif msg_type == "log":
                    self._append_log(msg["text"], msg.get("tag", "INFO"))

        except queue.Empty:
            pass  # No messages - that's fine

        # Re-schedule this method to run again
        self.root.after(self.POLL_INTERVAL_MS, self._poll_queue)

    def _handle_connect_result(self, msg):
        """Process the result of a connection attempt."""
        if msg["success"]:
            self._connected = True
            # Update header: green dot and "Connected" text
            self._dot_canvas.itemconfig(self._dot_id, fill=self.COLOR_GREEN)
            self._lbl_status.configure(text="Connected")
            # Enable Start button
            self._btn_start.configure(state=tk.NORMAL)
            self._append_log(
                f"Connected to {config.EMAIL_ADDRESS} successfully!", "INFO")
        else:
            # Re-enable Connect button so user can try again
            self._btn_connect.configure(state=tk.NORMAL)
            self._append_log("Connection FAILED. Check your credentials.", "ERROR")
            messagebox.showerror(
                "Connection Failed",
                "Could not connect to the email server.\n\n"
                "Check your email address and App Password in config.py."
            )

    def _handle_cycle_done(self, msg):
        """Process results after an agent cycle completes."""
        # Update cycle count in header
        self._lbl_cycle.configure(text=f"Cycle: {msg['cycle_count']}")

        # Update last check time
        self._lbl_last_check.configure(text=f"Last check: {msg['last_check']}")

        # Update dashboard stats
        self._update_dashboard_stats(msg["stats"])

        # Update email cache with new email data
        for email_data in msg.get("emails", []):
            mid = str(email_data["msg_id"])
            self._email_cache[mid] = {
                "sender": email_data["sender"],
                "subject": email_data["subject"],
                "date_str": email_data["date_str"],
            }

        # Cap email cache at 500 entries
        if len(self._email_cache) > 500:
            keys = list(self._email_cache.keys())
            for k in keys[:200]:
                del self._email_cache[k]

        # Rebuild the email treeview
        self._update_email_tree(msg["classifications"])

    def _handle_agent_stopped(self, msg):
        """Handle the agent thread stopping."""
        self._agent_started = False
        self._btn_start.configure(state=tk.NORMAL)
        self._btn_stop.configure(state=tk.DISABLED)

        error = msg.get("error")
        if error:
            self._append_log(f"Agent stopped with error: {error}", "ERROR")
        else:
            self._append_log("Agent stopped.", "WARNING")

    def _update_dashboard_stats(self, stats):
        """Update the 6 stat cards on the Dashboard with new values."""
        self._lbl_stat_total.configure(text=str(stats.get("total_processed", 0)))
        self._lbl_stat_spam.configure(text=str(stats.get("spam_detected", 0)))
        self._lbl_stat_important.configure(text=str(stats.get("important_flagged", 0)))
        self._lbl_stat_newsletter.configure(text=str(stats.get("newsletters_found", 0)))
        self._lbl_stat_replies.configure(text=str(stats.get("auto_replies_sent", 0)))
        self._lbl_stat_errors.configure(text=str(stats.get("errors", 0)))

    def _update_email_tree(self, classifications):
        """Rebuild the email Treeview with classification results."""
        # Clear existing rows
        self._email_tree.delete(*self._email_tree.get_children())

        # Insert new rows (limit to 500 most recent)
        items = list(classifications.items())
        if len(items) > 500:
            items = items[-500:]

        for msg_id, cls in items:
            # Look up sender/subject from our cache
            cached = self._email_cache.get(str(msg_id), {})
            sender = cached.get("sender", "Unknown")[:50]
            subject = cached.get("subject", "No Subject")[:80]

            category = cls.get("category", "general")
            priority = cls.get("priority", 3)
            folder = cls.get("folder", "INBOX")

            # Insert row with appropriate color tag
            self._email_tree.insert(
                "", tk.END,
                values=(msg_id, sender, subject,
                        category.upper(), f"{priority}/5", folder),
                tags=(category,)
            )

    def _update_resources(self):
        """Update the resource progress bars (called on main thread)."""
        try:
            status = get_system_status()

            mem = status["memory_percent"]
            cpu = status["cpu_percent"]
            disk = status["disk_percent"]

            # Update memory bar
            self._bar_memory["value"] = mem
            self._lbl_mem_pct.configure(text=f"{mem:.0f}%")
            self._bar_memory.configure(
                style=self._get_bar_style(mem))

            # Update CPU bar
            self._bar_cpu["value"] = cpu
            self._lbl_cpu_pct.configure(text=f"{cpu:.0f}%")
            self._bar_cpu.configure(
                style=self._get_bar_style(cpu))

            # Update disk bar
            self._bar_disk["value"] = disk
            self._lbl_disk_pct.configure(text=f"{disk:.0f}%")
            self._bar_disk.configure(
                style=self._get_bar_style(disk))

            # Update info label
            mem_free = status["memory_available_gb"]
            self._lbl_mem_info.configure(
                text=f"Memory Limit: {config.MAX_MEMORY_PERCENT}% | "
                     f"Available: {mem_free:.1f} GB")

        except Exception:
            pass  # Don't crash the GUI if system stats fail

    def _update_resources_periodic(self):
        """Periodic resource update (called via root.after)."""
        self._update_resources()
        self.root.after(self.RESOURCE_UPDATE_MS, self._update_resources_periodic)

    @staticmethod
    def _get_bar_style(value):
        """Return the appropriate progress bar style based on the value."""
        if value < 60:
            return "green.Horizontal.TProgressbar"
        elif value < 80:
            return "orange.Horizontal.TProgressbar"
        else:
            return "red.Horizontal.TProgressbar"

    def _append_log(self, text, tag="INFO"):
        """
        Append a timestamped message to the Actions Log.

        Args:
            text: The message to display.
            tag: The color tag ("INFO", "WARNING", "ERROR", "SPAM", etc.)
        """
        self._log_text.configure(state=tk.NORMAL)

        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] {text}\n"
        self._log_text.insert(tk.END, line, tag)
        self._log_text.see(tk.END)  # Auto-scroll to bottom

        # Cap log at 1000 lines to prevent memory growth
        line_count = int(self._log_text.index("end-1c").split(".")[0])
        if line_count > 1000:
            self._log_text.delete("1.0", "200.0")  # Delete first 200 lines

        self._log_text.configure(state=tk.DISABLED)

    # =====================================================================
    # CLEANUP
    # =====================================================================

    def _on_close(self):
        """Handle the window close (X) button."""
        # Stop the agent if running
        if self._agent_started:
            self._agent_event.clear()
            self.controller.running = False
            # Give the thread a moment to finish
            time.sleep(0.5)

        # Disconnect from email server
        if self._connected:
            self.controller.email_manager.disconnect()

        # Save data
        try:
            self.controller._save_data()
        except Exception:
            pass

        # Destroy the window
        self.root.destroy()


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Start the GUI application."""
    # Create the root window
    root = tk.Tk()

    # Create the application
    app = EmailAgentGUI(root)

    # Run the tkinter event loop (this blocks until the window is closed)
    root.mainloop()


if __name__ == "__main__":
    main()
