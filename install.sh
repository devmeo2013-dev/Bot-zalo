#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "=== Cài Zalo Study Bot 24/7 (Ubuntu/Debian) ==="
sudo apt-get update -y
sudo apt-get install -y python3 python3-venv fonts-dejavu-core
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -r requirements.txt
mkdir -p output data
if [ ! -f .env ]; then cp .env.example .env; echo "Đã tạo .env — hãy điền ZALO_ACCESS_TOKEN và ZALO_USER_ID rồi chạy lại phần service bên dưới."; fi
# Cài systemd service (tự chạy lại khi reboot / khi crash)
sudo tee /etc/systemd/system/zalo-study-bot.service > /dev/null <<EOF2
[Unit]
Description=Zalo Study Bot - gui 40 bo de lop 7 qua Zalo OA moi 2 gio
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PWD
ExecStart=$PWD/.venv/bin/python main.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF2
sudo systemctl daemon-reload
sudo systemctl enable zalo-study-bot.service
echo ""
echo "Xong phần cài đặt. Tiếp theo:"
echo "1) Sửa .env: điền ZALO_ACCESS_TOKEN + ZALO_USER_ID, bổ sung đủ đề vào data/questions.json"
echo "2) Chạy thử 1 chu kỳ:  .venv/bin/python -c \"from scheduler import run_cycle; run_cycle()\""
echo "3) Khởi động 24/7:     sudo systemctl start zalo-study-bot"
echo "4) Xem log:            journalctl -u zalo-study-bot -f"
