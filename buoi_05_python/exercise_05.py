unit_price = {
    'A01': 120000,
    'A02': 350000,
    'A03': 80000,
}
sold_skus = ['A01', 'A02', 'A01', 'A99', 'A08', 'A01', 'A99']

# Lưu ý: mã 'A99' không có trong bảng giá unit_price

# Kết quả mong đợi:
# counts    = {'A01': 3, 'A02': 1, 'A03': 1}
# total_rev = 790,000 VND
# unknown   = {'A99'}

counts, total_rev, unknown = {}, 0, set()

for sku in sold_skus:
  price = unit_price.get(sku)
  if price == None:
    unknown.add(sku)
    continue

  counts[sku] = counts.get(sku, 0) + 1
  total_rev += price

print('counts = ', counts)
print(f'total_rev = {total_rev:,} VND')
print('unknown = ', unknown)