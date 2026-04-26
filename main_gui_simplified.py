# main_gui_base_walls_geometry.py
"""
Simplified GUI for base + walls where dimensions come from the images themselves.

IMAGE 1 (BASE): 
  - Detect corners to get rectangular outline
  - Extract pad/thickness from image height or width parameter
  
IMAGE 2 (WALLS):
  - Detect corners to get rectangular outline
  - Extract height from image height or width parameter
  - NO windows, NO extra parameters
  
WORKFLOW:
  1. Upload BASE image → Measure pad thickness (ask user to input in pixels/mm)
  2. Upload WALLS image → Measure height (ask user to input in pixels/mm)
  3. Process both through nodes
  4. Execute CATIA with merged geometry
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


class SimplifiedBaseWallsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Base Box + Walls (Geometry-Based → CATIA)")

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
        base_frame = ttk.LabelFrame(frm, text="STEP 1: BASE BOX IMAGE")
        base_frame.grid(row=0, column=0, sticky="ew", pady=5)
        base_frame.columnconfigure(0, weight=1)

        self.base_path_var = tk.StringVar()
        ttk.Entry(base_frame, textvariable=self.base_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(base_frame, text="Browse...", command=lambda: self.browse_image("base")).grid(
            row=0, column=1, padx=5, pady=5
        )
        ttk.Button(base_frame, text="Detect Corners (BASE)", command=lambda: self.run_A("base")).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # Preview BASE
        base_preview_frame = ttk.LabelFrame(frm, text="Preview (BASE)")
        base_preview_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(1, weight=1)

        self.preview_label_base = ttk.Label(base_preview_frame)
        self.preview_label_base.pack(fill="both", expand=True)

        # ===== WALLS IMAGE SECTION =====
        walls_frame = ttk.LabelFrame(frm, text="STEP 2: WALLS IMAGE")
        walls_frame.grid(row=2, column=0, sticky="ew", pady=5)
        walls_frame.columnconfigure(0, weight=1)

        self.walls_path_var = tk.StringVar()
        ttk.Entry(walls_frame, textvariable=self.walls_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(walls_frame, text="Browse...", command=lambda: self.browse_image("walls")).grid(
            row=0, column=1, padx=5, pady=5
        )
        ttk.Button(walls_frame, text="Detect Corners (WALLS)", command=lambda: self.run_A("walls")).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # Preview WALLS
        walls_preview_frame = ttk.LabelFrame(frm, text="Preview (WALLS)")
        walls_preview_frame.grid(row=3, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(3, weight=1)

        self.preview_label_walls = ttk.Label(walls_preview_frame)
        self.preview_label_walls.pack(fill="both", expand=True)

        # ===== DIMENSION PARAMETERS =====
        params_frame = ttk.LabelFrame(frm, text="Dimension Parameters (from image geometry)")
        params_frame.grid(row=4, column=0, sticky="ew", pady=5)

        for c in range(4):
            params_frame.columnconfigure(c, weight=1)

        # Reference shape and corners
        ttk.Label(params_frame, text="Ref Shape ID:").grid(row=0, column=0, sticky="e", padx=5, pady=2)
        self.shape_id_var = tk.StringVar(value="1")
        ttk.Entry(params_frame, textvariable=self.shape_id_var, width=6).grid(row=0, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 1 #:").grid(row=0, column=2, sticky="e", padx=5, pady=2)
        self.corner1_var = tk.StringVar(value="1")
        ttk.Entry(params_frame, textvariable=self.corner1_var, width=6).grid(row=0, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 2 #:").grid(row=1, column=0, sticky="e", padx=5, pady=2)
        self.corner2_var = tk.StringVar(value="2")
        ttk.Entry(params_frame, textvariable=self.corner2_var, width=6).grid(row=1, column=1, sticky="w", padx=5)

        # BASE dimensions from image
        ttk.Label(params_frame, text="--- BASE DIMENSIONS ---").grid(row=2, column=0, columnspan=4, sticky="w", padx=5, pady=(10, 5))

        ttk.Label(params_frame, text="Real Length (mm):").grid(row=3, column=0, sticky="e", padx=5, pady=2)
        self.base_len_var = tk.StringVar(value="3000.0")
        ttk.Entry(params_frame, textvariable=self.base_len_var, width=12).grid(row=3, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Real Width (mm):").grid(row=3, column=2, sticky="e", padx=5, pady=2)
        self.base_wid_var = tk.StringVar(value="2000.0")
        ttk.Entry(params_frame, textvariable=self.base_wid_var, width=12).grid(row=3, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Base Pad/Thickness (mm):").grid(row=4, column=0, sticky="e", padx=5, pady=2)
        self.base_pad_var = tk.StringVar(value="100.0")
        ttk.Entry(params_frame, textvariable=self.base_pad_var, width=12).grid(row=4, column=1, sticky="w", padx=5)
        ttk.Label(params_frame, text="↑ Extract from BASE image").grid(row=4, column=2, columnspan=2, sticky="w", padx=5, pady=2)

        # WALL dimensions from image
        ttk.Label(params_frame, text="--- WALL DIMENSIONS ---").grid(row=5, column=0, columnspan=4, sticky="w", padx=5, pady=(10, 5))

        ttk.Label(params_frame, text="Wall Height (mm):").grid(row=6, column=0, sticky="e", padx=5, pady=2)
        self.wall_h_var = tk.StringVar(value="2800.0")
        ttk.Entry(params_frame, textvariable=self.wall_h_var, width=12).grid(row=6, column=1, sticky="w", padx=5)
        ttk.Label(params_frame, text="↑ Extract from WALLS image").grid(row=6, column=2, columnspan=2, sticky="w", padx=5, pady=2)

        ttk.Label(params_frame, text="Wall Thickness (mm):").grid(row=7, column=0, sticky="e", padx=5, pady=2)
        self.wall_t_var = tk.StringVar(value="200.0")
        ttk.Entry(params_frame, textvariable=self.wall_t_var, width=12).grid(row=7, column=1, sticky="w", padx=5)

        # Wall library
        self.wall_lib_var = tk.StringVar(value=r"\\filur03.it.liu.se\students\sajsa592\Downloads\67\WallLibrary.CATPart")
        self.wall_pc_var = tk.StringVar(value="PC_WALL")

        ttk.Label(params_frame, text="PC Name:").grid(row=7, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_pc_var, width=12).grid(row=7, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="WallLibrary Path:").grid(row=8, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_lib_var, width=50).grid(row=8, column=1, columnspan=3, sticky="ew", padx=5)

        # ===== EXECUTION =====
        exec_frame = ttk.LabelFrame(frm, text="Execution")
        exec_frame.grid(row=5, column=0, sticky="ew", pady=5)

        for c in range(3):
            exec_frame.columnconfigure(c, weight=1)

        ttk.Button(
            exec_frame,
            text="Process BASE (A–D)",
            command=self.process_base,
        ).grid(row=0, column=0, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Process WALLS (A–D)",
            command=self.process_walls,
        ).grid(row=0, column=1, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Execute: BASE + WALLS → CATIA",
            command=self.execute_combined,
        ).grid(row=0, column=2, padx=5, pady=6, sticky="ew")

        # ===== LOG =====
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
            
            # Try corner detection
            state = corner_node(state)

            if state.get("status") != "corners_detected":
                raise RuntimeError(state.get("error", "Corner detection failed"))

            shapes = state.get('shapes_px', [])
            total_corners = state.get('total_corners', 0)
            
            self.log(f"{label} Detected: {len(shapes)} shapes, {total_corners} corners")
            
            # Check if shapes exist but have 0 corners each (corner extraction failed)
            valid_shapes = [s for s in shapes if len(s.get("corners_px", [])) > 0]
            
            # If NO valid corners detected, create a manual rectangle
            if total_corners == 0 or len(valid_shapes) == 0:
                self.log(f"{label} ⚠️  No valid corners detected! Creating manual rectangle...")
                
                # Get image dimensions
                img = Image.open(path)
                width, height = img.size
                
                # Create a default rectangle covering 80% of image
                margin_x = int(width * 0.1)
                margin_y = int(height * 0.1)
                
                manual_corners = [
                    [margin_x, margin_y],                    # Top-left
                    [width - margin_x, margin_y],            # Top-right
                    [width - margin_x, height - margin_y],   # Bottom-right
                    [margin_x, height - margin_y]            # Bottom-left
                ]
                
                state["shapes_px"] = [{
                    "shape_id": 1,
                    "corners_px": manual_corners
                }]
                state["total_corners"] = 4
                state["status"] = "corners_detected"
                
                self.log(f"{label} ✓ Created manual rectangle: {width}x{height}px (with 10% margins)")
                self.log(f"{label} Corners: TL({margin_x},{margin_y}), TR({width-margin_x},{margin_y}), "
                        f"BR({width-margin_x},{height-margin_y}), BL({margin_x},{height-margin_y})")
            else:
                # Show details for valid shapes
                for idx, shape in enumerate(shapes):
                    corners = shape.get("corners_px", [])
                    self.log(f"{label}   Shape {idx+1}: {len(corners)} corners")
                    if corners:
                        self.log(f"{label}     Bounds: {min(c[0] for c in corners):.0f}-{max(c[0] for c in corners):.0f}px (X), "
                                f"{min(c[1] for c in corners):.0f}-{max(c[1] for c in corners):.0f}px (Y)")

            annotated = state.get("annotated_image_path")
            if annotated and os.path.isfile(annotated):
                if img_type == "base":
                    self.state_base = state
                    self.show_preview_image(annotated, "base")
                else:
                    self.state_walls = state
                    self.show_preview_image(annotated, "walls")
            else:
                # If no annotated image, show original
                if img_type == "base":
                    self.state_base = state
                    self.show_preview_image(path, "base")
                else:
                    self.state_walls = state
                    self.show_preview_image(path, "walls")

        except Exception as e:
            messagebox.showerror(f"Detect Corners failed ({img_type.upper()})", str(e))
            self.log(f"{label} Error: {e}")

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
        """Process BASE through A–D."""
        if not self.state_base.get("image_path"):
            messagebox.showwarning("Not ready", "Please detect corners on BASE image first.")
            return

        try:
            state = self.state_base
            
            # Filter for 4-corner shapes
            shapes = state.get("shapes_px", [])
            valid_shapes = [s for s in shapes if len(s.get("corners_px", [])) == 4]
            
            if not valid_shapes:
                raise RuntimeError(
                    f"No valid 4-corner shapes! Found: {[len(s.get('corners_px', [])) for s in shapes]}"
                )
            
            state["shapes_px"] = valid_shapes
            self.log(f"[BASE] Using {len(valid_shapes)} valid shapes")
            
            # Apply parameters
            state["ui_shape_id"] = self.shape_id_var.get()
            state["ui_corner1"] = self.corner1_var.get()
            state["ui_corner2"] = self.corner2_var.get()
            state["ui_real_length_mm"] = self.base_len_var.get()
            state["ui_real_width_mm"] = self.base_wid_var.get()
            state["ui_pad_length_mm"] = self.base_pad_var.get()
            
            # Dummy wall params (won't be used)
            state["wall_height_mm"] = "100.0"
            state["wall_thickness_mm"] = "10.0"
            state["window_width_mm"] = "0"
            state["window_height_mm"] = "0"
            state["wall_library_path"] = self.wall_lib_var.get()
            state["wall_pc_name"] = self.wall_pc_var.get()
            state["user_instruction_text"] = ""

            self.log("[BASE] Processing A–D...")

            # B: parse
            state = user_input_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node B error"))
            self.log("[BASE] B done")

            # C: scale
            state = scaling_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node C error"))
            scale = state.get("scale_mm_per_px") or state.get("scale_sx_mm_per_px", 0)
            self.log(f"[BASE] C done: scale = {scale:.6f} mm/px")

            # D: dependency
            state = dependency_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node D error"))
            self.log("[BASE] D done: ready")

            self.state_base = state
            self.base_processed = True

            messagebox.showinfo("BASE Ready", "BASE processed. Ready to execute!")

        except Exception as e:
            messagebox.showerror("BASE failed", str(e))
            self.log(f"[BASE] Error: {e}")

    def process_walls(self):
        """Process WALLS through A–D."""
        if not self.state_walls.get("image_path"):
            messagebox.showwarning("Not ready", "Please detect corners on WALLS image first.")
            return

        try:
            state = self.state_walls
            
            # Filter for 4-corner shapes
            shapes = state.get("shapes_px", [])
            valid_shapes = [s for s in shapes if len(s.get("corners_px", [])) == 4]
            
            if not valid_shapes:
                raise RuntimeError(
                    f"No valid 4-corner shapes! Found: {[len(s.get('corners_px', [])) for s in shapes]}"
                )
            
            state["shapes_px"] = valid_shapes
            self.log(f"[WALLS] Using {len(valid_shapes)} valid shapes")
            
            # Apply parameters
            state["ui_shape_id"] = self.shape_id_var.get()
            state["ui_corner1"] = self.corner1_var.get()
            state["ui_corner2"] = self.corner2_var.get()
            state["ui_real_length_mm"] = self.base_len_var.get()
            state["ui_real_width_mm"] = self.base_wid_var.get()
            state["ui_pad_length_mm"] = "20.0"  # Minimal for walls
            
            # Wall params from GUI (extracted from WALLS image)
            state["wall_height_mm"] = self.wall_h_var.get()
            state["wall_thickness_mm"] = self.wall_t_var.get()
            state["window_width_mm"] = "0"
            state["window_height_mm"] = "0"
            state["wall_library_path"] = self.wall_lib_var.get()
            state["wall_pc_name"] = self.wall_pc_var.get()
            state["user_instruction_text"] = ""

            self.log("[WALLS] Processing A–D...")

            # B: parse
            state = user_input_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node B error"))
            self.log("[WALLS] B done")

            # C: scale
            state = scaling_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node C error"))
            scale = state.get("scale_mm_per_px") or state.get("scale_sx_mm_per_px", 0)
            self.log(f"[WALLS] C done: scale = {scale:.6f} mm/px")

            # D: dependency
            state = dependency_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node D error"))
            self.log("[WALLS] D done: ready")

            self.state_walls = state
            self.walls_processed = True

            messagebox.showinfo("WALLS Ready", "WALLS processed. Ready to execute!")

        except Exception as e:
            messagebox.showerror("WALLS failed", str(e))
            self.log(f"[WALLS] Error: {e}")

    def execute_combined(self):
        """Combine BASE + WALLS and execute CATIA (Node E)."""
        if not self.base_processed or not self.walls_processed:
            messagebox.showwarning(
                "Not ready",
                "Both BASE and WALLS must be processed first."
            )
            return

        try:
            self.log("=" * 70)
            self.log("COMBINING BASE + WALLS FOR CATIA EXECUTION...")
            self.log("=" * 70)

            # Start with BASE
            combined_state = self.state_base.copy()

            # Merge shapes
            base_shapes = combined_state.get("shapes_mm", [])
            walls_shapes = self.state_walls.get("shapes_mm", [])

            # Offset wall IDs
            max_id = max([s.get("shape_id", 0) for s in base_shapes], default=0)
            for shape in walls_shapes:
                shape["shape_id"] = int(shape.get("shape_id", 0)) + max_id

            combined_state["shapes_mm"] = base_shapes + walls_shapes

            self.log(f"Merged: {len(base_shapes)} base + {len(walls_shapes)} walls = {len(combined_state['shapes_mm'])} total")

            # Set wall params for CATIA execution
            combined_state["wall_height_mm"] = self.wall_h_var.get()
            combined_state["wall_thickness_mm"] = self.wall_t_var.get()
            combined_state["window_width_mm"] = "0"
            combined_state["window_height_mm"] = "0"

            # Execute CATIA
            self.log("Executing CATIA...")
            combined_state = catia_node(combined_state)

            if combined_state.get("status") == "error":
                raise RuntimeError(combined_state.get("error", "CATIA error"))

            self.log(f"✓ CATIA complete! Status: {combined_state.get('status')}")

            log_lines = combined_state.get("catia_log", [])
            if log_lines:
                self.log("----- CATIA LOG -----")
                for line in log_lines:
                    self.log(line)
                self.log("---------------------")

            messagebox.showinfo(
                "Success!",
                f"BASE + WALLS executed!\nStatus: {combined_state.get('status')}"
            )

        except Exception as e:
            messagebox.showerror("Execution failed", str(e))
            self.log(f"Error: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = SimplifiedBaseWallsApp(root)
    root.mainloop()
