import os
import sys
import logging
import webbrowser
from tkinter.ttk import Progressbar
from tkinter import ttk, Tk, Label, StringVar, Text, Scrollbar, Frame, filedialog, PhotoImage, messagebox, simpledialog

from Code.duplicate_helpers import *
from Code.email_helpers import *
from Code.name_helpers import *


# Implemented by Omer Khan

# Design tokens
BG          = "#f4f5f7"
SURFACE     = "#ffffff"
SURFACE_ALT = "#fafbfc"
BORDER      = "#e4e6eb"
TEXT        = "#111827"
MUTED       = "#6b7280"
PRIMARY     = "#2563eb"
PRIMARY_HI  = "#1d4ed8"
BTN_GHOST   = "#eef1f5"
BTN_GHOST_H = "#e1e6ee"
ACCENT_BAR  = "#2563eb"

FONT_FAMILY = "Segoe UI"
F_BODY      = (FONT_FAMILY, 10)
F_BODY_B    = (FONT_FAMILY, 10, "bold")
F_SMALL     = (FONT_FAMILY, 9)
F_H1        = (FONT_FAMILY, 18, "bold")
F_H2        = (FONT_FAMILY, 11, "bold")
F_MUTED     = (FONT_FAMILY, 9)


# Application Helpers
def create_folders():
    if getattr(sys, 'frozen', False):
        # The application is frozen
        script_directory = os.path.dirname(sys.executable)
    else:
        # The application is not frozen
        script_directory = os.path.dirname(os.path.abspath(__file__))

    default_output_directory = os.path.join(script_directory, 'output')
    default_log_directory = os.path.join(script_directory, 'logs')

    os.makedirs(default_output_directory, exist_ok=True)
    os.makedirs(default_log_directory, exist_ok=True)

    return default_output_directory, default_log_directory

def center_dialog(root, title, prompt):
    return simpledialog.askstring(title, prompt, parent=root)


# Application Styling
def apply_styles(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    root.configure(bg=BG)

    # Notebook
    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(12, 8, 12, 0))
    style.configure("TNotebook.Tab",
                    background=BG, foreground=MUTED,
                    padding=(18, 10), font=F_BODY, borderwidth=0)
    style.map("TNotebook.Tab",
              background=[("selected", SURFACE)],
              foreground=[("selected", PRIMARY)],
              expand=[("selected", (0, 0, 0, 0))])

    # Frames
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=SURFACE, relief="flat", borderwidth=1)
    style.configure("Surface.TFrame", background=SURFACE)

    # Labels
    style.configure("TLabel", background=BG, foreground=TEXT, font=F_BODY)
    style.configure("Card.TLabel", background=SURFACE, foreground=TEXT, font=F_BODY)
    style.configure("CardTitle.TLabel", background=SURFACE, foreground=TEXT, font=F_H2)
    style.configure("Muted.TLabel", background=SURFACE, foreground=MUTED, font=F_MUTED)
    style.configure("H1.TLabel", background=BG, foreground=TEXT, font=F_H1)
    style.configure("Sub.TLabel", background=BG, foreground=MUTED, font=F_BODY)
    style.configure("Status.TLabel", background=SURFACE, foreground=MUTED, font=F_SMALL)

    # Entries
    style.configure("Modern.TEntry",
                    fieldbackground=SURFACE, foreground=TEXT,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                    borderwidth=1, relief="solid", padding=8)
    style.map("Modern.TEntry",
              bordercolor=[("focus", PRIMARY)],
              lightcolor=[("focus", PRIMARY)],
              darkcolor=[("focus", PRIMARY)])

    # Combobox
    style.configure("Modern.TCombobox",
                    fieldbackground=SURFACE, background=SURFACE,
                    foreground=TEXT, bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER,
                    arrowcolor=MUTED, borderwidth=1, padding=8)
    style.map("Modern.TCombobox",
              bordercolor=[("focus", PRIMARY)],
              fieldbackground=[("readonly", SURFACE)])

    # Buttons
    style.configure("Primary.TButton",
                    background=PRIMARY, foreground="white",
                    font=F_BODY_B, padding=(18, 12),
                    borderwidth=0, focusthickness=0, relief="flat")
    style.map("Primary.TButton",
              background=[("active", PRIMARY_HI), ("pressed", PRIMARY_HI)])

    style.configure("Ghost.TButton",
                    background=BTN_GHOST, foreground=TEXT,
                    font=F_SMALL, padding=(12, 7),
                    borderwidth=0, focusthickness=0, relief="flat")
    style.map("Ghost.TButton",
              background=[("active", BTN_GHOST_H), ("pressed", BTN_GHOST_H)])

    # Progress bar
    style.configure("Modern.Horizontal.TProgressbar",
                    background=ACCENT_BAR, troughcolor=BORDER,
                    borderwidth=0, thickness=8, lightcolor=ACCENT_BAR, darkcolor=ACCENT_BAR)

    # Labelframe (only for the "Credits" tab if needed)
    style.configure("Card.TLabelframe",
                    background=SURFACE, borderwidth=1, relief="solid",
                    bordercolor=BORDER, padding=16)
    style.configure("Card.TLabelframe.Label",
                    background=SURFACE, foreground=TEXT, font=F_H2)


