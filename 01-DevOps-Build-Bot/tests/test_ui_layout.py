from pathlib import Path


def test_pane_headers_are_static_outside_fragments():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert 'bb-pane-header' in source
    assert source.index('Build control center') < source.index('def live_build_panel')
    assert source.index('bb-live-header') < source.index('def live_build_panel')


def test_live_panel_does_not_cap_active_builds():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert 'active[:4]' not in source
    assert 'for request in others:' in source


def test_composer_is_aligned_to_center_workspace_and_sidebar_state():
    css = Path("app/ui.py").read_text(encoding="utf-8")
    # Chat input is fixed and aligned dynamically to the actual conversation column.
    assert 'position: fixed !important' in css
    assert "shell.getBoundingClientRect()" in css
    assert "composer.style.setProperty('left'" in css
    assert "composer.style.setProperty('width'" in css
    # Conversation uses st.container key → .st-key-bb-conversation-scroll
    assert '.st-key-bb-conversation-scroll' in css
    assert 'overflow-y: auto' in css


def test_conversation_is_one_real_scroll_region():
    source = Path("app/main.py").read_text(encoding="utf-8")
    css = Path("app/ui.py").read_text(encoding="utf-8")
    # The keyed shell owns a single independent scroll viewport.
    assert 'st.container(border=False, key="bb-conversation-scroll")' in source
    assert '.st-key-bb-conversation-scroll' in css
    assert 'calc(100vh - 15.5rem)' in css
    assert 'history = messages[:-2]' not in source
    assert 'current_exchange = messages[-2:]' not in source


def test_live_panel_pins_newest_build_and_scrolls_others():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert 'current = active[0]' in source
    assert 'others = active[1:]' in source
    # Secondary builds use a native st.container (no broken div wrapper)
    assert 'key="bb-live-scroll"' in source


def test_chat_auto_scroll_is_event_driven_not_poll_driven():
    source = Path("app/main.py").read_text(encoding="utf-8")
    ui = Path("app/ui.py").read_text(encoding="utf-8")
    # auto_scroll_to_latest() called with no args (default targets st-key class)
    assert 'auto_scroll_to_latest()' in source
    assert 'conversation_signature' in source
    assert 'parent.document' in ui
    assert 'scrollTop = box.scrollHeight' in ui


def test_short_conversation_does_not_stretch_messages_across_viewport():
    css = Path("app/ui.py").read_text(encoding="utf-8")
    assert "justify-content: flex-start !important" in css
    assert "align-content: flex-start !important" in css
    assert "justify-content: flex-start !important" in css
    assert "gap: .15rem !important" not in css


def test_composer_uses_actual_chat_column_width_not_hardcoded_sidebar_width():
    css = Path("app/ui.py").read_text(encoding="utf-8")
    assert "shell.closest('[data-testid=\"column\"]')" not in css
    assert "viewportWidth - left - 12" in css
    assert "'.st-key-bb-conversation-scroll'" in css
    assert "composer.style.setProperty('right', 'auto'" in css
