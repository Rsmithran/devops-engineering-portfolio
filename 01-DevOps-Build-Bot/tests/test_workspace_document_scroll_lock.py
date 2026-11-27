from pathlib import Path


def test_workspace_locks_document_scroll_and_preserves_pane_scrollers():
    css = Path('app/ui.py').read_text(encoding='utf-8')
    assert 'body:has(.bb-pane-header)' in css
    assert '[data-testid="stMainBlockContainer"]' in css
    assert "parent.scrollTo({{top: 0, behavior: 'auto'}})" in css
    assert "parent.__buildbotWorkspaceTopReset" in css
    assert "__buildbotLastChatScrollKey" in css
    assert "'.st-key-bb-conversation-scroll'" in css
    assert '.st-key-bb-live-scroll' in css
    assert "scrollTop = box.scrollHeight" in css


def test_workspace_still_uses_separate_chat_and_live_containers():
    source = Path('app/main.py').read_text(encoding='utf-8')
    assert 'key="bb-conversation-scroll"' in source
    assert 'key="bb-live-scroll"' in source
    assert 'BuildBot UI 4.5.17' in source
