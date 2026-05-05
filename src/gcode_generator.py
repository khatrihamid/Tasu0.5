import os

def generate_unique_filename(base_path):
    if not os.path.exists(base_path):
        return base_path

    name, ext = os.path.splitext(base_path)
    i = 1
    while True:
        new_path = f"{name}_{i}{ext}"
        if not os.path.exists(new_path):
            return new_path
        i += 1

def generate_gcode(bw_array, img_path, spacing, 
                   start_m="M3", punch_m="M5", 
                   punch_delay=100, retract_delay=100,
                   feed_rate=1000, progress_callback=None):
    folder = os.path.dirname(img_path)
    base_name = os.path.splitext(os.path.basename(img_path))[0]
    gcode_path = os.path.join(folder, base_name + ".gcode")

    gcode_path = generate_unique_filename(gcode_path)

    h, w = bw_array.shape
    g = []
    g.append("G21  ; mm")
    g.append("G90  ; absolute coords")
    g.append(f"G0 F{feed_rate}  ; set feed rate")
    g.append("G0 X0 Y0")

    for y in range(h):
        if progress_callback:
            progress_callback(int((y / h) * 100))
        Ypos = y * spacing
        g.append(f"\n; ---- Row {y} ----")
        
        # Move to row once
        g.append(f"G0 Y{Ypos:.2f}")

        # Choose direction
        if y % 2 == 0:
            x_range = range(w)
        else:
            x_range = range(w - 1, -1, -1)

        for x in x_range:
            if bw_array[y][x] == 1:
                Xpos = x * spacing
                g.append(f"G0 X{Xpos:.2f}")
                
                # Punch sequence
                if start_m: g.append(start_m)
                if punch_m: g.append(punch_m)
                
                if punch_delay > 0:
                    g.append(f"G4 P{punch_delay/1000:.3f}  ; punch delay")
                
                # Optional: if we need to "reset" after punch
                # g.append("M3") 
                
                if retract_delay > 0:
                    g.append(f"G4 P{retract_delay/1000:.3f}  ; retract delay")

    with open(gcode_path, "w") as f:
        f.write("\n".join(g))

    if progress_callback:
        progress_callback(100)

    return gcode_path
