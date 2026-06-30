from src.database.connect import connect_db


def get_codes() -> list:
    con = connect_db()
    df = con.execute("""
    SELECT コード FROM stocks
    """).df()

    return df.values.flatten().tolist()
