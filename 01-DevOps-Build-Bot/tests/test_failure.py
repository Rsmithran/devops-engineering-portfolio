from app.orchestrator import Orchestrator

def test_abort_extraction():
    assert Orchestrator._extract_aborter(['x','Aborted by example-owner'])=='example-owner'

def test_no_aborter():
    assert Orchestrator._extract_aborter(['Finished: ABORTED']) is None
