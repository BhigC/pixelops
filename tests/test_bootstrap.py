import sys
import helpdesk_app
import verifier


def test_python_version_and_isolated_packages():
    assert sys.version_info >= (3, 11)
    assert helpdesk_app is not None
    assert verifier is not None
