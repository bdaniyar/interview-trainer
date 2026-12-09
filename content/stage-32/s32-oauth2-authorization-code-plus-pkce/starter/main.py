from base64 import urlsafe_b64encode
from hashlib import sha256
from hmac import compare_digest

def challenge_s256(verifier: str) -> str:
    hashed = sha256(verifier.encode("ascii")).digest()
    return urlsafe_b64encode(hashed).rstrip(b"=").decode("ascii")

verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
expected = "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
assert compare_digest(challenge_s256(verifier), expected)
assert not compare_digest(challenge_s256(verifier[:-1] + "A"), expected)
print("RFC 7636: преобразование S256 совпало")
