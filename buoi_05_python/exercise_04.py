raw_scores = [85, -10, 92, 105, 70, 92, -5, 88]

# Ràng buộc dữ liệu:
# - Giá trị hợp lệ nằm trong đoạn [0, 100]
# - -10, 105, -5 là điểm sai miền -> loại
# - 92 xuất hiện 2 lần -> chỉ giữ 1 lần
# - Mảng gốc raw_scores không được bị thay đổi

# Kết quả mong đợi:
# top3       = [92, 88, 85]
# raw_scores = [85, -10, 92, 105, 70, 92, -5, 88]

seen, clean_score = set(), []
for score in raw_scores:
  if not (0 < score < 100) or score in seen:
    continue

  seen.add(score)
  clean_score.append(score)

score_top_3 = sorted(clean_score, reverse=True)[:3]

print('top3 = ', score_top_3)
print('raw_scores = ', raw_scores)
