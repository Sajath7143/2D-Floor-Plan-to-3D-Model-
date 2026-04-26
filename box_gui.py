import math
import tkinter as tk
import win32com.client as win32


def generate_boxes():
    try:
        # --- 1. Read user input from GUI ---
        length = float(entry_length.get())
        width = float(entry_width.get())
        height = float(entry_height.get())
        n_boxes = int(entry_n.get())

        if n_boxes <= 0 or length <= 0 or width <= 0 or height <= 0:
            status_label.config(text="All values must be > 0")
            return

        # --- 2. Connect to CATIA ---
        catia = win32.Dispatch("CATIA.Application")
        catia.Visible = True

        documents = catia.Documents
        part_doc = documents.Add("Part")
        part = part_doc.Part
        bodies = part.Bodies
        body = bodies.Item("PartBody")
        shape_factory = part.ShapeFactory

        # --- 3. Arrange boxes in a grid on the XY plane ---
        gap = 10.0  # space between boxes (mm)
        cols = math.ceil(math.sqrt(n_boxes))  # number of columns in grid

        sketches = body.Sketches
        origin = part.OriginElements
        plane_xy = origin.PlaneXY

        for i in range(n_boxes):
            row = i // cols
            col = i % cols

            # Bottom-left corner of this box in sketch coordinates
            x0 = col * (length + gap)
            y0 = row * (width + gap)

            # --- 4. Create sketch for this box base ---
            sketch = sketches.Add(plane_xy)
            part.InWorkObject = sketch

            sketch.OpenEdition()
            factory2D = sketch.OpenEdition()

            # Rectangle: (x0, y0) → (x0 + length, y0 + width)
            factory2D.CreateLine(x0,             y0,
                                 x0 + length,    y0)
            factory2D.CreateLine(x0 + length,    y0,
                                 x0 + length,    y0 + width)
            factory2D.CreateLine(x0 + length,    y0 + width,
                                 x0,             y0 + width)
            factory2D.CreateLine(x0,             y0 + width,
                                 x0,             y0)

            sketch.CloseEdition()
            part.InWorkObject = body

            # --- 5. Extrude (Pad) to create 3D box ---
            pad = shape_factory.AddNewPad(sketch, height)
            pad.Name = f"Box_{i+1}"

        # --- 6. Update part once at the end ---
        part.Update()
        status_label.config(text=f"Created {n_boxes} boxes ✅")

    except Exception as e:
        status_label.config(text=f"Error: {e}")


# =========================
# GUI DEFINITION
# =========================
root = tk.Tk()
root.title("CATIA Box Generator")

# Length
tk.Label(root, text="Length (mm):").grid(row=0, column=0, sticky="e", padx=5, pady=3)
entry_length = tk.Entry(root)
entry_length.insert(0, "0")   # default
entry_length.grid(row=0, column=1, padx=5, pady=3)

# Width
tk.Label(root, text="Width (mm):").grid(row=1, column=0, sticky="e", padx=5, pady=3)
entry_width = tk.Entry(root)
entry_width.insert(0, "0")    # default
entry_width.grid(row=1, column=1, padx=5, pady=3)

# Height
tk.Label(root, text="Height (mm):").grid(row=2, column=0, sticky="e", padx=5, pady=3)
entry_height = tk.Entry(root)
entry_height.insert(0, "0")   # default
entry_height.grid(row=2, column=1, padx=5, pady=3)

# Number of boxes
tk.Label(root, text="Number of boxes:").grid(row=3, column=0, sticky="e", padx=5, pady=3)
entry_n = tk.Entry(root)
entry_n.insert(0, "0")         # default like your picture
entry_n.grid(row=3, column=1, padx=5, pady=3)

# Button
tk.Button(root,
          text="Generate Boxes in CATIA",
          command=generate_boxes).grid(row=4, column=0, columnspan=2,
                                       pady=10)

# Status label
status_label = tk.Label(root, text="", fg="blue")
status_label.grid(row=5, column=0, columnspan=2, pady=5)

root.mainloop()
