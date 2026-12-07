#!/usr/bin/env python3
"""
NT531 — Lab 3 Scenario 2 (NS-3 Python bindings)

Topology:
    n0 ──5Mb/15ms── n2 ──1.2Mb/10ms── n3
                    │
    n1 ──5Mb/15ms──┘

Flows:
    TCP (BulkSend / FTP)   : n0 → n3, start 1.0s, stop 4.0s
    UDP (OnOff  / CBR 1Mb) : n1 → n3, start 0.1s, stop 4.5s

Queue on bottleneck link n2→n3 : DropTail, 10 packets.

Run (place this file in ns-3's scratch/ folder, or pass full path):
    ./ns3 run "scratch/scenario2"

Outputs (written to the current ns-3 working dir):
    scenario2.tr            — ASCII trace (all P2P devices)
    scenario2-0-0.pcap ...  — per-device pcap
    scenario2-flowmon.xml   — FlowMonitor statistics
    scenario2-netanim.xml   — NetAnim animation input
"""

from ns import ns


def build():
    # ── Global defaults ──────────────────────────────────────────────
    # TCP segment size ≈ 1000 B (to mirror NS-2 "tcp packet size = 1000").
    ns.Config.SetDefault("ns3::TcpSocket::SegmentSize", ns.UintegerValue(1000))

    # ── Nodes ────────────────────────────────────────────────────────
    nodes = ns.NodeContainer()
    nodes.Create(4)
    n0, n1, n2, n3 = (nodes.Get(i) for i in range(4))

    # ── Links ────────────────────────────────────────────────────────
    access = ns.PointToPointHelper()
    access.SetDeviceAttribute("DataRate", ns.StringValue("5Mbps"))
    access.SetChannelAttribute("Delay", ns.StringValue("15ms"))

    bottleneck = ns.PointToPointHelper()
    bottleneck.SetDeviceAttribute("DataRate", ns.StringValue("1.2Mbps"))
    bottleneck.SetChannelAttribute("Delay", ns.StringValue("10ms"))
    bottleneck.SetQueue(
        "ns3::DropTailQueue",
        "MaxSize", ns.QueueSizeValue(ns.QueueSize("10p")),
    )

    d02 = access.Install(n0, n2)
    d12 = access.Install(n1, n2)
    d23 = bottleneck.Install(n2, n3)

    # ── Internet stack + addresses ───────────────────────────────────
    internet = ns.InternetStackHelper()
    internet.Install(nodes)

    addr = ns.Ipv4AddressHelper()
    addr.SetBase(ns.Ipv4Address("10.1.1.0"), ns.Ipv4Mask("255.255.255.0"))
    i02 = addr.Assign(d02)
    addr.SetBase(ns.Ipv4Address("10.1.2.0"), ns.Ipv4Mask("255.255.255.0"))
    i12 = addr.Assign(d12)
    addr.SetBase(ns.Ipv4Address("10.1.3.0"), ns.Ipv4Mask("255.255.255.0"))
    i23 = addr.Assign(d23)

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()

    # n3's interface on the n2-n3 link is index 1 of i23
    n3_addr = i23.GetAddress(1)

    # ── TCP: BulkSend (FTP-like) from n0 to n3 ───────────────────────
    tcp_port = 21
    tcp_sink = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        ns.InetSocketAddress(ns.Ipv4Address.GetAny(), tcp_port).ConvertTo(),
    )
    tcp_sink_app = tcp_sink.Install(n3)
    tcp_sink_app.Start(ns.Seconds(0.0))
    tcp_sink_app.Stop(ns.Seconds(5.0))

    ftp = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        ns.InetSocketAddress(n3_addr, tcp_port).ConvertTo(),
    )
    ftp.SetAttribute("MaxBytes", ns.UintegerValue(0))        # unlimited
    ftp.SetAttribute("SendSize", ns.UintegerValue(1000))
    ftp_app = ftp.Install(n0)
    ftp_app.Start(ns.Seconds(1.0))
    ftp_app.Stop(ns.Seconds(4.0))

    # ── UDP: OnOff (CBR) from n1 to n3 ───────────────────────────────
    udp_port = 9
    udp_sink = ns.PacketSinkHelper(
        "ns3::UdpSocketFactory",
        ns.InetSocketAddress(ns.Ipv4Address.GetAny(), udp_port).ConvertTo(),
    )
    udp_sink_app = udp_sink.Install(n3)
    udp_sink_app.Start(ns.Seconds(0.0))
    udp_sink_app.Stop(ns.Seconds(5.0))

    cbr = ns.OnOffHelper(
        "ns3::UdpSocketFactory",
        ns.InetSocketAddress(n3_addr, udp_port).ConvertTo(),
    )
    cbr.SetAttribute("DataRate", ns.DataRateValue(ns.DataRate("1Mbps")))
    cbr.SetAttribute("PacketSize", ns.UintegerValue(1000))
    cbr.SetAttribute("OnTime",
        ns.StringValue("ns3::ConstantRandomVariable[Constant=1]"))
    cbr.SetAttribute("OffTime",
        ns.StringValue("ns3::ConstantRandomVariable[Constant=0]"))
    cbr_app = cbr.Install(n1)
    cbr_app.Start(ns.Seconds(0.1))
    cbr_app.Stop(ns.Seconds(4.5))

    # ── Tracing: ASCII + PCAP ────────────────────────────────────────
    ascii_helper = ns.AsciiTraceHelper()
    tr_stream = ascii_helper.CreateFileStream("scenario2.tr")
    access.EnableAsciiAll(tr_stream)
    access.EnablePcapAll("scenario2")

    # ── FlowMonitor ──────────────────────────────────────────────────
    flowmon_helper = ns.FlowMonitorHelper()
    monitor = flowmon_helper.InstallAll()

    # ── Mobility / node layout ───────────────────────────────────────
    mobility = ns.MobilityHelper()
    positions = ns.CreateObject[ns.ListPositionAllocator]()
    positions.Add(ns.Vector(20.0, 20.0, 0.0))
    positions.Add(ns.Vector(20.0, 60.0, 0.0))
    positions.Add(ns.Vector(50.0, 40.0, 0.0))
    positions.Add(ns.Vector(80.0, 40.0, 0.0))
    mobility.SetPositionAllocator(positions)
    mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel")
    mobility.Install(nodes)

    # ── NetAnim ──────────────────────────────────────────────────────
    anim = ns.AnimationInterface("scenario2-netanim.xml")

    # ── Run ──────────────────────────────────────────────────────────
    ns.Simulator.Stop(ns.Seconds(5.0))
    ns.Simulator.Run()

    monitor.SerializeToXmlFile("scenario2-flowmon.xml", True, True)

    ns.Simulator.Destroy()
    print("[scenario2] Done. Files:")
    print("  scenario2.tr, scenario2-*.pcap, "
          "scenario2-flowmon.xml, scenario2-netanim.xml")


if __name__ == "__main__":
    build()
