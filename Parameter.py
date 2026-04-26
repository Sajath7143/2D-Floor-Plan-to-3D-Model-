#!/usr/bin/env python3
"""
Efficient parameter creation for active CATIA part.
Adds parameters directly to the currently active part document.
"""
from pycatia import catia
def add_parameters_to_active_part():
   """Add parameters to the currently active CATIA document - streamlined version."""
   # Connect to CATIA and get active part
   workspace = catia()
   document = workspace.active_document
   part = document.part
   parameters = part.parameters
   print(f"Adding parameters to: {document.name}")
   # Define parameters to create
   param_definitions = [
       ("Overall_Width", 100.0),
       ("Overall_Height", 60.0),
       ("Shape1_P1P2_Width", 25.0),
       ("Thickness", 10.0)
   ]
   # Create parameters efficiently
   created_count = 0
   for param_name, param_value in param_definitions:
       try:
           param = parameters.create_dimension(param_name, "LENGTH", param_value)
           param.value = param_value
           print(f"âœ“ {param_name} = {param_value}mm")
           created_count += 1
       except Exception as e:
           print(f"âŒ {param_name}: {e}")
   # Update part
   part.update()
   print(f"\nâœ“ Created {created_count} parameters")
   return created_count

if __name__ == "__main__":
   try:
       result = add_parameters_to_active_part()
       print(f"\nðŸŽ‰ Success! {result} parameters added to active part")
       print("Check: Tools â†’ Formula â†’ Parameters in CATIA")
   except Exception as error:
       print(f"\nâŒ Error: {error}")
       print("Make sure CATIA is open with an active part document")