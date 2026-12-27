# Addressing and build order

All addresses and AS numbers are synthetic lab values. Use fresh devices.
The port assignments below are illustrative and can be adapted to a device's available interfaces.

## Routed links

| Link | Device / interface A | Address A | Device / interface B | Address B | Subnet |
|---|---|---|---|---|---|
| R10 LAN transit | R10-EDGE Gi0/0 | 10.0.1.1 | MLS1 Gi0/2 | 10.0.1.2 | 10.0.1.0/30 |
| R10 distribution | MLS1 Gi0/1 | 10.0.0.1 | MLS2 Gi0/1 | 10.0.0.2 | 10.0.0.0/30 |
| CME service | MLS2 Gi0/2 | 10.0.0.9 | CME-R10 Fa0/0 | 10.0.0.10 | 10.0.0.8/30 |
| Inter-site WAN | R10-EDGE Gi0/1 | 172.16.0.1 | R9-EDGE Gi0/1 | 172.16.0.2 | 172.16.0.0/30 |
| R9 LAN transit | R9-EDGE Gi0/0 | 10.9.0.1 | R9-CORE Gi0/0 | 10.9.0.2 | 10.9.0.0/30 |

## VLANs

| Site | VLAN | Subnet | Gateway | DHCP |
|---|---:|---|---|---|
| R10 | 10 | 192.168.10.0/24 | 192.168.10.1 | Server (192.168.10.10) |
| R10 | 20 | 192.168.20.0/24 | 192.168.20.1 | Server via relay |
| R10 | 30 | 192.168.30.0/24 | 192.168.30.1 | Server via relay |
| R10 | 50 | 192.168.50.0/24 | 192.168.50.1 | Server via relay |
| R10 | 60 | 192.168.60.0/24 | 192.168.60.1 | CME via relay |
| R10 | 70 | 192.168.70.0/24 | 192.168.70.1 | CME via relay |
| R9 | 60 | 10.9.60.0/24 | 10.9.60.1 | CME via relay |

VLAN 60 is locally significant at each site and is **not** stretched across the routed WAN. VLAN 999 on SW6 is an isolated untagged access VLAN with no gateway; the phone uses tagged voice VLAN 60.

## Layer 2 cabling

| A | B | Purpose |
|---|---|---|
| MLS1 Fa0/1 | SW1 Fa0/24 | VLAN 10 |
| MLS1 Fa0/2 | SW2 Fa0/24 | VLAN 10 |
| SW1 Fa0/1 | DHCP server | VLAN 10 |
| SW2 Fa0/1, Fa0/2 | Laptops 1, 2 | VLAN 10 |
| MLS2 Fa0/1 | SW3 Fa0/24 | Trunk 20,30,70 |
| SW3 Fa0/1 | Wireless AP/bridge | VLAN 20 |
| SW3 Fa0/2 | Laptop 3 | VLAN 30 |
| SW3 Fa0/3 | Phone 2 | Voice VLAN 70, data VLAN 30 |
| MLS2 Fa0/2 | SW4 Fa0/24 | Trunk 50,60 |
| MLS2 Fa0/3 | SW5 Fa0/24 | Trunk 50,60 |
| SW4 Fa0/23 | SW5 Fa0/23 | Alternate trunk 50,60 |
| SW4 Fa0/1 | Phone 1 | Voice VLAN 60, data VLAN 50 |
| SW5 Fa0/1 | PC-Test | Data VLAN 50 |
| R9-CORE Gi0/1 | SW6 Fa0/24 | Trunk VLAN 60 |
| SW6 Fa0/1 | Phone 3 | Voice VLAN 60 |

## Build steps

1. Place Cisco 3560 L3 switches MLS1 and MLS2, 2960 access switches SW1–SW6, two 2911 WAN edge routers, one 2911 R9-CORE router and one 2811 CME router. Connect the ports above. Supply IP-phone external power if the selected access-switch model lacks PoE.
2. Apply each baseline device configuration from global configuration mode (`enable`, `configure terminal`). Use fresh configurations. Interface names and feature support vary by IOS/PT version. If a trunk encapsulation command is unavailable on an already dot1q-only port, omit that specific command.
3. Set the server's IP to 192.168.10.10/24 with gateway 192.168.10.1. Enable DHCP under Services > DHCP. Create one pool per data VLAN (10, 20, 30, 50), start address .21, gateway .1, maximum users at most 234, mask 255.255.255.0. Configure clients for DHCP.
4. Configure the WLAN device as bridge/access point (no secondary DHCP server/NAT); attach smartphone via Wi-Fi in VLAN 20. A compatible SIP client and additional SIP registration configuration are needed for actual mobile call functionality; Packet Tracer's smartphone is only a data client in the baseline.
5. Connect phones sequentially to assign 1001, 1002, 9001 using CME auto-assign; confirm registered extension numbers and use explicit MAC associations if needed. The SCCP CME feature subset varies by simulator/IOS.
6. Verify each local OSPF domain and eBGP session. The BGP `network` statements advertise only exact locally reachable site prefixes. The border routers redistribute BGP into OSPF for this small two-peer lab; use prefix filters and route maps before using any such design beyond the controlled lab.
7. Test a call and routed ping once reachability and phone registration work. The WAN QoS example is optional and target IOS dependent. Ensure edge trust/marking is correct before prioritizing EF; do not assume phone markings without verification.

## Verification (expected, not captured)

- `show ip ospf neighbor`, `show ip route ospf` on routed switches/routers.
- `show ip bgp summary`, `show ip bgp`, `show ip route bgp` on edge routers: R10 should receive 10.9.60.0/24; R9 should receive seven local R10 prefixes when all relevant networks are up.
- `show ip route 10.9.60.0` on MLS1/MLS2, `show ip route 10.0.0.8` on R9-CORE.
- `show ip dhcp binding` on the CME; `show ephone registered` where supported.
- `show spanning-tree vlan 60` on SW4/SW5; disconnect the active redundant access uplink and verify the alternative path becomes forwarding.
- On both WAN border peers, shut/unshut the WAN link to observe route withdrawal and reconvergence. A single WAN link does not provide WAN failover. Do not claim redundancy across sites.

These are proposed commands and test procedures, not measured Packet Tracer results.
