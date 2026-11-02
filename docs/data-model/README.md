# Week 6 Data Model Artefacts

The Study Planning Agent stores business data and agent workflow history in a normalized SQLite database.

- [Conceptual model](conceptual-model.md) names the concepts and their relationships.
- [Relational schema](relational-schema.md) shows tables, columns, primary keys, and foreign keys.
- [Normalization notes](normalization.md) explain 1NF, 2NF, 3NF, and the anomalies avoided by the design.
- [Model-to-database mapping](mapping.md) connects Python objects and agent concepts to repository operations.
- [Inspection queries](queries.md) demonstrate how to inspect history and reconstruct plans with joins.

The executable schema is [db/schema.sql](../../db/schema.sql). Run `python run.py --reset-db`, then `python inspect_database.py` from the repository root to compare persisted rows with the model. `python -m unittest discover -s tests -v` verifies success, missing input, calendar failure, and repeated requests using temporary databases.
