"""UI smoke tests using Streamlit's AppTest harness (no browser needed).

These tests run offline with dummy Supabase credentials. They verify that the
home page, navigation, and login forms render without exceptions.
"""

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def app():
    at = AppTest.from_file("app.py", default_timeout=60)
    at.run()
    return at


def _button(at, key):
    matches = [button for button in at.button if button.key == key]
    assert matches, f"button with key {key!r} not found"
    return matches[0]


def test_home_page_renders(app):
    assert not app.exception
    assert any("Intelligent AI Attendance" in md.value for md in app.markdown)
    assert _button(app, "home_student")
    assert _button(app, "home_teacher")


def test_open_student_portal(app):
    _button(app, "home_student").click().run()
    assert not app.exception
    assert any("Login using FaceID" in header.value for header in app.header)
    assert _button(app, "student_back_home")


def test_open_teacher_portal(app):
    _button(app, "home_teacher").click().run()
    assert not app.exception
    assert any("Login using password" in header.value for header in app.header)
    assert _button(app, "teacher_login_btn")


def test_teacher_login_empty_credentials_shows_error(app):
    _button(app, "home_teacher").click().run()
    _button(app, "teacher_login_btn").click().run()
    assert not app.exception
    assert any("Invalid username or password" in error.value for error in app.error)


def test_teacher_register_form_validates_short_password(app):
    _button(app, "home_teacher").click().run()
    _button(app, "go_register").click().run()
    assert not app.exception

    text_inputs = app.text_input
    text_inputs[0].set_value("newteacher")
    text_inputs[1].set_value("New Teacher")
    password_inputs = [item for item in text_inputs if item.proto.type == 1]
    assert len(password_inputs) == 2
    password_inputs[0].set_value("short")
    password_inputs[1].set_value("short")
    _button(app, "teacher_register_btn").click().run()
    assert not app.exception
    assert any("at least 8 characters" in error.value for error in app.error)


def test_sidebar_navigation_returns_home(app):
    _button(app, "home_student").click().run()
    _button(app, "sidebar_home").click().run()
    assert not app.exception
    assert _button(app, "home_student")


def _style_html(at):
    return "\n".join(str(md.value) for md in at.markdown)


def test_compact_mode_toggle_changes_page_styles(app):
    assert "padding-top: 0.75rem" not in _style_html(app)
    app.toggle(key="pref_compact").set_value(True).run()
    assert not app.exception
    assert "padding-top: 0.75rem" in _style_html(app)
    app.toggle(key="pref_compact").set_value(False).run()
    assert "padding-top: 0.75rem" not in _style_html(app)


def test_animations_toggle_changes_page_styles(app):
    assert "animation: none" not in _style_html(app)
    app.toggle(key="pref_animations").set_value(False).run()
    assert not app.exception
    assert "animation: none" in _style_html(app)
    app.toggle(key="pref_animations").set_value(True).run()
    assert "animation: none" not in _style_html(app)