def card(parent, title=None, subtitle=None, pad=18):
    """A soft-bordered white card container."""
    wrap = Frame(parent, bg=BORDER, bd=0, highlightthickness=0)
    inner = Frame(wrap, bg=SURFACE, bd=0, highlightthickness=0)
    inner.pack(fill="both", expand=True, padx=1, pady=1)

    body = Frame(inner, bg=SURFACE)
    body.pack(fill="both", expand=True, padx=pad, pady=pad)

    if title:
        ttk.Label(body, text=title, style="CardTitle.TLabel").pack(anchor="w")
    if subtitle:
        ttk.Label(body, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(2, 12))
    elif title:
        Frame(body, bg=SURFACE, height=10).pack()

    return wrap, body


def file_row(parent, label_text, var, browse_cmd):
    """A single labelled input row: label / entry / browse button."""
    row = Frame(parent, bg=SURFACE)
    row.pack(fill="x", pady=6)

    ttk.Label(row, text=label_text, style="Card.TLabel", width=14, anchor="w").pack(side="left")
    entry = ttk.Entry(row, textvariable=var, style="Modern.TEntry")
    entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
    ttk.Button(row, text="Browse", style="Ghost.TButton", command=browse_cmd).pack(side="left")
    return row


def select_files():
    filenames = filedialog.askopenfilenames(filetypes=[("CSV files", "*.csv")])
    if filenames:
        input_files.set("|||".join(filenames))

