بالتأكيد، يمكنني تجهيز سكريبت Bash يقوم بتنفيذ هذه الخطوات تلقائياً لتبسيط العملية على الـ VM.

---

## 🛠️ سكريبت Bash للتثبيت الأوتوماتيكي على VMware

احفظ السكريبت التالي باسم `setup_vm.sh` ثم نفّذه على الـ VM:

```bash
#!/bin/bash

# تحديث النظام
echo "Updating system..."
sudo apt update && sudo apt upgrade -y

# تثبيت Git
echo "Installing Git..."
sudo apt install -y git

# تثبيت Docker
echo "Installing Docker..."
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# تثبيت Docker Compose
echo "Installing Docker Compose..."
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname
```
