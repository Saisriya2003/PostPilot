import sys
import os
sys.path.insert(0, os.getcwd())

from app.database.connection import DATABASE_URL
from sqlalchemy import create_engine, text

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    res = conn.execute(text(
        "SELECT table_name, column_name, udt_name FROM information_schema.columns WHERE udt_name LIKE '%userroleenum%'"
    ))
    print("UserRoleEnum Columns:", res.fetchall())

    res_labels = conn.execute(text(
        "SELECT enumlabel FROM pg_enum JOIN pg_type ON pg_enum.enumtypid = pg_type.oid WHERE typname = 'userroleenum'"
    ))
    print("Current Enum Labels:", [row[0] for row in res_labels])
