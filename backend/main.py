from fastapi import FastAPI , Depends
import jwt 

from model import loginrequest
from datetime import datetime , timedelta , timezone 
import psycopg 
from config import SECRET_KEY , DATABASE_URL
from datetime import date 
from typing import Literal
from pwdlib import PasswordHash
from model import usercreate
from fastapi import HTTPException
from utils import get_current_user
from get_connection import get_connection
hasher =PasswordHash.recommended()
app = FastAPI()
@app.get("/")
def home():
    return { "message": "school portal api is running"}
@app.get("/students")
def list_students():
    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute(" select id,first_name, last_name,email   from users where role='student'").fetchall()

    return {"students": rows }
@app.post("/create")
def create_user(data: usercreate):
    hashed_password =hasher.hash(data.password)
    try:
        with psycopg.connect(DATABASE_URL) as conn:
            with conn.cursor() as cur:
                cur.execute(""" insert into users (first_name, last_name, role,email, date_of_birth,password_hash) values(%s,%s,%s, %s,%s, %s)  returning id , created_at""", (data.first_name, data.last_name, data.role.lower(), data.email, data.date_of_birth, hashed_password), )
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
            HTTPException(status_code=401, detail="incorrect password")
        payload={
            "sub": str(user_id),
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),}
         
        token=jwt.encode(payload, SECRET_KEY, algorithm ="HS256" )
        return { "access_token": token , "token_type": "bearer"}
@app.get("/me")
def get_current_user(user = Depends(get_current_user)):
    return user 
