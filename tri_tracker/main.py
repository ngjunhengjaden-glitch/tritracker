import asyncio
import base64
import json
import os
from datetime import datetime, timedelta
import flet as ft

DATA_FILE = "tri_data.json"

# -------------------- Triathlon Milestones & Tiers -------------------- #
TIERS = [
    {"tier": 1, "name": "Sprint", "short": "SPR", "swim": 0.75, "bike": 20.0, "run": 5.0, "color": "#CD7F32"},
    {"tier": 2, "name": "Olympic", "short": "OLY", "swim": 1.5, "bike": 40.0, "run": 10.0, "color": "#CBD5E1"},
    {"tier": 3, "name": "T100", "short": "T100", "swim": 2.0, "bike": 80.0, "run": 18.0, "color": "#A78BFA"},
    {"tier": 4, "name": "70.3 Ironman", "short": "70.3", "swim": 1.9, "bike": 90.0, "run": 21.1, "color": "#FBBF24"},
    {"tier": 5, "name": "Full Ironman", "short": "140.6", "swim": 3.8, "bike": 180.0, "run": 42.2, "color": "#22D3EE"},
]

COLOR_PALETTE = [
    {"name": "Cyan", "hex": "#22D3EE"},
    {"name": "Coral", "hex": "#F43F5E"},
    {"name": "Lime", "hex": "#84CC16"},
    {"name": "Amber", "hex": "#F59E0B"},
    {"name": "Violet", "hex": "#A855F7"},
    {"name": "Obsidian", "hex": "#334155"},
    {"name": "Royal", "hex": "#3B82F6"},
    {"name": "Gold", "hex": "#FACC15"},
]


# -------------------- Data Persistence -------------------- #
def load_data():
    default = {
        "calorie_goal": 2800,
        "calories_log": [],
        "activities": [],
        "equipped": {
            "headgear": "Run",   # "None" | "Swim" | "Bike" | "Run"
            "eyewear": "Swim",   # "None" | "Swim" | "Bike" | "Run"
            "bike": True,        # True | False
        },
        "gear_colors": {
            "headgear": "#22D3EE",
            "eyewear": "#A855F7",
            "suit": "#3B82F6",
            "shoes": "#84CC16",
            "bike": "#F59E0B",
        },
    }
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            loaded = json.load(f)
            for k, v in default.items():
                if k not in loaded:
                    loaded[k] = v
            if isinstance(loaded.get("equipped"), dict):
                for ek, ev in default["equipped"].items():
                    loaded["equipped"].setdefault(ek, ev)
            if isinstance(loaded.get("gear_colors"), dict):
                for ck, cv in default["gear_colors"].items():
                    loaded["gear_colors"].setdefault(ck, cv)
            return loaded
    return default


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


# -------------------- Distance & Tier Calculations -------------------- #
def compute_career_totals(activities):
    totals = {"Swim": 0.0, "Bike": 0.0, "Run": 0.0}
    for a in activities:
        if a["type"] in totals:
            totals[a["type"]] += float(a.get("distance_km", 0.0))
    return totals


def get_discipline_tier(sport: str, dist_km: float) -> int:
    key = sport.lower()
    tier = 0
    for t in TIERS:
        if dist_km >= t[key]:
            tier = t["tier"]
    return tier


def get_earned_medals(career_totals):
    earned = []
    for t in TIERS:
        if (
            career_totals["Swim"] >= t["swim"]
            and career_totals["Bike"] >= t["bike"]
            and career_totals["Run"] >= t["run"]
        ):
            earned.append(t)
    return earned


def estimate_load(activity_type: str, duration_min: float, avg_hr: float = 0) -> int:
    base_multiplier = {"Swim": 1.15, "Bike": 1.0, "Run": 1.35}.get(activity_type, 1.0)
    hr_factor = 1.0
    if avg_hr and avg_hr > 100:
        hr_factor = max(0.6, min(1.8, avg_hr / 140.0))
    return int(round(duration_min * base_multiplier * hr_factor))


