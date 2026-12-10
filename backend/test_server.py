"""Interactive check against a running local Nexus instance."""

from getpass import getpass

import requests


def main():
    base = "http://127.0.0.1:5001"
    username = input("Username: ").strip()
    password = getpass("Password: ")
    with requests.Session() as client:
        login = client.post(f"{base}/auth/login", json={"username": username, "password": password}, timeout=10)
        login.raise_for_status()
        try:
            question = input("Question: ").strip()
            with client.post(f"{base}/query", json={"query": question}, timeout=60, stream=True) as answer:
                answer.raise_for_status()
                for chunk in answer.iter_content(chunk_size=None, decode_unicode=True):
                    print(chunk, end="", flush=True)
                print()
        finally:
            client.post(f"{base}/auth/logout", timeout=10).raise_for_status()


if __name__ == "__main__":
    main()
