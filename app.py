from flask import Flask, make_response, render_template,request, redirect, url_for,session, jsonify, g
from auth.middleware import authenticate_user, check_login, check_admin, check_gudang,check_stockKeeper
from auth.serializer import serialize_list
from config import users_collection,products_collection,reports_collection,warehouse_collection,display_collection,stocks_collection,session_collection,stores_collection,SECRET_KEY
from datetime import datetime
from bson.objectid import ObjectId
from auth.session import SessionManager
import bcrypt
app = Flask(__name__)
app.secret_key = SECRET_KEY
session_manager = SessionManager()

@app.route("/")
def index():
    return redirect(url_for("login"))

@app.route("/login" , methods=["GET", "POST"])
def login():
    """ login user dan pengecekan user
    Args:
        username = nilai input form username
        password = nilai input form username
        user = menyimpan return dari fungsi authenticate_user
        response = untuk membuat user kembali ke halaman login jika session data salah
    return : 
        mengecek user sudah login atau belum melalui token 
    raises : 
        jika token kosong atau tidak valid
    """
    try:
        if request.method == "GET":
            return render_template("login.html")
        
        if request.method == "POST":

            username = request.form["username"]
            password = request.form["password"]

            user = authenticate_user(username, password)

            if user:

                token = session_manager.generate_token(**user)
                if user['role'] == 'stock keeper':
                    redirect_url = '/toko/all'
                else :
                    redirect_url = url_for('dashboard')

                response = make_response(redirect(redirect_url))
                response.set_cookie('token', token)
                return response
            else:
                return render_template("login.html",error="Username atau password salah!")
    except Exception as e:
        return f"Error : {str(e)}"

@app.route("/dashboard")
def dashboard():
    auth_check = check_login()
    if auth_check:
        return auth_check
    return render_template("dashboard.html")

@app.route('/tambah', methods=['GET'])
def tambah():
    admin = check_admin()
    if admin:
        return admin
    return render_template("admin/tambahProduct.html")

@app.route('/api/products/search')
def search_products():
    """ mendapatkan data yang ada di collection produk
    Args:
        query = nilai pada url
        products = list yang dihasilkan oleh produk sesuai dengan query
    return : 
        semua data produk sesuai dengan id toko user 
    raises : 
        jika variabel query kosong
    """
    auth_check = check_login()
    if auth_check:
        return auth_check
    try:
        query = request.args.get('name', '')
        if not query:
            return jsonify([])

        products = list(products_collection.find({
            "name": {"$regex": query, "$options": "i"},
            "toko_id" : ObjectId(g.user.get('toko_id'))
        }))
        return jsonify(serialize_list(products))
    except Exception as e:
        return f"error : {e}"

@app.route('/produk/inactive')
def semua_produk():
    auth_check = check_admin()
    if auth_check:
        return auth_check
    return render_template("admin/inactiveProduk.html")

@app.route('/produk/inactive/all')
def produk_data():
    """ mendapatkan data produk yang tidak aktif
    Args:
        query = nilai pada url
        products = list sesuai dengan id toko dan statusnya inactive
    return : 
        semua data produk sesuai dengan id toko dan inactive  
    raises : 
        jika login tidak berhasil dan variabel toko_id tidak ada
    """
    auth_check = check_admin()
    if auth_check:
        return auth_check
    try:
        products = list(products_collection.find({'toko_id' : ObjectId(g.user.get('toko_id')), 'status' : 'inactive'}))
        return jsonify(serialize_list(products))
    except Exception as e:
        return f"error : {e}"
    
