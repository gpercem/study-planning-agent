# Normalization Notes

## A deliberately bad design

Imagine one table like this:

```text
STUDY_PLAN_RAW(
  student_id,
  student_name,
  assignment1_title,
  assignment1_deadline,
  assignment2_title,
  assignment2_deadline,
  plan_date,
  calendar_tool_status
)
```

Problems:

- repeating assignment groups violate the idea of First Normal Form;
- the student's name would be duplicated across many rows;
- tool-call data is mixed with business data;
- adding a third assignment changes the table structure;
- updates can create inconsistent copies of the same fact.

## 1NF

Store one value per field and one row per repeating item. Assignments become separate rows.

## 2NF

Keep facts dependent on the whole key. In this teaching schema, most tables use a single-column primary key. Relationship facts such as `scheduled_slot` belong in `PLAN_ITEMS`.

## 3NF

Remove transitive and redundant facts. `ASSIGNMENTS` stores `student_id`, not a repeated `student_name`. The name is obtained by joining with `STUDENTS`.

## Result

The schema separates students, assignments, plans, plan items, planning requests, memory events, and tool-call logs. Each relation has a focused purpose, and foreign keys connect related facts.

| Form | Beginner-friendly question | Week 6 example |
|---|---|---|
| 1NF | Does each field hold one atomic value, with repeating items represented as rows? | Do not create `assignment1_title`, `assignment2_title` columns. |
| 2NF | Does a row describe facts that belong to its key? | Scheduling facts belong to `PLAN_ITEMS`, not `STUDENTS`. |
| 3NF | Are we avoiding copied facts that can be obtained through relationships? | `ASSIGNMENTS` stores `student_id`, not a repeated `student_name`. |

If Alex changes their name, a normalized design updates one `STUDENTS` row. A duplicated design could require editing every assignment or plan row that copied the old name.

## Insertion and deletion anomalies

In a single combined table, adding a student before any assignment exists can require empty assignment fields or a fabricated assignment. Separate `STUDENTS` rows allow the student and a waiting planning request to exist without assignments.

Deleting the last scheduled item from a combined table could also erase the only copy of a student's name or assignment details. Separate `STUDENTS`, `ASSIGNMENTS`, and `PLAN_ITEMS` preserve those independent facts. Foreign keys reject orphan references rather than silently disconnecting a plan item from its assignment.
