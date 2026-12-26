import httpx

responses = [
    httpx.Response(401, headers={"WWW-Authenticate": "Bearer"}),
    httpx.Response(403, headers={"WWW-Authenticate": 'Bearer error="insufficient_scope"'}),
]
for response in responses:
    print(response.status_code, response.headers.get("www-authenticate"))
