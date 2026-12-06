"""Fault injector: packet loss, corruption, extra delay and link failures, per link or globally."""
import random


def key(a, b):
    return frozenset((a, b))


class FaultInjector:
    def __init__(self, seed=1):
        self.rng = random.Random(seed)
        self.loss, self.corrupt, self.delay, self.down = {}, {}, {}, set()
        self.default_loss = 0.0
        self.default_corrupt = 0.0

    def set_loss(self, rate, a=None, b=None):
        if a is None:
            self.default_loss = rate
        else:
            self.loss[key(a, b)] = rate

    def set_corruption(self, rate, a=None, b=None):
        if a is None:
            self.default_corrupt = rate
        else:
            self.corrupt[key(a, b)] = rate

    def set_delay(self, ms, a, b):
        self.delay[key(a, b)] = ms

    def link_down(self, a, b):
        self.down.add(key(a, b))

    def link_up(self, a, b):
        self.down.discard(key(a, b))

    def clear(self):
        self.loss, self.corrupt, self.delay, self.down = {}, {}, {}, set()
        self.default_loss = self.default_corrupt = 0.0

    def extra_delay(self, link_key):
        return self.delay.get(link_key, 0.0)

    def apply(self, link_key, pkt):
        """Return (verdict, packet). verdict is 'ok', 'lost', 'link_down' or 'corrupted'."""
        if link_key in self.down:
            return "link_down", pkt
        if self.rng.random() < self.loss.get(link_key, self.default_loss):
            return "lost", pkt
        if self.rng.random() < self.corrupt.get(link_key, self.default_corrupt):
            bad = pkt.copy()
            if bad.payload:
                i = self.rng.randrange(len(bad.payload))
                bad.payload = bad.payload[:i] + bytes([bad.payload[i] ^ 0xFF]) + bad.payload[i + 1:]
            else:
                bad.seq ^= 0x100
            return "corrupted", bad
        return "ok", pkt
