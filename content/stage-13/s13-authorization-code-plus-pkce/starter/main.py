import base64
import hashlib
import secrets

def s256(verifier):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

def callback_matches(expected_state, received_state):
    return received_state is not None and secrets.compare_digest(
        expected_state.encode("ascii"), received_state.encode("utf-8")
    )

verifier = secrets.token_urlsafe(32)
state = secrets.token_urlsafe(32)
challenge = s256(verifier)
assert len(challenge) == 43
# Публичная пара из RFC 7636, приложение B.
example = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
assert s256(example) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
assert callback_matches(state, received_state=state)
assert not callback_matches(state, received_state=None)
print("сформирован challenge S256, callback без state отклонён")
