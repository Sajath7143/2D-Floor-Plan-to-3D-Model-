"""
Example: Create a short interior wall
- Height: same as main walls
- Thickness: same as main walls
- Wall length: half of the slab width
- Wall position: at 1/3 of the overall length
"""

from catiafunctions.create_custom_walls import create_interior_walls

def create_example_interior_wall(part, slab_corners_xy, pad_length_mm, 
                                wall_height_mm, wall_thickness_mm, log):
    """
    Create a short wall:
    - Positioned at 1/3 of the length (0.33)
    - Runs in Y direction (front-back)
    - Length is half the width
    - Centered, so starts at 0.25 and ends at 0.75 (middle 50%)
    """
    
    interior_walls = [
        {
            "direction": "y",      # Wall runs front-back
            "position": 0.33,      # Located at 1/3 of length
            "start": 0.25,         # Start at 25% (centered)
            "end": 0.75,           # End at 75% (= 50% length total)
            "thickness": wall_thickness_mm
        }
    ]
    
    return create_interior_walls(
        part=part,
        slab_corners_xy=slab_corners_xy,
        pad_length_mm=pad_length_mm,
        wall_height_mm=wall_height_mm,
        wall_thickness_mm=wall_thickness_mm,
        interior_walls=interior_walls,
        log=log
    )


# Alternative: If you want the wall to run left-right instead
def create_example_interior_wall_horizontal(part, slab_corners_xy, pad_length_mm, 
                                           wall_height_mm, wall_thickness_mm, log):
    """
    Create a short wall running left-right:
    - Positioned at 1/3 of the width (0.33)
    - Runs in X direction (left-right)
    - Length is half the length
    - Centered at middle 50%
    """
    
    interior_walls = [
        {
            "direction": "x",      # Wall runs left-right
            "position": 0.33,      # Located at 1/3 of width
            "start": 0.25,         # Start at 25%
            "end": 0.75,           # End at 75% (= 50% length total)
            "thickness": wall_thickness_mm
        }
    ]
    
    return create_interior_walls(
        part=part,
        slab_corners_xy=slab_corners_xy,
        pad_length_mm=pad_length_mm,
        wall_height_mm=wall_height_mm,
        wall_thickness_mm=wall_thickness_mm,
        interior_walls=interior_walls,
        log=log
    )
