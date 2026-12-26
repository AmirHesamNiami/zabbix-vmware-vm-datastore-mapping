# نگاشت خودکار دیسک‌های مجازی VM به Datastore در زبیکس (`scsi0:0` → Datastore)

[![Zabbix](https://img.shields.io/badge/Zabbix-7.0%20%7C%207.x%20%7C%208.0-red.svg)](https://www.zabbix.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

> 🇬🇧 **English Documentation:** [README.md](./README.md)

این پروژه به صورت خودکار مشخص می‌کند هر دیسک مجازی (`scsi0:0` تا `scsi0:15` و همچنین `nvme` / `sata`) هر ماشین مجازی روی کدام **Datastore در vCenter** قرار دارد و آن را به صورت آیتم‌های مجزا و LLD در زبیکس ذخیره می‌کند.

> 📊 **داشبورد گرافانای مکمل:** این ریپازیتوری پیش‌نیاز ستون‌های `scsi0:0`–`scsi0:15` در نسخه **Better** ریپازیتوری [`grafana-zabbix-vcenter-folder-dashboard`](https://github.com/AmirHesamNiami/grafana-zabbix-vcenter-folder-dashboard) است.

---

## معماری و نحوه عملکرد

1. اسکریپت **`scripts/vcenter_vm_datastore_sync.py`** به صورت Read-Only به vCenter وصل می‌شود، دیسک‌های هر VM و کنترلر SCSI آن را استخراج می‌کند و یک JSON سبک را از طریق `zabbix_sender` به آیتم Master (`VM disk raw JSON`) ارسال می‌کند.
2. تمپلیت زبیکس (**`zabbix/zbx-template-vmware-vm-datastore-mapping.yaml`**) به صورت خودکار این JSON را پردازش می‌کند:
   - آیتم خلاصه **`VM Datastore`** (`vm.datastore.list`)
   - قانون کشف خودکار **`vm disk datastore discovery`** (LLD) که برای هر دیسک آیتم **`datastore: [{#DISKLABEL}] [{#SCSI}]`** می‌سازد.

---

## نحوه نصب سریع

1. فایل [`zabbix/zbx-template-vmware-vm-datastore-mapping.yaml`](./zabbix/zbx-template-vmware-vm-datastore-mapping.yaml) را در زبیکس ایمپورت و به `VMware Guest` لینک کنید.
2. فایل `scripts/.env.example` را به `.env` کپی کرده و اطلاعات vCenter (کاربر Read-Only) و آدرس Zabbix Server/Proxy را وارد کنید.
3. پیش‌نیازها را نصب و اسکریپت را در `cron` (مثلاً هر ۱۵ دقیقه یک‌بار) زمان‌بندی کنید:
   ```bash
   pip install -r scripts/requirements.txt
   python3 scripts/vcenter_vm_datastore_sync.py
   ```

---

## لایسنس و سازنده

منتشر شده تحت لایسنس **MIT** ([LICENSE](./LICENSE)).
**سازنده:** [AmirhesamNiami](https://github.com/AmirHesamNiami)
