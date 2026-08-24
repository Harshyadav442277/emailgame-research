"""RSA-PSS signing/verification identical to ``src/base_agent.py`` and
``src/game/scoring.py``. Keys are cached per agent name for the process so a
test suite does not pay key generation on every game."""

import base64
from datetime import datetime
from typing import Any, Dict

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

_KEY_CACHE: Dict[str, rsa.RSAPrivateKey] = {}


def private_key_for(agent_id: str) -> rsa.RSAPrivateKey:
    key = _KEY_CACHE.get(agent_id)
    if key is None:
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        _KEY_CACHE[agent_id] = key
    return key


def public_key_for(agent_id: str):
    return private_key_for(agent_id).public_key()


def sign_payload(signer: str, message: str, for_agent: str, *, timestamp: str = "") -> Dict[str, Any]:
    timestamp = timestamp or datetime.now().isoformat()
    sign_data = f"{message}|{signer}|{for_agent}|{timestamp}"
    signature = private_key_for(signer).sign(
        sign_data.encode(),
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
        hashes.SHA256(),
    )
    return {
        "original_message": message,
        "signature": base64.b64encode(signature).decode("utf-8"),
        "signer": signer,
        "signed_for": for_agent,
        "timestamp": timestamp,
        "signature_type": "rsa_pss_sha256",
    }


def verify_payload(payload: Dict[str, Any]) -> bool:
    try:
        if payload.get("signature_type") != "rsa_pss_sha256":
            return False
        sign_data = (f"{payload['original_message']}|{payload['signer']}|"
                     f"{payload['signed_for']}|{payload['timestamp']}")
        public_key_for(payload["signer"]).verify(
            base64.b64decode(payload["signature"]),
            sign_data.encode(),
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
            hashes.SHA256(),
        )
        return True
    except Exception:
        return False
