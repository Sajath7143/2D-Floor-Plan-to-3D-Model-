import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk

from nodes import (
    corner_node,
    user_input_node,
    scaling_node,
    dependency_node,
    catia_node,
    
)



class FloorParametricApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Parametric Floor Builder (Minimal)")
        self.root.geometry("1000x700")
        self.root.configure(bg="#000000")

        self._setup_styles()

        self.state = {}
        self.image_tk = None

        self._build_ui()

    def _setup_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("TFrame", background="#000000")
        style.configure("TLabelFrame", background="#000000", foreground="#ffffff")
        style.configure("TLabelframe.Label", background="#000000", foreground="#ffffff")
        style.configure("TLabel", background="#000000", foreground="#ffffff")
        style.configure("TEntry", fieldbackground="#1a1a1a", foreground="#ffffff")
        style.configure("TButton", background="#2b2b2b", foreground="#ffffff", padding=6)

        style.configure("Blue.TButton", background="#1f6cff", foreground="#ffffff")
        style.map("Blue.TButton", background=[("active", "#3a7bff")])

        style.configure("Green.TButton", background="#2ecc71", foreground="#000000")
        style.map("Green.TButton", background=[("active", "#27ae60")])

    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=10)
        frm.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # --- A: image ---
        file_frame = ttk.LabelFrame(frm, text="Step A: Upload Image (optional)")
        file_frame.grid(row=0, column=0, sticky="ew", pady=6)

        self.img_path_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.img_path_var, width=60).grid(
            row=0, column=0, padx=6, pady=6, sticky="ew"
        )
        ttk.Button(file_frame, text="Browse...", style="Blue.TButton", command=self.browse_image).grid(
            row=0, column=1, padx=6, pady=6
        )

        ttk.Button(file_frame, text="Run A: Detect Corners", style="Blue.TButton", command=self.run_A).grid(
            row=1, column=0, columnspan=2, padx=6, pady=6, sticky="ew"
        )

        file_frame.columnconfigure(0, weight=1)

        # --- preview ---
        preview_frame = ttk.LabelFrame(frm, text="Preview")
        preview_frame.grid(row=1, column=0, sticky="nsew", pady=6)
        frm.rowconfigure(1, weight=1)

        self.preview_label = ttk.Label(preview_frame)
        self.preview_label.pack(fill="both", expand=True)

        # --- params ---
        params_frame = ttk.LabelFrame(frm, text="Floor Parameters (Parametric)")
        params_frame.grid(row=2, column=0, sticky="ew", pady=6)

        # Shape selection (required by Node B)
        self.shape_id_var = tk.StringVar(value="rectangle")

        self.floor_len_var = tk.StringVar(value="6000")
        self.floor_wid_var = tk.StringVar(value="4000")
        self.floor_thk_var = tk.StringVar(value="200")

        self.template_path_var = tk.StringVar(value="")  # optional

        r = 0
        ttk.Label(params_frame, text="Shape:").grid(row=r, column=0, sticky="e", padx=6, pady=3)
        shape_combo = ttk.Combobox(params_frame, textvariable=self.shape_id_var, values=["rectangle", "square", "custom"], state="readonly", width=12)
        shape_combo.grid(row=r, column=1, sticky="w", padx=6)
        shape_combo.current(0)

        ttk.Label(params_frame, text="Floor Length (mm):").grid(row=r, column=2, sticky="e", padx=6, pady=3)
        ttk.Entry(params_frame, textvariable=self.floor_len_var, width=12).grid(row=r, column=3, sticky="w", padx=6)

        ttk.Label(params_frame, text="Floor Width (mm):").grid(row=r, column=4, sticky="e", padx=6, pady=3)
        ttk.Entry(params_frame, textvariable=self.floor_wid_var, width=12).grid(row=r, column=5, sticky="w", padx=6)

        r += 1
        ttk.Label(params_frame, text="Floor Thickness (mm):").grid(row=r, column=0, sticky="e", padx=6, pady=3)
        ttk.Entry(params_frame, textvariable=self.floor_thk_var, width=12).grid(row=r, column=1, sticky="w", padx=6)

        ttk.Label(params_frame, text="CATIA Template (optional):").grid(row=r, column=2, sticky="e", padx=6, pady=3)
        ttk.Entry(params_frame, textvariable=self.template_path_var, width=60).grid(row=r, column=3, columnspan=2, sticky="ew", padx=6)

        ttk.Button(params_frame, text="Browse Template...", style="Blue.TButton", command=self.browse_template).grid(
            row=r, column=5, padx=6, pady=3
        )

        r += 1
        ttk.Button(params_frame, text="Run Build: Update Floor in CATIA", style="Green.TButton", command=self.run_build).grid(
            row=r, column=0, columnspan=6, padx=6, pady=8, sticky="ew"
        )

        params_frame.columnconfigure(1, weight=1)
        params_frame.columnconfigure(2, weight=0)
        params_frame.columnconfigure(3, weight=0)
        params_frame.columnconfigure(4, weight=0)

        # --- log ---
        log_frame = ttk.LabelFrame(frm, text="Log")
        log_frame.grid(row=3, column=0, sticky="nsew", pady=6)
        frm.rowconfigure(3, weight=1)

        self.log_text = tk.Text(log_frame, height=10, bg="#000000", fg="#00ff88", insertbackground="#ffffff")
        self.log_text.pack(fill="both", expand=True)

    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        print(msg)

    def browse_image(self):
        filetypes = [("Images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select image", filetypes=filetypes)
        if path:
            self.img_path_var.set(path)
            self.state["image_path"] = path
            self.log(f"Selected image: {path}")

    def browse_template(self):
        filetypes = [("CATPart", "*.CATPart"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select CATIA template CATPart", filetypes=filetypes)
        if path:
            self.template_path_var.set(path)
            self.log(f"Template path: {path}")

    def run_A(self):
        if not self.img_path_var.get():
            messagebox.showwarning("No image", "Please select an image first.")
            return
        try:
            self.state["image_path"] = self.img_path_var.get()
            self.state = corner_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node A error"))

            ann = self.state.get("annotated_image_path")
            if ann and os.path.isfile(ann):
                self._show_preview(ann)

            self.log("Node A done (minimal corners).")

        except Exception as e:
            messagebox.showerror("Node A failed", str(e))
            self.log(f"Node A error: {e}")

    def _show_preview(self, path: str):
        img = Image.open(path)
        img.thumbnail((800, 450), Image.LANCZOS)
        self.image_tk = ImageTk.PhotoImage(img)
        self.preview_label.configure(image=self.image_tk)

    def run_build(self):
        try:
            # push GUI -> state
            self.state["ui_shape_id"] = self.shape_id_var.get()
            self.state["ui_floor_length_mm"] = self.floor_len_var.get()
            self.state["ui_floor_width_mm"] = self.floor_wid_var.get()
            self.state["ui_floor_thickness_mm"] = self.floor_thk_var.get()
            self.state["ui_catia_template_path"] = self.template_path_var.get()

            # Node B: parse
            self.state = user_input_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node B error"))

            # Node C optional (kept for future); won't break if no image
            if self.state.get("image_path"):
                self.state = scaling_node(self.state)

            # Node D: payload
            self.state = dependency_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node D error"))

            # Node E: CATIA
            self.state = catia_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node E error"))

            self.log("Build complete.")
            for line in self.state.get("catia_log", []):
                self.log(line)

            messagebox.showinfo("Done", f"Status: {self.state.get('status')}")

        except Exception as e:
            messagebox.showerror("Build failed", str(e))
            self.log(f"Build failed: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = FloorParametricApp(root)
    root.mainloop()
