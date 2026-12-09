import os
from datetime import date
from decimal import Decimal

import mysql.connector
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

load_dotenv()
app = FastAPI()

#make the connection with db
def get_db():
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "4000")),
        user=os.getenv("DB_USERNAME"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_DATABASE", "employee_db"),
        ssl_ca=os.getenv("DB_CA"),
        ssl_verify_cert = True,
        ssl_verify_identity = True
    )
    try:
        yield connection
    finally:
        connection.close()


#creating the model
class EmployeeData(BaseModel):
    first_name: str
    last_name: str
    email: str
    department: str | None = None
    salary: Decimal | None = None
    hire_date: date | None = None


#Create : add an employee
@app.post("/employees")
def create_employee(data: EmployeeData, db=Depends(get_db)):
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO employee
                (first_name, last_name, email, department, salary, hire_date)
            VALUES(%s, %s, %s, %s, %s, %s)
            """,
            (
                data.first_name,
                data.last_name,
                data.email,
                data.department,
                data.salary,
                data.hire_date,
            ),
        )
        db.commit()
        return {"employee_id": cursor.lastrowid, **data.model_dump()}
    finally:
        cursor.close()

# READ: get all employees
@app.get("/employees")
def read_employees(db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM employee")
        return cursor.fetchall()
    finally:
        cursor.close()

# Read: get one employee by id
@app.get("/employees/{employee_id}")
def read_employee(employee_id: int, db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM employee WHERE employee_id=%s",
            (employee_id,),
        )
        employee = cursor.fetchone()

        if employee is None:
            raise HTTPException(status_code=404, detail="Employee not found")

        return employee
    finally:
        cursor.close()

#UPDATE: replace an employee's fields
@app.put("/employees/{employee_id}")
def update_employee(employee_id: int, data: EmployeeData, db=Depends(get_db),):
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            UPDATE employee
            Set first_name = %s, last_name = %s, email = %s,
                department = %s, salary = %s, hire_date =%s
            WHERE employee_id = %s
            """,
            (
                data.first_name,
                data.last_name,
                data.email,
                data.department,
                data.salary,
                data.hire_date,
                employee_id,
            ),
        )
        db.commit()

        cursor.execute(
            "SELECT * FROM employee WHERE employee_id=%s",
            (employee_id,),
        )
        employee = cursor.fetchone()

        if employee is None:
            raise HTTPException(status_code=404, detail="Employee not found")

        return employee
    finally:
        cursor.close()

#DELETE: remove an employee
@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: int, db=Depends(get_db)):
    cursor = db.cursor()
    try:
        cursor.execute(
            "DELETE FROM employee WHERE employee_id=%s",
            (employee_id,),
        )
        db.commit()

        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Employee not found")

        return {"message": "employee deleted"}
    finally:
        cursor.close()