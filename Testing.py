import win32com.client as win32
import tkinter as tk

def generate_cubes():
    try:
        n = int(entry_n.get())
        size = float(entry_size.get())

        catia = win32.Dispatch("CATIA.Application")
        catia.Visible = True

        documents = catia.Documents
        part_doc = documents.Add("Part")
        part = part_doc.Part
        bodies = part.Bodies
        body = bodies.Item("PartBody")
        factory = part.ShapeFactory

        for i in range(n):
            sketches = body.Sketches
            origin = part.OriginElements
            plane = origin.PlaneXY
            sketch = sketches.Add(plane)

            part.InWorkObject = sketch
            sketch.OpenEdition()
            factory2D = sketch.OpenEdition()

            # Draw square for cube base
            factory2D.CreateLine(0, 0, size, 0)
            factory2D.CreateLine(size, 0, size, size)
            factory2D.CreateLine(size, size, 0, size)
            factory2D.CreateLine(0, size, 0, 0)

            sketch.CloseEdition()
            part.InWorkObject = body

            # Pad = extrude cube
            pad = factory.AddNewPad(sketch, size)
            pad.Name = f"Cube_{i+1}"

            # Move cube so they don't overlap
            pad.Limit.LimitValue = size
            axis_sys = part.AxisSystems.Add()
            move = factory.AddNewTranslate(pad, i * (size + 5), 0, 0)

        part.Update()
        status_label.config(text="Cubes created successfully! ✅")

    except Exception as e:
        status_label.config(text=f"Error: {str(e)}")

# GUI
root = tk.Tk()
root.title("CATIA Cube Generator")

tk.Label(root, text="Number of Cubes:").grid(row=0, column=0)
entry_n = tk.Entry(root)
entry_n.insert(0, "50")
entry_n.grid(row=0, column=1)

tk.Label(root, text="Cube Size (mm):").grid(row=1, column=0)
entry_size = tk.Entry(root)
entry_size.insert(0, "20")
entry_size.grid(row=1, column=1)

tk.Button(root, text="Generate Cubes in CATIA", command=generate_cubes).grid(row=2, column=0, columnspan=2, pady=10)

status_label = tk.Label(root, text="")
status_label.grid(row=3, column=0, columnspan=2)

root.mainloop()
