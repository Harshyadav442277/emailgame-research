"""Offline simulator for The Email Game.

Runs complete multi-round games in-process, in milliseconds, with no LLM and
no network: real RSA signatures, the server's exact instruction format and
scoring rules, and scripted opponents (honest, gullible, attacker, sloppy,
silent, late). Fidelity-tested against the organizer kit in ``src/`` by
``tests/test_sim_fidelity.py``.
"""
