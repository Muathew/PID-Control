from PyQt6.QtGui import QColor

#Cyberpunk 2077 palette 
#high contrast, deep blacks, neon accents
C_BG_MAIN   = QColor("#0a0a0f")  
C_BG_PANEL  = QColor("#14141a")
C_ACCENT_1  = QColor("#ff003c")  #cyber Red
C_ACCENT_2  = QColor("#00f3ff")  #cyber Cyan
C_TEXT_MAIN = QColor("#e0e0e0")
C_TEXT_DIM  = QColor("#606060")

#logic config
WAVE_RES = 600       # resolution of the waveform buffer
MAX_HISTORY = 300    # points to keep on the graph