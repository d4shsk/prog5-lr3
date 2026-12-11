import grpc
import stats_pb2
import stats_pb2_grpc


def numbers(values):
    for value in values:
        yield stats_pb2.Number(value=value)


def run(address: str = "localhost:50053") -> None:
    with grpc.insecure_channel(address) as channel:
        stub = stats_pb2_grpc.StatsStub(channel)

        countdown = [r.value for r in stub.Countdown(stats_pb2.CountdownRequest(start=4), timeout=10)]
        print("Countdown:", countdown)

        summary = stub.Sum(numbers([1, 2, 3.5, 10]), timeout=5)
        print(f"Sum: total={summary.total}, count={summary.count}")

        averages = [
            (r.count, r.average)
            for r in stub.RunningAverage(numbers([10, 20, 30, 40]), timeout=10)
        ]
        print("RunningAverage:", averages)

        try:
            list(stub.Countdown(stats_pb2.CountdownRequest(start=-1), timeout=5))
        except grpc.RpcError as error:
            print("Expected error:", error.code().name, "-", error.details())


if __name__ == "__main__":
    run()
