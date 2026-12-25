import os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from apscheduler.schedulers.blocking import BlockingScheduler
from config import INTERVAL_HOURS, SEND_ON_START

class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"Zalo Study Bot is running"
        self.send_response(200); self.send_header("Content-Type","text/plain"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

def start_health_server():
    port = int(os.getenv("PORT","0") or 0)
    if port:
        HTTPServer(("0.0.0.0",port), Health).serve_forever()

def main():
    if INTERVAL_HOURS < 2:
        raise ValueError("Đặt chu kỳ tối thiểu 2 giờ để tránh gửi quá dày.")
    threading.Thread(target=start_health_server, daemon=True).start()
    scheduler = BlockingScheduler(timezone="Asia/Ho_Chi_Minh")
    from scheduler import run_cycle
    scheduler.add_job(run_cycle, "interval", hours=INTERVAL_HOURS, id="send_exam_bundle", max_instances=1, coalesce=True, misfire_grace_time=900)
    print(f"Zalo Study Bot đang chạy: mỗi {INTERVAL_HOURS} giờ.", flush=True)
    if SEND_ON_START:
        run_cycle()
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Đã dừng bot.")

if __name__ == "__main__":
    main()
