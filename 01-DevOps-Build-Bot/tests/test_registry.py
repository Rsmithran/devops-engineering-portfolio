from pathlib import Path
from app.registry import BuildRegistry, RegistryError

def test_registry_maps_repo_and_branch():
    r=BuildRegistry(Path('config/build_definitions.json'))
    d=r.resolve('https://github.com/example-owner/BuildBot-Demo-Hotfix.git','trunk')
    assert d.jenkins_job=='BuildBot-Demo-Hotfix'

def test_unknown_repo_rejected():
    r=BuildRegistry(Path('config/build_definitions.json'))
    try: r.resolve('https://github.com/no/no','main')
    except RegistryError: return
    assert False


def test_branch_case_is_canonicalized(tmp_path):
    path = tmp_path / "defs.json"
    path.write_text('{"build_definitions":[{"id":"d","name":"Demo","repository":"https://github.com/a/b","jenkins_job":"job","branches":["main","trunk"]}]}', encoding="utf-8")
    from app.registry import BuildRegistry
    r = BuildRegistry(path)
    r.resolve("https://github.com/a/b", "TrUnK")
    assert r.canonical_branch("https://github.com/a/b", "TrUnK") == "trunk"
