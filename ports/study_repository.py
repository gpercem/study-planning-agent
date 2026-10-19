from abc import ABC, abstractmethod


class StudyRepository(ABC):
    """Persistence operations required by the study planning use case."""

    @abstractmethod
    def save_student(self, student):
        raise NotImplementedError

    @abstractmethod
    def save_assignments(self, student_id, assignments):
        raise NotImplementedError

    @abstractmethod
    def create_request(self, student_id):
        raise NotImplementedError

    @abstractmethod
    def update_request_state(self, request_id, state):
        raise NotImplementedError

    @abstractmethod
    def log_tool_call(self, request_id, tool_name, status, details):
        raise NotImplementedError

    @abstractmethod
    def save_plan(self, plan):
        raise NotImplementedError
