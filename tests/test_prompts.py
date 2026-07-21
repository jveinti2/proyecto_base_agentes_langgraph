from my_app.prompts import load_prompt


def test_carga_system_prompt():
    assert load_prompt("system")
