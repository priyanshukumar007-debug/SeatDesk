from db import engine
from sqlalchemy import inspect

inspector = inspect(engine)

for table in inspector.get_table_names():
    print(f"\nTable: {table}")

    for column in inspector.get_columns(table):
        print(
            column["name"],
            column["type"],
            "Nullable:", column["nullable"]
        )