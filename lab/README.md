# Ryu + Mininet Lab

Pre-configured Ubuntu container with everything needed for the SDN tutorial.

## Files in /lab

| File | Description |
|------|-------------|
| `my_switch.py` | Custom Ryu app: simple L2 learning switch (Part 1) |
| `diamond_topo.py` | Mininet diamond topology: 4 switches, 2 hosts (Part 2) |
| `multi_switch_routing.py` | Topology-aware Ryu app with shortest-path routing (Part 2) |

## How to use

You'll need **two terminals** inside the container — one for Ryu, one for Mininet.

Open a second terminal with:

```bash
docker exec -it ryu-lab bash
```

(Replace `ryu-lab` with whatever name you gave the container.)

---

### Part 1 — Single switch, custom Ryu app

**Terminal A (controller):**

```bash
cd /lab
ryu-manager my_switch.py
```

**Terminal B (network):**

```bash
mn --topo single,2 --mac \
   --controller=remote,ip=127.0.0.1,port=6633 \
   --switch ovsk
```

Inside the Mininet CLI:

```
mininet> pingall
mininet> h1 ping -c 3 h2
```

Watch Terminal A — you'll see the controller learning MAC addresses.

---

### Part 2 — Multi-switch shortest-path routing

**Terminal A (controller):** the `--observe-links` flag enables topology discovery.

```bash
cd /lab
ryu-manager --observe-links multi_switch_routing.py
```

**Terminal B (network):**

```bash
mn --custom /lab/diamond_topo.py --topo diamond \
   --controller=remote,ip=127.0.0.1,port=6633 \
   --switch ovsk --mac
```

Wait ~10 seconds for topology discovery (you'll see the adjacency printed in Terminal A), then:

```
mininet> h1 ping -c 3 h2
```

In a third terminal, inspect installed flows:

```bash
ovs-ofctl -O OpenFlow13 dump-flows s1
ovs-ofctl -O OpenFlow13 dump-flows s2
ovs-ofctl -O OpenFlow13 dump-flows s3
ovs-ofctl -O OpenFlow13 dump-flows s4
```

Only one of `s2` or `s3` will have host-to-host flows — that's the chosen path.

---

### Cleanup between runs

```bash
mn -c
```

---

## Notes

- The container needs `--privileged` to manage network namespaces and Open vSwitch.
- Open vSwitch is started automatically when the container boots.
- All commands above can be run as root inside the container (the default user).
