import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk

# Theme & Layout Constants
THEME_BG = "#1B263B"        # Deep navy background
THEME_PANEL = "#2A1215"     # Dark maroon toolbar panel
THEME_BUTTON = "#662424"    # Crimson red button fill
THEME_HOVER = "#8B2E2E"     # Lighter crimson hover state
THEME_TEXT = "#FFFFFF"      # Crisp white text
UI_FONT = ("Segoe UI", 10, "bold")

SWATCH_COLORS = ["#FFFFFF", "#662424", "#D90429", "#1D3557", "#F4A261", "#2A9D8F"]

BOARD_WIDTH = 960
BOARD_HEIGHT = 540
UNDO_LIMIT = 25

# Initial Drawing State
active_ink = "#662424"
stroke_width = 6
active_tool = "brush"
anchor_x = anchor_y = None
prev_x = prev_y = None
ghost_shape = None
history_stack = []

# The main window MUST be created before any Tk variable (BooleanVar, etc.)
app_window = tk.Tk()
app_window.title("Crimson Studio Paint")
app_window.geometry("1060x760")
app_window.configure(bg=THEME_BG)

fill_enabled = tk.BooleanVar(master=app_window, value=False)

board_border = tk.Frame(app_window, bg=THEME_BUTTON, padx=4, pady=4)
board_border.pack(padx=20, pady=15)

drawing_board = tk.Canvas(
    board_border,
    width=BOARD_WIDTH,
    height=BOARD_HEIGHT,
    bg="white",
    cursor="cross",
    highlightthickness=0,
)
drawing_board.pack()

canvas_img = Image.new("RGB", (BOARD_WIDTH, BOARD_HEIGHT), "white")
img_painter = ImageDraw.Draw(canvas_img)
tk_canvas_img = None


def push_history():
    history_stack.append(canvas_img.copy())
    if len(history_stack) > UNDO_LIMIT:
        history_stack.pop(0)


def resolve_fill():
    return active_ink if fill_enabled.get() else None


def normalize_bounds(x_start, y_start, x_end, y_end):
    return (
        min(x_start, x_end),
        min(y_start, y_end),
        max(x_start, x_end),
        max(y_start, y_end),
    )


def calc_triangle_coords(x_start, y_start, x_end, y_end):
    apex_x = (x_start + x_end) / 2
    return [(apex_x, y_start), (x_end, y_end), (x_start, y_end)]


def paint_point(pos_x, pos_y, ink_color):
    radius = stroke_width / 2
    drawing_board.create_oval(
        pos_x - radius,
        pos_y - radius,
        pos_x + radius,
        pos_y + radius,
        fill=ink_color,
        outline=ink_color,
    )
    img_painter.ellipse(
        (pos_x - radius, pos_y - radius, pos_x + radius, pos_y + radius),
        fill=ink_color,
    )


def pick_custom_ink():
    global active_ink, active_tool
    chosen = colorchooser.askcolor(title="Select Ink Color")
    if chosen[1] is not None:
        active_ink = chosen[1]
        active_tool = "brush"
        ink_picker_btn.config(bg=active_ink)


def apply_swatch(swatch_hex):
    global active_ink, active_tool
    active_ink = swatch_hex
    if active_tool == "eraser":
        active_tool = "brush"
    ink_picker_btn.config(bg=active_ink)


def select_tool(tool_name):
    global active_tool
    active_tool = tool_name


def update_stroke_width(slider_val):
    global stroke_width
    stroke_width = int(float(slider_val))


def on_press(event):
    global prev_x, prev_y, anchor_x, anchor_y
    push_history()
    prev_x, prev_y = event.x, event.y
    anchor_x, anchor_y = event.x, event.y
    if active_tool in ("brush", "eraser"):
        ink = "white" if active_tool == "eraser" else active_ink
        paint_point(event.x, event.y, ink)


