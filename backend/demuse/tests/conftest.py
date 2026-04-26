import pytest

from demuse.main import app
from demuse.services.jobs import InMemoryJobStorage, JobService
from demuse.services.llm import MockLLMProvider


@pytest.fixture(autouse=True)
def use_mock_job_service_for_api_tests() -> None:
    app.state.job_service = JobService(llm_provider=MockLLMProvider(), storage=InMemoryJobStorage())
