import sqlite3
from pathlib import Path

from ports.study_repository import StudyRepository


class SQLiteStudyRepository(StudyRepository):
    def __init__(self, database_path="study_planning.db"):
        self.database_path = Path(database_path)
        self.schema_path = Path(__file__).resolve().parents[1] / "db" / "schema.sql"

    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self._connect() as connection:
            connection.executescript(self.schema_path.read_text(encoding="utf-8"))

    def save_student(self, student):
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO students (student_id, name)
                VALUES (?, ?)
                ON CONFLICT(student_id) DO UPDATE SET name = excluded.name
                """,
                (student.student_id, student.name),
            )

    def save_assignments(self, student_id, assignments):
        with self._connect() as connection:
            connection.executemany(
                """
                INSERT INTO assignments
                    (assignment_id, student_id, title, deadline, estimated_hours, priority)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(assignment_id) DO UPDATE SET
                    student_id = excluded.student_id,
                    title = excluded.title,
                    deadline = excluded.deadline,
                    estimated_hours = excluded.estimated_hours,
                    priority = excluded.priority
                """,
                [
                    (
                        assignment.assignment_id,
                        student_id,
                        assignment.title,
                        assignment.deadline.isoformat(),
                        assignment.estimated_hours,
                        assignment.priority,
                    )
                    for assignment in assignments
                ],
            )

    def create_request(self, student_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO planning_requests (student_id, status) VALUES (?, ?)",
                (student_id, "Created"),
            )
            return cursor.lastrowid

    def update_request_state(self, request_id, state):
        state_value = state.value if hasattr(state, "value") else str(state)
        with self._connect() as connection:
            connection.execute(
                "UPDATE planning_requests SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE request_id = ?",
                (state_value, request_id),
            )

    def log_tool_call(self, request_id, tool_name, status, details):
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO tool_calls (request_id, tool_name, status, details)
                VALUES (?, ?, ?, ?)
                """,
                (request_id, tool_name, status, details),
            )

    def save_plan(self, plan):
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO study_plans (student_id) VALUES (?)",
                (plan.student.student_id,),
            )
            plan_id = cursor.lastrowid
            connection.executemany(
                """
                INSERT INTO plan_items (plan_id, assignment_id, scheduled_slot, planned_hours)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (
                        plan_id,
                        item.assignment.assignment_id,
                        item.scheduled_slot,
                        item.planned_hours,
                    )
                    for item in plan.items
                ],
            )
            return plan_id
