"""Book-based checks for the network and transport layer modules (Kurose & Ross, 8th ed.)."""
from packetlab.network_layer import router, subnet_planner
from packetlab.transport_layer import congestion_control as cc
from packetlab.transport_layer import sliding_window, tcp_connection, tcp_reliable, udp

MODULES = [router, subnet_planner, udp, tcp_connection, tcp_reliable, sliding_window, cc]


def test_module_contract():
    for m in MODULES:
        assert {"name", "layer", "explanation", "inputs", "quiz"} <= set(m.MODULE)
        defaults = {i["name"]: i["default"] for i in m.MODULE["inputs"]}
        out = m.run(defaults)
        assert out["steps"] and all({"title", "detail"} <= set(s) for s in out["steps"])
        assert "result" in out


def test_ip_conversion_round_trip():
    assert subnet_planner.int_to_ip(subnet_planner.ip_to_int("200.23.16.0")) == "200.23.16.0"


def test_book_udp_checksum():
    assert udp.book_example() == "1011010100111101"


def test_router_longest_prefix_match():
    # 200.23.24.x matches both the /24 (link 1) and the /21 (link 2): the longer prefix wins
    assert router.lookup("200.23.24.5")[0] == 1
    assert router.lookup("200.23.16.9")[0] == 0
    assert router.lookup("8.8.8.8")[0] == router.DEFAULT_LINK


def _cwnd(algorithm):
    return [r["cwnd"] for r in cc.simulate(algorithm, 14, 8, None, 12)]


def test_reno_halves_and_continues_linearly():
    assert _cwnd("reno") == [1, 2, 4, 8, 9, 10, 11, 12, 9, 10, 11, 12, 9, 10]


def test_tahoe_restarts_slow_start():
    assert _cwnd("tahoe") == [1, 2, 4, 8, 9, 10, 11, 12, 1, 2, 4, 6, 7, 8]
