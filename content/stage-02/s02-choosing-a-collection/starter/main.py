ordered_ids = [5, 3, 5]
unique_ids = set(ordered_ids)
user_by_id = {key: {} for key in unique_ids}
print(len(ordered_ids), len(unique_ids), len(user_by_id))
