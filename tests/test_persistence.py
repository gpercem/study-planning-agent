from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from adapters.fake_calendar import FakeCalendarAdapter
from adapters.sqlite_database import initialize_database
from adapters.sqlite_memory import SQLiteMemoryStore
from adapters.sqlite_repository import SQLiteStudyRepository
from agent.orchestrator import StudyPlanningOrchestrator
from agent.planner import Planner
from run import build_demo_input


ROOT = Path(__file__).resolve().parents[1]


class PersistenceTests(unittest.TestCase):
    def test_cli_scenarios(self):
        scenarios = [
            ([], 'Completed', 2, 1, 2, 6, 'success'),
            (['--no-assignments'], 'WaitingForInput', 0, 0, 0, 2, None),
            (['--calendar-fail'], 'Failed', 2, 0, 0, 3, 'failed'),
        ]
        for flags, state, assignments, plans, items, events, tool_status in scenarios:
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as directory:
                result = subprocess.run(
                    [sys.executable, str(ROOT / 'run.py'), '--reset-db', *flags],
                    cwd=directory, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                with closing(sqlite3.connect(Path(directory) / 'study_planning_agent.db')) as connection:
                    for table, expected in [('students', 1), ('assignments', assignments),
                                            ('planning_requests', 1), ('study_plans', plans),
                                            ('plan_items', items), ('memory_events', events),
                                            ('tool_calls', int(tool_status is not None))]:
                        self.assertEqual(connection.execute(f'SELECT count(*) FROM {table}').fetchone()[0], expected, table)
                    self.assertEqual(connection.execute('SELECT status FROM planning_requests').fetchone()[0], state)
                    self.assertEqual(connection.execute('SELECT DISTINCT request_id FROM memory_events').fetchall(), [(1,)])
                    if tool_status:
                        self.assertEqual(connection.execute('SELECT status, request_id FROM tool_calls').fetchone(), (tool_status, 1))
                    self.assertEqual(connection.execute('PRAGMA foreign_key_check').fetchall(), [])
                    if items:
                        rows = connection.execute('SELECT a.title, pi.planned_hours FROM plan_items pi JOIN assignments a ON a.assignment_id = pi.assignment_id ORDER BY pi.plan_item_id').fetchall()
                        self.assertEqual(rows, [('Relational Data Model', 2.0), ('SQLite Persistence', 2.0)])
                inspection = subprocess.run([sys.executable, str(ROOT / 'inspect_database.py')], cwd=directory, capture_output=True, text=True)
                self.assertEqual(inspection.returncode, 0, inspection.stderr)
                self.assertIn(f'state={state}', inspection.stdout)
                self.assertEqual(inspection.stdout.count('PLAN ROW ->'), items)

    def test_each_workflow_gets_its_own_request(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / 'test.db'
            initialize_database(database)
            application = StudyPlanningOrchestrator(Planner(), FakeCalendarAdapter(), SQLiteMemoryStore(database), SQLiteStudyRepository(database))
            student, assignments = build_demo_input()
            with redirect_stdout(StringIO()):
                application.generate_plan(student, assignments)
                application.generate_plan(student, [])
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute('SELECT status FROM planning_requests ORDER BY request_id').fetchall(), [('Completed',), ('WaitingForInput',)])
                self.assertEqual(connection.execute('SELECT request_id, count(*) FROM memory_events GROUP BY request_id ORDER BY request_id').fetchall(), [(1, 6), (2, 2)])
                self.assertEqual(connection.execute('SELECT count(*) FROM students').fetchone()[0], 1)
                self.assertEqual(connection.execute('SELECT count(*) FROM assignments').fetchone()[0], 2)


if __name__ == '__main__':
    unittest.main()
