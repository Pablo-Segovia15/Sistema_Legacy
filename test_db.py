import mysql.connector

try:
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="1234",
        database="sistema_oficios"
    )
    
    if conn.is_connected():
        print("✅ Conexión exitosa a MySQL")
        cursor = conn.cursor()
        cursor.execute("SELECT DATABASE()")
        db = cursor.fetchone()
        print(f"📁 Base de datos actual: {db[0]}")
        cursor.close()
        conn.close()
    else:
        print("❌ No se pudo conectar")
        
except mysql.connector.Error as e:
    print(f"❌ Error: {e}")