# Multi-site enterprise network and WAN QoS laboratory

A reproducible, illustrative networking laboratory inspired by multi-site industrial communications. Two hypothetical refinery sites are connected over a routed WAN. The lab combines Cisco-style enterprise configuration templates with a runnable Python WAN queueing experiment.

All names, addressing, ASNs and examples are synthetic lab design choices. This is not a reconstruction of a confidential operational network.

## Topology

![Proposed multi-site network](docs/topology.png)

- **Site 10:** multilayer switches, six user/voice VLANs, central data DHCP server, centralized CME call control and voice DHCP.
- **Site 9:** internal router, access switch and a remote IP phone.
- **WAN:** OSPF inside each site; eBGP between private AS 65010 and AS 65009. Local prefixes are originated explicitly into BGP and BGP-learned routes are redistributed into each internal OSPF domain.
- **Access redundancy:** independent switches SW4 and SW5 with an alternate Ethernet trunk and Rapid PVST+. The single WAN link and single multilayer distribution switch are not redundant.
- **Voice:** three Cisco IP phones across three routed voice subnets; DHCP relay, Option 150 and central call control. The smartphone is a Wi-Fi data client in the baseline; a SIP-capable client/service is an extension, not a validated feature.

## Files

| Path | Purpose |
| --- | --- |
| [docs/topology.png](docs/topology.png) | Logical network diagram |
| [docs/addressing.md](docs/addressing.md) | Addressing and exact port map, implementation steps and validation plan |
| [configs/](configs/) | Per-device Cisco IOS-style baseline configuration templates |
| [configs/optional-wan-qos.txt](configs/optional-wan-qos.txt) | Optional IOS WAN policy example; model-dependent |
| [simulation/wan_qos.py](simulation/wan_qos.py) | Runnable discrete-event WAN queue simulation |
| [simulation/test_wan_qos.py](simulation/test_wan_qos.py) | Four automated unit tests |
| [results/wan_qos.csv](results/wan_qos.csv) | Reproducible sample run |

## Build the network

Follow the [addressing and build guide](docs/addressing.md). Configure the LAN, then the OSPF and eBGP peers, then DHCP/voice services, and verify reachability before enabling QoS.

This baseline uses explicit BGP network statements and small-lab BGP-to-OSPF redistribution. Production networks require controlled prefix filtering, appropriate security measures and a more complete redundancy design.

## Run the simulation

Python 3.10+; no third-party packages are needed. From the `enterprise-network` directory:

```bash
python simulation/wan_qos.py
python -m unittest discover -s simulation -v
```

The simulator represents one direction of a contested 2 Mbps WAN output link with a shared tail-drop buffer of 100 waiting packets. It compares FIFO and idealized non-preemptive strict priority (voice before data). The same seeded traffic trace is used for both policies.

- Voice: 200 wire bytes every 20 ms (80 kbps offered).
- Data: 1200 wire bytes, Poisson arrivals at phase-dependent offered rates of 1.2, 3.2 and 1.2 Mbps over a 10 s run.
- Fixed propagation delay: 5 ms.
- Service time = packet wire bits / link rate. One-way delay includes queueing, serialization and propagation. Reported loss is dropped packets divided by generated packets. The delay variation metric is the mean absolute difference in one-way delay for consecutively delivered sequence numbers in a traffic class; it is not the RTP RFC 3550 estimator.
- The queue is drained after the arrival interval, so all generated packets are either delivered or dropped. Statistics condition delay on delivery.

### Example output (seed 42)

| Traffic | Policy | Mean delay (ms) | P95 delay (ms) | Loss (%) |
| --- | --- | ---: | ---: | ---: |
| Voice | FIFO | 160.165 | 428.923 | 9.4 |
| Voice | Strict priority | 8.753 | 10.523 | 3.6 |
| Data | FIFO | 233.696 | 433.476 | 21.624 |
| Data | Strict priority | 274.712 | 507.435 | 21.233 |

Under the chosen synthetic workload, voice priority reduces voice delay at the cost of increased data delay. Shared tail drop can still discard voice traffic. These are simulation outcomes for one seed and parameter set, not performance measurements of a refinery network. The simulator does not emulate IOS low-latency queueing, BGP/OSPF convergence, SIP/SCCP, wireless or codec behavior. It isolates the output queueing mechanism to permit controlled comparisons.

Try changing the offered capacity and buffer:

```bash
python simulation/wan_qos.py --rate-mbps 1.5 --buffer-packets 50 --seed 7 --output results/custom.csv
```

## Validation status

- Python simulation executed successfully and all four unit tests passed.
- Cisco configurations and topology are proposed and have not been executed in Packet Tracer or on physical hardware. Some device-model and IOS features may require adaptation.
- No Packet Tracer `.pkt` file or fabricated device logs are included.
- Configuration and simulation examples were prepared with AI-assisted drafting as a portfolio laboratory; review, adapt and extend them before representing them as personal implementation work.
