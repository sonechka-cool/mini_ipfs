from ipfs_node.utils import (
    split_into_chunks,
    calculate_cid,
    create_manifest,
    assemble_file
)

def test_split_into_chunks():

    data = b"ABCDEFGHIJ"

    result = split_into_chunks(data, 3)

    expected = [
        b"ABC",
        b"DEF",
        b"GHI",
        b"J"
    ]

    assert result == expected

def test_calculate_cid():

    data = b"abc"

    expected = (
        "ba7816bf8f01cfea414140de5dae2223"
        "b00361a396177a9cb410ff61f20015ad"
    )

    assert calculate_cid(data) == expected

def test_assemble_file():

    original = b"ABCDEFGHIJ"

    chunks = split_into_chunks(original, 3)

    manifest = create_manifest(chunks)

    blocks = {}

    for chunk in chunks:
        cid = calculate_cid(chunk)
        blocks[cid] = chunk

    result = assemble_file(manifest, blocks)

    assert result == original