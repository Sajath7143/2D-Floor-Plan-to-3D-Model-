# main_gui.py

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


class CornerToCatiaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("2D → 3D (Nodes A–E: Corner → CATIA)")

        self.state = {}
        self.image_tk = None

        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=10)
        frm.grid(row=0, column=0, sticky="nsew")

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # --- image selection + Node A ---
        file_frame = ttk.LabelFrame(frm, text="Step A: Image & Corners")
        file_frame.grid(row=0, column=0, sticky="ew", pady=5)
        file_frame.columnconfigure(0, weight=1)

        self.img_path_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.img_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(file_frame, text="Browse...", command=self.browse_image).grid(
            row=0, column=1, padx=5, pady=5
        )

        ttk.Button(file_frame, text="Run A: Detect Corners", command=self.run_A).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # --- preview ---
        preview_frame = ttk.LabelFrame(frm, text="Annotated Preview (A)")
        preview_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(1, weight=1)

        self.preview_label = ttk.Label(preview_frame)
        self.preview_label.pack(fill="both", expand=True)

        # --- B–E params ---
        params_frame = ttk.LabelFrame(frm, text="Steps B–E: Parameters / Execute")
        params_frame.grid(row=2, column=0, sticky="ew", pady=5)

        for c in range(6):
            params_frame.columnconfigure(c, weight=1)

        # user input vars
        self.shape_id_var = tk.StringVar(value="1")
        self.corner1_var = tk.StringVar(value="1")
        self.corner2_var = tk.StringVar(value="2")

        self.real_len_var = tk.StringVar(value="1000.0")
        self.real_wid_var = tk.StringVar(value="1000.0")
        self.pad_len_var = tk.StringVar(value="20.0")

        # NEW wall vars
        self.wall_h_var = tk.StringVar(value="2800.0")
        self.wall_t_var = tk.StringVar(value="200.0")

        # NEW window vars
        self.window_w_var = tk.StringVar(value="400.0")
        self.window_h_var = tk.StringVar(value="300.0")

        # NEW library vars
        self.wall_lib_var = tk.StringVar(value=r"\\filur03.it.liu.se\students\sajsa592\Downloads\67\WallLibrary.CATPart")
        self.wall_pc_var = tk.StringVar(value="PC_WALL")

        self.instr_var = tk.StringVar(value="(optional)")

        # Row 0: ref shape + corners
        row = 0
        ttk.Label(params_frame, text="Ref Shape ID:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.shape_id_var, width=6).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 1 #:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.corner1_var, width=6).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 2 #:").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.corner2_var, width=6).grid(row=row, column=5, sticky="w", padx=5)

        # Row 1: length / width / pad
        row += 1
        ttk.Label(params_frame, text="Real Length (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.real_len_var, width=10).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Real Width (mm):").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.real_wid_var, width=10).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Slab Pad (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.pad_len_var, width=10).grid(row=row, column=5, sticky="w", padx=5)

        # Row 2: wall height / thickness (NEW: full width for wall adjustments)
        row += 1
        ttk.Label(params_frame, text="Wall Height (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_h_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Wall Thickness (mm):").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_t_var, width=12).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Window Width (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_w_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        row += 1
        ttk.Label(params_frame, text="Window Height (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_h_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        # Row 3: PC Name + wall library path
        row += 1
        ttk.Label(params_frame, text="PC Name:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_pc_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="WallLibrary.CATPart:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_lib_var, width=40).grid(row=row, column=3, columnspan=2, sticky="ew", padx=5)
        ttk.Button(params_frame, text="Browse...", command=self.browse_wall_library).grid(row=row, column=5, padx=5, pady=2)

        # Row 4: run button
        row += 1
        ttk.Button(
            params_frame,
            text="Run B–E: Scale + CATIA (Slab + Walls)",
            command=self.run_B_to_E,
        ).grid(row=row, column=0, columnspan=6, padx=5, pady=6, sticky="ew")

        # Row 5: optional instruction (kept for future LLM)
        row += 1
        ttk.Label(params_frame, text="LLM instruction:").grid(row=row, column=0, sticky="ne", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.instr_var, width=80).grid(row=row, column=1, columnspan=5, sticky="ew", padx=5, pady=2)

        # --- log/output ---
        log_frame = ttk.LabelFrame(frm, text="Log / Output")
        log_frame.grid(row=3, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(3, weight=1)

        self.log_text = tk.Text(log_frame, height=10)
        self.log_text.pack(fill="both", expand=True)

    # ---------- helpers ----------
    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        print(msg)

    def browse_image(self):
        filetypes = [("Images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select 2D drawing", filetypes=filetypes)
        if path:
            self.img_path_var.set(path)
            self.state["image_path"] = path
            self.log(f"Selected image: {path}")

    def browse_wall_library(self):
        filetypes = [("CATIA Part", "*.CATPart"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select WallLibrary.CATPart", filetypes=filetypes)
        if path:
            self.wall_lib_var.set(path)
            self.log(f"Selected wall library: {path}")

    def run_A(self):
        if not self.img_path_var.get():
            messagebox.showwarning("No image", "Please select an image first.")
            return

        try:
            self.state["image_path"] = self.img_path_var.get()
            self.state = corner_node(self.state)

            if self.state.get("status") != "corners_detected":
                raise RuntimeError(self.state.get("error", "Unknown error in Node A"))

            self.log(
                f"Node A done: {len(self.state.get('shapes_px', []))} shapes, "
                f"{self.state.get('total_corners', 0)} corners."
            )

            annotated = self.state.get("annotated_image_path")
            if annotated and os.path.isfile(annotated):
                self.show_preview_image(annotated)
            else:
                self.log("No annotated image to preview.")

        except Exception as e:
            messagebox.showerror("Node A failed", str(e))
            self.log(f"Error in Node A: {e}")

    def show_preview_image(self, path: str):
        img = Image.open(path)
        max_size = (600, 400)
        img.thumbnail(max_size, Image.LANCZOS)
        self.image_tk = ImageTk.PhotoImage(img)
        self.preview_label.configure(image=self.image_tk)

    def run_B_to_E(self):
        # push GUI values into state (strings)
        self.state["ui_shape_id"] = self.shape_id_var.get()
        self.state["ui_corner1"] = self.corner1_var.get()
        self.state["ui_corner2"] = self.corner2_var.get()

        self.state["ui_real_length_mm"] = self.real_len_var.get()
        self.state["ui_real_width_mm"] = self.real_wid_var.get()
        self.state["ui_pad_length_mm"] = self.pad_len_var.get()

        # NEW: walls
        self.state["wall_height_mm"] = self.wall_h_var.get()
        self.state["wall_thickness_mm"] = self.wall_t_var.get()
        self.state["wall_library_path"] = self.wall_lib_var.get()
        self.state["wall_pc_name"] = self.wall_pc_var.get()

        # windows
        self.state["window_width_mm"] = self.window_w_var.get()
        self.state["window_height_mm"] = self.window_h_var.get()

        self.state["user_instruction_text"] = self.instr_var.get()

        # DEBUG: log wall library path
        self.log(f"DEBUG: ui_wall_library_path = '{self.state.get('ui_wall_library_path')}'")

        try:
            # B: parse user input
            self.state = user_input_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node B error"))
            self.log("Node B done: user input parsed.")

            # C: scaling
            self.state = scaling_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node C error"))

            if "scale_mm_per_px" in self.state:
                self.log(f"Node C done: scale = {self.state.get('scale_mm_per_px', 0):.6f} mm/px.")
            else:
                sx = self.state.get("scale_sx_mm_per_px", 0)
                sy = self.state.get("scale_sy_mm_per_px", 0)
                self.log(f"Node C done: sx = {sx:.6f} mm/px, sy = {sy:.6f} mm/px.")

            # D: dependency
            self.state = dependency_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node D error"))
            self.log("Node D done: payload ready.")

            # E: CATIA
            self.state = catia_node(self.state)
            if self.state.get("status") == "error":
                raise RuntimeError(self.state.get("error", "Node E error"))

            self.log(f"Node E done. Status = {self.state.get('status')}")

            # log
            log_lines = self.state.get("catia_log", [])
            if log_lines:
                self.log("----- CATIA LOG START -----")
                for line in log_lines:
                    self.log(line)
                self.log("----- CATIA LOG END -----")

            messagebox.showinfo("Pipeline complete", f"Status: {self.state.get('status')}")

        except Exception as e:
            messagebox.showerror("Pipeline failed", str(e))
            self.log(f"Error in pipeline: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = CornerToCatiaApp(root)
    root.mainloop()
