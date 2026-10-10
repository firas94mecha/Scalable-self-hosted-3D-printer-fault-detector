G90
M400

; Move to safe Z height
G1 Z30 F1800

; Move to starting point: middle of left side
G1 X20 Y128 F6000
M400

; ---- Start slow perimeter movement ----

; Left side -> front-left corner
G1 X20 Y20 F300

; Front edge -> front-right
G1 X236 Y20 F300

; Right side -> rear-right
G1 X236 Y236 F300

; Rear edge -> rear-left
G1 X20 Y236 F300

; Left side -> starting point
G1 X20 Y128 F300

M400
