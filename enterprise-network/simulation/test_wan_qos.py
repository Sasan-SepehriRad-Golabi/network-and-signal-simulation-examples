import unittest
from wan_qos import Packet, metrics, simulate, traffic


class WanTests(unittest.TestCase):
    def test_priority_and_non_preemption(self):
        # 8000 bits/s means 1000 bytes takes one second.
        trace = [Packet(0, "data", 0, 1000),
                 Packet(0.1, "data", 1, 1000),
                 Packet(0.2, "voice", 0, 100)]
        fifo, _ = simulate(trace, rate_bps=8000, buffer_packets=10,
                           policy="fifo", propagation_s=0)
        prio, _ = simulate(trace, rate_bps=8000, buffer_packets=10,
                           policy="priority", propagation_s=0)
        self.assertEqual([x.packet.kind for x in fifo], ["data", "data", "voice"])
        self.assertEqual([x.packet.kind for x in prio], ["data", "voice", "data"])
        self.assertAlmostEqual(prio[0].departure_s, 1)
        self.assertAlmostEqual(prio[1].departure_s, 1.1)

    def test_finite_buffer_conservation(self):
        trace = [Packet(0, "data", i, 1000) for i in range(4)]
        for policy in ("fifo", "priority"):
            received, dropped = simulate(trace, rate_bps=8000,
                                         buffer_packets=1, policy=policy)
            self.assertEqual(len(received), 2)
            self.assertEqual(len(dropped), 2)
            self.assertEqual(metrics(trace, received, dropped, "data")["loss_percent"], 50)

    def test_seed_and_packet_conservation(self):
        trace = traffic(10, 42)
        self.assertEqual(trace, traffic(10, 42))
        for policy in ("fifo", "priority"):
            received, dropped = simulate(trace, rate_bps=2e6,
                                         buffer_packets=100, policy=policy)
            self.assertEqual(len(received) + len(dropped), len(trace))
            self.assertTrue(all(d.departure_s >= d.packet.arrival_s for d in received))

    def test_zero_buffer_and_empty_trace(self):
        received, dropped = simulate([], rate_bps=8000,
                                     buffer_packets=0, policy="fifo")
        self.assertEqual((received, dropped), ([], []))
        trace = [Packet(0, "data", 0, 1000), Packet(0.1, "voice", 0, 100)]
        received, dropped = simulate(trace, rate_bps=8000,
                                     buffer_packets=0, policy="priority")
        self.assertEqual(len(received), 1)
        self.assertEqual(len(dropped), 1)


if __name__ == "__main__":
    unittest.main()