@app.route('/api/products', methods=['GET', 'POST'])
def manage_products():
    """ menampilkan semua produk yang statusnya aktif
    Args:
        pipeline = query untuk menghasilkan data collection produk dan gudang
        products = list sesuai dengan query pipeline
        products_collection.insert_one() = untuk menambah data produk
    return : 
        semua data produk sesuai dengan id toko dan aktif  
    raises : 
        jika login tidak berhasil dan variabel toko_id tidak ada
    """
    auth_check = check_login()
    if auth_check:
        return auth_check
    try:
        if request.method == 'GET':
            pipeline = [
                {
                    "$match": {
                        "toko_id": ObjectId(g.user.get('toko_id')),
                        "status": "active"
                    }
                },
                {
                    "$lookup": {
                        "from": "warehouse",
                        "localField": "_id",
                        "foreignField": "product_id",
                        "as": "warehouse_data"
                    }
                },
                {
                    "$unwind": {
                        "path": "$warehouse_data",
                        "preserveNullAndEmptyArrays": True
                    }
                },
                {
                    "$project": {
                        "_id": 1,
                        "product_id": 1,
                        "sellPrice" : 1,
                        "supplierName": 1,
                        "name": 1,
                        "category": 1,
                        "purchacePrice": 1,
                        "stockWarehouse": '$warehouse_data.stockWarehouse',
                        "location" : '$warehouse_data.location',
                        "exp": '$warehouse_data.exp'
                    }
                }
            ]
            products = list(products_collection.aggregate(pipeline))
            return jsonify(serialize_list(products))
        elif request.method == 'POST':
            authadmin = check_admin()
            if authadmin:
                return authadmin
            data = request.json
            data['status'] = 'progress'
            data['toko_id'] = ObjectId(g.user.get('toko_id'))
            products_collection.insert_one(data)
            return jsonify({"massage": "Product berhasil dibuat"}), 201
    except Exception as e:
        return f"error : {e}"

@app.route('/product/handle/<product_id>', methods=['GET','PUT'])
def handle_product(product_id):
    """ menampilkan satu produk dan memperbaruinya
    Args:
        product_id = id produk
        product = list sesuai dengan query pipeline
        products_collection.update_one() = untuk memperbaharui data produk
    return : 
        produk sesuai dengan product_id nya 
    raises : 
        jika variabel product tidak ditemukan
    """
    admin = check_admin()
    if admin:
        return admin
    try:
        product = products_collection.find_one({"_id": ObjectId(product_id)})
        if request.method == 'GET':
            if not product:
                return jsonify({"error": "Product Tidak Ditemukan"}), 404
            return render_template("admin/editProduct.html", product=product)
        
        if request.method == 'PUT':
            data = request.json
            products_collection.update_one({"_id": ObjectId(product_id)}, {"$set": data})
            return jsonify({"message": "Product telah di update"}), 200
    except Exception as e:
        return f"error : {e}"
        
@app.route('/product/hapus/<product_id>',methods=['PATCH'])
def hapus_product(product_id):
    """ memperbaharui status produk
    Args:
        product_id = id produk
        products_collection.update_one() = untuk memperbaharui status satu produk
    return : 
        produk sesuai dengan product_id nya 
    raises : 
        jika variabel product tidak ditemukan
    """
    admin = check_admin()
    if admin:
        return admin
    
    try:
        products_collection.update_one({"_id": ObjectId(product_id),'toko_id': ObjectId(g.user.get('toko_id')) }, {"$set": {"status": "inactive"}})
        return render_template("dashboard.html")
    except Exception as e:
        return f"error : {e}"

@app.route('/karyawan')
def karyawan():
    admin = check_admin()
    if admin:
        return admin
    return render_template("admin/handleKaryawan.html")

@app.route('/karyawan/data', methods=['GET'])
def karyawan_data():
    """ mendapatkan data karyawan sesuai dengan id toko
    Args:
        users = list semua data karyawan
    return : 
        list user yang active 
    raises : 
        jika variabel toko_id tidak ada
    """
    admin = check_admin()
    if admin:
        return admin
    try:
        users = list(users_collection.find({'isActive' : 'active', 'toko_id' : ObjectId(g.user.get('toko_id')),'role' : 'gudang'}))
        return jsonify(serialize_list(users))
    except Exception as e:
        return f"error : {e}"
    
