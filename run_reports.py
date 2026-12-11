from sqlalchemy import text
from db import engine

def run_reports():
    with open("sql/reports.sql", "r", encoding="utf-8") as file:
        sql_content = file.read()

    queries = [
        query.strip()
        for query in sql_content.split(";")
        if query.strip()
    ]

    with engine.connect() as connection:
        for number, query in enumerate(queries, start=1):
            print(f"\n{'=' * 40}")
            print(f"REPORT R{number}")
            print("=" * 40)

            result = connection.execute(text(query))
            rows = result.fetchall()

            if result.keys():
                print(" | ".join(result.keys()))

            if rows:
                for row in rows:
                    print(" | ".join(str(value) for value in row))
            else:
                print("No records found.")

if __name__ == "__main__":
    run_reports()