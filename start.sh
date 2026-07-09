#!/bin/bash
# Start Open vSwitch services inside the container, then drop into bash.

set -e

echo "[*] Starting Open vSwitch..."

# Create OVS database if it doesn't exist
if [ ! -f /etc/openvswitch/conf.db ]; then
    mkdir -p /etc/openvswitch
    ovsdb-tool create /etc/openvswitch/conf.db \
        /usr/share/openvswitch/vswitch.ovsschema
fi

# Start ovsdb-server
ovsdb-server --remote=punix:/var/run/openvswitch/db.sock \
             --remote=db:Open_vSwitch,Open_vSwitch,manager_options \
             --pidfile --detach --log-file >/dev/null 2>&1

# Initialize and start ovs-vswitchd
ovs-vsctl --no-wait init
ovs-vswitchd --pidfile --detach --log-file >/dev/null 2>&1

echo "[+] Open vSwitch is running."
echo ""
echo "================================================================"
echo "  Ryu + Mininet Lab"
echo "================================================================"
echo "  Lab files are in /lab"
echo ""
echo "  Quick start:"
echo "    cd /lab"
echo "    cat README.md"
echo ""
echo "  Part 1 (single switch):"
echo "    Terminal A:  ryu-manager ryu.app.simple_switch_13"
echo "    Terminal B:  mn --topo single,2 --mac \\"
echo "                    --controller=remote,ip=127.0.0.1,port=6633 \\"
echo "                    --switch ovsk"
echo ""
echo "  Part 2 (multi-switch routing):"
echo "    Terminal A:  ryu-manager --observe-links \\"
echo "                    /lab/multi_switch_routing.py"
echo "    Terminal B:  mn --custom /lab/diamond_topo.py --topo diamond \\"
echo "                    --controller=remote,ip=127.0.0.1,port=6633 \\"
echo "                    --switch ovsk --mac"
echo ""
echo "  Open a second terminal in this container with:"
echo "    docker exec -it <container_name> bash"
echo "================================================================"
echo ""

exec /bin/bash
