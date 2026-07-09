from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ether_types
from ryu.topology import event
from ryu.topology.api import get_switch, get_link
from collections import defaultdict, deque


class MultiSwitchRouting(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(MultiSwitchRouting, self).__init__(*args, **kwargs)
        self.mac_to_dpid_port = {}            # host MAC -> (dpid, port)
        self.adjacency = defaultdict(dict)    # adjacency[s1][s2] = port on s1 toward s2
        self.datapaths = {}                   # dpid -> datapath object

    # ---------- Switch connects ----------
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        dp = ev.msg.datapath
        self.datapaths[dp.id] = dp
        parser = dp.ofproto_parser
        ofproto = dp.ofproto

        # Table-miss: send unknown packets to the controller
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(dp, 0, match, actions)
        self.logger.info("Switch s%s connected", dp.id)

    def add_flow(self, datapath, priority, match, actions):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                match=match, instructions=inst)
        datapath.send_msg(mod)

    # ---------- Topology discovery ----------
    @set_ev_cls(event.EventSwitchEnter)
    def update_topology(self, ev):
        switches = [s.dp.id for s in get_switch(self, None)]
        links = get_link(self, None)
        self.adjacency = defaultdict(dict)
        for link in links:
            self.adjacency[link.src.dpid][link.dst.dpid] = link.src.port_no
        self.logger.info("Topology updated. Switches: %s", switches)
        self.logger.info("Adjacency: %s", dict(self.adjacency))

    # ---------- Shortest path (BFS) ----------
    def shortest_path(self, src_dpid, dst_dpid):
        if src_dpid == dst_dpid:
            return [src_dpid]
        visited = {src_dpid}
        queue = deque([[src_dpid]])
        while queue:
            path = queue.popleft()
            node = path[-1]
            for neighbor in self.adjacency[node]:
                if neighbor == dst_dpid:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])
        return None

    def install_path(self, path, src_mac, dst_mac, last_port):
        """Install flows along the path from src to dst."""
        for i, dpid in enumerate(path):
            dp = self.datapaths[dpid]
            parser = dp.ofproto_parser
            if i == len(path) - 1:
                out_port = last_port  # final switch -> host port
            else:
                next_dpid = path[i + 1]
                out_port = self.adjacency[dpid][next_dpid]

            match = parser.OFPMatch(eth_src=src_mac, eth_dst=dst_mac)
            actions = [parser.OFPActionOutput(out_port)]
            self.add_flow(dp, 1, match, actions)
            self.logger.info("  s%s: %s -> %s via port %s",
                             dpid, src_mac, dst_mac, out_port)

    # ---------- Packet in ----------
    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        msg = ev.msg
        dp = msg.datapath
        ofproto = dp.ofproto
        parser = dp.ofproto_parser
        in_port = msg.match['in_port']
        dpid = dp.id

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)

        # Ignore LLDP packets used by topology discovery
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        src, dst = eth.src, eth.dst

        # Learn host location only on edge ports (not toward another switch)
        if in_port not in self.adjacency[dpid].values():
            if src not in self.mac_to_dpid_port:
                self.mac_to_dpid_port[src] = (dpid, in_port)
                self.logger.info("Learned host %s at s%s port %s",
                                 src, dpid, in_port)

        # If we know the destination, compute and install a path
        if dst in self.mac_to_dpid_port:
            dst_dpid, dst_port = self.mac_to_dpid_port[dst]
            src_dpid, _ = self.mac_to_dpid_port[src]
            path = self.shortest_path(src_dpid, dst_dpid)
            if path:
                self.logger.info("Path %s -> %s: %s", src, dst, path)
                self.install_path(path, src, dst, dst_port)

                # Send the current packet out the first hop
                first_dp = self.datapaths[path[0]]
                if len(path) == 1:
                    out_port = dst_port
                else:
                    out_port = self.adjacency[path[0]][path[1]]
                actions = [parser.OFPActionOutput(out_port)]
                out = parser.OFPPacketOut(
                    datapath=first_dp,
                    buffer_id=ofproto.OFP_NO_BUFFER,
                    in_port=ofproto.OFPP_CONTROLLER,
                    actions=actions, data=msg.data)
                first_dp.send_msg(out)
                return

        # Unknown destination -> flood (mainly ARP requests)
        actions = [parser.OFPActionOutput(ofproto.OFPP_FLOOD)]
        out = parser.OFPPacketOut(datapath=dp, buffer_id=msg.buffer_id,
                                  in_port=in_port, actions=actions,
                                  data=msg.data)
        dp.send_msg(out)
