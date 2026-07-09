from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ether_types

class Firewall(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(Firewall, self).__init__(*args, **kwargs)
        self.mac_to_port = {}

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)
        self.install_firewall_rules(datapath)
        self.logger.info("Switch s%s conectado e firewall ativo", datapath.id)

    def add_flow(self, datapath, priority, match, actions):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        if actions:
            inst = [parser.OFPInstructionActions(
                ofproto.OFPIT_APPLY_ACTIONS, actions)]
        else:
            inst = []  # lista vazia = DROP
        mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                match=match, instructions=inst)
        datapath.send_msg(mod)

    def install_firewall_rules(self, datapath):
        parser = datapath.ofproto_parser

        # --- Regra 1a: bloquear h1 -> h4 (IPv4) ---
        match = parser.OFPMatch(
            eth_type=0x0800,
            ipv4_src='10.0.0.1',
            ipv4_dst='10.0.0.4')
        self.add_flow(datapath, 100, match, [])

        # --- Regra 1b: bloquear h4 -> h1 (IPv4) ---
        match = parser.OFPMatch(
            eth_type=0x0800,
            ipv4_src='10.0.0.4',
            ipv4_dst='10.0.0.1')
        self.add_flow(datapath, 100, match, [])

        # --- Regra 1c: bloquear ARP h1 -> h4 ---
        match = parser.OFPMatch(
            eth_type=0x0806,
            eth_src='00:00:00:00:00:01',
            eth_dst='00:00:00:00:00:04')
        self.add_flow(datapath, 100, match, [])

        # --- Regra 1d: bloquear ARP h4 -> h1 ---
        match = parser.OFPMatch(
            eth_type=0x0806,
            eth_src='00:00:00:00:00:04',
            eth_dst='00:00:00:00:00:01')
        self.add_flow(datapath, 100, match, [])

        # --- Regra 2: bloquear SSH (TCP/22) para h3 ---
        match = parser.OFPMatch(
            eth_type=0x0800,
            ip_proto=6,
            ipv4_dst='10.0.0.3',
            tcp_dst=22)
        self.add_flow(datapath, 100, match, [])

        self.logger.info("Regras de firewall instaladas:")
        self.logger.info("  - h1 <-> h4: BLOQUEADO (IPv4 + ARP)")
        self.logger.info("  - SSH para h3 (TCP/22): BLOQUEADO")

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)

        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        dpid = datapath.id
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][eth.src] = in_port

        if eth.dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][eth.dst]
        else:
            out_port = ofproto.OFPP_FLOOD

        actions = [parser.OFPActionOutput(out_port)]

        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port,
                                    eth_src=eth.src,
                                    eth_dst=eth.dst)
            self.add_flow(datapath, 1, match, actions)

        out = parser.OFPPacketOut(datapath=datapath,
                                  buffer_id=msg.buffer_id,
                                  in_port=in_port, actions=actions,
                                  data=msg.data)
        datapath.send_msg(out)
