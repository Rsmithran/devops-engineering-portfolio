from app.parser import parse_prompt, valid_github_url


def test_four_urls_and_one_branch():
    p = parse_prompt('build https://github.com/a/one.git https://github.com/a/two.git https://github.com/a/three.git https://github.com/a/four.git branch trunk')
    assert len(p.items) == 4
    assert all(x.branch == 'trunk' for x in p.items)


def test_explicit_branches_on_same_line():
    p = parse_prompt('trigger https://github.com/a/one.git main and https://github.com/a/two.git trunk')
    assert [x.branch for x in p.items] == ['main', 'trunk']


def test_explicit_branch_keyword_same_line():
    p = parse_prompt('start https://github.com/a/one.git branch main')
    assert p.items[0].branch == 'main'


def test_shared_branch_after_multiple_urls():
    p = parse_prompt('trigger https://github.com/a/one.git https://github.com/a/two.git on trunk')
    assert [x.branch for x in p.items] == ['trunk', 'trunk']


def test_no_branch_means_no_guess():
    p = parse_prompt('build https://github.com/a/one')
    assert p.items[0].branch is None


def test_abort():
    assert parse_prompt('abort build BB-ABCDEF1234').action == 'abort'


def test_status():
    p = parse_prompt('what is the status of BB-ABCDEF1234')
    assert p.action == 'status' and p.request_id == 'BB-ABCDEF1234'


def test_supported_build_words():
    for word in ('build', 'trigger', 'start', 'run', 'launch'):
        p = parse_prompt(f'{word} https://github.com/a/one.git main')
        assert p.items[0].branch == 'main'


def test_url_validation():
    assert valid_github_url('https://github.com/a/b.git')
    assert not valid_github_url('http://github.com/a/b')


def test_on_branch_and_artifacts():
    p = parse_prompt('build https://github.com/a/one.git on trunk and give me Payments.Core.dll and Payments.Api.dll')
    assert p.items[0].branch == 'trunk'
    assert set(p.items[0].artifacts) == {'Payments.Core.dll', 'Payments.Api.dll'}


def test_failure_scenario_is_preserved():
    p = parse_prompt('build https://github.com/a/one.git main failure')
    assert p.items[0].scenario == 'FAILURE'

def test_long_scenario_is_preserved():
    p = parse_prompt('build https://github.com/a/one.git main long')
    assert p.items[0].scenario == 'LONG'


def test_greeting_is_local_chat():
    from app.parser import parse_prompt
    assert parse_prompt("hello").action == "chat"
    assert parse_prompt("good morning").action == "chat"


def test_non_build_sentence_does_not_become_build():
    from app.parser import parse_prompt
    assert parse_prompt("Huge gap between").action == "chat"


def test_build_without_url_stays_build_for_fast_validation():
    from app.parser import parse_prompt
    assert parse_prompt("build the hotfix").action == "build"


def test_chat_does_not_fall_through_to_ai():
    from app.orchestrator import Orchestrator
    from app.parser import parse_prompt
    class Exploder:
        def extract(self, text):
            raise AssertionError("AI extractor should not be called for greetings")
    orch = Orchestrator(None, None, None, None, ollama=Exploder())
    assert orch.parse("hello").action == "chat"



def test_one_repository_two_branches_creates_two_build_requests():
    p = parse_prompt("build https://github.com/a/one.git branch main and trunk")
    assert [x.branch for x in p.items] == ["main", "trunk"]
    assert [x.repo for x in p.items] == ["https://github.com/a/one", "https://github.com/a/one"]


def test_one_repository_two_branch_keywords_creates_two_build_requests():
    p = parse_prompt("build https://github.com/a/one.git branch main and branch trunk")
    assert [x.branch for x in p.items] == ["main", "trunk"]


def test_active_build_question_is_status():
    assert parse_prompt("what builds are running?").action == "status"


def test_abort_without_id_is_supported_as_control_command():
    assert parse_prompt("cancel the active build").action == "abort"


def test_abort_question_is_not_executed_as_abort():
    assert parse_prompt("how do I abort a build?").action == "chat"


def test_negated_abort_is_not_executed():
    assert parse_prompt("please do not abort the build").action == "chat"
