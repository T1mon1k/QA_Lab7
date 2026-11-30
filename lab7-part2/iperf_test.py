from parser import parse_intervals


class TestSuite:
    def test_iperf3_client_connection(self, client, request):
        output, error = client
        assert not error, error

        intervals = parse_intervals(output)
        assert intervals, "У виводі немає інтервалів TCP"
        min_transfer = request.config.getoption("--min-transfer")
        min_bitrate = request.config.getoption("--min-bitrate")

        for row in intervals:
            interval = row["Interval"]
            transfer = row["Transfer"]
            bitrate = row["Bitrate"]
            print(f"{interval} с: {transfer:.3f} MBytes, {bitrate:.3f} Mbit/s")
            assert transfer > min_transfer, (
                f"{interval} с: Transfer {transfer:.3f} MBytes, поріг > {min_transfer:g} MBytes"
            )
            assert bitrate > min_bitrate, (
                f"{interval} с: Bitrate {bitrate:.3f} Mbit/s, поріг > {min_bitrate:g} Mbit/s"
            )
