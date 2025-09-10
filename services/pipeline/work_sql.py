import pymysql
from pymysql.cursors import DictCursor

def get_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='1234', 
        database='fashion_bot', 
        charset='utf8mb4',
        cursorclass=DictCursor, 
        binary_prefix=True
    ) 

def add_users(telegram_id, username):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            query = """
            INSERT INTO users (telegram_id, username)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE username = VALUES(username)
            """
            cursor.execute(query, (telegram_id, username))
            conn.commit()
            cursor.execute("SELECT * FROM users")
            all_users = cursor.fetchall() 
            
            return all_users 

    finally:
        conn.close()

def add_items(telegram_id, image_path, category, style, season, embedding):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""SELECT id FROM users WHERE telegram_id = %s""", (telegram_id,))
            user = cursor.fetchone()

            if user is None:
                raise ValueError("User not found")
    
            user_id = user['id']
            query = """
            INSERT INTO items (user_id, image_path, category, style, season, embedding)
            VALUES (%s, %s, %s, %s, %s, %s)
            """

            cursor.execute(query, (user_id, image_path, category, style, season, embedding))
            conn.commit()
    finally:
        conn.close()

def get_user_items(telegram_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            query = """
            SELECT items.id, items.user_id, items.image_path, items.category,
                   items.style, items.season
            FROM items
            JOIN users ON users.id = items.user_id
            WHERE users.telegram_id = %s
            """
            cursor.execute(query, (int(telegram_id),))
            return cursor.fetchall()
    finally:
        conn.close()

def get_user_outfits(telegram_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            query = """
            SELECT outfits.id, outfits.item_ids, outfits.season
            FROM outfits 
            JOIN userrs on users.id = outfits.user_id
            WHERE users.telegram_id = %s
            """
            cursor.execute(query, (int(telegram_id),))
            return cursor.fetchall()
    finally:
        conn.close()

def add_outfit(telegram_id, item_ids, season):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM users WHERE telegram_id = %s", (telegram_id,))
            user = cursor.fetchone()
            if user is None:
                raise ValueError("user not found")
    
            user_id = user['id']
            print(user_id)
            query = """
            INSERT INTO outfits (user_id, item_ids, season)
            VALUES (%s, %s, %s)
            """
            cursor.execute(query, (user_id, item_ids, season))
            conn.commit()
    finally:
        conn.close()


    