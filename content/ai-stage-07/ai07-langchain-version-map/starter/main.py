def migration_map(components, capabilities):
    raise NotImplementedError


if __name__ == "__main__":
    print(migration_map(["retrieval", "provider"], ["chat_model"]))
