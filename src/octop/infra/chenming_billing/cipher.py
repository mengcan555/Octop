"""与尘明 EncryptUtils.encryptByRsa 相同的公钥加密。"""

from __future__ import annotations

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey


def encrypt_for_chenming(plain: str, public_key_b64: str) -> str:
    """公钥是 X.509 DER 的 Base64。超长明文按密钥字节数减 11 分段，再拼成一段 Base64。"""
    key = _load_public_key(public_key_b64)
    data = plain.encode("utf-8")
    block = key.key_size // 8 - 11
    if block <= 0:
        raise ValueError("RSA 公钥太短")
    out = bytearray()
    for start in range(0, len(data), block):
        out.extend(key.encrypt(data[start : start + block], padding.PKCS1v15()))
    return base64.b64encode(bytes(out)).decode("ascii")


def _load_public_key(public_key_b64: str) -> RSAPublicKey:
    text = "".join(public_key_b64.split())
    der = base64.b64decode(text)
    key = serialization.load_der_public_key(der)
    if not isinstance(key, RSAPublicKey):
        raise ValueError("扣费公钥不是 RSA")
    return key
