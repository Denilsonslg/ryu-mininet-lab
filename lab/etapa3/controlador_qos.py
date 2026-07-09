from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ether_types
from ryu.topology import event
from ryu.topology.api import get_switch, get_link
from ryu.lib import hub
from collections import defaultdict, deque
import time

# Limiar: abaixo de 500 kbps o controlador age
LIMIAR_KBPS = 500
INTERVALO   = 5  # segundos entre cada verificacao

class ControladorQoS(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(ControladorQoS, self).__init__(*args, **kwargs)
        self.datapaths        = {}
        self.mac_to_dpid_port = {}
        self.adjacency        = defaultdict(dict)
        self.stats_ant        = {}   # estatisticas anteriores por fluxo
        self.qos_ativo        = False
        # inicia o monitoramento em background
        hub.spawn(self._loop_monitoramento)
        self.logger.info("=== Controlador QoS iniciado ===")

    # ----------------------------------------------------------
    # QUANDO UM SWITCH CONECTA
    # ----------------------------------------------------------
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_conectado(self, ev):
        dp = ev.msg.datapath
        self.datapaths[dp.id] = dp
        # instala regra padrao: manda tudo ao controlador
        parser  = dp.ofproto_parser
        ofproto = dp.ofproto
        match   = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self._instalar_regra(dp, 0, match, actions)
        self.logger.info("Switch s%s conectado", dp.id)

    # ----------------------------------------------------------
    # DESCOBERTA DE TOPOLOGIA
    # ----------------------------------------------------------
    @set_ev_cls(event.EventSwitchEnter)
    def topologia_atualizada(self, ev):
        links = get_link(self, None)
        self.adjacency = defaultdict(dict)
        for link in links:
            self.adjacency[link.src.dpid][link.dst.dpid] = link.src.port_no
        self.logger.info("Topologia atualizada")

    # ----------------------------------------------------------
    # LOOP DE MONITORAMENTO
    # ----------------------------------------------------------
    def _loop_monitoramento(self):
        """Solicita estatisticas a cada INTERVALO segundos."""
        while True:
            for dp in self.datapaths.values():
                parser = dp.ofproto_parser
                req    = parser.OFPFlowStatsRequest(dp)
                dp.send_msg(req)
            hub.sleep(INTERVALO)

    @set_ev_cls(ofp_event.EventOFPFlowStatsReply, MAIN_DISPATCHER)
    def stats_recebidas(self, ev):
        """
        Recebe estatisticas de fluxo do switch.
        Calcula throughput e decide se ativa ou desativa QoS.
        """
        dpid  = ev.msg.datapath.id
        agora = time.time()
        total_bytes_s = 0  # bytes por segundo de todos os fluxos

        for stat in ev.msg.body:
            if stat.priority == 0:
                continue  # ignora regra table-miss

            chave = (dpid, stat.cookie)

            if chave in self.stats_ant:
                ant = self.stats_ant[chave]
                dt  = agora - ant['tempo']
                if dt > 0:
                    taxa = (stat.byte_count - ant['bytes']) / dt
                    if taxa > 0:
                        total_bytes_s += taxa

            self.stats_ant[chave] = {
                'bytes': stat.byte_count,
                'tempo': agora
            }

        kbps = (total_bytes_s * 8) / 1000

        if total_bytes_s > 0:
            self.logger.info("[Monitor] s%s: %.0f kbps", dpid, kbps)

            if kbps < LIMIAR_KBPS and not self.qos_ativo:
                self.logger.info(
                    "[QoS] Degradacao detectada (%.0f kbps) — priorizando video",
                    kbps)
                self._ativar_qos()

            elif kbps >= LIMIAR_KBPS and self.qos_ativo:
                self.logger.info(
                    "[QoS] Trafego normalizado (%.0f kbps) — removendo QoS",
                    kbps)
                self._desativar_qos()

    # ----------------------------------------------------------
    # ATIVAR QoS: prioriza porta 8080 (video), penaliza porta 5001 (iperf)
    # ----------------------------------------------------------
    def _ativar_qos(self):
        self.qos_ativo = True
        for dp in self.datapaths.values():
            parser  = dp.ofproto_parser
            ofproto = dp.ofproto
            normal  = [parser.OFPActionOutput(ofproto.OFPP_NORMAL)]

            # prioridade alta para o video (porta 8080)
            self._instalar_regra(dp, 200,
                parser.OFPMatch(eth_type=0x0800, ip_proto=6, tcp_dst=8080),
                normal, idle=30)

            # prioridade baixa para o iperf (porta 5001)
            self._instalar_regra(dp, 50,
                parser.OFPMatch(eth_type=0x0800, ip_proto=6, tcp_dst=5001),
                normal, idle=30)

            self.logger.info("[QoS] Regras ativas em s%s", dp.id)

    # ----------------------------------------------------------
    # DESATIVAR QoS: remove as regras extras
    # ----------------------------------------------------------
    def _desativar_qos(self):
        self.qos_ativo = False
        for dp in self.datapaths.values():
            ofproto = dp.ofproto
            parser  = dp.ofproto_parser
            for prio in [200, 50]:
                mod = parser.OFPFlowMod(
                    datapath=dp,
                    command=ofproto.OFPFC_DELETE,
                    out_port=ofproto.OFPP_ANY,
                    out_group=ofproto.OFPG_ANY,
                    priority=prio,
                    match=parser.OFPMatch())
                dp.send_msg(mod)
            self.logger.info("[QoS] Regras removidas de s%s", dp.id)

    # ----------------------------------------------------------
    # INSTALAR REGRA DE FLUXO
    # ----------------------------------------------------------
    def _instalar_regra(self, dp, priority, match, actions, idle=0):
        parser  = dp.ofproto_parser
        ofproto = dp.ofproto
        inst = [parser.OFPInstructionActions(
                ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod  = parser.OFPFlowMod(
            datapath=dp, priority=priority,
            match=match, instructions=inst,
            idle_timeout=idle)
        dp.send_msg(mod)

    # ----------------------------------------------------------
    # ENCAMINHAMENTO DE PACOTES (igual ao controlador da etapa 1)
    # ----------------------------------------------------------
    def _caminho(self, src, dst):
        if src == dst:
            return [src]
        visitados = {src}
        fila = deque([[src]])
        while fila:
            caminho = fila.popleft()
            no = caminho[-1]
            for viz in self.adjacency[no]:
                if viz == dst:
                    return caminho + [viz]
                if viz not in visitados:
                    visitados.add(viz)
                    fila.append(caminho + [viz])
        return None

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def pacote_recebido(self, ev):
        msg     = ev.msg
        dp      = msg.datapath
        ofproto = dp.ofproto
        parser  = dp.ofproto_parser
        in_port = msg.match['in_port']
        dpid    = dp.id

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)

        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        src, dst = eth.src, eth.dst

        if in_port not in self.adjacency[dpid].values():
            if src not in self.mac_to_dpid_port:
                self.mac_to_dpid_port[src] = (dpid, in_port)

        if dst in self.mac_to_dpid_port:
            dst_dpid, dst_port = self.mac_to_dpid_port[dst]
            src_dpid, _        = self.mac_to_dpid_port[src]
            caminho = self._caminho(src_dpid, dst_dpid)
            if caminho:
                for i, d in enumerate(caminho):
                    sw      = self.datapaths[d]
                    p       = sw.ofproto_parser
                    saida   = dst_port if i == len(caminho) - 1 \
                              else self.adjacency[d][caminho[i+1]]
                    self._instalar_regra(sw, 1,
                        p.OFPMatch(eth_src=src, eth_dst=dst),
                        [p.OFPActionOutput(saida)])

                first   = self.datapaths[caminho[0]]
                saida   = dst_port if len(caminho) == 1 \
                          else self.adjacency[caminho[0]][caminho[1]]
                actions = [parser.OFPActionOutput(saida)]
                out = parser.OFPPacketOut(
                    datapath=first,
                    buffer_id=ofproto.OFP_NO_BUFFER,
                    in_port=ofproto.OFPP_CONTROLLER,
                    actions=actions, data=msg.data)
                first.send_msg(out)
                return

        actions = [parser.OFPActionOutput(ofproto.OFPP_FLOOD)]
        out = parser.OFPPacketOut(
            datapath=dp, buffer_id=msg.buffer_id,
            in_port=in_port, actions=actions, data=msg.data)
        dp.send_msg(out)
