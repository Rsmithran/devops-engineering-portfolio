from pathlib import Path


def test_chat_content_uses_natural_height_not_distributed_whitespace():
    source = Path("app/ui.py").read_text(encoding="utf-8")
    assert "stVerticalBlockBorderWrapper" in source
    assert "gap: .15rem !important" not in source
    assert "justify-content: flex-start !important" in source


def test_chat_autoscroll_key_changes_only_with_conversation_messages():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert "message_signature = tuple(" in source
    assert "hashlib.sha256(repr(message_signature).encode(\"utf-8\")).hexdigest()" in source
    assert "resize_conversation_container(message_key)" in source
    assert "new_exchange = message_key != st.session_state.get(\"chat_message_signature\")" in source


def test_composer_uses_responsive_column_measurements():
    source = Path("app/ui.py").read_text(encoding="utf-8")
    assert "const alignComposer = () =>" in source
    assert "shell.getBoundingClientRect()" in source
    assert "composer.style.setProperty('width', width + 'px', 'important')" in source


def test_version_is_consistent():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert 'page_title="BuildBot 4.5.17"' in source
    assert 'BuildBot UI 4.5.17' in source
