import os
import sys
import ctypes
import sqlite3
from datetime import datetime, timedelta
from collections import Counter
import customtkinter as ctk


# CONFIGURACIÓN DE ICONO
ICON_FILENAME = "IconoEnergyTracker.ico"  


def resource_path(relative_path):
    """Obtiene la ruta real del archivo junto al script (o dentro de PyInstaller)."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def apply_win32_icon(window, ico_path):
    """Fuerza el icono en Windows mediante la API Win32 (WM_SETICON)."""
    if sys.platform != "win32":
        return False
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        if not hwnd:
            hwnd = window.winfo_id()

        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1

        hicon_small = ctypes.windll.user32.LoadImageW(
            None, ico_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE
        )
        hicon_big = ctypes.windll.user32.LoadImageW(
            None, ico_path, IMAGE_ICON, 32, 32, LR_LOADFROMFILE
        )

        applied = False
        if hicon_small:
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
            applied = True
        if hicon_big:
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
            applied = True
        return applied
    except Exception:
        return False


# CONFIGURACIÓN SENSORIAL (AuDHD FRIENDLY)
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Paleta de colores
BG_MAIN = "#141619"
BG_CARD = "#1E2228"
BG_SUBCARD = "#262B33"
TEXT_PRIMARY = "#F3F4F6"
TEXT_MUTED = "#9CA3AF"

ENERGY_CONFIG = {
    "😴 Muy baja": {
        "color": "#3B5266",
        "hover": "#4A667E",
        "text": "#FFFFFF",
        "tip": "Modo supervivencia: hidrátate, nada de exigencias hoy."
    },
    "🌧 Baja": {
        "color": "#4E6346",
        "hover": "#5F7855",
        "text": "#FFFFFF",
        "tip": "Energía limitada: haz solo una tarea pequeña y descansa."
    },
    "🙂 Normal": {
        "color": "#2E6F40",
        "hover": "#38854D",
        "text": "#FFFFFF",
        "tip": "Ritmo estable: es un buen momento para rutinas y tareas pendientes."
    },
    "🚀 Alta": {
        "color": "#B88328",
        "hover": "#CF9530",
        "text": "#111111",
        "tip": "Gran impulso: aprovecha para avanzar en proyectos clave."
    },
    "🔥 Hiperfoco": {
        "color": "#7E42A8",
        "hover": "#934EC4",
        "text": "#FFFFFF",
        "tip": "Súper impulso: pon una alarma para comer, beber agua y estirar."
    }
}

SAFE_COLORS = {
    "Muy baja": "#3B5266",
    "Baja": "#4E6346",
    "Normal": "#2E6F40",
    "Alta": "#B88328",
    "Hiperfoco": "#7E42A8",
    "😴 Muy baja": "#3B5266",
    "🌧 Baja": "#4E6346",
    "🙂 Normal": "#2E6F40",
    "🚀 Alta": "#B88328",
    "🔥 Hiperfoco": "#7E42A8"
}


# BASE DE DATOS
DB_PATH = resource_path("database.db")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT,
    energy TEXT
)
""")
conn.commit()


# LÓGICA
feedback_timer = None


def highlight_button(level):
    """Marca visualmente el botón activo o limpia la selección si level es None."""
    for btn, name in energy_buttons:
        if level is not None and name == level:
            btn.configure(border_width=3, border_color="#FFFFFF")
        else:
            btn.configure(border_width=0)


def refresh_undo_button():
    """Habilita o deshabilita el botón de deshacer según haya registros."""
    cursor.execute("SELECT id FROM entries ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    if row:
        undo_btn.configure(state="normal", fg_color="#2D333B", text_color=TEXT_PRIMARY)
    else:
        undo_btn.configure(state="disabled", fg_color="#1B1F24", text_color="#6B7280")


def log_energy(level):
    global feedback_timer

    highlight_button(level)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO entries(timestamp, energy) VALUES(?, ?)",
        (timestamp, level)
    )
    conn.commit()

    hora_actual = datetime.now().strftime("%H:%M")
    tip = ENERGY_CONFIG[level]["tip"]
    feedback_label.configure(
        text=f"✓ Guardado a las {hora_actual} ({level})  •  {tip}",
        text_color="#A7F3D0"
    )

    if feedback_timer is not None:
        root.after_cancel(feedback_timer)
    feedback_timer = root.after(6000, reset_feedback)

    refresh_undo_button()
    update_summary()
    update_heatmap()


