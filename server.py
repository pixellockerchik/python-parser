import subprocess
import json
import time
import threading
from http.server import SimpleHTTPRequestHandler, HTTPServer

def get_router(user, ip, cores):
    try:
        raw = subprocess.check_output(
            ["ssh", "-o", "ConnectTimeout=2", "-o", "WarnWeakCrypto=no", f"{user}@{ip}", "cat /proc/loadavg && free --mega"],
            text=True
        ).splitlines()
        cpu_load = float(raw[0].split()[0])
        cpu_percent = round(cpu_load / cores * 100)
        mem = raw[2]
        return {
            "status": "online",
            "cpu": cpu_percent,
            "ram_used": round(int(mem.split()[2])/1000),
            "ram_total": round(int(mem.split()[1])/1000)
        }
    except:
            return "Offline"

SERVICES = [
    ["I2P", "i2pd.service"],
    ["SSH", "sshd.service"]
]

def check_services(name):
    try:
        res = subprocess.check_output(["systemctl", "is-active", name], text=True).strip()
        return res
    except:
        return "Offline"
#Получаем данные только от главного сервера Arch-Nettop
def get_arch():
    cpu = subprocess.check_output(["cat", "/proc/loadavg"], text=True).split()
    memory = subprocess.check_output(["free", "--mega"], text=True).splitlines()
    mem = memory[1].split()

    services_result = {}
    i = 0
    while i < len(SERVICES):
        title = SERVICES[i][0]
        sys_name = SERVICES[i][1]
        services_result[title] = check_services(sys_name)
        i = i + 1
    return {
        "status": "Online",
        "cpu": round(float(cpu[0]) / 4 * 100),
        "ram_used": round(int(mem[2])), 
        "ram_total": round(int(mem[1])),
        "services": services_result
    }
#print(get_arch())
#print(get_router("root","191.168.1.2",2))
#print(get_router("admin","191.168.1.3",1))
CACHED_JSON = b'{"status": "loading"}'

def background_worker():
    global CACHED_JSON
    while True:
        data = {
            "arch": get_arch(),
            "openwrt": get_router("root", "192.168.1.2", 2),
            "padavan": get_router("admin", "192.168.1.3", 1)
        }
        CACHED_JSON = json.dumps(data, ensure_ascii=False).encode("utf-8")
        time.sleep(5)

class LightHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/status.json":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(CACHED_JSON)
        elif self.path == "/" or self.path == "/dashboard.html":
            self.path = "/dashboard.html"
            super().do_GET()
        else:
            self.send_response(404)
            self.end_headers()
    def do_POST(self):
        if self.path == "/run-action":
            try:
                subprocess.check_output(["ssh", "-o", "ConnectTimeout=2", "admin@191.168.1.3", "reboot"], timeout=3)        
            except Exception:
                pass
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "message": "Роутер Padavan отправлен в перезагрузку!"}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()
    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    threading.Thread(target=background_worker, daemon=True).start()
    print("Легкий сервер запущен на порту 8080...")
    HTTPServer(("0.0.0.0", 8080), LightHandler).serve_forever()