def main(page: ft.Page):
    page.title = "TriTrack"
    page.theme_mode = ft.ThemeMode.DARK
    page.window.width = 410
    page.window.height = 840
    page.padding = 0

    data = load_data()
    content = ft.Container(expand=True, padding=16)

    def show_snack(msg: str, color=ft.Colors.BLUE_400):
        page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=color)
        page.snack_bar.open = True
        page.update()

    # -------------------- 2D SMOOTH SVG MASCOT ENGINE -------------------- #
    mascot_state = {"frame": 0, "celebrate_ticks": 0}

    def render_mascot_svg(frame: int, celebrating: bool) -> str:
        career = compute_career_totals(data["activities"])
        swim_tier = get_discipline_tier("Swim", career["Swim"])
        bike_tier = get_discipline_tier("Bike", career["Bike"])
        run_tier = get_discipline_tier("Run", career["Run"])
        earned_medals = get_earned_medals(career)

        eq = data["equipped"]
        gc = data["gear_colors"]
        headgear_choice = eq.get("headgear", "Run")
        eyewear_choice = eq.get("eyewear", "Swim")
        show_bike = eq.get("bike", True)

        head_col = gc["headgear"]
        eye_col = gc["eyewear"]
        suit_col = gc["suit"]
        shoe_col = gc["shoes"]
        bike_col = gc["bike"]

        bob_y = -6 if celebrating else (-2 if frame % 2 == 1 else 0)
        left_leg_rot = -18 if celebrating else (16 if frame in (0, 1) else -16)
        right_leg_rot = 18 if celebrating else (-16 if frame in (0, 1) else 16)
        left_arm_rot = -135 if celebrating else (-22 if frame in (0, 1) else 22)
        right_arm_rot = 135 if celebrating else (22 if frame in (0, 1) else -22)

        # ---- INDEPENDENT HEADGEAR (Mix & Match) ---- #
        headgear_svg = '<path d="M28 19 Q36 8 44 17 Q50 10 53 20" fill="#78350F" stroke="#451A03" stroke-width="1.5"/>'
        if headgear_choice == "Swim":
            headgear_svg = f'<path d="M23 30 C23 12, 57 12, 57 30 Z" fill="{head_col}" stroke="#0F172A" stroke-width="2"/>'
            if swim_tier >= 2:
                headgear_svg += '<path d="M36 13 L44 13 L42 26 L38 26 Z" fill="#FFFFFF" fill-opacity="0.8"/>'
            if swim_tier >= 3:
                headgear_svg += '<path d="M25 27 Q40 16 55 27" fill="none" stroke="#FFFFFF" stroke-width="2"/>'
            if swim_tier >= 5:
                headgear_svg += '<path d="M28 28 L32 22 L40 27 L48 22 L52 28" fill="none" stroke="#FACC15" stroke-width="2.2" stroke-linejoin="round"/>'
        elif headgear_choice == "Bike":
            if bike_tier <= 1:
                headgear_svg = f'<path d="M22 29 C22 12, 58 12, 58 29 Z" fill="{head_col}" stroke="#0F172A" stroke-width="2"/><rect x="29" y="18" width="5" height="6" rx="2" fill="#0F172A"/><rect x="46" y="18" width="5" height="6" rx="2" fill="#0F172A"/>'
            elif bike_tier == 2:
                headgear_svg = f'<path d="M21 29 C21 10, 58 10, 62 29 Z" fill="{head_col}" stroke="#0F172A" stroke-width="2"/><line x1="27" y1="18" x2="49" y2="18" stroke="#0F172A" stroke-width="2.5" stroke-linecap="round"/>'
            else:
                headgear_svg = f'<path d="M18 29 C18 9, 54 9, 68 29 L56 31 L22 31 Z" fill="{head_col}" stroke="#0F172A" stroke-width="2"/>'
            if bike_tier >= 5:
                headgear_svg += '<path d="M24 14 L52 14 L63 26" fill="none" stroke="#FACC15" stroke-width="2.5" stroke-linecap="round"/>'
        elif headgear_choice == "Run":
            headgear_svg = f'<path d="M23 29 C23 13, 57 13, 57 29 Z" fill="{head_col}" stroke="#0F172A" stroke-width="2"/><path d="M23 29 L65 29 C63 33, 55 33, 52 31 Z" fill="{head_col}" stroke="#0F172A" stroke-width="1.5"/>'
            if run_tier >= 2:
                headgear_svg += '<rect x="24" y="25" width="32" height="3.5" fill="#FFFFFF" fill-opacity="0.85"/>'
            if run_tier >= 5:
                headgear_svg += '<path d="M20 22 L13 15 L22 18 M60 22 L67 15 L58 18" fill="none" stroke="#FACC15" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'

        # ---- INDEPENDENT EYEWEAR (Mix & Match) ---- #
        eyewear_svg = ""
        if eyewear_choice == "Swim":
            if swim_tier <= 1:
                eyewear_svg = f'<line x1="23" y1="34" x2="57" y2="34" stroke="#0F172A" stroke-width="2"/><circle cx="33" cy="34" r="5" fill="{eye_col}" stroke="#0F172A" stroke-width="1.8"/><circle cx="47" cy="34" r="5" fill="{eye_col}" stroke="#0F172A" stroke-width="1.8"/>'
            else:
                eyewear_svg = f'<line x1="22" y1="34" x2="58" y2="34" stroke="#0F172A" stroke-width="2.5"/><rect x="25" y="29" width="30" height="10" rx="5" fill="{eye_col}" stroke="#0F172A" stroke-width="2"/>'
            if swim_tier >= 3:
                eyewear_svg += '<line x1="29" y1="31" x2="36" y2="37" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/><line x1="42" y1="31" x2="49" y2="37" stroke="#FFFFFF" stroke-width="1.5" stroke-linecap="round"/>'
        elif eyewear_choice == "Bike":
            if bike_tier <= 2:
                eyewear_svg = f'<path d="M25 31 L55 31 L52 38 L42 38 L40 35 L38 38 L28 38 Z" fill="#0F172A" stroke="{eye_col}" stroke-width="1.8"/>'
            else:
                eyewear_svg = f'<path d="M24 29 L56 29 L54 39 L26 39 Z" fill="{eye_col}" fill-opacity="0.85" stroke="#0F172A" stroke-width="1.8"/><line x1="28" y1="31" x2="37" y2="37" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round"/>'
        elif eyewear_choice == "Run":
            if run_tier <= 2:
                eyewear_svg = f'<path d="M25 31 L55 31 L52 38 L42 38 L40 35 L38 38 L28 38 Z" fill="{eye_col}" stroke="#0F172A" stroke-width="1.8"/>'
            else:
                eyewear_svg = f'<path d="M23 30 L57 30 L55 40 L42 39 L40 36 L38 39 L25 40 Z" fill="#0F172A" stroke="{eye_col}" stroke-width="2"/><line x1="27" y1="32" x2="36" y2="38" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'

        # ---- BIKE (Optional, upgrades with Bike Tier) ---- #
        bike_svg = ""
        if show_bike:
            if bike_tier <= 1:
                bike_svg = f'''<g transform="translate(62, 54) scale(0.76)">
                  <circle cx="14" cy="36" r="12" fill="none" stroke="#94A3B8" stroke-width="2.8"/>
                  <circle cx="52" cy="36" r="12" fill="none" stroke="#94A3B8" stroke-width="2.8"/>
                  <path d="M14 36 L28 18 L46 18 L52 36 M28 18 L33 36 L14 36" fill="none" stroke="{bike_col}" stroke-width="3" stroke-linecap="round"/>
                </g>'''
            elif bike_tier == 2:
                bike_svg = f'''<g transform="translate(62, 54) scale(0.76)">
                  <circle cx="14" cy="36" r="13" fill="none" stroke="#334155" stroke-width="4.5"/>
                  <circle cx="52" cy="36" r="13" fill="none" stroke="#334155" stroke-width="4.5"/>
                  <path d="M14 36 L27 16 L46 16 L52 36 M27 16 L33 36 L14 36 M46 16 L50 11 L56 14" fill="none" stroke="{bike_col}" stroke-width="3.5" stroke-linecap="round"/>
                </g>'''
            elif bike_tier in (3, 4):
                bike_svg = f'''<g transform="translate(62, 54) scale(0.76)">
                  <circle cx="14" cy="36" r="13" fill="#1E293B" stroke="{bike_col}" stroke-width="3"/>
                  <circle cx="52" cy="36" r="13" fill="none" stroke="#1E293B" stroke-width="5"/>
                  <path d="M14 36 L26 15 L47 16 L52 36 M26 15 L33 36 L14 36 M47 16 L51 10 L60 10" fill="none" stroke="{bike_col}" stroke-width="4" stroke-linecap="round"/>
                </g>'''
            else:
                bike_svg = f'''<g transform="translate(62, 54) scale(0.76)">
                  <circle cx="14" cy="36" r="13" fill="#0F172A" stroke="#FACC15" stroke-width="3.5"/>
                  <circle cx="52" cy="36" r="13" fill="#0F172A" stroke="#FACC15" stroke-width="3.5"/>
                  <path d="M14 36 L26 14 L47 15 L52 36 M26 14 L33 36 L14 36 M47 15 L51 9 L62 9" fill="none" stroke="{bike_col}" stroke-width="4.5" stroke-linecap="round"/>
                </g>'''

        shoe_sole = "#FACC15" if run_tier >= 5 else ("#EF4444" if run_tier >= 3 else "#475569")
        shoe_height = 8 if run_tier >= 3 else 6

        medal_badges_svg = ""
        for idx, m in enumerate(earned_medals[:5]):
            cx = 104
            cy = 14 + idx * 14
            medal_badges_svg += f'''
            <g>
              <line x1="{cx-3}" y1="{cy-7}" x2="{cx}" y2="{cy-3}" stroke="#EF4444" stroke-width="1.8"/>
              <line x1="{cx+3}" y1="{cy-7}" x2="{cx}" y2="{cy-3}" stroke="#3B82F6" stroke-width="1.8"/>
              <circle cx="{cx}" cy="{cy}" r="5.5" fill="{m['color']}" stroke="#0F172A" stroke-width="1.2"/>
              <text x="{cx}" y="{cy+2.5}" font-size="5" text-anchor="middle" fill="#0F172A" font-weight="bold">★</text>
            </g>'''

        confetti_svg = ""
        if celebrating:
            confetti_svg = '''
            <g>
              <circle cx="14" cy="14" r="3" fill="#FACC15"/>
              <circle cx="72" cy="16" r="3" fill="#22D3EE"/>
              <rect x="20" y="6" width="5" height="5" fill="#F472B6" transform="rotate(20 20 6)"/>
              <rect x="64" y="8" width="5" height="5" fill="#4ADE80" transform="rotate(-15 64 8)"/>
              <text x="8" y="34" font-size="11" fill="#FDE047">✦</text>
              <text x="68" y="36" font-size="11" fill="#38BDF8">✦</text>
            </g>'''

        mouth_svg = (
            '<path d="M34 42 Q40 49 46 42 Z" fill="#7F1D1D" stroke="#0F172A" stroke-width="1.5"/>'
            if celebrating
            else '<path d="M35 42 Q40 46 45 42" fill="none" stroke="#0F172A" stroke-width="2" stroke-linecap="round"/>'
        )

        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 118 106" width="118" height="106">
          <ellipse cx="40" cy="96" rx="{22 if not celebrating else 16}" ry="4.5" fill="#000000" fill-opacity="0.28"/>
          {bike_svg}
          <g transform="translate(0, {bob_y})">
            <g transform="rotate({right_leg_rot} 44 71)">
              <rect x="40" y="69" width="9" height="19" rx="4.5" fill="#0F172A" stroke="#0F172A" stroke-width="1.5"/>
              <path d="M39 85 L54 85 C56 85, 56 {85+shoe_height}, 52 {85+shoe_height} L39 {85+shoe_height} Z" fill="{shoe_col}" stroke="#0F172A" stroke-width="1.4"/>
              <line x1="39" y1="{84+shoe_height}" x2="54" y2="{84+shoe_height}" stroke="{shoe_sole}" stroke-width="2.5"/>
            </g>
            <g transform="rotate({right_arm_rot} 50 53)">
              <rect x="47" y="51" width="8" height="20" rx="4" fill="#FDE68A" stroke="#0F172A" stroke-width="1.8"/>
            </g>
            <g transform="rotate({left_leg_rot} 35 71)">
              <rect x="31" y="69" width="9" height="19" rx="4.5" fill="{suit_col}" stroke="#0F172A" stroke-width="1.5"/>
              <path d="M30 85 L45 85 C47 85, 47 {85+shoe_height}, 43 {85+shoe_height} L30 {85+shoe_height} Z" fill="{shoe_col}" stroke="#0F172A" stroke-width="1.4"/>
              <line x1="30" y1="{84+shoe_height}" x2="45" y2="{84+shoe_height}" stroke="{shoe_sole}" stroke-width="2.5"/>
            </g>
            <rect x="27" y="48" width="26" height="26" rx="9" fill="{suit_col}" stroke="#0F172A" stroke-width="2.2"/>
            <line x1="40" y1="50" x2="40" y2="72" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="2"/>
            <g transform="rotate({left_arm_rot} 29 53)">
              <rect x="25" y="51" width="8" height="20" rx="4" fill="#FDE68A" stroke="#0F172A" stroke-width="1.8"/>
            </g>
            <circle cx="40" cy="33" r="16.5" fill="#FDE68A" stroke="#0F172A" stroke-width="2.2"/>
            <circle cx="30" cy="39" r="3" fill="#FDA4AF" fill-opacity="0.7"/>
            <circle cx="50" cy="39" r="3" fill="#FDA4AF" fill-opacity="0.7"/>
            <circle cx="34" cy="34" r="2.3" fill="#0F172A"/>
            <circle cx="46" cy="34" r="2.3" fill="#0F172A"/>
            {mouth_svg}
            {eyewear_svg}
            {headgear_svg}
          </g>
          {medal_badges_svg}
          {confetti_svg}
        </svg>'''
        return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("utf-8")

    mascot_img = ft.Image(src=render_mascot_svg(0, False), width=96, height=86, fit=ft.BoxFit.CONTAIN)

    mascot_holder = ft.Container(
        content=mascot_img,
        bgcolor=ft.Colors.with_opacity(0.9, ft.Colors.SURFACE_CONTAINER_HIGHEST),
        border=ft.Border.all(1.5, ft.Colors.CYAN_400),
        border_radius=20,
        padding=ft.Padding.symmetric(horizontal=4, vertical=2),
        shadow=ft.BoxShadow(blur_radius=12, color=ft.Colors.with_opacity(0.35, ft.Colors.CYAN_400)),
        tooltip="Your TriMascot! Medals appear on the right as you earn them.",
    )

    def trigger_celebration():
        mascot_state["celebrate_ticks"] = 6
        mascot_img.src = render_mascot_svg(mascot_state["frame"], True)
        page.update()

    async def animate_mascot():
        while True:
            mascot_state["frame"] = (mascot_state["frame"] + 1) % 4
            celebrating = mascot_state["celebrate_ticks"] > 0
            if celebrating:
                mascot_state["celebrate_ticks"] -= 1
            mascot_img.src = render_mascot_svg(mascot_state["frame"], celebrating)
            try:
                mascot_img.update()
            except Exception:
                break
            await asyncio.sleep(0.28 if celebrating else 0.42)

    # -------------------- PAGE 1: DASHBOARD -------------------- #
    def build_dashboard():
        career = compute_career_totals(data["activities"])
        today_str = datetime.now().strftime("%Y-%m-%d")
        week_ago = datetime.now().date() - timedelta(days=6)

        today_cals = sum(e["calories"] for e in data["calories_log"] if e["date"] == today_str)
        goal = data.get("calorie_goal", 2800)
        cal_progress = min(1.0, today_cals / goal) if goal > 0 else 0

        totals_7d = {"Swim": 0.0, "Bike": 0.0, "Run": 0.0}
        for a in data["activities"]:
            try:
                a_date = datetime.strptime(a["date"], "%Y-%m-%d").date()
                if a_date >= week_ago and a["type"] in totals_7d:
                    totals_7d[a["type"]] += a.get("distance_km", 0.0)
            except ValueError:
                continue

        medal_cards = []
        for m in TIERS:
            earned = (
                career["Swim"] >= m["swim"]
                and career["Bike"] >= m["bike"]
                and career["Run"] >= m["run"]
            )
            progress_pct = min(
                1.0,
                (
                    min(1.0, career["Swim"] / m["swim"])
                    + min(1.0, career["Bike"] / m["bike"])
                    + min(1.0, career["Run"] / m["run"])
                ) / 3.0,
            )
            medal_cards.append(
                ft.Container(
                    padding=10,
                    border_radius=10,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border=ft.Border.all(1.5, m["color"] if earned else ft.Colors.GREY_800),
                    content=ft.Column(
                        spacing=4,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Row(
                                        spacing=6,
                                        controls=[
                                            ft.Icon(ft.Icons.EMOJI_EVENTS, color=m["color"] if earned else ft.Colors.GREY_600, size=20),
                                            ft.Text(f"Tier {m['tier']} • {m['name']}", weight=ft.FontWeight.BOLD, size=13),
                                        ],
                                    ),
                                    ft.Text(
                                        "EARNED" if earned else f"{int(progress_pct * 100)}%",
                                        size=11,
                                        weight=ft.FontWeight.BOLD,
                                        color=m["color"] if earned else ft.Colors.GREY_400,
                                    ),
                                ],
                            ),
                            ft.ProgressBar(value=progress_pct, color=m["color"], bgcolor=ft.Colors.GREY_800),
                            ft.Text(
                                f"Goal: {m['swim']}km Swim • {m['bike']}km Bike • {m['run']}km Run",
                                size=11,
                                color=ft.Colors.GREY_400,
                            ),
                        ],
                    ),
                )
            )

        return ft.ListView(
            spacing=14,
            controls=[
                ft.Text("Triathlon Dashboard", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("7-Day Distance", size=15, weight=ft.FontWeight.W_600),
                ft.Row(
                    spacing=8,
                    controls=[
                        metric_card("Swim", f"{totals_7d['Swim']:.1f} km", ft.Icons.POOL, ft.Colors.CYAN_400),
                        metric_card("Bike", f"{totals_7d['Bike']:.1f} km", ft.Icons.PEDAL_BIKE, ft.Colors.AMBER_400),
                        metric_card("Run", f"{totals_7d['Run']:.1f} km", ft.Icons.DIRECTIONS_RUN, ft.Colors.GREEN_400),
                    ],
                ),
                ft.Container(
                    padding=14,
                    border_radius=14,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text("Today's Calories", size=14, weight=ft.FontWeight.W_600),
                                    ft.Text(f"{today_cals} / {goal} kcal", size=13),
                                ],
                            ),
                            ft.ProgressBar(value=cal_progress, color=ft.Colors.BLUE_400, bgcolor=ft.Colors.GREY_800),
                        ],
                    ),
                ),
                ft.Text("Gear Milestones & Medals (Career Total)", size=15, weight=ft.FontWeight.W_600),
                *medal_cards,
                ft.Container(height=105),
            ],
        )

    def metric_card(title, value, icon, color):
        return ft.Container(
            expand=True,
            padding=10,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=3,
                controls=[
                    ft.Icon(icon, color=color, size=22),
                    ft.Text(title, size=11, color=ft.Colors.GREY_400),
                    ft.Text(value, size=13, weight=ft.FontWeight.BOLD),
                ],
            ),
        )

    # -------------------- PAGE 2: TRAINING LOG -------------------- #
    def build_log():
        type_dd = ft.Dropdown(
            label="Discipline",
            value="Run",
            options=[ft.dropdown.Option("Swim"), ft.dropdown.Option("Bike"), ft.dropdown.Option("Run")],
            width=120,
        )
        dist_field = ft.TextField(label="Distance (km)", width=115, keyboard_type=ft.KeyboardType.NUMBER)
        dur_field = ft.TextField(label="Minutes", width=100, keyboard_type=ft.KeyboardType.NUMBER)
        hr_field = ft.TextField(label="Avg HR (opt.)", width=140, keyboard_type=ft.KeyboardType.NUMBER)

        def add_manual_workout(e):
            try:
                dist = float(dist_field.value or 0)
                dur = float(dur_field.value or 0)
                hr = float(hr_field.value or 0)
                if dur <= 0:
                    show_snack("Please enter workout duration in minutes.", ft.Colors.RED_400)
                    return
                load = estimate_load(type_dd.value, dur, hr)
                data["activities"].insert(0, {
                    "id": f"manual-{datetime.now().timestamp()}",
                    "name": f"Manual {type_dd.value}",
                    "type": type_dd.value,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "distance_km": round(dist, 2),
                    "duration_min": round(dur, 1),
                    "load": load,
                    "source": "Manual",
                })
                save_data(data)
                trigger_celebration()
                show_snack(f"Added {type_dd.value}! Check Style tab for upgraded gear.", ft.Colors.GREEN_400)
                navigate(1)
            except ValueError:
                show_snack("Invalid number entered.", ft.Colors.RED_400)

        activity_cards = [
            ft.Container(
                padding=12,
                border_radius=10,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text(f"{a['type']} • {a['name']}", weight=ft.FontWeight.BOLD, size=14),
                                ft.Text(f"{a['date']} | {a['distance_km']} km | {a['duration_min']} min", size=11, color=ft.Colors.GREY_400),
                            ],
                        ),
                        ft.Text(f"{a['distance_km']} km", weight=ft.FontWeight.BOLD, color=ft.Colors.CYAN_300, size=12),
                    ],
                ),
            )
            for a in data["activities"][:25]
        ]

        return ft.ListView(
            spacing=12,
            controls=[
                ft.Text("Training Log", size=22, weight=ft.FontWeight.BOLD),
                ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            ft.Text("Hit milestone distances to visually upgrade your gear!", size=11, color=ft.Colors.CYAN_200),
                            ft.Row([type_dd, dist_field, dur_field], wrap=True),
                            ft.Row([hr_field, ft.Button("Add Workout", icon=ft.Icons.ADD, on_click=add_manual_workout)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ],
                    ),
                ),
                ft.Text("Recent Activities", size=15, weight=ft.FontWeight.W_600),
                *(activity_cards if activity_cards else [ft.Text("No activities yet.", color=ft.Colors.GREY_400)]),
                ft.Container(height=105),
            ],
        )

    # -------------------- PAGE 3: GARMIN SYNC -------------------- #
    def build_garmin():
        email_field = ft.TextField(label="Garmin Email", keyboard_type=ft.KeyboardType.EMAIL)
        pw_field = ft.TextField(label="Garmin Password", password=True, can_reveal_password=True)
        status_text = ft.Text("Sync to advance your gear tiers & medals!", size=12, color=ft.Colors.GREY_400)

        def map_garmin_type(type_key: str) -> str:
            t = (type_key or "").lower()
            if "swim" in t:
                return "Swim"
            if "cycl" in t or "bik" in t:
                return "Bike"
            if "run" in t:
                return "Run"
            return "Other"

        def sync_garmin_live(e):
            if not email_field.value or not pw_field.value:
                show_snack("Enter your Garmin email and password.", ft.Colors.RED_400)
                return
            try:
                from garminconnect import Garmin
                client = Garmin(email_field.value.strip(), pw_field.value)
                client.login()
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=6)
                activities = client.get_activities_by_date(start_date.isoformat(), end_date.isoformat())

                existing_ids = {str(a["id"]) for a in data["activities"]}
                added = 0
                for act in activities:
                    act_id = str(act.get("activityId"))
                    if act_id in existing_ids:
                        continue
                    sport = map_garmin_type(act.get("activityType", {}).get("typeKey", ""))
                    if sport == "Other":
                        continue
                    dist_km = round((act.get("distance") or 0) / 1000.0, 2)
                    dur_min = round((act.get("duration") or 0) / 60.0, 1)
                    avg_hr = act.get("averageHR") or 0
                    raw_load = act.get("activityTrainingLoad") or act.get("trainingLoad")
                    load = int(round(raw_load)) if raw_load else estimate_load(sport, dur_min, avg_hr)
                    act_date = act.get("startTimeLocal", datetime.now().strftime("%Y-%m-%d"))[:10]

                    data["activities"].insert(0, {
                        "id": act_id,
                        "name": act.get("activityName", sport),
                        "type": sport,
                        "date": act_date,
                        "distance_km": dist_km,
                        "duration_min": dur_min,
                        "load": load,
                        "source": "Garmin",
                    })
                    added += 1

                save_data(data)
                if added > 0:
                    trigger_celebration()
                status_text.value = f"Synced {added} activities!"
                status_text.color = ft.Colors.GREEN_400
                page.update()
            except Exception as ex:
                status_text.value = f"Sync failed: {ex}"
                status_text.color = ft.Colors.RED_400
                page.update()

        def sync_demo_data(e):
            today = datetime.now().date()
            samples = [
                ("demo-1", "Morning Pool Intervals", "Swim", 0, 2.5, 50, 62),
                ("demo-2", "Z2 Coastal Ride", "Bike", 1, 65.0, 130, 118),
                ("demo-3", "Brick Threshold Run", "Run", 2, 10.0, 48, 84),
                ("demo-4", "Recovery Swim", "Swim", 3, 1.8, 38, 42),
                ("demo-5", "Long Endurance Ride", "Bike", 5, 92.0, 185, 165),
            ]
            existing_ids = {str(a["id"]) for a in data["activities"]}
            added = 0
            for sid, name, sport, days_ago, dist, dur, load in samples:
                if sid not in existing_ids:
                    data["activities"].insert(0, {
                        "id": sid, "name": name, "type": sport,
                        "date": (today - timedelta(days=days_ago)).isoformat(),
                        "distance_km": dist, "duration_min": dur, "load": load, "source": "Garmin (Demo)",
                    })
                    added += 1
            save_data(data)
            if added > 0:
                trigger_celebration()
            status_text.value = f"Loaded {added} demo workouts! Your gear & medals upgraded."
            status_text.color = ft.Colors.GREEN_400
            show_snack(f"Loaded {added} demo workouts!", ft.Colors.GREEN_400)
            page.update()

        return ft.ListView(
            spacing=14,
            controls=[
                ft.Text("Garmin Connect Sync", size=22, weight=ft.FontWeight.BOLD),
                ft.Container(
                    padding=16,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            email_field,
                            pw_field,
                            ft.Button("Sync Last 7 Days from Garmin", icon=ft.Icons.SYNC, on_click=sync_garmin_live, width=360),
                            ft.OutlinedButton("Load Demo Garmin Activities", icon=ft.Icons.SCIENCE, on_click=sync_demo_data, width=360),
                            status_text,
                        ],
                    ),
                ),
                ft.Container(height=105),
            ],
        )

    # -------------------- PAGE 4: CALORIES -------------------- #
    def build_calories():
        today_str = datetime.now().strftime("%Y-%m-%d")
        goal_field = ft.TextField(label="Daily Target (kcal)", value=str(data.get("calorie_goal", 2800)), keyboard_type=ft.KeyboardType.NUMBER, width=190)
        meal_field = ft.TextField(label="Meal / Snack", expand=True)
        cal_field = ft.TextField(label="kcal", width=95, keyboard_type=ft.KeyboardType.NUMBER)

        def save_goal(e):
            try:
                data["calorie_goal"] = int(goal_field.value)
                save_data(data)
                navigate(3)
            except ValueError:
                show_snack("Enter a valid number.", ft.Colors.RED_400)

        def add_meal(e):
            try:
                cals = int(cal_field.value)
                name = meal_field.value.strip() or "Meal"
                data["calories_log"].insert(0, {"id": str(datetime.now().timestamp()), "date": today_str, "time": datetime.now().strftime("%H:%M"), "name": name, "calories": cals})
                save_data(data)
                navigate(3)
            except ValueError:
                show_snack("Enter a valid calorie number.", ft.Colors.RED_400)

        def delete_meal(entry_id):
            data["calories_log"] = [x for x in data["calories_log"] if x["id"] != entry_id]
            save_data(data)
            navigate(3)

        today_entries = [x for x in data["calories_log"] if x["date"] == today_str]
        total_in = sum(x["calories"] for x in today_entries)
        goal = data.get("calorie_goal", 2800)

        entry_rows = [
            ft.Container(
                padding=10, border_radius=10, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column(spacing=2, controls=[ft.Text(x["name"], weight=ft.FontWeight.W_600), ft.Text(x["time"], size=11, color=ft.Colors.GREY_400)]),
                        ft.Row(controls=[
                            ft.Text(f"{x['calories']} kcal", weight=ft.FontWeight.BOLD),
                            ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_300, icon_size=18, on_click=lambda e, eid=x["id"]: delete_meal(eid)),
                        ]),
                    ],
                ),
            )
            for x in today_entries
        ]

        return ft.ListView(
            spacing=12,
            controls=[
                ft.Text("Daily Nutrition", size=22, weight=ft.FontWeight.BOLD),
                ft.Container(
                    padding=14, border_radius=12, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(spacing=8, controls=[
                        ft.Row([goal_field, ft.Button("Save", on_click=save_goal)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.ProgressBar(value=min(1.0, total_in / goal) if goal > 0 else 0, color=ft.Colors.BLUE_400, bgcolor=ft.Colors.GREY_800),
                        ft.Text(f"Consumed: {total_in} kcal | Remaining: {max(0, goal - total_in)} kcal", size=12),
                    ]),
                ),
                ft.Container(
                    padding=14, border_radius=12, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(spacing=8, controls=[
                        ft.Row([meal_field, cal_field]),
                        ft.Button("Add Meal", icon=ft.Icons.RESTAURANT, on_click=add_meal, width=360),
                    ]),
                ),
                *(entry_rows if entry_rows else [ft.Text("No meals logged today.", color=ft.Colors.GREY_400)]),
                ft.Container(height=105),
            ],
        )

    # -------------------- PAGE 5: MIX & MATCH STYLE -------------------- #
    def build_style():
        career = compute_career_totals(data["activities"])
        swim_tier = get_discipline_tier("Swim", career["Swim"])
        bike_tier = get_discipline_tier("Bike", career["Bike"])
        run_tier = get_discipline_tier("Run", career["Run"])

        def set_equipped(slot: str, value):
            data["equipped"][slot] = value
            save_data(data)
            trigger_celebration()
            navigate(4)

        def set_color(part: str, hex_col: str):
            data["gear_colors"][part] = hex_col
            save_data(data)
            trigger_celebration()
            navigate(4)

        def color_row(part: str):
            current = data["gear_colors"][part]
            return ft.Row(
                spacing=8,
                wrap=True,
                controls=[
                    ft.Container(
                        width=28,
                        height=28,
                        border_radius=14,
                        bgcolor=c["hex"],
                        border=ft.Border.all(2.5, ft.Colors.WHITE if c["hex"] == current else ft.Colors.TRANSPARENT),
                        on_click=lambda e, p=part, hx=c["hex"]: set_color(p, hx),
                        tooltip=c["name"],
                    )
                    for c in COLOR_PALETTE
                ],
            )

        def choice_row(slot: str, options):
            current = data["equipped"].get(slot)
            return ft.Row(
                spacing=6,
                wrap=True,
                controls=[
                    ft.Button(
                        opt,
                        bgcolor=ft.Colors.CYAN_700 if current == opt else ft.Colors.GREY_800,
                        on_click=lambda e, s=slot, o=opt: set_equipped(s, o),
                    )
                    for opt in options
                ],
            )

        return ft.ListView(
            spacing=12,
            controls=[
                ft.Text("Mix & Match Style", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(
                    f"Tiers — Swim: T{swim_tier}/5 • Bike: T{bike_tier}/5 • Run: T{run_tier}/5",
                    size=12,
                    color=ft.Colors.CYAN_300,
                ),
                ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(spacing=8, controls=[
                        ft.Text("Headgear (Cap / Helmet)", weight=ft.FontWeight.BOLD, size=14),
                        choice_row("headgear", ["None", "Swim", "Bike", "Run"]),
                        color_row("headgear"),
                    ]),
                ),
                ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(spacing=8, controls=[
                        ft.Text("Eyewear (Goggles / Shades)", weight=ft.FontWeight.BOLD, size=14),
                        choice_row("eyewear", ["None", "Swim", "Bike", "Run"]),
                        color_row("eyewear"),
                    ]),
                ),
                ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(spacing=8, controls=[
                        ft.Text("Tri-Suit Color", weight=ft.FontWeight.BOLD, size=14),
                        color_row("suit"),
                    ]),
                ),
                ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(spacing=8, controls=[
                        ft.Text("Running Shoes Color", weight=ft.FontWeight.BOLD, size=14),
                        color_row("shoes"),
                    ]),
                ),
                ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Column(spacing=8, controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("Bike", weight=ft.FontWeight.BOLD, size=14),
                                ft.Switch(
                                    label="Show",
                                    value=bool(data["equipped"].get("bike", True)),
                                    on_change=lambda e: set_equipped("bike", e.control.value),
                                ),
                            ],
                        ),
                        color_row("bike"),
                    ]),
                ),
                ft.Container(height=105),
            ],
        )

    # -------------------- NAVIGATION -------------------- #
    builders = [build_dashboard, build_log, build_garmin, build_calories, build_style]

    def navigate(index: int):
        nav_bar.selected_index = index
        content.content = builders[index]()
        page.update()

    nav_bar = ft.NavigationBar(
        selected_index=0,
        on_change=lambda e: navigate(e.control.selected_index),
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.DASHBOARD, label="Home"),
            ft.NavigationBarDestination(icon=ft.Icons.LIST_ALT, label="Log"),
            ft.NavigationBarDestination(icon=ft.Icons.SYNC, label="Garmin"),
            ft.NavigationBarDestination(icon=ft.Icons.LOCAL_FIRE_DEPARTMENT, label="Calories"),
            ft.NavigationBarDestination(icon=ft.Icons.STYLE, label="Style"),
        ],
    )

    main_stack = ft.Stack(
        expand=True,
        controls=[
            content,
            ft.Container(content=mascot_holder, right=14, bottom=12),
        ],
    )

    page.add(main_stack, nav_bar)
    navigate(0)
    page.run_task(animate_mascot)


port = int(os.environ.get("PORT", 8000))
host = "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
ft.run(main, view=ft.AppView.WEB_BROWSER, host=host, port=port)