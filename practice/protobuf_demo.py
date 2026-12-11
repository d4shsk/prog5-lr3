import json
import timeit
from datetime import datetime, timezone

from google.protobuf import json_format

import encoding_demo_pb2 as ed
from evolution.v1 import user_pb2 as user_v1
from evolution.v2 import user_pb2 as user_v2
from library.v1 import library_pb2

WIRE_TYPES = {0: "VARINT", 1: "I64", 2: "LEN", 5: "I32"}


def read_varint(data: bytes, pos: int) -> tuple[int, int]:
    result = shift = 0
    while True:
        byte = data[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, pos
        shift += 7


def dump_fields(data: bytes, indent: str = "") -> None:
    pos = 0
    while pos < len(data):
        key, pos = read_varint(data, pos)
        field_number, wire_type = key >> 3, key & 0b111
        if wire_type == 0:
            value, pos = read_varint(data, pos)
        elif wire_type == 1:
            value, pos = data[pos:pos + 8], pos + 8
        elif wire_type == 2:
            length, pos = read_varint(data, pos)
            value, pos = data[pos:pos + length], pos + length
        elif wire_type == 5:
            value, pos = data[pos:pos + 4], pos + 4
        else:
            raise ValueError(f"Unsupported wire type {wire_type}")
        print(f"{indent}field {field_number:>2}  {WIRE_TYPES[wire_type]:<6}  {value!r}")


def main() -> None:
    book = library_pb2.Book(id=1, title="Solaris", genre=library_pb2.GENRE_FICTION)
    book.authors.add(name="Stanislaw Lem", birth_year=1921)
    book.attributes["language"] = "pl"
    book.attributes["publisher"] = "MON"
    book.published_at.FromDatetime(datetime(1961, 1, 1, tzinfo=timezone.utc))
    book.isbn = "978-0-15-602760-1"

    data = book.SerializeToString()
    restored = library_pb2.Book.FromString(data)
    print(f"Book serialized: {len(data)} bytes, restored equals original: {restored == book}")

    as_json = json_format.MessageToJson(book, indent=None)
    print(f"Single message size: protobuf={len(data)} bytes, json={len(as_json.encode())} bytes")

    catalog = library_pb2.Catalog()
    for i in range(1, 1001):
        item = catalog.books.add(id=i, title=f"Book #{i}", genre=library_pb2.GENRE_SCIENCE)
        item.authors.add(name=f"Author {i % 50}", birth_year=1900 + i % 100)
        item.attributes["language"] = "en"

    proto_bytes = catalog.SerializeToString()
    catalog_dict = json_format.MessageToDict(catalog, preserving_proto_field_name=True)
    json_bytes = json.dumps(catalog_dict).encode()
    ratio = len(json_bytes) / len(proto_bytes)
    print(f"1000 books: protobuf={len(proto_bytes)} bytes, json={len(json_bytes)} bytes (x{ratio:.1f})")

    n = 100
    t_proto_dump = timeit.timeit(catalog.SerializeToString, number=n) / n * 1000
    t_json_dump = timeit.timeit(lambda: json.dumps(catalog_dict), number=n) / n * 1000
    t_proto_load = timeit.timeit(lambda: library_pb2.Catalog.FromString(proto_bytes), number=n) / n * 1000
    t_json_load = timeit.timeit(lambda: json.loads(json_bytes), number=n) / n * 1000
    print(f"Dump: protobuf {t_proto_dump:.3f} ms, json {t_json_dump:.3f} ms")
    print(f"Load: protobuf {t_proto_load:.3f} ms, json {t_json_load:.3f} ms")

    print("\nWire format dump:")
    dump_fields(data)

    print("\nEncoding demo:")
    examples = {
        "a = 150": ed.Demo(a=150),
        "a = 300": ed.Demo(a=300),
        "negative = -1 (int32)": ed.Demo(negative=-1),
        "zigzag = -1 (sint32)": ed.Demo(zigzag=-1),
        "nums = [1, 2, 300]": ed.Demo(nums=[1, 2, 300]),
    }
    for title, message in examples.items():
        raw = message.SerializeToString()
        print(f"{title:<24} {len(raw):>2} bytes: {raw.hex(' ')}")

    print("\nSchema evolution:")
    new_bytes = user_v2.User(id=1, name="Ann", email="ann@example.com").SerializeToString()
    old_view = user_v1.User.FromString(new_bytes)
    print("v1 preserves unknown email field:", old_view.SerializeToString() == new_bytes)
    old_bytes = user_v1.User(id=2, name="Bob", nickname="bobby").SerializeToString()
    new_view = user_v2.User.FromString(old_bytes)
    print("v2 reads v1:", new_view.id, new_view.name, repr(new_view.email))


if __name__ == "__main__":
    main()