@app.route('/karyawan/tambah', methods=['GET', 'POST'])
def tambah_karyawan():
    """ menambah data karyawan
    Args:
        users = list semua data karyawan
        isSame = mengecek apakah ada username yang sama
    return : 
        menambah data karyawan  
    raises : 
        jika variabel toko_id tidak ada
    """
    admin = check_admin()
    if admin:
        return admin
    try:
        if request.method == 'GET':
            return render_template("admin/tambahKaryawan.html")
        
        elif request.method == 'POST':
            data = request.json
            data['isActive'] = 'active'
            data['toko_id'] = ObjectId(g.user.get('toko_id'))
            isSame = users_collection.find_one({'username' : data['username']})
            if isSame:
                return jsonify('username sudah digunakan'),400
            data['password'] = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt()).decode("utf-8")
            users_collection.insert_one(data)
            return jsonify({"message": "User added successfully"}), 201
    except Exception as e:
        return f"error : {e}"

@app.route('/karyawan/handle/<id>', methods=['GET','PUT'])
def handle_karyawan(id):
    """ memperbaharui data karyawan sesuai id
    Args:
        id = id karyawan
        user = data karyawan sesuai dengan id
        data = mendapatkan data form yang ada di front end
    return : 
        mengubah data karyawan 
    raises : 
        jika user karyawan tidak ada
    """
    admin = check_admin()
    if admin:
        return admin
    try:
        user = users_collection.find_one({"_id": ObjectId(id)})
        if request.method == 'GET':
            if not user:
                return jsonify({"User tidak Ditemukan"}), 404
            return render_template("admin/editKaryawan.html", user=user)
        
        elif request.method == 'PUT':
            data = request.json
            users_collection.update_one({"_id": ObjectId(id)}, {"$set": data})
            return jsonify({"message": "User updated successfully"})
    except Exception as e:
        return f"error : {e}"

@app.route('/karyawan/hapus/<id>',methods=['PATCH'])
def hapus_karyawan(id):
    """ memperbaharui status data karyawan menjadi inactive
    Args:
        users_collection() = merubah status karyawan menjadi inactive sesuai dengan id karyawan
    return : 
        mengubah status karyawan menjadi inactive
    raises : 
        jika user karyawan tidak ada
    """
    admin = check_admin()
    if admin:
        return admin
    try:
        users_collection.update_one({"_id": ObjectId(id) }, {"$set": {"isActive": "inactive"}})
        return render_template("admin/handleKaryawan.html")
    except Exception as e:
        return f"error : {e}"

@app.route('/laporan/product')
def halaman_Product():
    authadmin = check_admin()
    if authadmin:
        return authadmin
    return render_template('admin/laporanProduct.html')

@app.route('/laporan')
def laporan():
    """ mendapatkan data produk serta nama karyawan
    Args:
        users_collection() = merubah status karyawan menjadi inactive sesuai dengan id karyawan
        reports = list data dari collection karyawan dan laporan
    return : 
        list data dari collection karyawan dan laporan
    raises : 
        reports tidak ada
    """
    admin = check_admin()
    if admin:
        return admin
    try:
        pipeline = [
            {
                "$match": {
                    "toko_id": ObjectId(g.user.get('toko_id')),
                    "type": "IN"
                }
            },
            {
                "$lookup": {
                    "from": "master_karyawan",
                    "localField": "karyawan_id",
                    "foreignField": "_id",
                    "as": "karyawan_data"
                }
            },
            {
                "$unwind": {
                    "path": "$karyawan_data",
                    "preserveNullAndEmptyArrays": True
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "product_id": 1,
                    "nameProduct" : 1,
                    "date": 1,
                    'type' : 1,
                    "quantityChange": 1,
                    "name" : '$karyawan_data.name',
                }
            },
            {
                "$sort": {
                    'date' : -1
                }
            }
        ]
        reports = list(reports_collection.aggregate(pipeline))
        return jsonify(serialize_list(reports))
    except Exception as e:
        return f"error : {e}"

