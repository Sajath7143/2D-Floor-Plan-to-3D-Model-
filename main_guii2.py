import os
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

# IMPORT YOUR NODES HERE
# This assumes you have nodes/__init__.py that exposes corner_detection_node and catia_node
#from nodes import corner_detection_node, catia_node

from nodes import (
    corner_node,
    user_input_node,
    scaling_node,
    dependency_node,
    catia_node,
    
)


class FloorplanTo3DApp:
    def __init__(self, root):
        self.root = root
        self.root.title("2D Floor Plan → 3D Foundation & Walls")

        self.state = {}
        self.image_tk = None

        self._build_ui()

    # =====================================
    # UI SETUP
    # =====================================
    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        main = ttk.Frame(self.root, padding=10)
        main.grid(row=0, column=0, sticky="nsew")

        # ---------- Image + Node A ----------
        file_frame = ttk.LabelFrame(main, text="Step A: Image & Corner Detection")
        file_frame.grid(row=0, column=0, sticky="ew", pady=5)

        self.img_path_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.img_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(file_frame, text="Browse...", command=self.browse_image).grid(
            row=0, column=1, padx=5, pady=5
        )

        ttk.Button(
            file_frame,
            text="Run A: Detect Corners",
            command=self.run_A_corner_detection,
        ).grid(row=1, column=0, columnspan=2, padx=5, pady=5)

        # ---------- Preview ----------
        preview_frame = ttk.LabelFrame(main, text="Annotated Preview (Corners)")
        preview_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        main.rowconfigure(1, weight=1)

        self.preview_label = ttk.Label(preview_frame)
        self.preview_label.pack(fill="both", expand=True)

        # ---------- Parameters for scaling + foundation ----------
        params_frame = ttk.LabelFrame(
            main, text="Step B–C: Scaling & Foundation Parameters"
        )
        params_frame.grid(row=2, column=0, sticky="ew", pady=5)

        # Reference for scaling (two corners and real length)
        self.ref_shape_id_var = tk.StringVar(value="1")
        self.ref_corner1_var = tk.StringVar(value="1")
        self.ref_corner2_var = tk.StringVar(value="2")
        self.real_length_var = tk.StringVar(value="1000.0")  # mm

        row = 0
        ttk.Label(params_frame, text="Ref Shape ID:").grid(
            row=row, column=0, sticky="e", padx=5, pady=2
        )
        ttk.Entry(params_frame, textvariable=self.ref_shape_id_var, width=6).grid(
            row=row, column=1, sticky="w", padx=5
        )

        ttk.Label(params_frame, text="Corner 1 #:").grid(
            row=row, column=2, sticky="e", padx=5
        )
        ttk.Entry(params_frame, textvariable=self.ref_corner1_var, width=6).grid(
            row=row, column=3, sticky="w", padx=5
        )

        ttk.Label(params_frame, text="Corner 2 #:").grid(
            row=row, column=4, sticky="e", padx=5
        )
        ttk.Entry(params_frame, textvariable=self.ref_corner2_var, width=6).grid(
            row=row, column=5, sticky="w", padx=5
        )

        # Foundation parameters
        row += 1
        self.slab_thickness_var = tk.StringVar(value="300.0")  # mm
        self.wall_height_var = tk.StringVar(value="2800.0")    # mm
        self.window_width_var = tk.StringVar(value="400.0")    # mm
        self.window_height_var = tk.StringVar(value="300.0")   # mm

        ttk.Label(params_frame, text="Slab thickness (mm):").grid(
            row=row, column=0, sticky="e", padx=5, pady=2
        )
        ttk.Entry(params_frame, textvariable=self.slab_thickness_var, width=10).grid(
            row=row, column=1, sticky="w", padx=5
        )

        ttk.Label(params_frame, text="Wall height (mm):").grid(
            row=row, column=2, sticky="e", padx=5
        )
        ttk.Entry(params_frame, textvariable=self.wall_height_var, width=10).grid(
            row=row, column=3, sticky="w", padx=5
        )

        ttk.Label(params_frame, text="Window width (mm):").grid(
            row=row, column=4, sticky="e", padx=5
        )
        ttk.Entry(params_frame, textvariable=self.window_width_var, width=10).grid(
            row=row, column=5, sticky="w", padx=5
        )

        row += 1
        ttk.Label(params_frame, text="Real length between corners (mm):").grid(
            row=row, column=4, sticky="e", padx=5
        )
        ttk.Entry(params_frame, textvariable=self.real_length_var, width=10).grid(
            row=row, column=5, sticky="w", padx=5
        )

        row += 1
        ttk.Button(
            params_frame,
            text="Run B–C: Scale & Create Foundation + Walls in CATIA",
            command=self.run_BC_scale_and_catia,
        ).grid(row=row, column=0, columnspan=6, padx=5, pady=8)

        # ---------- Log ----------
        log_frame = ttk.LabelFrame(main, text="Log / Messages")
        log_frame.grid(row=3, column=0, sticky="nsew", pady=5)
        main.rowconfigure(3, weight=1)

        self.log_text = tk.Text(log_frame, height=8)
        self.log_text.pack(fill="both", expand=True)

    # =====================================
    # Helper methods
    # =====================================
    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        print(msg)

    def browse_image(self):
        filetypes = [("Images", "*.png;*.jpg;*.jpeg;*.bmp"), ("All files", "*.*")]
        path = filedialog.askopenfilename(
            title="Select floor plan image", filetypes=filetypes
        )
        if path:
            self.img_path_var.set(path)
            self.state["image_path"] = path
            self.log(f"Selected image: {path}")

    def show_preview_image(self, path: str):
        img = Image.open(path)
        img.thumbnail((800, 600), Image.LANCZOS)
        self.image_tk = ImageTk.PhotoImage(img)
        self.preview_label.configure(image=self.image_tk)

    # =====================================
    # Node A: Corner detection
    # =====================================
    def run_A_corner_detection(self):
        if not self.img_path_var.get():
            messagebox.showwarning("Missing image", "Please select an image first.")
            return

        try:
            self.state["image_path"] = self.img_path_var.get()
            self.state = corner_node(self.state)

            status = self.state.get("status", "")
            if status != "corners_detected":
                raise RuntimeError(self.state.get("error", "Unknown error in Node A"))

            shapes = self.state.get("shapes", [])
            total_corners = self.state.get("total_corners", 0)
            self.log(
                f"Node A done: {len(shapes)} shapes, {total_corners} total corners detected."
            )

            ann = self.state.get("annotated_image_path")
            if ann and os.path.isfile(ann):
                self.show_preview_image(ann)
            else:
                self.log("No annotated image found in state.")

        except Exception as e:
            messagebox.showerror("Node A failed", str(e))
            self.log(f"Error in Node A: {e}")

    # =====================================
    # Step B–C: Scaling + CATIA foundation
    # =====================================
    def run_BC_scale_and_catia(self):
        try:
            shapes_px = self.state.get("shapes")
            if not shapes_px:
                raise RuntimeError("No shapes found. Run Step A first.")

            # --- 1) Read scaling inputs from GUI ---
            ref_shape_id = int(self.ref_shape_id_var.get())
            c1_id = int(self.ref_corner1_var.get())
            c2_id = int(self.ref_corner2_var.get())
            real_len_mm = float(self.real_length_var.get())

            # --- 2) Find reference corners in pixel space ---
            ref_shape = None
            for s in shapes_px:
                if s.get("shape_id") == ref_shape_id:
                    ref_shape = s
                    break
            if ref_shape is None:
                raise RuntimeError(f"Shape {ref_shape_id} not found.")

            p1 = p2 = None
            for c in ref_shape["corners"]:
                if c["corner_number"] == c1_id:
                    p1 = c
                elif c["corner_number"] == c2_id:
                    p2 = c

            if p1 is None or p2 is None:
                raise RuntimeError("Reference corners not found in shape.")

            dx = p2["x"] - p1["x"]
            dy = p2["y"] - p1["y"]
            dist_px = math.sqrt(dx * dx + dy * dy)
            if dist_px <= 0:
                raise RuntimeError("Distance between reference corners is zero.")

            scale = real_len_mm / dist_px  # mm per pixel
            self.log(f"Computed scale: {scale:.6f} mm/px")

            # --- 3) Convert all shapes to mm ---
            shapes_mm = []
            for s in shapes_px:
                new_corners = []
                for c in s["corners"]:
                    new_corners.append(
                        {
                            "corner_number": c["corner_number"],
                            "x_mm": c["x"] * scale,
                            "y_mm": c["y"] * scale,
                        }
                    )
                shapes_mm.append({"shape_id": s["shape_id"], "corners": new_corners})

            self.state["scale_mm_per_px"] = scale
            self.state["shapes_mm"] = shapes_mm

            slab_t = float(self.slab_thickness_var.get())
            wall_h = float(self.wall_height_var.get())
            win_w = float(self.window_width_var.get())
            win_h = float(self.window_height_var.get())
            self.state["slab_thickness_mm"] = slab_t
            self.state["wall_height_mm"] = wall_h
            self.state["window_width_mm"] = win_w
            self.state["window_height_mm"] = win_h

            self.log(
                f"Scaling done. Slab thickness = {slab_t} mm, wall height = {wall_h} mm."
            )

            # --- 4) Run CATIA node for foundation + walls ---
            self.state = catia_node(self.state)

            status = self.state.get("status", "")
            if status not in ("execution_complete", "simulation_complete"):
                raise RuntimeError(self.state.get("error", "Node C error"))

            self.log(f"CATIA node finished with status: {status}")

            catia_log = self.state.get("catia_log", [])
            if catia_log:
                self.log("----- CATIA LOG START -----")
                for line in catia_log:
                    self.log(line)
                self.log("----- CATIA LOG END -----")

            messagebox.showinfo(
                "Done", f"Foundation + walls created. Status: {status}"
            )

        except Exception as e:
            messagebox.showerror("Step B–C failed", str(e))
            self.log(f"Error in B–C pipeline: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = FloorplanTo3DApp(root)
    root.mainloop()
