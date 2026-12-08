import jwt 
import secrets , string 
from config  import SECRET_KEY 
from fastapi import HTTPException 
from fastapi import Depends  
from fastapi.security import HTTPBearer , HTTPAuthorizationCredentials
from get_connection import get_connection
bearer=HTTPBearer()
ALGORITHM =["HS256"]
def get_current_user(token :  HTTPAuthorizationCredentials =Depends(bearer)):
    try: 
        payload =jwt.decode(token.credentials , SECRET_KEY, algorithms =ALGORITHM)
    except jwt.ExpiredSignatureError:
            raise HTTPException(status_code =401, detail="token expired")
    except jwt.InvalidTokenError as e :
        raise HTTPException(status_code=401, detail=f"invalid token : { e }")

    user_id= payload.get("sub")
    user_id=payload.get("sub")
    if user_id  is None :
        raise HTTPException(status_code=404, details ="coundnt find user")
    with get_connection() as conn:
        
            row  =conn.execute(" " \
            "select id ,first_name, last_name , role from users where id=%s",
              (user_id,),).fetchone()
            if row is None:
                 raise HTTPException(status_code =401, detail="user no longer exist ")
            return {"id": row[0], "first_name": row[1] , "last_name": row[2], "role": row[3]}
              
            
def require_role(*allowed_roles):
     def checker(user=Depends(get_current_user)):
          if user.get("role") not in allowed_roles:
               raise  HTTPException(status_code=403, detail="you are not allowed for this action")
          return user 
     return checker 
  
def generate_tempo_password():
    return "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(5))