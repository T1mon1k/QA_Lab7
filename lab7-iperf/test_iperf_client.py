import re

from iperf_client import SERVER_IP, client, parser


def test_tcp_connection():
	output, error = client(SERVER_IP)
	assert not error, error

	intervals = parser(output)
	assert intervals, "У виводі немає TCP-інтервалів"
	assert any(row["Bitrate"] > 0 for row in intervals), ("Швидкість у всіх інтервалах дорівнює нулю")

def test_udp_transfer():
	output, error = client(SERVER_IP, udp=True)
	assert not error, error

	receiver = next((line for line in output.splitlines() if line.rstrip().endswith("receiver")), "",)
	stats = re.search(r"(\d+)\s*/\s*(\d+)\s+\(", receiver)
	assert stats, "У підсумку UDP-приймача немає лічильника датаграм"

	lost, total = map(int, stats.groups())
	assert total > lost, f"Сервер не отримав жодної датаграми: {lost}/{total} втрачено"
