"""The foundry itself, asked past the window: to make test data, and to see that what the window says is true."""
import http.client, json, os, socket

SOCKETS = (os.environ.get("PATH_SOCKETS") or os.path.expanduser("~/hero/var/sockets")) + "/local"
SERVICE = os.environ.get("FOUNDRY_SERVICE", "blood_foundry")


class Wire(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(f"{SOCKETS}/hero_router/rpc.sock")


class Fault(Exception): pass


def ask(method, plain=None, **req):
    """`plain` is for a method that takes one word; the others take a request."""
    domain = "server" if method.startswith("server_") else "repo" if method.startswith("repo_") else "issues"
    params = plain if plain is not None else {"req": req} if req else {}
    w = Wire("localhost", timeout=60)
    w.request("POST", f"/local/{SERVICE}/api/{domain}/rpc", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}), {"content-type": "application/json"})
    r = json.loads(w.getresponse().read())
    w.close()
    if "error" in r: raise Fault(r["error"]["message"])
    return r["result"]


def names(): return [r["name"] for r in ask("server_list_repositories")]


def drop(name):
    if name in names(): ask("server_delete_repository", {"repo_name": name})


def text(repo, path, branch="trunk"): return ask("repo_read_file", repo_name=repo, branch=branch, path=path)["content"]


def files(repo, branch="trunk"): return sorted(f["path"] for f in ask("repo_find_files", repo_name=repo, branch=branch, pattern="*")["files"])


def commit(repo, message, branch="trunk", **files):
    return ask("repo_create_commit", repo_name=repo, branch=branch, message=message, files=files)["hash"]
