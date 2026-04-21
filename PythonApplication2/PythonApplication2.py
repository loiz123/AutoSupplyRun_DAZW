from itertools import dropwhile
import os
import cv2
import numpy as np
import time
import subprocess

ADB = r"C:\Users\DAI PHAT\Downloads\platform-tools-latest-windows\platform-tools\adb.exe"

TEMPLATES = ["enter.png", "unit-1.png",  "ally.png", "victory.png"]

def adb(cmd):
    subprocess.run(f'"{ADB}" {cmd}', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def tap(x, y):
    adb(f"shell input tap {x} {y}")

def swipe(x1, y1, x2, y2, duration_ms=300):
    adb(f"shell input swipe {x1} {y1} {x2} {y2} {duration_ms}")

def screenshot():
    adb("shell screencap -p /sdcard/screen.png")
    adb("pull /sdcard/screen.png .")

def setup_templates():
    print("📸 Đang chụp màn hình từ điện thoại...")
    adb("shell screencap -p /sdcard/screen.png")
    adb("pull /sdcard/screen.png .")

    img = cv2.imread("screen.png")
    if img is None:
        print("❌ Không đọc được screen.png. Kiểm tra lại kết nối ADB.")
        return False

    MAX_H, MAX_W = 850, 480
    orig_h, orig_w = img.shape[:2]
    scale = min(MAX_W / orig_w, MAX_H / orig_h)
    display = cv2.resize(img, (int(orig_w * scale), int(orig_h * scale)))
    print(f"📐 Gốc: {orig_w}x{orig_h} → Hiển thị: {display.shape[1]}x{display.shape[0]} (scale={scale:.2f})")

    print("\n✅ Màn hình đã chụp xong!")
    print("=" * 50)
    print("Hướng dẫn crop:")
    print("  - Kéo chuột để chọn vùng")
    print("  - Nhấn ENTER hoặc SPACE để xác nhận")
    print("  - Nhấn C để chọn lại")
    print("=" * 50)

    for name in TEMPLATES:
        while True:
            print(f"\n👉 Đang crop: {name}")
            roi = cv2.selectROI(
                f"Chon vung cho [{name}] - ENTER de luu, C de chon lai",
                display,
                fromCenter=False,
                showCrosshair=True
            )
            cv2.destroyAllWindows()

            x, y, w, h = roi
            if w == 0 or h == 0:
                print("⚠️  Chưa chọn vùng! Thử lại...")
                continue

            x0, y0 = int(x / scale), int(y / scale)
            w0, h0 = int(w / scale), int(h / scale)

            crop = img[y0:y0+h0, x0:x0+w0]
            cv2.imwrite(name, crop)
            print(f"✅ Đã lưu {name} ({w0}x{h0} px tại {x0},{y0})")
            break

    print("\n🎉 Crop xong tất cả template!")
    return True

def find(template_path, threshold=0.7, debug=False):
    screen = cv2.imread("screen.png", 0)
    template = cv2.imread(template_path, 0)
    if screen is None:
        print("❌ Không đọc được screen.png")
        return None
    if template is None:
        print(f"❌ Thiếu {template_path}")
        return None

    result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    print(f"{template_path} max: {max_val:.4f} tại {max_loc}")

    if debug:
        screen_color = cv2.imread("screen.png")
        h, w = template.shape
        top_left = max_loc
        bottom_right = (top_left[0] + w, top_left[1] + h)
        cv2.rectangle(screen_color, top_left, bottom_right, (0, 255, 0), 3)
        cv2.imwrite("debug_" + os.path.basename(template_path), screen_color)

    if max_val >= threshold:
        h, w = template.shape
        center_x = max_loc[0] + w // 2
        center_y = max_loc[1] + h // 2
        return (center_x, center_y)
    return None

def run_debug():
    print("\n🔍 Đang chạy debug để kiểm tra template...")
    screenshot()
    all_ok = True
    for name in TEMPLATES:
        pos = find(name, debug=True)
        if pos:
            print(f"  ✅ {name} → Tìm thấy tại {pos}")
        else:
            print(f"  ❌ {name} → Không tìm thấy (score thấp)")
            all_ok = False

    print("\nMở các file debug_*.png để kiểm tra ô xanh có đúng vị trí không.")
    if not all_ok:
        print("⚠️  Một số template chưa khớp. Thử crop lại hoặc hạ threshold.")
    return all_ok

def run_bot():
    RETRY_BTN = (1058,846)   # ← chỉnh lại tọa độ nút retry

    DRAG_UNITS = ["unit-1.png"]
    last_drag  = {u: 0 for u in DRAG_UNITS}
    DRAG_DELAY = 5
    RETRY_BTNd = (1255,784)  # ← chỉnh lại tọa độ nút retry defeat

    print("\n🤖 Bot đang chạy... (Ctrl+C để dừng)")

    while True:
        screenshot()
        if find("defeat.png"):
            print("💀 Defeat! Nhấn Retry...")
            time.sleep(1)
            tap(*RETRY_BTNd)
            time.sleep(5)
           
            continue
        # ===== CHECK WIN =====
        if find("victory.png"):
            print("🎉 Victory! Nhấn Retry...")
            time.sleep(1)
            tap(*RETRY_BTN)
            time.sleep(3)
            tap(*RETRY_BTN)
            time.sleep(5)
            continue
        pos1= find("enter.png")
        if pos1:
            tap(*pos1)
          
        DROP_OFFSET_Y = 100  
        # ===== KÉO UNIT-1 VÀO ĐỒNG MINH =====
        ally_pos = find("ally.png", threshold=0.5)
        print(f"  ally_pos = {ally_pos}")
        if ally_pos:
            now = time.time()
            for unit in DRAG_UNITS:
                unit_pos = find(unit, threshold=0.7)
                print(f"  unit_pos ({unit}) = {unit_pos}")
                if unit_pos and (now - last_drag[unit]) >= DRAG_DELAY:
                    print(f"  🤝 Kéo {unit} → {ally_pos}")
                    swipe(*unit_pos, ally_pos[0],ally_pos[1]+DROP_OFFSET_Y, duration_ms=400)
                    last_drag[unit] = now
        else:
            print("  👀 Chưa thấy đồng minh")

        time.sleep(1)

if __name__ == "__main__":
    print("=" * 50)
    print("       GAME BOT - ZOMBIE AUTO CLICKER")
    print("=" * 50)

    missing = [t for t in TEMPLATES if not os.path.exists(t)]

    if missing:
        print(f"\n⚠️  Thiếu template: {missing}")
        choice = "1"
    else:
        print("\nTemplate đã có sẵn:")
        for t in TEMPLATES:
            print(f"  ✔ {t}")
        print("\n[1] Crop lại template mới")
        print("[2] Chạy debug kiểm tra template hiện tại")
        print("[3] Chạy bot luôn")
        choice = input("\nChọn (1/2/3): ").strip()

    if choice == "1":
        if setup_templates():
            input("\n✅ Crop xong! Nhấn Enter để chạy debug kiểm tra...")
            run_debug()
            input("\nNhấn Enter để bắt đầu bot...")
            run_bot()
    elif choice == "2":
        run_debug()
        input("\nNhấn Enter để bắt đầu bot...")
        run_bot()
    elif choice == "3":
        print("\nBắt đầu sau 5s...")
        time.sleep(5)
        run_bot()
    else:
        print("Lựa chọn không hợp lệ.")