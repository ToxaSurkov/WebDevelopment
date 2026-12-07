import argparse

import grpc

import catalog_pb2
import catalog_pb2_grpc


# Запускает консольный gRPC-клиент: читает id публикации и адрес сервера из аргументов.
# Проверяет диапазон int32, открывает канал и создаёт сгенерированный CatalogStub.
# Через stub отправляет GetPublicationRequest, ждёт ответ до пяти секунд и печатает его.
# При ошибке RPC выводит код и описание ошибки и завершает программу с кодом 1.
def main():
    parser = argparse.ArgumentParser(description="Запрос публикации через gRPC")
    parser.add_argument("id", type=int, nargs="?", default=1)
    parser.add_argument("--address", default="127.0.0.1:50051")
    args = parser.parse_args()
    if not -(2 ** 31) <= args.id < 2 ** 31:
        parser.error("id должен помещаться в int32")

    with grpc.insecure_channel(args.address) as channel:
        catalog = catalog_pb2_grpc.CatalogStub(channel)
        try:
            publication = catalog.GetPublication(catalog_pb2.GetPublicationRequest(id=args.id), timeout=5)
        except grpc.RpcError as error:
            parser.exit(1, f"{error.code().name}: {error.details()}\n")
        print(publication)


if __name__ == "__main__":
    main()
