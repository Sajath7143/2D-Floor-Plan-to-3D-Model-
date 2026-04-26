import win32com.client

def update_basement(width_mm: float, depth_mm: float, thickness_mm: float):
    # 1. Attach to CATIA
    catia = win32com.client.Dispatch("CATIA.Application")

    # 2. Get the active document (must be your Basement part)
    part_doc = catia.ActiveDocument  # assume it's a PartDocument
    part = part_doc.Part

    # 3. Access parameters
    params = part.Parameters

    # 4. Set parameter values
    params.Item("Base_Width").Value = width_mm
    params.Item("Base_Depth").Value = depth_mm
    params.Item("Base_Thickness").Value = thickness_mm

    # 5. Update part
    part.Update()

    print(f"Basement updated: W={width_mm} mm, D={depth_mm} mm, T={thickness_mm} mm")


if __name__ == "__main__":
    update_basement(1200.0, 80.0, 25.0)
