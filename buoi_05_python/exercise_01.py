order_id      = 'ORD-01'
is_active_raw = ' false '
status_raw    = ' paid '
price_raw     = ' 1,250,000 VND '
qty           = 2
disc          = 0.15

# Kiểm thử thêm khi đổi is_active_raw = ' true ':
# - Với ' false ': LOAI — sản phẩm ngừng hoạt động
# - Với ' true ' : HOP LE — 2,125,000 VND

is_active = is_active_raw.strip().lower() == 'true'
clean_status = status_raw.strip().upper()

if not is_active:
  print('LOAI — sản phẩm ngừng hoạt động')
elif clean_status != 'PAID':
  print('LOAI — giao dịch chưa thanh toán')
elif qty <= 0 or not (0 <= disc <= 1):
  print('LOAI - số lượng hoặc chiết khấu sai')
else :
  clean_price = price_raw.replace(',', '').replace('VND', '').strip()
  if(not clean_price.isdigit()):
    print('LOAI - thông tin giá không hợp lệ')
  else:
    price = int(clean_price)
    rev = round(qty * price * (1 - disc))
    print(f'HOP LE: {order_id} | {rev:,} VND')