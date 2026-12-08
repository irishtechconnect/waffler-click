import os
from sqlalchemy import URL

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+pymysql",
        username=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASSWORD"),
        host=os.environ.get("DB_HOST", "localhost"),
        database=os.environ.get("DB_NAME")
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    ACCESS_MODE = os.environ.get("ACCESS_MODE", "public")
