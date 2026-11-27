from pathlib import Path

from app.storage import Store


def test_app_state_round_trips_for_refresh_restore(tmp_path):
    store = Store(tmp_path / "state.db")
    messages = [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "Hi", "request_ids": [], "kind": "chat"},
    ]
    store.set_app_state("chat_messages", messages)
    store.set_app_state("workspace_open", True)
    assert store.get_app_state("chat_messages") == messages
    assert store.get_app_state("workspace_open") is True
    assert store.get_app_state("missing", []) == []


def test_sftp_destination_has_wrapping_and_separation_styles():
    source = Path("app/ui.py").read_text(encoding="utf-8")
    assert "SFTP destination</strong><br>" in source
    assert "overflow-wrap:anywhere" in source
    assert "bb-artifact-row-spacer" in source


def test_long_build_eta_has_configurable_expectation_and_overdue_message():
    source = Path("app/ui.py").read_text(encoding="utf-8")
    config = Path("app/config.py").read_text(encoding="utf-8")
    assert "long_build_expected_seconds" in source
    assert "ETA ~" in source
    assert "ETA overdue by" in source
    assert "BUILDBOT_LONG_BUILD_EXPECTED_SECONDS" in config


def test_refresh_restore_does_not_remove_independent_scroll_panes():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert 'store.get_app_state("chat_messages", [])' in source
    assert 'store.set_app_state("workspace_open", True)' in source
    assert 'key="bb-conversation-scroll"' in source
    assert 'key="bb-live-scroll"' in source
