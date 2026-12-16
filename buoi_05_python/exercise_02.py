amounts = [150000, -50000, 300000, 0, 450000, 9999999, 200000]
limit   = 5000000   # Ngưỡng cảnh báo giao dịch bất thường

# Phân tích lần lượt theo chỉ số 0..6:
# [0] 150000  -> cộng dồn
# [1] -50000  -> bỏ qua (<= 0)
# [2] 300000  -> cộng dồn
# [3] 0       -> bỏ qua (<= 0)
# [4] 450000  -> cộng dồn
# [5] 9999999 -> >= limit -> dừng vòng lặp (bỏ [6])

# Kết quả mong đợi: Tổng = 900,000 VND | Dừng tại chỉ số: 5

total, stop_idx = 0, -1
for i, amount in enumerate(amounts):
    if amount >= limit:
        stop_idx = i
        break
    
    if amount <= 0:
        continue

    total += amount

print(f'Tổng = {total:,} VND | Dừng tại chỉ số: {stop_idx}')

total, stop_idx, index = 0, -1, 0

while index < len(amounts):
    if amounts[index] >= limit:
        stop_idx = index
        break
    
    if amounts[index] <= 0:
        index += 1
        continue

    total += amounts[index]
    index += 1

print(f'Tổng = {total:,} VND | Dừng tại chỉ số: {stop_idx}')