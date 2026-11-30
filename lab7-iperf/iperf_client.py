import re
import subprocess

SERVER_IP = "127.0.0.1"

INTERVAL_PATTERN = re.compile(
	r"^\s*\[\s*\d+\]\s+"
	r"(?P<interval>\d+\.\d+-\d+\.\d+)\s+sec\s+"
	r"(?P<transfer>\d+(?:\.\d+)?)\s+(?P<transfer_unit>[KMG]?Bytes)\s+"
	r"(?P<bitrate>\d+(?:\.\d+)?)\s+Mbits/sec\s+"
	r"(?P<retr>\d+)\s+"
	r"(?P<cwnd>\d+(?:\.\d+)?)\s+(?P<cwnd_unit>[KMG]?Bytes)\s*$"
)

BYTES_PER_UNIT = {
	"Bytes": 1,
	"KBytes": 1024,
	"MBytes": 1024**2,
	"GBytes": 1024**3,
}


def client(server_ip, udp=False):
	command = ["iperf3", "-c", server_ip, "-i", "1", "-t", "5", "-f", "m"]
	if udp:
		command.extend(["-u", "-b", "10M"])

	try:
		result = subprocess.run(command, capture_output=True, text=True, timeout=15)
	except FileNotFoundError:
		return "", "Команду iperf3 не знайдено."
	except subprocess.TimeoutExpired:
		return "", "Клієнт iperf3 не завершився за 15 секунд."

	error = result.stderr.strip()

	if result.returncode != 0 and not error:
		error = f"iperf3 завершився з кодом {result.returncode}."
	return result.stdout, error


def parser(output):
	intervals = []

	for line in output.splitlines():
		match = INTERVAL_PATTERN.fullmatch(line)
		if match is None:
			continue

		transfer_bytes = float(match["transfer"]) * BYTES_PER_UNIT[match["transfer_unit"]]
		cwnd_bytes = float(match["cwnd"]) * BYTES_PER_UNIT[match["cwnd_unit"]]

		intervals.append({
			"Interval": match["interval"],
			"Transfer": transfer_bytes / BYTES_PER_UNIT["MBytes"],
			"Bitrate": float(match["bitrate"]),
			"Retr": int(match["retr"]),
			"Cwnd": cwnd_bytes / BYTES_PER_UNIT["KBytes"],
		})

	return intervals


if __name__ == "__main__":
	output, error = client(SERVER_IP)
	if error:
		raise SystemExit(error)

	intervals = parser(output)
	if not intervals:
        	raise SystemExit("У виводі iperf3 не знайдено TCP-інтервалів.")

	print(f"Розпізнано інтервалів: {len(intervals)}")
	for interval in intervals:
		if interval["Transfer"] > 2 and interval["Bitrate"] > 20:
			print(interval)
