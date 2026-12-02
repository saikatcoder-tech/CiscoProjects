from fastapi import FastAPI, HTTPException
import mysql.connector
from decimal import Decimal
from pydantic import BaseModel


app = FastAPI(title="Employee Management API")


def connect_to_mysql():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Iamsaikat@1",
        database="employee_db",
    )

@app.get("/employees")
def get_employees():
    with connect_to_mysql() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT * FROM employees ORDER BY id")
            return cursor.fetchall()


class NewEmployee(BaseModel):
    name: str
    role: str
    department: str
    salary: Decimal
    location: str


@app.post("/employees", status_code=201)
def add_employee(employee: NewEmployee):
    with connect_to_mysql() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO employees (name, `role`, department, salary, location)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    employee.name,
                    employee.role,
                    employee.department,
                    employee.salary,
                    employee.location,
                ),
            )
            connection.commit()
            return {"id": cursor.lastrowid}


@app.get("/employees/{employee_id}")
def get_employee(employee_id: int):
    with connect_to_mysql() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT * FROM employees WHERE id = %s", (employee_id,))
            employee = cursor.fetchone()
            if employee is None:
                raise HTTPException(404, "Employee not found.")
            return employee


@app.put("/employees/{employee_id}", status_code=204)
def update_employee(employee_id: int, employee: NewEmployee):
    with connect_to_mysql() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE employees SET name = %s, `role` = %s, department = %s,
                    salary = %s, location = %s WHERE id = %s
                """,
                (employee.name, employee.role, employee.department,
                 employee.salary, employee.location, employee_id),
            )
            # MySQL can report zero changed rows when the values are unchanged.
            if cursor.rowcount == 0:
                cursor.execute("SELECT id FROM employees WHERE id = %s", (employee_id,))
                if cursor.fetchone() is None:
                    raise HTTPException(404, "Employee not found.")
            connection.commit()


@app.delete("/employees/{employee_id}", status_code=204)
def delete_employee(employee_id: int):
    with connect_to_mysql() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM employees WHERE id = %s", (employee_id,))
            if cursor.rowcount == 0:
                raise HTTPException(404, "Employee not found.")
            connection.commit()