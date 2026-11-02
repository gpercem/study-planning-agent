# Useful SQL Inspection Queries

Run these queries with a SQLite browser, or compare them with `inspect_database.py`.

```sql
SELECT * FROM students;
SELECT * FROM assignments;
SELECT * FROM planning_requests;
SELECT * FROM memory_events;
SELECT * FROM tool_calls;
```

Reconstruct a stored plan with a relational join. Choose an existing plan identifier in place of `1`:

```sql
SELECT a.title, pi.scheduled_slot, pi.planned_hours
FROM plan_items AS pi
JOIN assignments AS a ON a.assignment_id = pi.assignment_id
WHERE pi.plan_id = 1
ORDER BY pi.plan_item_id;
```

Inspect the latest request and its memory and tool traces:

```sql
SELECT request_id, student_id, status, created_at, updated_at
FROM planning_requests
ORDER BY request_id DESC
LIMIT 1;

SELECT event_type, message, created_at
FROM memory_events
WHERE request_id = (SELECT MAX(request_id) FROM planning_requests)
ORDER BY memory_event_id;

SELECT tool_name, status, details, created_at
FROM tool_calls
WHERE request_id = (SELECT MAX(request_id) FROM planning_requests)
ORDER BY tool_call_id;
```

Normalization separates information without discarding it. Primary keys identify rows, foreign keys preserve relationships, and joins reconstruct the view required by the application.
