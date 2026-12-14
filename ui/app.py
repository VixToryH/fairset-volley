import flet as ft
from core.database import (
    add_player,
    create_database,
    delete_player,
    get_matches,
    get_players,
    record_completed_match,
)
from core.models import Match
from core.team_balancer import balance_teams, improve_teams_with_swaps

POSITION_LABELS = {
    "SETTER": "Зв'язуючий (SETTER)",
    "OUTSIDE": "Догравальник (OUTSIDE)",
    "MIDDLE": "Центральний (MIDDLE)",
    "OPPOSITE": "Діагональний (OPPOSITE)",
    "LIBERO": "Ліберо (LIBERO)",
}

POSITION_SHORT = {
    "SETTER": "Зв'язуючий",
    "OUTSIDE": "Догравальник",
    "MIDDLE": "Центральний",
    "OPPOSITE": "Діагональний",
    "LIBERO": "Ліберо",
}

BG_GLASS = "#0E1A38A6"
BG_GLASS_ALT = "#16254AC0"
BORDER_GLASS = "#38BDF838"
BORDER_ACTIVE = "#F5B700"
ACCENT_GOLD = "#F5B700"
ACCENT_SKY = "#38BDF8"
TEXT_PRIMARY = "#F8FAFC"
TEXT_MUTED = "#94A3B8"
SUCCESS_GREEN = "#22C55E"
DANGER_RED = "#F87171"


def glass_card(content, padding=18, border_color=BORDER_GLASS):
    return ft.Container(
        padding=padding,
        border_radius=16,
        bgcolor=BG_GLASS,
        border=ft.Border.all(1.2, border_color),
        blur=ft.Blur(14, 14),
        content=content,
    )


def section_title(title: str, badge_text: str | None = None, is_mobile: bool = False):
    controls = [
        ft.Container(
            width=5,
            height=24 if is_mobile else 28,
            border_radius=3,
            bgcolor=ACCENT_GOLD,
        ),
        ft.Text(
            title,
            size=20 if is_mobile else 26,
            weight=ft.FontWeight.BOLD,
            color=TEXT_PRIMARY,
        ),
    ]
    row_controls = [ft.Row(spacing=10, controls=controls)]
    if badge_text:
        row_controls.append(
            ft.Container(
                padding=ft.Padding(left=14, right=14, top=5, bottom=5),
                border_radius=20,
                bgcolor=BG_GLASS_ALT,
                border=ft.Border.all(1, BORDER_GLASS),
                blur=ft.Blur(8, 8),
                content=ft.Text(
                    badge_text,
                    size=13 if is_mobile else 15,
                    weight=ft.FontWeight.W_600,
                    color=ACCENT_GOLD,
                ),
            )
        )
    return ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        wrap=True,
        spacing=10,
        run_spacing=8,
        controls=row_controls,
    )


def build_arena_background():
    return ft.Stack(
        expand=True,
        controls=[
            ft.Image(
                src="arena_bg.png",
                fit=ft.BoxFit.COVER,
                expand=True,
            ),
            ft.Container(
                expand=True,
                bgcolor="#04081455",
            ),
        ],
    )