def on_drag(event):
    global prev_x, prev_y
    ink = "white" if active_tool == "eraser" else active_ink
    if active_tool in ("brush", "eraser"):
        drawing_board.create_line(
            prev_x,
            prev_y,
            event.x,
            event.y,
            fill=ink,
            width=stroke_width,
            capstyle=tk.ROUND,
            smooth=True,
        )
        img_painter.line(
            (prev_x, prev_y, event.x, event.y),
            fill=ink,
            width=stroke_width,
        )
        radius = stroke_width / 2
        img_painter.ellipse(
            (event.x - radius, event.y - radius, event.x + radius, event.y + radius),
            fill=ink,
        )
        prev_x, prev_y = event.x, event.y
    else:
        render_shape_preview(event)


def render_shape_preview(event):
    global ghost_shape
    if ghost_shape is not None:
        drawing_board.delete(ghost_shape)
    fill_hex = resolve_fill() or ""
    if active_tool == "line":
        ghost_shape = drawing_board.create_line(
            anchor_x, anchor_y, event.x, event.y, fill=active_ink, width=stroke_width
        )
    elif active_tool == "rectangle":
        ghost_shape = drawing_board.create_rectangle(
            anchor_x,
            anchor_y,
            event.x,
            event.y,
            outline=active_ink,
            fill=fill_hex,
            width=stroke_width,
        )
    elif active_tool == "oval":
        ghost_shape = drawing_board.create_oval(
            anchor_x,
            anchor_y,
            event.x,
            event.y,
            outline=active_ink,
            fill=fill_hex,
            width=stroke_width,
        )
    elif active_tool == "triangle":
        pts = calc_triangle_coords(anchor_x, anchor_y, event.x, event.y)
        ghost_shape = drawing_board.create_polygon(
            pts, outline=active_ink, fill=fill_hex, width=stroke_width
        )


def on_release(event):
    global ghost_shape
    if anchor_x is None:
        return
    fill_hex = resolve_fill()
    x0, y0, x1, y1 = normalize_bounds(anchor_x, anchor_y, event.x, event.y)
    if active_tool == "line":
        img_painter.line(
            (anchor_x, anchor_y, event.x, event.y), fill=active_ink, width=stroke_width
        )
    elif active_tool == "rectangle":
        img_painter.rectangle(
            (x0, y0, x1, y1), outline=active_ink, fill=fill_hex, width=stroke_width
        )
    elif active_tool == "oval":
        img_painter.ellipse(
            (x0, y0, x1, y1), outline=active_ink, fill=fill_hex, width=stroke_width
        )
    elif active_tool == "triangle":
        pts = calc_triangle_coords(anchor_x, anchor_y, event.x, event.y)
        img_painter.polygon(pts, outline=active_ink, fill=fill_hex, width=stroke_width)
    if active_tool in ("line", "rectangle", "oval", "triangle"):
        ghost_shape = None
        redraw_board()


def redraw_board():
    global tk_canvas_img
    drawing_board.delete("all")
    tk_canvas_img = ImageTk.PhotoImage(canvas_img)
    drawing_board.create_image(0, 0, anchor="nw", image=tk_canvas_img)


def undo_action(event=None):
    global canvas_img, img_painter, ghost_shape
    if not history_stack:
        return
    canvas_img = history_stack.pop()
    img_painter = ImageDraw.Draw(canvas_img)
    ghost_shape = None
    redraw_board()


def reset_board():
    global canvas_img, img_painter, ghost_shape
    confirmed = messagebox.askyesno(
        "Reset Board", "Clear everything on the drawing board?"
    )
    if not confirmed:
        return
    push_history()
    canvas_img = Image.new("RGB", (BOARD_WIDTH, BOARD_HEIGHT), "white")
    img_painter = ImageDraw.Draw(canvas_img)
    ghost_shape = None
    redraw_board()


def load_file():
    global canvas_img, img_painter
    selected_path = filedialog.askopenfilename(
        filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")]
    )
    if selected_path:
        try:
            loaded = Image.open(selected_path).convert("RGB")
            loaded = loaded.resize((BOARD_WIDTH, BOARD_HEIGHT))
            push_history()
            canvas_img = loaded
            img_painter = ImageDraw.Draw(canvas_img)
            redraw_board()
        except Exception as err:
            messagebox.showerror("Open Error", f"Unable to load image:\n{err}")


