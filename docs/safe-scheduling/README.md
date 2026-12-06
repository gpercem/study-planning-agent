# Safe Scheduling and Agent Reflection Challenge

## Overview

This extension improves how the Study Planning Agent detects and handles scheduling conflicts. Previously, if a student had more assignments than available calendar slots, `Planner` wrapped around the slot list (`availability[index % len(availability)]`) and `AgentCoordinator` still returned the conflicting plan even when `ReflectionAgent` rejected it.

Now:
1. `ReflectionAgent` detects duplicate calendar slots and reports the exact conflicting slot names (for example, `duplicate calendar slot detected: Monday 14:00-16:00`).
2. `AgentCoordinator` stops rejected plans from being returned as valid schedules, returns an empty `StudyPlan`, updates the SQLite request state to `Rejected`, and saves the rejection reason in `memory_events` linked to `request_id`.
3. `Planner` safely handles empty calendar availability without crashing, and `run.py` supports `--conflict` to demonstrate a deterministic 3-assignment vs. 2-slot conflict.

## State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Observing: request created
    Observing --> WaitingForInput: no assignments
    Observing --> CallingCalendarTool: assignments provided
    CallingCalendarTool --> Failed: calendar error
    CallingCalendarTool --> Planning: slots received
    Planning --> Completed: candidate plan saved
    Completed --> Completed: reflection accepted
    Completed --> Rejected: reflection found conflict or policy issue
    WaitingForInput --> [*]
    Failed --> [*]
    Rejected --> [*]
```

## Sequence Diagram (Accepted vs. Conflict Rejected)

```mermaid
sequenceDiagram
    actor Student
    participant Coordinator as AgentCoordinator
    participant Planning as PlanningAgent
    participant Core as StudyPlanningOrchestrator
    participant Calendar as CalendarPort
    participant DB as SQLite (Repository & Memory)
    participant Review as ReflectionAgent

    Student->>Coordinator: run(student, assignments)
    Coordinator->>Planning: execute(student, assignments)
    Planning->>Core: generate_plan(student, assignments)
    Core->>DB: save student, assignments, create request
    Core->>Calendar: get_availability()
    Calendar-->>Core: available slots
    Core->>DB: log tool call, save candidate plan, state=Completed
    Core-->>Planning: candidate StudyPlan
    Planning-->>Coordinator: candidate StudyPlan
    Coordinator->>Review: review(assignments, plan)
    Review-->>Coordinator: ReflectionResult
    alt reflection.accepted == True
        Coordinator->>DB: memory.append("Reflection accepted...", request_id)
        Coordinator-->>Student: valid StudyPlan
    else reflection.accepted == False (e.g. duplicate slot)
        Coordinator->>DB: memory.append("Reflection rejected...", request_id)
        Coordinator->>Core: move_to(AgentState.REJECTED, request_id)
        Core->>DB: update planning_requests status='Rejected'
        Coordinator-->>Student: empty StudyPlan (rejected plan blocked)
    end
```

## Traceability

| Requirement | Implementation | Tests | Runtime / SQLite Evidence |
|---|---|---|---|
| Detect duplicate calendar slot conflicts | `agent/reflection_agent.py` | `tests/test_reflection_agent.py` (`test_rejects_duplicate_calendar_slot`) | `REFLECTION ISSUE -> duplicate calendar slot detected: Monday 14:00-16:00` |
| Block rejected plans from being returned | `agent/coordinator.py`, `run.py` | `tests/test_agent_coordination.py` (`test_conflicting_schedule_is_rejected_and_not_returned`) | `PLAN -> No valid study plan available.` |
| Persist rejected state and reason in SQLite | `agent/states.py`, `agent/orchestrator.py`, `agent/coordinator.py`, `inspect_database.py` | `tests/test_acceptance_workflows.py` (`test_given_conflicting_schedule_when_coordinated_then_plan_is_rejected`) | `planning_requests.status = 'Rejected'` and `memory_events` row linked to `request_id` |
| Keep missing-input and tool-failure paths safe | `agent/orchestrator.py`, `agent/coordinator.py` | `tests/test_agent_coordination.py` (`test_missing_input_skips_reflection`), `tests/test_acceptance_workflows.py` | `WaitingForInput` / `Failed`; reflection skipped |
| Evaluate all scenarios with metrics | `evaluate_agent.py` | `python evaluate_agent.py` | `CONTROLLED BEHAVIOR RATE -> 5/5 = 100.0%` (`schedule_conflict=1`) |

## Verification Commands and Observed Evidence

```powershell
python -m unittest discover -s tests -v
python evaluate_agent.py
python run.py --reset-db
python inspect_database.py
python run.py --reset-db --conflict
python inspect_database.py
```

Observed results:
- **Unit, integration, system, and acceptance tests:** 17 tests passed (`OK`), including 4 new tests covering duplicate slot detection, blocking rejected plans, skipping reflection on missing input, and end-to-end conflict acceptance.
- **Agent evaluation (`evaluate_agent.py`):** 5/5 controlled behavior (`100.0%`), 2/2 goal completion reliability (`100.0%`) on feasible scenarios, and 1 detected `schedule_conflict` with `unexpected=0`.
- **SQLite inspection after `python run.py --reset-db --conflict`:** `planning_requests` ends in `state=Rejected`, and `memory_events` contains both the rejection reason (`duplicate calendar slot detected: Monday 14:00-16:00`) and `State: Rejected`.
