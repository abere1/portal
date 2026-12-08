from datetime import date 
from pydantic import BaseModel , field_validator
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
class course(BaseException):
    code: str
    term=Literal["first", "second","both"]
    name: str 
    year : int 
    teacher_id: int
    @field_validator("year")
    @classmethod
    def year_not_passed(cls, value):
        if value < date.today().year:
            raise ValueError("year cant be in the past")
        return value 
    