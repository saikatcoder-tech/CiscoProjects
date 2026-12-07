import os
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Annotated

import mysql.connector
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from mysql.connector.abstracts import MySQLConnectionAbstract
from pydantic import BaseModel, ConfigDict, Field

load_dotenv(Path(__file__).with_name(".env"))

DB_CONFIG = {
    "host": os.environ["DB_HOST"],
    "port": int(os.getenv("DB_PORT", "3306")),
    "database": os.environ["DB_NAME"],
    "user": os.environ["DB_USER"],
    "password": os.environ["DB_PASSWORD"],
}

app = FastAPI(title="Employee CRUD")


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Basic"},
    )


class EmployeeBasicAuth(HTTPBasic):
    async def __call__(self, request: Request) -> HTTPBasicCredentials:
        try:
            credentials = await super().__call__(request)
        except HTTPException as exc:
            if exc.status_code != 401:
                raise
            raise unauthorized() from exc
        if credentials is None:
            raise unauthorized()
        return credentials


basic_auth = EmployeeBasicAuth()


def authenticated_db(
    credentials: Annotated[HTTPBasicCredentials, Depends(basic_auth)],
) -> Iterator[MySQLConnectionAbstract]:
    with closing(mysql.connector.connect(**DB_CONFIG)) as db:
        with closing(db.cursor()) as cursor:
            # MySQL's default text collation can ignore case and trailing spaces.
            cursor.execute(
                """
                SELECT 1 FROM users
                WHERE BINARY username = BINARY %s
                  AND BINARY password = BINARY %s
                LIMIT 1
                """,
                (credentials.username, credentials.password),
            )
            if cursor.fetchone() is None:
                raise unauthorized()
        yield db


Database = Annotated[MySQLConnectionAbstract, Depends(authenticated_db)]


class EmployeeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)


class Employee(EmployeeInput):
    id: int


def find_employee(db: MySQLConnectionAbstract, employee_id: int) -> Employee:
    with closing(db.cursor(dictionary=True)) as cursor:
        cursor.execute(
            "SELECT id, name, department FROM employees WHERE id = %s",
            (employee_id,),
        )
        row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return Employee.model_validate(row)


@app.post("/employees", status_code=201)
def create_employee(employee: EmployeeInput, db: Database) -> Employee:
    with closing(db.cursor()) as cursor:
        cursor.execute(
            "INSERT INTO employees (name, department) VALUES (%s, %s)",
            (employee.name, employee.department),
        )
        employee_id = cursor.lastrowid
    if employee_id is None:
        raise RuntimeError("MySQL did not return an inserted employee ID")
    result = find_employee(db, employee_id)
    db.commit()
    return result


@app.get("/employees")
def list_employees(db: Database) -> list[Employee]:
    with closing(db.cursor(dictionary=True)) as cursor:
        cursor.execute("SELECT id, name, department FROM employees ORDER BY id")
        return [Employee.model_validate(row) for row in cursor.fetchall()]


@app.get("/employees/{employee_id}")
def get_employee(employee_id: int, db: Database) -> Employee:
    return find_employee(db, employee_id)


@app.put("/employees/{employee_id}")
def update_employee(employee_id: int, employee: EmployeeInput, db: Database) -> Employee:
    with closing(db.cursor()) as cursor:
        cursor.execute(
            "UPDATE employees SET name = %s, department = %s WHERE id = %s",
            (employee.name, employee.department, employee_id),
        )
    # An unchanged row is still a successful update, not a 404.
    result = find_employee(db, employee_id)
    db.commit()
    return result


@app.delete("/employees/{employee_id}", status_code=204)
def delete_employee(employee_id: int, db: Database) -> Response:
    with closing(db.cursor()) as cursor:
        cursor.execute("DELETE FROM employees WHERE id = %s", (employee_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Employee not found")
    db.commit()
    return Response(status_code=204)