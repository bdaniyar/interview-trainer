def update_invite(client, key, text, renew):
    if renew:
        return bool(client.set(key, text, xx=True, ex=300))
    return bool(client.set(key, text, xx=True, keepttl=True))
