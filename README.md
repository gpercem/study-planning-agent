# Study Planning Agent 
 
**Course:** Software Engineering and AI Agent Fundamentals   
**Course code:** GAINBAN-SZOFMEIN-1   
**Project type:** Semester laboratory project 
 
## About This Repository 
 
This repository contains the semester project and laboratory artefacts for the Software Engineering and AI Agent Fundamentals course. 
 
The project is developed incrementally. Each laboratory adds software engineering documentation, models, source code, tests, or AI-agent-related components. 
 
## Current Repository Structure 
 
```text
study-planning-agent/
|-- README.md
|-- run.py
|-- inspect_database.py
|-- lab_agent.py
|-- agent/
|-- domain/
|-- ports/
|-- adapters/
|-- db/
|   `-- schema.sql
|-- tests/
|   `-- test_persistence.py
|-- notes/
`-- docs/
    |-- architecture/
    |-- models/
    |-- data-model/
    |-- stakeholders.md
    |-- requirements.md
    |-- user-stories.md
    `-- use-cases.md
``` 
 
## Week 1 - Git Collaboration and AI Agent Fundamentals 
 
Week 1 introduces Git/GitHub collaboration and a deterministic mini-agent simulator. 
 
Topics: 
- repository and commit workflow 
- task branches 
- GitHub Issues 
- Pull Requests 
- autonomy 
- tool use 
- memory 
- action 
 
### Run the Week 1 Demo 
 
```bash 
python lab_agent.py 
``` 
 
If your system uses `python3`: 
 
```bash 
python3 lab_agent.py 
``` 
 
### Week 1 Output Files 
 
- `lab_agent.py` - observe/decide/act logic 
- `agent_memory.json` - persistent memory 
- `agent_output.txt` - file-system action produced by the agent 
- `notes/week1.md` - project artefact created/managed by the agent 
 
## Development Workflow 
 
The project uses `main` as the stable integrated branch. 
 
For each task or laboratory: 
 
```text 
main 
  -> create a task branch 
  -> make and review changes 
  -> git add / git commit 
  -> git push 
  -> Pull Request 
  -> merge into main 
  -> git switch main 
  -> git pull 
``` 
 
Do not begin a new laboratory from an old task branch. 
 

 
## Course 
 
Software Engineering and AI Agent Fundamentals   
GAINBAN-SZOFMEIN-1 

## Week 2 - Requirements Engineering 
 
Week 2 adds stakeholder analysis, functional and non-functional requirements, AI-agent boundaries, user stories, acceptance criteria, traceability, and a Mermaid use-case-style model. The artefacts are stored in `docs/`. 
 
## Application Status 
 
The current application runs through `run.py`, with domain objects, a planner and orchestrator, persistence ports, and SQLite adapters. `lab_agent.py` remains the original Week 1 demonstration.
 
## Current Project Status 
 
- Week 1: completed - Git workflow and introductory agent simulator 
- Week 2: completed - requirements engineering and use-case modeling 
- Week 3: completed - structural models and Python domain model
- Week 4: completed - behavioral models and executable agent workflow
- Week 5: completed - architectural decomposition and interfaces
- Week 6: completed - conceptual data model, relational design, normalization and SQLite persistence
- Week 7: next - coding standards, code review, branching and traceability

## Week 6 - Data Modeling and Persistence

Week 6 maps the Study Planning Agent domain model to a normalized relational schema and adds SQLite persistence using Python's standard library. Students, assignments, plans, and plan items are stored as business data. Planning-request state, memory events, and calendar tool calls persist the agent workflow.

The [data-model documentation](docs/data-model/README.md) explains the conceptual model, relational design, normalization, mapping, and SQL inspection queries. The executable schema is [db/schema.sql](db/schema.sql). Database details stay in the adapters; the domain and planner contain no SQLite code.

From the repository root, run the success scenario and inspect its stored rows:

```powershell
python run.py --reset-db
python inspect_database.py
```

Expected counts are 1 student, 2 assignments, 1 planning request, 1 study plan, 2 plan items, 6 memory events, and 1 successful tool call. The request ends in `Completed`. Inspection joins the normalized tables to reconstruct the latest plan.

Check the alternative outcomes:

```powershell
python run.py --reset-db --no-assignments
python inspect_database.py
python run.py --reset-db --calendar-fail
python inspect_database.py
```

Missing input ends in `WaitingForInput`, with no assignments, plans, or tool calls and 2 memory events. Calendar failure ends in `Failed`, with 2 assignments, no plans, 3 memory events, and 1 failed tool call. Each scenario stores 1 student and 1 request. Memory and tool events reference their planning request.

`--reset-db` deletes the local demonstration database and starts fresh. Omit it to retain previous requests and plans. Repeated runs update the same demo student and assignments while adding a new planning request each time. Runtime `*.db`, `*.db-shm`, and `*.db-wal` files are ignored by Git; `db/schema.sql` is version controlled.

Run the persistence checks, which use temporary databases:

```powershell
python -m unittest discover -s tests -v
```
