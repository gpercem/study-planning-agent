import io  # Capture ordinary application messages during testing.
import tempfile  # Create disposable filesystem locations for test databases.
import unittest  # Use the built-in testing framework.
from contextlib import redirect_stdout  # Keep trace output out of the test report.
from datetime import date  # Build deterministic assignment input.
from pathlib import Path  # Construct a portable temporary database path.
from adapters.fake_calendar import FakeCalendarAdapter  # Use the fake external service.
from adapters.logging_calendar import LoggingCalendarDecorator  # Preserve production logging.
from adapters.sqlite_database import connect, initialize_database  # Create and inspect SQLite.
from adapters.sqlite_memory import SQLiteMemoryStore  # Preserve real memory behavior.
from adapters.sqlite_repository import SQLiteStudyRepository  # Preserve real repository behavior.
from agent.coordinator import AgentCoordinator  # Test the new multi-agent coordinator.
from agent.orchestrator import StudyPlanningOrchestrator  # Reuse the production workflow.
from agent.planner import Planner  # Reuse the Week 10 planner.
from agent.planning_agent import PlanningAgent  # Reuse the new planning role.
from agent.planning_policy import PlanningPolicy  # Share the production session rule.
from agent.reflection_agent import ReflectionAgent  # Reuse the new review role.
from domain.models import Assignment, Student  # Build domain input.


class AgentCoordinationIntegrationTests(unittest.TestCase):  # Exercise the real integrated stack.
    def build_coordinator(self, database_path):  # Helper to build the coordinator with real SQLite adapters.
        initialize_database(database_path)
        policy = PlanningPolicy()
        planner = Planner(policy=policy)
        calendar = LoggingCalendarDecorator(FakeCalendarAdapter())
        memory = SQLiteMemoryStore(database_path)
        repository = SQLiteStudyRepository(database_path)
        orchestrator = StudyPlanningOrchestrator(
            planner=planner, calendar=calendar, memory=memory, repository=repository
        )
        planning_agent = PlanningAgent(orchestrator)
        reflection_agent = ReflectionAgent(policy)
        return AgentCoordinator(planning_agent, reflection_agent, memory)

    def test_completed_plan_is_reflected_and_memory_records_acceptance(self):  # Verify persistence.
        with tempfile.TemporaryDirectory() as temp_directory:  # Isolate database side effects.
            database_path = Path(temp_directory) / "coordination.db"  # Choose disposable SQLite.
            coordinator = self.build_coordinator(database_path)
            student = Student(1, "Coordination Student")  # Define the request owner.
            assignments = [  # Define a valid planning goal with one assignment.
                Assignment(801, "Agent Integration", date(2026, 11, 20), 1.5, 1)
            ]  # Complete the scenario input.
            capture = io.StringIO()  # Buffer the terminal trace.
            with redirect_stdout(capture):  # Capture without changing application behavior.
                plan = coordinator.run(student, assignments)  # Execute the real coordination path.
            connection = connect(database_path)  # Open the temporary database for assertions.
            reflection_events = connection.execute(  # Count persisted acceptance events.
                "SELECT COUNT(*) FROM memory_events "
                "WHERE message = 'Reflection accepted the generated study plan'"
            ).fetchone()[0]  # Extract the aggregate count.
            connection.close()  # Release the database after inspection.
            self.assertEqual(1, len(plan.items))  # Require the planning goal to produce work.
            self.assertEqual(1, reflection_events)  # Require exactly one durable review verdict.
            self.assertIn("REFLECTION -> ACCEPTED", capture.getvalue())  # Require trace evidence.

    def test_conflicting_schedule_is_rejected_and_not_returned(self):  # Reject conflicting plans safely.
        with tempfile.TemporaryDirectory() as temp_directory:
            database_path = Path(temp_directory) / "conflict.db"
            coordinator = self.build_coordinator(database_path)
            student = Student(1, "Conflict Student")
            assignments = [  # 3 assignments for 2 FakeCalendarAdapter slots causes a duplicate slot.
                Assignment(802, "Task One", date(2026, 11, 20), 1.5, 1),
                Assignment(803, "Task Two", date(2026, 11, 21), 1.5, 2),
                Assignment(804, "Task Three", date(2026, 11, 22), 1.5, 3),
            ]
            capture = io.StringIO()
            with redirect_stdout(capture):
                plan = coordinator.run(student, assignments)
            connection = connect(database_path)
            try:
                request_row = connection.execute(
                    "SELECT request_id, status FROM planning_requests ORDER BY request_id DESC LIMIT 1"
                ).fetchone()
                rejection_messages = connection.execute(
                    "SELECT message FROM memory_events WHERE request_id = ? AND message LIKE 'Reflection rejected%'",
                    (request_row[0],),
                ).fetchall()
            finally:
                connection.close()
            self.assertEqual(0, len(plan.items))  # Rejected plan must not be returned as valid.
            self.assertIsNotNone(coordinator.last_reflection)
            self.assertFalse(coordinator.last_reflection.accepted)
            self.assertEqual("Rejected", request_row[1])
            self.assertEqual(1, len(rejection_messages))
            self.assertIn("duplicate calendar slot detected", rejection_messages[0][0])
            self.assertIn("REFLECTION -> REJECTED", capture.getvalue())
            self.assertNotIn("REFLECTION -> ACCEPTED", capture.getvalue())

    def test_missing_input_skips_reflection(self):  # Do not reflect when assignments are missing.
        with tempfile.TemporaryDirectory() as temp_directory:
            database_path = Path(temp_directory) / "missing.db"
            coordinator = self.build_coordinator(database_path)
            student = Student(1, "Waiting Student")
            with redirect_stdout(io.StringIO()):
                plan = coordinator.run(student, [])
            connection = connect(database_path)
            try:
                status = connection.execute(
                    "SELECT status FROM planning_requests ORDER BY request_id DESC LIMIT 1"
                ).fetchone()[0]
                stopped_events = connection.execute(
                    "SELECT COUNT(*) FROM memory_events WHERE message = 'Coordination stopped before reflection: WaitingForInput'"
                ).fetchone()[0]
            finally:
                connection.close()
            self.assertEqual(0, len(plan.items))
            self.assertIsNone(coordinator.last_reflection)
            self.assertEqual("WaitingForInput", status)
            self.assertEqual(1, stopped_events)


if __name__ == "__main__":  # Allow focused debugging.
    unittest.main()  # Execute the integration test.
