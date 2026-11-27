from pathlib import Path


def test_chat_and_live_use_unbounded_streamlit_containers_with_distinct_keys():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert 'with st.container(border=False, key="bb-conversation-scroll")' in source
    assert 'with st.container(border=False, key="bb-live-scroll")' in source
    assert 'height=800, border=False, key="bb-conversation-scroll"' not in source
    assert 'height=650, border=False, key="bb-live-scroll"' not in source


def test_each_keyed_shell_is_the_single_scroll_owner():
    css = Path("app/ui.py").read_text(encoding="utf-8")
    assert ".st-key-bb-conversation-scroll," in css
    assert ".st-key-bb-live-scroll" in css
    assert "overflow-y: auto !important" in css
    assert "overscroll-behavior-y: contain" in css
    assert "overflow: visible !important" in css


def test_autofollow_targets_chat_shell_only_and_never_document():
    source = Path("app/ui.py").read_text(encoding="utf-8")
    auto = source.split("def auto_scroll_to_latest() -> None:", 1)[1].split("def sidebar_header()", 1)[0]
    assert "shell.scrollTop = shell.scrollHeight" in auto
    assert "scrollIntoView" not in auto
    assert "window.scrollTo" not in auto


def test_composer_tracks_chat_column_width():
    source = Path("app/ui.py").read_text(encoding="utf-8")
    assert "shell.closest('[data-testid=\"column\"]')" not in source
    assert "viewportWidth - left - 12" in source
    assert "composer.style.setProperty('left'" in source
    assert "composer.style.setProperty('width'" in source


def test_scroll_observers_are_not_duplicated():
    source = Path("app/ui.py").read_text(encoding="utf-8")
    assert "parent.__buildbotChatScrollObserverInstalled" in source
    assert "parent.__buildbotChatComposerResizeObserver" in source
