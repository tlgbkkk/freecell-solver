import time
from solver import ucs_solve

# =====================================================================
# THIẾT LẬP STATE: "GIẢI CỨU CON TIN"
# =====================================================================
# 1. Móng: Đã lên tới quân 9 (0->8) cho cả 4 chất
hack_founds = (9, 9, 9, 9) 

# 2. Freecells: Bị khóa chặt bởi 4 quân Bồi (J Bích, J Cơ, J Rô, J Chuồn)
hack_fcs = (10, 23, 36, 49) 

# 3. Tableaus: Các quân 10 bị K đè ở 4 cột đầu. Các quân Q nằm lẻ loi ở 4 cột sau.
hack_tabs = (
    (9, 12),   # Cột 0: 10 Bích (đáy) bị K Bích đè lên
    (22, 25),  # Cột 1: 10 Cơ (đáy) bị K Cơ đè lên
    (35, 38),  # Cột 2: 10 Rô (đáy) bị K Rô đè lên
    (48, 51),  # Cột 3: 10 Chuồn (đáy) bị K Chuồn đè lên
    (11,),     # Cột 4: Q Bích
    (24,),     # Cột 5: Q Cơ
    (37,),     # Cột 6: Q Rô
    (50,)      # Cột 7: Q Chuồn
)

hack_init_state = (hack_tabs, hack_fcs, hack_founds)

# =====================================================================
# CHẠY THUẬT TOÁN UCS
# =====================================================================
print("Đang khởi động UCS với state 'Giải cứu con tin'...")
t0 = time.time()

path = ucs_solve(hack_init_state)

elapsed = time.time() - t0

if path is None:
    print(f"❌ UCS KHÔNG tìm ra đường đi! ({elapsed:.4f}s)")
else:
    print(f"✅ UCS đã bẻ khóa thành công!")
    print(f"⏱️ Thời gian: {elapsed:.4f} giây")
    print(f"👣 Số bước đi: {len(path)} bước")
    
    print("\nChi tiết các bước đi (Move Type | Nguồn -> Đích):")
    print(" (0: Lên Móng | 1: FC lên Móng | 2: Cột vào FC | 3: FC xuống Cột | 4: Cột sang Cột)")
    for i, move in enumerate(path):
        print(f" Bước {i+1}: Loại {move[0]} | Từ index {move[1]} -> index {move[2]}")