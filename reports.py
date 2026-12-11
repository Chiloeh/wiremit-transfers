"""Print the results of queries.sql against the configured database."""
from database import ROOT, connect


def print_reports():
    with connect() as db:
        for statement in (ROOT / "queries.sql").read_text().split(";"):
            if not statement.strip():
                continue
            cursor = db.execute(statement)
            print(statement.strip().splitlines()[0].removeprefix("-- "))
            print(" | ".join(column[0] for column in cursor.description))
            for row in cursor:
                print(" | ".join(str(value) for value in row))
            print()


if __name__ == "__main__":
    print_reports()
