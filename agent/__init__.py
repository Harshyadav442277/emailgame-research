"""Wire-format layer of my Email Game competition agent.

This is the public slice of the full package. Shipped here:

    protocol   wire-format constants shared by the parsers
    models     plain dataclasses: emails, round instructions, actions
    parsing    pure text -> data functions (moderator, peer requests, signatures)

Withheld, since I may play future events: the decision core, the
fuzzy-authorization resolvers, the outbound-email composer, telemetry, and the
live transport.
"""

__version__ = "2.0.0"
