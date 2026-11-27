from pathlib import Path

def test_each_build_result_has_its_own_stable_card():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert 'key=f"bb-chat-result-{rid}"' in source


def test_chat_messages_do_not_flex_grow_or_overlap():
    css = Path("app/ui.py").read_text(encoding="utf-8")
    assert 'flex: 0 0 auto !important' in css
    assert 'gap: .35rem !important' in css
    assert 'overflow-wrap: anywhere !important' in css


def test_independent_scroll_containers_remain():
    source = Path("app/main.py").read_text(encoding="utf-8")
    css = Path("app/ui.py").read_text(encoding="utf-8")
    assert 'key="bb-conversation-scroll"' in source
    assert 'key="bb-live-scroll"' in source
    assert '.st-key-bb-conversation-scroll' in css
    assert '.st-key-bb-live-scroll' in css