def export_file():
    save_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[
            ("PNG Image", "*.png"),
            ("JPEG Image", "*.jpg"),
            ("Bitmap Image", "*.bmp"),
        ],
    )
    if save_path:
        try:
            canvas_img.save(save_path)
            messagebox.showinfo("Exported", "Artwork saved successfully!")
        except Exception as err:
            messagebox.showerror("Save Error", f"Unable to save image:\n{err}")


# Toolbars
def create_toolbar_btn(parent, label, handler):
    return tk.Button(
        parent,
        text=label,
        command=handler,
        bg=THEME_BUTTON,
        fg=THEME_TEXT,
        activebackground=THEME_HOVER,
        activeforeground=THEME_TEXT,
        font=UI_FONT,
        relief="flat",
        padx=10,
        pady=4,
        cursor="hand2",
    )


top_bar = tk.Frame(app_window, bg=THEME_PANEL, padx=10, pady=8)
top_bar.pack(pady=(5, 0))

ink_picker_btn = create_toolbar_btn(top_bar, "Ink Color", pick_custom_ink)
ink_picker_btn.pack(side="left", padx=4)

create_toolbar_btn(top_bar, "Brush", lambda: select_tool("brush")).pack(
    side="left", padx=4
)
create_toolbar_btn(top_bar, "Eraser", lambda: select_tool("eraser")).pack(
    side="left", padx=4
)
create_toolbar_btn(top_bar, "Line", lambda: select_tool("line")).pack(
    side="left", padx=4
)
create_toolbar_btn(top_bar, "Rectangle", lambda: select_tool("rectangle")).pack(
    side="left", padx=4
)
create_toolbar_btn(top_bar, "Oval", lambda: select_tool("oval")).pack(
    side="left", padx=4
)
create_toolbar_btn(top_bar, "Triangle", lambda: select_tool("triangle")).pack(
    side="left", padx=4
)

tk.Checkbutton(
    top_bar,
    text="Fill shapes",
    variable=fill_enabled,
    bg=THEME_PANEL,
    fg=THEME_TEXT,
    font=UI_FONT,
    activebackground=THEME_PANEL,
    activeforeground=THEME_TEXT,
    selectcolor=THEME_BUTTON,
).pack(side="left", padx=(10, 4))

bottom_bar = tk.Frame(app_window, bg=THEME_PANEL, padx=10, pady=8)
bottom_bar.pack(pady=(0, 5))

for hex_code in SWATCH_COLORS:
    tk.Button(
        bottom_bar,
        bg=hex_code,
        activebackground=hex_code,
        width=3,
        relief="flat",
        cursor="hand2",
        command=lambda c=hex_code: apply_swatch(c),
    ).pack(side="left", padx=3)

tk.Label(
    bottom_bar,
    text="Stroke Size:",
    bg=THEME_PANEL,
    fg=THEME_TEXT,
    font=UI_FONT,
).pack(side="left", padx=(15, 3))

width_slider = tk.Scale(
    bottom_bar,
    from_=1,
    to=120,
    orient="horizontal",
    command=update_stroke_width,
    length=150,
    bg=THEME_PANEL,
    fg=THEME_TEXT,
    troughcolor=THEME_BUTTON,
    highlightthickness=0,
)
width_slider.set(stroke_width)
width_slider.pack(side="left", padx=3)

create_toolbar_btn(bottom_bar, "Undo", undo_action).pack(side="left", padx=4)
create_toolbar_btn(bottom_bar, "Clear", reset_board).pack(side="left", padx=4)
create_toolbar_btn(bottom_bar, "Open", load_file).pack(side="left", padx=4)
create_toolbar_btn(bottom_bar, "Save", export_file).pack(side="left", padx=4)

# Event Bindings
drawing_board.bind("<Button-1>", on_press)
drawing_board.bind("<B1-Motion>", on_drag)
drawing_board.bind("<ButtonRelease-1>", on_release)
app_window.bind("<Control-z>", undo_action)

app_window.mainloop()