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
# Только тестовые метки вместо случайных значений. Модель одной сессии.
pending = {"A": verifier, "B": "b" * 43}
issued = {"code-A": expected, "code-B": challenge_s256(pending["B"])}

def callback(state: str, code: str) -> str:
    chosen = pending.pop(state, None)
    if chosen is None:
        return "ignored"
    if compare_digest(challenge_s256(chosen), issued.get(code, "")):
        return "matched"
    return "mismatch"

for state in ("B", "A", "B"):
    print(state, callback(state, "code-" + state), sorted(pending))
