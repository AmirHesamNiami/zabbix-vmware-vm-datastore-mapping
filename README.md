# Zabbix — VMware VM Disk-to-Datastore Mapping (`scsi0:0` → Datastore)

[![Zabbix](https://img.shields.io/badge/Zabbix-7.0%20%7C%207.x%20%7C%208.0-red.svg)](https://www.zabbix.com/)
[![VMware vCenter](https://img.shields.io/badge/VMware-vCenter%20%2F%20ESXi-blue.svg)](https://www.vmware.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

> 🇮🇷 **مستندات فارسی:** [README.fa.md](./README.fa.md)

Automatically discovers and maps **every virtual disk (`scsi0:0` – `scsi0:15`, `nvme`, `sata`) of every VMware VM** to its backing **vCenter Datastore** inside Zabbix — enabling instant per-VM datastore visibility in Zabbix and Grafana.

> 📊 **Companion Grafana Dashboard:** Designed to power the SCSI-to-Datastore columns (`scsi0:0`–`scsi0:15`) in the **Better Edition** of [`grafana-zabbix-vcenter-folder-dashboard`](https://github.com/AmirHesamNiami/grafana-zabbix-vcenter-folder-dashboard).

---

## How It Works

1. **`scripts/vcenter_vm_datastore_sync.py`** connects read-only to vCenter via `pyVmomi`, reads each VM's `config.hardware.device` virtual disks and SCSI controllers, and pushes a compact JSON array via `zabbix_sender` to the Zabbix Trapper master item:
   ```json
   [
     {"label": "Hard disk 1", "scsi": "scsi0:0", "datastore": "DS_SSD_01"},
     {"label": "Hard disk 2", "scsi": "scsi0:1", "datastore": "DS_NVME_02"}
   ]
   ```
2. **Zabbix Template (`zabbix/zbx-template-vmware-vm-datastore-mapping.yaml`)** automatically parses that JSON with zero extra polling:
   - **`VM Datastore`** (`vm.datastore.list`) — single summary item (`Hard disk 1:DS_SSD_01,Hard disk 2:DS_NVME_02`).
   - **`vm disk datastore discovery`** (Dependent LLD) — auto-creates one item per disk:
     - **`datastore: [{#DISKLABEL}] [{#SCSI}]`** (`vm.disk.ds.name[{#SCSI}]`) → returns the exact backing datastore name (e.g., `DS_SSD_01`).

---

## Prerequisites

1. **Zabbix `7.0+`** (works on `7.0`, `7.2`, `7.4`, and `8.0`) with VMware VM discovery (`VMware Guest` template).
2. **`zabbix_sender`** installed on the host running the collector script.
3. **Python `3.9+`** with `pyvmomi` installed (`pip install -r scripts/requirements.txt`).
4. A **read-only vCenter user** account.

---

## Installation & Quick Start

### Step 1 — Import the Zabbix Template
1. In Zabbix, navigate to **Data collection → Templates → Import**.
2. Upload [`zabbix/zbx-template-vmware-vm-datastore-mapping.yaml`](./zabbix/zbx-template-vmware-vm-datastore-mapping.yaml).
3. Link **`VMware VM Disk-to-Datastore Mapping Add-on`** to your `VMware Guest` template (or inside your `VMware VM discovery` host prototype).

### Step 2 — Configure & Run the Collector
```bash
cd scripts
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your vCenter & Zabbix details
set -a && source .env && set +a
python3 vcenter_vm_datastore_sync.py
```

### Step 3 — Schedule via Cron (Every 15 Minutes)
```cron
*/15 * * * * set -a && . /opt/zbx-vm-datastore/.env && set +a && /usr/bin/python3 /opt/zbx-vm-datastore/vcenter_vm_datastore_sync.py >> /var/log/zbx-vm-datastore.log 2>&1
```

---

## Using with Grafana

Once running, the auto-discovered `datastore: [Hard disk X] [scsi0:Y]` items automatically populate the `scsi0:0` – `scsi0:15` columns in the **Better Edition** of:
👉 [AmirHesamNiami/grafana-zabbix-vcenter-folder-dashboard](https://github.com/AmirHesamNiami/grafana-zabbix-vcenter-folder-dashboard)

---

## License

Licensed under the **MIT License** — see [LICENSE](./LICENSE).
**Author:** [AmirhesamNiami](https://github.com/AmirHesamNiami)
