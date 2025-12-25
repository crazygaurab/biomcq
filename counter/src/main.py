import flet as ft
import io
import os
import random
import json
import aiohttp
import asyncio
import uuid
import pathlib

app_data_path = os.getenv("FLET_APP_STORAGE_DATA")

def get_or_save_user_id(username=None, teachername=None):
    file_path = os.path.join(app_data_path , 'user_data.json')
    if os.path.exists(file_path):
        with open(file_path, 'r+') as f:
            id_name = json.load(f)
            id_name['username'] = username if id_name['username'] in [None, ""] else id_name['username']
            id_name['teachername'] = teachername if id_name['teachername'] in [None, ""] else id_name['teachername']
            # id_name['username'] = username # <--- add `id` value.
            f.seek(0)        # <--- should reset file position to the beginning.
            json.dump(id_name, f, indent=4)
            f.truncate()     # remove remaining part
        print(f"Read file: {id_name}")
        return id_name
    
    elif not os.path.exists(file_path):
        device_id = str(uuid.uuid4())
        username = username
        with open(file_path, 'w') as f:
            id_name = {"device_id": device_id,
                       'username': username,
                       'teachername': teachername}
            json.dump( id_name, f, indent=4)
        print(f"New file: {id_name}")
        return id_name


def load_questions(page=ft.Page, file="Algae", num_ques : int =25):
    """
    Loads data using the specified column headers: SN, Question, A, B, C, D, Answer.
    """
    chapter_name = file

    cached_question = page.client_storage.get(chapter_name)
    
    if cached_question is not None:
        keys = page.client_storage.get_keys("")
        print(f"Cached keys --> {keys} #### Cached data --> {cached_question[0:2]}")
        if len(keys) > 1:
            for key in keys[:-1]: page.client_storage.remove(key)

        return random.sample(cached_question, num_ques) if num_ques < len(cached_question) else random.sample(cached_question, len(cached_question))

    id_name = get_or_save_user_id()
    print(f"Url params are {id_name['device_id']}")
    url = "https://script.google.com/macros/s/AKfycbxoqcO6l-xxXvvgvSYGzQ5fwkLoTXFqnIr2Xp4-x152crVv9wvSUeNUSUdSnT_Gd_Xd/exec" #Replace with your actual URL

    params = {
                "userId": id_name['device_id'],
                "userName": id_name['username'],
                "filename": chapter_name, 
                "limit": 10
            }
    
    async def fetch_data(url, params):
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        print(f"Status: {response.status} {chapter_name}")
        
            except aiohttp.ClientConnectionError as e:
                print("Connection Error", str(e))
        return data
    
    api_data = asyncio.run(fetch_data(url, params))
    print(api_data)
    if "questions" not in api_data:
        page.update(ft.Text("Could not load questions."))
        return None
    
    quiz = api_data['questions']
                
        
    questions = []
    
    for index, row in enumerate(quiz[1:]):
        # Map user's column names to internal structure keys
        answer_key = str(row[6]).strip().upper()
        
        # We map the single letter answer (A, B, C, D) to the full string 
        # ('option A', 'option B', etc.) that the RadioGroup uses for its value.
        if answer_key in ['A', 'B', 'C', 'D']:
            formatted_answer = "option " + answer_key
        else:
            print(f"Warning: Skipping question {row[index]} due to invalid answer key.")
            continue

        q = {
            "sn": int(row[0]),
            "question": str(row[1]).strip(),
            "options": {
                "option A": str(row[2]).strip(),
                "option B": str(row[3]).strip(),
                "option C": str(row[4]).strip(),
                "option D": str(row[5]).strip(),
            },
            "answer": formatted_answer,
        }
        questions.append(q)
    
    page.client_storage.set(file , questions)
        
    return random.sample(questions, num_ques) if num_ques < len(questions) else random.sample(questions, len(questions))

