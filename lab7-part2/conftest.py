import getpass
import os
from pathlib import Path
import shlex
import subprocess
import time

import paramiko
import pytest


def pytest_addoption(parser):
    options = parser.getgroup("iperf3")
    options.addoption("--ssh-host", default="127.0.0.1")
    options.addoption("--ssh-user", default=getpass.getuser())
    options.addoption("--iperf-port", type=int, default=55201)
    options.addoption("--min-transfer", type=float, default=2.0)
    options.addoption("--min-bitrate", type=float, default=20.0)
    options.addoption("--stop-server-before-client", action="store_true")


def read_available(channel, output):
    while channel.recv_ready():
        chunk = channel.recv(4096)
        if not chunk:
            break
        output.extend(chunk)


def wait_for_server(channel, output, port):
    deadline = time.monotonic() + 8
    marker = f"Server listening on {port}".encode()
    while time.monotonic() < deadline:
        read_available(channel, output)
        if channel.exit_status_ready():
            break
        if marker in output:
            return
        time.sleep(0.05)
    pytest.fail(f"Сервер iperf3 не запустився на порту {port}: "
                f"{output.decode(errors='replace').strip()}")


def stop_server(channel, output):
    if not channel.exit_status_ready():
        try:
            channel.sendall(b"\x03")
        except (EOFError, OSError):
            if not channel.exit_status_ready():
                raise
        deadline = time.monotonic() + 4
        while not channel.exit_status_ready() and time.monotonic() < deadline:
            read_available(channel, output)
            time.sleep(0.05)
    read_available(channel, output)
    return channel.exit_status_ready()


@pytest.fixture(scope="function")
def server(request):
    host = request.config.getoption("--ssh-host")
    user = request.config.getoption("--ssh-user")
    port = request.config.getoption("--iperf-port")
    if not 1024 <= port <= 65535:
        pytest.fail("--iperf-port має бути від 1024 до 65535")

    logs = Path("results") / request.node.name
    logs.mkdir(parents=True, exist_ok=True)
    log = bytearray()
    channel = None
    ssh = paramiko.SSHClient()
    ssh.load_system_host_keys()
    try:
        try:
            ssh.connect(
                host,
                username=user,
                key_filename=os.environ.get("LAB7_SSH_KEY"),
                timeout=8,
                banner_timeout=8,
                auth_timeout=8,
            )
        except (OSError, paramiko.SSHException) as exc:
            pytest.fail(f"SSH-з’єднання з {user}@{host} не встановлено: {exc}")

        command = shlex.join(["env", "LC_ALL=C", "timeout", "-k", "2s", "30s",
                              "iperf3", "-s", "-1", "--forceflush", "-p", str(port)])
        _, remote_out, _ = ssh.exec_command("exec " + command, get_pty=True, timeout=8)
        channel = remote_out.channel
        wait_for_server(channel, log, port)

        if request.config.getoption("--stop-server-before-client"):
            if not stop_server(channel, log):
                pytest.fail("Сервер не підтвердив зупинку до запуску клієнта")
        yield host, port, logs
    finally:
        try:
            if channel is not None:
                if not channel.closed:
                    stop_server(channel, log)
                read_available(channel, log)
        finally:
            ssh.close()
            (logs / "server.txt").write_bytes(log)


@pytest.fixture(scope="function")
def client(server):
    host, port, logs = server
    command = ["iperf3", "-c", host, "-p", str(port), "-i", "1", "-t", "5", "-f", "m"]
    try:
        result = subprocess.run(
            command, capture_output=True, encoding="utf-8", errors="replace",
            env={**os.environ, "LC_ALL": "C"}, timeout=15,
        )
        output, error = result.stdout, result.stderr.strip()
        if result.returncode and not error:
            error = f"iperf3 завершився з кодом {result.returncode}"
    except OSError as exc:
        output, error = "", str(exc)
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or b"").decode("utf-8", errors="replace")
        error = "iperf3 не завершився за 15 секунд"

    (logs / "client-stdout.txt").write_text(output, encoding="utf-8")
    (logs / "client-stderr.txt").write_text(error, encoding="utf-8")
    return output, error
