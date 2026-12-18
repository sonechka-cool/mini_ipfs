#файл отвечает за взаимодействие с постгрес скуэль(хранение данных)
import os #библиотека для чтения переменных окружения
import psycopg   #библиотека питон для взаимодействие с постгрес
from psycopg.types.json import Jsonb

DATABASE_URL = os.getenv(   #строка подключения передается программе через перемнную окружения 
    "DATABASE_URL",
    "postgresql://ipfs:ipfs123@localhost:5433/ipfs_db"    #строка подключения первого узла
)

def get_connection():   #ф-ция создает подключение к бд
    return psycopg.connect(DATABASE_URL) #ф-ция возвращает объект соединения, через который можно отправлять скуэль запросы

def init_db():  #ф-ция создает необходимые таблицы при запуске ипфс узла
    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS blocks (
                    cid TEXT PRIMARY KEY,
                    data BYTEA NOT NULL
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS manifests (
                    cid TEXT PRIMARY KEY,
                    manifest JSONB NOT NULL
                )
            """)

def save_block(cid, data):    #ф-ция принимает сид и байты чанка, сохраняя их в таблицу блокс
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO blocks (cid, data)
                VALUES (%s, %s)
                ON CONFLICT (cid) DO NOTHING
            """, (cid, data))

def get_block(cid):   #ф-ция получает чанк по его идентификатору
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT data
                FROM blocks
                WHERE cid = %s
            """, (cid,))

            result = cur.fetchone()

            if result is None:
                return None

            return result[0]

def save_manifest(cid, manifest):    #ф-ция сохраняет сид манифеста и его джсон содержимое в таблицу манифест
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO manifests (cid, manifest)
                VALUES (%s, %s)
                ON CONFLICT (cid) DO NOTHING
            """, (cid, Jsonb(manifest)))

def get_manifest(cid):        #ф-ция получает манифест по сид
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT manifest
                FROM manifests
                WHERE cid = %s
            """, (cid,))

            result = cur.fetchone()

            if result is None:
                return None

            return result[0]