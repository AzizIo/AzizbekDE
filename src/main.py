"""Точка входа приложения «Мир мотоциклов»."""

from database.init_db import Database
from src.login import LoginWindow


def main():
    db = Database()
    db.create_tables()
    db.insert_data()
    LoginWindow().run()


if __name__ == "__main__":
    main()
