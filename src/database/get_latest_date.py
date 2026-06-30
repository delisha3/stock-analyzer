from src.database.connect import connect_db


def get_latest_date():
    con = connect_db()
    cursor = con.cursor()
    table = "stock_prices"
    cursor.execute(f"""SELECT MAX(Date) AS latest_date FROM {table}""")

    latest_date = cursor.fetchone()[0]

    return latest_date
