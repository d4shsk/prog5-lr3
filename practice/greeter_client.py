import logging

import grpc
import helloworld_pb2
import helloworld_pb2_grpc


def run(address: str = "localhost:50051") -> None:
    with grpc.insecure_channel(address) as channel:
        stub = helloworld_pb2_grpc.GreeterStub(channel)
        print(stub.SayHello(helloworld_pb2.HelloRequest(name="you"), timeout=5).message)
        print(stub.SayHelloAgain(helloworld_pb2.HelloRequest(name="you"), timeout=5).message)
        print(stub.SayMyName(helloworld_pb2.MyNameRequest(name="Heisenberg"), timeout=5).message)
        print(stub.SayGoodbye(helloworld_pb2.GoodbyeRequest(name="you"), timeout=5).message)


if __name__ == "__main__":
    logging.basicConfig()
    run()
