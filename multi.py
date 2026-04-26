import math
import tkinter as tk
import win32com.client as win32


# -------------------------------------------------
# CATIA HELPERS
# -------------------------------------------------

def get_catia_part():
    """Connect to CATIA and create a new Part document."""
    catia = win32.Dispatch("CATIA.Application")
    catia.Visible = True
    documents = catia.Documents
    part_doc = documents.Add("Part")
    part = part_doc.Part
    bodies = part.Bodies
    body = bodies.Item("PartBody")
    shape_factory = part.ShapeFactory
    origin = part.OriginElements
    plane_xy = origin.PlaneXY
    sketches = body.Sketches
    return part, body, shape_factory, plane_xy, sketches


# -------------------------------------------------
# SHAPE: BOX (same idea as before)
# -------------------------------------------------

def create_box(length, width, height, n_boxes):
    part, body, shape_factory, plane_xy, sketches = get_catia_part()

    gap = 10.0
    cols = math.ceil(math.sqrt(n_boxes))

    for i in range(n_boxes):
        row = i // cols
        col = i % cols

        x0 = col * (length + gap)
        y0 = row * (width + gap)

        sketch = sketches.Add(plane_xy)
        part.InWorkObject = sketch

        sketch.OpenEdition()
        factory2D = sketch.OpenEdition()

        # rectangle base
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

        pad = shape_factory.AddNewPad(sketch, height)
        pad.Name = f"Box_{i+1}"

    part.Update()


# -------------------------------------------------
# SHAPE: CYLINDER
# -------------------------------------------------

def create_cylinder(diameter, height, n_cylinders):
    part, body, shape_factory, plane_xy, sketches = get_catia_part()

    gap = diameter * 0.5
    cols = math.ceil(math.sqrt(n_cylinders))
    radius = diameter / 2.0

    for i in range(n_cylinders):
        row = i // cols
        col = i % cols

        x_center = col * (diameter + gap) + radius
        y_center = row * (diameter + gap) + radius

        sketch = sketches.Add(plane_xy)
        part.InWorkObject = sketch
        sketch.OpenEdition()
        factory2D = sketch.OpenEdition()

        # circle for cylinder base
        factory2D.CreateCircle(x_center, y_center, radius)

        sketch.CloseEdition()
        part.InWorkObject = body

        pad = shape_factory.AddNewPad(sketch, height)
        pad.Name = f"Cylinder_{i+1}"

    part.Update()


# -------------------------------------------------
# SHAPE: PLATE WITH 4 CORNER HOLES
# -------------------------------------------------

def create_plate_with_holes(length, width, thickness, hole_diameter):
    part, body, shape_factory, plane_xy, sketches = get_catia_part()

    # 1) Plate base
    sketch = sketches.Add(plane_xy)
    part.InWorkObject = sketch

    sketch.OpenEdition()
    factory2D = sketch.OpenEdition()

    # Rectangle from (0,0) to (L,W)
    factory2D.CreateLine(0,         0,
                         length,    0)
    factory2D.CreateLine(length,    0,
                         length,    width)
    factory2D.CreateLine(length,    width,
                         0,         width)
    factory2D.CreateLine(0,         width,
                         0,         0)

    sketch.CloseEdition()
    part.InWorkObject = body

    plate = shape_factory.AddNewPad(sketch, thickness)
    plate.Name = "Plate"

    # 2) Holes at 4 corners (simple version: on top face, same sketch plane)
    # We'll sketch circles on same plane and make pockets

    hole_radius = hole_diameter / 2.0
    edge_offset = hole_diameter  # distance from edges

    # Positions of 4 holes
    hole_centers = [
        (edge_offset, edge_offset),
        (length - edge_offset, edge_offset),
        (length - edge_offset, width - edge_offset),
        (edge_offset, width - edge_offset),
    ]

    sketch_holes = sketches.Add(plane_xy)
    part.InWorkObject = sketch_holes
    sketch_holes.OpenEdition()
    factory2D_holes = sketch_holes.OpenEdition()

    for (cx, cy) in hole_centers:
        factory2D_holes.CreateCircle(cx, cy, hole_radius)

    sketch_holes.CloseEdition()
    part.InWorkObject = body

    # Pocket through thickness
    pocket = shape_factory.AddNewPocket(sketch_holes, thickness)
    pocket.Name = "Corner_Holes"

    part.Update()


# -------------------------------------------------
# GUI LOGIC
# -------------------------------------------------

