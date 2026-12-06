from datetime import date 
from pydantic import BaseModel
from typing import Literal
class usercreate(BaseModel):
    first_name : str
    last_name : str 
    email: str 
    password : str
    role: Literal["admin", "teacher","student"]
    date_of_birth: date
class loginrequest(BaseModel):
    email: str
    password: str
    role: Literal[ "student", "admin","teacher"]
    