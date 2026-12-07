#!/usr/bin/env python3
"""
NT531 — Lab 4 Scenario 4c (Queue Discipline Comparison: DropTail, FQ, SFQ, RED)

Usage:
    ./ns3 run "scratch/scenario4c.py -- --queue=DropTail"
    ./ns3 run "scratch/scenario4c.py -- --queue=FQ"
    ./ns3 run "scratch/scenario4c.py -- --queue=SFQ"
    ./ns3 run "scratch/scenario4c.py -- --queue=RED"

Mapping NS-2 -> NS-3:
    DropTail : device DropTailQueue 10p (default qdisc uninstalled on d45)
    FQ       : ns3::FqCoDelQueueDisc
    SFQ      : ns3::FqPieQueueDisc (NS-3 mainline approximation of SFQ)
    RED      : ns3::RedQueueDisc
"""

import argparse
from ns import ns

QUEUE_MAP = {
    "DropTail": None,
    "FQ": "ns3::FqCoDelQueueDisc",
    "SFQ": "ns3::FqPieQueueDisc",
    "RED": "ns3::RedQueueDisc",
}


def build(queue_name="DropTail"):
    if queue_name not in QUEUE_MAP:
        raise ValueError(f"Unsupported --queue={queue_name}. Choose from {list(QUEUE_MAP)}")

    prefix = f"scenario4c-{queue_name}"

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

    bottleneck = ns.PointToPointHelper()
    bottleneck.SetDeviceAttribute("DataRate", ns.StringValue("5Mbps"))
    bottleneck.SetChannelAttribute("Delay", ns.StringValue("20ms"))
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

    # ── Queue discipline on bottleneck d45 ───────────────────────────
    # Uninstall AFTER addr.Assign(d45) because Ipv4AddressHelper::Assign
    # installs the default FqCoDelQueueDisc if none is attached yet.
    tch_clear = ns.TrafficControlHelper()
    tch_clear.Uninstall(d45)

    qdisc_type = QUEUE_MAP[queue_name]
    if qdisc_type is not None:
        tch = ns.TrafficControlHelper()
        tch.SetRootQueueDisc(qdisc_type)
        tch.Install(d45)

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
    tr_stream = ascii_helper.CreateFileStream(f"{prefix}.tr")
    access10.EnableAsciiAll(tr_stream)
    access10.EnablePcapAll(prefix)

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
    anim = ns.AnimationInterface(f"{prefix}-netanim.xml")

    # ── Run ──────────────────────────────────────────────────────────
    ns.Simulator.Stop(ns.Seconds(5.5))
    ns.Simulator.Run()

    monitor.SerializeToXmlFile(f"{prefix}-flowmon.xml", True, True)

    ns.Simulator.Destroy()
    print(f"[{prefix}] Done (qdisc={qdisc_type or 'DropTail 10p device queue'}). Files:")
    print(f"  {prefix}.tr, {prefix}-*.pcap, {prefix}-flowmon.xml, {prefix}-netanim.xml")


def main():
    ap = argparse.ArgumentParser(description="Lab 4 Scenario 4c — Queue discipline comparison")
    ap.add_argument(
        "--queue",
        choices=list(QUEUE_MAP.keys()),
        default="DropTail",
        help="Queue discipline on bottleneck d45 (default: DropTail)",
    )
    args = ap.parse_args()
    build(args.queue)


if __name__ == "__main__":
    main()
