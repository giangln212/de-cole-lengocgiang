sales = [
    {'city': 'Ha Noi',  'status': 'PAID',      'amount': 500000},
    {'city': 'TP HCM',  'status': 'PAID',      'amount': 800000},
    {'city': 'Ha Noi',  'status': 'CANCELLED', 'amount': 300000},
    {'city': 'Ha Noi',  'status': 'PAID',      'amount': 100000},
    {'city': 'Da Nang', 'status': 'PAID',      'amount': 800000},
]

# Kết quả mong đợi:
# city_rev = {'Ha Noi': 900000, 'TP HCM': 800000, 'Da Nang': 800000}
# Cao nhất : Ha Noi (900,000 VND)

city_rev = {}

for sale in sales:
  if sale['status'] != 'PAID':
    continue

  city = sale['city']
  city_rev[city] = city_rev.get(city, 0) + sale['amount']

print('city_rev = ', city_rev)

high_city_name, high_city_rev = '', 0
for city, rev in city_rev.items():
  if rev > high_city_rev or (rev == high_city_rev and city < high_city_name):
    high_city_name, high_city_rev = city, rev

print(f'Cao nhất : {high_city_name} ({high_city_rev:,} VND)')