def undo_last_entry():
    """Elimina el último registro insertado por si hubo un clic accidental."""
    global feedback_timer

    cursor.execute("SELECT id, energy, timestamp FROM entries ORDER BY id DESC LIMIT 1")
    last_row = cursor.fetchone()
    if not last_row:
        refresh_undo_button()
        return

    last_id, last_energy, last_ts = last_row
    cursor.execute("DELETE FROM entries WHERE id = ?", (last_id,))
    conn.commit()

    # Sincronizar el resaltado del botón con el nuevo último registro (si existe)
    cursor.execute("SELECT energy FROM entries ORDER BY id DESC LIMIT 1")
    prev_row = cursor.fetchone()
    highlight_button(prev_row[0] if prev_row else None)

    hora_str = last_ts[11:16] if len(last_ts) >= 16 else ""
    detalle_hora = f" de las {hora_str}" if hora_str else ""
    feedback_label.configure(
        text=f"↩ Deshecho el registro{detalle_hora} ({last_energy}). Pulsa el estado correcto.",
        text_color="#FDE68A"
    )

    if feedback_timer is not None:
        root.after_cancel(feedback_timer)
    feedback_timer = root.after(6000, reset_feedback)

    refresh_undo_button()
    update_summary()
    update_heatmap()


def reset_feedback():
    feedback_label.configure(
        text="Pulsa un estado para registrarlo al instante",
        text_color=TEXT_MUTED
    )


def calculate_streak():
    cursor.execute("""
        SELECT DISTINCT date(timestamp)
        FROM entries
        ORDER BY date(timestamp) DESC
    """)
    dates = [x[0] for x in cursor.fetchall()]

    if not dates:
        return 0

    streak = 0
    current = datetime.now().date()

    if str(current) not in dates and str(current - timedelta(days=1)) in dates:
        current -= timedelta(days=1)

    while str(current) in dates:
        streak += 1
        current -= timedelta(days=1)

    return streak


def get_dominant_energy(rows_desc):
    """
    rows_desc viene ordenado por id DESC (el más reciente primero).
    Si hay un máximo claro, devuelve ese estado.
    Si hay empate en el máximo, prioriza el estado más reciente para que el cambio sea inmediato.
    """
    energies = [r[0] for r in rows_desc]
    counts = Counter(energies)
    max_count = max(counts.values())
    top_candidates = [e for e, c in counts.items() if c == max_count]

    if len(top_candidates) == 1:
        return top_candidates[0], False

    for e in energies:
        if e in top_candidates:
            return e, True

    return top_candidates[0], False


def update_summary():
    cursor.execute("""
        SELECT energy, time(timestamp)
        FROM entries
        WHERE date(timestamp) = date('now', 'localtime')
        ORDER BY id DESC
    """)
    rows = cursor.fetchall()
    streak = calculate_streak()

    streak_text = f"{streak} {'día' if streak == 1 else 'días'}"
    if streak_value_label.cget("text") != streak_text:
        streak_value_label.configure(text=streak_text)

    if not rows:
        if count_value_label.cget("text") != "0":
            count_value_label.configure(text="0")
        if dominant_value_label.cget("text") != "Sin registros hoy":
            dominant_value_label.configure(text="Sin registros hoy", text_color=TEXT_MUTED)
        if last_entry_label.cget("text") != "Último registro: —":
            last_entry_label.configure(text="Último registro: —")
        return

    dominant, is_tie = get_dominant_energy(rows)
    last_energy, last_time = rows[0][0], rows[0][1][:5]
    dominant_display = f"{dominant} (empate)" if is_tie else dominant
    last_display = f"Último: {last_energy} ({last_time})"

    count_str = str(len(rows))
    if count_value_label.cget("text") != count_str:
        count_value_label.configure(text=count_str)

    if dominant_value_label.cget("text") != dominant_display:
        dominant_value_label.configure(text=dominant_display, text_color=TEXT_PRIMARY)

    if last_entry_label.cget("text") != last_display:
        last_entry_label.configure(text=last_display)


