"""Check candidate defects against the live targets and print what is actually observed."""
import requests

from framework.config import settings

api = settings.api_url
trace = requests.request("TRACE", f"{api}/posts/1", timeout=15)
print("BUG-001 TRACE:", trace.status_code, "Allow header:", trace.headers.get("Allow"))
empty = requests.post(f"{api}/posts", json={}, timeout=15)
print("BUG-002 POST empty body:", empty.status_code)
wrong = requests.post(f"{api}/posts", json={"title": 123, "userId": "x"}, timeout=15)
print("BUG-003 POST wrong types:", wrong.status_code, wrong.json())
created = requests.post(f"{api}/posts", json={"title": "t"}, timeout=15).json()
again = requests.get(f"{api}/posts/{created['id']}", timeout=15)
print("BUG-004 GET after POST:", again.status_code)
put = requests.put(f"{api}/posts/999999", json={"title": "t"}, timeout=15)
print("BUG-005 PUT missing id:", put.status_code)
