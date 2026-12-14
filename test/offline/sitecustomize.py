"""Keep core tests and their Python subprocesses on loopback."""

import sys


def restrict_network(event, args):
    if event in {"socket.connect", "socket.sendto", "socket.sendmsg"}:
        address = args[-1]
        if isinstance(address, tuple) and address[0] not in {"127.0.0.1", "::1", "localhost"}:
            raise OSError("External sockets are disabled during tests")
    elif event in {"socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo"}:
        host = args[0]
        if isinstance(host, tuple):
            host = host[0]
        if host not in {None, "127.0.0.1", "::1", "localhost"}:
            raise OSError("External DNS is disabled during tests")


sys.addaudithook(restrict_network)
