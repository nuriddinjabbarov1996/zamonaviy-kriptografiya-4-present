# 4-amaliy ish. PRESENT yengil vaznli blokli shifrini dasturlash

"Zamonaviy kriptografiya" fanidan amaliy ish uchun dastur kodi. PRESENT-80 va PRESENT-128 algoritmlarining Python tilidagi o‘quv amalga oshirilishi.

## Fayllar

| Fayl | Vazifasi |
|---|---|
| `Present.py` | Shifr yadrosi va buyruq satri interfeysi |
| `test_present.py` | Beshta avtomatik test, jumladan ma’lum-javobli vektorlar |
| `raund_kalitlari.py` | 80 va 128 bitli kalit uchun raund kalitlarini yonma-yon chiqaradi |

## Ishga tushirish

Python 3.11 yoki undan yangi versiya yetarli, tashqi kutubxona kerak emas. Windows PowerShell:

```powershell
# Avtomatik testlar
python -m unittest -v test_present.py

# Shifrlash va shifrni ochish
python Present.py --key 00000000000000000000 --block 0000000000000000
python Present.py --key 00000000000000000000 --block 5579c1387b228445 --decrypt

# Raundlar izi
python Present.py --key 00000000000000000000 --block 0000000000000000 --trace

# Tezlikni o‘lchash
python Present.py --key 00000000000000000000 --block 0123456789abcdef --benchmark 10000
```

Kalit 20 ta (PRESENT-80) yoki 32 ta (PRESENT-128), blok 16 ta o‘n oltilik raqamdan iborat.

## Cheklovlar

Bu o‘quv dasturi bitta 64 bitli blokni qayta ishlaydi. Ish rejimi, autentifikatsiya va yon kanallardan himoya yo‘q, shuning uchun haqiqiy ma’lumotni himoyalashda ishlatilmaydi.