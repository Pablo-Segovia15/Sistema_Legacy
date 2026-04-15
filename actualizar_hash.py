import mysql.connector
import hashlib

# Generar el hash que tu código está usando
hash_correcto = hashlib.sha256("admin123".encode()).hexdigest()

print(f"Hash que tu código genera para 'admin123': {hash_correcto}")
print()

try:
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="1234",
        database="sistema_oficios"
    )
    
    cursor = conn.cursor()
    
    # Actualizar todos los usuarios con el hash correcto
    cursor.execute("UPDATE usuarios SET contrasena = %s", (hash_correcto,))
    conn.commit()
    
    print(f"✅ {cursor.rowcount} usuarios actualizados con el nuevo hash")
    print()
    
    # Verificar
    cursor.execute("SELECT nombre_usuario, contrasena FROM usuarios")
    usuarios = cursor.fetchall()
    
    print("=== USUARIOS ACTUALIZADOS ===")
    for u in usuarios:
        print(f"   {u[0]} - Hash: {u[1][:30]}...")
    
    cursor.close()
    conn.close()
    
    print("\n🔑 Ahora prueba con:")
    print("   admin / admin123")
    
except Exception as e:
    print(f"❌ Error: {e}")