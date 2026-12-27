"""Reproducible, single-direction WAN queue simulation (Python standard library).

A non-preemptive work-conserving output link serves a periodic voice stream
and a bursty data stream. Compare FIFO and strict priority on the same trace.
This is an abstract queueing model, not an IOS/Packet Tracer emulation.
"""
from __future__ import annotations

import argparse
import csv
from collections import deque
from dataclasses import dataclass
from math import ceil
from pathlib import Path
import random
from statistics import mean


@dataclass(frozen=True)
class Packet:
    arrival_s: float
    kind: str
    sequence: int
    wire_bytes: int


@dataclass(frozen=True)
class Delivery:
    packet: Packet
    departure_s: float


def traffic(duration_s: float, seed: int) -> list[Packet]:
    """Voice: 200 wire bytes every 20 ms; data: 1200 bytes, Poisson arrivals.
    Data offered rate changes with phase: 1.2, 3.2, then 1.2 Mbps.
    """
    if duration_s <= 0:
        raise ValueError("duration must be positive")
    rng = random.Random(seed)
    trace = [
        Packet(i * 0.02, "voice", i, 200)
        for i in range(ceil(duration_s / 0.02))
        if i * 0.02 < duration_s
    ]
    n = 0
    for start, stop, rate in (
        (0.0, 0.3 * duration_s, 1_200_000),
        (0.3 * duration_s, 0.7 * duration_s, 3_200_000),
        (0.7 * duration_s, duration_s, 1_200_000),
    ):
        t = start
        while True:
            t += rng.expovariate(rate / (1200 * 8))
            if t >= stop:
                break
            trace.append(Packet(t, "data", n, 1200))
            n += 1
    return sorted(trace, key=lambda packet: packet.arrival_s)


def simulate(
    trace: list[Packet], *, rate_bps: float, buffer_packets: int,
    policy: str, propagation_s: float = 0.005
) -> tuple[list[Delivery], list[Packet]]:
    """Event-driven finite queue; departures precede equal-time arrivals.

    Buffer size counts waiting packets (not packet in service). Tail drop
    is shared across traffic classes; a priority packet cannot evict data.
    Transmission time = wire bits / link rate. The propagation time is
    added only to receiver arrival time; it does not occupy the transmitter.
    """
    if rate_bps <= 0 or buffer_packets < 0 or propagation_s < 0:
        raise ValueError("invalid link or queue parameters")
    if policy not in ("fifo", "priority"):
        raise ValueError("policy must be fifo or priority")
    if any(p.kind not in ("voice", "data") or p.wire_bytes <= 0 or
           p.arrival_s < 0 for p in trace):
        raise ValueError("invalid packet")
    ordered = sorted(trace, key=lambda p: p.arrival_s)
    waiting = deque()
    high = deque()
    low = deque()
    busy: Packet | None = None
    completion = float("inf")
    delivered: list[Delivery] = []
    dropped: list[Packet] = []
    i = 0

    def start(p: Packet, t: float) -> None:
        nonlocal busy, completion
        busy = p
        completion = t + p.wire_bytes * 8 / rate_bps

    def next_waiting() -> Packet | None:
        if policy == "fifo":
            return waiting.popleft() if waiting else None
        if high:
            return high.popleft()
        return low.popleft() if low else None

    while i < len(ordered) or busy is not None:
        arrival = ordered[i].arrival_s if i < len(ordered) else float("inf")
        if busy is not None and completion <= arrival:
            t = completion
            delivered.append(Delivery(busy, t + propagation_s))
            busy = None
            completion = float("inf")
            candidate = next_waiting()
            if candidate is not None:
                start(candidate, t)
        else:
            p = ordered[i]
            i += 1
            if busy is None:
                start(p, p.arrival_s)
            elif (len(waiting) + len(high) + len(low)) >= buffer_packets:
                dropped.append(p)
            elif policy == "fifo":
                waiting.append(p)
            else:
                (high if p.kind == "voice" else low).append(p)
    return delivered, dropped


def metrics(trace: list[Packet], delivered: list[Delivery],
            dropped: list[Packet], kind: str) -> dict:
    sent = sum(p.kind == kind for p in trace)
    received = [d for d in delivered if d.packet.kind == kind]
    lost = sum(p.kind == kind for p in dropped)
    delays = [(d.departure_s - d.packet.arrival_s) * 1000 for d in received]
    # Absolute successive one-way delay difference, consecutive sequence IDs.
    ordered = sorted(received, key=lambda d: d.packet.sequence)
    jitter = [
        abs((b.departure_s - b.packet.arrival_s) -
            (a.departure_s - a.packet.arrival_s)) * 1000
        for a, b in zip(ordered, ordered[1:])
        if b.packet.sequence == a.packet.sequence + 1
    ]
    return {
        "traffic": kind, "sent": sent, "delivered": len(received), "dropped": lost,
        "loss_percent": round(100 * lost / sent, 3) if sent else None,
        "mean_delay_ms": round(mean(delays), 3) if delays else None,
        "p95_delay_ms": round(sorted(delays)[ceil(0.95 * len(delays)) - 1], 3)
        if delays else None,
        "mean_abs_delay_variation_ms": round(mean(jitter), 3) if jitter else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--rate-mbps", type=float, default=2.0)
    parser.add_argument("--buffer-packets", type=int, default=100)
    parser.add_argument("--output", type=Path, default=Path("results/wan_qos.csv"))
    args = parser.parse_args()
    trace = traffic(args.duration, args.seed)
    rows = []
    for policy in ("fifo", "priority"):
        delivered, dropped = simulate(
            trace, rate_bps=args.rate_mbps * 1e6,
            buffer_packets=args.buffer_packets, policy=policy
        )
        for kind in ("voice", "data"):
            rows.append({"policy": policy, **metrics(trace, delivered, dropped, kind)})
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(row)
    print(f"CSV written to {args.output}")


if __name__ == "__main__":
    main()