@app.route('/laporan/search')
def cari_produk():
    """ mencari produk sesuai input tahun dan bulan yang type in
    Args:
        tahun = url value tahun
        bulan = url value bulan
        pattern = menyatuka value tahun dan bulan
        pipeline = query untuk menyatukan collection laporan dan karyawan dan mencari laporan berdasarkan bulan dan tahun
        reports = list data dari collection karyawan dan laporan
    return : 
        list data dari collection karyawan dan laporan yang type in
    raises : 
        reports tidak ada
    """
    admin = check_admin()
    if admin:
        return admin
    
    try:
        tahun = request.args.get('tahun')
        bulan = request.args.get('bulan')
        
        pattern = f"{tahun}-{bulan}"

        pipeline = [
            {
                "$match": {
                    "date": {"$regex": pattern, "$options": "i"},
                    "type": "IN"
                }
            },
            {
                "$lookup": {
                    "from": "master_karyawan",
                    "localField": "karyawan_id",
                    "foreignField": "_id",
                    "as": "karyawan_data"
                }
            },
            {
                "$unwind": {
                    "path": "$karyawan_data",
                    "preserveNullAndEmptyArrays": True
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "product_id": 1,
                    "nameProduct" : 1,
                    "date": 1,
                    'type' : 1,
                    "quantityChange": 1,
                    "name" : '$karyawan_data.name',
                }
            },
            {
                "$sort": {
                    'date' : -1
                }
            }
        ]
        reports = list(reports_collection.aggregate(pipeline))
        return jsonify(serialize_list(reports))
    except Exception as e:
        return f"error : {e}"


@app.route('/laporan/keluar')
def halaman():
    admin = check_admin()
    if admin:
        return admin
    return render_template('admin/handleLaporanKeluar.html')

@app.route('/gudang/keluar')
def laporan_keluar():
    """ mendapatkan data laporan dengan type out
    Args:
        pipeline = query untuk menyatukan collection laporan dan karyawan dan mencari laporan yang type nya out
        reports = list data dari collection karyawan dan laporan
    return : 
        list data dari collection karyawan dan laporan yang type nya out
    raises : 
        reports tidak ada
    """
    admin = check_admin()
    if admin:
        return admin
    
    try:
        pipeline = [
            {
                "$match": {
                    "toko_id": ObjectId(g.user.get('toko_id')),
                    "type": "OUT"
                }
            },
            {
                "$lookup": {
                    "from": "master_karyawan",
                    "localField": "karyawan_id",
                    "foreignField": "_id",
                    "as": "karyawan_data"
                }
            },
            {
                "$unwind": {
                    "path": "$karyawan_data",
                    "preserveNullAndEmptyArrays": True
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "product_id": 1,
                    "nameProduct" : 1,
                    "date": 1,
                    'type' : 1,
                    "quantityChange": 1,
                    "reason": 1,
                    "name" : '$karyawan_data.name',
                }
            },
            {
                "$sort": {
                    'date' : -1
                }
            }
        ]
        reports = list(reports_collection.aggregate(pipeline))
        return jsonify(serialize_list(reports))
    except Exception as e:
        return f"error : {e}"

@app.route('/gudang', methods=['GET'])
def gudang_home():    
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    return render_template("gudang/barangUpdateNew.html")

@app.route('/gudang/products', methods=['GET'])
def get_products():
    """ mendapatkan data produk yang statusnya progress
    Args:
        products = list produk yang statusnya progress dengan toko_id sesuai user    
    return : 
        list data dari collection products
    raises : 
        products tidak ada
    """
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    try:
        products = list(products_collection.find({"status" : "progress", "toko_id" : ObjectId(g.user.get('toko_id'))}))
        return jsonify(serialize_list(products))
    except Exception as e:
        return f"error : {e}"