# Main Application
def main():
    global root, input_files, progress_bar
    default_output_directory, default_log_directory = create_folders()

    root = Tk()
    root.title("Data Cleaner")

    # Windows icon setup
    try:
        root.iconbitmap("logo.ico")
        if sys.platform.startswith("win"):
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("kanasoftware.datacleaner")
            root.iconbitmap("logo.ico")
    except Exception as e:
        logging.warning(f"Icon file not found or not a valid format. Error: {e}")

    try:
        root.wm_iconbitmap("./Icons/logo.ico")
    except Exception as e:
        print(f"Failed to load icon: {e}")


    # Window Sizing
    root.geometry("980x720")
    root.minsize(600, 600)
    apply_styles(root)

    # Header
    header = Frame(root, bg=BG)
    header.pack(fill="x", padx=28, pady=(24, 8))

    try:
        main_logo_image = PhotoImage(file="./Images/logo.png").subsample(3)
        logo_lbl = Label(header, image=main_logo_image, bg=BG, bd=0)
        logo_lbl.image = main_logo_image
        logo_lbl.pack(side="left", padx=(0, 14))
    except Exception as e:
        logging.warning(f"Main logo image not found or not a valid format. Error: {e}")

    title_col = Frame(header, bg=BG)
    title_col.pack(side="left", fill="y")
    ttk.Label(title_col, text="Data Cleaner", style="H1.TLabel").pack(anchor="w")
    ttk.Label(title_col, text="CSV deduplication and enrichment utilities",
              style="Sub.TLabel").pack(anchor="w", pady=(2, 0))

    # App State
    input_files = StringVar()
    output_directory = StringVar(value=default_output_directory)
    log_directory = StringVar(value=default_log_directory)

    # Notebook
    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=20, pady=(8, 20))

    main_frame = Frame(notebook, bg=SURFACE)
    notebook.add(main_frame, text="  Tools  ")

    about_frame = Frame(notebook, bg=SURFACE)
    notebook.add(about_frame, text="  Credits  ")

    # Tools tab
    tools_wrap = Frame(main_frame, bg=SURFACE)
    tools_wrap.pack(fill="both", expand=True, padx=24, pady=24)

    # Files & folders card
    files_card, files_body = card(
        tools_wrap,
        title="Files & folders",
        subtitle="Select the CSV files to process and where results should go.",
    )
    files_card.pack(fill="x")

    file_row(files_body, "Select files", input_files, select_files)
    file_row(files_body, "Output folder", output_directory,
             lambda: output_directory.set(filedialog.askdirectory() or output_directory.get()))
    file_row(files_body, "Log folder", log_directory,
             lambda: log_directory.set(filedialog.askdirectory() or log_directory.get()))

    Frame(tools_wrap, bg=SURFACE, height=16).pack()

    # Tool selection card
    tool_card, tool_body = card(
        tools_wrap,
        title="Operation",
        subtitle="Pick the tool to run against the selected files.",
    )
    tool_card.pack(fill="x")

    selected_option = StringVar(value="Email Deduplicator")

    def get_selected_option():
        return selected_option.get()

    tool_row = Frame(tool_body, bg=SURFACE)
    tool_row.pack(fill="x", pady=(2, 12))

    options = [
        "Email Deduplicator",
        "Phone # Deduplicator",
        "Email Type Separator",
        "Full Name Adder",
    ]
    dropdown = ttk.Combobox(tool_row, textvariable=selected_option,
                            values=options, state="readonly",
                            style="Modern.TCombobox")
    dropdown.pack(side="left", fill="x", expand=True)

    # Progress
    progress_var = StringVar(value="Ready")
    progress_row = Frame(tool_body, bg=SURFACE)
    progress_row.pack(fill="x", pady=(4, 8))
    ttk.Label(progress_row, textvariable=progress_var, style="Status.TLabel").pack(anchor="w")

    progress_bar = Progressbar(tool_body, orient="horizontal",
                               mode="determinate",
                               style="Modern.Horizontal.TProgressbar")
    progress_bar.pack(fill="x", pady=(0, 12))

    # Start button — full-width primary
    start_btn = ttk.Button(tool_body, text="Start processing", style="Primary.TButton")
    start_btn.pack(fill="x")

    Frame(tools_wrap, bg=SURFACE, height=16).pack()

    # Log card
    log_card, log_body = card(tools_wrap, title="Log", subtitle="Runtime output from the selected tool.")
    log_card.pack(fill="both", expand=True)

    log_frame = Frame(log_body, bg=SURFACE_ALT, highlightbackground=BORDER, highlightthickness=1)
    log_frame.pack(fill="both", expand=True)

    log_widget = Text(log_frame, wrap="word", height=10,
                      bg=SURFACE_ALT, fg=TEXT, bd=0, relief="flat",
                      font=("Consolas", 9), padx=12, pady=10, highlightthickness=0)
    log_widget.pack(side="left", fill="both", expand=True)
    scrollbar = Scrollbar(log_frame, command=log_widget.yview, bd=0)
    scrollbar.pack(side="right", fill="y")
    log_widget.config(yscrollcommand=scrollbar.set)

    # Credits tab
    credits_wrap = Frame(about_frame, bg=SURFACE)
    credits_wrap.pack(fill="both", expand=True, padx=24, pady=24)

    credits_card, credits_body = card(credits_wrap, title="About this app")
    credits_card.pack(fill="both", expand=True)

    about_text = (
        "This application is a redevelopment of a tool I developed earlier.\n\n"
        "https://kanasoftware.com\n\n"
        "Email me directly at feedback@kanasoftware.com.\n\n"
        "Authored by Omer Khan."
    )

    about_label = Text(credits_body, wrap="word", height=14,
                       bg=SURFACE, fg=TEXT, bd=0, relief="flat",
                       font=F_BODY, padx=4, pady=8, highlightthickness=0)
    about_label.pack(fill="both", expand=True)
    about_label.insert("1.0", about_text)

    about_label.tag_configure("link", foreground=PRIMARY, underline=True)
    # Website line
    about_label.tag_add("link", "7.0", "7.end")
    about_label.tag_bind("link", "<Button-1>",
                         lambda e: webbrowser.open_new("https://kanasoftware.com"))
    # Email line
    about_label.tag_configure("email", foreground=PRIMARY, underline=True)
    about_label.tag_add("email", "9.0", "9.end")
    about_label.tag_bind("email", "<Button-1>",
                         lambda e: webbrowser.open_new("mailto:feedback@kanasoftware.com"))
    about_label.configure(state="disabled", cursor="arrow")

    #  Handlers
    def check_folders():
        if output_directory.get() == log_directory.get():
            messagebox.showerror("Invalid folder",
                                 "Output and log folders need to be different.",
                                 parent=root)
            return False
        return True

    def start_button_clicked():
        if not check_folders():
            return

        if not input_files.get():
            messagebox.showerror("No files selected",
                                 "Please select files to process.", parent=root)
            return

        source = center_dialog(root, "source",
                               "What is source for these files? ")
        if not source:
            messagebox.showerror("No source",
                                 "Please provide a source for these files.", parent=root)
            return

        opt = get_selected_option()

        if opt == "Remove Email Duplicates":
            start_processing(input_files, output_directory, log_directory, source, log_widget,
                             progress_var, root, progress_bar, True)
        elif opt == "Remote Phone Duplicates":
            start_processing(input_files, output_directory, log_directory, source, log_widget,
                             progress_var, root, progress_bar, False)
        elif opt == "Complete Name":
            process_names(input_files, output_directory, log_directory, log_widget,
                          progress_var, root, source)
        elif opt == "Email Type Separator":
            separator_start(input_files, output_directory, log_directory, source,
                            log_widget, progress_var, root, progress_bar)
        else:
            messagebox.showerror("No tool selected", "Please select a tool to run.", parent=root)

    start_btn.configure(command=start_button_clicked)

    root.protocol("WM_DELETE_WINDOW", root.quit)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Application closed.")
