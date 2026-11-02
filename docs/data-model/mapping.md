# Model-to-Database Mapping

| Python / agent concept | Relational representation | Mapping note |
|---|---|---|
| `Student` | `students` | `student_id` becomes the primary key. |
| `Assignment` | `assignments` | The owning student is stored as a `student_id` foreign key. A Python `date` is stored as ISO text. |
| `StudyPlan` | `study_plans` | One plan header row identifies the owner and creation time. |
| `PlanItem` | `plan_items` | Association table links a plan to an assignment and stores scheduling attributes. |
| Planning request state | `planning_requests` | The latest agent workflow state is persistent task state. |
| Agent memory | `memory_events` | Chronological events survive process termination. |
| Calendar tool trace | `tool_calls` | Tool name, status, details, and time are logged separately from business data. |

The domain model does not need to become identical to the database model. The SQLite repository translates between the two representations.

## Code traceability

| Concept | Mapping operation | Stored relationship |
|---|---|---|
| `Student` | `SQLiteStudyRepository.save_student` | `students.student_id` identifies the owner. |
| `Assignment` | `SQLiteStudyRepository.save_assignments` | `assignments.student_id` references the student; deadlines use `date.isoformat()`. |
| `StudyPlan` and `PlanItem` | `SQLiteStudyRepository.save_plan` | Inserts the plan header, then items using the generated `plan_id` and existing `assignment_id`. |
| Planning request | `create_request` and `update_request_state` | A new request is created for every `generate_plan` call; `AgentState.value` supplies the stored status text. |
| Memory | `SQLiteMemoryStore.append` and `load` | Events carry the current `request_id`; `load` returns messages in insertion order. |
| Tool trace | `SQLiteStudyRepository.log_tool_call` | Success or failure details reference the same request. |

These repository methods are implemented in `adapters/sqlite_repository.py`. `run.py` initializes `db/schema.sql` through `adapters/sqlite_database.py` and injects the concrete adapters. `agent/orchestrator.py` saves the student before assignments and requests, then saves the plan after successful calendar access. Missing input persists `WaitingForInput`; calendar failure persists `Failed`; neither creates a plan.

`inspect_database.py` joins plan headers with students and plan items with assignments to display stored domain facts. The domain objects in `domain/models.py` and scheduling rules in `agent/planner.py` remain independent of SQLite.
