#!/usr/bin/env python3
"""
NT531 — Lab 4 Scenario 4b (NS-3 Python bindings)

Topology (6 nodes):
                        n0 ──10Mb/20ms ─┐
                        n1 ──10Mb/20ms ─┤
                                        ├── n4 ──50Mb/10ms── n5
                        n2 ──10Mb/20ms ─┤
                        n3 ──100Mb/20ms─┘

Bottleneck n4→n5 upgraded from 5 Mbps / 20 ms to 50 Mbps / 10 ms (DropTail 10p).

Run:
    ./ns3 run "scratch/scenario4b.py"
"""

from ns import ns


def build():
    # ── Global defaults ──────────────────────────────────────────────
    ns.Config.SetDefault("ns3::TcpSocket::SegmentSize", ns.UintegerValue(1000))
    ns.Config.SetDefault(
        "ns3::TcpL4Protocol::SocketType",
        ns.TypeIdValue(ns.TypeId.LookupByName("ns3::TcpNewReno")),
    )

    # ── Nodes ────────────────────────────────────────────────────────
    nodes = ns.NodeContainer()
    nodes.Create(6)
    n0, n1, n2, n3, n4, n5 = (nodes.Get(i) for i in range(6))

    # ── Links ────────────────────────────────────────────────────────
    access10 = ns.PointToPointHelper()
    access10.SetDeviceAttribute("DataRate", ns.StringValue("10Mbps"))
    access10.SetChannelAttribute("Delay", ns.StringValue("20ms"))

    access100 = ns.PointToPointHelper()
    access100.SetDeviceAttribute("DataRate", ns.StringValue("100Mbps"))
    access100.SetChannelAttribute("Delay", ns.StringValue("20ms"))

    # Bottleneck n4 -> n5: 50 Mbps / 10 ms, DropTail (10 packets)
    bottleneck = ns.PointToPointHelper()
    bottleneck.SetDeviceAttribute("DataRate", ns.StringValue("50Mbps"))
    bottleneck.SetChannelAttribute("Delay", ns.StringValue("10ms"))
    bottleneck.SetQueue(
        "ns3::DropTailQueue",
        "MaxSize", ns.QueueSizeValue(ns.QueueSize("10p")),
    )

    d04 = access10.Install(n0, n4)
    d14 = access10.Install(n1, n4)
    d24 = access10.Install(n2, n4)
    d34 = access100.Install(n3, n4)
    d45 = bottleneck.Install(n4, n5)

    # ── Internet stack + addresses ───────────────────────────────────
    internet = ns.InternetStackHelper()
    internet.Install(nodes)

    addr = ns.Ipv4AddressHelper()
    addr.SetBase(ns.Ipv4Address("10.1.1.0"), ns.Ipv4Mask("255.255.255.0"))
    i04 = addr.Assign(d04)
    addr.SetBase(ns.Ipv4Address("10.1.2.0"), ns.Ipv4Mask("255.255.255.0"))
    i14 = addr.Assign(d14)
    addr.SetBase(ns.Ipv4Address("10.1.3.0"), ns.Ipv4Mask("255.255.255.0"))
    i24 = addr.Assign(d24)
    addr.SetBase(ns.Ipv4Address("10.1.4.0"), ns.Ipv4Mask("255.255.255.0"))
    i34 = addr.Assign(d34)
    addr.SetBase(ns.Ipv4Address("10.1.5.0"), ns.Ipv4Mask("255.255.255.0"))
    i45 = addr.Assign(d45)

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()
    n5_addr = i45.GetAddress(1)

    # ── TCP 1: BulkSend (FTP) from n0 to n5 ──────────────────────────
    tcp1_port = 21
    tcp1_sink = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        ns.InetSocketAddress(ns.Ipv4Address.GetAny(), tcp1_port).ConvertTo(),
    )
    tcp1_sink_app = tcp1_sink.Install(n5)
    tcp1_sink_app.Start(ns.Seconds(0.0))
    tcp1_sink_app.Stop(ns.Seconds(5.5))

    ftp1 = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        ns.InetSocketAddress(n5_addr, tcp1_port).ConvertTo(),
    )
    ftp1.SetAttribute("MaxBytes", ns.UintegerValue(0))
    ftp1.SetAttribute("SendSize", ns.UintegerValue(1000))
    ftp1_app = ftp1.Install(n0)
    ftp1_app.Start(ns.Seconds(0.1))
    ftp1_app.Stop(ns.Seconds(5.0))

    # ── TCP 2: BulkSend (FTP) from n1 to n5 ──────────────────────────
    tcp2_port = 22
    tcp2_sink = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        ns.InetSocketAddress(ns.Ipv4Address.GetAny(), tcp2_port).ConvertTo(),
    )
    tcp2_sink_app = tcp2_sink.Install(n5)
    tcp2_sink_app.Start(ns.Seconds(0.0))
    tcp2_sink_app.Stop(ns.Seconds(5.5))

    ftp2 = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        ns.InetSocketAddress(n5_addr, tcp2_port).ConvertTo(),
    )
    ftp2.SetAttribute("MaxBytes", ns.UintegerValue(0))
    ftp2.SetAttribute("SendSize", ns.UintegerValue(1000))
    ftp2_app = ftp2.Install(n1)
    ftp2_app.Start(ns.Seconds(1.0))
    ftp2_app.Stop(ns.Seconds(4.5))

    # ── UDP 1: OnOff (CBR) from n2 to n5 ─────────────────────────────
    udp1_port = 9
    udp1_sink = ns.PacketSinkHelper(
        "ns3::UdpSocketFactory",
        ns.InetSocketAddress(ns.Ipv4Address.GetAny(), udp1_port).ConvertTo(),
    )
    udp1_sink_app = udp1_sink.Install(n5)
    udp1_sink_app.Start(ns.Seconds(0.0))
    udp1_sink_app.Stop(ns.Seconds(5.5))

    cbr1 = ns.OnOffHelper(
        "ns3::UdpSocketFactory",
        ns.InetSocketAddress(n5_addr, udp1_port).ConvertTo(),
    )
    cbr1.SetAttribute("DataRate", ns.DataRateValue(ns.DataRate("1Mbps")))
    cbr1.SetAttribute("PacketSize", ns.UintegerValue(1000))
    cbr1.SetAttribute("OnTime", ns.StringValue("ns3::ConstantRandomVariable[Constant=1]"))
    cbr1.SetAttribute("OffTime", ns.StringValue("ns3::ConstantRandomVariable[Constant=0]"))
    cbr1_app = cbr1.Install(n2)
    cbr1_app.Start(ns.Seconds(1.0))
    cbr1_app.Stop(ns.Seconds(5.0))

    # ── UDP 2: OnOff (CBR) from n3 to n5 ─────────────────────────────
    udp2_port = 10
    udp2_sink = ns.PacketSinkHelper(
        "ns3::UdpSocketFactory",
        ns.InetSocketAddress(ns.Ipv4Address.GetAny(), udp2_port).ConvertTo(),
    )
    udp2_sink_app = udp2_sink.Install(n5)
    udp2_sink_app.Start(ns.Seconds(0.0))
    udp2_sink_app.Stop(ns.Seconds(5.5))

    cbr2 = ns.OnOffHelper(
        "ns3::UdpSocketFactory",
        ns.InetSocketAddress(n5_addr, udp2_port).ConvertTo(),
    )
    cbr2.SetAttribute("DataRate", ns.DataRateValue(ns.DataRate("1Mbps")))
    cbr2.SetAttribute("PacketSize", ns.UintegerValue(1000))
    cbr2.SetAttribute("OnTime", ns.StringValue("ns3::ConstantRandomVariable[Constant=1]"))
    cbr2.SetAttribute("OffTime", ns.StringValue("ns3::ConstantRandomVariable[Constant=0]"))
    cbr2_app = cbr2.Install(n3)
    cbr2_app.Start(ns.Seconds(0.2))
    cbr2_app.Stop(ns.Seconds(5.0))

    # ── Tracing: ASCII + PCAP ────────────────────────────────────────
    ascii_helper = ns.AsciiTraceHelper()
    tr_stream = ascii_helper.CreateFileStream("scenario4b.tr")
    access10.EnableAsciiAll(tr_stream)
    access10.EnablePcapAll("scenario4b")

    # ── FlowMonitor ──────────────────────────────────────────────────
    flowmon_helper = ns.FlowMonitorHelper()
    monitor = flowmon_helper.InstallAll()

    # ── Mobility / node layout ───────────────────────────────────────
    mobility = ns.MobilityHelper()
    positions = ns.CreateObject[ns.ListPositionAllocator]()
    positions.Add(ns.Vector(20.0, 10.0, 0.0))
    positions.Add(ns.Vector(20.0, 35.0, 0.0))
    positions.Add(ns.Vector(20.0, 60.0, 0.0))
    positions.Add(ns.Vector(20.0, 85.0, 0.0))
    positions.Add(ns.Vector(50.0, 47.0, 0.0))
    positions.Add(ns.Vector(80.0, 47.0, 0.0))
    mobility.SetPositionAllocator(positions)
    mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel")
    mobility.Install(nodes)

    # ── NetAnim ──────────────────────────────────────────────────────
    anim = ns.AnimationInterface("scenario4b-netanim.xml")

    # ── Run ──────────────────────────────────────────────────────────
    ns.Simulator.Stop(ns.Seconds(5.5))
    ns.Simulator.Run()

    monitor.SerializeToXmlFile("scenario4b-flowmon.xml", True, True)

    ns.Simulator.Destroy()
    print("[scenario4b] Done. Files:")
    print("  scenario4b.tr, scenario4b-*.pcap, "
          "scenario4b-flowmon.xml, scenario4b-netanim.xml")


if __name__ == "__main__":
    build()
