#самостоятельный сервис,который генерирует изображение и помещает в хранилище
import os
import json
import struct #преобразовывает числовые значения в двоичные структуры 
import uuid

from urllib.request import Request, urlopen
from urllib.error import URLError

from fastapi import FastAPI, HTTPException
#создаем приложение
app = FastAPI(title="Uploader")

IPFS_NODE = os.getenv(   #адрес ипфс сервиса, на который необходимо отправить созданный файл 
    "IPFS_NODE",
    "http://127.0.0.1:8000"   #первый узел
)
#создаем изображение
def generate_image():
    #задаем параметры
    width = 100
    height = 100
    #формируем цвет (синий,зеленый и красный)
    pixels = bytes([255, 150, 50]) * width * height

    file_size = 54 + len(pixels) #вычисляем размер файла
    #формируем первый заголовок
    header = struct.pack( #преобразует переданные значения в байты
        "<2sIHHI",        
        b"BM", file_size, 0, 0, 54          #сигнатура бмп файла
    )
    #информационный заголовок
    info = struct.pack(
        "<IiiHHIIiiII",
        40, width, height, 1, 24,
        0, len(pixels), 0, 0, 0, 0
    )

    return header + info + pixels   #собираем файл

@app.post("/upload")   #опция: post/upload
def upload():

    data = generate_image() #генерируем изображение

    boundary = uuid.uuid4().hex

    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; '
        'name="file"; filename="image.bmp"\r\n'
        "Content-Type: image/bmp\r\n\r\n"
    ).encode("utf-8")

    body += data

    body += f"\r\n--{boundary}--\r\n".encode("utf-8")

    request = Request(  #отправляем запрос к ипфс
        f"{IPFS_NODE}/files",
        data=body,
        headers={
            "Content-Type":
                f"multipart/form-data; boundary={boundary}"
        },
        method="PUT"
    )

    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read())

        return result

    except (URLError, TimeoutError):
        raise HTTPException(
            status_code=502,
            detail="IPFS node unavailable"
        )