def on_shape_change(*args):
    """Update parameter labels based on selected shape."""
    shape = shape_var.get()

    # Clear all fields first
    for e in (p1_entry, p2_entry, p3_entry, p4_entry):
        e.delete(0, tk.END)

    if shape == "Box":
        p1_label.config(text="Length (mm):")
        p2_label.config(text="Width (mm):")
        p3_label.config(text="Height (mm):")
        p4_label.config(text="Number of boxes:")

        p1_entry.insert(0, "40")
        p2_entry.insert(0, "30")
        p3_entry.insert(0, "20")
        p4_entry.insert(0, "7")

    elif shape == "Cylinder":
        p1_label.config(text="Diameter (mm):")
        p2_label.config(text="Height (mm):")
        p3_label.config(text="Number of cylinders:")
        p4_label.config(text="(unused)")

        p1_entry.insert(0, "30")
        p2_entry.insert(0, "50")
        p3_entry.insert(0, "5")
        p4_entry.insert(0, "")

    elif shape == "Plate with Holes":
        p1_label.config(text="Length (mm):")
        p2_label.config(text="Width (mm):")
        p3_label.config(text="Thickness (mm):")
        p4_label.config(text="Hole diameter (mm):")

        p1_entry.insert(0, "200")
        p2_entry.insert(0, "150")
        p3_entry.insert(0, "10")
        p4_entry.insert(0, "20")


def on_generate():
    try:
        shape = shape_var.get()

        v1 = float(p1_entry.get() or 0)
        v2 = float(p2_entry.get() or 0)
        v3 = float(p3_entry.get() or 0)
        v4 = float(p4_entry.get() or 0)

        if shape == "Box":
            length, width, height, n_boxes = v1, v2, v3, int(v4)
            status_label.config(text="Creating boxes...")
            root.update_idletasks()
            create_box(length, width, height, n_boxes)
            status_label.config(text=f"Done: created {n_boxes} boxes ✅")

        elif shape == "Cylinder":
            diameter, height, n_cylinders = v1, v2, int(v3)
            status_label.config(text="Creating cylinders...")
            root.update_idletasks()
            create_cylinder(diameter, height, n_cylinders)
            status_label.config(text=f"Done: created {n_cylinders} cylinders ✅")

        elif shape == "Plate with Holes":
            length, width, thickness, hole_d = v1, v2, v3, v4
            status_label.config(text="Creating plate with holes...")
            root.update_idletasks()
            create_plate_with_holes(length, width, thickness, hole_d)
            status_label.config(text="Done: plate with 4 corner holes ✅")

    except Exception as e:
        status_label.config(text=f"Error: {e}")


# -------------------------------------------------
# BUILD GUI
# -------------------------------------------------

root = tk.Tk()
root.title("Multi-Shape CATIA Generator")

# Shape selection
tk.Label(root, text="Shape:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
shape_var = tk.StringVar(value="Box")
shape_menu = tk.OptionMenu(root, shape_var, "Box", "Cylinder", "Plate with Holes")
shape_menu.grid(row=0, column=1, padx=5, pady=5, sticky="w")

shape_var.trace_add("write", on_shape_change)

# Parameter labels & entries
p1_label = tk.Label(root, text="P1:")
p1_label.grid(row=1, column=0, sticky="e", padx=5, pady=3)
p1_entry = tk.Entry(root)
p1_entry.grid(row=1, column=1, padx=5, pady=3)

p2_label = tk.Label(root, text="P2:")
p2_label.grid(row=2, column=0, sticky="e", padx=5, pady=3)
p2_entry = tk.Entry(root)
p2_entry.grid(row=2, column=1, padx=5, pady=3)

p3_label = tk.Label(root, text="P3:")
p3_label.grid(row=3, column=0, sticky="e", padx=5, pady=3)
p3_entry = tk.Entry(root)
p3_entry.grid(row=3, column=1, padx=5, pady=3)

p4_label = tk.Label(root, text="P4:")
p4_label.grid(row=4, column=0, sticky="e", padx=5, pady=3)
p4_entry = tk.Entry(root)
p4_entry.grid(row=4, column=1, padx=5, pady=3)

# Generate button
tk.Button(root, text="Generate in CATIA", command=on_generate).grid(
    row=5, column=0, columnspan=2, pady=10
)

# Status label
status_label = tk.Label(root, text="", fg="blue")
status_label.grid(row=6, column=0, columnspan=2, pady=5)

# Initialize default fields
on_shape_change()

root.mainloop()
