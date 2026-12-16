# Mỗi dòng: [0] mã_sp | [1] tên_sp | [2] tồn_kho | [3] đơn_giá
inventory = [
    ['SP01', 'Chuot',    15, 250000],
    ['SP02', 'Ban phim',  0, 600000],
    ['SP03', 'Man hinh',  4, 3500000],
    ['SP04', 'Tai nghe', 20, 400000],
]

# Kết quả mong đợi:
# - Hết hàng  : ['SP02']
# - Tổng tồn  : 25,750,000 VND
# - Lớn nhất  : Man hinh (14,000,000 VND)

out_of_stock = []
total_val = 0
name_highest_in_stock, val_highest_in_stock = '', 0

for sku, name, stock, price in inventory:
  if stock == 0:
    out_of_stock.append(sku)

  val_in_stock = stock * price
  total_val += val_in_stock

  if val_in_stock < val_highest_in_stock:
    continue

  name_highest_in_stock = name
  val_highest_in_stock = val_in_stock

print('Hết hàng:', out_of_stock)
print(f'Tổng tồn: {total_val:,} VND')
print(f'Lớn nhất: {name_highest_in_stock} ({val_highest_in_stock:,} VND)')