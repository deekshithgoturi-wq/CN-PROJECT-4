"""Client: sends text messages and files to the server."""
import hashlib
import os
import socket

from common import CHUNK, recv_header, send_header

PORT = 5000
MAX_SIZE = 100 * 1024 * 1024


def send_file(sock, path):
    if not os.path.isfile(path):
        print("File not found.")
        return
    size = os.path.getsize(path)
    if size > MAX_SIZE:
        print("File is larger than 100 MB.")
        return
    checksum = hashlib.sha256()
    with open(path, "rb") as f:
        while part := f.read(CHUNK):
            checksum.update(part)
    send_header(sock, {"type": "file", "name": os.path.basename(path),
                       "size": size, "sha256": checksum.hexdigest()})
    with open(path, "rb") as f:
        while part := f.read(CHUNK):
            sock.sendall(part)
    print("Server:", recv_header(sock)["message"])


def main():
    host = input("Server IP address (Enter for this computer): ").strip() or "127.0.0.1"
    try:
        with socket.create_connection((host, PORT), timeout=10) as sock:
            sock.settimeout(60)
            print("Connected to server.")
            while True:
                choice = input("\n1. Send text  2. Send file  3. Exit\nChoose: ").strip()
                if choice == "1":
                    send_header(sock, {"type": "text", "text": input("Message: ")[:5000]})
                    print("Server:", recv_header(sock)["message"])
                elif choice == "2":
                    send_file(sock, input("File path: ").strip().strip('"'))
                elif choice == "3":
                    send_header(sock, {"type": "quit"})
                    break
                else:
                    print("Please type 1, 2 or 3.")
    except (OSError, ValueError) as error:
        print("Connection error:", error)


if __name__ == "__main__":
    main()
