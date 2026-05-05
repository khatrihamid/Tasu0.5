import re

class GCodeParser:
    def __init__(self, gcode_text):
        self.lines = gcode_text.splitlines()
        self.points = [] # list of {'x': val, 'y': val, 'type': 'move'|'punch'}
        self.parse()

    def parse(self):
        curr_x = 0.0
        curr_y = 0.0
        
        for line in self.lines:
            line = line.split(';')[0].strip() # Remove comments
            if not line:
                continue
                
            # Extract X and Y
            x_match = re.search(r'X([-+]?\d*\.\d+|\d+)', line)
            y_match = re.search(r'Y([-+]?\d*\.\d+|\d+)', line)
            
            if x_match: curr_x = float(x_match.group(1))
            if y_match: curr_y = float(y_match.group(1))
            
            # Check for punch command (we'll assume M5 is punch for now as per project spec)
            if 'M5' in line:
                self.points.append({'x': curr_x, 'y': curr_y, 'type': 'punch'})
            elif 'G0' in line or 'G1' in line:
                self.points.append({'x': curr_x, 'y': curr_y, 'type': 'move'})

    def get_points(self):
        return self.points
