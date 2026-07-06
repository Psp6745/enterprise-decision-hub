import os

# Set integration test mode at module load time so it is active before test files import app.agent
os.environ["INTEGRATION_TEST"] = "TRUE"

import pytest

@pytest.fixture(autouse=True, scope="session")
def setup_integration_test_env():
    yield
