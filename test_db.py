from database import get_connection

db = get_connection()

if db.is_connected():
    print("MySQL Connected Successfully!")

db.close()