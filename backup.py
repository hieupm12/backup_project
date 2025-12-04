import os
import subprocess
import datetime
from google.cloud import storage
from dotenv import load_dotenv

# 1. Load cấu hình
load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")
BUCKET_NAME = os.getenv("GCP_BUCKET_NAME")
KEY_FILE = os.getenv("GCP_KEY_FILE")

# Tạo tên file backup theo ngày giờ: backup_2023-10-25_1430.sql
timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
backup_filename = f"backup_{timestamp}.sql"

def create_backup_file():
    print(f"🔄 Đang tạo bản sao lưu database: {DB_NAME}...")
    
    # Câu lệnh mysqldump (lệnh này chạy trong terminal)
    # Lưu ý: Nếu dùng Windows và chưa cài mysqldump vào Path, bạn cần điền đường dẫn tuyệt đối tới file mysqldump.exe
    # Ví dụ: "C:/Program Files/MySQL/MySQL Server 8.0/bin/mysqldump"
    command = f"mysqldump -h {DB_HOST} -u {DB_USER} -p{DB_PASS} {DB_NAME} > {backup_filename}"
    
    # Dùng subprocess để chạy lệnh hệ thống
    try:
        # shell=True cho phép chạy lệnh dạng chuỗi trên shell
        subprocess.run(command, shell=True, check=True)
        print(f"✅ Đã tạo file thành công: {backup_filename}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Lỗi khi backup MySQL: {e}")
        return False

def upload_to_gcs():
    print(f"☁️ Đang upload lên Google Cloud Storage...")
    
    try:
        # Khởi tạo Client với file key JSON
        client = storage.Client.from_service_account_json(KEY_FILE)
        bucket = client.get_bucket(BUCKET_NAME)
        
        # Tạo 'blob' (file object trên cloud)
        blob = bucket.blob(backup_filename)
        
        # Upload file từ máy lên cloud
        blob.upload_from_filename(backup_filename)
        
        print(f"✅ Upload thành công: gs://{BUCKET_NAME}/{backup_filename}")
        return True
    except Exception as e:
        print(f"❌ Lỗi khi upload GCS: {e}")
        return False

def cleanup():
    # Xóa file sql ở máy local sau khi đã up lên cloud để đỡ tốn chỗ
    if os.path.exists(backup_filename):
        os.remove(backup_filename)
        print(f"🧹 Đã xóa file tạm: {backup_filename}")

if __name__ == "__main__":
    # Quy trình chạy
    if create_backup_file():
        if upload_to_gcs():
            cleanup()
            print("🎉 HOÀN TẤT QUY TRÌNH BACKUP!")
        else:
            print("⚠️ Giữ lại file local vì upload thất bại.")