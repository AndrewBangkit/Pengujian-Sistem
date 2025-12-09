from bson import ObjectId

def serialize_doc(doc):
    """
    Args:
        doc = nilai list pada argument
    return : 
        jika ada value yang tipe data nya ObjectId maka di ubah menjadi string 
    raises : 
        tidak ada
    """
    for key, value in doc.items():
        if isinstance(value, ObjectId):
            doc[key] = str(value)

        elif isinstance(value, list):
            doc[key] = [str(v) if isinstance(v, ObjectId) else v for v in value]

        elif isinstance(value, dict):
            doc[key] = serialize_doc(value)

    return doc


def serialize_list(docs):
    """
    Args:
        doc = nilai list pada argument
    return : 
        mengembalikan nilai semua semua data dalam list 
    raises : 
        tidak ada
    """
    return [serialize_doc(doc) for doc in docs]
