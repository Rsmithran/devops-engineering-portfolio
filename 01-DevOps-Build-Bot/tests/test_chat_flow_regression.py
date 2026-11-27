from pathlib import Path

from app.parser import parse_prompt


def test_common_greetings_are_chat_not_build():
    for text in ["hi", "hello", "hey", "good morning", "thanks", "thank you", "help"]:
        assert parse_prompt(text).action == "chat", text
        assert parse_prompt(text).items == []


def test_main_processes_prompt_before_rendering_conversation():
    source = Path("app/main.py").read_text(encoding="utf-8")
    prompt_pos = source.index('prompt = st.chat_input')
    columns_pos = source.index('left, right = st.columns')
    # _render_one_message is the per-message renderer in the new layout
    conversation_pos = source.index('def _render_one_message(')
    assert prompt_pos < columns_pos < conversation_pos


def test_main_has_no_post_prompt_rerun():
    source = Path("app/main.py").read_text(encoding="utf-8")
    prompt_pos = source.index('prompt = st.chat_input')
    tail = source[prompt_pos:]
    assert '# NO st.rerun()' in tail
    executable = '\n'.join(line for line in tail.splitlines() if not line.lstrip().startswith('#'))
    assert 'st.rerun()' not in executable


def test_chat_does_not_reconcile_jenkins_on_every_page_render():
    source = Path("app/main.py").read_text(encoding="utf-8")
    # Only the live_build_panel drives reconciliation; conversation panel is a
    # pure reader. There must be exactly ONE reconcile_active call and it must
    # be inside live_build_panel.
    assert source.count('orch.reconcile_active(') == 1
    live_pos = source.index('def live_build_panel')
    conv_pos = source.index('def conversation_panel')
    reconcile_pos = source.index('orch.reconcile_active(')
    assert reconcile_pos > live_pos
    assert reconcile_pos > conv_pos


def test_chat_container_has_stable_key_and_bottom_alignment():
    source = Path("app/main.py").read_text(encoding="utf-8")
    css = Path("app/ui.py").read_text(encoding="utf-8")
    # st.container(height=, key=) is the Streamlit-native scroll region
    assert 'key="bb-conversation-scroll"' in source
    assert '.st-key-bb-conversation-scroll' in css
    # Right pane uses st.container(height=) for secondary builds (no broken div)
    assert 'key="bb-live-scroll"' in source


def test_build_response_explicitly_reports_processing_without_slowing_chat():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert "Processing your build request" in source
    assert "orch.submit(prompt, parsed=parsed)" in source
    assert 'parsed.action == "chat"' in source
    assert 'parsed.action == "status"' in source


def test_conversation_reconciles_authoritative_state_before_render():
    source = Path("app/main.py").read_text(encoding="utf-8")
    # conversation_panel is a pure reader — no reconcile_active inside it
    conv_pos = source.index("def conversation_panel():")
    sig_pos  = source.index("conversation_signature", conv_pos)
    # _render_one_message is called inside conversation_panel
    render_pos = source.index("_render_one_message(", conv_pos)
    assert sig_pos < render_pos
    # reconcile_active is in live_build_panel only
    live_pos = source.index("def live_build_panel")
    reconcile_pos = source.index("orch.reconcile_active(")
    assert reconcile_pos > live_pos


def test_live_panel_prioritizes_running_over_newer_queued_requests():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert '(1 if x.status == "RUNNING" else 0, x.created_at, x.request_id)' in source
    assert '🟡 {running_count} running · 🔵 {queued_count} queued' in source
