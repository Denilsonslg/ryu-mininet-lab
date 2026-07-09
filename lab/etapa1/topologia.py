from mininet.topo import Topo
from mininet.link import TCLink

class TopologiaQoE(Topo):
    def build(self):
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')

        servidor = self.addHost('servidor',
                                ip='10.0.0.10/24',
                                mac='00:00:00:00:00:10')
        cliente1 = self.addHost('cliente1',
                                ip='10.0.0.1/24',
                                mac='00:00:00:00:00:01')
        cliente2 = self.addHost('cliente2',
                                ip='10.0.0.2/24',
                                mac='00:00:00:00:00:02')
        cliente3 = self.addHost('cliente3',
                                ip='10.0.0.3/24',
                                mac='00:00:00:00:00:03')

        self.addLink(s1, s2,       cls=TCLink, bw=10, delay='5ms', loss=0)
        self.addLink(cliente1, s1, cls=TCLink, bw=5,  delay='1ms', loss=0)
        self.addLink(cliente2, s1, cls=TCLink, bw=5,  delay='1ms', loss=0)
        self.addLink(cliente3, s1, cls=TCLink, bw=5,  delay='1ms', loss=0)
        self.addLink(servidor, s2, cls=TCLink, bw=10, delay='1ms', loss=0)

topos = {'qoe': (lambda: TopologiaQoE())}
