import json
import uuid
import os

app_data_path = "."
def get_or_save_user_id(username=None):
    file_path = os.path.join(app_data_path , 'user_data.json')
    if not os.path.exists(file_path):
        device_id = str(uuid.uuid4())
        username = username
        with open(file_path, 'w') as f:
            id_name = {"device_id": device_id,
                       'username': username}
            json.dump( id_name, f, indent=4)
        print(f"New file: {id_name}")
        return id_name

    elif os.path.exists(file_path):
        with open(file_path, 'r+') as f:
            id_name = json.load(f)
            print(id_name)
            id_name['username'] = username if id_name['username'] is None else id_name['username']
            # id_name['username'] = username # <--- add `id` value.
            f.seek(0)        # <--- should reset file position to the beginning.
            json.dump(id_name, f, indent=4)
            f.truncate()    # remove remaining part
        print(f"Read file: {id_name}")
        return id_name

value = get_or_save_user_id()['username']
print(value)