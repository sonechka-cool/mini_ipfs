import hashlib  #подключаем библиотеку для вычисоения хэшей
import json #библиотека для преобразования в джсон и обратно

CHUNK_SIZE = 1024 #определяем размер одного чанка

def split_into_chunks(data, chunk_size=CHUNK_SIZE):   #ф-ция разбивающая на чанки(принимает исходные байты файла и размер одного чанка)
    chunks = [] #пцстой список, сюда будут добавляться полученные части файла

    for i in range(0, len(data), chunk_size):   #запускаем цикл: 2 параметр - колво байтов в исходных данных. 
        chunk = data[i:i + chunk_size]   #срез данных
        chunks.append(chunk) #добавляем чанк в список(в конец списка)

    return chunks

def calculate_cid(data):   #ф-ция принимает байты и возвращает хэш
    return hashlib.sha256(data).hexdigest() #создается обьект хэшироввания и возвращается хэш в виде шестнадцатиричной строки

def create_manifest(chunks):  #ф-ция получает список чанков.
    manifest = {"chunks": []}

    for chunk in chunks:  #перебираем каждый чанк
        cid = calculate_cid(chunk) #вычисляем хэш
        manifest["chunks"].append(cid)   #добавляем сид в список

    return manifest     #возвращаем готовый манифест

def calculate_manifest_cid(manifest):   #функция вычисляет сид самого манифеста
    data = json.dumps(manifest).encode("utf-8") #преобразуем обьектон питон в строку джсон и потом строку джсон в байты
    return calculate_cid(data)

def assemble_file(manifest, blocks): #ф-ция выполняет операцию обратную разбиению файла. Она принимает словарь со списком сид и словарь байтов соответсвующего чанка
    data = b""   #пустая последовательность байтов

    for cid in manifest["chunks"]:  #перебираем идентификаторы
        data += blocks[cid]  #находим соответсвующий чанк и присоединяем его к результату

    return data   #возвращаем восстановленный файл