@app.route('/gudang/products/<product_id>', methods=['GET','PUT'])
def update_barang(product_id):
    """ mengupdate produk yang statusnya progress
    Args:
        product_id : id produk
        product = mencari produk sesuai dengan product_id
        report = data yang diperlukan ketika insert collection report
        warehouse = data yang diperlukan ketika insert collection warehouse
        productDisplay = data yang diperlukan ketika insert collection produkDisplay
        stocks = data yang diperlukan ketika insert collection stocks
    return : 
        memproses beberapa query dan menampilkan pesan
    raises : 
        product_id tidak ada
    """
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    try:
        product = products_collection.find_one({"_id": ObjectId(product_id)})

        if request.method == 'GET':
            if not product:
                return jsonify({"error": "Product not found"}), 404
            return render_template("gudang/formUpdateNew.html", product=product)
        
        elif request.method == 'PUT':
            data = request.json

            report = {
                'product_id' : ObjectId(product_id),
                'nameProduct' : product['name'],
                'quantityChange' : data['stockAwal'],
                'karyawan_id' : ObjectId(g.user.get('user_id')),
                'type' : 'IN',
                'date' : datetime.now().strftime('%Y-%m-%d'),
                'toko_id' : ObjectId(g.user.get('toko_id'))
            }

            warehouse = {
                'product_id' : ObjectId(product_id),
                'nameProduct' : product['name'],
                'stockWarehouse' : data['stockAwal'],
                'location' : data['locationGudang'],
                'toko_id' : ObjectId(g.user.get('toko_id')),
            }

            productDisplay = {
                'product_id' : ObjectId(product_id),
                'nameProduct' : product['name'],
                'stockDisplay' : 0,
                'locationDisplay' : data['locationDisplay'],
                'toko_id' : ObjectId(g.user.get('toko_id'))    
            }

            stocks = {
                'product_id' : ObjectId(product_id),
                'nameProduct' : product['name'],
                'quantity' : data['stockAwal'],
                'exp' : data['exp'],
                'toko_id' : ObjectId(g.user.get('toko_id'))
            }

            products_collection.update_one({'_id' : ObjectId(product_id)},{'$set' : {'status' : 'active'}})
            display_collection.insert_one(productDisplay)
            reports_collection.insert_one(report)
            warehouse_collection.insert_one(warehouse)
            stocks_collection.insert_one(stocks)
            return jsonify({"message": "Stok telah diupdate"}), 200
    except Exception as e:
        return f"error : {e}"

@app.route('/gudang/depan')
def get_display():
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    return render_template('gudang/produkDisplay.html')

@app.route('/gudang/display')
def get_data_display():
    """ mendapatkan data sesuai toko id user
    Args:
        displays
    return : 
        memproses beberapa query dan menampilkan pesan
    raises : 
        toko_id tidak ada
    """
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    try:
        displays = list(display_collection.find({'toko_id' : ObjectId(g.user.get('toko_id'))}))
        return jsonify(serialize_list(displays))
    except Exception as e:
        return f"error : {e}"
    
