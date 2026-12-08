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
    
class course(BaseModel):
    code: str
    name: str 
    year : int
    teacher_id: int
    term:Literal["first", "second","both"]
    @field_validator("year")
    @classmethod
    def year_not_passed(cls, value):
        if value < date.today().year:
            raise ValueError("year cant be in the past")
        return value 
class  reg_course(BaseModel):
    code: str
    year: int 
    term: Literal["first", "second"]
    @field_validator("year")
    @classmethod
    def year_not_passed(cls, value):
        if value < date.today().year:
            raise ValueError("year cant be in the past")
        return value
    