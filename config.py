from pymongo import MongoClient

MONGO_CONNECTION_STRING = "mongodb+srv://672023127:672023127@kapita-selekta.ztjpf4b.mongodb.net/"
MONGO_DB = "warehouse"
KARYAWAN_COLLECTION = "master_karyawan"
PRODUCTS_COLLECTION = "master_product"
DISPLAY_COLLECTION = "productDisplay"
REPORTS_COLLECTION = "reports"
WAREHOUSE_COLLECTION = 'warehouse'
STOCK_COLLECTION = 'stocks'
STORE_COLLECTION = 'master_store'

AUTH_DB = 'authDb'
SESSION_COLLECTION = 'session'
SECRET_KEY = "INIADALAHSECRETKEY"

client = MongoClient(MONGO_CONNECTION_STRING)
db = client[MONGO_DB]
users_collection = db[KARYAWAN_COLLECTION]
products_collection = db[PRODUCTS_COLLECTION]
reports_collection = db[REPORTS_COLLECTION]
warehouse_collection = db[WAREHOUSE_COLLECTION]
display_collection = db[DISPLAY_COLLECTION]
stocks_collection = db[STOCK_COLLECTION]
stores_collection = db[STORE_COLLECTION]

dbAuth = client[AUTH_DB]
session_collection = dbAuth[SESSION_COLLECTION]