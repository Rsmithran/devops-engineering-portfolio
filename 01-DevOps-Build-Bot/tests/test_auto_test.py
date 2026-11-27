from pathlib import Path
from tools.auto_test import detect


def test_detect_buildbot_project():
    kinds = detect(Path('.'))
    assert 'python' in kinds


def test_detect_unknown_temp(tmp_path):
    (tmp_path / 'README.md').write_text('hello', encoding='utf-8')
    assert detect(tmp_path) == []
