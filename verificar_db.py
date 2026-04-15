import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="sistema_oficios"
)

cursor = conn.cursor(dictionary=True)

# Ver usuarios
cursor.execute("SELECT nombre_usuario, contrasena, rol FROM usuarios")
usuarios = cursor.fetchall()

print("=== USUARIOS EN LA BASE DE DATOS ===")
for u in usuarios:
    print(f"Usuario: {u['nombre_usuario']}, Rol: {u['rol']}, Hash: {u['contrasena'][:20]}...")

# Verificar el hash de admin123
import hashlib
hash_correcto = hashlib.sha256("admin123".encode()).hexdigest()
print(f"\nHash esperado para 'admin123': {hash_correcto}")

cursor.close()
conn.close()