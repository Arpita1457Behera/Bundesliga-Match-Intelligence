
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)


def test_connection():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT version();")
            )

            print("PostgreSQL connected successfully!")
            print(result.fetchone()[0])

    except Exception as error:

        print("Database connection failed:")
        print(error)


if __name__ == "__main__":
    test_connection()