@app.route('/gudang/kurang/<id>/<identifier>', methods=['GET','POST'])
def pengurangan_stok(id,identifier):
    """ mengubah stock dan mencatat perubahan
    Args:
        id = produk id
        identifier = id stock
        product = mendapatkan data berdasarkan id lalu menampilkan di method get
        warehouse = mendapatkan data product_id sesuai dengan id
        stock = mendapatkan data id sesuai dengan identifier
        hasilWarehouse = menyimpan hasil pengurangan antara warehouse dan input quantityChange
        hasilStocks = menyimpan hasil pengurangan antara stocks dan input quantityChange
    return : 
        memproses beberapa query dan menampilkan pesan
    raises : 
        toko_id dan identifier tidak ada
    """
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    
    try:
        product = products_collection.find_one({"_id": ObjectId(id)})
        warehouse = warehouse_collection.find_one({'product_id': ObjectId(id)})
        stock = stocks_collection.find_one({'_id' : ObjectId(identifier)})

        if not product:
            return jsonify({"error": "Product not found"}), 404
        
        if request.method == 'GET':
            return render_template("gudang/kurangStok.html", product=product , warehouse = warehouse , stock = stock['_id'])
        
        if request.method == 'POST':
            data = request.json

            hasilWarehouse = int(warehouse['stockWarehouse'] - data['quantityChange'])
            hasilStocks = int(stock['quantity'] - data['quantityChange'])

            report = {
                'product_id' : ObjectId(id),
                'nameProduct' : data['nameProduct'],
                'type' : 'OUT',
                'reason' : data['reason'],
                'karyawan_id' : ObjectId(g.user.get('user_id')),
                'quantityChange' : data['quantityChange'],
                'date' : datetime.now().strftime('%Y-%m-%d'),
                'toko_id' : ObjectId(g.user.get('toko_id'))
            }

            if hasilStocks == 0:
                stocks_collection.delete_one({'_id' : ObjectId(identifier)})
            else:
                stocks_collection.update_one({'_id' : ObjectId(identifier)},{'$set' : {'quantity' : hasilStocks}})
            
            warehouse_collection.update_one({'product_id' : ObjectId(id), 'toko_id': ObjectId(g.user.get('toko_id'))},{'$set' : {'stockWarehouse' : hasilWarehouse}})
            reports_collection.insert_one(report)
            return jsonify({'massage' : 'berhasil diubah'})
    except Exception as e:
        return f"error : {e}"


@app.route('/gudang/tambah/<id>/<identifier>' , methods=['GET','PUT'])
def tambah_depan(id,identifier):
    """ mengubah stock, mencatat perubahan, dan mengubah stok depan
    Args:
        id = produk id
        identifier = id stock
        product = mendapatkan data berdasarkan id lalu menampilkan di method get
        warehouse = mendapatkan data product_id sesuai dengan id
        stock = mendapatkan data id sesuai dengan identifier
        display = mendapatkan data product_id sesuai dengan identifier
        hasilWarehouse = menyimpan hasil pengurangan antara warehouse dan input quantityChange
        hasilStocks = menyimpan hasil pengurangan antara stocks dan input quantityChange
        hasilProduct = menyimpan hasil penambahan antara quantity display dan input quantityChange
    return : 
        memproses beberapa query dan menampilkan pesan
    raises : 
        toko_id dan identifier tidak ada
    """
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    try:
        product = products_collection.find_one({'_id' : ObjectId(id)})
        warehouse = warehouse_collection.find_one({'product_id' : ObjectId(id)})
        display = display_collection.find_one({'product_id' : ObjectId(id)})
        stocks = stocks_collection.find_one({'_id' : ObjectId(identifier)})
        if not product:
            return jsonify('product tidak ditemukan')
        
        if request.method == 'GET':
            return render_template('gudang/tambahStokDepan.html',product = product , stock = stocks)
        
        if request.method == 'PUT':
            data = request.json

            hasilProduct = int(display['stockDisplay'] + data['quantityChange'])
            hasilWarehouse = int(warehouse['stockWarehouse'] - data['quantityChange'])
            hasilStocks = int(stocks['quantity'] - data['quantityChange'])

            if hasilStocks == 0:
                stocks_collection.delete_one({'_id' : ObjectId(identifier)})
            else:
                stocks_collection.update_one({'_id' : ObjectId(identifier)}, {'$set' : {'quantity' : hasilStocks}})

            warehouse_collection.update_one({'product_id' : ObjectId(id),'toko_id' : ObjectId(g.user.get('toko_id'))}, {'$set' : {'stockWarehouse' : hasilWarehouse}})
            display_collection.update_one({'product_id' : ObjectId(id),'toko_id' : ObjectId(g.user.get('toko_id'))},{"$set" : {'stockDisplay' : hasilProduct}})
            return jsonify('berhasil di tambahkan')
    except Exception as e:
        return f"error : {e}"

