"""Server: receives text messages and files from many clients."""
import hashlib
import os
import socket
import threading

from common import CHUNK, recv_header, send_header

HOST = "0.0.0.0"  # accept connections on every network card
PORT = 5000
SAVE_DIR = "received_files"
MAX_SIZE = 100 * 1024 * 1024  # 100 MB limit


def open_new_file(name):
    """Create a file without ever overwriting an existing one."""
    name = os.path.basename(name.replace("\\", "/")) or "unnamed"
    base, ext = os.path.splitext(name)
    number = 1
    while True:
        path = os.path.join(SAVE_DIR, name)
        try:
            return path, open(path, "xb")
        except FileExistsError:
            name = f"{base}_{number}{ext}"
            number += 1


def receive_file(conn, info):
    path, f = open_new_file(info["name"])
    checksum = hashlib.sha256()
    remaining = info["size"]
    complete = False
    try:
        with f:
            while remaining > 0:
                part = conn.recv(min(CHUNK, remaining))
                if not part:
                    raise ConnectionError("Connection lost during transfer")
                f.write(part)
                checksum.update(part)
                remaining -= len(part)
        complete = checksum.hexdigest() == info["sha256"]
    finally:
        if not complete:
            os.remove(path)  # never keep a broken file
    if complete:
        print(f"File saved: {path} ({info['size']} bytes)")
        return {"ok": True, "message": "File received and verified"}
    return {"ok": False, "message": "Checksum mismatch, please send again"}


def handle_client(conn, address):
    print(f"Connected: {address[0]}")
    try:
        with conn:
            conn.settimeout(300)  # drop clients idle for 5 minutes
            while True:
                info = recv_header(conn)
                if info["type"] == "text":
                    print(f"Message from {address[0]}: {info['text']}")
                    send_header(conn, {"ok": True, "message": "Message received"})
                elif info["type"] == "file":
                    if not 0 <= info["size"] <= MAX_SIZE:
                        send_header(conn, {"ok": False, "message": "File too large"})
                        break
                    send_header(conn, receive_file(conn, info))
                else:
                    break  # "quit" or unknown request
    except (OSError, ValueError, KeyError) as error:
        print(f"Problem with {address[0]}: {error}")
    print(f"Disconnected: {address[0]}")


def main():
    os.makedirs(SAVE_DIR, exist_ok=True)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind((HOST, PORT))
        server.listen()
        server.settimeout(1)  # lets Ctrl+C work on Windows
        print(f"Server listening on port {PORT}. Press Ctrl+C to stop.")
        try:
            while True:
                try:
                    conn, address = server.accept()
                except socket.timeout:
                    continue
                threading.Thread(target=handle_client, args=(conn, address),
                                 daemon=True).start()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()
