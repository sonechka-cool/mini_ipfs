import os #чтение переменных окружения
import json #обработка джсон
import socket #получение сетевых адресов
import uuid #создание случайного уникального идентификатора

from urllib.request import Request, urlopen  #формирование и отпрвка шттп запросов
from urllib.error import URLError   #обработка сетевых ошибок 

from ipfs_node.storage import (  #сохранение полученных данных
    save_block,
    save_manifest
)

from ipfs_node.utils import ( #проверка сид
    calculate_cid,
    calculate_manifest_cid
)

IPFS_PEER = os.getenv("IPFS_PEER", "").rstrip("/")  #адрес известного соседнего узла:получаем значение переменной окружения. Удаляет символы / с конца строки

IPFS_DISCOVERY = os.getenv("IPFS_DISCOVERY", "")  #сетевое имя,через которое обнаруживаются доп узлы: получаем значение переменной окружения.

def discover_peers():  #ф-ция для обнаружения реплик

    peers = set() #создае множество. не хранит одинаковые эоементы несколько раз

    if IPFS_PEER: #если переменная не пустая, добавляем ее значение в множество.
        peers.add(IPFS_PEER)

    if IPFS_DISCOVERY:

        try:
            own_ip = socket.gethostbyname(  #получаем собственный айпи контейнера. Преобразуем в айпи адрес
                socket.gethostname() #получаем сетевое имя текущего контейнера, чтобы преобразовать его в айпи адрес
            )

            addresses = socket.gethostbyname_ex( #получаем адрес реплик. ф-ция возвращает кортеж из 3х элементов: имя, альтернативные имена, список айпи адресов
                IPFS_DISCOVERY
            )[2]  #индекс позволяет получить третий элемент - список айпи адресов

            for address in addresses:  #исключаем собственный адрес: если адрес не совпадает с собственным айпи, то считаем его соседом 

                if address != own_ip:
                    peers.add(f"http://{address}:8000")

        except socket.gaierror: #обработка ошибки днс
            pass

    return sorted(peers)

def fetch_block(cid):  #получаем недостающий чанк от другого узла

    for peer in discover_peers(): #перебираем соседей. каждый раз при вызове ф-ции заново формируем список соседей.

        try:
            request = Request(  #формируем шттп запрос
                f"{peer}/blocks/{cid}",
                headers={"X-Peer-Request": "true"}
            )

            with urlopen(request, timeout=5) as response: #отправляем запрос, задаем таймаут, считываем тело ответа в виде байтов
                data = response.read()

            if calculate_cid(data) == cid: #проверяем целостность. вычисляем sha-256 и сравниваем  сид. 

                save_block(cid, data)   #полученный чанк сохраняется в базе постгрес

                return data

        except (URLError, TimeoutError): #обработка ошибки: сосед недоступен, возникла шттп ошибка и т.п., переходим к след соседу
            continue

    return None

def fetch_manifest(cid):  #аналогично но получаем манифест

    for peer in discover_peers():

        try:
            request = Request(
                f"{peer}/manifests/{cid}",
                headers={"X-Peer-Request": "true"}
            )

            with urlopen(request, timeout=5) as response:
                manifest = json.loads(response.read())

            if calculate_manifest_cid(manifest) == cid:

                save_manifest(cid, manifest)

                return manifest

        except (URLError, ValueError, TimeoutError):
            continue

    return None

def replicate_file(data, cid): #выполняет предварительную репликацию

    peers = discover_peers()  #получаем список соседей

    if not peers:
        return False

    boundary = uuid.uuid4().hex

    body = (     #тело запроса
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; '
        'name="file"; filename="file"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8")

    body += data

    body += f"\r\n--{boundary}--\r\n".encode("utf-8")

    success = False

    for peer in peers:

        request = Request(
            f"{peer}/files",
            data=body,
            headers={
                "Content-Type":
                    f"multipart/form-data; boundary={boundary}",
                "X-Replication": "true"
            },
            method="PUT"
        )

        try:
            with urlopen(request, timeout=10) as response:
                result = json.loads(response.read())

            if result.get("cid") == cid:
                success = True

        except (URLError, ValueError, TimeoutError):
            continue

    return success