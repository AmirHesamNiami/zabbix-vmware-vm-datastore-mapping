#!/usr/bin/env python3
"""
vCenter VM Disk-to-Datastore Collector for Zabbix
=================================================
Queries VMware vCenter (read-only) via pyVmomi, maps every VM's virtual disks
(Hard disk 1 -> scsi0:0 -> DatastoreName), and pushes the JSON payload to the
Zabbix Trapper item:
    vmware.vm.property[{$VMWARE.URL},{$VMWARE.VM.UUID},config.hardware.device]

Author: AmirhesamNiami
License: MIT
"""

import json
import os
import re
import ssl
import subprocess
import tempfile
from pyVim.connect import SmartConnect, Disconnect
from pyVmomi import vim


def env_required(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return val


def extract_datastore_name(backing) -> str:
    ds = getattr(backing, "datastore", None)
    if ds is not None and getattr(ds, "name", None):
        return ds.name
    fname = getattr(backing, "fileName", "") or ""
    m = re.match(r"^\[([^\]]+)\]", fname)
    return m.group(1) if m else "Unknown"


def collect_vm_disks(si) -> list[tuple[str, str, list[dict]]]:
    content = si.RetrieveContent()
    container = content.viewManager.CreateContainerView(
        content.rootFolder, [vim.VirtualMachine], True
    )
    results = []
    try:
        for vm in container.view:
            if not vm.config or vm.config.template:
                continue
            vm_uuid = getattr(vm.config, "instanceUuid", None) or getattr(vm.config, "uuid", None)
            if not vm_uuid:
                continue

            devices = vm.config.hardware.device
            controllers = {}
            for dev in devices:
                if isinstance(dev, vim.vm.device.VirtualSCSIController):
                    controllers[dev.key] = ("scsi", dev.busNumber)
                elif isinstance(dev, vim.vm.device.VirtualNVMEController):
                    controllers[dev.key] = ("nvme", dev.busNumber)
                elif isinstance(dev, vim.vm.device.VirtualSATAController):
                    controllers[dev.key] = ("sata", dev.busNumber)

            disks = []
            for dev in devices:
                if isinstance(dev, vim.vm.device.VirtualDisk):
                    ctrl_type, bus_num = controllers.get(dev.controllerKey, ("scsi", 0))
                    unit_num = dev.unitNumber if dev.unitNumber is not None else 0
                    label = dev.deviceInfo.label if dev.deviceInfo else f"Disk {unit_num}"
                    ds_name = extract_datastore_name(dev.backing)
                    disks.append({
                        "label": label,
                        "scsi": f"{ctrl_type}{bus_num}:{unit_num}",
                        "datastore": ds_name,
                    })

            if disks:
                disks.sort(key=lambda d: d["scsi"])
                results.append((vm.name, vm_uuid, disks))
    finally:
        container.Destroy()
    return results


def push_to_zabbix(records: list[tuple[str, str, list[dict]]]) -> None:
    zbx_server = env_required("ZABBIX_SERVER")
    zbx_port = os.getenv("ZABBIX_PORT", "10051").strip()
    vmware_url = env_required("VMWARE_URL")
    host_mode = os.getenv("ZABBIX_HOST_MODE", "uuid").strip().lower()  # "uuid" or "name"
    sender_bin = os.getenv("ZABBIX_SENDER_BIN", "zabbix_sender").strip()

    lines = []
    for vm_name, vm_uuid, disks in records:
        zbx_host = vm_uuid if host_mode == "uuid" else vm_name
        key = f"vmware.vm.property[{vmware_url},{vm_uuid},config.hardware.device]"
        payload = json.dumps(disks, separators=(",", ":"))
        lines.append(f'"{zbx_host}" "{key}" {json.dumps(payload)}')

    if not lines:
        print("No VM disks discovered.")
        return

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, suffix=".txt") as tf:
        tf.write("\n".join(lines) + "\n")
        tmp_path = tf.name

    try:
        cmd = [sender_bin, "-z", zbx_server, "-p", zbx_port, "-i", tmp_path]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        print(proc.stdout.strip())
        if proc.stderr.strip():
            print(proc.stderr.strip())
        if proc.returncode not in (0, 2):  # 2 = partial success (e.g., some VMs not yet in Zabbix)
            raise RuntimeError(f"zabbix_sender exited with code {proc.returncode}")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def main() -> None:
    vc_host = env_required("VCENTER_HOST")
    vc_user = env_required("VCENTER_USER")
    vc_pass = env_required("VCENTER_PASS")
    vc_port = int(os.getenv("VCENTER_PORT", "443"))
    verify_ssl = os.getenv("VCENTER_VERIFY_SSL", "false").lower() == "true"

    ctx = ssl.create_default_context() if verify_ssl else ssl._create_unverified_context()
    si = SmartConnect(host=vc_host, user=vc_user, pwd=vc_pass, port=vc_port, sslContext=ctx)
    try:
        records = collect_vm_disks(si)
        print(f"Collected virtual disk datastore mappings for {len(records)} VMs.")
        push_to_zabbix(records)
    finally:
        Disconnect(si)


if __name__ == "__main__":
    main()
