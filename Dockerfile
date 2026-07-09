FROM ubuntu:20.04
LABEL description="Ubuntu 20.04 com Mininet + controlador Ryu"

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=UTC

RUN apt-get update && apt-get install -y --no-install-recommends \
    sudo iproute2 iputils-ping net-tools tcpdump iperf \
    mininet openvswitch-switch openvswitch-common \
    python3 python3-pip python3-dev \
    gcc make git curl nano vim \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir \
    setuptools==58.2.0 \
    eventlet==0.30.2 \
    dnspython==1.16.0 \
    greenlet==1.1.3 \
    ryu==4.34

WORKDIR /lab
COPY lab/ /lab/
COPY start.sh /usr/local/bin/start.sh
RUN chmod +x /usr/local/bin/start.sh
RUN mkdir -p /var/run/openvswitch
CMD ["/usr/local/bin/start.sh"]
