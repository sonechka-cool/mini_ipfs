#файл обьединяет все функции
from contextlib import asynccontextmanager #управление жизненным циклом приложения

from fastapi import FastAPI, UploadFile, File, HTTPException, Header #создание веб приложения: прдставление загржкнного файла, получение файла из мультипар запроса....
from fastapi.responses import Response  #формирование шттп ответа

from ipfs_node.utils import (  #обработка данных
    split_into_chunks,
    calculate_cid,
    create_manifest,
    calculate_manifest_cid,
    assemble_file
)

from ipfs_node.storage import (   #хранение данных
    init_db,
    save_block,
    get_block,
    save_manifest,
    get_manifest
)

from ipfs_node.replication import (     #взаимодействие с соседями
    discover_peers,
    fetch_block,
    fetch_manifest,
    replicate_file
)

@asynccontextmanager
async def lifespan(app):   #ф-ция описывает действия при запуске и завершении приложения
    init_db()   #при запуске создаются таблицы постгрес скуэль, если их еще нет
    yield #управление передается приложению

app = FastAPI(   #создаем приложение
    title="Mini IPFS Node",
    lifespan=lifespan  #подключаем описанный жизненный цикл
)

@app.put("/files")    #первая опция: put/files 
def upload_file(
    file: UploadFile = File(...), #параметр, в который помещаем загруженный файл 
    x_replication: str = Header(default="")  #получаме шттп заголов
):
    #читаем содержимое файла в абйтах
    data = file.file.read()
    chunks = split_into_chunks(data) #разбиваем на чанки

    for chunk in chunks:  #сохраняем чанки
        cid = calculate_cid(chunk)
        save_block(cid, chunk)

    manifest = create_manifest(chunks)  #создаем манифест
    manifest_cid = calculate_manifest_cid(manifest)  #вычисляем сид манифеста

    save_manifest(manifest_cid, manifest)  #сохраняем манифест - в базе находятся все необходимые данные для восстановления файла

    if discover_peers() and x_replication != "true":  #выполняем репликацию (при условии: есть известные соседние узлы и запрос не является результатом репликации)
        #если функция вернула false, значит ни один сосед не подтвердил успешное получение афйла
        if not replicate_file(data, manifest_cid):
            raise HTTPException(
                status_code=503,   #возвращает ошибку 503
                detail="Replication failed"
            )

    return {"cid": manifest_cid}  #возвращаем результат
#втооая опция: get/files - функция восстанавливает и возвращает исходный файл
@app.get("/files/{cid}")
def download_file(cid: str):

    manifest = get_manifest(cid)  #поиск манифеста

    if manifest is None:  #проверяем локальную бд, если манифеста нет, то запрашиваем у соседей
        manifest = fetch_manifest(cid)

    if manifest is None:
        raise HTTPException(
            status_code=404,
            detail="Manifest not found"
        )
    #если манифеста нет и у соседей, то файл восстановить невозможно
    blocks = {}  #создаем словарь блоков: сюда поместим все чанки, которые нужны для восстановления

    for block_cid in manifest["chunks"]:   #перебираем сид чанков - получаем каждый сид из манифеста

        block = get_block(block_cid)  #ищем соответсвующий блок в локальной бд
        #если блока нет делаем запрос к соседям
        if block is None:
            block = fetch_block(block_cid)
            #если хотя бы один чанк невозможно получить, то восстановление файла невозможно.
        if block is None:
            raise HTTPException(
                status_code=404,
                detail="Block not found"
            )

        blocks[block_cid] = block

    data = assemble_file(manifest, blocks)   #восстанавливаем файл: ф-ция соединяет все блоки в правильном порядке

    return Response(       #формируем ответ
        content=data,   #байты восстановленного файла
        media_type="application/octet-stream",   #тип содержимого шттп ответа
        headers={
            "Content-Disposition":
                "attachment; filename=downloaded_file"  #указание браузеру скачать файл
        }
    )

@app.get("/manifests/{cid}")    #третья опция: get/manifests 
#получаем сам манифест - не файл. Ищем манифест локально, если не находим, то запрос соседям
def download_manifest(
    cid: str,
    x_peer_request: str = Header(default="")
):

    manifest = get_manifest(cid)

    if manifest is None and x_peer_request != "true":
        manifest = fetch_manifest(cid)

    if manifest is None:
        raise HTTPException(
            status_code=404,
            detail="Manifest not found"
        )

    return manifest

@app.get("/blocks/{cid}")             #четвертая опция: get/blocks (аналогично предыдущей функции, но работает с отдельным чанком)
def download_block(
    cid: str,
    x_peer_request: str = Header(default="")
):

    block = get_block(cid)

    if block is None and x_peer_request != "true":
        block = fetch_block(cid)

    if block is None:
        raise HTTPException(
            status_code=404,
            detail="Block not found"
        )

    return Response(
        content=block,
        media_type="application/octet-stream"
    )