def app(page: ft.Page):
    create_database()

    page.title = "FairSet — Формування волейбольних команд"
    page.window.width = 1220
    page.window.height = 820
    page.padding = 0
    page.bgcolor = "#040814"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(
        color_scheme_seed=ACCENT_GOLD,
        font_family="Segoe UI",
    )

    current_tab = 0

    def is_mobile_screen() -> bool:
        w = page.width or 1200
        return w < 700

    def get_container_width() -> float:
        w = page.width or 1200
        return min(w, 1160)

    content_area = ft.Container(
        width=get_container_width(),
        padding=ft.Padding(left=14, right=14, top=18, bottom=28),
    )

    header_inner = ft.Container(
        width=get_container_width(),
        padding=ft.Padding(left=14, right=14, top=0, bottom=0),
    )

    def open_player_stats_dialog(player: dict):
        games = player["games"]
        wins = player["wins"]
        losses = player["losses"]
        win_rate = f"{(player['wins'] / player['games'] * 100):.0f}%" if player["games"] > 0 else "—"

        primary = POSITION_LABELS.get(player["primary_position"], player["primary_position"])
        secondary = (
            POSITION_LABELS.get(player["secondary_position"], player["secondary_position"])
            if player["secondary_position"]
            else "Не вказано"
        )

        def close_dialog(e):
            dialog.open = False
            page.update()

        dialog_width = min((page.width or 480) - 48, 460)

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor="#0E172A",
            title=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.PERSON, color=ACCENT_GOLD, size=24),
                    ft.Text(
                        f"Статистика: {player['name']}",
                        size=18 if is_mobile_screen() else 20,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                        expand=True,
                    ),
                ],
            ),
            content=ft.Container(
                width=dialog_width,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        ft.Divider(color=BORDER_GLASS),
                        ft.Text(f"ID гравця: {player['id']}", size=14, color=TEXT_MUTED),
                        ft.Text(f"Основна позиція: {primary}", size=14, color=TEXT_PRIMARY),
                        ft.Text(f"Додаткова позиція: {secondary}", size=14, color=TEXT_PRIMARY),
                        ft.Text(f"Стартовий рівень (1–10): {player['declared_level']}", size=14, color=TEXT_PRIMARY),
                        ft.Divider(color=BORDER_GLASS),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_AROUND,
                            controls=[
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text("Рейтинг", size=13, color=TEXT_MUTED),
                                        ft.Text(
                                            f"{player['mu']:.1f}",
                                            size=22,
                                            weight=ft.FontWeight.BOLD,
                                            color=ACCENT_GOLD,
                                        ),
                                    ],
                                ),
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text("Похибка (σ)", size=13, color=TEXT_MUTED),
                                        ft.Text(
                                            f"{player['sigma']:.2f}",
                                            size=22,
                                            weight=ft.FontWeight.BOLD,
                                            color=ACCENT_SKY,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        ft.Divider(color=BORDER_GLASS),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_AROUND,
                            controls=[
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text("Матчів", size=13, color=TEXT_MUTED),
                                        ft.Text(str(games), size=18, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                    ],
                                ),
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text("Перемог", size=13, color=TEXT_MUTED),
                                        ft.Text(
                                            str(wins),
                                            size=18,
                                            weight=ft.FontWeight.BOLD,
                                            color=SUCCESS_GREEN,
                                        ),
                                    ],
                                ),
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text("Поразок", size=13, color=TEXT_MUTED),
                                        ft.Text(
                                            str(losses),
                                            size=18,
                                            weight=ft.FontWeight.BOLD,
                                            color=DANGER_RED,
                                        ),
                                    ],
                                ),
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text("Ефект.", size=13, color=TEXT_MUTED),
                                        ft.Text(win_rate, size=18, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ),
            actions=[
                ft.TextButton(
                    "Закрити",
                    style=ft.ButtonStyle(
                        color=ACCENT_GOLD,
                        text_style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD),
                    ),
                    on_click=close_dialog,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def open_delete_player_dialog(player: dict):
        error_text = ft.Text("", size=13, color=DANGER_RED)

        def close_dialog(e):
            dialog.open = False
            page.update()

        def confirm_delete(e):
            try:
                delete_player(player["id"])
            except ValueError as err:
                error_text.value = str(err)
                page.update()
                return

            dialog.open = False
            show_players_view()

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor="#0E172A",
            title=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=DANGER_RED, size=24),
                    ft.Text(
                        "Видалити гравця?",
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                ],
            ),
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    ft.Text(
                        f"Ви дійсно хочете видалити гравця «{player['name']}» із бази клубу?",
                        size=15,
                        color=TEXT_PRIMARY,
                    ),
                    error_text,
                ],
            ),
            actions=[
                ft.TextButton(
                    "Скасувати",
                    style=ft.ButtonStyle(color=TEXT_MUTED),
                    on_click=close_dialog,
                ),
                ft.FilledButton(
                    "Видалити",
                    bgcolor=DANGER_RED,
                    color="#000000",
                    on_click=confirm_delete,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def show_players_view():
        mobile = is_mobile_screen()

        name_field = ft.TextField(
            label="Ім'я гравця",
            hint_text="Наприклад: Олена",
            text_size=15,
            label_style=ft.TextStyle(size=14, color=TEXT_MUTED),
            filled=True,
            fill_color="#111C33",
            bgcolor="#111C33",
            border_color="#3B4D70",
            focused_border_color=BORDER_ACTIVE,
        )

        primary_dropdown = ft.Dropdown(
            label="Основна позиція",
            expand=True,
            text_size=15,
            label_style=ft.TextStyle(size=14, color=TEXT_MUTED),
            filled=True,
            fill_color="#111C33",
            bgcolor="#111C33",
            border_color="#3B4D70",
            focused_border_color=BORDER_ACTIVE,
            options=[
                ft.dropdown.Option(key=code, text=label)
                for code, label in POSITION_LABELS.items()
            ],
        )

        secondary_dropdown = ft.Dropdown(
            label="Додаткова позиція",
            expand=True,
            value="",
            text_size=15,
            label_style=ft.TextStyle(size=14, color=TEXT_MUTED),
            filled=True,
            fill_color="#111C33",
            bgcolor="#111C33",
            border_color="#3B4D70",
            focused_border_color=BORDER_ACTIVE,
            options=[ft.dropdown.Option(key="", text="Немає")]
            + [
                ft.dropdown.Option(key=code, text=label)
                for code, label in POSITION_LABELS.items()
            ],
        )

        level_dropdown = ft.Dropdown(
            label="Рівень (1–10)",
            expand=True,
            value="5",
            text_size=15,
            label_style=ft.TextStyle(size=14, color=TEXT_MUTED),
            filled=True,
            fill_color="#111C33",
            bgcolor="#111C33",
            border_color="#3B4D70",
            focused_border_color=BORDER_ACTIVE,
            options=[
                ft.dropdown.Option(key=str(lvl), text=str(lvl))
                for lvl in range(1, 11)
            ],
        )

        status_text = ft.Text("", size=14, weight=ft.FontWeight.W_600)

        def handle_add_player(e):
            name = (name_field.value or "").strip()
            primary = primary_dropdown.value
            secondary = secondary_dropdown.value or None
            level = int(level_dropdown.value or 5)

            if not name:
                status_text.value = "Введіть ім'я гравця."
                status_text.color = DANGER_RED
                page.update()
                return

            if not primary:
                status_text.value = "Оберіть основну позицію."
                status_text.color = DANGER_RED
                page.update()
                return

            try:
                add_player(
                    name=name,
                    primary_position=primary,
                    declared_level=level,
                    secondary_position=secondary,
                )
            except ValueError as err:
                status_text.value = str(err)
                status_text.color = DANGER_RED
                page.update()
                return

            show_players_view()

        add_button = ft.FilledButton(
            "Додати",
            icon=ft.Icons.PERSON_ADD,
            height=50,
            expand=True,
            style=ft.ButtonStyle(
                bgcolor=ACCENT_GOLD,
                color="#000000",
                shape=ft.RoundedRectangleBorder(radius=10),
                text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=15),
            ),
            on_click=handle_add_player,
        )

        add_form_card = glass_card(
            ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Icon(ft.Icons.PERSON_ADD_ALT_1, size=20, color=ACCENT_GOLD),
                            ft.Text(
                                "Додати нового гравця",
                                size=17 if mobile else 18,
                                weight=ft.FontWeight.W_600,
                                color=TEXT_PRIMARY,
                            ),
                        ],
                    ),
                    ft.ResponsiveRow(
                        spacing=12,
                        run_spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(col={"xs": 12, "sm": 6, "md": 3}, content=name_field),
                            ft.Container(col={"xs": 12, "sm": 6, "md": 3}, content=primary_dropdown),
                            ft.Container(col={"xs": 12, "sm": 6, "md": 3}, content=secondary_dropdown),
                            ft.Container(col={"xs": 6, "sm": 3, "md": 1.5}, content=level_dropdown),
                            ft.Container(col={"xs": 6, "sm": 3, "md": 1.5}, content=add_button),
                        ],
                    ),
                    status_text,
                ],
            ),
            padding=16 if mobile else 20,
        )

        players = get_players()

        if not players:
            players_widget = glass_card(
                ft.Text(
                    "У базі даних поки немає жодного гравця. Додайте учасників вище, щоб розпочати гру!",
                    size=15,
                    color=TEXT_MUTED,
                )
            )
        else:
            rows = []
            for p in players:
                primary = POSITION_LABELS.get(p["primary_position"], p["primary_position"])
                secondary = (
                    POSITION_LABELS.get(p["secondary_position"], p["secondary_position"])
                    if p["secondary_position"]
                    else "—"
                )
                win_rate = f"{(p['wins'] / p['games'] * 100):.0f}%" if p["games"] > 0 else "—"
                matches_summary = f"{p['games']} ({p['wins']} / {p['losses']})"

                rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(p["id"]), size=14, color=TEXT_MUTED)),
                            ft.DataCell(ft.Text(p["name"], size=14, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY)),
                            ft.DataCell(ft.Text(primary, size=14, color=TEXT_PRIMARY)),
                            ft.DataCell(ft.Text(secondary, size=14, color=TEXT_MUTED)),
                            ft.DataCell(
                                ft.Text(
                                    f"{p['mu']:.1f}",
                                    size=14,
                                    weight=ft.FontWeight.BOLD,
                                    color=ACCENT_GOLD,
                                )
                            ),
                            ft.DataCell(ft.Text(f"{p['sigma']:.2f}", size=14, color=ACCENT_SKY)),
                            ft.DataCell(ft.Text(matches_summary, size=14, color=TEXT_PRIMARY)),
                            ft.DataCell(ft.Text(win_rate, size=14, weight=ft.FontWeight.W_600, color=TEXT_PRIMARY)),
                            ft.DataCell(
                                ft.Row(
                                    spacing=2,
                                    controls=[
                                        ft.IconButton(
                                            icon=ft.Icons.BAR_CHART,
                                            icon_size=21,
                                            icon_color=ACCENT_GOLD,
                                            tooltip="Детальна статистика",
                                            on_click=lambda e, pl=p: open_player_stats_dialog(pl),
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            icon_size=21,
                                            icon_color=DANGER_RED,
                                            tooltip="Видалити гравця",
                                            on_click=lambda e, pl=p: open_delete_player_dialog(pl),
                                        ),
                                    ],
                                )
                            ),
                        ]
                    )
                )

            data_table = ft.DataTable(
                column_spacing=20,
                data_row_min_height=50,
                heading_row_height=52,
                heading_row_color="#1E293B70",
                divider_thickness=1,
                columns=[
                    ft.DataColumn(ft.Text("ID", size=14, color=TEXT_MUTED, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Ім'я", size=14, color=TEXT_PRIMARY, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Основна позиція", size=14, color=TEXT_PRIMARY, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Додаткова позиція", size=14, color=TEXT_PRIMARY, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Рейтинг", size=14, color=ACCENT_GOLD, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Похибка", size=14, color=ACCENT_SKY, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Матчі (П / Пр)", size=14, color=TEXT_PRIMARY, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Ефективність", size=14, color=TEXT_PRIMARY, weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Дії", size=14, color=TEXT_PRIMARY, weight=ft.FontWeight.BOLD)),
                ],
                rows=rows,
            )

            players_widget = glass_card(
                ft.Row(
                    scroll=ft.ScrollMode.AUTO,
                    controls=[data_table],
                ),
                padding=4,
            )

        content_area.content = ft.Column(
            spacing=16,
            controls=[
                section_title("Склад клубу та рейтинги", f"Гравців у базі: {len(players)}", is_mobile=mobile),
                add_form_card,
                players_widget,
            ],
        )
        page.update()

    def show_team_builder_view():
        mobile = is_mobile_screen()
        players = get_players()
        selected_ids: set[int] = set()
        current_teams: dict | None = None

        team_size_dropdown = ft.Dropdown(
            label="Формат команд",
            width=250 if mobile else 265,
            value="2",
            text_size=15,
            label_style=ft.TextStyle(size=14, color=TEXT_MUTED),
            filled=True,
            fill_color="#111C33",
            bgcolor="#111C33",
            border_color="#3B4D70",
            focused_border_color=BORDER_ACTIVE,
            options=[
                ft.dropdown.Option(key="2", text="2 × 2 (пляжний / міні)"),
                ft.dropdown.Option(key="3", text="3 × 3"),
                ft.dropdown.Option(key="4", text="4 × 4"),
                ft.dropdown.Option(key="6", text="6 × 6 (класичний)"),
            ],
        )

        selection_counter = ft.Text(size=15, weight=ft.FontWeight.BOLD)
        build_status = ft.Text("", size=14, weight=ft.FontWeight.W_600)
        teams_result_container = ft.Container()
        checkboxes: list[ft.Checkbox] = []

        def update_selection_counter():
            team_size = int(team_size_dropdown.value or 2)
            required = team_size * 2
            count = len(selected_ids)
            selection_counter.value = f"Обрано гравців: {count} із {required} необхідних"
            if count == required:
                selection_counter.color = SUCCESS_GREEN
            elif count > required:
                selection_counter.color = DANGER_RED
            else:
                selection_counter.color = ACCENT_GOLD

        def on_checkbox_change(e, player_id: int):
            if e.control.value:
                selected_ids.add(player_id)
            else:
                selected_ids.discard(player_id)
            update_selection_counter()
            page.update()

        def on_team_size_change(e):
            update_selection_counter()
            page.update()

        def select_all_players(e):
            for cb, p in zip(checkboxes, players):
                cb.value = True
                selected_ids.add(p["id"])
            update_selection_counter()
            page.update()

        def clear_selection(e):
            for cb in checkboxes:
                cb.value = False
            selected_ids.clear()
            update_selection_counter()
            page.update()

        def render_teams_cards(teams_data: dict):
            roster_a = teams_data["A"]
            roster_b = teams_data["B"]

            sum_a = sum(m["player"]["mu"] for m in roster_a)
            sum_b = sum(m["player"]["mu"] for m in roster_b)
            avg_a = sum_a / len(roster_a) if roster_a else 0.0
            avg_b = sum_b / len(roster_b) if roster_b else 0.0
            rating_diff = abs(sum_a - sum_b)

            match_status_text = ft.Text("", size=14, weight=ft.FontWeight.W_600)

            def handle_save_winner(winner: str):
                try:
                    match_obj = Match(teams=teams_data)
                    match_obj.winner = winner
                    record_completed_match(match_obj)
                except Exception as err:
                    match_status_text.value = f"Помилка збереження матчу: {err}"
                    match_status_text.color = DANGER_RED
                    page.update()
                    return

                btn_win_a.disabled = True
                btn_win_b.disabled = True
                winner_label = "Команда A" if winner == "A" else "Команда B"
                match_status_text.value = (
                    f"Результат збережено! Перемогла {winner_label}. Рейтинги гравців оновлено."
                )
                match_status_text.color = SUCCESS_GREEN
                page.update()

            def build_team_column(
                title: str,
                roster: list[dict],
                total_rating: float,
                mean_rating: float,
                accent_color: str,
            ):
                player_rows = []
                for idx, member in enumerate(roster, start=1):
                    p = member["player"]
                    assigned_pos = member.get("position", p["primary_position"])
                    pos_label = POSITION_SHORT.get(assigned_pos, assigned_pos)

                    player_rows.append(
                        ft.Container(
                            padding=ft.Padding(left=12, right=12, top=10, bottom=10),
                            border_radius=8,
                            bgcolor="#0A0F1D99",
                            border=ft.Border.all(1, BORDER_GLASS),
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                wrap=True,
                                spacing=8,
                                controls=[
                                    ft.Text(
                                        f"{idx}. {p['name']}",
                                        size=15,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT_PRIMARY,
                                    ),
                                    ft.Text(
                                        f"{pos_label}  •  Рейтинг: {p['mu']:.1f}",
                                        size=13,
                                        color=TEXT_MUTED,
                                    ),
                                ],
                            ),
                        )
                    )

                return ft.Container(
                    padding=16,
                    border_radius=12,
                    bgcolor="#1E293B60",
                    border=ft.Border.all(1.5, accent_color),
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                wrap=True,
                                spacing=8,
                                controls=[
                                    ft.Row(
                                        spacing=8,
                                        controls=[
                                            ft.Icon(ft.Icons.SHIELD, size=20, color=accent_color),
                                            ft.Text(title, size=18, weight=ft.FontWeight.BOLD, color=accent_color),
                                        ],
                                    ),
                                    ft.Text(
                                        f"Загальний: {total_rating:.1f} (сер. {mean_rating:.1f})",
                                        size=13,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT_PRIMARY,
                                    ),
                                ],
                            ),
                            ft.Divider(color=BORDER_GLASS),
                            ft.Column(spacing=8, controls=player_rows),
                        ],
                    ),
                )

            btn_win_a = ft.FilledButton(
                "Перемогла Команда A",
                icon=ft.Icons.EMOJI_EVENTS,
                height=46,
                style=ft.ButtonStyle(
                    bgcolor=ACCENT_SKY,
                    color="#000000",
                    text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=14),
                ),
                on_click=lambda e: handle_save_winner("A"),
            )
            btn_win_b = ft.FilledButton(
                "Перемогла Команда B",
                icon=ft.Icons.EMOJI_EVENTS,
                height=46,
                style=ft.ButtonStyle(
                    bgcolor=ACCENT_GOLD,
                    color="#000000",
                    text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=14),
                ),
                on_click=lambda e: handle_save_winner("B"),
            )

            return glass_card(
                ft.Column(
                    spacing=14,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            wrap=True,
                            spacing=10,
                            controls=[
                                ft.Text(
                                    "3. Сформовані склади команд",
                                    size=17,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXT_PRIMARY,
                                ),
                                ft.Container(
                                    padding=ft.Padding(left=12, right=12, top=6, bottom=6),
                                    border_radius=16,
                                    bgcolor="#0A0F1D99",
                                    border=ft.Border.all(1, BORDER_GLASS),
                                    content=ft.Text(
                                        f"Різниця в рейтингу: {rating_diff:.1f}",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color=ACCENT_GOLD,
                                    ),
                                ),
                            ],
                        ),
                        ft.ResponsiveRow(
                            spacing=14,
                            run_spacing=14,
                            controls=[
                                ft.Container(
                                    col={"xs": 12, "md": 6},
                                    content=build_team_column("Команда A", roster_a, sum_a, avg_a, ACCENT_SKY),
                                ),
                                ft.Container(
                                    col={"xs": 12, "md": 6},
                                    content=build_team_column("Команда B", roster_b, sum_b, avg_b, ACCENT_GOLD),
                                ),
                            ],
                        ),
                        ft.Divider(color=BORDER_GLASS),
                        ft.Text(
                            "Зафіксувати результат матчу:",
                            size=15,
                            weight=ft.FontWeight.W_600,
                            color=TEXT_PRIMARY,
                        ),
                        ft.Row(
                            spacing=12,
                            run_spacing=10,
                            wrap=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                btn_win_a,
                                btn_win_b,
                                match_status_text,
                            ],
                        ),
                    ],
                ),
                padding=16 if mobile else 20,
            )

        def handle_build_teams(e):
            nonlocal current_teams
            team_size = int(team_size_dropdown.value or 2)
            required = team_size * 2

            if len(selected_ids) != required:
                build_status.value = (
                    f"Для формату {team_size}×{team_size} потрібно обрати рівно {required} гравців "
                    f"(зараз обрано {len(selected_ids)})."
                )
                build_status.color = DANGER_RED
                teams_result_container.content = None
                page.update()
                return

            selected_players = [p for p in players if p["id"] in selected_ids]

            try:
                initial_teams = balance_teams(selected_players, team_size=team_size)
                current_teams = improve_teams_with_swaps(initial_teams)
            except ValueError as err:
                build_status.value = str(err)
                build_status.color = DANGER_RED
                teams_result_container.content = None
                page.update()
                return

            build_status.value = "Збалансовані команди успішно сформовано!"
            build_status.color = SUCCESS_GREEN
            teams_result_container.content = render_teams_cards(current_teams)
            page.update()

        team_size_dropdown.on_change = on_team_size_change
        update_selection_counter()

        if not players:
            players_selector_widget = ft.Text(
                "У базі даних ще немає гравців. Спочатку додайте їх на вкладці «Гравці».",
                size=15,
                color=TEXT_MUTED,
            )
        else:
            player_items = []
            for p in players:
                pos_text = POSITION_SHORT.get(p["primary_position"], p["primary_position"])
                if p["secondary_position"]:
                    sec_short = POSITION_SHORT.get(p["secondary_position"], p["secondary_position"])
                    pos_text += f" / {sec_short}"

                cb = ft.Checkbox(
                    label=f"{p['name']}  •  {pos_text}  •  Рейтинг: {p['mu']:.1f}",
                    label_style=ft.TextStyle(size=14 if mobile else 15, color=TEXT_PRIMARY),
                    value=False,
                    active_color=ACCENT_GOLD,
                    check_color="#000000",
                    on_change=lambda e, pid=p["id"]: on_checkbox_change(e, pid),
                )
                checkboxes.append(cb)
                player_items.append(
                    ft.Container(
                        padding=ft.Padding(left=8, right=8, top=4, bottom=4),
                        border_radius=8,
                        bgcolor="#0A0F1D99",
                        content=cb,
                    )
                )

            players_selector_widget = ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        wrap=True,
                        spacing=10,
                        run_spacing=8,
                        controls=[
                            selection_counter,
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.OutlinedButton(
                                        "Обрати всіх",
                                        icon=ft.Icons.SELECT_ALL,
                                        style=ft.ButtonStyle(
                                            color=ACCENT_SKY,
                                            text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_600),
                                        ),
                                        on_click=select_all_players,
                                    ),
                                    ft.OutlinedButton(
                                        "Очистити",
                                        icon=ft.Icons.CLEAR_ALL,
                                        style=ft.ButtonStyle(
                                            color=TEXT_MUTED,
                                            text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_600),
                                        ),
                                        on_click=clear_selection,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Divider(color=BORDER_GLASS),
                    ft.Column(spacing=8, controls=player_items),
                ],
            )

        setup_card = glass_card(
            ft.Column(
                spacing=12,
                controls=[
                    ft.Text("1. Налаштування формату матчу", size=17, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                    ft.Row(
                        spacing=16,
                        run_spacing=10,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            team_size_dropdown,
                            ft.Text(
                                "Оберіть розмір однієї команди (для гри потрібно вдвічі більше гравців).",
                                size=14,
                                color=TEXT_MUTED,
                            ),
                        ],
                    ),
                ],
            ),
            padding=16 if mobile else 20,
        )

        selection_card = glass_card(
            ft.Column(
                spacing=12,
                controls=[
                    ft.Text("2. Вибір учасників матчу", size=17, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                    players_selector_widget,
                    ft.Divider(color=BORDER_GLASS),
                    ft.Row(
                        spacing=14,
                        run_spacing=10,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.FilledButton(
                                "Сформувати команди",
                                icon=ft.Icons.AUTO_AWESOME,
                                height=48,
                                style=ft.ButtonStyle(
                                    bgcolor=ACCENT_GOLD,
                                    color="#000000",
                                    text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=15),
                                ),
                                on_click=handle_build_teams,
                            ),
                            build_status,
                        ],
                    ),
                ],
            ),
            padding=16 if mobile else 20,
        )

        content_area.content = ft.Column(
            spacing=16,
            controls=[
                section_title("Формування команд", "Баланс сил і позицій", is_mobile=mobile),
                setup_card,
                selection_card,
                teams_result_container,
            ],
        )
        page.update()

    def show_history_view():
        mobile = is_mobile_screen()
        matches = get_matches()

        if not matches:
            history_widget = glass_card(
                ft.Text(
                    "Історія матчів порожня. Сформуйте команди на вкладці «Команди» та зафіксуйте результат гри.",
                    size=15,
                    color=TEXT_MUTED,
                )
            )
        else:
            match_cards = []
            for m in matches:
                winner = m["winner"]
                winner_text = "Перемогла Команда A" if winner == "A" else "Перемогла Команда B"
                winner_color = ACCENT_SKY if winner == "A" else ACCENT_GOLD

                p_a = m.get("p_a")
                if p_a is not None:
                    prob_text = f"Прогноз перед грою: {p_a * 100:.0f}% vs {(1 - p_a) * 100:.0f}%"
                else:
                    prob_text = ""

                def build_history_team_box(title: str, team_key: str, is_winner: bool):
                    roster = m["teams"].get(team_key, [])
                    rows = []
                    for idx, p in enumerate(roster, start=1):
                        pos_label = POSITION_SHORT.get(p["position"], p["position"])
                        mu_before = p["mu_before"]
                        mu_after = p["mu_after"]

                        if mu_after is not None:
                            delta = mu_after - mu_before
                            sign = "+" if delta >= 0 else ""
                            delta_str = f"{sign}{delta:.1f}"
                            delta_color = SUCCESS_GREEN if delta >= 0 else DANGER_RED
                            rating_widget = ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Text(
                                        f"{pos_label}  •  {mu_after:.1f}",
                                        size=13,
                                        color=TEXT_MUTED,
                                    ),
                                    ft.Text(
                                        f"({delta_str})",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color=delta_color,
                                    ),
                                ],
                            )
                        else:
                            rating_widget = ft.Text(
                                f"{pos_label}  •  {mu_before:.1f}",
                                size=13,
                                color=TEXT_MUTED,
                            )

                        rows.append(
                            ft.Container(
                                padding=ft.Padding(left=12, right=12, top=8, bottom=8),
                                border_radius=8,
                                bgcolor="#0A0F1D99",
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    wrap=True,
                                    spacing=6,
                                    controls=[
                                        ft.Text(
                                            f"{idx}. {p['name']}",
                                            size=14,
                                            weight=ft.FontWeight.W_600,
                                            color=TEXT_PRIMARY,
                                        ),
                                        rating_widget,
                                    ],
                                ),
                            )
                        )

                    border_color = SUCCESS_GREEN if is_winner else BORDER_GLASS

                    header_controls = [
                        ft.Text(
                            title,
                            size=16,
                            weight=ft.FontWeight.BOLD,
                            color=SUCCESS_GREEN if is_winner else TEXT_PRIMARY,
                        )
                    ]
                    if is_winner:
                        header_controls.append(
                            ft.Row(
                                spacing=4,
                                controls=[
                                    ft.Icon(ft.Icons.EMOJI_EVENTS, size=18, color=ACCENT_GOLD),
                                    ft.Text(
                                        "Переможець",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color=ACCENT_GOLD,
                                    ),
                                ],
                            )
                        )

                    return ft.Container(
                        padding=14,
                        border_radius=10,
                        bgcolor="#1E293B60",
                        border=ft.Border.all(1.2 if is_winner else 1, border_color),
                        content=ft.Column(
                            spacing=10,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=header_controls,
                                ),
                                ft.Column(spacing=6, controls=rows),
                            ],
                        ),
                    )

                match_cards.append(
                    glass_card(
                        ft.Column(
                            spacing=12,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    wrap=True,
                                    spacing=10,
                                    run_spacing=8,
                                    controls=[
                                        ft.Row(
                                            spacing=12,
                                            wrap=True,
                                            controls=[
                                                ft.Text(
                                                    f"Матч #{m['id']}",
                                                    size=18,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=TEXT_PRIMARY,
                                                ),
                                                ft.Text(
                                                    f"Дата: {m['played_at']}",
                                                    size=14,
                                                    color=TEXT_MUTED,
                                                ),
                                            ],
                                        ),
                                        ft.Row(
                                            spacing=12,
                                            wrap=True,
                                            controls=[
                                                ft.Text(
                                                    prob_text,
                                                    size=13,
                                                    color=TEXT_MUTED,
                                                ),
                                                ft.Container(
                                                    padding=ft.Padding(left=12, right=12, top=5, bottom=5),
                                                    border_radius=14,
                                                    bgcolor="#0A0F1D99",
                                                    border=ft.Border.all(1, winner_color),
                                                    content=ft.Text(
                                                        winner_text,
                                                        size=13,
                                                        weight=ft.FontWeight.BOLD,
                                                        color=winner_color,
                                                    ),
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                                ft.ResponsiveRow(
                                    spacing=14,
                                    run_spacing=14,
                                    controls=[
                                        ft.Container(
                                            col={"xs": 12, "md": 6},
                                            content=build_history_team_box("Команда A", "A", winner == "A"),
                                        ),
                                        ft.Container(
                                            col={"xs": 12, "md": 6},
                                            content=build_history_team_box("Команда B", "B", winner == "B"),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        padding=16 if mobile else 20,
                    )
                )

            history_widget = ft.Column(spacing=14, controls=match_cards)

        content_area.content = ft.Column(
            spacing=16,
            controls=[
                section_title("Історія матчів", f"Зіграно матчів: {len(matches)}", is_mobile=mobile),
                history_widget,
            ],
        )
        page.update()

    def build_header_content():
        mobile = is_mobile_screen()
        badge_size = 48 if mobile else 66
        icon_size = 28 if mobile else 40
        title_size = 25 if mobile else 34
        sub_size = 12 if mobile else 15

        header_inner.width = get_container_width()
        header_inner.content = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12 if mobile else 18,
            controls=[
                ft.Container(
                    width=badge_size,
                    height=badge_size,
                    border_radius=badge_size / 2,
                    bgcolor="#0F1C3F",
                    border=ft.Border.all(2.2, ACCENT_GOLD),
                    alignment=ft.Alignment(0, 0),
                    shadow=ft.BoxShadow(blur_radius=20, spread_radius=1, color="#38BDF833"),
                    content=ft.Icon(ft.Icons.SPORTS_VOLLEYBALL, color=ACCENT_GOLD, size=icon_size),
                ),
                ft.Column(
                    expand=True,
                    spacing=2,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            spans=[
                                ft.TextSpan("Fair", ft.TextStyle(color=TEXT_PRIMARY)),
                                ft.TextSpan("Set", ft.TextStyle(color=ACCENT_GOLD)),
                            ],
                            size=title_size,
                            weight=ft.FontWeight.W_800,
                        ),
                        ft.Text(
                            "Система автоматичного формування збалансованих волейбольних команд",
                            size=sub_size,
                            color=TEXT_MUTED,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            ],
        )

    def render_current_view():
        content_area.width = get_container_width()
        build_header_content()
        if current_tab == 0:
            show_players_view()
        elif current_tab == 1:
            show_team_builder_view()
        elif current_tab == 2:
            show_history_view()

    def on_nav_change(e):
        nonlocal current_tab
        current_tab = e.control.selected_index
        render_current_view()

    def on_page_resize(e):
        render_current_view()

    page.on_resize = on_page_resize

    nav_bar = ft.NavigationBar(
        selected_index=0,
        bgcolor="#070C1B",
        indicator_color=ACCENT_GOLD,
        on_change=on_nav_change,
        destinations=[
            ft.NavigationBarDestination(
                icon=ft.Icons.PEOPLE_OUTLINED,
                selected_icon=ft.Icons.PEOPLE,
                label="Гравці",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.GROUPS_OUTLINED,
                selected_icon=ft.Icons.GROUPS,
                label="Команди",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.HISTORY_OUTLINED,
                selected_icon=ft.Icons.HISTORY,
                label="Історія матчів",
            ),
        ],
    )

    page.navigation_bar = nav_bar

    header = ft.Container(
        padding=ft.Padding(top=12, bottom=12, left=0, right=0),
        alignment=ft.Alignment(0, 0),
        border=ft.Border(bottom=ft.BorderSide(1, "#38BDF825")),
        bgcolor="#070E22CC",
        blur=ft.Blur(12, 12),
        content=header_inner,
    )

    page.add(
        ft.Stack(
            expand=True,
            controls=[
                build_arena_background(),
                ft.Column(
                    expand=True,
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        header,
                        ft.Column(
                            expand=True,
                            scroll=ft.ScrollMode.AUTO,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[content_area],
                        ),
                    ],
                ),
            ],
        )
    )

    render_current_view()