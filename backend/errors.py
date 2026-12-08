from fastapi import HTTPException
class  courseTermMismatch(Exception):
    raise  HTTPException(status_code=400, detail=f"course not given in the  term!")