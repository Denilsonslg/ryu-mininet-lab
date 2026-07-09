<<<<<<< HEAD
# Ryu + Mininet Docker Lab

A self-contained Ubuntu 20.04 container with **Mininet**, **Open vSwitch**, and the **Ryu SDN controller** pre-installed. Includes the full tutorial source code (single-switch learning + multi-switch shortest-path routing).

## Requirements

- Docker installed on the host (Linux, macOS, or Windows with WSL2)
- About 1 GB of disk space for the image

## Build the image

From the directory containing this `README.md` and the `Dockerfile`:

```bash
docker build -t ryu-mininet-lab .
```

The first build takes 3–5 minutes.

## Run the container

```bash
docker run -it --rm --privileged \
    --name ryu-lab \
    ryu-mininet-lab
```

Flags explained:
- `--privileged` — required for Mininet to create network namespaces and for Open vSwitch to manage kernel datapaths.
- `--name ryu-lab` — lets you open a second shell into the same container.
- `-it` — interactive terminal.
- `--rm` — auto-remove on exit (drop this if you want the container to persist).

You'll land in a bash shell at `/lab` with Open vSwitch already running.

## Open a second terminal in the container

In a new host shell:

```bash
docker exec -it ryu-lab bash
```

You need two terminals because Ryu runs in the foreground in one and Mininet's CLI runs in the other.

## Run the tutorial

See [`lab/README.md`](lab/README.md) for the step-by-step tutorial commands. Quick version:

**Terminal 1 (controller):**
```bash
cd /lab
ryu-manager --observe-links multi_switch_routing.py
```

**Terminal 2 (network):**
```bash
mn --custom /lab/diamond_topo.py --topo diamond \
   --controller=remote,ip=127.0.0.1,port=6633 \
   --switch ovsk --mac
mininet> h1 ping h2
```

## Files

```
.
├── Dockerfile              # Image definition
├── start.sh                # Container entrypoint (starts OVS, prints help)
├── README.md               # This file
└── lab/
    ├── README.md                 # Tutorial command reference
    ├── my_switch.py              # Part 1: simple L2 learning switch
    ├── diamond_topo.py           # Part 2: 4-switch diamond topology
    └── multi_switch_routing.py   # Part 2: shortest-path routing controller
```

## Troubleshooting

**`ovs-vsctl: unix:/var/run/openvswitch/db.sock: database connection failed`**
Open vSwitch didn't start. Run `/usr/local/bin/start.sh` manually or restart the container.

**Mininet hangs on startup with `Unable to contact the remote controller`**
Make sure `ryu-manager` is running in another terminal of the same container *before* starting Mininet.

**`pingall` shows 100% drop on the diamond topology**
Wait 10–15 seconds after starting Mininet so Ryu can finish topology discovery (LLDP). Watch the controller terminal for an `Adjacency:` log line.

**Need to reset the network state**
```bash
mn -c
```
=======
# projeto-programabilidade
>>>>>>> ab8cc3655bc75f3872b91ab077fbbf0fbad2b9de
