from PySide6.QtNetwork import QLocalServer, QLocalSocket


def request_edit(socket_path):
    socket = QLocalSocket()
    socket.connectToServer(socket_path)

    if not socket.waitForConnected(1000):
        print("[QuietLayer] No active instance found.")
        return 1

    socket.disconnectFromServer()

    print("[QuietLayer] Edit mode requested.")
    return 0


def start_edit_server(socket_path, layout, parent):
    QLocalServer.removeServer(socket_path)

    server = QLocalServer(parent)

    server.setSocketOptions(
        QLocalServer.SocketOption.UserAccessOption
    )

    def handle_connection():
        while server.hasPendingConnections():
            connection = server.nextPendingConnection()

            layout.toggleEditMode()

            connection.abort()
            connection.deleteLater()

    server.newConnection.connect(handle_connection)

    if not server.listen(socket_path):
        print(
            "[QuietLayer] Edit server failed: "
            + server.errorString()
        )
        return None

    print("[QuietLayer] Edit command available.")

    return server
