from concurrent.futures import ProcessPoolExecutor


def work(numbers: list[int]) -> list[int]:
    numbers.append(4)
    return numbers


if __name__ == "__main__":
    numbers = [1, 2, 3]

    with ProcessPoolExecutor(max_workers=1) as executor:
        future = executor.submit(work, numbers)
        result = future.result()
    print("Original:", numbers)
    print("Result:", result)