def update_heatmap():
    for widget in calendar_grid.winfo_children():
        widget.destroy()

    weekdays = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

    ctk.CTkLabel(calendar_grid, text="", width=45).grid(row=0, column=0, padx=4, pady=4)

    for col, day in enumerate(weekdays):
        ctk.CTkLabel(
            calendar_grid,
            text=day,
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT_MUTED,
            width=54
        ).grid(row=0, column=col + 1, padx=4, pady=(0, 8))

    today = datetime.now()
    days_since_monday = today.weekday()
    start_of_current_week = today - timedelta(days=days_since_monday)
    start_date = start_of_current_week - timedelta(weeks=4)

    for week in range(5):
        week_label_text = "Esta sem." if week == 4 else f"Hace {4 - week}s"
        ctk.CTkLabel(
            calendar_grid,
            text=week_label_text,
            font=("Segoe UI", 12),
            text_color=TEXT_MUTED,
            anchor="e",
            width=65
        ).grid(row=week + 1, column=0, padx=(0, 10), pady=4)

        for day in range(7):
            current_day = start_date + timedelta(weeks=week, days=day)
            day_str = current_day.strftime("%Y-%m-%d")
            is_future = current_day.date() > today.date()
            is_today = current_day.date() == today.date()

            if is_future:
                color = "#181B20"
                text_col = "#4B5563"
            else:
                cursor.execute(
                    "SELECT energy FROM entries WHERE date(timestamp) = ?",
                    (day_str,)
                )
                rows = [r[0] for r in cursor.fetchall()]

                if rows:
                    dominant = Counter(rows).most_common(1)[0][0]
                    color = SAFE_COLORS.get(dominant, BG_SUBCARD)
                    text_col = "#111111" if "Alta" in dominant else "#FFFFFF"
                else:
                    color = BG_SUBCARD
                    text_col = TEXT_MUTED

            square = ctk.CTkFrame(
                calendar_grid,
                width=54,
                height=46,
                fg_color=color,
                corner_radius=8,
                border_width=2 if is_today else 0,
                border_color="#FFFFFF" if is_today else color
            )
            square.grid(row=week + 1, column=day + 1, padx=4, pady=4)
            square.grid_propagate(False)

            ctk.CTkLabel(
                square,
                text=str(current_day.day),
                font=("Segoe UI", 13, "bold" if is_today else "normal"),
                text_color=text_col
            ).place(relx=0.5, rely=0.5, anchor="center")


# VENTANA PRINCIPAL (RESPONSIVE)
root = ctk.CTk()
root.title("Energy Tracker")
root.configure(fg_color=BG_MAIN)
root.geometry("1280x760")
root.minsize(1024, 650)

_icon_warned = False


def force_custom_icon():
    global _icon_warned
    ico_path = resource_path(ICON_FILENAME)
    if not os.path.exists(ico_path):
        if not _icon_warned:
            print(f"[AVISO ICONO] No existe el archivo en: {ico_path}")
            _icon_warned = True
        return

    try:
        root.iconbitmap(ico_path)
    except Exception as e:
        if not _icon_warned:
            print(f"[AVISO ICONO] iconbitmap falló en '{ico_path}': {e}")
            _icon_warned = True

    apply_win32_icon(root, ico_path)


force_custom_icon()

try:
    root.after(100, lambda: root.wm_state("zoomed"))
    for delay in (250, 600, 1200):
        root.after(delay, force_custom_icon)
except Exception:
    pass


# Configurar grid principal
root.grid_columnconfigure(0, weight=1)
root.grid_rowconfigure(0, weight=0)
root.grid_rowconfigure(1, weight=1)


# SECCIÓN SUPERIOR: REGISTRO EN 1 CLIC
top_card = ctk.CTkFrame(root, fg_color=BG_CARD, corner_radius=16)
top_card.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 12))

header_label = ctk.CTkLabel(
    top_card,
    text="¿Cómo está tu batería ahora mismo?",
    font=("Segoe UI", 24, "bold"),
    text_color=TEXT_PRIMARY
)
header_label.pack(pady=(18, 12))

buttons_container = ctk.CTkFrame(top_card, fg_color="transparent")
buttons_container.pack(fill="x", padx=24, pady=(0, 8))

for i in range(len(ENERGY_CONFIG)):
    buttons_container.grid_columnconfigure(i, weight=1, uniform="energy_btn")

energy_buttons = []

for idx, (energy, cfg) in enumerate(ENERGY_CONFIG.items()):
    btn = ctk.CTkButton(
        buttons_container,
        text=energy,
        fg_color=cfg["color"],
        hover_color=cfg["hover"],
        text_color=cfg["text"],
        height=58,
        corner_radius=12,
        font=("Segoe UI", 16, "bold"),
        command=lambda e=energy: log_energy(e)
    )
    btn.grid(row=0, column=idx, sticky="ew", padx=6)
    energy_buttons.append((btn, energy))

status_bar = ctk.CTkFrame(top_card, fg_color="transparent")
status_bar.pack(fill="x", padx=30, pady=(6, 16))

feedback_label = ctk.CTkLabel(
    status_bar,
    text="Pulsa un estado para registrarlo al instante",
    font=("Segoe UI", 14),
    text_color=TEXT_MUTED,
    anchor="w"
)
feedback_label.pack(side="left", fill="x", expand=True)

