from flask import session, redirect, url_for
from config import users_collection
from auth.session import SessionManager
from flask import request, g, jsonify, make_response
import bcrypt
session_manager = SessionManager()

def authenticate_user(username, password):
    """
    Args:
        user_data = mengembalikan nilai data sesuai username dan masih active
        password = nilai input form username
        user = menyimpan return dari fungsi authenticate_user
        response = untuk membuat user kembali ke halaman login jika session data salah
    return : 
        data sesuai username, role, id user, id toko 
    raises : 
        jika user tidak ditemukan
    """
    user_data = users_collection.find_one({"username" : username, 'isActive' : 'active'})
    if not user_data:
        return None
    
    hash_password = user_data['password']

    if bcrypt.checkpw(password.encode("utf-8"), hash_password.encode("utf-8")):
        return {'username': user_data['username'], 'role': user_data['role'], 'user_id': str(user_data['_id']), 'toko_id': str(user_data['toko_id'])}
    return None

def check_login():
    """
    Args:
        token = mendapatkan token yang ada di user
        session_data = mengembalikan nilai dari fungsi verify_token
        user = menyimpan return dari fungsi authenticate_user
        response = untuk membuat user kembali ke halaman login jika session data salah
    return : 
        data sesuai username, role, id user, id toko 
    raises : 
        jika token user tidak ditemukan
    """
    token = request.cookies.get('token')
    if not token:
        print("Tidak ada token")
        return redirect(url_for('login'))
    
    session_data = session_manager.verify_token(token)
    if not session_data:
        print("Token tidak valid")
        response = make_response(redirect(url_for('login')))
        response.set_cookie('token', '', expires=0)
        return response
    g.user = session_data    
    return None

def check_admin():
    """ mengecek apakah user memiliki role admin
    Args:
        login_check = mendapatkan nilai g.user
    return : 
        mengembalikan none 
    raises : 
        jika role user tidak sesuai dengan route
    """
    login_check = check_login()
    if login_check:
        return login_check
    if g.user.get('role') != 'admin':
        return jsonify({'error': 'Butuh akses admin!'}), 403
    return None

def check_gudang():
    """ mengecek apakah user memiliki role gudang
    Args:
        login_check = mendapatkan nilai g.user
    return : 
        mengembalikan none 
    raises : 
        jika role user tidak sesuai dengan route
    """
    login_check = check_login()
    if login_check:
        return login_check
    if g.user.get('role') != 'gudang':
        return jsonify({'error': 'Butuh akses gudang!'}), 403
    return None

def check_stockKeeper():
    """ mengecek apakah user memiliki role stock keeper
    Args:
        login_check = mendapatkan nilai g.user
    return : 
        mengembalikan none 
    raises : 
        jika role user tidak sesuai dengan route
    """
    login_check = check_login()
    if login_check:
        return login_check
    if g.user.get('role') != 'stock keeper':
        return jsonify({'error': 'Butuh akses stock keeper!'}), 403
    return None
