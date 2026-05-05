# Project Report: Image to G-Code Generator (Dot Punch)

## Completed Enhancements

### 1. Interactive Preview
- **Real-time Thresholding:** Added a slider in the toolbar to adjust the black/white threshold (0-255). The dot map preview updates instantly as the slider moves, allowing users to fine-tune the image conversion without re-processing from scratch.
- **Zoom & Pan:** Replaced the static preview with a custom `ViewerWidget`. Users can now:
    - **Zoom:** Use the mouse wheel to zoom in on high-density areas.
    - **Pan:** Click and drag with the left mouse button to move the image.
    - **Auto-fit:** The image automatically fits to the view on load.

### 2. Advanced G-Code Settings
- **Custom M-Codes:** Added input fields for:
    - **Start M-Code:** (Default `M3`) Sent before the punch sequence.
    - **Punch M-Code:** (Default `M5`) Used as the solenoid punch command.
- **Punch Delays:** 
    - **Punch Delay:** Wait time after the punch command for the solenoid to actuate.
    - **Retract Delay:** Wait time after the punch for the solenoid to retract before moving to the next position.
- **Feed Rate:** Adjustable feed rate (mm/min) for travel moves (`G0`).

### 3. Status & Analytics
- **Progress Bar:** A visual indicator appears during G-code generation, showing real-time progress as the file is written.
- **Time Estimation:** Displays the estimated total machining time based on:
    - Number of dots.
    - Total travel distance.
    - Programmed feed rate.
    - Punch and retract delays.
- **Dot Analytics:** Displays the total count of dots to be punched for the current threshold setting.
- **G-Code Viewer:** A dedicated side panel displays a preview of the generated G-code (first 1000 lines) for quick verification.

## Update Log

### [2026-05-05 14:30] v3.0 - Major Overhaul & Framework Migration
- **Framework Upgrade:** Migrated the entire codebase from **PyQt5 to PyQt6** for better performance and future-proofing.
- **Theme Refresh:** Completely removed the dark theme in favor of a **Modern Light Theme** inspired by clean, professional studio software.
- **UI Architecture:** 
    - Implemented a logical **Tab-Driven Navigation** (Setup -> Simulation -> G-Code).
    - Redesigned the "Setup" tab with clear, bordered groups for Processing, Machine Settings, and Job Stats.
- **Live Simulation Enhancements:**
    - **Vibrant Visualization:** Punch dots now appear in a bright red color to simulate "live" printing impact.
    - **Tool Head Design:** Added a modern blue circular tool head with a white crosshair for precise tracking during simulation.
    - **Ghosting Effect:** The background reference image is now semi-transparent (ghosted) so the live punches stand out clearly.
- **Responsiveness:** Added real-time analytics updates when machine parameters (delays, feed rate) are modified.
