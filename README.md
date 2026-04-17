# Catalyst Center BGP Template Deployment Automation

This repository contains a Python automation script (`bgp.py`) that deploys a Cisco Catalyst Center Day‑N BGP template to multiple switches.  
It is designed specifically for **Catalyst Center Release 2.3.7.x**, which requires **single‑device deployments** via API even when the UI allows multi‑device selection.

The script handles authentication, inventory discovery, template lookup, CSV variable loading, and per‑device template deployment.

Please refer to https://github.com/alexw216/Catalyst-Center-Automated-Underlay-Lab to set up the lab before start this one and name the bgp teample as BGP.
---

## Overview

`bgp.py` automates the following workflow:

1. Authenticate to Catalyst Center and obtain an API token  
2. Retrieve all devices from inventory  
3. Retrieve all available templates  
4. Locate the BGP template by project and name  
5. Load BGP variables from a CSV file  
6. Deploy the BGP template **one device at a time** using the correct 2.3.7.x API schema  

This automation eliminates manual UI steps and ensures consistent, repeatable configuration deployment.

---

## Requirements

- Python 3.8+  
- Catalyst Center 2.3.7.x  
- API user with Template Programmer permissions  
- `.env` file containing Catalyst Center credentials  
- `bgp_variables.csv` containing device‑specific BGP parameters  

Install dependencies:

```bash
pip install requests python-dotenv
```

---

## Environment Variables

Create a `.env` file in the project root:

```
DNAC_HOST=https://<catalyst-center-ip>
DNAC_USERNAME=admin
DNAC_PASSWORD=yourpassword
```

---

## CSV Format

The script expects a file named:

```
bgp_variables.csv
```

With the following columns:

| Device Name | LOOPBACK_IP | AS_NUMBER | RR1_IP | RR2_IP | DEVICE_ROLE | RR_PEER_IP | CLIENT_IPS |
|-------------|-------------|-----------|--------|--------|-------------|------------|------------|

Example:

```
Device Name,LOOPBACK_IP,AS_NUMBER,RR1_IP,RR2_IP,DEVICE_ROLE,RR_PEER_IP,CLIENT_IPS
sw1,1.1.1.1,65001,1.1.1.1,2.2.2.2,RR,2.2.2.2,3.3.3.3,4.4.4.4
sw2,2.2.2.2,65001,1.1.1.1,2.2.2.2,RR,1.1.1.1,3.3.3.3,4.4.4.4
sw3,3.3.3.3,65001,1.1.1.1,2.2.2.2,CLIENT,0.0.0.0,0.0.0.0
sw4,4.4.4.4,65001,1.1.1.1,2.2.2.2,CLIENT,0.0.0.0,0.0.0.0
```

---

## How the Script Works

### 1. Authentication
The script retrieves an API token from Catalyst Center using:

```
/dna/system/api/v1/auth/token
```

### 2. Inventory Discovery
All devices are retrieved from:

```
/dna/intent/api/v1/network-device
```

A hostname → management IP map is built automatically.

### 3. Template Lookup
The script searches for:

- Project: **Test project**
- Template: **BGP**

### 4. Per‑Device Deployment
Catalyst Center 2.3.7.x only supports **single‑device deployments** via API.

For each device:

- The script uses the management IP from inventory  
- Builds a deployment payload using the required schema:

```json
{
  "templateId": "...",
  "forcePushTemplate": true,
  "isComposite": false,
  "copyingConfig": false,
  "targetInfo": [
    {
      "id": "<device-ip>",
      "type": "MANAGED_DEVICE_IP",
      "params": { ... }
    }
  ]
}
```

- Sends the payload to:

```
/dna/intent/api/v1/template-programmer/template/deploy
```

---

## Running the Script

```bash
python bgp.py
```

You will see:

- Inventory devices  
- Available templates  
- Deployment results for each switch  

---

## Troubleshooting

### nonApplicableTargets
Occurs when Catalyst Center cannot match the device identifier.

This script avoids the issue by:

- Using management IPs directly from inventory  
- Using `id` + `MANAGED_DEVICE_IP`  
- Using the correct 2.3.7.x payload schema  

### Unrecognized field
Catalyst Center 2.3.7.x only accepts:

- `templateId`  
- `forcePushTemplate`  
- `isComposite`  
- `copyingConfig`  
- `targetInfo`  
- `mainTemplateId`  
- `memberTemplateDeploymentInfo`  
- `responseMsg`  

This script uses only those fields.

---

## Notes

- The Catalyst Center UI allows multi‑device template deployment, but the backend API does **not**.  
- This script matches the backend behavior and ensures reliable deployments.  
- You can extend this automation to support OSPF, combined templates, or parallel execution.
```



