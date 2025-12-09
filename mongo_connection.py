from pymongo import MongoClient

class MongoConnection:
    def __init__(self, connection_string, db_name):
        self.connection_string = connection_string
        self.db_name = db_name
        self.client = None
        self.db = None
        self.__getConnection()

    def __getConnection(self):
        try:
            self.client = MongoClient(self.connection_string)
            self.db = self.client[self.db_name]
            self.client.admin.command('ping')
            print("Berhasil terhubung ke mongodb")
        except Exception as error:
            print(f"Error: {error}")
            
    def insert(self, collection, data, multi=False):
        result = {'status': False, 'data': None, 'message': 'Terjadi kesalahan saat menambahkan data'}
        try:
            if multi:
                resultInsert = self.db[collection].insert_many(data)
            else:
                resultInsert = self.db[collection].insert_one(data)

            if resultInsert.acknowledged:
                result['status'] = True
                result['data'] = {'inserted_id': str(resultInsert.inserted_id)}
                result['message'] = 'Berhasil menambahkan data'
        except Exception as e:
            print(f"Error insert data: {e}")
        return result

    def find(self, collection, query, project={}, limit=0, multi=False):
        result = {'status': False, 'data': None, 'message': 'Terjadi kesalahan saat mengambil data'}
        try:
            if multi:
                resultFind = self.db[collection].find(query, projection=project, limit=limit)
                resultFind = list(resultFind)
            else:
                resultFind = self.db[collection].find_one(query, projection=project)
            if resultFind:
                if not multi and resultFind and '_id' in resultFind and not isinstance(resultFind['_id'], str):
                    resultFind['_id'] = str(resultFind['_id'])
                elif multi and resultFind:
                    for item in resultFind:
                        if '_id' in item and not isinstance(item['_id'], str):
                            item['_id'] = str(item['_id'])

                result['status'] = True
                result['data'] = resultFind
                result['message'] = 'Berhasil mengambil data'
        except Exception as e:
            print(f"Error find data: {e}")
        return result

    def delete(self, collection, query):
        result = {'status': False, 'message': 'Gagal menghapus data atau data tidak ditemukan.'}
        try:
            delete_result = self.db[collection].delete_one(query)
            if delete_result.deleted_count > 0:
                result['status'] = True
                result['message'] = 'Berhasil menghapus data.'
        except Exception as e:
            print(f"Error delete data: {e}")
        return result