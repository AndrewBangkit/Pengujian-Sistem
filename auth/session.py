from flask import make_response, redirect, url_for
import jwt
from mongo_connection import MongoConnection
from config import (
    MONGO_CONNECTION_STRING,
    AUTH_DB,
    SESSION_COLLECTION,
)
from datetime import datetime, timedelta

class SessionManager:
    def __init__(self):
        self.auth_mongo = MongoConnection(
            MONGO_CONNECTION_STRING, AUTH_DB
        )
        self.secret_key = "secret_key_kapita_2025"

    def generate_token(self, user_id, username, role , toko_id):
        now = datetime.utcnow()
        payload = {
            "user_id" : user_id,
            "username": username,
            "role": role,
            "toko_id" : toko_id,
            "exp": now + timedelta(hours=24),
            "iat": now,
        }
        token = jwt.encode(payload, self.secret_key, algorithm="HS256")

        session_data = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "toko_id" : toko_id,
            "token": token,
            "created_at": now,
            "expired_at": payload["exp"],
        }

        self.auth_mongo.insert(SESSION_COLLECTION, session_data)

        return token

    def verify_token(self, token):
        try:
            session = self.auth_mongo.find(
                SESSION_COLLECTION, {"token": token}
            )
            if not session.get("status"):
                return None

            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
            return payload

        except jwt.ExpiredSignatureError:
            self.auth_mongo.delete(SESSION_COLLECTION, {"token": token})
            print(f"Token Expired: {token}")
            return None
        except jwt.InvalidTokenError:
            print(f"Token Invalid: {token}")
            return None
        except Exception as e:
            print(f"Error Verify: {e}")
            return None
        
    def delete_token(self,token):
        if token:
            response = make_response(redirect(url_for('login')))
            response.delete_cookie('token')
            return response