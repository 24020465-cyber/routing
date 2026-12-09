####################################################
# DVrouter.py
# Name: Nguyễn Tùng Dương
# HUID: 24020465
#####################################################

import json

from packet import Packet
from router import Router


class DVrouter(Router):
    """Distance vector routing protocol implementation."""

    INF = 16

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class 
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        self.neighbors = {}  # port -> (endpoint, cost)
        self.nbr_dv = {}  # port -> {dst: cost} 
        self.dv = {addr: 0}  # dst -> cost
        self.fwd = {}  # dst -> port

    def _recompute(self):
        """Bellman-Ford một bước. Trả về True nếu dv hoặc fwd thay đổi."""
        dests = set()
        for port, (ep, _) in self.neighbors.items():
            dests.add(ep)
            dests.update(self.nbr_dv.get(port, {}).keys())
        dests.discard(self.addr)

        new_dv = {self.addr: 0}
        new_fwd = {}
        for dst in dests:
            best, best_port = self.INF, None
            for port, (ep, cost) in self.neighbors.items():
                if dst == ep:
                    c = cost
                else:
                    c = cost + self.nbr_dv.get(port, {}).get(dst, self.INF)
                if c < best:
                    best, best_port = c, port
            if best < self.INF:
                new_dv[dst] = best
                new_fwd[dst] = best_port

        changed = new_dv != self.dv or new_fwd != self.fwd
        self.dv, self.fwd = new_dv, new_fwd
        return changed

    def _send_dv(self, port):
        ep, _ = self.neighbors[port]
        vec = {}
        for dst, cost in self.dv.items():
            # poison reverse
            vec[dst] = self.INF if self.fwd.get(dst) == port else cost
        self.send(port, Packet(Packet.ROUTING, self.addr, ep, json.dumps(vec)))

    def _broadcast(self):
        for port in list(self.neighbors):
            self._send_dv(port)

    def handle_packet(self, port, packet):
        """Process incoming packet."""
        if packet.is_traceroute:
            out = self.fwd.get(packet.dst_addr)
            if out is not None:
                self.send(out, packet)
        else:
            if port not in self.neighbors:
                return
            try:
                vec = json.loads(packet.content)
            except (TypeError, ValueError):
                return
            if self.nbr_dv.get(port) == vec:
                return
            self.nbr_dv[port] = vec
            if self._recompute():
                self._broadcast()

    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        self.neighbors[port] = (endpoint, cost)
        self.nbr_dv[port] = {}
        self._recompute()
        self._broadcast()

    def handle_remove_link(self, port):
        """Handle removed link."""
        self.neighbors.pop(port, None)
        self.nbr_dv.pop(port, None)
        self._recompute()
        self._broadcast()

    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            self._broadcast()

    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        return f"DVrouter(addr={self.addr}, dv={self.dv}, fwd={self.fwd})"
