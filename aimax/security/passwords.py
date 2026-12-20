from werkzeug.security import generate_password_hash,check_password_hash
def hash_password(password):
    if len(password)<12: raise ValueError("Password must be at least 12 characters.")
    return generate_password_hash(password)
def verify_password(saved,password): return check_password_hash(saved,password)
