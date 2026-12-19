"""PRESENT-80 va PRESENT-128 raund kalitlarini yonma-yon chiqaradi (bosh kalit nol)."""

from Present import Present


def main() -> None:
    keys_80 = Present(bytes(10)).round_keys_hex()
    keys_128 = Present(bytes(16)).round_keys_hex()
    print("Raund  PRESENT-80        PRESENT-128")
    for number, (key_80, key_128) in enumerate(zip(keys_80, keys_128), start=1):
        print(f"{number:>5}  {key_80}  {key_128}")


if __name__ == "__main__":
    main()