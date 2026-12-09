from pathlib import Path
import struct
import sys


def merge_sort_indices(indices, temp, keys, left, right):
    if right - left <= 1:
        return

    middle = (left + right) // 2

    merge_sort_indices(indices, temp, keys, left, middle)
    merge_sort_indices(indices, temp, keys, middle, right)

    i = left
    j = middle
    k = left

    while i < middle and j < right:
        if keys[indices[i]] <= keys[indices[j]]:
            temp[k] = indices[i]
            i += 1
        else:
            temp[k] = indices[j]
            j += 1
        k += 1

    while i < middle:
        temp[k] = indices[i]
        i += 1
        k += 1

    while j < right:
        temp[k] = indices[j]
        j += 1
        k += 1

    indices[left:right] = temp[left:right]


def main():
    folder = Path(__file__).resolve().parent
    keys_path = folder / "keys.txt"
    bmp_path = folder / "shuffled.bmp"
    output_path = folder / "restored.bmp"

    with keys_path.open("r", encoding="ascii") as file:
        first_line = file.readline().strip()
        if not first_line:
            raise ValueError("Файл ключей пуст.")

        count = int(first_line)
        keys = [int(line.strip()) for line in file if line.strip()]

    if len(keys) != count:
        raise ValueError(
            f"В заголовке указано {count} ключей, "
            f"но прочитано {len(keys)}."
        )

    bmp = bmp_path.read_bytes()

    if bmp[:2] != b"BM":
        raise ValueError("Файл не является BMP.")

    pixel_offset = struct.unpack_from("<I", bmp, 10)[0]
    dib_size = struct.unpack_from("<I", bmp, 14)[0]

    if dib_size < 40:
        raise ValueError("Неподдерживаемый заголовок BMP.")

    width, height = struct.unpack_from("<ii", bmp, 18)
    planes, bits_per_pixel, compression = struct.unpack_from("<HHI", bmp, 26)

    if planes != 1 or bits_per_pixel != 24 or compression != 0:
        raise ValueError("Ожидается несжатое 24-битное BMP.")

    pixel_count = width * abs(height)
    row_size = ((width * 3 + 3) // 4) * 4
    pixel_data_size = row_size * abs(height)

    if len(keys) != pixel_count:
        raise ValueError(
            f"Количество ключей ({len(keys)}) не совпадает "
            f"с количеством пикселей ({pixel_count})."
        )

    # В данном файле ширина 720 пикселей, поэтому padding строк отсутствует.
    if row_size != width * 3:
        raise ValueError("В этом варианте программы ожидается BMP без padding строк.")

    pixel_data = bmp[pixel_offset:pixel_offset + pixel_data_size]
    if len(pixel_data) != pixel_count * 3:
        raise ValueError("Размер пиксельных данных BMP не совпадает с заголовком.")

    # Индексы связывают ключ с исходным пикселем.
    # Сортируем индексы, а не сами ключи отдельно от пикселей.
    indices = list(range(pixel_count))
    temp = [0] * pixel_count

    merge_sort_indices(indices, temp, keys, 0, pixel_count)

    # Применяем полученную перестановку к пикселям.
    sorted_pixels = bytearray(pixel_count * 3)

    for new_position, old_position in enumerate(indices):
        old_start = old_position * 3
        new_start = new_position * 3
        sorted_pixels[new_start:new_start + 3] = pixel_data[old_start:old_start + 3]

    restored_bmp = bytearray(bmp)
    restored_bmp[pixel_offset:pixel_offset + pixel_data_size] = sorted_pixels
    output_path.write_bytes(restored_bmp)

    print(f"Готово: {output_path}")
    print(f"Пикселей обработано: {pixel_count}")
    print("Алгоритм: рекурсивная стабильная сортировка слиянием.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        sys.exit(1)
