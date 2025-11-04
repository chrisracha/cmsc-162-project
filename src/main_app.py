"""
Main application class for the Image Viewer/Editor
"""
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageEnhance, ImageDraw
import os

from .utils import ImageHistory, ColorUtils
from .image_tools import ImageTools
from .ui_components import ToolTip
from .pcx_reader import PCXReader
from .pcx_info_window import PCXInfoWindow
from .image_processing import ImageProcessing
from tkinter import ttk


class ImageViewerApp:
    """Main Image Viewer/Editor Application."""

    def __init__(self, root):
        self.root = root
        self.root.title("Mini Image Editor")
        self.root.geometry("1100x720")
        self.root.configure(bg="#383838")

        # state
        self.original_image = None
        self.history = ImageHistory(max_size=40)
        self.clipboard_image = None
        self.current_filepath = None  # Track current file path for PCX info

        # view params
        self.zoom_level = 1.0
        self._last_img_origin_x = 0
        self._last_img_origin_y = 0

        # tools & UI
        self.active_tool = None
        self.marker_id = None
        self.swatch_window = None
        self.hover_box = None

        # Load icons for toolbar
        def load_icon(filename):
            try:
                img = Image.open(filename).resize((28, 28), Image.LANCZOS)
                return ImageTk.PhotoImage(img)
            except Exception:
                return None

        self.icon_move = load_icon("assets/move.png")
        self.icon_eyedrop = load_icon("assets/eyedropper.png")
        self.icon_zoom = load_icon("assets/zoom.png")
        self.icon_brush = load_icon("assets/brush.png")
        self.icon_eraser = load_icon("assets/eraser.png")

        # Home screen icon
        try:
            comp = Image.open("assets/computer.png").resize((80, 80), Image.LANCZOS)
            self.home_icon = ImageTk.PhotoImage(comp)
        except Exception:
            self.home_icon = None

        self._build_menu()
        self._build_layout()
        self._bind_shortcuts()

    # ---------- UI construction ----------
    def _build_menu(self):
        menubar = tk.Menu(self.root)
        # File
        filemenu = tk.Menu(menubar, tearoff=0)
        filemenu.add_command(label="Open Image", command=self.open_image)
        filemenu.add_command(label="Save As", command=self.save_as)
        filemenu.add_command(label="Export", command=self.export_image)
        filemenu.add_command(label="File Info", command=self.show_file_info)
        filemenu.add_separator()
        filemenu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=filemenu)
        # Edit
        editmenu = tk.Menu(menubar, tearoff=0)
        editmenu.add_command(label="Undo (Ctrl+Z)", command=self.undo)
        editmenu.add_command(label="Redo (Shift+Ctrl+Z)", command=self.redo)
        editmenu.add_separator()
        editmenu.add_command(label="Cut (Ctrl+X)", command=self.cut)
        editmenu.add_command(label="Copy (Ctrl+C)", command=self.copy)
        editmenu.add_command(label="Paste (Ctrl+V)", command=self.paste)
        editmenu.add_command(label="Clear (Delete)", command=self.clear)
        menubar.add_cascade(label="Edit", menu=editmenu)
        # Image
        imagemenu = tk.Menu(menubar, tearoff=0)
        adjustments = tk.Menu(imagemenu, tearoff=0)
        adjustments.add_command(label="Brightness/Contrast", command=self.adjust_brightness_contrast)
        adjustments.add_command(label="Black & White", command=self.black_and_white)
        adjustments.add_command(label="Grayscale Transform (s=(R+G+B)/3)", command=self.apply_grayscale_transform)
        adjustments.add_command(label="Negative Transform", command=self.apply_negative_transform)
        adjustments.add_command(label="Black/White Threshold", command=self.apply_threshold)
        adjustments.add_command(label="Power-Law (Gamma)", command=self.apply_gamma_correction)
        adjustments.add_command(label="Photo Filter (Density)", command=self.photo_filter_dialog)
        imagemenu.add_cascade(label="Adjustments", menu=adjustments)

        # Spatial Filters submenu
        filters = tk.Menu(imagemenu, tearoff=0)
        smoothing = tk.Menu(filters, tearoff=0)
        smoothing.add_command(label="Averaging Filter", command=self.apply_averaging_filter_dialog)
        smoothing.add_command(label="Median Filter", command=self.apply_median_filter_dialog)
        filters.add_cascade(label="Smoothing Filters", menu=smoothing)
        
        sharpening = tk.Menu(filters, tearoff=0)
        sharpening.add_command(label="Laplacian Highpass Filter", command=self.apply_laplacian_dialog)
        sharpening.add_command(label="Unsharp Masking", command=self.apply_unsharp_masking_dialog)
        sharpening.add_command(label="Highboost Filtering", command=self.apply_highboost_dialog)
        filters.add_cascade(label="Sharpening Filters", menu=sharpening)
        
        filters.add_separator()
        filters.add_command(label="Sobel Gradient (Edge Detection)", command=self.apply_sobel_gradient)
        
        imagemenu.add_cascade(label="Spatial Filters", menu=filters)


        transform = tk.Menu(imagemenu, tearoff=0)
        transform.add_command(label="Rotate 90° CCW", command=lambda: self.transform("ccw"))
        transform.add_command(label="Rotate 90° CW", command=lambda: self.transform("cw"))
        transform.add_command(label="Rotate 180°", command=lambda: self.transform("180"))
        transform.add_command(label="Flip Horizontal", command=lambda: self.transform("flip_h"))
        transform.add_command(label="Flip Vertical", command=lambda: self.transform("flip_v"))
        imagemenu.add_cascade(label="Transform", menu=transform)
        imagemenu.add_separator()
        channels = tk.Menu(imagemenu, tearoff=0)
        channels.add_command(label="Show All RGB Channels", command=self.show_rgb_channels)
        channels.add_command(label="Show Red Channel", command=lambda: self.show_single_channel('R'))
        channels.add_command(label="Show Green Channel", command=lambda: self.show_single_channel('G'))
        channels.add_command(label="Show Blue Channel", command=lambda: self.show_single_channel('B'))
        imagemenu.add_cascade(label="Channels", menu=channels)
        histograms = tk.Menu(imagemenu, tearoff=0)
        histograms.add_command(label="Show RGB Histograms", command=self.show_rgb_histograms)
        histograms.add_command(label="Show Grayscale Histogram", command=self.show_grayscale_histogram)
        histograms.add_command(label="Histogram Equalization", command=self.apply_histogram_equalization)
        imagemenu.add_cascade(label="Histograms", menu=histograms)
        menubar.add_cascade(label="Image", menu=imagemenu)
        # View
        viewmenu = tk.Menu(menubar, tearoff=0)
        viewmenu.add_command(label="Zoom In", command=self.zoom_in)
        viewmenu.add_command(label="Zoom Out", command=self.zoom_out)
        viewmenu.add_command(label="Reset Zoom", command=self.reset_zoom)
        menubar.add_cascade(label="View", menu=viewmenu)

        self.root.config(menu=menubar)

    def _build_layout(self):
        # Main frame for the app
        main_frame = tk.Frame(self.root, bg="#383838")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Toolbar on the left ---
        toolbar = tk.Frame(main_frame, width=68, bg="#232323")
        toolbar.pack(side=tk.LEFT, fill=tk.Y)
        toolbar.pack_propagate(False)
        btn_style = {"relief": tk.FLAT, "bg": "#232323", "fg": "white", "activebackground": "#353535", "bd": 0, "cursor": "hand2"}

        # Move tool button
        self.move_btn = tk.Button(toolbar, image=self.icon_move, compound=tk.LEFT, command=lambda: self.set_tool("move"), **btn_style)
        self.move_btn.pack(pady=(24, 12), padx=6, fill=tk.X)
        ToolTip(self.move_btn, lambda: "Move Tool")
        # Eyedropper tool button
        self.eyedropper_btn = tk.Button(toolbar, image=self.icon_eyedrop, compound=tk.LEFT, command=lambda: self.set_tool("eyedropper"), **btn_style)
        self.eyedropper_btn.pack(pady=12, padx=6, fill=tk.X)
        ToolTip(self.eyedropper_btn, lambda: "Eyedropper Tool")
        # Zoom tool button
        self.zoom_btn = tk.Button(toolbar, image=self.icon_zoom, compound=tk.LEFT, command=lambda: self.set_tool("zoom"), **btn_style)
        self.zoom_btn.pack(pady=12, padx=6, fill=tk.X)
        ToolTip(self.zoom_btn, lambda: "Zoom Tool")
        # Brush tool button
        self.brush_btn = tk.Button(toolbar, image=self.icon_brush, compound=tk.LEFT, command=lambda: self.set_tool("brush"), **btn_style)
        self.brush_btn.pack(pady=12, padx=6, fill=tk.X)
        ToolTip(self.brush_btn, lambda: "Brush Tool")
        # Eraser tool button
        self.eraser_btn = tk.Button(toolbar, image=self.icon_eraser, compound=tk.LEFT, command=lambda: self.set_tool("eraser"), **btn_style)
        self.eraser_btn.pack(pady=12, padx=6, fill=tk.X)
        ToolTip(self.eraser_btn, lambda: "Eraser Tool")

        # --- Canvas and scrollbars ---
        canvas_frame = tk.Frame(main_frame, bg="#383838")
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.h_scroll = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL)
        self.v_scroll = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL)
        self.canvas = tk.Canvas(canvas_frame, bg="#444444", xscrollcommand=self.h_scroll.set, yscrollcommand=self.v_scroll.set)
        self.h_scroll.config(command=self.canvas.xview)
        self.v_scroll.config(command=self.canvas.yview)
        self.h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        # Mouse wheel and scroll bindings
        self.canvas.bind("<MouseWheel>", self._mouse_wheel)  # windows
        self.canvas.bind("<Button-4>", self._mouse_wheel)    # linux scroll up
        self.canvas.bind("<Button-5>", self._mouse_wheel)    # linux scroll down

        # --- Home screen label (when no image loaded) ---
        self.home_frame = tk.Frame(self.canvas, bg="#383838")
        self.home_label_image = tk.Label(self.home_frame, image=self.home_icon, bg="#383838", borderwidth=0, highlightthickness=0)
        self.home_label_text = tk.Label(
            self.home_frame, text="Open from Computer",
            bg="#383838", fg="#fafafa", font=("Inter", 16, "bold")
        )
        self.home_button = tk.Button(
            self.home_frame, text="Browse...",
            command=self.open_image,
            bg="#444", fg="white", font=("Inter", 12, "bold"), relief="flat", bd=0, padx=18, pady=6, cursor="hand2", activebackground="#555"
        )
        self.home_label_image.pack(pady=(24, 8))
        self.home_label_text.pack()
        self.home_button.pack(pady=12)

        self.show_home()

        # --- Status bar at the bottom ---
        status_frame = tk.Frame(self.root, bg="#504F4F")
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        # Zoom slider
        self.zoom_var = tk.IntVar(value=100)
        self.zoom_slider = tk.Scale(status_frame, from_=10, to=500, orient=tk.HORIZONTAL, variable=self.zoom_var, command=self._slider_zoom, length=150)
        self.zoom_slider.pack(side=tk.LEFT, padx=6, pady=4)
        # Filename label
        self.filename_label = tk.Label(status_frame, text="File: None", bg="#504F4F", fg="white")
        self.filename_label.pack(side=tk.LEFT, padx=8)
        # --- Image size controls (width x height + resize button) ---
        tk.Label(status_frame, text="Size:", bg="#504F4F", fg="white").pack(side=tk.LEFT, padx=(16,2))
        self.size_w_var = tk.StringVar(value="-")
        self.size_h_var = tk.StringVar(value="-")
        self.size_w_entry = tk.Entry(status_frame, textvariable=self.size_w_var, width=5)
        self.size_h_entry = tk.Entry(status_frame, textvariable=self.size_h_var, width=5)
        self.size_w_entry.pack(side=tk.LEFT)
        tk.Label(status_frame, text="x", bg="#504F4F", fg="white").pack(side=tk.LEFT)
        self.size_h_entry.pack(side=tk.LEFT)
        self.resize_btn = tk.Button(status_frame, text="Resize", command=self._resize_image, bg="#666", fg="white", font=("Arial", 9), padx=6, pady=2)
        self.resize_btn.pack(side=tk.LEFT, padx=(4,12))
        # Zoom and color labels
        self.zoom_label = tk.Label(status_frame, text="100%", bg="#504F4F", fg="white")
        self.zoom_label.pack(side=tk.RIGHT, padx=8)
        self.color_label = tk.Label(status_frame, text="Color: -", bg="#504F4F", fg="white")
        self.color_label.pack(side=tk.RIGHT, padx=8)

    def _update_size_fields(self):
        if self.original_image:
            w, h = self.original_image.size
            self.size_w_var.set(str(w))
            self.size_h_var.set(str(h))
        else:
            self.size_w_var.set("-")
            self.size_h_var.set("-")

    def _resize_image(self):
        if not self.original_image:
            return
        try:
            w = int(self.size_w_var.get())
            h = int(self.size_h_var.get())
            if w < 1 or h < 1:
                raise ValueError
        except Exception:
            messagebox.showerror("Resize Error", "Please enter valid width and height.")
            return
        self.history.push(self.original_image)
        self.original_image = self.original_image.resize((w, h), Image.LANCZOS)
        self._display_image(center=True)
        self._update_size_fields()

    def _bind_shortcuts(self):
        self.root.bind_all("<Control-z>", lambda e: self.undo())
        self.root.bind_all("<Control-Z>", lambda e: self.undo())
        self.root.bind_all("<Control-Shift-Z>", lambda e: self.redo())
        self.root.bind_all("<Control-y>", lambda e: self.redo())
        self.root.bind_all("<Control-c>", lambda e: self.copy())
        self.root.bind_all("<Control-x>", lambda e: self.cut())
        self.root.bind_all("<Control-v>", lambda e: self.paste())
        self.root.bind_all("<Delete>", lambda e: self.clear())

    # ---------- display & zoom ----------
    def _slider_zoom(self, val):
        try:
            z = int(val) / 100.0
        except Exception:
            return
        self.zoom_level = max(0.1, min(10.0, z))
        self._update_zoom_label()
        self._display_image(center=False)

    def zoom_in(self):
        self.zoom_level = min(self.zoom_level * 1.25, 10.0)
        self.zoom_var.set(int(self.zoom_level * 100))
        self._update_zoom_label()
        self._display_image(center=False)

    def zoom_out(self):
        self.zoom_level = max(self.zoom_level / 1.25, 0.1)
        self.zoom_var.set(int(self.zoom_level * 100))
        self._update_zoom_label()
        self._display_image(center=False)

    def reset_zoom(self):
        self.zoom_level = 1.0
        self.zoom_var.set(100)
        self._update_zoom_label()
        self._display_image(center=True)

    def _update_zoom_label(self):
        self.zoom_label.config(text=f"{int(self.zoom_level*100)}%")

    def _mouse_wheel(self, event):
        delta = 0
        if hasattr(event, "delta"):
            delta = event.delta
        elif hasattr(event, "num") and event.num in (4, 5):
            delta = 120 if event.num == 4 else -120
        if delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def _get_display_image(self):
        if not self.original_image:
            return None
        w, h = self.original_image.size
        new_w = max(1, int(round(w * self.zoom_level)))
        new_h = max(1, int(round(h * self.zoom_level)))
        return self.original_image.resize((new_w, new_h), Image.LANCZOS)

    def _display_image(self, center=False):
        self.canvas.delete("all")
        if not self.original_image:
            self.show_home()
            self._update_size_fields()
            return
        disp = self._get_display_image()
        self._tkimg = ImageTk.PhotoImage(disp)
        canvas_w = self.canvas.winfo_width() or self.canvas.winfo_reqwidth()
        canvas_h = self.canvas.winfo_height() or self.canvas.winfo_reqheight()
        img_w, img_h = disp.size
        if center or (img_w < canvas_w and img_h < canvas_h):
            x = max(0, (canvas_w - img_w) // 2)
            y = max(0, (canvas_h - img_h) // 2)
        else:
            x = 0
            y = 0
        self._last_img_origin_x = x
        self._last_img_origin_y = y
        self.canvas.create_image(x, y, anchor=tk.NW, image=self._tkimg)
        self.canvas.config(scrollregion=(0, 0, x + img_w, y + img_h))
        self.hide_home()
        self._update_size_fields()

    # ---------- file ops ----------
    def open_image(self):
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.jpg *.jpeg *.png *.tiff *.bmp *.pcx")])
        if not path:
            return
        try:
            # Use custom PCXReader for PCX files to properly handle palette conversion
            if path.lower().endswith('.pcx'):
                pcx_reader = PCXReader(path)
                opened = pcx_reader.image
            else:
                opened = Image.open(path)
        except Exception as e:
            messagebox.showerror("Open Error", f"Could not open image:\n{e}")
            return
        self.original_image = opened.convert("RGBA") if opened.mode in ("RGBA", "LA") else opened.convert("RGB")
        self.current_filepath = path  # Store filepath for PCX info
        self.history.reset()
        self.history.push(self.original_image)
        self.zoom_level = 1.0
        self.zoom_var.set(100)
        self._update_zoom_label()
        self._display_image(center=True)
        self.filename_label.config(text=f"File: {os.path.basename(path)}")
        self.hide_home()
        self._update_size_fields()

    def save_as(self):
        if not self.original_image:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if not path:
            return
        self.original_image.convert("RGB").save(path)

    def export_image(self):
        if not self.original_image:
            return
        path = filedialog.asksaveasfilename(defaultextension=".jpg", filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png")])
        if not path:
            return
        self.original_image.convert("RGB").save(path)

    def show_file_info(self):
        if not self.original_image:
            messagebox.showinfo("File Info", "No image loaded.")
            return
        
        # Check if current file is a PCX file
        if self.current_filepath and self.current_filepath.lower().endswith('.pcx'):
            try:
                pcx_reader = PCXReader(self.current_filepath)
                PCXInfoWindow(self.root, pcx_reader)
            except Exception as e:
                messagebox.showerror("PCX Info Error", f"Could not read PCX information:\n{e}")
        else:
            # Show basic file info for non-PCX files
            w, h = self.original_image.size
            messagebox.showinfo("File Info", f"Size: {w} x {h} pixels")

    # ---------- edits ----------
    def apply_and_push(self, fn):
        if not self.original_image:
            return
        try:
            self.history.push(self.original_image)
            self.original_image = fn(self.original_image)
            self._display_image(center=True)
        except Exception as e:
            messagebox.showerror("Edit Error", f"Could not apply edit:\n{e}")

    def invert(self):
        self.apply_and_push(ImageTools.invert)

    def black_and_white(self):
        self.apply_and_push(ImageTools.to_grayscale)

    def transform(self, action):
        if action == "ccw":
            self.apply_and_push(lambda im: ImageTools.rotate(im, 90))
        elif action == "cw":
            self.apply_and_push(lambda im: ImageTools.rotate(im, -90))
        elif action == "180":
            self.apply_and_push(lambda im: ImageTools.rotate(im, 180))
        elif action == "flip_h":
            self.apply_and_push(ImageTools.flip_horizontal)
        elif action == "flip_v":
            self.apply_and_push(ImageTools.flip_vertical)

    # ---------- Brightness/Contrast dialog ----------
    def adjust_brightness_contrast(self):
        if not self.original_image:
            return
        dlg = tk.Toplevel(self.root)
        dlg.title("Brightness & Contrast")
        dlg.transient(self.root)
        dlg.grab_set()
        tk.Label(dlg, text="Brightness").pack(padx=8, pady=(8,0))
        b_var = tk.DoubleVar(value=1.0)
        b_slider = tk.Scale(dlg, from_=0.1, to=2.0, resolution=0.01, orient=tk.HORIZONTAL, variable=b_var, length=300)
        b_slider.pack(padx=8, pady=4)
        tk.Label(dlg, text="Contrast").pack(padx=8, pady=(8,0))
        c_var = tk.DoubleVar(value=1.0)
        c_slider = tk.Scale(dlg, from_=0.1, to=2.0, resolution=0.01, orient=tk.HORIZONTAL, variable=c_var, length=300)
        c_slider.pack(padx=8, pady=4)

        def preview():
            temp = ImageEnhance.Brightness(self.original_image).enhance(b_var.get())
            temp = ImageEnhance.Contrast(temp).enhance(c_var.get())
            self._tk_preview = ImageTk.PhotoImage(temp.resize((int(temp.width * self.zoom_level), int(temp.height * self.zoom_level)), Image.LANCZOS))
            self.canvas.delete("all")
            self.canvas.create_image(self._last_img_origin_x, self._last_img_origin_y, anchor=tk.NW, image=self._tk_preview)
            self.canvas.config(scrollregion=(0, 0, self._tk_preview.width(), self._tk_preview.height()))

        def apply_changes():
            self.apply_and_push(lambda im: ImageEnhance.Brightness(im).enhance(b_var.get()).convert("RGB"))
            self.apply_and_push(lambda im: ImageEnhance.Contrast(im).enhance(c_var.get()).convert("RGB"))
            dlg.destroy()

        preview_btn = tk.Button(dlg, text="Preview", command=preview)
        preview_btn.pack(side=tk.LEFT, padx=8, pady=8)
        apply_btn = tk.Button(dlg, text="Apply", command=apply_changes)
        apply_btn.pack(side=tk.RIGHT, padx=8, pady=8)

    # ---------- Photo filter dialog ----------
    def photo_filter_dialog(self):
        if not self.original_image:
            return

        dlg = tk.Toplevel(self.root)
        dlg.title("Photo Filter Density")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("400x600")
        dlg.configure(bg="#383838")

        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(control_frame, 
                text="Density (0.0 - 1.0):", 
                bg="#383838", 
                fg="white").pack(pady=(8,0))

        d_var = tk.DoubleVar(value=0.2)
        d_slider = tk.Scale(
            control_frame, 
            from_=0.0, 
            to=1.0, 
            resolution=0.01,
            orient=tk.HORIZONTAL,
            variable=d_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        d_slider.pack(pady=4)

        # Value display
        value_label = tk.Label(control_frame, 
                             text="Density = 0.2", 
                             bg="#383838", 
                             fg="white",
                             font=("Arial", 10))
        value_label.pack(pady=5)

        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)

        # Labels for preview
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)

        # Preview image label
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)

        def apply_filter():
            self.apply_and_push(lambda im: ImageTools.photo_filter(im, density=d_var.get()))
            dlg.destroy()

        def preview(event=None):
            density = d_var.get()
            value_label.config(text=f"Density = {density:.2f}")
            preview_img = ImageTools.photo_filter(self.original_image, density=density)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo

        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)

        # Single centered Apply button for photo filter
        apply_btn = tk.Button(button_frame, text="Apply", command=apply_filter, width=12)
        apply_btn.pack(pady=5)

        # Initial preview
        preview()
        d_slider.bind("<Motion>", preview)

        # (duplicate Apply removed) - Apply button is above, centered

    # ---------- copy/cut/paste/clear ----------
    def copy(self):
        if self.original_image:
            self.clipboard_image = self.original_image.copy()
            self.color_label.config(text="Color: Copied")
        else:
            self.color_label.config(text="Color: -")

    def paste(self):
        if self.clipboard_image:
            self.history.push(self.original_image)
            self.original_image = self.clipboard_image.copy()
            self._display_image(center=True)
            self.filename_label.config(text="File: (pasted)")
        else:
            messagebox.showinfo("Paste", "Clipboard is empty.")

    def cut(self):
        if self.original_image:
            self.copy()
            self.clear()

    def clear(self):
        if self.original_image:
            self.history.push(self.original_image)
        self.original_image = None
        self.current_filepath = None  # Clear filepath
        self.canvas.delete("all")
        self.filename_label.config(text="File: None")
        self.color_label.config(text="Color: -")
        self.zoom_var.set(100)
        self.zoom_label.config(text="100%")
        self.show_home()

    # ---------- undo/redo ----------
    def undo(self):
        if self.history.can_undo():
            img = self.history.undo()
            self.original_image = img.copy() if img else None
            self._display_image(center=True)

    def redo(self):
        if self.history.can_redo():
            img = self.history.redo()
            self.original_image = img.copy() if img else None
            self._display_image(center=True)

    # ---------- home screen ----------
    def show_home(self):
        self.canvas.delete("all")
        self.home_frame.place(relx=0.5, rely=0.5, anchor="center")

    def hide_home(self):
        self.home_frame.place_forget()

    # ---------- tools (move, zoom, eyedropper) ----------
    def set_tool(self, tool_name):
        # unbind tool-specific actions
        self.canvas.unbind("<Button-1>")
        self.canvas.unbind("<B1-Motion>")
        self.canvas.unbind("<ButtonRelease-1>")
        self.active_tool = tool_name
        self.color_label.config(text=f"Tool: {tool_name}")
        if tool_name == "move":
            self.canvas.bind("<Button-1>", self._move_start)
            self.canvas.bind("<B1-Motion>", self._move_drag)
        elif tool_name == "eyedropper":
            self.canvas.bind("<Button-1>", self._eyedrop_pick)
        elif tool_name == "zoom":
            self.canvas.bind("<Button-1>", self._zoom_click)
        elif tool_name == "brush":
            self.canvas.bind("<Button-1>", self._brush_start)
            self.canvas.bind("<B1-Motion>", self._brush_draw)
            self.canvas.bind("<ButtonRelease-1>", self._brush_end)
        elif tool_name == "eraser":
            self.canvas.bind("<Button-1>", self._eraser_start)
            self.canvas.bind("<B1-Motion>", self._eraser_draw)
            self.canvas.bind("<ButtonRelease-1>", self._eraser_end)

    # --- Brush tool (simple black line) ---
    def _brush_start(self, event):
        if not self.original_image:
            return
        self._drawing = True
        self._brush_last = (event.x, event.y)
        self._brush_draw(event)

    def _brush_draw(self, event):
        if not self.original_image or not getattr(self, '_drawing', False):
            return
        x0, y0 = self._brush_last
        x1, y1 = event.x, event.y
        img_x0 = int((self.canvas.canvasx(x0) - self._last_img_origin_x) / self.zoom_level)
        img_y0 = int((self.canvas.canvasy(y0) - self._last_img_origin_y) / self.zoom_level)
        img_x1 = int((self.canvas.canvasx(x1) - self._last_img_origin_x) / self.zoom_level)
        img_y1 = int((self.canvas.canvasy(y1) - self._last_img_origin_y) / self.zoom_level)
        im = self.original_image.copy()
        draw = ImageDraw.Draw(im)
        draw.line([img_x0, img_y0, img_x1, img_y1], fill="black", width=8)
        self.original_image = im
        self._brush_last = (x1, y1)
        self._display_image(center=False)

    def _brush_end(self, event):
        if not self.original_image:
            return
        self._drawing = False
        self.history.push(self.original_image)

    # --- Eraser tool (clear to transparency) ---
    def _eraser_start(self, event):
        if not self.original_image:
            return
        self._drawing = True
        self._eraser_last = (event.x, event.y)
        self._eraser_draw(event)

    def _eraser_draw(self, event):
        if not self.original_image or not getattr(self, '_drawing', False):
            return
        x0, y0 = self._eraser_last
        x1, y1 = event.x, event.y
        img_x0 = int((self.canvas.canvasx(x0) - self._last_img_origin_x) / self.zoom_level)
        img_y0 = int((self.canvas.canvasy(y0) - self._last_img_origin_y) / self.zoom_level)
        img_x1 = int((self.canvas.canvasx(x1) - self._last_img_origin_x) / self.zoom_level)
        img_y1 = int((self.canvas.canvasy(y1) - self._last_img_origin_y) / self.zoom_level)
        im = self.original_image.convert("RGBA").copy()
        draw = ImageDraw.Draw(im)
        draw.line([img_x0, img_y0, img_x1, img_y1], fill=(0,0,0,0), width=16)
        self.original_image = im
        self._eraser_last = (x1, y1)
        self._display_image(center=False)

    def _eraser_end(self, event):
        if not self.original_image:
            return
        self._drawing = False
        self.history.push(self.original_image)

    def _move_start(self, event):
        self.canvas.scan_mark(event.x, event.y)

    def _move_drag(self, event):
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _zoom_click(self, event):
        if not self.original_image:
            return
        self._zoom_at(event.x, event.y, 1.25)

    def _eyedrop_pick(self, event):
        if not self.original_image:
            return
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        img_x = int((canvas_x - self._last_img_origin_x) / self.zoom_level)
        img_y = int((canvas_y - self._last_img_origin_y) / self.zoom_level)
        if img_x < 0 or img_y < 0 or img_x >= self.original_image.width or img_y >= self.original_image.height:
            return
        rgb = self.original_image.convert("RGB").getpixel((img_x, img_y))
        hexc = ColorUtils.rgb_to_hex(rgb)
        cmyk = ColorUtils.rgb_to_cmyk(*rgb)
        hsv, hsl = ColorUtils.rgb_to_hsv_hsl(*rgb)
        # marker
        r = 6
        try:
            if self.marker_id:
                self.canvas.delete(self.marker_id)
        except Exception:
            pass
        self.marker_id = self.canvas.create_oval(canvas_x - r, canvas_y - r, canvas_x + r, canvas_y + r, outline="#000000", width=2, fill=hexc)
        # show swatch with HSV and HSL included
        self._show_color_swatch(event.x_root, event.y_root, rgb, hexc, cmyk, hsv, hsl)
        self.color_label.config(text=f"Color: {hexc}  RGB:{rgb}")

    def _show_color_swatch(self, root_x, root_y, rgb, hexc, cmyk, hsv, hsl):
        if self.swatch_window:
            try:
                self.swatch_window.destroy()
            except Exception:
                pass
            self.swatch_window = None
        sw = tk.Toplevel(self.root)
        sw.wm_overrideredirect(True)
        sw.geometry(f"+{root_x + 16}+{root_y + 8}")
        sw.config(bg="#222", padx=6, pady=6)
        block = tk.Frame(sw, width=44, height=44, bg=hexc, relief=tk.SUNKEN, bd=1)
        block.pack(side=tk.LEFT, padx=(0,8))
        txt = f"{hexc}\nRGB: {rgb}\nCMYK: {cmyk}\nHSV: {hsv}\nHSL: {hsl}"
        lbl = tk.Label(sw, text=txt, bg="#222", fg="white", justify=tk.LEFT, font=("Arial", 9))
        lbl.pack(side=tk.LEFT)
        self.swatch_window = sw
        # auto-destroy after 1.8s
        sw.after(1800, lambda: (sw.destroy(), setattr(self, 'swatch_window', None)))

    def _zoom_at(self, canvas_x, canvas_y, factor):
        # convert canvas coords -> image coords then update zoom and try to keep point centered
        img_x = (self.canvas.canvasx(canvas_x) - self._last_img_origin_x) / self.zoom_level
        img_y = (self.canvas.canvasy(canvas_y) - self._last_img_origin_y) / self.zoom_level
        self.zoom_level = max(0.1, min(10.0, self.zoom_level * factor))
        self.zoom_var.set(int(self.zoom_level * 100))
        self._update_zoom_label()
        self._display_image(center=False)
        # adjust view so clicked point stays near the same location
        new_canvas_x = img_x * self.zoom_level + self._last_img_origin_x
        new_canvas_y = img_y * self.zoom_level + self._last_img_origin_y
        dx = new_canvas_x - canvas_x
        dy = new_canvas_y - canvas_y
        try:
            self.canvas.xview_scroll(int(dx), "units")
            self.canvas.yview_scroll(int(dy), "units")
        except Exception:
            pass

    # ---------- Channel and Histogram Display ----------
    def apply_grayscale_transform(self):
        """Apply grayscale transformation with formula s = (R + G + B) / 3"""
        self.apply_and_push(ImageProcessing.grayscale_transform)

    def apply_negative_transform(self):
        """Apply negative transformation"""
        self.apply_and_push(ImageProcessing.negative_transform)

    def apply_threshold(self):
        """Apply black/white thresholding with user input"""
        if not self.original_image:
            return

        # Create threshold selection dialog
        dlg = tk.Toplevel(self.root)
        dlg.title("Black/White Threshold")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("400x600")
        dlg.configure(bg="#383838")

        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(control_frame, 
                text="Threshold Value (0-255):", 
                bg="#383838", 
                fg="white").pack(pady=(8,0))
                
        threshold_var = tk.IntVar(value=128)
        threshold_slider = tk.Scale(
            control_frame, 
            from_=0, 
            to=255, 
            resolution=1,
            orient=tk.HORIZONTAL,
            variable=threshold_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        threshold_slider.pack(pady=4)

        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)

        # Labels for original and preview
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)

        # Preview image label
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)

        def apply():
            threshold = threshold_var.get()
            self.apply_and_push(lambda img: ImageProcessing.black_white_threshold(img, threshold))
            dlg.destroy()

        def preview(event=None):
            threshold = threshold_var.get()
            preview_img = ImageProcessing.black_white_threshold(self.original_image, threshold)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo

        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)

        # Single centered Apply button
        apply_btn = tk.Button(button_frame, text="Apply", command=apply, width=12)
        apply_btn.pack(pady=5)

        # Initial preview
        preview()
        threshold_slider.bind("<Motion>", preview)

    def apply_gamma_correction(self):
        """Apply power-law (gamma) transformation with user input"""
        if not self.original_image:
            return

        # Create gamma selection dialog
        dlg = tk.Toplevel(self.root)
        dlg.title("Gamma Correction")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("400x600")
        dlg.configure(bg="#383838")

        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(control_frame, 
                text="Gamma Value:", 
                bg="#383838", 
                fg="white").pack(pady=(8,0))

        gamma_var = tk.DoubleVar(value=1.0)
        gamma_slider = tk.Scale(
            control_frame, 
            from_=0.1, 
            to=3.0, 
            resolution=0.1,
            orient=tk.HORIZONTAL,
            variable=gamma_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        gamma_slider.pack(pady=4)

        # Value display
        value_label = tk.Label(control_frame, 
                             text="γ = 1.0", 
                             bg="#383838", 
                             fg="white",
                             font=("Arial", 10))
        value_label.pack(pady=5)

        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)

        # Labels for preview
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)

        # Preview image label
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)

        def apply():
            gamma = gamma_var.get()
            self.apply_and_push(lambda img: ImageProcessing.power_law_transform(img, gamma))
            dlg.destroy()

        def preview(event=None):
            gamma = gamma_var.get()
            value_label.config(text=f"γ = {gamma:.1f}")
            preview_img = ImageProcessing.power_law_transform(self.original_image, gamma)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo

        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)

        # Single centered Apply button
        apply_btn = tk.Button(button_frame, text="Apply", command=apply, width=12)
        apply_btn.pack(pady=5)

        # Initial preview
        preview()
        gamma_slider.bind("<Motion>", preview)

    def apply_histogram_equalization(self):
        """Apply histogram equalization and display results with histograms"""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        # Apply histogram equalization
        equalized_img, orig_histogram, eq_histogram = ImageProcessing.histogram_equalization(self.original_image)
        
        # Create window for results
        window = tk.Toplevel(self.root)
        window.title("Histogram Equalization")
        window.geometry("1000x700")
        window.configure(bg="#383838")
        
        # Main title
        title_label = tk.Label(window, 
                              text="Histogram Equalization", 
                              font=("Arial", 14, "bold"),
                              bg="#383838",
                              fg="white")
        title_label.pack(pady=(10,20))
        
        # Create frames for original and equalized images
        container = tk.Frame(window, bg="#383838")
        container.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)
        
        frame_orig = tk.Frame(container, bg="#383838")
        frame_orig.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        
        frame_eq = tk.Frame(container, bg="#383838")
        frame_eq.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)
        
        # Original image section
        tk.Label(frame_orig, 
                text="Original Image", 
                font=("Arial", 12),
                bg="#383838",
                fg="white").pack(pady=5)
        
        # Add original image and its histogram
        self._add_image_to_frame(frame_orig, self.original_image, 300)
        tk.Label(frame_orig, 
                text="Original Histogram", 
                font=("Arial", 12),
                bg="#383838",
                fg="white").pack(pady=5)
        self._draw_histogram(frame_orig, orig_histogram, "gray")
        
        # Equalized image section
        tk.Label(frame_eq, 
                text="Equalized Image", 
                font=("Arial", 12),
                bg="#383838",
                fg="white").pack(pady=5)
                
        # Add equalized image and its histogram
        self._add_image_to_frame(frame_eq, equalized_img, 300)
        tk.Label(frame_eq, 
                text="Equalized Histogram", 
                font=("Arial", 12),
                bg="#383838",
                fg="white").pack(pady=5)
        self._draw_histogram(frame_eq, eq_histogram, "gray")
        
        # Button frame
        btn_frame = tk.Frame(window, bg="#383838")
        btn_frame.pack(pady=20)
        
        def apply():
            self.apply_and_push(lambda img: ImageProcessing.histogram_equalization(img)[0])
            window.destroy()
        
        def close():
            window.destroy()
            
        # Add buttons
        tk.Button(btn_frame, 
                  text="Apply", 
                  command=apply,
                  width=15,
                  height=2).pack(side=tk.LEFT, padx=10)
                  
        tk.Button(btn_frame, 
                  text="Close", 
                  command=close,
                  width=15,
                  height=2).pack(side=tk.LEFT, padx=10)

    def _display_image_preview(self, img, title):
        """Display a preview image in a small window."""
        # If a preview window already exists, update it
        if hasattr(self, '_preview_window') and self._preview_window:
            try:
                # Update existing preview
                preview_img = self._resize_for_preview(img)
                photo = ImageTk.PhotoImage(preview_img)
                if hasattr(self, '_preview_label'):
                    self._preview_label.configure(image=photo)
                    self._preview_label.image = photo
                    self._preview_window.title(title)
                return
            except:
                # If updating fails, close old window
                self._preview_window.destroy()
        
        # Create new preview window
        self._preview_window = tk.Toplevel(self.root)
        self._preview_window.title(title)
        self._preview_window.configure(bg="#383838")
        
        # Resize image for preview
        preview_img = self._resize_for_preview(img)
        photo = ImageTk.PhotoImage(preview_img)
        
        # Display preview
        self._preview_label = tk.Label(self._preview_window, image=photo, bg="#383838")
        self._preview_label.image = photo
        self._preview_label.pack(padx=10, pady=10)

    def _resize_for_preview(self, img):
        """Resize image to a reasonable preview size."""
        MAX_SIZE = 400
        w, h = img.size
        if w > MAX_SIZE or h > MAX_SIZE:
            ratio = min(MAX_SIZE/w, MAX_SIZE/h)
            new_size = (int(w*ratio), int(h*ratio))
            return img.resize(new_size, Image.LANCZOS)
        return img

    def show_single_channel(self, channel):
        """Display a single RGB channel."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        if channel == 'R':
            channel_img = ImageTools.extract_red_channel(self.original_image)
            title = "Red Channel"
        elif channel == 'G':
            channel_img = ImageTools.extract_green_channel(self.original_image)
            title = "Green Channel"
        else:
            channel_img = ImageTools.extract_blue_channel(self.original_image)
            title = "Blue Channel"
        
        self._display_image_in_window(channel_img, title)

    def show_rgb_channels(self):
        """Display all three RGB channels in a grid."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        red_img = ImageTools.extract_red_channel(self.original_image)
        green_img = ImageTools.extract_green_channel(self.original_image)
        blue_img = ImageTools.extract_blue_channel(self.original_image)
        
        # Create a window with three channels side by side
        window = tk.Toplevel(self.root)
        window.title("RGB Channels")
        window.geometry("900x400")
        window.configure(bg="#383838")
        
        # Red channel
        frame_r = tk.Frame(window, bg="#383838")
        frame_r.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_r, text="Red Channel", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._add_image_to_frame(frame_r, red_img, 250)
        
        # Green channel
        frame_g = tk.Frame(window, bg="#383838")
        frame_g.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_g, text="Green Channel", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._add_image_to_frame(frame_g, green_img, 250)
        
        # Blue channel
        frame_b = tk.Frame(window, bg="#383838")
        frame_b.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_b, text="Blue Channel", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._add_image_to_frame(frame_b, blue_img, 250)

    def show_rgb_histograms(self):
        """Display histograms for all RGB channels."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        # Calculate histograms for each channel
        hist_r = ImageTools.calculate_histogram(self.original_image, 'R')
        hist_g = ImageTools.calculate_histogram(self.original_image, 'G')
        hist_b = ImageTools.calculate_histogram(self.original_image, 'B')
        
        # Create window
        window = tk.Toplevel(self.root)
        window.title("RGB Histograms")
        window.geometry("1050x380")
        window.configure(bg="#383838")
        
        # Red histogram
        frame_r = tk.Frame(window, bg="#383838")
        frame_r.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_r, text="Red Channel Histogram", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._draw_histogram(frame_r, hist_r, "red")
        
        # Green histogram
        frame_g = tk.Frame(window, bg="#383838")
        frame_g.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_g, text="Green Channel Histogram", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._draw_histogram(frame_g, hist_g, "green")
        
        # Blue histogram
        frame_b = tk.Frame(window, bg="#383838")
        frame_b.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_b, text="Blue Channel Histogram", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._draw_histogram(frame_b, hist_b, "blue")

    def show_grayscale_histogram(self):
        """Display histogram for grayscale transformed image."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        # Apply grayscale transformation
        gray_img = ImageTools.grayscale_transform(self.original_image)
        
        # Calculate histogram
        hist = ImageTools.calculate_grayscale_histogram(gray_img)
        
        # Create window with both grayscale image and histogram
        window = tk.Toplevel(self.root)
        window.title("Grayscale Image and Histogram (s = (R+G+B)/3)")
        window.geometry("700x400")
        window.configure(bg="#383838")
        
        # Grayscale image
        frame_img = tk.Frame(window, bg="#383838")
        frame_img.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_img, text="Grayscale Image\n(s = (R+G+B)/3)", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._add_image_to_frame(frame_img, gray_img, 280)
        
        # Histogram
        frame_hist = tk.Frame(window, bg="#383838")
        frame_hist.pack(side=tk.LEFT, padx=10, pady=10)
        tk.Label(frame_hist, text="Grayscale Histogram", bg="#383838", fg="white", font=("Arial", 12, "bold")).pack()
        self._draw_histogram(frame_hist, hist, "gray")

    def _display_image_in_window(self, img, title):
        """Display an image in a new window."""
        window = tk.Toplevel(self.root)
        window.title(title)
        window.configure(bg="#383838")
        
        # Resize image if too large
        max_size = 500
        w, h = img.size
        if w > max_size or h > max_size:
            ratio = min(max_size / w, max_size / h)
            new_w = int(w * ratio)
            new_h = int(h * ratio)
            img = img.resize((new_w, new_h), Image.LANCZOS)
        
        tk_img = ImageTk.PhotoImage(img)
        label = tk.Label(window, image=tk_img, bg="#383838")
        label.image = tk_img  # Keep a reference
        label.pack(padx=20, pady=20)

    def _add_image_to_frame(self, frame, img, max_size):
        """Add an image to a frame with size constraint."""
        w, h = img.size
        if w > max_size or h > max_size:
            ratio = min(max_size / w, max_size / h)
            new_w = int(w * ratio)
            new_h = int(h * ratio)
            img = img.resize((new_w, new_h), Image.LANCZOS)
        
        tk_img = ImageTk.PhotoImage(img)
        label = tk.Label(frame, image=tk_img, bg="#383838")
        label.image = tk_img  # Keep a reference
        label.pack()

    def _draw_histogram(self, frame, histogram, color):
        """Draw a professional histogram with grid and axis labels."""
        # Canvas dimensions with margins for axes
        canvas_width = 320
        canvas_height = 280
        margin_left = 50
        margin_right = 20
        margin_top = 20
        margin_bottom = 40
        
        plot_width = canvas_width - margin_left - margin_right
        plot_height = canvas_height - margin_top - margin_bottom
        
        canvas = tk.Canvas(frame, width=canvas_width, height=canvas_height, bg="white")
        canvas.pack()
        
        # Find max value for scaling
        max_value = max(histogram) if max(histogram) > 0 else 1
        
        # Round up max_value to nice number for y-axis
        y_max = int((max_value / 500 + 1)) * 500
        if y_max < 100:
            y_max = int((max_value / 10 + 1)) * 10
        
        # Draw grid lines and y-axis labels
        num_y_divisions = 5
        for i in range(num_y_divisions + 1):
            y = margin_top + (plot_height * i / num_y_divisions)
            # Grid line
            canvas.create_line(margin_left, y, margin_left + plot_width, y, 
                             fill="#d0d0d0", width=1)
            # Y-axis label
            value = int(y_max * (1 - i / num_y_divisions))
            canvas.create_text(margin_left - 10, y, text=str(value), 
                             anchor="e", font=("Arial", 9))
        
        # Draw vertical grid lines and x-axis labels
        num_x_divisions = 5
        for i in range(num_x_divisions + 1):
            x = margin_left + (plot_width * i / num_x_divisions)
            # Grid line
            canvas.create_line(x, margin_top, x, margin_top + plot_height, 
                             fill="#d0d0d0", width=1)
            # X-axis label
            value = int(255 * i / num_x_divisions)
            canvas.create_text(x, margin_top + plot_height + 10, text=str(value), 
                             anchor="n", font=("Arial", 9))
        
        # Draw histogram bars
        bar_width = plot_width / 256
        for i in range(256):
            if histogram[i] > 0:
                bar_height = (histogram[i] / y_max) * plot_height
                x0 = margin_left + (i * bar_width)
                y0 = margin_top + plot_height - bar_height
                x1 = x0 + bar_width
                y1 = margin_top + plot_height
                canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline=color)
        
        # Draw axis borders
        canvas.create_rectangle(margin_left, margin_top, 
                              margin_left + plot_width, margin_top + plot_height,
                              outline="black", width=2)
        
        # Draw legend
        legend_x = margin_left + 10
        legend_y = margin_top + 10
        canvas.create_rectangle(legend_x, legend_y, legend_x + 15, legend_y + 10, 
                              fill=color, outline="black")
        canvas.create_text(legend_x + 20, legend_y + 5, text="Pixels", 
                         anchor="w", font=("Arial", 9, "bold"))
        
        # Draw axis titles
        canvas.create_text(margin_left + plot_width / 2, canvas_height - 10, 
                         text="Intensity Level (0-255)", 
                         anchor="center", font=("Arial", 10, "bold"))
        
        # Y-axis title (rotated)
        canvas.create_text(15, margin_top + plot_height / 2, 
                         text="Frequency", 
                         anchor="center", font=("Arial", 10, "bold"))
    
    # ========== SPATIAL DOMAIN FILTER DIALOGS ==========
    
    def apply_averaging_filter_dialog(self):
        """Dialog for averaging filter with kernel size selection."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        dlg = tk.Toplevel(self.root)
        dlg.title("Averaging Filter")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("450x650")
        dlg.configure(bg="#383838")
        
        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(control_frame, 
                text="Kernel Size (3, 5, 7, 9):", 
                bg="#383838", 
                fg="white",
                font=("Arial", 11)).pack(pady=(8,0))
        
        kernel_var = tk.IntVar(value=3)
        kernel_slider = tk.Scale(
            control_frame, 
            from_=3, 
            to=9, 
            resolution=2,
            orient=tk.HORIZONTAL,
            variable=kernel_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        kernel_slider.pack(pady=4)
        
        # Value display
        value_label = tk.Label(control_frame, 
                             text="Kernel Size = 3x3", 
                             bg="#383838", 
                             fg="white",
                             font=("Arial", 10))
        value_label.pack(pady=5)
        
        # Info label
        info_label = tk.Label(control_frame,
                            text="Averaging filter smooths the image by\nreplacing each pixel with the average\nof its neighborhood.",
                            bg="#383838",
                            fg="#aaaaaa",
                            font=("Arial", 9),
                            justify=tk.LEFT)
        info_label.pack(pady=10)
        
        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)
        
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)
        
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)
        
        def apply():
            kernel_size = kernel_var.get()
            self.apply_and_push(lambda img: ImageProcessing.averaging_filter(img, kernel_size))
            dlg.destroy()
        
        def preview(event=None):
            kernel_size = kernel_var.get()
            value_label.config(text=f"Kernel Size = {kernel_size}x{kernel_size}")
            preview_img = ImageProcessing.averaging_filter(self.original_image, kernel_size)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo
        
        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        apply_btn = tk.Button(button_frame, text="Apply", command=apply, width=12)
        apply_btn.pack(pady=5)
        
        # Initial preview
        preview()
        kernel_slider.bind("<Motion>", preview)
        kernel_slider.bind("<ButtonRelease-1>", preview)
    
    def apply_median_filter_dialog(self):
        """Dialog for median filter with kernel size selection."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        dlg = tk.Toplevel(self.root)
        dlg.title("Median Filter")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("450x650")
        dlg.configure(bg="#383838")
        
        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(control_frame, 
                text="Kernel Size (3, 5, 7):", 
                bg="#383838", 
                fg="white",
                font=("Arial", 11)).pack(pady=(8,0))
        
        kernel_var = tk.IntVar(value=3)
        kernel_slider = tk.Scale(
            control_frame, 
            from_=3, 
            to=7, 
            resolution=2,
            orient=tk.HORIZONTAL,
            variable=kernel_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        kernel_slider.pack(pady=4)
        
        # Value display
        value_label = tk.Label(control_frame, 
                             text="Kernel Size = 3x3", 
                             bg="#383838", 
                             fg="white",
                             font=("Arial", 10))
        value_label.pack(pady=5)
        
        # Info label
        info_label = tk.Label(control_frame,
                            text="Median filter is excellent for removing\nsalt-and-pepper noise while preserving edges.\nReplaces each pixel with the median value.",
                            bg="#383838",
                            fg="#aaaaaa",
                            font=("Arial", 9),
                            justify=tk.LEFT)
        info_label.pack(pady=10)
        
        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)
        
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)
        
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)
        
        def apply():
            kernel_size = kernel_var.get()
            self.apply_and_push(lambda img: ImageProcessing.median_filter(img, kernel_size))
            dlg.destroy()
        
        def preview(event=None):
            kernel_size = kernel_var.get()
            value_label.config(text=f"Kernel Size = {kernel_size}x{kernel_size}")
            preview_img = ImageProcessing.median_filter(self.original_image, kernel_size)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo
        
        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        apply_btn = tk.Button(button_frame, text="Apply", command=apply, width=12)
        apply_btn.pack(pady=5)
        
        # Initial preview
        preview()
        kernel_slider.bind("<Motion>", preview)
        kernel_slider.bind("<ButtonRelease-1>", preview)
    
    def apply_laplacian_dialog(self):
        """Dialog for Laplacian highpass filter with filter type selection."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        dlg = tk.Toplevel(self.root)
        dlg.title("Laplacian Highpass Filter")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("500x700")
        dlg.configure(bg="#383838")
        
        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(control_frame, 
                text="Laplacian Filter Type:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 11, "bold")).pack(pady=(8,5))
        
        filter_type_var = tk.StringVar(value='standard')
        
        # Radio buttons for filter types
        radio_frame = tk.Frame(control_frame, bg="#383838")
        radio_frame.pack(pady=5)
        
        tk.Radiobutton(radio_frame, 
                      text="Standard (4-neighbor)", 
                      variable=filter_type_var, 
                      value='standard',
                      bg="#383838", 
                      fg="white",
                      selectcolor="#555555",
                      font=("Arial", 10)).pack(anchor=tk.W)
        
        tk.Radiobutton(radio_frame, 
                      text="Diagonal (8-neighbor)", 
                      variable=filter_type_var, 
                      value='diagonal',
                      bg="#383838", 
                      fg="white",
                      selectcolor="#555555",
                      font=("Arial", 10)).pack(anchor=tk.W)
        
        tk.Radiobutton(radio_frame, 
                      text="Enhanced (stronger response)", 
                      variable=filter_type_var, 
                      value='enhanced',
                      bg="#383838", 
                      fg="white",
                      selectcolor="#555555",
                      font=("Arial", 10)).pack(anchor=tk.W)
        
        # Info label with kernel display
        info_frame = tk.Frame(control_frame, bg="#383838")
        info_frame.pack(pady=10)
        
        kernel_info = tk.Label(info_frame,
                              text="Standard Kernel:\n  0  -1   0\n -1   4  -1\n  0  -1   0",
                              bg="#383838",
                              fg="#aaaaaa",
                              font=("Courier", 9),
                              justify=tk.LEFT)
        kernel_info.pack()
        
        def update_kernel_display(*args):
            filter_type = filter_type_var.get()
            if filter_type == 'standard':
                kernel_text = "Standard Kernel (4-neighbor):\n  0  -1   0\n -1   4  -1\n  0  -1   0"
            elif filter_type == 'diagonal':
                kernel_text = "Diagonal Kernel (8-neighbor):\n -1  -1  -1\n -1   8  -1\n -1  -1  -1"
            else:
                kernel_text = "Enhanced Kernel:\n  1  -2   1\n -2   4  -2\n  1  -2   1"
            kernel_info.config(text=kernel_text)
            preview()
        
        filter_type_var.trace('w', update_kernel_display)
        
        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)
        
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)
        
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)
        
        def apply():
            filter_type = filter_type_var.get()
            self.apply_and_push(lambda img: ImageProcessing.laplacian_filter(img, filter_type))
            dlg.destroy()
        
        def preview(event=None):
            filter_type = filter_type_var.get()
            preview_img = ImageProcessing.laplacian_filter(self.original_image, filter_type)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo
        
        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        apply_btn = tk.Button(button_frame, text="Apply", command=apply, width=12)
        apply_btn.pack(pady=5)
        
        # Initial preview
        preview()
    
    def apply_unsharp_masking_dialog(self):
        """Dialog for unsharp masking with amount and kernel size controls."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        dlg = tk.Toplevel(self.root)
        dlg.title("Unsharp Masking")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("450x700")
        dlg.configure(bg="#383838")
        
        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Amount slider
        tk.Label(control_frame, 
                text="Sharpening Amount:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 11)).pack(pady=(8,0))
        
        amount_var = tk.DoubleVar(value=1.0)
        amount_slider = tk.Scale(
            control_frame, 
            from_=0.1, 
            to=3.0, 
            resolution=0.1,
            orient=tk.HORIZONTAL,
            variable=amount_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        amount_slider.pack(pady=4)
        
        amount_label = tk.Label(control_frame, 
                               text="Amount = 1.0", 
                               bg="#383838", 
                               fg="white",
                               font=("Arial", 10))
        amount_label.pack(pady=5)
        
        # Kernel size slider
        tk.Label(control_frame, 
                text="Blur Kernel Size:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 11)).pack(pady=(15,0))
        
        kernel_var = tk.IntVar(value=3)
        kernel_slider = tk.Scale(
            control_frame, 
            from_=3, 
            to=9, 
            resolution=2,
            orient=tk.HORIZONTAL,
            variable=kernel_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        kernel_slider.pack(pady=4)
        
        kernel_label = tk.Label(control_frame, 
                               text="Kernel = 3x3", 
                               bg="#383838", 
                               fg="white",
                               font=("Arial", 10))
        kernel_label.pack(pady=5)
        
        # Info label
        info_label = tk.Label(control_frame,
                            text="Formula: sharp = original + amount × (original - blurred)",
                            bg="#383838",
                            fg="#aaaaaa",
                            font=("Arial", 9))
        info_label.pack(pady=10)
        
        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)
        
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)
        
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)
        
        def apply():
            amount = amount_var.get()
            kernel_size = kernel_var.get()
            self.apply_and_push(lambda img: ImageProcessing.unsharp_masking(img, amount, kernel_size))
            dlg.destroy()
        
        def preview(event=None):
            amount = amount_var.get()
            kernel_size = kernel_var.get()
            amount_label.config(text=f"Amount = {amount:.1f}")
            kernel_label.config(text=f"Kernel = {kernel_size}x{kernel_size}")
            preview_img = ImageProcessing.unsharp_masking(self.original_image, amount, kernel_size)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo
        
        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        apply_btn = tk.Button(button_frame, text="Apply", command=apply, width=12)
        apply_btn.pack(pady=5)
        
        # Initial preview
        preview()
        amount_slider.bind("<Motion>", preview)
        amount_slider.bind("<ButtonRelease-1>", preview)
        kernel_slider.bind("<Motion>", preview)
        kernel_slider.bind("<ButtonRelease-1>", preview)
    
    def apply_highboost_dialog(self):
        """Dialog for highboost filtering with amplification parameter control."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        dlg = tk.Toplevel(self.root)
        dlg.title("Highboost Filtering")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("450x700")
        dlg.configure(bg="#383838")
        
        # Control frame
        control_frame = tk.Frame(dlg, bg="#383838")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Amplification slider
        tk.Label(control_frame, 
                text="Amplification Factor (A):", 
                bg="#383838", 
                fg="white",
                font=("Arial", 11)).pack(pady=(8,0))
        
        amp_var = tk.DoubleVar(value=1.5)
        amp_slider = tk.Scale(
            control_frame, 
            from_=1.0, 
            to=3.0, 
            resolution=0.1,
            orient=tk.HORIZONTAL,
            variable=amp_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        amp_slider.pack(pady=4)
        
        amp_label = tk.Label(control_frame, 
                            text="A = 1.5", 
                            bg="#383838", 
                            fg="white",
                            font=("Arial", 10))
        amp_label.pack(pady=5)
        
        # Kernel size slider
        tk.Label(control_frame, 
                text="Blur Kernel Size:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 11)).pack(pady=(15,0))
        
        kernel_var = tk.IntVar(value=3)
        kernel_slider = tk.Scale(
            control_frame, 
            from_=3, 
            to=9, 
            resolution=2,
            orient=tk.HORIZONTAL,
            variable=kernel_var,
            length=300,
            bg="#383838",
            fg="white",
            highlightthickness=0
        )
        kernel_slider.pack(pady=4)
        
        kernel_label = tk.Label(control_frame, 
                               text="Kernel = 3x3", 
                               bg="#383838", 
                               fg="white",
                               font=("Arial", 10))
        kernel_label.pack(pady=5)
        
        # Info label
        info_label = tk.Label(control_frame,
                            text="Formula: result = A × original - blurred\nA=1: edge detection | A>1: sharpening",
                            bg="#383838",
                            fg="#aaaaaa",
                            font=("Arial", 9),
                            justify=tk.LEFT)
        info_label.pack(pady=10)
        
        # Preview frame
        preview_frame = tk.Frame(dlg, bg="#383838")
        preview_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)
        
        tk.Label(preview_frame, 
                text="Preview:", 
                bg="#383838", 
                fg="white",
                font=("Arial", 10, "bold")).pack(pady=5)
        
        preview_label = tk.Label(preview_frame, bg="#383838")
        preview_label.pack(expand=True, fill=tk.BOTH)
        
        def apply():
            amplification = amp_var.get()
            kernel_size = kernel_var.get()
            self.apply_and_push(lambda img: ImageProcessing.highboost_filtering(img, amplification, kernel_size))
            dlg.destroy()
        
        def preview(event=None):
            amplification = amp_var.get()
            kernel_size = kernel_var.get()
            amp_label.config(text=f"A = {amplification:.1f}")
            kernel_label.config(text=f"Kernel = {kernel_size}x{kernel_size}")
            preview_img = ImageProcessing.highboost_filtering(self.original_image, amplification, kernel_size)
            preview_img = self._resize_for_preview(preview_img)
            photo = ImageTk.PhotoImage(preview_img)
            preview_label.configure(image=photo)
            preview_label.image = photo
        
        # Button frame
        button_frame = tk.Frame(dlg, bg="#383838")
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        apply_btn = tk.Button(button_frame, text="Apply", command=apply, width=12)
        apply_btn.pack(pady=5)
        
        # Initial preview
        preview()
        amp_slider.bind("<Motion>", preview)
        amp_slider.bind("<ButtonRelease-1>", preview)
        kernel_slider.bind("<Motion>", preview)
        kernel_slider.bind("<ButtonRelease-1>", preview)
    
    def apply_sobel_gradient(self):
        """Apply Sobel gradient magnitude operator for edge detection."""
        if not self.original_image:
            messagebox.showinfo("No Image", "Please load an image first.")
            return
        
        self.apply_and_push(ImageProcessing.sobel_gradient)
    
    # ========== END SPATIAL DOMAIN FILTER DIALOGS ==========
