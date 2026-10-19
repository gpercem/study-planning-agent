import sqlite3
from pathlib import Path


def inspect_database(database_path="study_planning.db"):
    if not Path(database_path).exists():
        print(f"Database not found: {database_path}. Run python run.py first.")
        return

    with sqlite3.connect(database_path) as connection:
        for table in (
            "students",
            "assignments",
            "planning_requests",
            "study_plans",
            "plan_items",
            "memory_events",
            "tool_calls",
        ):
            rows = connection.execute(f"SELECT * FROM {table}").fetchall()
            print(f"\n{table} ({len(rows)} rows)")
            for row in rows:
                print(row)

        print("\nReconstructed plan items (joined rows)")
        rows = connection.execute(
            """
            SELECT study_plans.plan_id, students.name, plan_items.scheduled_slot,
                   assignments.title, plan_items.planned_hours
            FROM study_plans
            JOIN students ON students.student_id = study_plans.student_id
            JOIN plan_items ON plan_items.plan_id = study_plans.plan_id
            JOIN assignments ON assignments.assignment_id = plan_items.assignment_id
            ORDER BY study_plans.plan_id, plan_items.plan_item_id
            """
        ).fetchall()
        for row in rows:
            print(row)


if __name__ == "__main__":
    inspect_database()
