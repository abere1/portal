import csv , io
from fastapi import FastAPI , Depends, UploadFile
import jwt 
import random
from model import loginrequest , course 
from datetime import datetime , timedelta , timezone 
import psycopg 
from config import SECRET_KEY , DATABASE_URL
from datetime import date 
from typing import Literal
from pwdlib import PasswordHash
from model import usercreate , reg_course
from fastapi import HTTPException
from utils import get_current_user , require_role ,generate_tempo_password
from get_connection import get_connection
from errors import courseTermMismatch
hasher =PasswordHash.recommended()
app = FastAPI()
@app.get("/")
def home():
    return { "message": "school portal api is running"}
@app.get("/students", dependencies=[Depends(require_role("admin"))])
def list_students():
    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute(" select id,first_name, last_name,email   from users where role='student'").fetchall()

    return {"students": rows }
@app.post("/users" , dependencies=[Depends(require_role("admin"))])
def create_user(data: usercreate):
    hashed_password =hasher.hash(data.password)
    try:
        with psycopg.connect(DATABASE_URL) as conn:
            with conn.cursor() as cur:
                cur.execute(""" insert into users (first_name, last_name, role,email, date_of_birth,password_hash) values(%s,%s,%s, %s,%s, %s)  
                returning id , created_at""", (data.first_name, data.last_name, data.role.lower(), data.email, data.date_of_birth, hashed_password), )
                user_id, created_at= cur.fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="email already registered")
    return {"id": user_id, "created_at":created_at}
@app.post("/login")
def login(data: loginrequest ):
    with psycopg.connect(DATABASE_URL)  as conn:
        row =conn.execute("select id, password_hash, role from users where email= %s", (data.email,)).fetchone()
        if row is None :
            raise HTTPException(status_code =401, detail="invalid emial addres ")
        user_id , stored_hash, role= row
        if not hasher.verify(data.password, stored_hash):
            raise HTTPException(status_code=401, detail="incorrect password")
        payload={
            "sub": str(user_id),
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),}
         
        token=jwt.encode(payload, SECRET_KEY, algorithm ="HS256" )
        return { "access_token": token , "token_type": "bearer"}
@app.get("/get_me")
def get_current_user(user = Depends(get_current_user)):
    return user 
@app.post("/me/register" , dependencies=[Depends(require_role("student"))])
def register_course(data: reg_course, user=Depends(get_current_user)):
    try:
       with get_connection() as conn:
            course= conn.execute(""" select id, term, year  from courses where code= %s  returning id, term, year""", (data.code)).fetchone()
            if course[1] not in ["both", data.term]:
                raise  courseTermMismatch
            row=conn.execute("insert into enrolments (student_id ,course_id) values(%s, %s) returning student_id , course_id ", (user["id"], course[0]), )
    except courseTermMismatch as e :
        raise HTTPException(status_code=400, detail=e)
    return {"student_id": row[0], "course_id": row[1]}
@app.post("/courses",status_code=201, dependencies=[Depends(require_role("admin"))])
def create_course(data : course):
    try :
        with get_connection() as conn:
            role= conn.execute("select role from users where id=%s", (data.teacher_id,)).fetchone()
            if  role is None or role[0] != "teacher" :
                raise ValueError("there is not teacher with this id ")
            row=conn.execute(
                """ insert into courses (code , name , year, term, teacher_id) values(%s ,%s,%s,%s, %s) 
                  returning id ,  code, name, year, term , teacher_id""",
                 (data.code, data.name, data.year,data.term, data.teacher_id)
            ).fetchone()
    except ValueError:
        raise HTTPException(status_code=400, detail="teacher doesnt exist")
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="This course is already offered for that year and term")
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status_code=400, detail="Teacher does not exist")
    return { "id": row[0],
             "code": row[1],
               "name":row[2], 
               "year": row[3],
                 "term": row[4], 
                 "teacher_id":row[5]}
@app.get("/courses", dependencies=[Depends(get_current_user)])
def get_course():
    with get_connection() as conn:
        row = conn.execute("""
   select c.id, c.code , c.name , c.year , c.term , u.first_name, u.last_name from courses c  
   join users u on u.id =c.teacher_id order by c.year desc , c.code  

""").fetchall()
    return [{"id": element[0],"code":element[1],"name":element[2],"year":element[3],"term":element[4],"teacher_name":f"{element[5]}  {element[6]}"} for element in row ]
@app.post("/admin/students/import", dependencies=[Depends(require_role("admin"))])
async def import_students(data: UploadFile):
    text=(await data.read()).decode("utf-8-sig")
    all=[]
    try :
        with get_connection() as conn:
            for row in csv.DictReader(io.StringIO(text)):
                temppass=generate_tempo_password()
                hashed_password=hasher.hash(temppass)
                r= conn.execute(
                        """ insert into Users (first_name, last_name, email , role, password_hash, date_of_birth) values(%s,%s,%s,%s,%s,%s)  returning id , first_name , last_name , role, date_of_birth""", 
                        (row["first_name"], row["last_name"], row["email"], "student" , hashed_password, row["date_of_birth"])
                    ).fetchone()
                
                all.append((r[0],  row["email"],temppass))
    except psycopg.errors.NotNullViolation:
        raise HTTPException(status_code=400, detail=" the file misses important data of some students ")
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="students with this email exists" )
    except psycopg.DataError:
        raise HTTPException(status_code=400, detail= "invalid data found")
    except KeyError as e :
        raise HTTPException(status_code=400, detail=f"missing  column : {e}")
    except psycopg.errors.DatatypeMismatch:
        raise HTTPException(status_code=409, detail="invalid data inputs")
    return [{"id": ele[0], "email":ele[1],"temp_pass": ele[2]} for ele in all]