@app.route('/gudang/detail/<id>')
def detail_halaman(id):
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    return render_template('gudang/stockDetail.html', id=id)

@app.route('/gudang/halamanDetail/<id>')
def halaman_detail(id):
    """ mendapatkan data stock sesuai dengan produk id 
    Args:
        stocks: list data produk
    return : 
        mengirimkan data stocks
    raises : 
        id tidak ada
    """
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    
    try:
        stocks = list(stocks_collection.find({'product_id' : ObjectId(id), 'toko_id' : ObjectId(g.user.get('toko_id'))}))
        for stock in stocks:
            expdate = datetime.strptime(stock['exp'], "%Y-%m-%d")
            today = datetime.now()
            delta = expdate - today
            stock['countdown'] = delta.days
        return jsonify(serialize_list(stocks))
    except Exception as e:
        return f"error : {e}"

@app.route('/gudang/stock/<id>',methods=['GET','POST'])
def add_stock(id):
    """ menambah kuantitas stok
    Args:
        product: data produk sesuai id
        warehouse: data warehouse sesuai product_id
    return : 
        menambah kuantitas stok dan menyimpan laporan
    raises : 
        id tidak ada
    """
    authgudang = check_gudang()
    if authgudang:
        return authgudang
    
    try:
        product = products_collection.find_one({'_id' : ObjectId(id)})
        warehouse = warehouse_collection.find_one({'product_id' : ObjectId(id), 'toko_id' : ObjectId(g.user.get('toko_id'))})

        if request.method == 'GET':
            return render_template('gudang/tambahStok.html',product = product)
        
        if request.method == 'POST':
            data = request.json

            hasilwarehouse = int(warehouse['stockWarehouse'] + data['stock'])

            report = {
                'product_id' : ObjectId(id),
                'nameProduct' : product['name'],
                'quantityChange' : data['stock'],
                'karyawan_id' : ObjectId(g.user.get('user_id')),
                'type' : 'IN',
                'date' : datetime.now().strftime('%Y-%m-%d'),
                'toko_id' : ObjectId(g.user.get('toko_id'))
            }
            stock = {
                'product_id' : ObjectId(id),
                'nameProduct' : product['name'],
                'quantity' : data['stock'],
                'exp' : data['exp'],
                'toko_id' : ObjectId(g.user.get('toko_id'))
            }
            reports_collection.insert_one(report)
            stocks_collection.insert_one(stock)
            warehouse_collection.update_one({'product_id' :  ObjectId(id), 'toko_id' : ObjectId(g.user.get('toko_id'))},{'$set' : {'stockWarehouse' : hasilwarehouse}})
            return jsonify({'message' : 'berhasil menambahkan stok'})
    except Exception as e:
        return f"error : {e}"

@app.route('/toko/all')
def all_product():
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    return render_template("stockKeeper/semuaToko.html")

@app.route('/toko/data/all')
def product_data_all():
    """ menampilkan semua toko
    Args:
        stores: list data toko
    return : 
        mengirimkan data list stores
    raises : 
        stores tidak ada
    """
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    
    try:
        stores = list(stores_collection.find())
        for store in stores:
            store['_id'] = str(store['_id'])
        return jsonify(stores)
    except Exception as e:
        return f"error : {e}"

@app.route('/toko/products/<id>')
def detail_products(id):
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    return render_template('stockKeeper/detailProduct.html', id = id)