# --- Page Views ---
def login_view(page):
    username_ref = ft.Ref[ft.TextField]()
    teachername_ref = ft.Ref[ft.TextField]()
    error_msg = ft.Text("")
    login_data = get_or_save_user_id()

    # 1. Login Logic
    def handle_login(e):
        if username_ref.current.value not in [None, ""]:
            print(username_ref.current.value)
            # Successful login: Update app state (not needed here) and navigate
            get_or_save_user_id(username_ref.current.value, teachername_ref.current.value)
            page.session.set("is_logged_in", "true") # Optional: set a session variable
            error_msg.value = ""
            # Navigate to the main page route
            page.go("/set")
        elif username_ref.current.value in [None, ""]:
            username_ref.current.error_text = "This field is required."
            error_msg.value= "Create user. Enter your name"
            page.update()
        else:
            # Failed login: Show error message
            error_msg.value = "User not created. Enter username"
            page.update()

    # 3. View Layout
    return ft.View(
        "/login", # Unique route for this view
        [
            ft.AppBar(title=ft.Text("🔐 Login Page"), automatically_imply_leading=False),
            ft.Column(
                [
                    ft.Text("Welcome! Please log in.", size=20, weight=ft.FontWeight.BOLD),
                    ft.Divider(),
                    ft.TextField(ref=username_ref, label="username",
                                 value=login_data['username'],
                                 text_align=ft.TextAlign.LEFT,
                                 read_only=bool(login_data['username'])
                                 ),
                    ft.TextField(ref=teachername_ref, label="Teacher",
                                 value=login_data['teachername'],
                                 text_align=ft.TextAlign.LEFT,
                                 visible= not bool(login_data['teachername'])
                                 ),
                    ft.ElevatedButton("Log In", on_click=handle_login),
                    error_msg,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=20
            )
        ],
        # Align content in the center of the page
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
    )

def set_view(page):
    selected_dd_option, entered_num_ques = "Algae", 25
    def get_dd_value(e):
        nonlocal selected_dd_option, entered_num_ques
        selected_dd_option = dd.value
        entered_num_ques = int(nq.value)
    
    dd = ft.Dropdown(
        options=[
            ft.dropdown.Option("Algae"),
            ft.dropdown.Option("Fungi"),
        ],value=selected_dd_option, expand=True,
        on_change= get_dd_value
    )

    nq= ft.TextField(
                        label="No. of questions", value=entered_num_ques,
                        input_filter=ft.NumbersOnlyInputFilter(),
                        keyboard_type=ft.KeyboardType.NUMBER,
                        expand=True, on_change=get_dd_value
                        )
    pb = ft.ProgressBar(width=400, color=ft.Colors.AMBER, visible=False)

    def create_clicked(e):
        global questions
        print(f"File selected = {selected_dd_option}")
        pb.visible=True
        pb.update()
        questions = load_questions(page=page, file=selected_dd_option, num_ques=entered_num_ques) 
        page.go("/main")

    return ft.View(
        "/set",
        [
            ft.AppBar(title=ft.Text("Make Quiz")),
            ft.Column(
                [
                    ft.Text("Pick the chapter and number of questions", size=20, weight=ft.FontWeight.BOLD),
                    ft.Divider(),
                    ft.Row(
                    [
                        dd, nq,
                        ft.Checkbox("Shuffle questions"), 
                    ]
                    ),
                    ft.ElevatedButton("Create Quiz", on_click=create_clicked),
                    pb
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=20
            )
        ]

    )


def main_view(page):

    if questions is None:
        return ft.View(
            "/main",
            [
                ft.Text("Could not load any questions.", color=ft.Colors.RED_400)
            ]
        )

    # Using lists to make variables mutable within nested functions (if needed), 
    # but for simple values, we'll just modify them directly in the scope.
    current_q_index = 0
    score = 0
    
    # --- UI References ---
    question_text = ft.Ref[ft.Text]()
    score_display = ft.Ref[ft.Text]()
    feedback_message = ft.Ref[ft.Text]()
    check_button = ft.Ref[ft.ElevatedButton]()
    
    # RadioGroup instance (needs to be directly accessible, not just a Ref)
    radio_options = ft.RadioGroup(content=ft.Column())
    
    # Actions Row (needs to be directly accessible to change buttons)
    actions = ft.Row(alignment=ft.MainAxisAlignment.CENTER)

    # --- Helper Functions ---

    def _update_score_display():
        """Updates the score text in the top corner."""
        score_display.current.value = f"Question: {current_q_index + 1 if current_q_index < len(questions) else len(questions)} / {len(questions)} | Score: {score}"
    
    def _update_options_content():
        """Updates the radio buttons based on the current question."""
        current_q = questions[current_q_index]
        option_widgets = []
        
        # The key (e.g., 'option A') is the `value` of the Radio button
        for key, text in current_q["options"].items():
            option_widgets.append(
                ft.Radio(
                    value=key, 
                    label=text,
                    fill_color=ft.Colors.INDIGO_ACCENT_700
                )
            )
        
        radio_options.content.controls = option_widgets
        radio_options.value = None # Reset the selection

    def _disable_options():
        """Disables all radio buttons after checking the answer."""
        for radio in radio_options.content.controls:
            radio.disabled = True

    def _next_question_clicked(e):
        nonlocal current_q_index
        current_q_index += 1
        _update_ui()

    def _check_answer_clicked(e):
        nonlocal score
        
        if not radio_options.value:
            feedback_message.current.value = "Please select an option first."
            feedback_message.current.color = ft.Colors.AMBER_600
            page.update()
            return
            
        selected_key = radio_options.value
        correct_answer_key = questions[current_q_index]["answer"]
        
        is_correct = selected_key == correct_answer_key
        
        if is_correct:
            score += 1
            feedback_message.current.value = "✅ Correct! Well done."
            feedback_message.current.color = ft.Colors.GREEN_700
        else:
            correct_option_text = questions[current_q_index]["options"][correct_answer_key]
            feedback_message.current.value = f"❌ Incorrect. The correct answer was: {correct_option_text}"
            feedback_message.current.color = ft.Colors.RED_700
            
        # Change button to 'Next Question'
        check_button.current.text = "Next Question >>"
        check_button.current.icon = ft.Icons.ARROW_FORWARD
        check_button.current.on_click = _next_question_clicked
        _disable_options() # Prevent changing the answer after checking
        page.update()

    def _restart_quiz(e):
        nonlocal current_q_index, score
        current_q_index = 0
        score = 0
        actions.controls = [
            ft.ElevatedButton(
                "Check Answer", 
                icon=ft.Icons.CHECK_CIRCLE, 
                on_click=_check_answer_clicked,
                ref=check_button
            ),
        ]
        _update_ui()

    def _update_ui():
        """Updates all displayed elements for the current question or finishes the quiz."""
        if current_q_index < len(questions):
            question_text.current.value = questions[current_q_index]["question"]
            _update_options_content()
            feedback_message.current.value = ""
            
            # Ensure the button is set back to Check Answer for the new question
            if check_button.current: # Check if the button exists (it will after the first update)
                check_button.current.text = "Check Answer"
                check_button.current.on_click = _check_answer_clicked
                check_button.current.icon = ft.Icons.CHECK_CIRCLE

        else:
            # Quiz finished
            question_text.current.value = "Quiz Complete! 🎉"
            radio_options.content.controls = [
                ft.Text(f'''
                Final Score: {score} out of {len(questions)}\n
                Percentage: {round(score / len(questions) * 100, 2)} %
                        ''', size=24)
            ]
            actions.controls = [
                ft.ElevatedButton(
                    "Start Over", 
                    icon=ft.Icons.RESTART_ALT, 
                    on_click=_restart_quiz
                )
            ]
            feedback_message.current.value = ""
            
        _update_score_display()
        page.update()


    # --- 3. UI Initialization ---
    
    page.title = "Flet MCQ Quiz"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.bgcolor = ft.Colors.BLUE_GREY_50
    page.theme_mode = ft.ThemeMode.LIGHT
    
    # Initial control creation
    initial_question_text = ft.Text(
        questions[0]["question"], 
        size=20, 
        weight=ft.FontWeight.BOLD,
        text_align=ft.TextAlign.CENTER,
        ref=question_text
    )
    
    actions.controls = [
        ft.ElevatedButton(
            "Check Answer", 
            icon=ft.Icons.CHECK_CIRCLE, 
            on_click=_check_answer_clicked,
            ref=check_button
        ),
    ]

    # Build the main layout container
    quiz_container = ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Text(ref=score_display),
                    padding=10,
                    alignment=ft.alignment.center_right
                ),
                initial_question_text,
                ft.Divider(height=20),
                radio_options,
                ft.Divider(height=20),
                actions,
                ft.Text(
                    ref=feedback_message, 
                    size=18, 
                    weight=ft.FontWeight.BOLD
                )
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=15
        ),
        padding=30,
        width=500,
        border_radius=15,
        bgcolor=ft.Colors.WHITE,
        shadow=ft.BoxShadow(
            spread_radius=1,
            blur_radius=10,
            color=ft.Colors.BLACK45,
            offset=ft.Offset(0, 0),
            blur_style=ft.ShadowBlurStyle.OUTER,
        )
    )

    # Initial setup for options and score display
    _update_options_content()
    _update_score_display()
    
    def handle_logout(e):
        page.session.remove("is_logged_in")
        page.go("/login")

    return ft.View(
        "/main",
        [
            ft.AppBar(title=ft.Text("🏠 Quiz App"), actions=[
                ft.TextButton("Logout", on_click=handle_logout)
            ]),
            ft.Text("Choose the most appropriate answer", size=20),
            quiz_container,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
    )
    # page.add(quiz_container)

def main(page: ft.Page):
    page.title = "Flet Login Integration"
    page.padding = 0
    
    # 1. Routing Handler
    def route_change(route):
        page.views.clear()
        
        is_logged_in = page.session.get("is_logged_in") == "true"
        
        # --- Authentication Check and View Loading ---
        
        # A. If the user is logged in, they can access /main
        if is_logged_in and (page.route == "/set"):
            page.views.append(set_view(page))

        elif is_logged_in and (page.route == "/main"):
            page.views.append(main_view(page))
            
        # B. If the user is NOT logged in or requests /login, show the login page
        elif not is_logged_in or page.route == "/login":
            page.views.append(login_view(page))
            
        # C. If they try to access any other route without logging in, redirect to login
        else:
            # Optionally redirect unauthorized requests to login
            page.views.append(login_view(page))
            page.route = "/login"
        
        page.update()

    # 2. View Pop Handler (for system back button)
    def view_pop(view):
        page.views.pop()
        top_view = page.views[-1]
        page.go(top_view.route)

    # 3. Attach handlers and start
    page.on_route_change = route_change
    page.on_view_pop = view_pop
    
    # Initial load: Flet sets page.route to "/" by default
    page.go(page.route)

if __name__ == "__main__":
    ft.app(target=main)