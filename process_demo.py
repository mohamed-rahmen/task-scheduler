from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context


def work(numbers: list[int]) -> list[int]:
    numbers.append(4)
    return numbers


if __name__ == "__main__":
    numbers = [1, 2, 3]

    with ProcessPoolExecutor(
            max_workers=1,
            mp_context=get_context("spawn")
    ) as executor:
        future = executor.submit(work, numbers)
        result = future.result()
    print("Original:", numbers)
    print("Result:", result)