undo_btn = ctk.CTkButton(
    status_bar,
    text="↩ Deshacer último",
    height=32,
    corner_radius=8,
    font=("Segoe UI", 13, "bold"),
    fg_color="#2D333B",
    hover_color="#3B424C",
    text_color=TEXT_PRIMARY,
    command=undo_last_entry
)
undo_btn.pack(side="right", padx=(12, 0))


# SECCIÓN INFERIOR: 2 COLUMNAS
bottom_container = ctk.CTkFrame(root, fg_color="transparent")
bottom_container.grid(row=1, column=0, sticky="nsew", padx=24, pady=(8, 24))

bottom_container.grid_columnconfigure(0, weight=4)
bottom_container.grid_columnconfigure(1, weight=6)
bottom_container.grid_rowconfigure(0, weight=1)

# COLUMNA IZQUIERDA: RESUMEN DE HOY
summary_card = ctk.CTkFrame(bottom_container, fg_color=BG_CARD, corner_radius=16)
summary_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
summary_card.grid_columnconfigure((0, 1), weight=1)

ctk.CTkLabel(
    summary_card,
    text="RESUMEN DE HOY",
    font=("Segoe UI", 15, "bold"),
    text_color=TEXT_MUTED
).grid(row=0, column=0, columnspan=2, sticky="w", padx=24, pady=(20, 14))

box_count = ctk.CTkFrame(summary_card, fg_color=BG_SUBCARD, corner_radius=12)
box_count.grid(row=1, column=0, sticky="nsew", padx=(24, 8), pady=8)

ctk.CTkLabel(
    box_count, text="Check-ins hoy", font=("Segoe UI", 13), text_color=TEXT_MUTED
).pack(anchor="w", padx=16, pady=(14, 2))

count_value_label = ctk.CTkLabel(
    box_count, text="0", font=("Segoe UI", 28, "bold"), text_color=TEXT_PRIMARY
)
count_value_label.pack(anchor="w", padx=16, pady=(0, 14))

box_streak = ctk.CTkFrame(summary_card, fg_color=BG_SUBCARD, corner_radius=12)
box_streak.grid(row=1, column=1, sticky="nsew", padx=(8, 24), pady=8)

ctk.CTkLabel(
    box_streak, text="Racha actual", font=("Segoe UI", 13), text_color=TEXT_MUTED
).pack(anchor="w", padx=16, pady=(14, 2))

streak_value_label = ctk.CTkLabel(
    box_streak, text="0 días", font=("Segoe UI", 28, "bold"), text_color="#FBBF24"
)
streak_value_label.pack(anchor="w", padx=16, pady=(0, 14))

box_dominant = ctk.CTkFrame(summary_card, fg_color=BG_SUBCARD, corner_radius=12)
box_dominant.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=24, pady=(8, 24))

ctk.CTkLabel(
    box_dominant, text="Estado predominante hoy", font=("Segoe UI", 13), text_color=TEXT_MUTED
).pack(anchor="w", padx=18, pady=(16, 4))

dominant_value_label = ctk.CTkLabel(
    box_dominant, text="Sin registros hoy", font=("Segoe UI", 24, "bold"), text_color=TEXT_PRIMARY
)
dominant_value_label.pack(anchor="w", padx=18, pady=(0, 6))

last_entry_label = ctk.CTkLabel(
    box_dominant, text="Último registro: —", font=("Segoe UI", 13), text_color=TEXT_MUTED
)
last_entry_label.pack(anchor="w", padx=18, pady=(0, 16))

# COLUMNA DERECHA: MAPA DE CALOR (5 SEMANAS)
heatmap_card = ctk.CTkFrame(bottom_container, fg_color=BG_CARD, corner_radius=16)
heatmap_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

heatmap_header = ctk.CTkFrame(heatmap_card, fg_color="transparent")
heatmap_header.pack(fill="x", padx=24, pady=(20, 10))

ctk.CTkLabel(
    heatmap_header,
    text="ÚLTIMAS 5 SEMANAS",
    font=("Segoe UI", 15, "bold"),
    text_color=TEXT_MUTED
).pack(side="left")

ctk.CTkLabel(
    heatmap_header,
    text="Borde blanco = Hoy",
    font=("Segoe UI", 12),
    text_color=TEXT_MUTED
).pack(side="right")

calendar_grid = ctk.CTkFrame(heatmap_card, fg_color="transparent")
calendar_grid.pack(expand=True, pady=(0, 16))


# INICIALIZACIÓN
refresh_undo_button()
update_summary()
update_heatmap()

root.mainloop()
conn.close()