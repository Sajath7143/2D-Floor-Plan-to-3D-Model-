# main_gui_base_walls_single_image.py
"""
GUI for base box + walls, where:
- IMAGE 1: BASE (single box outline)
- IMAGE 2: ALL WALLS (all walls in one image)

Both images are processed through A-D, then combined and executed in CATIA.
Base executes first, walls follow.
"""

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


class BaseWallsSingleImageApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Base Box + Walls (Single Wall Image → CATIA)")

        # State for BASE and WALLS
        self.state_base = {}
        self.state_walls = {}
        
        self.base_processed = False
        self.walls_processed = False

        self.image_tk_base = None
        self.image_tk_walls = None

        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=10)
        frm.grid(row=0, column=0, sticky="nsew")

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # ===== BASE IMAGE SECTION =====
        base_frame = ttk.LabelFrame(frm, text="STEP 1: BASE BOX IMAGE (Foundation/Slab)")
        base_frame.grid(row=0, column=0, sticky="ew", pady=5)
        base_frame.columnconfigure(0, weight=1)

        self.base_path_var = tk.StringVar()
        ttk.Entry(base_frame, textvariable=self.base_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(base_frame, text="Browse...", command=lambda: self.browse_image("base")).grid(
            row=0, column=1, padx=5, pady=5
        )
        ttk.Button(base_frame, text="Run A: Detect Corners (BASE)", command=lambda: self.run_A("base")).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # Preview BASE
        base_preview_frame = ttk.LabelFrame(frm, text="Preview (BASE Image)")
        base_preview_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(1, weight=1)

        self.preview_label_base = ttk.Label(base_preview_frame)
        self.preview_label_base.pack(fill="both", expand=True)

        # ===== WALLS IMAGE SECTION =====
        walls_frame = ttk.LabelFrame(frm, text="STEP 2: WALLS IMAGE (All walls in one image)")
        walls_frame.grid(row=2, column=0, sticky="ew", pady=5)
        walls_frame.columnconfigure(0, weight=1)

        self.walls_path_var = tk.StringVar()
        ttk.Entry(walls_frame, textvariable=self.walls_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(walls_frame, text="Browse...", command=lambda: self.browse_image("walls")).grid(
            row=0, column=1, padx=5, pady=5
        )
        ttk.Button(walls_frame, text="Run A: Detect Corners (WALLS)", command=lambda: self.run_A("walls")).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # Preview WALLS
        walls_preview_frame = ttk.LabelFrame(frm, text="Preview (WALLS Image)")
        walls_preview_frame.grid(row=3, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(3, weight=1)

        self.preview_label_walls = ttk.Label(walls_preview_frame)
        self.preview_label_walls.pack(fill="both", expand=True)

        # ===== PARAMETERS SECTION =====
        params_frame = ttk.LabelFrame(frm, text="Parameters (Applied to Both Images)")
        params_frame.grid(row=4, column=0, sticky="ew", pady=5)

        for c in range(6):
            params_frame.columnconfigure(c, weight=1)

        # BASE params
        ttk.Label(params_frame, text="--- BASE SLAB PARAMETERS ---").grid(row=0, column=0, columnspan=6, sticky="w", padx=5, pady=(5, 10))

        self.base_shape_id_var = tk.StringVar(value="1")
        self.base_corner1_var = tk.StringVar(value="1")
        self.base_corner2_var = tk.StringVar(value="2")
        self.base_real_len_var = tk.StringVar(value="3000.0")
        self.base_real_wid_var = tk.StringVar(value="2000.0")
        self.base_pad_var = tk.StringVar(value="100.0")

        row = 1
        ttk.Label(params_frame, text="Ref Shape ID:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_shape_id_var, width=6).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 1 #:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_corner1_var, width=6).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 2 #:").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_corner2_var, width=6).grid(row=row, column=5, sticky="w", padx=5)

        # WALL params
        ttk.Label(params_frame, text="--- WALL PARAMETERS ---").grid(row=row + 1, column=0, columnspan=6, sticky="w", padx=5, pady=(10, 5))

        self.wall_h_var = tk.StringVar(value="2800.0")
        self.wall_t_var = tk.StringVar(value="200.0")
        self.window_w_var = tk.StringVar(value="400.0")
        self.window_h_var = tk.StringVar(value="300.0")

        row += 2
        ttk.Label(params_frame, text="Wall Height (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_h_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Wall Thickness (mm):").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_t_var, width=12).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Window Width (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_w_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        row += 1
        ttk.Label(params_frame, text="Window Height (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_h_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        # CATIA/Library params
        self.wall_lib_var = tk.StringVar(value=r"\\filur03.it.liu.se\students\sajsa592\Downloads\67\WallLibrary.CATPart")
        self.wall_pc_var = tk.StringVar(value="PC_WALL")

        row += 1
        ttk.Label(params_frame, text="PC Name:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_pc_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="WallLibrary.CATPart:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_lib_var, width=40).grid(row=row, column=3, columnspan=2, sticky="ew", padx=5)
        ttk.Button(params_frame, text="Browse...", command=self.browse_wall_library).grid(row=row, column=5, padx=5, pady=2)

        # ===== EXECUTION SECTION =====
        exec_frame = ttk.LabelFrame(frm, text="Execution Control (BASE → WALLS → CATIA)")
        exec_frame.grid(row=5, column=0, sticky="ew", pady=5)

        for c in range(3):
            exec_frame.columnconfigure(c, weight=1)

        ttk.Button(
            exec_frame,
            text="Process BASE Image (A–D)",
            command=self.process_base,
        ).grid(row=0, column=0, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Process WALLS Image (A–D)",
            command=self.process_walls,
        ).grid(row=0, column=1, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Execute: BASE + WALLS in CATIA",
            command=self.execute_combined,
        ).grid(row=0, column=2, padx=5, pady=6, sticky="ew")

        # ===== LOG SECTION =====
        log_frame = ttk.LabelFrame(frm, text="Log / Output")
        log_frame.grid(row=6, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(6, weight=1)

        self.log_text = tk.Text(log_frame, height=12)
        self.log_text.pack(fill="both", expand=True)

    # ---------- Helpers ----------
    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        print(msg)

    def browse_image(self, img_type: str):
        filetypes = [("Images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")]
        path = filedialog.askopenfilename(
            title=f"Select {img_type.upper()} image",
            filetypes=filetypes
        )
        if path:
            if img_type == "base":
                self.base_path_var.set(path)
                self.log(f"[BASE] Selected: {path}")
            else:
                self.walls_path_var.set(path)
                self.log(f"[WALLS] Selected: {path}")

    def browse_wall_library(self):
        filetypes = [("CATIA Part", "*.CATPart"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select WallLibrary.CATPart", filetypes=filetypes)
        if path:
            self.wall_lib_var.set(path)
            self.log(f"Selected wall library: {path}")

    def run_A(self, img_type: str):
        """Detect corners for BASE or WALLS image."""
        if img_type == "base":
            path = self.base_path_var.get()
            if not path:
                messagebox.showwarning("No image", "Please select BASE image first.")
                return
            state = self.state_base
            label = "[BASE]"
        else:
            path = self.walls_path_var.get()
            if not path:
                messagebox.showwarning("No image", "Please select WALLS image first.")
                return
            state = self.state_walls
            label = "[WALLS]"

        try:
            state["image_path"] = path
            state = corner_node(state)

            if state.get("status") != "corners_detected":
                raise RuntimeError(state.get("error", "Unknown error in Node A"))

            shapes = state.get('shapes_px', [])
            total_corners = state.get('total_corners', 0)
            
            self.log(
                f"{label} Node A done: {len(shapes)} shapes, "
                f"{total_corners} corners."
            )
            
            # Detailed diagnostic logging
            for idx, shape in enumerate(shapes):
                corners = shape.get("corners_px", [])
                self.log(f"{label}   Shape {idx+1}: {len(corners)} corners")

            annotated = state.get("annotated_image_path")
            if annotated and os.path.isfile(annotated):
                if img_type == "base":
                    self.state_base = state
                    self.show_preview_image(annotated, "base")
                else:
                    self.state_walls = state
                    self.show_preview_image(annotated, "walls")
            else:
                self.log(f"{label} No annotated image to preview.")

        except Exception as e:
            messagebox.showerror(f"Node A failed ({img_type.upper()})", str(e))
            self.log(f"{label} Error in Node A: {e}")

    def show_preview_image(self, path: str, img_type: str):
        img = Image.open(path)
        max_size = (600, 300)
        img.thumbnail(max_size, Image.LANCZOS)
        image_tk = ImageTk.PhotoImage(img)

        if img_type == "base":
            self.image_tk_base = image_tk
            self.preview_label_base.configure(image=self.image_tk_base)
        else:
            self.image_tk_walls = image_tk
            self.preview_label_walls.configure(image=self.image_tk_walls)

    def process_base(self):
        """Process BASE through A–D pipeline (without Node E to avoid wall validation)."""
        if not self.state_base.get("image_path"):
            messagebox.showwarning("Not ready", "Please run Node A on BASE image first.")
            return

        try:
            state = self.state_base
            
            # **IMPORTANT**: Filter shapes to only keep 4-corner shapes for scaling
            shapes = state.get("shapes_px", [])
            valid_shapes = [s for s in shapes if len(s.get("corners_px", [])) == 4]
            
            if not valid_shapes:
                raise RuntimeError(
                    f"No 4-corner shapes detected! Found: {[len(s.get('corners_px', [])) for s in shapes]}. "
                    f"Make sure your base image contains a rectangle with 4 distinct corners."
                )
            
            # Use only the valid 4-corner shapes
            state["shapes_px"] = valid_shapes
            self.log(f"[BASE] Filtered to {len(valid_shapes)} valid 4-corner shapes (skipped {len(shapes) - len(valid_shapes)} invalid shapes)")
            
            # For BASE only processing, use minimal wall params to pass validation
            # (walls won't actually be created, just used for padding the slab)
            state["ui_shape_id"] = self.base_shape_id_var.get()
            state["ui_corner1"] = self.base_corner1_var.get()
            state["ui_corner2"] = self.base_corner2_var.get()
            state["ui_real_length_mm"] = self.base_real_len_var.get()
            state["ui_real_width_mm"] = self.base_real_wid_var.get()
            state["ui_pad_length_mm"] = self.base_pad_var.get()
            
            # Set minimal wall params to satisfy Node B validation (they won't be used)
            state["wall_height_mm"] = "100.0"  # Minimal valid height
            state["wall_thickness_mm"] = "10.0"  # Minimal valid thickness
            state["window_width_mm"] = "100.0"
            state["window_height_mm"] = "100.0"
            state["wall_library_path"] = self.wall_lib_var.get()
            state["wall_pc_name"] = self.wall_pc_var.get()
            state["user_instruction_text"] = ""
            state["is_base_only"] = True

            self.log("[BASE] Starting A–D pipeline (BASE slab only)...")

            # B: user input
            state = user_input_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node B error"))
            self.log("[BASE] Node B done: user input parsed.")

            # C: scaling
            state = scaling_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node C error"))
            if "scale_mm_per_px" in state:
                self.log(f"[BASE] Node C done: scale = {state.get('scale_mm_per_px', 0):.6f} mm/px.")
            else:
                sx = state.get("scale_sx_mm_per_px", 0)
                sy = state.get("scale_sy_mm_per_px", 0)
                self.log(f"[BASE] Node C done: sx = {sx:.6f} mm/px, sy = {sy:.6f} mm/px.")

            # D: dependency
            state = dependency_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node D error"))
            self.log("[BASE] Node D done: payload ready.")

            self.state_base = state
            self.base_processed = True

            messagebox.showinfo("BASE ready", "Base processed A–D. Ready for final CATIA execution!")

        except Exception as e:
            messagebox.showerror("BASE processing failed", str(e))
            self.log(f"[BASE] Error: {e}")

    def process_walls(self):
        """Process WALLS through A–D pipeline."""
        if not self.state_walls.get("image_path"):
            messagebox.showwarning("Not ready", "Please run Node A on WALLS image first.")
            return

        try:
            state = self.state_walls
            
            # **IMPORTANT**: Filter shapes to only keep 4-corner shapes for scaling
            shapes = state.get("shapes_px", [])
            valid_shapes = [s for s in shapes if len(s.get("corners_px", [])) == 4]
            
            if not valid_shapes:
                raise RuntimeError(
                    f"No 4-corner shapes detected! Found: {[len(s.get('corners_px', [])) for s in shapes]}. "
                    f"Make sure your wall image contains rectangles with 4 distinct corners."
                )
            
            # Use only the valid 4-corner shapes
            state["shapes_px"] = valid_shapes
            self.log(f"[WALLS] Filtered to {len(valid_shapes)} valid 4-corner shapes (skipped {len(shapes) - len(valid_shapes)} invalid shapes)")
            
            # WALLS: Use actual wall parameters
            state["ui_shape_id"] = self.base_shape_id_var.get()
            state["ui_corner1"] = self.base_corner1_var.get()
            state["ui_corner2"] = self.base_corner2_var.get()
            state["ui_real_length_mm"] = self.base_real_len_var.get()
            state["ui_real_width_mm"] = self.base_real_wid_var.get()
            state["ui_pad_length_mm"] = "20.0"  # Minimal pad for walls
            state["wall_height_mm"] = self.wall_h_var.get()
            state["wall_thickness_mm"] = self.wall_t_var.get()
            state["window_width_mm"] = self.window_w_var.get()
            state["window_height_mm"] = self.window_h_var.get()
            state["wall_library_path"] = self.wall_lib_var.get()
            state["wall_pc_name"] = self.wall_pc_var.get()
            state["user_instruction_text"] = ""
            state["is_base_only"] = False

            self.log("[WALLS] Starting A–D pipeline...")

            # B: user input
            state = user_input_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node B error"))
            self.log("[WALLS] Node B done: user input parsed.")

            # C: scaling
            state = scaling_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node C error"))
            if "scale_mm_per_px" in state:
                self.log(f"[WALLS] Node C done: scale = {state.get('scale_mm_per_px', 0):.6f} mm/px.")
            else:
                sx = state.get("scale_sx_mm_per_px", 0)
                sy = state.get("scale_sy_mm_per_px", 0)
                self.log(f"[WALLS] Node C done: sx = {sx:.6f} mm/px, sy = {sy:.6f} mm/px.")

            # D: dependency
            state = dependency_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node D error"))
            self.log("[WALLS] Node D done: payload ready.")

            self.state_walls = state
            self.walls_processed = True

            messagebox.showinfo("WALLS ready", "Walls processed A–D. Ready for final CATIA execution!")

        except Exception as e:
            messagebox.showerror("WALLS processing failed", str(e))
            self.log(f"[WALLS] Error: {e}")

    def execute_combined(self):
        """Combine BASE + WALLS payloads and execute CATIA (Node E)."""
        if not self.base_processed or not self.walls_processed:
            messagebox.showwarning(
                "Not ready",
                "Both BASE and WALLS must be processed first.\n"
                "Click 'Process BASE Image' and 'Process WALLS Image'."
            )
            return

        try:
            self.log("=" * 70)
            self.log("COMBINING BASE + WALLS FOR SINGLE CATIA EXECUTION...")
            self.log("=" * 70)

            # Merge payloads: base + walls
            combined_state = self.state_base.copy()

            # Get BASE shapes
            base_shapes = combined_state.get("shapes_mm", [])
            walls_shapes = self.state_walls.get("shapes_mm", [])

            # Adjust wall shape IDs to avoid conflicts
            max_id = max([s.get("shape_id", 0) for s in base_shapes], default=0)
            for shape in walls_shapes:
                shape["shape_id"] = int(shape.get("shape_id", 0)) + max_id

            # Combine all shapes
            combined_state["shapes_mm"] = base_shapes + walls_shapes

            self.log(f"Merged: {len(base_shapes)} base shapes + {len(walls_shapes)} wall shapes = {len(combined_state['shapes_mm'])} total")

            # Use wall parameters for final CATIA execution
            combined_state["wall_height_mm"] = self.wall_h_var.get()
            combined_state["wall_thickness_mm"] = self.wall_t_var.get()
            combined_state["window_width_mm"] = self.window_w_var.get()
            combined_state["window_height_mm"] = self.window_h_var.get()

            # Execute CATIA E with combined payload
            self.log("Executing CATIA Node E with merged geometry...")
            combined_state = catia_node(combined_state)

            if combined_state.get("status") == "error":
                raise RuntimeError(combined_state.get("error", "Node E error"))

            self.log(f"✓ CATIA execution complete! Status = {combined_state.get('status')}")

            log_lines = combined_state.get("catia_log", [])
            if log_lines:
                self.log("----- CATIA LOG START -----")
                for line in log_lines:
                    self.log(line)
                self.log("----- CATIA LOG END -----")

            messagebox.showinfo(
                "Success!",
                f"BASE box + WALLS combined and executed in single CATIA file!\nStatus: {combined_state.get('status')}"
            )

        except Exception as e:
            messagebox.showerror("Execution failed", str(e))
            self.log(f"Error during execution: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = BaseWallsSingleImageApp(root)
    root.mainloop()
