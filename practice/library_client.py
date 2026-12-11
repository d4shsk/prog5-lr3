import asyncio
import os

import grpc
from library.v1 import library_pb2, library_service_pb2, library_service_pb2_grpc

API_TOKEN = os.getenv("LIBRARY_API_TOKEN", "secret-token")


async def fetch_many(address: str, ids: list[int]) -> None:
    async with grpc.aio.insecure_channel(address) as channel:
        stub = library_service_pb2_grpc.LibraryServiceStub(channel)
        calls = [stub.GetBook(library_service_pb2.GetBookRequest(id=i), timeout=2) for i in ids]
        results = await asyncio.gather(*calls, return_exceptions=True)
    for book_id, result in zip(ids, results):
        if isinstance(result, grpc.aio.AioRpcError):
            print(f"async id={book_id}: {result.code().name}")
        else:
            print(f"async id={book_id}: {result.title}")


def run(address: str = "localhost:50052") -> None:
    with grpc.insecure_channel(address) as channel:
        stub = library_service_pb2_grpc.LibraryServiceStub(channel)

        book, call = stub.GetBook.with_call(
            library_service_pb2.GetBookRequest(id=1),
            metadata=[("x-request-id", "req-42")],
            timeout=2,
        )
        print("GetBook:", book.title, "-", book.authors[0].name)
        print("Trailing metadata:", dict(call.trailing_metadata()))

        for book_id in (999, 0):
            try:
                stub.GetBook(library_service_pb2.GetBookRequest(id=book_id), timeout=2)
            except grpc.RpcError as error:
                print(f"GetBook id={book_id}: {error.code().name} - {error.details()}")

        fiction = [
            f"{b.id}:{b.title}"
            for b in stub.ListBooks(
                library_service_pb2.ListBooksRequest(genre=library_pb2.GENRE_FICTION),
                timeout=5,
            )
        ]
        print("ListBooks (FICTION):", fiction)

        auth = [("authorization", f"Bearer {API_TOKEN}")]
        for label, meta, work_s, timeout in (
            ("no_token", [], 0.2, 2.0),
            ("short_deadline", auth, 1.0, 0.2),
            ("ok", auth, 0.2, 2.0),
        ):
            try:
                report = stub.BuildReport(
                    library_service_pb2.BuildReportRequest(work_seconds=work_s),
                    metadata=meta,
                    timeout=timeout,
                )
                print(f"BuildReport ({label}): total={report.total_books}, {dict(report.books_by_genre)}")
            except grpc.RpcError as error:
                print(f"BuildReport ({label}): {error.code().name}")

        new_books = [
            library_pb2.Book(id=5, title="Dune", genre=library_pb2.GENRE_FICTION),
            library_pb2.Book(id=6, title="Sapiens", genre=library_pb2.GENRE_HISTORY),
        ]
        updated = stub.AddBooks(iter(new_books), timeout=5)
        print(f"AddBooks: total={updated.total_books}, {dict(updated.books_by_genre)}")

    asyncio.run(fetch_many(address, [1, 2, 5, 42]))


if __name__ == "__main__":
    run()
