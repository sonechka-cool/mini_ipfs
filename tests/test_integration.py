import json
import subprocess
import uuid

from urllib.request import Request, urlopen

def test_replication():

    original = b"Integration test for Mini IPFS"

    boundary = uuid.uuid4().hex

    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; '
        'name="file"; filename="test.txt"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8")

    body += original

    body += f"\r\n--{boundary}--\r\n".encode("utf-8")

    request = Request(
        "http://127.0.0.1:8000/files",
        data=body,
        headers={
            "Content-Type":
                f"multipart/form-data; boundary={boundary}"
        },
        method="PUT"
    )

    # Загружаем файл на первую ноду

    with urlopen(request, timeout=60) as response:
        result = json.loads(response.read())

    cid = result["cid"]

    # Получаем идентификатор первого контейнера

    container_id = subprocess.check_output(
        ["docker", "compose", "ps", "-q", "ipfs-node1"],
        text=True
    ).strip()

    assert container_id

    # Останавливаем первую ноду

    subprocess.run(
        ["docker", "stop", container_id],
        check=True
    )

    try:

        # Скачиваем файл со второй ноды

        url = f"http://127.0.0.1:8001/files/{cid}"

        with urlopen(url, timeout=30) as response:
            downloaded = response.read()

        # Сравниваем содержимое файлов

        assert downloaded == original

    finally:

        # Возвращаем первую ноду в рабочее состояние

        subprocess.run(
            ["docker", "start", container_id],
            check=True
        )