@app.route('/toko/detail/<id>')
def detail_toko(id):
    """ menampilkan semua produk sesuai id toko
    Args:
        id : toko id
        products: list data produk sesuai id
    return : 
        mengirimkan data list products
    raises : 
        products tidak ada
    """
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    
    try:
        products = list(products_collection.find({'toko_id' : ObjectId(id), 'status' : 'active'}))
        return jsonify(serialize_list(products))
    except Exception as e:
        return f"error : {e}"

@app.route('/toko/stocks/<id>')
def halaman_stock(id):
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    return render_template('stockKeeper/detailStock.html',id = id)

@app.route('/toko/stock/<id>')
def stock_products(id):
    """ menampilkan semua stock sesuai id product id
    Args:
        id : stok id
        stocks: list data stock sesuai produk id
    return : 
        mengirimkan data list stocks
    raises : 
        stocks tidak ada
    """
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    try:
        stocks = list(stocks_collection.find({ 'product_id' : ObjectId(id) }))
        for stock in stocks:
            expdate = datetime.strptime(stock['exp'], "%Y-%m-%d")
            today = datetime.now()
            delta = expdate - today
            stock['countdown'] = delta.days
        return jsonify(serialize_list(stocks))
    except Exception as e:
        return f"error : {e}"

@app.route('/halaman/laporan/<id>')
def halaman_laporan(id):
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    
    return render_template('/stockKeeper/laporanToko.html', id = id)

@app.route('/toko/laporan/<id>')
def lapoaran_toko(id):
    """ mencari laporan berdasarkan
    Args:
        pipeline = query untuk menampilkan karyawan dan stock
        reports = list laporan 
    return : 
        mengirimkan data list laporan
    raises : 
        id tidak ada
    """
    auth_check = check_stockKeeper()
    if auth_check:
        return auth_check
    
    try:
        pipeline = [
            {
                "$match": {
                    "toko_id": ObjectId(id),
                }
            },
            {
                "$lookup": {
                    "from": "master_karyawan",
                    "localField": "karyawan_id",
                    "foreignField": "_id",
                    "as": "karyawan_data"
                }
            },
            {
                "$unwind": {
                    "path": "$karyawan_data",
                    "preserveNullAndEmptyArrays": True
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "product_id": 1,
                    "nameProduct" : 1,
                    "date": 1,
                    'type' : 1,
                    "quantityChange": 1,
                    "reason": 1,
                    "name" : '$karyawan_data.name',
                }
            },
            {
                "$sort": {
                    'date' : -1
                }
            }
        ]
        reports = list(reports_collection.aggregate(pipeline))
        for report in reports:
            report['_id'] = str(report['_id'])
            report['product_id'] = str(report['product_id'])

        return jsonify(reports)
    except Exception as e:
        return f"error : {e}"

@app.route('/toko/laporan/<id>/search')
def cari_laporan(id):
    """ mencari laporan berdasarkan
    Args:
        session_collection.delete_one : menghapus token di collection
        response = menghapus token
    return : 
        mengirimkan data list stocks
    raises : 
        token tidak ada
    """
    auth_check = check_stockKeeper
    if auth_check:
        return auth_check
    try:
        tahun = request.args.get('tahun')
        bulan = request.args.get('bulan')
        
        pattern = f"{tahun}-{bulan}"

        reports = list(reports_collection.find({
            "date": {"$regex": pattern, "$options": "i"},
            "toko_id" : ObjectId(id)
        }))

        return jsonify(serialize_list(reports))
    except Exception as e:
        return f"error : {e}"


@app.route('/logout')
def logout():
    """ keluar akun
    Args:
        session_collection.delete_one : menghapus token di collection
        response = menghapus token
    return : 
        mengirimkan data list stocks
    raises : 
        token tidak ada
    """
    try:
        session_collection.delete_one({'token' : request.cookies.get('token')})
        token = request.cookies.get('token')
        response = session_manager.delete_token(token)
        return response
    except Exception as e:
        return f"error : {e}"


if __name__ == "__main__":
    app.run(debug=True)