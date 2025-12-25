import flet as ft

def main(page: ft.Page):
    page.title = "Flet Navigation"

    def route_change(e):
        page.views.clear()
        
        # --- HOME VIEW ---
        page.views.append(
            ft.View(
                "/",
                [
                    ft.AppBar(title=ft.Text("Home Page"), bgcolor=ft.Colors.WHITE),
                    ft.ElevatedButton("Go to Settings", on_click=lambda _: page.go("/settings")),
                ],
            )
        )
        
        # --- SETTINGS VIEW (with Back Button) ---
        if page.route == "/settings":
            page.views.append(
                ft.View(
                    "/settings",
                    [
                        ft.AppBar(
                            title=ft.Text("Settings"),
                            bgcolor=ft.Colors.WHITE,
                            # Manual Back Button
                            leading=ft.IconButton(
                                icon=ft.Icons.ARROW_BACK,
                                on_click=lambda _: page.go("/")
                            )
                        ),
                        ft.Text("You are in settings!"),
                    ],
                )
            )
        page.update()

    # Handle "view_pop" (triggered by system back buttons on Android/Web)
    def view_pop(e):
        page.views.pop()
        top_view = page.views[-1]
        page.go(top_view.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop
    page.go(page.route)

ft.app(target=main)