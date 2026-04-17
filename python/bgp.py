import csv
import json
import requests
from dotenv import load_dotenv
import os
from requests.auth import HTTPBasicAuth

requests.packages.urllib3.disable_warnings()

load_dotenv()
DNAC = os.getenv("DNAC_HOST")
USERNAME = os.getenv("DNAC_USERNAME")
PASSWORD = os.getenv("DNAC_PASSWORD")

if not DNAC or not USERNAME or not PASSWORD:
    raise SystemExit("ERROR: Missing DNAC_HOST, DNAC_USERNAME, or DNAC_PASSWORD in .env file")


def get_token():
    url = f"{DNAC}/dna/system/api/v1/auth/token"
    resp = requests.post(url, auth=HTTPBasicAuth(USERNAME, PASSWORD), verify=False)
    if resp.status_code != 200:
        raise SystemExit(f"Auth failed: {resp.text}")
    return resp.json()["Token"]


def list_inventory_devices(token):
    url = f"{DNAC}/dna/intent/api/v1/network-device"
    headers = {"X-Auth-Token": token}
    resp = requests.get(url, headers=headers, verify=False)
    resp.raise_for_status()
    data = resp.json()["response"]

    print("\n=== INVENTORY DEVICES ===")
    host_to_ip = {}
    for d in data:
        hn = d.get("hostname")
        ip = d.get("managementIpAddress")
        host_to_ip[hn] = ip
        print(f"- hostname: {hn} | mgmt IP: {ip}")
    print("=========================\n")
    return host_to_ip


def list_templates(token):
    url = f"{DNAC}/dna/intent/api/v1/template-programmer/template"
    headers = {"X-Auth-Token": token}
    resp = requests.get(url, headers=headers, verify=False)
    resp.raise_for_status()
    templates = resp.json()

    print("\n=== AVAILABLE TEMPLATES ===")
    for t in templates:
        print(f"- Project: {t.get('projectName')} | Template: {t.get('name')} | templateId: {t.get('templateId')}")
    print("===========================\n")
    return templates


def get_template_id(token, project, name):
    url = f"{DNAC}/dna/intent/api/v1/template-programmer/template"
    headers = {"X-Auth-Token": token}
    resp = requests.get(url, headers=headers, verify=False)
    resp.raise_for_status()
    templates = resp.json()

    for t in templates:
        if t.get("projectName") == project and t.get("name") == name:
            return t["templateId"]
    raise SystemExit(f"Template '{name}' not found in project '{project}'")


def load_csv(filename):
    with open(filename, newline="") as f:
        return list(csv.DictReader(f))


def deploy_to_device(token, template_id, device_ip, params):
    url = f"{DNAC}/dna/intent/api/v1/template-programmer/template/deploy"
    headers = {"X-Auth-Token": token, "Content-Type": "application/json"}

    payload = {
        "templateId": template_id,
        "forcePushTemplate": True,
        "isComposite": False,
        "copyingConfig": False,
        "targetInfo": [
            {
                "id": device_ip,                 # <— key change
                "type": "MANAGED_DEVICE_IP",     # <— key change
                "params": params
            }
        ]
    }

    resp = requests.post(url, headers=headers, json=payload, verify=False)
    return resp.json()


if __name__ == "__main__":
    print("Authenticating to Catalyst Center...")
    token = get_token()

    host_to_ip = list_inventory_devices(token)
    list_templates(token)

    template_id = get_template_id(token, "Test project", "BGP")
    print(f"Template ID: {template_id}")

    devices = load_csv("bgp_variables.csv")

    for d in devices:
        hostname = d["Device Name"]
        device_ip = host_to_ip.get(hostname)

        if not device_ip:
            print(f"\nSKIPPING {hostname}: not found in inventory map")
            continue

        params = {
            "LOOPBACK_IP": d["LOOPBACK_IP"],
            "AS_NUMBER": d["AS_NUMBER"],
            "RR1_IP": d["RR1_IP"],
            "RR2_IP": d["RR2_IP"],
            "DEVICE_ROLE": d["DEVICE_ROLE"],
            "RR_PEER_IP": d["RR_PEER_IP"],
            "CLIENT_IPS": d["CLIENT_IPS"]
        }

        print(f"\nDeploying to {hostname} ({device_ip})...")
        result = deploy_to_device(token, template_id, device_ip, params)
        print(json.dumps(result, indent=2))

    print("\nAll deployments submitted.")