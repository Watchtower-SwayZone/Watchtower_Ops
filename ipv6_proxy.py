import socket
import select
import threading

def forward(source, destination):
    while True:
        try:
            data = source.recv(4096)
            if len(data) == 0:
                break
            destination.sendall(data)
        except Exception:
            break
    source.close()
    destination.close()

def accept_loop():
    server = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    server.bind(("::1", 50880))
    server.listen(5)
    print("IPv6 proxy listening on [::1]:50880 -> 127.0.0.1:50880")
    while True:
        client, addr = server.accept()
        target = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            target.connect(("127.0.0.1", 50880))
            threading.Thread(target=forward, args=(client, target)).start()
            threading.Thread(target=forward, args=(target, client)).start()
        except Exception as e:
            print("Target connect failed:", e)
            client.close()

accept_loop()
