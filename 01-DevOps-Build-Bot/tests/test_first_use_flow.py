from pathlib import Path

def test_first_use_seed_is_consumed_before_workspace_render():
    source = Path("app/main.py").read_text(encoding="utf-8")
    seed_pos = source.index('if st.session_state.get("seed"):')
    workspace_pos = source.index('# ──────────────────────────── BUILD WORKSPACE')
    assert seed_pos < workspace_pos

def test_first_use_seed_has_no_duplicate_processing_block():
    source = Path("app/main.py").read_text(encoding="utf-8")
    assert source.count('if st.session_state.get("seed"):') == 1
